"""Catálogo do SRD 5.2.1 em data/srd52 (app/srd.py): completo, com atribuição e só para consulta."""

import json
from pathlib import Path

import pytest

from app import srd

RAIZ = Path(__file__).resolve().parents[1]


def test_manifesto_bate_com_os_arquivos():
    tipos = srd.tipos()
    assert len(tipos) == 25
    assert {"spells", "magic-items", "monsters", "equipment", "conditions", "classes", "feats"} <= set(tipos)
    for tipo in tipos:
        en = json.loads((srd.PASTA / "en" / f"{tipo}.json").read_text(encoding="utf-8"))
        pt = json.loads((srd.PASTA / "pt-BR" / f"{tipo}.json").read_text(encoding="utf-8"))
        assert len(en) == srd.manifesto()["tipos"][tipo]["registros"]
        assert {r["index"] for r in pt} <= {r["index"] for r in en}, tipo


def test_contagens_do_srd():
    tipos = srd.manifesto()["tipos"]
    assert tipos["spells"]["registros"] == 339
    assert tipos["monsters"]["registros"] == 341
    assert tipos["magic-items"]["registros"] == 277


def test_atribuicao_cc_by_registrada():
    texto = srd.atribuicao()
    assert texto.startswith("This work includes material from the System Reference Document 5.2.1")
    assert "https://creativecommons.org/licenses/by/4.0/legalcode" in texto
    assert texto in (srd.PASTA / "ATRIBUICAO.md").read_text(encoding="utf-8")
    assert "data/srd52/" in (RAIZ / "LICENSES-ASSETS.md").read_text(encoding="utf-8")
    assert (srd.PASTA / "LICENSE-5e-bits.txt").read_text(encoding="utf-8").startswith("MIT License")


def test_traducao_por_cima_do_ingles():
    muralha = srd.buscar("spells", "wall-of-ice")
    assert muralha["name"] == "Muralha de Gelo"
    assert muralha["level"] == 6  # campo sem tradução vem do inglês
    assert muralha["damage"]["damage_type"]["name"] == "Frio"
    assert muralha["damage"]["damage_at_slot_level"] == {"6": "10d6"}
    assert srd.buscar("spells", "wall-of-ice", "en")["name"] == "Wall of Ice"


def test_quem_mexe_no_resultado_nao_estraga_o_catalogo():
    srd.buscar("spells", "fireball")["name"] = "outra coisa"
    srd.carregar("spells", "en")[0]["name"] = "outra coisa"
    assert srd.buscar("spells", "fireball", "en")["name"] == "Fireball"
    assert srd.carregar("spells", "en")[0]["name"] == "Acid Arrow"
    assert srd.buscar("spells", "fireball")["name"] != "outra coisa"


def test_registro_sem_traducao_fica_em_ingles(monkeypatch):
    monkeypatch.setattr(srd, "_arquivo", lambda idioma, tipo: (
        ({"index": "a", "name": "A"}, {"index": "b", "name": "B"}) if idioma == "en" else ({"index": "a", "name": "Á"},)))
    assert [r["name"] for r in srd.carregar("spells")] == ["Á", "B"]


def test_mesclar_lista_de_tamanho_diferente_troca_inteira():
    assert srd._mesclar({"x": [1, 2], "y": 1}, {"x": [3], "z": 2}) == {"x": [3], "y": 1, "z": 2}
    assert srd._mesclar([{"a": 1, "b": 2}], [{"a": 9}]) == [{"a": 9, "b": 2}]


def test_busca_que_nao_acha_e_parametros_invalidos():
    assert srd.buscar("spells", "nao-existe") is None
    with pytest.raises(ValueError):
        srd.carregar("magias")
    with pytest.raises(ValueError):
        srd.carregar("spells", "fr")


def test_motor_nao_le_o_catalogo():
    """O catálogo é referência: nenhuma regra do jogo depende dele."""
    usos = [p.relative_to(RAIZ).as_posix() for p in (RAIZ / "app").rglob("*.py")
            if p.name != "srd.py" and ("app.srd" in p.read_text(encoding="utf-8")
                                       or "from app import srd" in p.read_text(encoding="utf-8"))]
    assert usos == []


def test_filtro_cobre_o_catalogo_inteiro():
    """data/srd52/filtro.json: um status e um motivo para cada registro do catálogo, e a reserva do que fica de fora."""
    filtro = json.loads((srd.PASTA / "filtro.json").read_text(encoding="utf-8"))
    assert set(filtro["tipos"]) == set(srd.tipos())
    fora_md = (RAIZ / "docs" / "srd52-fica-de-fora.md").read_text(encoding="utf-8")
    totais = {"entra": 0, "adaptado": 0, "fora": 0}
    for tipo, registros in filtro["tipos"].items():
        assert [r["index"] for r in registros] == [r["index"] for r in srd.carregar(tipo, "en")], tipo
        contagem = {"entra": 0, "adaptado": 0, "fora": 0}
        for r in registros:
            assert r["status"] in contagem and r["motivo"].strip(), r["index"]
            contagem[r["status"]] += 1
            if r["status"] == "fora" and tipo != "levels":
                assert f"`{r['index']}`" in fora_md, r["index"]
        assert contagem == filtro["contagem"][tipo], tipo
        for k, n in contagem.items():
            totais[k] += n
    assert totais == {"entra": 919, "adaptado": 695, "fora": 415}
