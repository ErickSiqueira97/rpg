"""Concentração por herói na mesa (Lote M4, #318, sub-item b).

Antes, a concentração ficava no mundo comum da mesa: a do herói seguinte apagava a do anterior, e quem perdia o
foco podia desfazer o efeito de outro. Agora cada herói sustenta a sua (app/grupo_comum.VITAIS) e os efeitos que
ficam no mundo comum (zona, aliado, condição num inimigo) guardam o dono. Os testes passam pelo ciclo real da mesa:
_visao → motor → _devolver.
"""

from app.engine import concentracao
from app.grupo_comum import SO_DO_HEROI, VITAIS, _devolver, _visao
from test_srd52_magias_m1 import mundo
from test_srd52_magias_m2 import lanca as lanca_c1
from test_srd52_magias_m3 import lanca as lanca_c2

FALHA = lambda _cd, _i: (1, 0, 1)  # noqa: E731 — o d20 que perde a salvaguarda de Vigor
PASSA = lambda _cd, _i: (20, 0, 20)  # noqa: E731


def _heroi() -> dict:
    return {k: v for k, v in mundo().items() if k in VITAIS}


def _mesa(*ids: str) -> dict:
    comum = {k: v for k, v in mundo().items() if k not in VITAIS}
    return {**comum, "grupo": {"herois": {uid: _heroi() for uid in ids}}}


def _age(mesa: dict, uid: str, lancar) -> dict:
    """Uma vez do herói na mesa, como app/grupo_narracao.py: visão dele, motor, volta ao mundo comum."""
    visao = _visao(mesa, mesa["grupo"]["herois"][uid])
    visao["heroiChave"] = uid
    res = lancar(visao)
    _devolver(mesa, uid, res["mundo"], "")
    return res


def _perde_o_foco(mesa: dict, uid: str, dano: int = 12) -> list[str]:
    visao = _visao(mesa, mesa["grupo"]["herois"][uid])
    visao["heroiChave"] = uid
    concentracao.registrar_dano(visao, dano)
    linhas = concentracao.conferir(visao, FALHA)
    _devolver(mesa, uid, visao, "")
    return linhas


def _foco(mesa: dict, uid: str) -> str | None:
    return (mesa["grupo"]["herois"][uid].get("concentracao") or {}).get("tecnica")


def test_a_concentracao_e_de_cada_heroi_e_nao_fica_no_mundo_comum():
    assert set(SO_DO_HEROI) <= set(VITAIS)
    mesa = _mesa("u1", "u2")
    _age(mesa, "u1", lambda w: lanca_c1("uso Bênção do Lume", "fe_bencao_lume", via="fe", world=w))
    _age(mesa, "u2", lambda w: lanca_c1("uso Mau-Olhado no guarda", "rancor_mau_olhado", via="rancor", world=w))
    # A do u2 não apagou a do u1: os dois concentram ao mesmo tempo.
    assert _foco(mesa, "u1") == "fe_bencao_lume" and _foco(mesa, "u2") == "rancor_mau_olhado"
    assert mesa["grupo"]["herois"]["u1"]["bencao"] and mesa["grupo"]["herois"]["u2"]["marcaAlvo"]
    assert not set(SO_DO_HEROI) & set(mesa)
    # Na vez seguinte de cada um, a concentração dele segue viva (antes, sumia na vez do outro).
    for uid in ("u1", "u2"):
        visao = _visao(mesa, mesa["grupo"]["herois"][uid])
        visao["heroiChave"] = uid
        assert concentracao.passar_rodada(visao) == [] and concentracao.atual(visao)


def test_um_perde_o_foco_sem_derrubar_o_do_outro():
    mesa = _mesa("u1", "u2")
    _age(mesa, "u1", lambda w: lanca_c1("uso Bênção do Lume", "fe_bencao_lume", via="fe", world=w))
    _age(mesa, "u2", lambda w: lanca_c1("uso Mau-Olhado no guarda", "rancor_mau_olhado", via="rancor", world=w))
    linhas = _perde_o_foco(mesa, "u1")
    assert any("falha" in linha for linha in linhas) and any("se desfaz" in linha for linha in linhas)
    u1, u2 = mesa["grupo"]["herois"]["u1"], mesa["grupo"]["herois"]["u2"]
    assert "concentracao" not in u1 and not u1.get("bencao")
    assert _foco(mesa, "u2") == "rancor_mau_olhado" and u2["marcaAlvo"]
    # O dano do u1 não pede salvaguarda ao u2.
    assert "_danoConcentracao" not in u2


def test_dois_herois_com_a_mesma_tecnica_de_aliado_e_cada_um_perde_so_o_seu():
    mesa = _mesa("u1", "u2")
    for uid in ("u1", "u2"):
        _age(mesa, uid, lambda w: lanca_c2("uso Arma do Lume", "fe_arma_lume", via="fe", world=w))
    armas = [a for a in mesa["aliados"] if a["tecnica"] == "fe_arma_lume"]
    assert sorted(a["dono"] for a in armas) == ["u1", "u2"]  # a do u2 não substituiu a do u1
    assert _foco(mesa, "u1") == _foco(mesa, "u2") == "fe_arma_lume"
    _perde_o_foco(mesa, "u2")
    assert [a["dono"] for a in mesa["aliados"] if a["tecnica"] == "fe_arma_lume"] == ["u1"]
    assert _foco(mesa, "u2") is None and _foco(mesa, "u1") == "fe_arma_lume"
    visao = _visao(mesa, mesa["grupo"]["herois"]["u1"])
    visao["heroiChave"] = "u1"
    assert concentracao.passar_rodada(visao) == []  # a arma do u1 segue sustentada


def test_condicao_e_zona_de_outro_heroi_nao_sustentam_nem_se_desfazem_com_o_seu_foco():
    from app.engine import condicoes as cond

    mesa = _mesa("u1", "u2")
    guarda = mesa["inimigos"][0]
    cond.aplicar(guarda, "impedido", 3, fonte="u2", magica=True)  # Grilhão de Geada do u2
    mesa["zonaFere"] = {"dados": 1, "lados": 6, "fixo": 0, "tipo": "radiante", "alvos": 2, "cd": 12, "rodadas": 10,
                        "fonte": "Facho Pálido", "dono": "u2"}
    mesa["grupo"]["herois"]["u2"]["concentracao"] = {"tecnica": "magia_facho_palido", "nome": "Facho Pálido", "alvo": ""}
    # O u1 diz que sustenta um Grilhão no mesmo guarda e um Facho: nenhum dos dois é dele.
    for tecnica, alvo in (("magia_prender", "guarda"), ("magia_facho_palido", "")):
        visao = _visao(mesa, mesa["grupo"]["herois"]["u1"])
        visao["heroiChave"] = "u1"
        visao["concentracao"] = {"tecnica": tecnica, "nome": "x", "alvo": alvo}
        assert not concentracao._efeito_vivo(visao, visao["concentracao"])
        concentracao.encerrar(visao, "teste")
        _devolver(mesa, "u1", visao, "")
    assert cond.tem(mesa["inimigos"][0], "impedido") and mesa["zonaFere"]["dono"] == "u2"
    assert _foco(mesa, "u2") == "magia_facho_palido"


def test_mesa_antiga_com_a_concentracao_no_mundo_comum_nao_vaza_e_e_limpa():
    mesa = _mesa("u1", "u2")
    mesa["concentracao"] = {"tecnica": "fe_bencao_lume", "nome": "Bênção do Lume", "alvo": "heroi"}
    mesa["_danoConcentracao"] = [9]
    visao = _visao(mesa, mesa["grupo"]["herois"]["u2"])
    assert "concentracao" not in visao and "_danoConcentracao" not in visao
    _devolver(mesa, "u2", visao, "")
    assert not set(SO_DO_HEROI) & set(mesa)


def test_no_solo_nada_muda():
    res = lanca_c1("uso Bênção do Lume", "fe_bencao_lume", via="fe", world=mundo(inimigos=[]))
    world = res["mundo"]
    assert world["concentracao"]["tecnica"] == "fe_bencao_lume"
    concentracao.registrar_dano(world, 4)
    assert concentracao.conferir(world, PASSA)[-1].endswith("mantém.")
    concentracao.registrar_dano(world, 4)
    concentracao.conferir(world, FALHA)
    assert "concentracao" not in world and not world.get("bencao")
