"""UX-5: celular de verdade (360×640 e 412×892), todas as telas.

O comportamento no navegador (nada rola de lado, nenhum modal mais largo que a tela, alvos de 44/48 px,
nenhum texto cortado ou em caixa-alta, "Agir" sempre à vista, bandeja de dados compacta) é conferido num
Chrome de verdade por scripts/ux/checar-celular.mjs, tela por tela, nas duas resoluções. Aqui ficam as
regras que dá para provar lendo o CSS e o JS. Nada disto mexe em regra, motor, dados ou pagamento.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
STATIC = RAIZ / "static"
CSS = ["gravura.css", "styles.css", "ux.css", "mapa.css", "mesa/mesa.css", "celular.css"]


def _ler(nome):
    return (STATIC / nome).read_text(encoding="utf-8")


def _ux5():
    css = _ler("ux.css")
    return css[css.index("UX-5: celular de verdade"):]


def test_nenhum_css_poe_texto_em_caixa_alta():
    for nome in CSS:
        css = re.sub(r"/\*.*?\*/", "", _ler(nome), flags=re.S)
        assert "text-transform: uppercase" not in css, nome
        assert "text-transform:uppercase" not in css, nome


def test_boas_vindas_e_pendencias_so_na_home():
    css = _ux5()
    assert "#lobby:has(#tela-herois[hidden]) #boas-vindas" in css
    assert "#lobby:has(#tela-herois[hidden]) .pendencias:has(.pendencia-continuar)" in css


def test_modais_em_tela_cheia_e_confirmacoes_de_baixo_no_celular():
    css = _ux5()
    cheia = re.search(r"dialog\.perfil:not\(\.confirmar\):not\(\.loja\)\[open\] \{([^}]*)\}", css).group(1)
    assert "inset: 0" in cheia and "width: 100vw" in cheia and "100dvh" in cheia and "max-width: none" in cheia
    folha = re.search(r"dialog\.confirmar\[open\] \{([^}]*)\}", css).group(1)
    assert "inset: auto 0 0 0" in folha and "width: 100vw" in folha and "border-radius: 0.9rem 0.9rem 0 0" in folha
    assert "@keyframes ux-folha-sobe" in css
    # Os dois só valem no celular.
    assert css.index("@media (max-width: 40rem)") < css.index("dialog.perfil:not(.confirmar)")


def test_alvos_de_toque_no_celular():
    css = _ux5()
    assert re.search(r"\.mp-zoom-botao \{ width: 3rem; height: 3rem; \}", css)  # zoom do mapa: 48 px
    assert "details > summary" in css and "min-height: var(--toque)" in css
    assert re.search(r"#ficha-dialog \.etapas-progresso button \{ min-width: var\(--toque\); min-height: var\(--toque\); \}", css)
    assert re.search(r"#ficha-dialog \.atributo button\[data-bonus\] \{ min-width: var\(--toque\); \}", css)
    assert "#grupo-mesa #grupo-voltar { min-height: var(--toque); }" in css
    assert re.search(r"::-webkit-slider-thumb \{[^}]*width: 1\.75rem; height: 1\.75rem", css)


def test_botao_de_som_da_mesa_vence_o_min_width_zero_do_log():
    # gravura.css zera o min-width de tudo em "#jogo #log *" (2 ids); o botão de som precisa de 2 ids.
    assert "#jogo #log *" in _ler("gravura.css")
    css = _ux5()
    assert ":is(#jogo, #grupo-mesa, #duelo) :is(#log, #grupo-log, #duelo-log) .mesa-jogo .mesa-jogo-som" in css


def test_hud_desliza_e_respeita_menos_movimento():
    css = _ux5()
    assert re.search(r"\.barra-pequena > span \{ transition: width 450ms", css)
    reduzido = css[css.index("@media (prefers-reduced-motion: reduce)"):]
    assert "transition: none" in reduzido.split("}")[0]
    js = _ler("app.js")
    corpo = js[js.index("const anterior = hudAnterior[tipo];"):js.index("const hudAnterior = {};")]
    assert "anterior / Math.max(1, maximo)" in corpo
    assert "requestAnimationFrame(() => requestAnimationFrame(" in corpo


def test_status_do_jogo_e_notificacao_no_canto_inferior():
    # 22/12 (QA do Erick no computador): o recado do jogo não ganha mais uma linha no topo — é a
    # notificação fixa do canto inferior direito, que some sozinha em 5 s. No celular com o lobby
    # aberto ela nasce acima da barra fixa de abas. O canto é UMA constante no app.js.
    css = _ler("gravura.css")
    assert "#status { position: fixed; bottom: 1rem;" in css
    assert '#status[data-canto="direita"] { right: 1rem; }' in css
    assert "body:has(#lobby:not([hidden])) #status { bottom: calc(4.6rem" in css
    js = _ler("app.js")
    assert 'const STATUS_CANTO = "direita";' in js and "const STATUS_DURACAO_MS = 5000;" in js
    assert "statusTimer = setTimeout(() => say(\"\"), STATUS_DURACAO_MS);" in js


def test_verificador_de_celular_cobre_as_telas_e_as_duas_resolucoes():
    js = (RAIZ / "scripts/ux/checar-celular.mjs").read_text(encoding="utf-8")
    assert "360x640" in js and "412x892" in js
    for estado in ["login", "criar-conta", "herois", "saga", "aventuras", "duelos", "grupo", "amigos",
                   "mochila", "tecnicas", "missao", "treino", "loja", "perfil", "perfil-editar", "feedback",
                   "aparencia", "changelog", "jogo", "jogo-diario", "jogo-mapa", "jogo-ficha",
                   "jogo-inventario", "jogo-abandonar", "jogo-dados", "grupo-mesa", "duelo",
                   "criacao-1", "criacao-5"]:
        assert re.search(r'(^|[\s{,])("' + re.escape(estado) + r'"|' + re.escape(estado) + r')\s*:', js, re.M), estado
    assert "Não verificado" in js
