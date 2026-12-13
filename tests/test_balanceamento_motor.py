"""Balanceamento, fase 1: a régua pelo motor das missões (scripts/balanceamento_motor.py)."""

import importlib.util
from pathlib import Path

from app.engine.sheet import CLASSES
from app.techniques import TECNICAS, aprendidas, limite_deck

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("balanceamento_motor", RAIZ / "scripts" / "balanceamento_motor.py")
bm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bm)


def test_ficha_padrao_prepara_so_tecnicas_que_a_ficha_sabe():
    for classe in CLASSES:
        for nivel in bm.NIVEIS.values():
            hero, sheet = bm.ficha_padrao(classe, nivel)
            assert sheet["nivel"] == nivel and sorted(hero.attributes.values())[-1] <= 20
            assert set(sheet["deck"]) <= set(aprendidas(sheet)), (classe, nivel)
            assert len(sheet["deck"]) <= limite_deck(sheet, hero.attributes)
            assert all(TECNICAS[t]["modo"] in {"ataque", "area", "cura"} for t in sheet["deck"])


def test_inimigo_padrao_cresce_com_o_rank():
    vidas = [bm.inimigo_padrao(r)["vida"] for r in bm.NIVEIS]
    cas = [bm.inimigo_padrao(r)["ca"] for r in bm.NIVEIS]
    assert vidas == sorted(vidas) and cas == sorted(cas) and vidas[0] < vidas[-1]


def test_classe_de_tecnica_usa_tecnica_e_luta_e_deterministica():
    hero, sheet = bm.ficha_padrao("grimorista", 9)
    texto, intent = bm.escolher_acao(hero, sheet, bm._mundo(sheet, bm.inimigo_padrao("B")), "Padrão B")
    assert intent["tipo"] == "tecnica" and intent["circulo"] >= 3
    hero, sheet = bm.ficha_padrao("espadachim", 9)
    assert bm.escolher_acao(hero, sheet, bm._mundo(sheet, bm.inimigo_padrao("B")), "Padrão B")[1]["tipo"] == "ataque"
    assert bm.luta("grimorista", "B", "t|1") == bm.luta("grimorista", "B", "t|1")


def test_relatorio_cobre_todas_as_classes_e_ranks():
    dados = bm.relatorio(lutas=1)
    assert set(dados["classes"]) == set(CLASSES)
    texto = bm.markdown(dados)
    assert all(classe in texto for classe in CLASSES) and "Fora da régua" in texto


def test_o_ci_roda_a_regua_do_motor():
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "python scripts/balanceamento_motor.py" in ci
