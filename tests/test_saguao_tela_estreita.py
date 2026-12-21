"""Saguão em tela estreita (até 640 px): a linha de "Seus heróis".

No print da Sasa (janela de ~565 px), o ⋯ do herói descia por cima da fileira de cartões, Perfil e ⋯
não ficavam no eixo de "Novo personagem", o título quebrava em duas linhas no 360 e o cartão
adormecido espremia o texto ao lado de "Manter ativo". A medição no Chrome está no PR; aqui ficam as
regras que dá para provar lendo a marcação e o CSS.
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _bloco_celular():
    css = (STATIC / "ux.css").read_text(encoding="utf-8")
    inicio = css.index('/* Celular: a linha de "Seus heróis" tem a altura de um toque')
    return css[inicio:css.index("\n}\n", inicio)]


def test_linha_de_seus_herois_tem_a_altura_de_um_toque_e_o_titulo_nao_quebra():
    bloco = _bloco_celular()
    assert re.search(r"#lobby \.herois-fila \{[^}]*grid-template-rows: var\(--toque\) auto", bloco)
    assert re.search(r"#lobby \.herois-fila > h2 \{[^}]*margin: 0;[^}]*white-space: nowrap", bloco)


def test_lixeira_do_cartao_tem_alvo_de_toque_e_nao_desce_sobre_o_nome():
    # Limpeza do herói (21/12): a Ficha e o ⋯ saíram dessa linha (a Ficha foi para a barra do herói e apagar virou a
    # lixeira do cartão). A lixeira mora no canto do cartão com o alvo de um toque e o nome reserva esse canto.
    css = (STATIC / "ux.css").read_text(encoding="utf-8")
    assert "hub-cabecalho" not in css and "hub-menu" not in css
    assert re.search(r"#lobby \.card-personagem > button\.ficha-apagar \{[^}]*position: absolute;[^}]*width: var\(--toque\); height: var\(--toque\);", css)
    assert "#lobby .card-personagem > .ficha-info > h3 { padding-right: var(--toque); }" in css


def test_cartao_adormecido_poe_manter_ativo_abaixo_do_texto():
    bloco = _bloco_celular()
    assert re.search(r"\.card-personagem\.adormecido > \.ficha-acoes \{[^}]*grid-row: 2", bloco)
    assert re.search(r"\.card-personagem\.adormecido > \.ficha-info \{ grid-column: 2 / -1; \}", bloco)


def test_novo_personagem_encurta_para_novo_no_celular_estreito_sem_perder_o_nome_acessivel():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert ('<button type="button" id="abrir-ficha" class="botao-contorno" aria-label="Novo personagem">'
            'Novo<span class="abrir-ficha-resto"> personagem</span></button>') in html
    css = (STATIC / "ux.css").read_text(encoding="utf-8")
    assert re.search(r"@media \(max-width: 24rem\) \{\s*#lobby \.herois-fila #abrir-ficha \.abrir-ficha-resto \{ display: none; \}", css)
