"""Cartão 74 (QA do Erick, chamada de 22/12 23:42–23:46): Loja → Visuais enxuta no celular.

A tela é medida por scripts/ux/checar-loja-visuais.mjs, que roda no CI em 360, 412 e 1366. Aqui ficam as regras que dá
para provar lendo os arquivos.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
UX = (RAIZ / "static" / "loja-visuais.css").read_text(encoding="utf-8")
INDEX = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
CI = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
BLOCO = re.sub(r"/\*.*?\*/", "", UX.split("Cartão 74 (QA do Erick", 1)[1].split("*/", 1)[1], flags=re.S)


def _regra(seletor: str) -> str:
    for alvo, corpo in re.findall(r"([^{}]+)\{([^{}]*)\}", BLOCO):
        if alvo.strip().split("{")[-1].strip() == seletor:
            return corpo
    raise AssertionError(f"regra não achada: {seletor}")


def test_licenca_abraca_o_texto():
    assert "width: fit-content" in _regra("#loja-dialog > #credito-srd-loja")
    assert "width: fit-content" in _regra("#loja-dialog > #credito-srd-loja > summary")


def test_tipos_de_visual_numa_regua_sem_caixa():
    regua = _regra("#loja-dialog #mesa-filtros.loja-filtros")
    assert "grid-template-columns: repeat(4, minmax(0, 1fr))" in regua
    assert "border" not in regua and "background" not in regua, "Regra 10: a régua não tem caixa"
    filtro = _regra("#loja-dialog #mesa-filtros > .loja-filtro")
    assert "border-radius: 0" in filtro and "min-height: var(--toque)" in filtro


def test_nome_no_topo_da_previa_sem_fileira_embaixo():
    nome = _regra("#loja-dialog #mesa-encaixes .loja-cartao-abrir .loja-cartao-nome")
    assert "position: absolute" in nome and "top: 0.45rem" in nome and "translateX(-50%)" in nome
    assert "aspect-ratio: 4 / 5" in _regra("#loja-dialog #mesa-encaixes .loja-cartao-abrir .loja-miniatura")


def test_moldura_ocupa_o_miolo_do_cartao():
    previa = _regra("#loja-dialog #mesa-encaixes .loja-miniatura > .cosmetico-previa")
    assert "position: absolute" in previa and "inset:" in previa
    assert "height: 100%" in _regra("#loja-dialog #mesa-encaixes .loja-miniatura > .cosmetico-previa > svg")


def test_cache_bust_e_checador_no_ci():
    assert "loja-visuais.css" not in INDEX
    assert "/static/loja-visuais.css?v=1" in (RAIZ / "static" / "app.js").read_text(encoding="utf-8")
    assert (RAIZ / "scripts" / "ux" / "checar-loja-visuais.mjs").exists()
    assert "node scripts/ux/checar-loja-visuais.mjs" in CI
