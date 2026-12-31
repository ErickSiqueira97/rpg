"""Cartão 388 (Auditoria 108, Loja residual).

R46: cada pacote de Diamantes diz só Diamantes e preço; a conta de vendedor ("R$ 4,76 a cada 100 · 2% abaixo do
Punhado") saiu, e o desconto vira um selo discreto, só no maior pacote.
R48: a caixinha "Só o que minha classe usa" não é mais um alvo de 18×18 px: o rótulo inteiro é clicável, com 44 px.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parent.parent / "static"
DIAMANTES = (STATIC / "diamantes.js").read_text(encoding="utf-8")
LOJA = (STATIC / "loja.js").read_text(encoding="utf-8")
GRAVURA = (STATIC / "gravura.css").read_text(encoding="utf-8")


def _ultima_regra(seletor: str) -> str:
    """Corpo da última regra com este seletor exato (a que vale, com a mesma especificidade)."""
    blocos = re.findall(re.escape(seletor) + r"\s*\{([^}]*)\}", GRAVURA)
    assert blocos, seletor
    return blocos[-1]


# Vitrine de hoje (app/pagamentos.py; conta pinada em tests/test_cartao204_diamantes.py).
VITRINE = {
    "ativo": True,
    "pacotes": [
        {"id": "punhado", "nome": "Punhado", "diamantes": 100, "precoCents": 490, "centsPor100": 490, "economiaPct": 0},
        {"id": "bolsa", "nome": "Bolsa", "diamantes": 250, "precoCents": 1190, "centsPor100": 476, "economiaPct": 2},
        {"id": "bau", "nome": "Baú", "diamantes": 550, "precoCents": 2490, "centsPor100": 453, "economiaPct": 7},
        {"id": "tesouro", "nome": "Tesouro", "diamantes": 1200, "precoCents": 4990, "centsPor100": 416, "economiaPct": 15},
    ],
}

# DOM mínimo: o bastante para a tela de pacotes do diamantes.js montar e ser lida de volta.
SHIM = r"""
class No {
  constructor(tag) { this.tagName = tag.toUpperCase(); this.children = []; this.className = ""; this.atributos = {};
    this._texto = ""; this.disabled = false; }
  set textContent(t) { this._texto = String(t); this.children = []; }
  get textContent() { return this._texto + this.children.map((c) => c.textContent).join(""); }
  append(...nos) { for (const n of nos) this.children.push(typeof n === "string" ? Object.assign(new No("#text"), { _texto: n }) : n); }
  replaceChildren(...nos) { this.children = []; this.append(...nos); }
  setAttribute(k, v) { this.atributos[k] = String(v); }
  getAttribute(k) { return this.atributos[k] ?? null; }
  addEventListener() {}
  get isConnected() { return true; }
}
globalThis.window = globalThis;
globalThis.document = { createElement: (t) => new No(t), createTextNode: (t) => Object.assign(new No("#text"), { _texto: t }) };
"""

LEITOR = r"""
const host = new No("div");
await window.rpgDiamantes.montar(host, { api: async () => VITRINE });
const achar = (n, f, acc = []) => { if (f(n)) acc.push(n); n.children.forEach((c) => achar(c, f, acc)); return acc; };
const cartoes = achar(host, (n) => n.className === "dia-pacote").map((li) => ({
  texto: li.textContent,
  ordem: li.children.map((c) => c.tagName === "IMG" ? "img" : c.tagName === "BUTTON" ? "botao" : c.className),
  selo: (li.children.find((c) => c.className === "dia-desconto") || {}).textContent || "",
  seloOculto: (li.children.find((c) => c.className === "dia-desconto") || { atributos: {} }).atributos["aria-hidden"] || "",
  botao: (li.children.find((c) => c.tagName === "BUTTON") || {}).textContent || "",
  rotulo: (li.children.find((c) => c.tagName === "BUTTON") || { atributos: {} }).atributos["aria-label"] || "",
}));
console.log(JSON.stringify(cartoes));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="node não instalado")
def test_r46_pacote_diz_so_diamantes_e_preco_e_selo_so_no_maior(tmp_path):
    script = tmp_path / "pacotes.mjs"
    script.write_text(SHIM + "const VITRINE = " + json.dumps(VITRINE, ensure_ascii=False) + ";\n"
                      + DIAMANTES + "\n" + LEITOR, encoding="utf-8")
    saida = subprocess.run(["node", str(script)], capture_output=True, text=True, timeout=30)
    assert saida.returncode == 0, saida.stderr
    cartoes = json.loads(saida.stdout.strip().splitlines()[-1])
    assert len(cartoes) == 4
    for c in cartoes:
        # Nenhuma conta de vendedor no cartão.
        assert "a cada 100" not in c["texto"] and "abaixo do" not in c["texto"], c["texto"]
        assert re.search(r"Diamantes", c["texto"]) and c["botao"].startswith("R$"), c
    assert [c["ordem"] for c in cartoes[:3]] == [["img", "dia-nome", "dia-qtd", "botao"]] * 3
    assert [c["selo"] for c in cartoes] == ["", "", "", "15% a menos"]
    assert cartoes[3]["ordem"] == ["img", "dia-nome", "dia-qtd", "dia-desconto", "botao"]
    # O selo é só visual; quem usa leitor de tela ouve o desconto no botão, por extenso.
    assert cartoes[3]["seloOculto"] == "true"
    assert cartoes[3]["rotulo"].endswith(", 15% a menos por Diamante que o Punhado")
    assert all("%" not in c["rotulo"] for c in cartoes[:3])


@pytest.mark.skipif(not shutil.which("node"), reason="node não instalado")
def test_r46_sem_desconto_no_maior_nao_ha_selo(tmp_path):
    vitrine = json.loads(json.dumps(VITRINE))
    for p in vitrine["pacotes"]:
        p["economiaPct"] = 0
    script = tmp_path / "pacotes.mjs"
    script.write_text(SHIM + "const VITRINE = " + json.dumps(vitrine, ensure_ascii=False) + ";\n"
                      + DIAMANTES + "\n" + LEITOR, encoding="utf-8")
    saida = subprocess.run(["node", str(script)], capture_output=True, text=True, timeout=30)
    assert saida.returncode == 0, saida.stderr
    assert all(c["selo"] == "" for c in json.loads(saida.stdout.strip().splitlines()[-1]))


def test_r46_selo_discreto_fora_da_grade():
    assert "dia-vantagem" not in DIAMANTES and "dia-vantagem" not in GRAVURA
    selo = _ultima_regra(".gravura .dia-desconto")
    # Fora da grade do cartão: os botões-preço continuam alinhados na mesma linha.
    assert "position: absolute;" in selo and "pointer-events: none;" in selo
    # Discreto: filete e tinta sépia sobre o papel, nunca a etiqueta carmim cheia.
    assert "border: 1px solid var(--filete);" in selo and "background: var(--papel);" in selo
    assert "carmim" not in selo
    pacote = _ultima_regra(".gravura .dia-pacote")
    assert "position: relative;" in pacote and "grid-template-rows: auto auto auto 1fr;" in pacote


def test_r48_rotulo_inteiro_clicavel_com_44px():
    # O rótulo envolve a caixinha e o texto: tocar em qualquer parte dele marca a caixinha.
    bloco = LOJA.split('const rotulo = P.html("label", "loja-minha-classe");', 1)[1].split("extras.append", 1)[0]
    assert 'rotulo.append(marca, document.createTextNode(" Só o que minha classe usa"));' in bloco
    rotulo = _ultima_regra(".gravura .loja-runas .loja-minha-classe")
    assert "min-height: var(--toque);" in rotulo
    assert "--toque: 2.75rem;" in (STATIC / "styles.css").read_text(encoding="utf-8")  # 44 px
    caixa = _ultima_regra('.gravura .loja-runas .loja-minha-classe input[type="checkbox"]')
    assert "width: 1.5rem;" in caixa and "height: 1.5rem;" in caixa
    assert "cursor: pointer;" in _ultima_regra(".gravura .loja-minha-classe")
