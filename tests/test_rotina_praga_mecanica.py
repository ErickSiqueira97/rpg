"""Rotina praga: caça com rastros (mandato do Erick, 20/12; docs/fases/fase-rotina-praga.md).

As 30 instâncias da praga declaram ``caca`` com a espécie comum do bestiário (a ficha do inimigo final) e duas
pistas: os sinais da praga (marco origemAchada) e o ninho aberto (marco pragaVencida, depois da origem). Perceber
registra a espécie como avistada no bestiário e escreve no Diário. Os outros moldes seguem sem ``caca``.
"""

import sqlite3

import httpx
import pytest

from app import caca
from app import rotina as R
from app.bestiario import criatura_do_inimigo
from app.config import Settings
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.story import Character, initial_world
from test_guilda_rank import FICHA_API, _conta

PISTAS_CACA = ("rastro", "pegadas", "som", "sonho", "relato", "marca")  # scripts/gerador/entrada.py
PRAGAS = {rid: s for rid, s in R.ROTINAS.items() if rid.startswith("rotina-praga-")}
ATTRS = {"forca": 12, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 10, "essencia": 10}


def _heroi_local():
    return Character("c", "u", "Lia", "Vale", "cacador", "", ATTRS, blank_sheet("cacador", ATTRS))


def _mundo(rid: str) -> dict:
    return initial_world(_heroi_local(), R.ROTINAS[rid])


def _perceber(monkeypatch, valor: int) -> None:
    monkeypatch.setattr(caca, "percepcao_passiva", lambda *_a, **_k: valor)


SUCESSO = {"tipo": "teste", "resultado": "sucesso"}


# --------------------------------------------------------------------------- o que cada instância declara


def test_as_30_pragas_declaram_a_especie_e_as_duas_pistas():
    assert len(PRAGAS) == 5 * 6
    for rid, script in PRAGAS.items():
        pistas = caca.do_roteiro(rid)
        assert pistas == script.caca and len(pistas) == 2, rid  # o bestiário resolve as duas
        lugar = rid.split("-")[2]
        especie = f"rotina_praga_{lugar}"  # a espécie comum: a mesma ficha do inimigo final de todos os ranks
        assert {p["especie"] for p in pistas} == {especie}
        criatura = criatura_do_inimigo({"id": especie})
        assert criatura is not None and criatura.id == especie and criatura.grupo == "rotina"
        assert criatura_do_inimigo({"id": script.final_enemy[0]}) is criatura
        ninho, sinais = (p["pista"] for p in pistas)
        assert (ninho["onde"], ninho["condicao"]) == ("pragaVencida", "apos_marco:origemAchada")
        assert (sinais["onde"], sinais["condicao"]) == ("origemAchada", "qualquer")
        marcos = {m[0] for m in script.markers}
        for item in pistas:
            pista = item["pista"]
            assert pista["onde"] in marcos and pista["tipo"] in PISTAS_CACA and item.get("efeito") == "avistada"
            # Regras do importador: texto próprio, sem chave por resolver e sem nomear a espécie.
            texto = pista["texto"]
            assert texto and "{" not in texto and especie.replace("_", " ") not in texto.lower()
            assert criatura.nome.lower() not in texto.lower()


def test_textos_proprios_por_lugar_e_iguais_entre_ranks():
    por_lugar = {}
    for rid, script in PRAGAS.items():
        textos = tuple(p["pista"]["texto"] for p in script.caca)
        por_lugar.setdefault(rid.split("-")[2], set()).add(textos)
    assert all(len(v) == 1 for v in por_lugar.values())  # o rank muda números, não o rastro
    todos = [t for v in por_lugar.values() for textos in v for t in textos]
    assert len(set(todos)) == len(todos) == 10
    for lugar in R.LUGARES:
        sinais = next(iter(por_lugar[lugar["id"]]))[1]
        if lugar["id"] != "vespera":  # Véspera fala dos ratos pelo artigo dentro da frase
            assert lugar["praga"] in sinais, lugar["id"]


def test_beats_fazem_do_rastro_o_caminho():
    for rid, script in PRAGAS.items():
        lugar = next(item for item in R.LUGARES if item["id"] == rid.split("-")[2])
        assert script.objective.startswith(f"Seguir os rastros que {lugar['aPraga']} deixam {lugar['em']}")
        assert R._RASTROS_DA_PRAGA[lugar["id"]]["sinaisDaPraga"] in script.beats[1]
        assert "motor" not in " ".join(script.beats)
        assert "bestiário" in script.beats[1] and "onde o rastro termina" in script.beats[2]
        # Marcos, inimigo e mapa seguem os de antes.
        assert [m[0] for m in script.markers] == ["origemAchada", "pragaVencida", "destinoDoNinho"]


def test_os_outros_moldes_seguem_sem_caca():
    for rid, script in R.ROTINAS.items():
        molde = rid.split("-")[1]
        if molde in {"escolta", "achado", "recado"}:
            assert script.caca == () and caca.do_roteiro(rid) == (), rid
    # Os extras são copiados por instância: nada compartilhado entre os 30 roteiros.
    a, b = PRAGAS["rotina-praga-vespera-e"].caca, PRAGAS["rotina-praga-vespera-d"].caca
    assert a[0] is not b[0] and a[0]["pista"] is not b[0]["pista"]


# --------------------------------------------------------------------------- o motor de caça na praga


def test_sinais_registram_a_especie_antes_do_confronto(monkeypatch):
    _perceber(monkeypatch, 20)
    rid = "rotina-praga-cinzario-c"
    w = _mundo(rid)
    heroi = _heroi_local()
    # Antes de achar a origem, nada: o rastro ainda não foi seguido.
    assert caca.depois_da_acao(heroi, w, "Ando pelas ruínas.", None) == []
    w["progressoConclusao"]["origemAchada"] = True
    linhas = caca.depois_da_acao(heroi, w, "Sigo para o fundo das ruínas.", None)
    sinais = R.ROTINAS[rid].caca[1]["pista"]["texto"]
    assert linhas == [f"🐾 Você percebe um sinal: {sinais} Anotado no bestiário."]
    assert w["caca"]["vistas"] == ["rotina_praga_cinzario"]
    assert w["eventos"][-1]["tipo"] == "caca" and w["eventos"][-1]["descricao"] == sinais  # o Diário
    chefe = next(i for i in w["inimigos"] if i.get("final"))
    assert int(chefe["vida"]) > 0 and not w["progressoConclusao"].get("pragaVencida")  # antes do ninho
    # Uma vez por espécie: nem os sinais nem o ninho repetem.
    w["progressoConclusao"]["pragaVencida"] = True
    assert caca.depois_da_acao(heroi, w, "Investigo o ninho.", SUCESSO) == []

    db = sqlite3.connect(":memory:")
    db.execute(caca.TABELA)
    caca.registrar(db, "u1", w, 1)
    assert caca.avistadas(db, "u1") == {"rotina_praga_cinzario"}


def test_quem_passa_depressa_investiga_com_teste(monkeypatch):
    _perceber(monkeypatch, 5)
    rid = "rotina-praga-aquarela-e"
    w, heroi = _mundo(rid), _heroi_local()
    w["progressoConclusao"]["origemAchada"] = True
    assert caca.depois_da_acao(heroi, w, "Subo a ladeira.", None) == ["👁️ Algo neste lugar chamou sua atenção. Vale investigar."]
    assert caca.depois_da_acao(heroi, w, "Subo mais.", None) == []  # o aviso vem uma vez
    assert caca.depois_da_acao(heroi, w, "Investigo as pegadas.", {"tipo": "teste", "resultado": "falha"}) == []
    linhas = caca.depois_da_acao(heroi, w, "Investigo as pegadas.", SUCESSO)
    assert linhas and R.ROTINAS[rid].caca[1]["pista"]["texto"] in linhas[0]
    assert w["caca"]["vistas"] == ["rotina_praga_aquarela"]


def test_o_ninho_e_a_segunda_chance_de_quem_nao_leu_os_sinais(monkeypatch):
    _perceber(monkeypatch, 5)
    rid = "rotina-praga-avesso-b"
    w, heroi = _mundo(rid), _heroi_local()
    w["progressoConclusao"]["origemAchada"] = True
    caca.depois_da_acao(heroi, w, "Desço a galeria.", None)  # oferecida, não investigada
    w["progressoConclusao"]["pragaVencida"] = True
    linhas = caca.depois_da_acao(heroi, w, "Examino os casulos do ninho.", SUCESSO)
    assert linhas == [f"🐾 Você percebe um sinal: {R.ROTINAS[rid].caca[0]['pista']['texto']} Anotado no bestiário."]


def test_limiar_sobe_com_o_rank(monkeypatch):
    _perceber(monkeypatch, 13)
    heroi = _heroi_local()
    for rank, sozinho in (("e", True), ("c", True), ("b", False), ("s", False)):  # LIMIAR: E 10, C 13, B 14, S 16
        w = _mundo(f"rotina-praga-metronomo-{rank}")
        w["progressoConclusao"]["origemAchada"] = True
        linhas = caca.depois_da_acao(heroi, w, "Sigo o pó de latão.", None)
        assert linhas[0].startswith("🐾") is sozinho, rank


def test_especie_ja_avistada_usa_a_linha_curta(monkeypatch):
    _perceber(monkeypatch, 20)
    db = sqlite3.connect(":memory:")
    db.execute(caca.TABELA)
    db.execute("INSERT INTO bestiario_avistadas VALUES ('u1', 'rotina_praga_vespera', 1)")
    rid = "rotina-praga-vespera-a"  # outro rank, mesma espécie comum
    w, heroi = _mundo(rid), _heroi_local()
    caca.lembrar(db, "u1", rid, w)
    w["progressoConclusao"]["origemAchada"] = True
    assert caca.depois_da_acao(heroi, w, "Sigo a cera.", None) == ["🐾 Os rastros de sempre: você já conhece estes sinais."]


# --------------------------------------------------------------------------- pela API (missão solo)


@pytest.mark.asyncio
async def test_api_seguir_os_rastros_grava_a_avistada(tmp_path, monkeypatch):
    _perceber(monkeypatch, 20)
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "rotina_praga")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("rotina_praga").id
        rid = "rotina-praga-vespera-e"
        monkeypatch.setattr(R, "oferta_do_dia", lambda *_a, **_k: [R.ROTINAS[rid]])
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": rid})
        assert r.status_code == 200, r.text
        sid = r.json()["id"]
        await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"abertura": True})
        assert caca.avistadas(store._db, uid) == set()
        w = store.saga_memory(uid, sid)["mundo"]
        w["progressoConclusao"] = {**(w.get("progressoConclusao") or {}), "origemAchada": True}
        store.save_world(uid, sid, w)
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"texto": "Sigo a fila de pegadas até o celeiro."})
        assert r.status_code == 200, r.text
        mundo = store.saga_memory(uid, sid)["mundo"]
        assert mundo["caca"]["vistas"] == ["rotina_praga_vespera"]
        assert any(e.get("tipo") == "caca" for e in mundo.get("eventos") or [])
        assert caca.avistadas(store._db, uid) == {"rotina_praga_vespera"}
        assert not (mundo.get("progressoConclusao") or {}).get("pragaVencida")
    app.state.store.close()
