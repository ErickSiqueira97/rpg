"""Limite de personagens por plano, testado no backend (não só na tela).

Grátis: 1 personagem ativo, com apagar e recriar. Assinante: 3 ativos e vagas extras até o teto.
Ao cancelar ou expirar, os extras ficam adormecidos (nada é apagado). Ao reassinar, voltam.
"""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app

DIA = 86400

FICHA = {
    "nome": "Lia",
    "origem": "Porto de Véspera",
    "arquetipo": "Errante",
    "conceito": "procura o farol",
    "atributos": {"forca": 6, "agilidade": 6, "vigor": 6, "percepcao": 6, "intelecto": 6, "essencia": 6},
}


class Relogio:
    def __init__(self):
        self.agora = 1_800_000_000

    def __call__(self):
        return self.agora


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def app(tmp_path, relogio):
    settings = Settings(
        database_path=str(tmp_path / "rpg.sqlite"),
        fake=True,
        moderation="off",
        allow_dev_plan_toggle=True,
        billing_checkout_url="https://example.test/assinar",
    )
    application = create_app(settings, now=relogio)
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


async def entrar(client, nome="vagas") -> dict:
    token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
    return {"Authorization": f"Bearer {token}"}


async def criar(client, headers, nome="Lia"):
    return await client.post("/api/personagens", headers=headers, json={**FICHA, "nome": nome})


async def plano(client, headers, valor):
    resposta = await client.post("/api/dev/plano", headers=headers, json={"plano": valor})
    assert resposta.status_code == 200
    return resposta.json()


def uid(app, headers) -> str:
    return app.state.store.user_by_token(headers["Authorization"][7:]).id


async def test_gratis_tem_um_personagem_e_o_segundo_da_erro(client):
    headers = await entrar(client)
    assert (await criar(client, headers, "Lia")).status_code == 200

    resposta = await criar(client, headers, "Bento")
    assert resposta.status_code == 403
    corpo = resposta.json()
    assert corpo["codigo"] == "limite_personagens"
    # Mensagem clara: o limite, a saída grátis (apagar) e o que a assinatura libera, sem apagar nada depois.
    assert "1 personagem ativo" in corpo["mensagem"]
    assert "apagar" in corpo["mensagem"]
    assert "3 personagens ativos" in corpo["mensagem"] and "até 6" in corpo["mensagem"]
    assert corpo["vagas"]["limite"] == 1 and corpo["vagas"]["podeCriar"] is False
    assert corpo["assinaturaUrl"] == "https://example.test/assinar"
    assert len((await client.get("/api/personagens", headers=headers)).json()) == 1


async def test_teste_de_sete_dias_conta_como_gratis(client):
    headers = await entrar(client)
    jogador = (await client.get("/api/eu", headers=headers)).json()
    assert jogador["plano"] == "trial"
    assert jogador["personagens"]["limite"] == 1
    assert (await criar(client, headers)).status_code == 200
    assert (await criar(client, headers, "Bento")).status_code == 403


async def test_gratis_pode_apagar_e_recriar(app, client):
    headers = await entrar(client)
    primeira = (await criar(client, headers, "Lia")).json()
    store = app.state.store
    store.wallet_apply("conta", uid(app, headers), "diamantes", 50, reason="teste", source_type="teste",
                       key="teste-diamantes", now=1)

    apagar = await client.delete(f"/api/personagens/{primeira['id']}", headers=headers)
    assert apagar.status_code == 200
    assert apagar.json()["vagas"]["podeCriar"] is True
    assert (await client.get("/api/personagens", headers=headers)).json() == []
    assert (await client.delete(f"/api/personagens/{primeira['id']}", headers=headers)).status_code == 404

    assert (await criar(client, headers, "Bento")).status_code == 200
    # Moedas da conta (Diamantes) não dependem do personagem.
    assert store.wallet_balance("conta", uid(app, headers), "diamantes") == 50


async def test_assinante_tem_tres_e_vagas_extras_ate_o_teto(app, client):
    headers = await entrar(client)
    await plano(client, headers, "paid")
    for nome in ("A", "B", "C"):
        assert (await criar(client, headers, nome)).status_code == 200
    resposta = await criar(client, headers, "D")
    assert resposta.status_code == 403
    assert "vagas extras" in resposta.json()["mensagem"]

    app.state.store.add_character_slots(uid(app, headers), 5)  # compra demais: o teto segura em 6
    vagas = (await client.get("/api/personagens/vagas", headers=headers)).json()
    assert vagas["limite"] == 6 and vagas["teto"] == 6
    for nome in ("D", "E", "F"):
        assert (await criar(client, headers, nome)).status_code == 200
    resposta = await criar(client, headers, "G")
    assert resposta.status_code == 403
    assert "teto de 6" in resposta.json()["mensagem"]


async def test_teto_e_vagas_sao_configuraveis(tmp_path, relogio):
    settings = Settings(database_path=str(tmp_path / "c.sqlite"), fake=True, moderation="off",
                        allow_dev_plan_toggle=True, characters_free=2, characters_paid=4, characters_cap=8)
    app = create_app(settings, now=relogio)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        headers = await entrar(client)
        assert (await client.get("/api/personagens/vagas", headers=headers)).json()["limite"] == 2
        await plano(client, headers, "paid")
        assert (await client.get("/api/personagens/vagas", headers=headers)).json()["limite"] == 4
        app.state.store.add_character_slots(uid(app, headers), 10)
        assert (await client.get("/api/personagens/vagas", headers=headers)).json()["limite"] == 8
    app.state.store.close()


async def test_cancelar_adormece_os_extras_sem_apagar_e_reassinar_restaura(app, client):
    headers = await entrar(client)
    await plano(client, headers, "paid")
    ids = [(await criar(client, headers, nome)).json()["id"] for nome in ("A", "B", "C")]
    store = app.state.store
    fichas_antes = {cid: store.get_character(uid(app, headers), cid).sheet for cid in ids}

    await plano(client, headers, "free")  # cancelou
    lista = (await client.get("/api/personagens", headers=headers)).json()
    assert [c["id"] for c in lista] == ids  # todos continuam na lista
    assert {c["id"]: c["adormecido"] for c in lista} == {ids[0]: False, ids[1]: True, ids[2]: True}
    # Nada foi apagado: ficha, nível e trilha de cada personagem continuam iguais.
    for cid in ids:
        assert store.get_character(uid(app, headers), cid).sheet == fichas_antes[cid]
    # Adormecido não joga nem muda a ficha (o bloqueio é no backend).
    saga = await client.post("/api/sagas", headers=headers, json={"personagemId": ids[1]})
    assert saga.status_code == 403 and saga.json()["codigo"] == "personagem_adormecido"
    subir = await client.post(f"/api/personagens/{ids[2]}/subir", headers=headers, json={})
    assert subir.status_code == 403 and subir.json()["codigo"] == "personagem_adormecido"
    # Também não dá para criar outro por cima do limite.
    assert (await criar(client, headers, "D")).status_code == 403

    await plano(client, headers, "paid")  # reassinou
    lista = (await client.get("/api/personagens", headers=headers)).json()
    assert not any(c["adormecido"] for c in lista)
    saga = await client.post("/api/sagas", headers=headers, json={"personagemId": ids[1]})
    assert saga.status_code == 200


async def test_jogador_escolhe_quem_fica_ativo(app, client):
    headers = await entrar(client)
    await plano(client, headers, "paid")
    ids = [(await criar(client, headers, nome)).json()["id"] for nome in ("A", "B", "C")]
    await plano(client, headers, "free")

    escolha = await client.post(f"/api/personagens/{ids[2]}/manter-ativo", headers=headers)
    assert escolha.status_code == 200 and escolha.json()["adormecidos"] == 2
    lista = (await client.get("/api/personagens", headers=headers)).json()
    assert {c["id"]: c["adormecido"] for c in lista} == {ids[0]: True, ids[1]: True, ids[2]: False}
    assert (await client.post("/api/sagas", headers=headers, json={"personagemId": ids[2]})).status_code == 200
    assert (await client.post("/api/sagas", headers=headers, json={"personagemId": ids[0]})).status_code == 403


async def test_pro_que_expira_adormece_e_renovar_acorda(app, client, relogio):
    headers = await entrar(client)
    store = app.state.store
    user_id = uid(app, headers)
    store._db.execute("UPDATE users SET plan = 'free', pro_ate = ? WHERE id = ?", (relogio() + 30 * DIA, user_id))
    store._db.commit()
    ids = [(await criar(client, headers, nome)).json()["id"] for nome in ("A", "B")]
    assert store.character_slots(user_id)["adormecidos"] == []

    relogio.agora += 31 * DIA  # o Pro venceu
    assert store.character_slots(user_id)["adormecidos"] == [ids[1]]
    assert store.get_character(user_id, ids[1]) is not None

    store._db.execute("UPDATE users SET pro_ate = ? WHERE id = ?", (relogio() + 30 * DIA, user_id))
    store._db.commit()
    assert store.character_slots(user_id)["adormecidos"] == []
