"""Plano de progressão (faixas C e B): técnicas dos círculos 3, 4 e 5 em todas as Vias."""

from collections import Counter

from app.catalog import VIAS
from app.techniques import CIRCULOS_ALTOS, TECNICAS, aprendidas, custo_pe, publica, validar_tecnica
from app.termos import termos_proibidos


def test_cada_via_e_a_energia_tem_os_circulos_3_4_e_5():
    vias = [v["id"] for v in VIAS if any(t["via"] == v["id"] for t in TECNICAS.values())] + [""]
    for via in vias:
        circulos = sorted(t["circulo"] for t in CIRCULOS_ALTOS if t["via"] == via)
        assert circulos == [3, 4, 5], via


def test_validas_nomes_unicos_originais_e_sem_mar():
    assert [e for t in CIRCULOS_ALTOS for e in validar_tecnica(t)] == []
    nomes = Counter(t["nome"] for t in TECNICAS.values())
    assert all(n == 1 for n in nomes.values())
    for t in CIRCULOS_ALTOS:
        texto = f"{t['nome']} {t['descricao']}"
        assert termos_proibidos(texto) == [], t["id"]
        assert not any(p in texto.lower() for p in ("mar ", "maré", "onda do mar", "navio", "praia")), t["id"]
        assert TECNICAS[t["id"]]["fonte"] == "via"


def test_custo_e_efeito_seguem_o_circulo():
    assert [custo_pe(c) for c in (3, 4, 5)] == [5, 6, 7]
    assert "5d6" in publica(TECNICAS["aura_punho_partemuros"])["efeito"]
    assert "7d6" in publica(TECNICAS["trans_dissolucao"])["efeito"]


def _ficha(nivel, reserva="plena", via="grimorio"):
    return {"classeId": "exorcista", "nivel": nivel, "reserva": reserva, "viaId": via}


def test_via_plena_abre_o_3_no_5_o_4_no_7_e_o_5_no_9():
    def tem(nivel, tid):
        return tid in aprendidas(_ficha(nivel))

    assert not tem(4, "grimorio_bola_brasa") and tem(5, "grimorio_bola_brasa")
    assert not tem(6, "grimorio_muralha_gelo") and tem(7, "grimorio_muralha_gelo")
    assert not tem(8, "grimorio_cadeia_relampagos") and tem(9, "grimorio_cadeia_relampagos")


def test_meia_reserva_chega_mais_tarde():
    assert "grimorio_bola_brasa" not in aprendidas(_ficha(8, "meia"))
    assert "grimorio_bola_brasa" in aprendidas(_ficha(9, "meia"))
    assert "grimorio_cadeia_relampagos" in aprendidas(_ficha(17, "meia"))
