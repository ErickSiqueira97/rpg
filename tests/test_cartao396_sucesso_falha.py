"""Cartão 396 (QA, 31/12): "rolou 7 contra CD 15 e marcou SUCESSO". O veredito que a mesa mostra nasce do mesmo
cálculo do motor: total < CD é Falha, total ≥ CD é Sucesso, e o resumo é o da rolagem do próprio turno."""

from app.engine.dados import resumo_mecanico
from tests.test_cartao312_falha_avanca import ABORDAGENS, _falhar_em_sequencia, _mundo, _rolar


def _resumo(res):
    return res["mesa"]["resumo"]


def test_total_abaixo_da_cd_e_falha_e_acima_e_sucesso_na_mesa():
    acao, pericia, alvo = ABORDAGENS[0]
    for quer in ("falha", "sucesso"):
        res = _rolar(_mundo(), acao, pericia, alvo, f"396{quer}-", quer=quer)
        rolagem, resumo = res["rolagem"], _resumo(res)
        assert rolagem["resultado"] == quer
        # o rótulo da mesa é o do próprio turno: mesmo d20, total e CD da rolagem resolvida agora
        assert (resumo["natural"], resumo["total"], resumo["cd"]) == (rolagem["usado"], rolagem["total"], rolagem["cd"])
        assert resumo["resultado"] == ("sucesso" if resumo["total"] >= resumo["cd"] else "falha") == quer


def test_terceira_falha_passa_com_custo_mas_a_mesa_mostra_falha():
    """O caso do Bambu e do Sol: a 3ª falha seguida anda a história (cartão 312), mas o dado falhou."""
    *_, terceira = _falhar_em_sequencia(_mundo(), 3)
    rolagem, resumo = terceira["rolagem"], _resumo(terceira)
    assert rolagem["comCusto"] and rolagem["total"] < rolagem["cd"]
    assert rolagem["resultado"] == "sucesso"  # o mundo anda (cartão 312), como antes
    assert resumo["resultado"] == "falha" and resumo["comCusto"] is True
    assert terceira["mundo"]["progressoConclusao"]["registrosExaminados"] is True


def test_resumo_sem_custo_segue_o_resultado_da_rolagem():
    base = {"tipo": "teste", "dados": [7], "usado": 7, "total": 15, "cd": 15, "resultado": "sucesso"}
    assert resumo_mecanico(base)["resultado"] == "sucesso"
    assert "comCusto" not in resumo_mecanico(base)
