"""UX-4: telas secundárias (Login, Loja, Perfil, Feedback, Aparência, Ficha e Changelog).

O comportamento no navegador (nada rola de lado nas 4 larguras, painel de Aparência sem cobrir Perfil e
Sair, Discord/VIP sem cobrir a senha no celular, abas e filtros da Loja numa linha) é conferido num Chrome
de verdade por scripts/ux/checar-secundarias.mjs; aqui ficam as regras que dá para provar lendo a
marcação, o CSS e o JS. Nada disto mexe em pagamento: colecao.js e loja.js só desenham.
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome):
    return (STATIC / nome).read_text(encoding="utf-8")


def _bloco(html, inicio, fim):
    i = html.index(inicio)
    return html[i:html.index(fim, i)]


# ------------------------------------------------------------------ Login


def test_login_tem_botao_cheio_contador_e_esqueci_a_senha():
    html = _ler("index.html")
    form = _bloco(html, '<form id="auth-form"', "</form>")
    assert 'id="auth-enviar" class="botao-selo auth-enviar-cheio"' in form
    assert '<output id="usuario-contador"' in form and ">0/24<" in form
    assert "3–24 caracteres" in form
    esqueci = _bloco(form, '<details id="auth-esqueci"', "</details>")
    assert "<summary>Esqueci a senha</summary>" in esqueci
    assert "discord.gg" in esqueci and "nome de usuário" in esqueci
    css = _ler("ux.css")
    assert re.search(r"#auth #auth-form \.auth-enviar-cheio \{[^}]*width: 100%", css)


def test_modo_criar_mostra_contador_e_esconde_esqueci():
    js = _ler("app.js")
    modo = js[js.index("function modoAcesso(modo)"):js.index("function conferirUsuario()")]
    assert 'querySelector("#auth-ajuda-linha").hidden = !criar' in modo
    assert 'querySelector("#auth-esqueci").hidden = criar' in modo
    conferir = js[js.index("function conferirUsuario()"):js.index('document.querySelector("#usuario").addEventListener("input", conferirUsuario);')]
    assert 'contador.textContent = valor.length + "/24"' in conferir


def test_botoes_da_comunidade_vao_para_o_fluxo_no_celular():
    css = _ler("ux.css")
    assert re.search(r"@media \(max-width: 40rem\) \{\s*#auth \.auth-comunidade \{ position: static;", css)


def test_credito_srd_mora_so_nos_creditos_e_changelog_mantem_a_dobra():
    # Cartão 186: no app o crédito SRD é UM só, na folha de Créditos — nada de dobra solta
    # no rodapé, na Loja ou no Bestiário, e nenhum link apontando pra dobra.
    html = _ler("index.html")
    assert "credito-srd" not in html, "index.html sem nenhuma dobra/cópia do crédito SRD"
    assert 'href="#credito-srd"' not in _ler("app.js") and 'href="#credito-srd"' not in _ler("tecnicas.js")
    creditos = _ler("creditos.js")
    assert "System Reference Document 5.2.1" in creditos and "Creative Commons Attribution 4.0" in creditos
    # As páginas avulsas são documentos: a dobra no fim da página continua lá.
    rodape = _bloco(_ler("changelog.html"), "<footer>\n    <details", "</footer>")
    assert "<summary>Licença SRD</summary>" in rodape
    assert "System Reference Document 5.2.1" in rodape and "Creative Commons Attribution 4.0" in rodape


# ------------------------------------------------------------------ Aparência e Feedback


def test_aparencia_em_amostras_e_chips_que_empurram_a_pagina():
    html = _ler("index.html")
    painel = _bloco(html, '<div class="aparencia-painel">', "</details>")
    assert '<select id="tinta" class="select-chips select-amostras">' in painel
    assert '<select id="mesa-qualidade" class="select-chips">' in painel
    assert painel.count("data-curto=") == 7  # 5 da qualidade dos dados + 2 do estilo dos Rankings
    js = _ler("app.js")
    chips = js[js.index("function chipsDoSelect(select)"):js.index('document.querySelectorAll("select.select-chips").forEach(chipsDoSelect);')]
    assert '"amostra-cor"' in chips and "chip.dataset.tinta = opcao.value" in chips
    # Contrato novo (painéis dentro da tela, 22/12): a Aparência NÃO empurra mais a página — o mecanismo
    # --aparencia-altura (JS media o painel e o CSS empurrava a barra com margin-bottom) foi abolido;
    # o painel virou camada ancorada na barra, com teto de altura e rolagem própria, e a página trava atrás.
    assert '"--aparencia-altura"' not in js
    css = _ler("ux.css")
    assert "margin-bottom: calc(var(--aparencia-altura" not in css
    assert ".aparencia-painel { width: min(24rem, calc(100vw - 1rem)); gap: var(--espaco-grupo); max-height: calc(100dvh - 5.5rem); overflow-y: auto; overscroll-behavior: contain; }" in css
    assert "html:has(.barra-superior .aparencia[open]), html:has(.barra-superior .aparencia[open]) body { overflow: hidden; }" in css
    for tinta in ("sepia", "carmim", "violeta", "rosa_antigo"):
        assert f'.amostra-cor[data-tinta="{tinta}"] .amostra-bolinha' in css


def test_feedback_tipo_em_tres_chips_com_os_valores_do_servidor():
    html = _ler("index.html")
    dialogo = _bloco(html, '<dialog id="feedback-dialog"', "</dialog>")
    assert '<select id="feedback-tipo" class="select-chips">' in dialogo
    assert re.findall(r'<option value="(\w+)" data-curto="(\w+)"', dialogo) == [("bug", "Erro"), ("melhoria", "Melhoria"), ("ideia", "Ideia")]
    factory = (STATIC.parent / "app" / "rotas_conta.py").read_text(encoding="utf-8")
    assert 'tipo not in {"bug", "melhoria", "ideia"}' in factory


# ------------------------------------------------------------------ Loja


def test_visuais_sem_saldo_tem_botao_desligado_com_o_quanto_falta():
    # UX5-01 (auditoria de 09/12): sem saldo, "Comprar" ativo parecia possível; agora fica desligado e diz quanto falta.
    colecao = _ler("mesa/colecao.js")
    funcao = colecao[colecao.index("function botaoFaltam(preco, saldo)"):colecao.index("// Confirmação no estilo")]
    assert 'no("button", "loja-cartao-comprar loja-faltam", `Faltam ${falta} `)' in funcao
    # Cartão 304 (Erick, 29/12): a gema do saldo (moeda-diamante.svg), não o losango "◆".
    assert 'gema.src = "/static/art/moeda-diamante.svg";' in funcao and "◆" not in funcao
    assert "b.disabled = true;" in funcao
    assert colecao.count("botoes.append(...botaoFaltam(") == 2
    assert '"Só visual" + (' not in colecao, "o aviso 'Só visual' fica no topo da aba, não em todo cartão"


def test_runas_sem_saldo_diz_quanto_falta_com_saldo_ao_lado_e_filtros_a_vista():
    loja = _ler("loja.js")
    # Auditoria de UX (A11) + cartão 200 (R1): plural e concordância de verdade ("Falta 1 Runa", "Faltam 2 Runas",
    # "Comprar por 2 Runas"); comportamento com 0, 1 e 2 em tests/js/loja-textos.test.mjs.
    assert '"Comprar por " + rotuloRunas(oferta.preco)' in loja and "falta > 0 ? maiuscula(faltamRunas(falta)) :" in loja
    assert "comprar.disabled = jaTem || falta > 0;" in loja
    assert '"loja-saldo-ao-lado"' in loja
    # Cartão 200 (R3): "minha classe" e conjunto à vista, sem filtro escondido atrás de "Mais filtros".
    assert "loja-mais-filtros" not in loja and "extras.append(rotulo, conjunto)" in loja


def test_abas_e_filtros_da_loja_numa_linha_que_rola():
    css = _ler("ux.css")
    assert re.search(r'dialog\.loja\[open\] \.loja-abas,[^{]*\{\s*display: flex; flex-wrap: nowrap; overflow-x: auto', css)
    assert re.search(r"dialog\.loja #mesa-filtros \{ display: flex; flex-wrap: nowrap;[^}]*overflow-x: auto", css)
    assert "dialog.loja .loja-cartao .loja-miniatura { height: 8.5rem; }" in css


# ------------------------------------------------------------------ Perfil


def test_perfil_tem_aba_editar_e_medalhas_com_progresso():
    html = _ler("index.html")
    dialogo = _bloco(html, '<dialog id="perfil-dialog"', "</dialog>")
    assert 'id="perfil-tab-ver"' in dialogo and 'id="perfil-tab-editar"' in dialogo
    assert '<form id="perfil-editar" role="tabpanel" aria-labelledby="perfil-tab-editar" hidden>' in dialogo
    assert dialogo.index('id="perfil-painel-ver"') < dialogo.index('id="perfil-conquistas"') < dialogo.index('id="perfil-editar"')
    duelos = _ler("duelos.js") + _ler("duelo-tela.js") + _ler("perfis.js")
    # UX5-04: a medalha virou um tile com anel de progresso (anelMedalha) e o detalhe abre numa folha.
    assert '"medalha-tile"' in duelos and "function anelMedalha(feito, alvo, letra)" in duelos and "rpgFolha.abrir(" in duelos
    assert "function abaPerfil(qual)" in duelos and '$("#perfil-abas").hidden = !p.voce' in duelos
    assert "fim desta página" not in duelos


# ------------------------------------------------------------------ Ficha da aventura


def test_ficha_mostra_so_o_nivel_atual_e_o_proximo():
    js = _ler("app.js")
    trilha = js[js.index('const track = document.querySelector("#ficha-aventura-trilha");'):]
    trilha = trilha[:trilha.index("\n}\n")]
    assert "entry.nivel === atual || entry.nivel === atual + 1" in trilha
    assert 'item.dataset.posicao = entry.nivel === atual ? "atual" : "proximo"' in trilha
    css = _ler("ux.css")
    assert "#ficha-aventura .atributo-celula > small { display: none; }" in css
    assert re.search(r"#ficha-aventura\.sheet-drawer\[open\] \{[^}]*grid-template-columns: minmax\(0, 1fr\) minmax\(0, 1fr\)", css)


# ------------------------------------------------------------------ Changelog


def test_changelog_em_linha_do_tempo_com_sumario_e_nada_perdido():
    html = _ler("changelog.html")
    versoes = re.findall(r'<li class="changelog-versao" id="(v[\d-]+)">', html)
    assert len(versoes) >= 10
    sumario = _bloco(html, '<nav class="changelog-sumario"', "</nav>")
    assert re.findall(r'href="#(v[\d-]+)"', sumario) == versoes
    assert html.count('<article class="gravura versao-cartao">') == len(versoes)
    datas = re.findall(r'<time datetime="(\d{4}-\d{2}-\d{2})">', html)
    assert datas == sorted(set(datas), reverse=True)
    assert versoes == [f"v{data}" for data in datas]
    assert "2026-12-26" in datas
    assert "2026-12-25" in datas  # Árvore pra todos, voz no Discord, Grimdale (cartão 173)
    assert html.count("<p>") >= 45, "nenhuma novidade some na troca de layout"
    assert "/static/ux.css" in html


def test_changelog_cabe_na_largura_do_celular():
    # Sem minmax(0, 1fr) a coluna do grid crescia até a faixa de datas inteira (1124px) e o texto saía cortado à direita.
    css = _ler("ux.css")
    assert "grid-template-columns: minmax(0, 1fr)" in _bloco(css, ".changelog-corpo {", "}")
    assert "flex-wrap: wrap" in _bloco(css, ".changelog-sumario ol {", "}")
