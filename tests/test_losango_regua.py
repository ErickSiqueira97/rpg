"""Cartão 183: o losango ◆ (--marca) é um sinal só — "é seu/conquistado/selecionado", sempre em ouro.
Expandir é a seta ›, marcador de linha é traço, cabeçalho e ⋯ do Amigo ficam sem sinal."""

import re
from pathlib import Path

ESTATICO = Path(__file__).resolve().parent.parent / "static"
CSS = "\n".join((ESTATICO / nome).read_text(encoding="utf-8") for nome in ("gravura.css", "ux.css", "styles.css"))


def test_todo_losango_mascarado_e_ouro():
    for regra in re.findall(r"[^{}]*\{[^{}]*mask: var\(--marca\)[^{}]*\}", CSS):
        cor = re.search(r"(?<![-\w])color: var\(--([\w-]+)\)", regra)
        assert cor and cor.group(1) == "ouro", regra.strip()[:160]


def test_expandir_e_seta_e_marcador_e_traco():
    assert '.gravura details > summary::before {\n  content: "›";' in CSS
    assert '.gravura .inv-lista li::before { content: "– ";' in CSS
    assert "article.gravura h2::before" not in CSS


def test_amigo_sem_losango_no_menu():
    assert ".gravura :is(.menu-mais, .amigo-mais) > summary::before { content: none; display: none; }" in CSS
