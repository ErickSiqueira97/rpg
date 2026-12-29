"""Relato do Erick (19/12): o Cavaleiro Gigante fechou o Ato 6 da Descida (rank S) e a tela mostrou "XP +0" sem
motivo. Do nível 11 em diante, o que passava do teto do dia não pagava. Decisão dele ("Deixa os 10%"): o excedente
paga 10% em todas as faixas, e a tela de recompensas diz o motivo do corte."""

from pathlib import Path

from app.missions import mission_by_id
from app.progressao import orcamento_do_dia, rank_do_roteiro, recompensa_de_conclusao, teto_no_premio
from app.recompensa import montar


def _ficha_no_teto(nivel: int) -> dict:
    return {"nivel": nivel, "xp": 100_000, "xpDia": {"dia": "d", "ganho": orcamento_do_dia(nivel), "nivel": nivel}}


def _premio_ato6(nivel: int) -> dict:
    rank = rank_do_roteiro(mission_by_id("descida-ato-6"))
    assert rank == "S"
    return recompensa_de_conclusao(rank, "saga", nivel, 0, [], 20)


def test_nivel_11_em_diante_no_teto_paga_10_por_cento_e_a_tela_diz_o_motivo():
    ficha = _ficha_no_teto(17)
    premio = _premio_ato6(17)
    assert premio["runas"] == 900  # as Runas da captura
    pago, depois, premio = teto_no_premio(ficha, premio, premio["xp"], "d")
    assert pago == round(premio["xp"] * 0.1) > 0  # antes desta correção: 0
    depois = {**depois, "xp": ficha["xp"] + pago}
    r = montar({"inventario": []}, ficha, depois, premio, inventario_antes=[])
    assert r["xp"]["ganho"] == pago
    assert r["xp"]["motivo"] == ("teto do dia do nível 11 em diante: um sexto de nível "
                                 f"({orcamento_do_dia(17)} XP hoje; o resto paga 10%)")


def test_nivel_5_a_10_no_teto_paga_10_por_cento():
    ficha = _ficha_no_teto(8)
    premio = _premio_ato6(8)
    pago, _depois, premio = teto_no_premio(ficha, premio, premio["xp"], "d")
    assert pago == round(premio["xp"] * 0.1) > 0
    assert "o resto paga 10%" in premio["motivo"]


def test_xp_cheio_sem_motivo_na_tela():
    r = montar({"inventario": []}, {"xp": 0, "nivel": 1}, {"xp": 180, "nivel": 1},
               {"runas": 50, "motivo": ""}, inventario_antes=[])
    assert r["xp"]["motivo"] is None


def test_tela_de_recompensas_mostra_o_motivo_do_xp():
    js = Path("static/recompensa.js").read_text(encoding="utf-8")
    # Cartão 164: com a escala, o motivo vai na frase dela (abaixo dos números); sem escala, ao lado do XP.
    assert 'contador("XP", r.xp && r.xp.motivo && !escala ? r.xp.motivo : null)' in js
    assert 'if (escala) host.append(el("p", "rec-escala", escala));' in js
    assert 'const RECOMPENSA_JS = "/static/recompensa.js?v=6";' in Path("static/app.js").read_text(encoding="utf-8")
