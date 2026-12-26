"""Cartão 200 (R2 da varredura da Loja): a descrição do item é frase de jogo, sem "do SRD 5.2".

O crédito do SRD 5.2.1 tem lugar próprio (rodapé, Loja e Bestiário, PR #257); na primeira linha do
detalhe de cada arma, armadura e acessório ele lia como texto cru de sistema.
"""

from app.items import ITEMS, catalogo_publico


def test_nenhuma_descricao_do_catalogo_cita_o_srd():
    com_srd = sorted(k for k, item in ITEMS.items() if "SRD" in item.get("descricao", ""))
    assert com_srd == []
    publico = catalogo_publico()
    itens = publico.get("itens", publico) if isinstance(publico, dict) else publico
    texto = str(itens)
    assert "do SRD 5.2" not in texto


def test_armas_e_armaduras_comuns_tem_frase_de_jogo():
    assert ITEMS["azagaia"]["descricao"].startswith("Arma para o golpe de perto.")
    assert ITEMS["arco_curto"]["descricao"].startswith("Arma para acertar de longe.")
    assert ITEMS["acolchoada"]["descricao"] == "Armadura leve: protege sem prender os movimentos."
    assert ITEMS["placas"]["descricao"] == "Armadura pesada: a proteção vem toda dela, não da agilidade."
    assert ITEMS["anel_resistencia_fogo"]["descricao"] == "Anel encantado que protege do fogo."


def test_via_engenho_na_arvore_fala_de_armas_de_fogo_sem_srd():
    # Resíduo da mesma varredura (mesa, 26/12): o painel da Via Engenho na Árvore dizia "armas de fogo do SRD.".
    from app.arvore_tela import SOBRE_AS_VIAS

    assert SOBRE_AS_VIAS["engenho"]["regra"] == "Cargas por descanso curto; armas de fogo."
    assert not [via for via, texto in SOBRE_AS_VIAS.items() if "SRD" in str(texto)]
