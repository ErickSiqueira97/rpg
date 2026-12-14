"""Fase B (plano de 14/12): ajudas de tipo do motor, que zeraram os erros do mypy em app/engine/."""

from app.engine.tipos import como_dict, como_lista, pe_atual


def test_como_dict_e_como_lista_devolvem_vazio_novo_quando_o_tipo_nao_bate():
    d = {"a": 1}
    assert como_dict(d) is d and como_dict(None) == {} and como_dict([1]) == {}
    assert como_dict(None) is not como_dict(None)  # cada vazio é um dict novo, para o chamador preencher
    lista = [1]
    assert como_lista(lista) is lista and como_lista(None) == [] and como_lista({"a": 1}) == []


def test_pe_atual_le_o_campo_novo_e_cai_para_energia_nos_saves_antigos():
    assert pe_atual({"pe": 3, "energia": 9}) == 3
    assert pe_atual({"pe": 0, "energia": 9}) == 0  # zero é zero, não "sem campo"
    assert pe_atual({"energia": 4}) == 4
    assert pe_atual({}) == 0
