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


# ---------------------------------------------------------------- item 3: decisão (d) do Erick, 27/12
from fractions import Fraction  # noqa: E402

from app.pagamentos import PACOTE_BASE, PACOTES, pacotes_publicos  # noqa: E402


def test_vantagem_calculada_da_tabela_de_precos():
    base = PACOTES[PACOTE_BASE]
    assert PACOTE_BASE == "punhado" and base["nome"] == "Punhado"
    avulsos = [p for p in pacotes_publicos() if p["tipo"] == "diamantes"]
    assert [p["id"] for p in avulsos] == ["punhado", "bolsa", "bau", "tesouro"]
    por_diamante_base = Fraction(base["preco_cents"], base["diamantes"])
    for p in avulsos:
        fonte = PACOTES[p["id"]]
        exato_100 = Fraction(fonte["preco_cents"] * 100, fonte["diamantes"])
        # Arredonda para cima: nunca mostra um preço menor que o real.
        assert exato_100 <= p["centsPor100"] < exato_100 + 1
        economia = 1 - Fraction(fonte["preco_cents"], fonte["diamantes"]) / por_diamante_base
        # Arredonda para baixo: nunca promete economia maior que a real.
        assert p["economiaPct"] <= economia * 100 < p["economiaPct"] + 1
    # A tabela de hoje, conferida à mão: R$ 4,90 / 4,76 / 4,53 / 4,16 a cada 100; 0 / 2 / 7 / 15 % a menos.
    assert [(p["centsPor100"], p["economiaPct"]) for p in avulsos] == [(490, 0), (476, 2), (453, 7), (416, 15)]


def test_economia_intacta_e_sem_bonus_na_api():
    # A decisão só muda o que se diz: preço e quantidade (o que o pedido credita) ficam iguais.
    assert {k: (p["diamantes"], p["preco_cents"]) for k, p in PACOTES.items()} == {
        "punhado": (100, 490), "bolsa": (250, 1190), "bau": (550, 2490), "tesouro": (1200, 4990),
        "pro30": (300, 2970), "inicial": (200, 990)}
    assert all("bonus" not in p for p in PACOTES.values())
    for p in pacotes_publicos():
        assert "bonus" not in p and "bônus" not in str(p).lower()
        if p["tipo"] != "diamantes":
            assert "centsPor100" not in p and "economiaPct" not in p


def test_vitrine_mostra_vantagem_e_nao_fala_em_bonus():
    js = _ler("diamantes.js")
    assert "bonus" not in js.lower() and "bônus" not in js.lower()
    assert 'h("p", "dia-vantagem", reais(p.centsPor100) + " a cada 100"' in js
    assert '"\\n" + p.economiaPct + "% abaixo do Punhado"' in js
    assert "white-space: pre-line;" in _ler("gravura.css").split(".gravura .dia-vantagem {", 1)[1].split("}", 1)[0]
