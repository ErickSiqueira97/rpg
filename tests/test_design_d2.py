"""Fase D2 do design: simetria do lobby, do hub, da Mochila e da criação livre (regras em
docs/ux/sistema-de-design.md). A medida na tela, em 360×640 e 412×892, está em scripts/ux/checar-d2.mjs;
aqui ficam as regras que o CSS, o HTML e o JS precisam manter."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
HTML = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
JS = (RAIZ / "static" / "app.js").read_text(encoding="utf-8")
CSS = (RAIZ / "static" / "ux.css").read_text(encoding="utf-8")
D2 = CSS.split("Fase D2 — simetria do lobby")[1]


def test_barra_de_cima_sem_sinal_e_com_a_mesma_altura():
    # D3: a mesma regra vale para a barra de cima em todas as telas (lobby e missão).
    # Cartão 183: o losango saiu dos dois botões (◆ só marca o que é seu); os dois ficam iguais, sem sinal.
    assert "body > .barra-superior .botao-loja::before,\nbody > .barra-superior .aparencia > summary::before { content: none; display: none; }" in D2
    assert "min-height: var(--botao-altura)" in D2.split(".barra-superior .aparencia > summary {")[1].split("}")[0]


def test_topo_perfil_sair_changelog_no_padrao_secundario_e_titulo_inteiro():
    regra = D2.split('#lobby .topo > :is(#abrir-perfil, #sair, a[href="/changelog"]) {')[1].split("}")[0]
    assert "min-height: var(--botao-altura)" in regra and "border: 1px solid var(--carmim)" in regra
    celular = D2.split("#lobby .topo { grid-template-columns: repeat(3, minmax(0, 1fr))")[1].split("\n}\n")[0]
    assert "white-space: normal; overflow: visible; text-overflow: clip;" in celular


def test_novo_personagem_inteiro_e_ficha_do_heroi_com_o_peso_das_abas():
    assert "#lobby .herois-fila #abrir-ficha .abrir-ficha-resto { display: inline; }" in D2
    # Limpeza do herói (21/12): a Ficha saiu do canto do painel e entrou na barra, com a mesma regra das abas.
    assert '#lobby #hub > .abas-pilula.hub-barra :is([role="tab"], .hub-barra-acao), #loja-dialog' in D2
    assert "hub-cabecalho-acoes" not in D2
    assert "#lobby .herois-fila #abrir-ficha { width: 100%; min-height: var(--botao-altura)" in D2


def test_pendencias_sem_reticencias_e_barra_na_largura_do_botao():
    assert "#lobby .pendencias .pendencia-continuar p { white-space: normal; overflow: visible; text-overflow: clip; }" in D2
    assert "#lobby .pendencia-continuar .continuar-barra { max-width: none; width: 100%; }" in D2
    assert "#lobby .pendencias .pendencia-continuar .botao-selo { width: 100%;" in D2


def test_abas_do_hub_com_vaos_iguais_e_sublinhado_no_texto():
    assert '#lobby #hub > .hub-barra { display: flex; justify-content: space-between;' in D2
    assert "text-decoration: underline 2px var(--carmim)" in D2


def test_mochila_simetrica():
    assert "#lobby .inventario .inv-grade { grid-auto-rows: 1fr; align-items: stretch; }" in D2
    rotulo = D2.split("#cidade-inventario .inv-palco .inv-espaco-rotulo {")[1].split("}")[0]
    assert "overflow: hidden" in rotulo and "overflow-wrap: anywhere" in rotulo and "max-height: 2.2em" in rotulo
    assert ".inv-fio:not(.inv-fio-ativo):not(.inv-fio-foco) { display: none; }" in D2
    assert "#cidade-inventario .inv-palco[data-boneco=\"pe\"] .inv-ampliar { width: 100%;" in D2


def test_criacao_rodape_um_primario_e_um_secundario_sem_cancelar_repetido():
    assert "#ficha .colofao #fechar-ficha { display: none; }" in D2
    assert 'id="fechar-ficha-topo"' in HTML  # o × do topo continua fechando
    regra = D2.split("#ficha .colofao > :is(#criar-rapido, #confirmar-ficha, #etapa-voltar):not([hidden]) {")[1].split("}")[0]
    assert "flex: 1 1 0" in regra and "min-height: var(--botao-altura)" in regra


def test_criacao_etapas_em_algarismos_arabicos():
    numerais = re.findall(r'<span class="numeral">([^<]+)</span>', HTML)
    assert numerais == ["1", "2", "3", "4", "5"]
    assert re.findall(r'<p class="etapa-contador">([^<]+)</p>', HTML) == [f"Etapa {n} de 5" for n in range(1, 6)]


def test_criacao_descricoes_inteiras_e_arquetipo_diz_raca_e_classe():
    assert "-webkit-line-clamp: unset; line-clamp: none; overflow: visible;" in D2
    assert 'id="arquetipo-traz"' in HTML
    traz = JS.split("function atualizarArquetipoTraz()")[1].split("\n}\n")[0]
    assert '"Com este arquétipo: raça " + raca + ", classe " + classe' in traz
    assert '["#raca", "#classe", "#origem-id"].forEach((id) => document.querySelector(id).addEventListener("change", atualizarArquetipoTraz));' in JS
    assert 'rows="3"' in HTML.split('id="conceito"')[1].split(">")[0]


def test_nomes_quebram_entre_palavras():
    assert ".perfil .perfil-cabecalho h2, .resumo-nome, .gravura .revisao-nome," in D2
    assert "overflow-wrap: break-word; word-break: normal;" in D2
