"""Decisão 4 da Fase 1d: custo base no catálogo, "você paga 1 PE (reserva marcial)" e "Outras Vias" em cinza."""
from pathlib import Path

from app.techniques import estado_tecnicas

MARCIAL = {"classeId": "guerreiro", "nivel": 3, "viaId": "aura", "reserva": "marcial"}


def test_catalogo_mostra_o_custo_base_e_o_que_a_reserva_marcial_paga():
    linhas = {t["nome"]: t for t in estado_tecnicas(MARCIAL, {"forca": 14})["tecnicas"]}
    pele = linhas["Pele de Ferro"]
    assert pele["custoBase"] == 2 and pele["custoPe"] == 1
    assert pele["custoNota"] == "você paga 1 PE (reserva marcial)"


def test_custo_igual_nao_tem_nota():
    sheet = {"classeId": "mago", "nivel": 3, "viaId": "grimorio", "reserva": "arcana"}
    for t in estado_tecnicas(sheet, {"intelecto": 16})["tecnicas"]:
        if t["custoPe"] == t["custoBase"]:
            assert t["custoNota"] == ""


def test_outras_vias_deixa_lanca_de_luz_encontravel():
    estado = estado_tecnicas(MARCIAL, {"forca": 14})
    outras = {t["nome"]: t for t in estado["outrasVias"]}
    assert "Lança de Luz" in outras and outras["Lança de Luz"]["estado"] == "outra_via"
    proprias = {t["id"] for t in estado["tecnicas"] + estado["semPergaminho"]}
    assert not proprias & {t["id"] for t in estado["outrasVias"]}


def test_tela_mostra_outras_vias_em_cinza_na_busca():
    js = Path("static/tecnicas.js").read_text(encoding="utf-8")
    assert '"Outras Vias"' in js and 'item.style.filter = "grayscale(1)"' in js and "t.custoNota" in js
