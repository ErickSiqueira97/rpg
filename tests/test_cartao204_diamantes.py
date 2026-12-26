"""Cartão 204 (aba Diamantes): botão desligado liso e um só padrão de compra."""

from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def _bloco_desabilitado() -> str:
    ux = _ler("ux.css")
    return ux.split(":is(body, #_ #_ #_) :is(.botao-selo, .botao-contorno):disabled {", 1)[1].split("}", 1)[0]


def test_desabilitado_global_sem_zebrado():
    bloco = _bloco_desabilitado()
    assert "gradient" not in bloco
    assert "background: color-mix(in srgb, var(--tinta) 6%, var(--papel));" in bloco
    assert "cursor: not-allowed" in bloco
    # Nenhum outro botão do jogo volta a usar estampa listrada.
    for nome in ("ux.css", "gravura.css", "styles.css", "celular.css"):
        assert "repeating-linear-gradient(135deg" not in _ler(nome), nome


def test_pacote_inicial_compra_com_contorno_e_etiqueta():
    js = _ler("diamantes.js")
    inicial = js.split('const inicial = v.pacotes.find((p) => p.tipo === "inicial");', 1)[1].split("return caixa;", 1)[0]
    assert 'botao("Comprar o " + inicial.nome, "botao-contorno"' in inicial
    assert "botao-selo" not in inicial
    assert 'h("span", "dia-etiqueta", "Inicial")' in inicial
    destaques = js.split("function destaques(", 1)[1].split("function telaPacotes(", 1)[0]
    assert "botao-selo" not in destaques
    css = _ler("gravura.css")
    assert ".gravura .dia-inicial { position: relative; }" in css
    assert ".gravura .dia-etiqueta { position: absolute; top: 0; right: 0;" in css
