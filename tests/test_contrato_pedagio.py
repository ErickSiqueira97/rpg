"""Plano de 15/12, item 6: o contrato C O pedágio da Vila Seca, do arco de referência A10 (o último sem uso que
cabe no jogo de hoje). Passa pelas conferências dos contratos (rank, mapa, gancho, bestiário) e é jogado de ponta
a ponta pela API, com o narrador roteirizado e os dados no máximo."""

import json
from pathlib import Path

import httpx
import pytest

from app import guilda
from app.bestiario import CRIATURAS
from app.config import Settings
from app.contratos import CONTRAPESO, CONTRATOS, PEDAGIO
from app.factory import create_app
from app.mapas import mapa_da_missao
from app.validar_historias import validar_roteiro
from tests.test_fase0_missao_farol import dados_no_maximo  # noqa: F401 (fixture)
from tests.test_guilda_jornada import FICHA, NarradorDeContrato, _fala

RAIZ = Path(__file__).resolve().parents[1]
MAPA = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))


def test_contrato_c_do_arco_a10_no_formato_dos_outros():
    assert PEDAGIO in CONTRATOS and PEDAGIO.contrato and PEDAGIO.rank_minimo == "C"
    assert PEDAGIO.arco_origem == ("A10",)
    assert guilda.rank_de_roteiro(PEDAGIO) == guilda.rank_por_nivel(PEDAGIO.recommended_level) == "C"
    assert validar_roteiro(PEDAGIO) == []
    assert len(PEDAGIO.beats) == 5 and "Contrato de rank C." in PEDAGIO.beats[0]
    # Marco novo paiLocalizado (docs/fases/fase-contratos-pedagio.md): o porão do casarão, antes do chefe.
    assert [k for _c, _r, k in PEDAGIO.markers] == ["narrativo", "narrativo", "inimigo", "final"]
    mapa = mapa_da_missao(PEDAGIO.id)
    assert mapa is not None and len([n for n in mapa["nos"] if n["tipo"] == "objetivo"]) == 4


def test_balanceamento_igual_ao_do_outro_contrato_c_do_nivel_6():
    """Mesmo nível e rank do Contrapeso: vida e CA na mesma faixa, dano médio um pouco acima (machado grande)."""
    def numeros(c):
        st = dict(c.final_enemy_stats)
        return c.final_enemy[2], c.final_enemy[3], st["ataque"], st.get("qtdDados", 1) * (st["dado"] + 1) / 2 + st["danoMod"]

    vida, ca, ataque, dano = numeros(PEDAGIO)
    vida0, ca0, ataque0, dano0 = numeros(CONTRAPESO)
    assert PEDAGIO.recommended_level == CONTRAPESO.recommended_level
    assert abs(vida - vida0) <= 10 and ca == ca0 and ataque == ataque0 and dano0 <= dano <= dano0 + 1


def test_chefe_no_bestiario_e_arco_jogavel_no_mapeamento():
    chefe = next(c for c in CRIATURAS if c.id == "braulio_pedagio")
    assert chefe.mundo == "Gume" and chefe.rank == "C" and chefe.grupo == "guilda"
    arco = next(a for a in MAPA["arcos"] if a["id"] == "A10")
    assert arco["status"] == "jogavel" and arco["usado_em"] == [PEDAGIO.id]
    assert not any(c["id"].startswith("plan-contrato-pedagio") for c in MAPA["conteudos"])


@pytest.mark.asyncio
async def test_pedagio_de_ponta_a_ponta(tmp_path, dados_no_maximo):  # noqa: F811
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    narrador = NarradorDeContrato()
    narrador.feitos = set()
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "pedagio_teste", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        with app.state.store.transaction() as db:
            uid = db.execute("SELECT user_id FROM characters WHERE id = ?", (pid,)).fetchone()["user_id"]

        def dar_rank(rank):
            def mutate(sheet, _s):
                sheet["guilda"] = {**(sheet.get("guilda") or {}), "rank": rank, "ultimaAvaliacao": 1}
                return {"ok": True}
            app.state.store.mutate_character(uid, pid, mutate)

        dar_rank("D")
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": PEDAGIO.id})
        assert r.status_code != 200  # rank D ainda não pega contrato C
        dar_rank("C")
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": PEDAGIO.id})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        narrador.roteiro = PEDAGIO
        await client.post(url, headers=h, json={"abertura": True})
        for i in range(30):
            r = (await client.post(url, headers=h, json={"texto": _fala(PEDAGIO, narrador.feitos, i)})).json()
            narrador.feitos = {k for k, v in (r["mundo"].get("progressoConclusao") or {}).items() if v}
            if r["mundo"].get("objetivoStatus") == "concluida":
                break
        assert r["mundo"]["objetivoStatus"] == "concluida", r["mundo"].get("progressoConclusao")
        assert set(r["mundo"]["progressoConclusao"]) >= {"ferroRastreado", "braulioSuperado", "destinoDoPedagio"}
    app.state.store.close()
