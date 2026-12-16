"""Bug 21 do playtest de 15/12 (noite): a Inspiração Heroica igual em todo modo.

Pedir a Inspiração sozinha nunca gasta o turno; a rerrolagem é oferecida depois de uma falha; gasta no grupo e no
duelo, ela não volta na rodada seguinte; no grupo, cada herói tem a própria última rolagem.
"""
from types import SimpleNamespace

from app.engine.acao_testes import pode_rerrolar
from app.grupo_comum import _devolver, _visao
from app.grupo_narracao import _inspiracao_mudou
from app.pvp import _ficha_com_inspiracao, _proxima_vez
from tests.test_bug05_tecnicas import _kong, _mundo
from app.engine.resolve import resolve_action

FALHA = {"tipo": "teste", "resultado": "falha", "usado": 4, "total": 7, "cd": 12, "rotulo": "Percepção"}


def _turno(texto, mundo, sheet_extra=None):
    kong = _kong()
    kong.sheet.update(sheet_extra or {})
    return resolve_action(character=kong, world=mundo, action=texto, intent={"tipo": "nenhum", "intencao": "narrar"},
                          seed="s", mode="missao", profile="normal", abertura=False, now=0)


def test_bug21_inspiracao_sozinha_sem_teste_nao_gasta_o_turno():
    res = _turno("Uso minha inspiração", _mundo(), {"inspiracao": True})
    assert res.get("semRodada") and res.get("rolagem") is None
    assert res["sheet"]["inspiracao"] is True
    assert "continua guardada" in " ".join(res["linhas"])


def test_bug21_rerrolar_depois_da_falha_gasta_e_nao_abre_rodada():
    res = _turno("Uso minha inspiração", _mundo(ultimaRolagem=dict(FALHA)), {"inspiracao": True})
    assert res.get("semRodada") and res["sheet"]["inspiracao"] is False
    assert res["rolagem"]["bonusAplicado"]


def test_bug21_oferta_de_rerrolar_so_com_falha_e_inspiracao():
    assert pode_rerrolar({"inspiracao": True}, {"ultimaRolagem": FALHA})
    assert not pode_rerrolar({"inspiracao": False}, {"ultimaRolagem": FALHA})
    assert not pode_rerrolar({"inspiracao": True}, {"ultimaRolagem": {**FALHA, "resultado": "sucesso"}})
    assert not pode_rerrolar({"inspiracao": True}, {"ultimaRolagem": {**FALHA, "bonusAplicado": True}})


def test_bug21_grupo_guarda_a_ultima_rolagem_de_cada_heroi():
    mundo = {"grupo": {"herois": {"a": {"vida": 10}, "b": {"vida": 10}}}, "inimigos": []}
    visao_a = _visao(mundo, mundo["grupo"]["herois"]["a"])
    visao_a["ultimaRolagem"] = dict(FALHA)
    _devolver(mundo, "a", visao_a, "")
    assert _visao(mundo, mundo["grupo"]["herois"]["a"])["ultimaRolagem"]["resultado"] == "falha"
    assert "ultimaRolagem" not in _visao(mundo, mundo["grupo"]["herois"]["b"])


def test_bug21_grupo_grava_a_inspiracao_gasta_na_ficha():
    ficha = SimpleNamespace(sheet={"inspiracao": True, "nivel": 2})
    assert _inspiracao_mudou(ficha, {"sheet": {"inspiracao": False, "nivel": 2}})
    assert ficha.sheet == {"inspiracao": False, "nivel": 2}
    assert not _inspiracao_mudou(ficha, {"sheet": {"inspiracao": False}})


def test_bug21_duelo_rerrolar_nao_passa_a_vez_e_grava_no_retrato():
    duel = {"round": 3}
    assert _proxima_vez({"semRodada": True}, duel, {"primeiro": 0}, 1) == (1, 3)
    assert _proxima_vez({}, duel, {"primeiro": 0}, 1) == (0, 4)
    snap = {"nome": "Kong", "sheet": {"inspiracao": True}}
    novo = _ficha_com_inspiracao(snap, {"sheet": {"inspiracao": False}})
    assert novo["sheet"]["inspiracao"] is False and snap["sheet"]["inspiracao"] is True
    assert _ficha_com_inspiracao(snap, {"sheet": {"inspiracao": True}}) is None
