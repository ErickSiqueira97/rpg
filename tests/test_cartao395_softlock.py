"""Cartão 395: a partida trava sem saída (rodo 100% do QA, 31/12: Praga, Naufrágio na mesa, Sinos solo).

O mecanismo compartilhado só fazia a história andar com 3 testes FALHADOS no mesmo ponto. O turno sem rolagem, o
sucesso que não credita e o herói que troca de lugar nunca chegavam lá; o turnosSemMarco punha a dica no 8º turno e
só soltava o fim com um marco impossível. Agora a rede do turno parado (app/engine/falha_repetida.py) faz o passo
pendente andar no 10º, e o verificador (app/caminho_de_avanco.py) reprova o roteiro sem caminho antes de nascer.
"""

import json
from dataclasses import replace

import httpx
import pytest

from app import caminho_de_avanco
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine import falha_repetida
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.grupo_historias import HISTORIAS
from app.missoes_topo import COMENDADOR
from app.rotina import ROTINAS
from app.story import Character, initial_world
from scripts.checar_catalogo_375 import catalogo
from test_guilda_rank import FICHA_API, _conta

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
NEUTRA = "Fico quieto um instante, pensando no que já vi."
SEM_TESTE = {"tipo": "nenhum", "intencao": "nenhum"}
CORVO = next(a.script for h in HISTORIAS.values() for a in h.atos if "Corvo" in h.title)
PRAGA = ROTINAS["rotina-praga-vespera-e"]


def _heroi():
    return Character("c", "u", "Lia", "Vale", "cacador", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _turno(world, texto=NEUTRA, seed="s395"):
    return resolve_action(character=_heroi(), world=json.loads(json.dumps(world)), action=texto, intent=SEM_TESTE,
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


@pytest.mark.parametrize("script,marco", [(COMENDADOR, "caramujoDescoberto"), (PRAGA, "origemAchada"),
                                          (CORVO, "diarioEncontrado")], ids=["sinos-solo", "praga", "naufragio-mesa"])
def test_o_turno_parado_demais_faz_a_historia_andar(script, marco):
    world = initial_world(_heroi(), script)
    world["turnosSemMarco"] = falha_repetida.TURNOS_PARADO_PARA_AVANCAR - 1
    res = _turno(world)
    w = res["mundo"]
    assert w["progressoConclusao"][marco] is True, "o passo pendente seguiu preso com a partida parada"
    assert any(linha.startswith("↷ Depois de 10 turnos sem avançar") for linha in res["linhas"])
    assert w["turnosSemMarco"] == 0  # a conta recomeça
    assert not any(v for k, v in w["progressoConclusao"].items() if k != marco)  # só o passo da vez; o chefe nunca


def test_antes_do_limite_so_a_dica_e_nada_anda():
    world = initial_world(_heroi(), COMENDADOR)
    world["turnosSemMarco"] = falha_repetida.TURNOS_PARADO_PARA_AVANCAR - 2
    res = _turno(world)
    assert res["mundo"]["progressoConclusao"]["caramujoDescoberto"] is False
    assert not any("a história anda" in linha for linha in res["linhas"])


def test_na_luta_a_rede_espera_o_combate_acabar():
    world = initial_world(_heroi(), COMENDADOR)
    world["turnosSemMarco"] = 30
    for inimigo in world["inimigos"]:
        inimigo["ativo"] = True
    assert not falha_repetida.parado_demais(world, json.loads(json.dumps(world)))


def test_a_identidade_anda_pelas_pistas_e_o_diario_conta_o_caminho():
    world = initial_world(_heroi(), COMENDADOR)
    linhas = []
    assert falha_repetida.destravar_parado(world, linhas) == "identidade"
    from app.engine.npcs import atores

    ester = next(a for a in atores(world) if a["id"] == "ester")
    assert ester["revelado"] and ester["reveladoPor"] == "pistas"  # as pistas declaradas fecham sozinhas
    assert any(linha.startswith("🔎 Pista:") for linha in linhas)


def test_o_passo_livre_fica_registrado_como_a_historia_andou():
    world = initial_world(_heroi(), PRAGA)
    falha_repetida.destravar_parado(world, [])
    item = next(i for i in world["marcosOrdem"] if i["id"] == "origemAchada")
    assert item["estado"] == "cumprido" and item["como"] == falha_repetida.COMO_PARADO


@pytest.mark.asyncio
async def test_sinos_solo_pela_api_nao_fica_parado_para_sempre(tmp_path):
    """O sintoma do relatório: narrador sem marcar nada e ações que o árbitro julga sem risco. Antes, 40 turnos com
    turnosSemMarco subindo e 0 passos; agora o passo anda no 10º turno parado."""
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "sinos395")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("sinos395").id
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": COMENDADOR.id})
        assert r.status_code == 200, r.text
        sid = r.json()["id"]
        await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"abertura": True})
        for n in range(falha_repetida.TURNOS_PARADO_PARA_AVANCAR + 1):
            r = await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"texto": NEUTRA})
            assert r.status_code == 200, r.text
            if store.saga_memory(uid, sid)["mundo"]["progressoConclusao"]["caramujoDescoberto"]:
                break
        w = store.saga_memory(uid, sid)["mundo"]
        assert w["progressoConclusao"]["caramujoDescoberto"] is True, f"parado há {w.get('turnosSemMarco')} turnos"
    app.state.store.close()


# --------------------------------------------------------------------------- o verificador (régua do cartão 409)
def test_a_varredura_do_catalogo_zera_na_classe_caminho_de_avanco():
    defeitos = {chave: d for _origem, chave, s in catalogo() if (d := caminho_de_avanco.conferir(s))}
    assert defeitos == {}


def test_o_verificador_reprova_pistas_que_nao_fecham_a_identidade():
    atores = [dict(a) for a in COMENDADOR.atores]
    atores[0]["pistasParaIdentificar"] = 9
    defeitos = caminho_de_avanco.conferir(replace(COMENDADOR, atores=tuple(atores)))
    assert any("as pistas somam 5 e a identidade pede 9" in d for d in defeitos)


def test_o_verificador_reprova_o_passo_que_nada_move(monkeypatch):
    monkeypatch.setattr(falha_repetida, "destravar_parado", lambda world, linhas: "")
    assert caminho_de_avanco.conferir(COMENDADOR) == [
        "caramujoDescoberto: nenhum caminho do motor faz o passo andar (a partida trava nele)"]


def test_o_verificador_reprova_o_desfecho_que_nao_fecha(monkeypatch):
    from app import story

    real = story.validate_narrator_patch
    monkeypatch.setattr(story, "validate_narrator_patch", lambda w, p, t, **k: ({}, real(w, p, t, **k)[1]))
    assert any("não fecha a missão" in d for d in caminho_de_avanco.conferir(COMENDADOR))


def test_o_importador_roda_o_verificador_na_autoconferencia():
    from scripts import gerar_missao

    assert "conferir_caminho(script)" in gerar_missao.AUTOCONFERENCIA
