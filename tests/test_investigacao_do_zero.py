"""A primeira investigação pelo botão do mapa, sem montar o estado da missão à mão."""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from tests.test_geada_conclusao import NarradorRoteirizado, _p, d20_em_15  # noqa: F401


@pytest.mark.asyncio
@pytest.mark.parametrize("opcao", [0, 1])
@pytest.mark.parametrize("rid,alvo,obj,marco", [
    ("livro-do-sal", "homem de capa encerada", "lacre dos sacos de sal", "ladraoIdentificado"),
    ("contrato-feira-horas-vagas", "homem de luvas cinza", "lacre do relógio", "destinatarioCerto"),
])
async def test_investigar_pelo_mapa(tmp_path, d20_em_15, opcao, rid, alvo, obj, marco):  # noqa: F811
    # Conta de playtest para abrir o contrato sem precisar jogar a Prova antes.
    app = create_app(Settings(admin_usuarios=("admin",), database_path=str(tmp_path / "rpg.sqlite"),
                              fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado([
        ("observo", _p("percepcao", "percepcao"), {}, "Observa."),
        ("investigo", _p("investigacao", "intelecto"), {}, "Investiga."),
        ("converso", None, {}, "A mestra Odete conta o roubo do cofre. Tico, o aprendiz, torce as mãos ao lado dela."),
    ])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "admin", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Luna Bambu", "origem": "Porto", "arquetipo": "Errante", "conceito": "batedora da serra",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": rid})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(corpo):
            r = await client.post(url, headers=h, json=corpo if isinstance(corpo, dict) else {"texto": corpo})
            assert r.status_code == 200, r.text
            return r.json()["mundo"]

        def seguir(mundo):
            return next(n["acao"]["texto"] for n in mundo["mapa"]["nos"] if (n.get("acao") or {}).get("tipo") == "seguir")

        mundo = await agir({"abertura": True})
        assert len(mundo["marcosConclusao"]) == 3 and not any(mundo["progressoConclusao"].values())
        if rid == "livro-do-sal":
            # Cartão 131: a escolha nomeia Tico e Odete, e só abre depois que a narração os apresenta.
            assert mundo["escolhaAberta"] is None
            mundo = await agir("Converso com quem está na sala da guilda.")
        mundo = await agir(mundo["escolhaAberta"]["opcoes"][opcao]["texto"])
        vida = mundo["vida"]
        mundo = await agir(seguir(mundo))
        if marco == "destinatarioCerto" and opcao == 0:
            chefe = next(e for e in mundo["inimigos"] if e.get("final"))
            assert chefe["vida"] == chefe["vidaMax"] == 14 and not chefe.get("ativo")
        assert mundo["vida"] == vida
        mundo = await agir(f"Observo o {alvo}.")
        assert not mundo["progressoConclusao"][marco]
        mundo = await agir(f"Investigo o {obj}.")
        assert [m["id"] for m in mundo["marcosConclusao"] if mundo["progressoConclusao"][m["id"]]] == [marco]
    app.state.store.close()
