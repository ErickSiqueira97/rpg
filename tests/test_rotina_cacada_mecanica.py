"""Moldes de rotina: a Caçada ganha rastros em dois tempos (docs/fases/fase-rotina-cacada.md).

Cada contrato de caçada declara em `caca` a própria criatura caçada em duas pistas no marco do rastro: os sinais
frescos e o rastro que esquenta depois do marco. Perceber marca a criatura como avistada antes do encontro.
"""

from types import SimpleNamespace

import pytest

from app import caca, cacada
from app.bestiario import criatura_do_inimigo
from app.rotina import CACADAS, MODELO_CACADA, ROTINAS

MARCO = "rastroAchado"


def _cid(script) -> str:
    return script.final_enemy[0].removeprefix(cacada.PREFIXO_INIMIGO)


def test_todas_as_cacadas_do_quadro_tem_rastros_da_propria_criatura():
    cacadas = [s for s in ROTINAS.values() if s.id.startswith("rotina-caca-")]
    assert len(cacadas) == len(CACADAS) == len(cacada.criaturas()) > 0
    marcos = {m[0] for m in MODELO_CACADA[4]}
    for script in cacadas:
        pistas = caca.do_roteiro(script.id)
        assert len(pistas) == 2, script.id
        especie = cacada.inimigo_id(_cid(script))
        assert especie == script.final_enemy[0]
        assert {p["especie"] for p in pistas} == {especie}, script.id
        assert criatura_do_inimigo({"id": especie}) is not None, script.id
        for p in pistas:
            assert p["pista"]["onde"] == MARCO and MARCO in marcos
            assert p["pista"]["texto"].strip()


def test_os_dois_tempos_na_ordem_que_o_motor_precisa():
    for script in CACADAS.values():
        esquenta, frescos = caca.do_roteiro(script.id)
        assert esquenta["pista"]["condicao"] == f"apos_marco:{MARCO}"
        assert frescos["pista"]["condicao"] == "qualquer"
        ficha = cacada.criaturas()[_cid(script)]
        assert frescos["pista"]["texto"].startswith(ficha["pista"])
        assert "inequívocos" in esquenta["pista"]["texto"]
        # Como no importador: a pista é o sinal, não o nome da criatura.
        for p in (esquenta, frescos):
            assert ficha["nome"].lower() not in p["pista"]["texto"].lower(), script.id
            assert _cid(script).replace("_", " ") not in p["pista"]["texto"].lower(), script.id


def test_nenhuma_outra_rotina_ganha_caca_por_acidente():
    # A Caçada é o molde da caça; a Praga ganhou caça com rastros DE PROPÓSITO
    # no #339 (mergeado na main) — os dois são desenho, o resto é acidente.
    outras = [s for s in ROTINAS.values()
              if not s.id.startswith(("rotina-caca-", "rotina-praga-"))]
    assert len(outras) == 90
    assert [s.id for s in outras if s.caca] == []


def test_beats_tratam_rastrear_como_o_jogo():
    script = next(iter(CACADAS.values()))
    assert "Rastrear é o contrato" in script.beats[1]
    assert "o rastro esquenta" in script.beats[2]
    assert [m[0] for m in script.markers] == ["rastroAchado", "criaturaVencida", "destinoDoCovil"]


# --------------------------------------------------------------------------- o motor percebe nos dois tempos


@pytest.fixture
def no_ponto_do_rastro(monkeypatch):
    import app.mapas

    monkeypatch.setattr(app.mapas, "ponto_do_local", lambda _rid, local: {"id": f"obj-{MARCO}"} if local == MARCO else None)


def _mundo(script, local=MARCO, marcos=None):
    return {"roteiroId": script.id, "local": local, "vida": 10, "progressoConclusao": dict(marcos or {})}


def _heroi():
    return SimpleNamespace(sheet={"nivel": 1})


def test_olho_bom_le_os_sinais_frescos_e_avista_antes_do_encontro(monkeypatch, no_ponto_do_rastro):
    monkeypatch.setattr(caca, "percepcao_passiva", lambda *_a: 30)
    script = next(iter(CACADAS.values()))
    _esquenta, frescos = caca.do_roteiro(script.id)
    mundo = _mundo(script)
    linhas = caca.depois_da_acao(_heroi(), mundo, "sigo em frente", None)
    assert linhas == [f"🐾 Você percebe um sinal: {frescos['pista']['texto']} Anotado no bestiário."]
    assert mundo["caca"]["vistas"] == [script.final_enemy[0]]
    # Depois do marco, a criatura já foi avistada: o motor não repete.
    mundo["progressoConclusao"][MARCO] = True
    assert caca.depois_da_acao(_heroi(), mundo, "sigo em frente", None) == []


def test_quem_perdeu_os_sinais_frescos_le_o_rastro_que_esquenta(monkeypatch, no_ponto_do_rastro):
    monkeypatch.setattr(caca, "percepcao_passiva", lambda *_a: 1)
    script = next(iter(CACADAS.values()))
    esquenta, _frescos = caca.do_roteiro(script.id)
    mundo = _mundo(script)
    assert caca.depois_da_acao(_heroi(), mundo, "sigo em frente", None) == [
        "👁️ Algo neste lugar chamou sua atenção. Vale investigar."]
    assert mundo["caca"]["vistas"] == []
    mundo["progressoConclusao"][MARCO] = True
    sucesso = {"tipo": "teste", "resultado": "sucesso"}
    linhas = caca.depois_da_acao(_heroi(), mundo, "rastreio as marcas até o covil", sucesso)
    assert linhas == [f"🐾 Você percebe um sinal: {esquenta['pista']['texto']} Anotado no bestiário."]
    assert mundo["caca"]["vistas"] == [script.final_enemy[0]]


def test_o_rastro_que_esquenta_so_vale_depois_do_marco(monkeypatch, no_ponto_do_rastro):
    monkeypatch.setattr(caca, "percepcao_passiva", lambda *_a: 30)
    script = next(iter(CACADAS.values()))
    esquenta, _frescos = caca.do_roteiro(script.id)
    longe = _mundo(script, local="entrada", marcos={MARCO: True})
    linhas = caca.depois_da_acao(_heroi(), longe, "sigo em frente", None)
    assert linhas == [f"🐾 Você percebe um sinal: {esquenta['pista']['texto']} Anotado no bestiário."]
    # Longe do rastro e antes do marco, nada.
    assert caca.depois_da_acao(_heroi(), _mundo(script, local="entrada"), "sigo em frente", None) == []
