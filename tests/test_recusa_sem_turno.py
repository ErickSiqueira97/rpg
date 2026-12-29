"""A técnica recusada antes do pagamento não é uma ação executada."""

from test_cartao114a_botao_tecnica_arvore import TECNICA, _clicar, _devota, _luta


def test_recusa_por_pe_preserva_rodada_e_turno_diario():
    res = _clicar(_devota(), _luta(1), TECNICA)
    assert any("PE insuficiente" in linha for linha in res["linhas"])
    assert res["mundo"]["iniciativa"]["rodada"] == 1
    assert res.get("semRodada") and res.get("repetida")
