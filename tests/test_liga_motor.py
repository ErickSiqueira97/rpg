"""Liga Ranqueada (Painel de Rankings, Fase 0): a conta pura dos Fragmentos, sem banco."""

import pytest

from app.engine import liga as m

T = 1_900_000_000


def _em(liga, divisao=0, fragmentos=0, **resto):
    return {**m.novo_estado(), "liga": liga, "divisao": divisao, "fragmentos": fragmentos, "partidasNaLiga": 10, **resto}


def _jogar(estado, *resultados, t=T):
    eventos = []
    for r in resultados:
        estado, ev = m.aplicar(estado, r, t)
        eventos.append(ev)
    return estado, eventos


def test_tabela_aprovada_48_ate_lendas():
    assert [x[2] for x in m.LIGAS] == [2, 3, 3, 4, 4, 0]
    assert m.base_da_liga(m.LENDAS) == 48
    assert [x[1] for x in m.LIGAS] + [m.TRONO[1]] == ["Recruta da Guilda", "Andarilho dos Mundos", "Guardião das Fendas",
                                                     "Veterano da Guilda", "Mestre de Mesa", "Lendas Vivas", "Trono Vazio"]


def test_sobe_de_divisao_e_de_liga_na_hora():
    e, ev = _jogar(m.novo_estado(), "vitoria", "vitoria")
    assert (e["liga"], e["divisao"], e["fragmentos"]) == (0, 1, 0) and ev[-1]["subiu"] == "divisao"
    e, ev = _jogar(e, *["vitoria"] * 4)
    assert (e["liga"], e["divisao"], e["fragmentos"]) == (1, 0, 0) and ev[-1]["subiu"] == "liga"
    assert e["partidasNaLiga"] == 0 and m.escada(e) == 6 and e["total"] == 6


def test_cai_de_divisao_com_a_barra_cheia_menos_1():
    e, ev = _jogar(_em(2, divisao=1), "derrota")
    assert (e["liga"], e["divisao"], e["fragmentos"]) == (2, 0, 2) and ev[0]["caiu"] == "divisao" and ev[0]["delta"] == -1


def test_cai_de_liga_sem_chegada_protegida():
    e, ev = _jogar(_em(3), "derrota")
    assert (e["liga"], e["divisao"], e["fragmentos"]) == (2, 2, 2) and ev[0]["caiu"] == "liga"
    assert e["partidasNaLiga"] == m.CHEGADA_PROTEGIDA  # quem cai não ganha chegada protegida na de baixo


def test_chegada_protegida_nas_3_primeiras_partidas():
    e = _em(1, partidasNaLiga=0)
    e, ev = _jogar(e, "derrota", "derrota", "derrota")
    assert (e["liga"], e["divisao"], e["fragmentos"]) == (1, 0, 0)
    assert [x["protecao"] for x in ev] == ["chegada"] * 3 and all(x["delta"] == 0 for x in ev)
    assert e["escudos"] == 1  # as 3 derrotas jogadas até o fim deram um escudo
    e, ev = _jogar(e, "derrota", "derrota")
    assert ev[0]["escudo"] == "usou" and e["liga"] == 0 and ev[1]["caiu"] == "liga"


def test_recruta_protegido_e_nao_gasta_escudo():
    e, ev = _jogar(_em(0, divisao=1, fragmentos=1, escudos=1), "derrota")
    assert (e["divisao"], e["fragmentos"], e["escudos"]) == (1, 1, 1) and ev[0]["protecao"] == "recruta" and e["total"] == 0
    assert e["derrotas"] == 1


def test_escudo_a_cada_3_partidas_maximo_2_e_gasto_na_derrota():
    e = _em(2, fragmentos=1)
    e, ev = _jogar(e, "vitoria", "derrota", "vitoria")
    assert e["escudos"] == 1 and ev[-1]["escudo"] == "ganhou" and e["barraEscudo"] == 0
    e, _ = _jogar(e, *["vitoria"] * 6)
    assert e["escudos"] == 2  # máximo
    antes = m.escada(e)
    e, ev = _jogar(e, "derrota")
    assert e["escudos"] == 1 and ev[0]["escudo"] == "usou" and m.escada(e) == antes and ev[0]["delta"] == 0


def test_abandono_tira_sempre_ignora_escudo_e_zera_a_barrinha():
    e, ev = _jogar(_em(0, fragmentos=1, escudos=2, barraEscudo=2), "abandono")
    assert e["fragmentos"] == 0 and e["escudos"] == 2 and e["barraEscudo"] == 0 and ev[0]["delta"] == -1 and e["abandonos"] == 1
    e, ev = _jogar(_em(2, partidasNaLiga=0), "abandono")  # nem a chegada protege
    assert e["liga"] == 1 and ev[0]["caiu"] == "liga"


def test_lendas_vivas_conta_o_total_e_cai_para_mestre_i_com_3():
    e, ev = _jogar(_em(4, divisao=2, fragmentos=3), "vitoria")
    assert e["liga"] == m.LENDAS and e["fragmentos"] == 0 and ev[0]["subiu"] == "liga" and m.escada(e) == 48
    assert m.faltam(e) is None and m.nome_da_posicao(e) == "Lendas Vivas"
    e, _ = _jogar(e, *["vitoria"] * 5)
    assert m.escada(e) == 53
    e, ev = _jogar(_em(m.LENDAS), "derrota")
    assert (e["liga"], e["divisao"], e["fragmentos"]) == (4, 2, 3) and ev[0]["caiu"] == "liga"


def test_decaimento_so_no_topo_semana_a_semana_com_piso():
    e = _em(m.LENDAS, fragmentos=2, ultimaRanqueada=T)
    assert m.decair(e, T + 6 * 86400)[1] == []
    e1, ev = m.decair(e, T + 7 * 86400)
    assert e1["fragmentos"] == 1 and len(ev) == 1 and ev[0]["em"] == T + m.SEMANA
    assert m.decair(e1, T + 8 * 86400)[1] == []  # idempotente
    e3, ev = m.decair(e1, T + 30 * 86400)
    assert e3["fragmentos"] == 0 and len(ev) == 1 and e3["liga"] == m.LENDAS  # para em 0, não cai de liga
    nao_topo = _em(4, fragmentos=3, ultimaRanqueada=T)
    assert m.decair(nao_topo, T + 60 * 86400)[1] == []
    e4, _ = m.aplicar(e3, "vitoria", T + 31 * 86400)
    assert e4["decaimentos"] == 0  # partida nova recomeça a contagem


def test_chegou_em_marca_quem_chegou_primeiro():
    e, _ = _jogar(m.novo_estado(), "vitoria", t=T)
    assert e["chegouEm"] == T
    e2, _ = m.aplicar(_em(2, escudos=1), "derrota", T + 5)
    assert e2["chegouEm"] == 0  # escudo: a posição não mudou


def test_aplicar_nao_muda_o_estado_recebido_e_recusa_resultado_estranho():
    e = m.novo_estado()
    m.aplicar(e, "vitoria", T)
    assert e == m.novo_estado()
    with pytest.raises(ValueError):
        m.aplicar(e, "empate", T)


def test_proxima_posicao_sobe_divisao_depois_liga_e_some_nas_lendas():
    assert m.proxima_posicao({"liga": m.RECRUTA, "divisao": 0}) == m.nome_da_posicao({"liga": m.RECRUTA, "divisao": 1})
    assert m.proxima_posicao({"liga": 2, "divisao": 2}) == m.nome_da_posicao({"liga": 3, "divisao": 0})
    assert m.proxima_posicao({"liga": m.LENDAS, "divisao": 0}) is None


def test_faltam_nunca_negativo_quando_ja_passou_da_divisao():
    """Cartão 203: estado gravado com a barra estourada (27/2 no Recruta) dava "faltam −25"."""
    for frag in (2, 27):
        assert m.faltam(_em(m.RECRUTA, fragmentos=frag)) is None
    assert m.faltam(_em(m.RECRUTA, fragmentos=1)) == 1
