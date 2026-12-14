"""Relato do Wendel no "O fruto que não apodrece": comeu os frutos no navio, o jogo não registrou e a missão entrou
em loop. Três travas:

1. Só "seguimos viagem" fazia o navio andar. O chip "Seguir" do mapa manda "Sigo para Margem de Cinzário." e o
   navio nunca chegava; o marco da travessia ficava preso e o narrador recebia "faltam: chegada" para sempre.
2. O narrador não pode marcar a chegada, então insistir nela também não adiantava (a insistência não valia para
   o navio).
3. Comer os frutos antes da hora não contava como decisão: o motor recusava e depois pedia a decisão de novo.
"""

import httpx
import pytest

from app.config import Settings
from app.engine import viagem
from app.factory import create_app
from app.missions import CATALOG
from app.story import validate_narrator_patch
from app.story_progresso import decisao_final_explicita
from tests.test_fase1_sagas_api import NarradorRoteirizado, _passo, _roteiro_do_ato, dados_no_maximo  # noqa: F401,F811

FRUTO = CATALOG["travessia-fruto-que-nao-apodrece"]


def _mundo_fruto(**extra) -> dict:
    world = {
        "roteiroId": FRUTO.id, "vida": 30, "vidaMax": 30, "local": "Convés do Corvo-Marinho", "inimigos": [],
        "marcosConclusao": [{"id": k, "rotulo": r, "tipo": t} for k, r, t in FRUTO.markers],
        "progressoConclusao": {k: ("" if t == "final" else False) for k, _r, t in FRUTO.markers},
    }
    viagem.iniciar(world, FRUTO.viagem)
    world.update(extra)
    return world


@pytest.mark.parametrize("texto", [
    "Seguimos viagem.", "Sigo para Margem de Cinzário.", "Vamos para Cinzário, capitã.",
    "Continuamos rumo a Cinzário", "Navego até a margem",
])
def test_seguir_rumo_ao_destino_faz_o_navio_andar(texto):
    world = _mundo_fruto()
    assert viagem.quer_seguir(world, viagem._fold(texto))


@pytest.mark.parametrize("texto", ["Como um dos frutos.", "Quanto falta para Cinzário?", "Examino a caixa de frutos."])
def test_outras_acoes_nao_passam_o_dia(texto):
    assert not viagem.quer_seguir(_mundo_fruto(), viagem._fold(texto))


def test_depois_de_chegar_ir_ao_destino_nao_e_mais_viagem():
    world = _mundo_fruto()
    viagem.chegar_pela_historia(world)
    assert world["viagem"]["chegou"] and world["progressoConclusao"][viagem.MARCO] is True
    assert not viagem.quer_seguir(world, viagem._fold("Vou para o armazém em Cinzário."))


def test_narrador_que_insiste_na_chegada_destrava_o_navio_na_segunda_vez():
    world = _mundo_fruto()
    patch = {"marcos": {viagem.MARCO: True}}
    _p, updates = validate_narrator_patch(world, dict(patch), "Fico olhando o mar.")
    assert not updates.get("navioChega") and viagem.MARCO not in (updates.get("marcos") or {})
    world["marcosInsistidos"] = updates["marcosInsistidos"]
    _p, updates = validate_narrator_patch(world, dict(patch), "Fico olhando o mar de novo.")
    assert updates.get("navioChega") and updates["marcos"][viagem.MARCO] is True


def test_insistencia_nao_vale_enquanto_o_jogador_segue_viagem():
    world = _mundo_fruto(marcosInsistidos={viagem.MARCO: 5})
    _p, updates = validate_narrator_patch(world, {"marcos": {viagem.MARCO: True}}, "Seguimos viagem.")
    assert not updates.get("navioChega")


def test_cena_ja_no_destino_conta_como_insistencia():
    # Saves presos: o narrador já tinha levado o herói a Cinzário, mas o motor ainda via o navio no mar.
    world = _mundo_fruto(local="Margem de Cinzário", marcosInsistidos={viagem.MARCO: 1})
    assert viagem.chegou_na_cena(world)
    _p, updates = validate_narrator_patch(world, {}, "Olho em volta do cais.")
    assert updates.get("navioChega")


@pytest.mark.parametrize("texto,vale", [
    ("Eu como um dos frutos.", True),
    ("Comi os frutos.", True),
    ("Jogo os frutos no mar.", True),
    ("Enterro os frutos no porão.", True),
    ("Guardo os frutos na mochila.", False),
    ("Entrego os frutos à capitã para guardar.", False),
    ("Como assim, os frutos mudam de cor?", False),
])
def test_decisao_sem_volta_sobre_os_frutos(texto, vale):
    world = _mundo_fruto()
    final = next(m for m in world["marcosConclusao"] if m["tipo"] == "final")
    assert decisao_final_explicita(world, texto, final, sem_volta=True) is vale


def test_comer_os_frutos_antes_da_hora_fica_guardado():
    world = _mundo_fruto()
    _p, updates = validate_narrator_patch(world, {}, "Abro a caixa e como um dos frutos.")
    assert updates["decisaoAntecipada"]["marco"] == "destinoDosFrutos"
    assert "destinoDosFrutos" not in (updates.get("marcos") or {})


def test_decisao_guardada_encerra_quando_o_resto_se_cumpre():
    world = _mundo_fruto(decisaoAntecipada={"marco": "destinoDosFrutos", "rotulo": "Destino dos frutos decidido",
                                            "texto": "Como um dos frutos."})
    world["progressoConclusao"].update({viagem.MARCO: True, "colecionadorSuperado": True})
    world["viagem"]["chegou"] = True
    patch, updates = validate_narrator_patch(world, {}, "Olho para o Colecionador caído.")
    assert updates["marcos"]["destinoDosFrutos"] == "Como um dos frutos."
    assert patch["objetivoStatus"] == "concluida"


@pytest.mark.asyncio
async def test_wendel_come_os_frutos_e_a_missao_termina(tmp_path, dados_no_maximo, monkeypatch):  # noqa: F811
    """Ponta a ponta pela API: come o fruto no navio, segue pelo chip do mapa, passa pelo Colecionador e a missão
    encerra com a decisão que já tinha tomado, sem pedir de novo."""
    monkeypatch.setattr(viagem, "encontro_do_dia", lambda rota, seed, dia: "destrocos")
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    narrador = NarradorRoteirizado()
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "wendel_fruto", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        p = (await client.post("/api/personagens", headers=h, json={
            "nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
            "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}})).json()
        store = app.state.store
        user_id = store.user_by_username("wendel_fruto").id
        ficha_db = store.get_character(user_id, p["id"])
        ficha_db.sheet = {**(ficha_db.sheet or {}), "guilda": {"rank": "C"}}
        store.update_character_sheet(ficha_db)
        narrador.roteiro = _roteiro_do_ato(FRUTO)
        r = await client.post("/api/sagas", headers=h, json={"personagemId": p["id"], "roteiroId": FRUTO.id})
        assert r.status_code == 200, r.text
        url = f"/api/sagas/{r.json()['id']}/turnos"

        async def agir(texto):
            resp = await client.post(url, headers=h, json={"texto": texto})
            assert resp.status_code == 200, (texto, resp.text)
            return resp.json()

        await client.post(url, headers=h, json={"abertura": True})
        r = await agir("Abro a caixa escura e como um dos frutos.")
        assert r["mundo"]["viagemNavio"]["chegou"] is False
        assert r["mundo"]["progressoConclusao"]["destinoDosFrutos"] in ("", False, None)
        for _ in range(10):
            if r["mundo"]["viagem"]["chegou"]:
                break
            r = await agir("Sigo para Margem de Cinzário.")  # o chip "Seguir" do mapa
        assert r["mundo"]["viagem"]["chegou"] and r["mundo"]["progressoConclusao"][viagem.MARCO] is True
        r = await agir(f"Baixo a arma e proponho uma trégua a {FRUTO.final_enemy[1]}.")
        assert r["mundo"]["progressoConclusao"]["colecionadorSuperado"] is True, r["mundo"]["progressoConclusao"]
        if r["mundo"].get("objetivoStatus") != "concluida":
            r = await agir("Olho o Colecionador e o mar.")
        assert r["mundo"]["objetivoStatus"] == "concluida", r["mundo"]["progressoConclusao"]
        assert "fruto" in str(r["mundo"]["progressoConclusao"]["destinoDosFrutos"]).lower()
        assert "dom_forma" in (store.get_character(user_id, p["id"]).sheet.get("fontes") or [])
    app.state.store.close()
