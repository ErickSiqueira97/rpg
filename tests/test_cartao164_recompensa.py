"""Cartão 164 (141-A1): o painel de recompensas nasce com os números finais e o XP explica a escala.

A Sol viu, ao concluir a Prova e a Feira, +137 XP / +35 Runas com saldo 110, que "corrigiam sozinhos" para +198/+50,
e o XP a 110% do cartão na Prova e a 70% na Feira sem explicação. O servidor grava a recompensa uma vez (estes testes
provam pela API); a troca de número era a contagem do painel (tests/js/recompensa-animacao.test.mjs prova a tela).
"""

from __future__ import annotations

import pytest

from app.recompensa import _escala, montar
from tests.test_fase0_missao_farol import dados_no_maximo  # noqa: F401 (fixture)
from tests.test_guilda_jornada import FICHA, Jornada


async def _mundo(j: Jornada, sid: str) -> dict:
    return (await j.client.get(f"/api/sagas/{sid}", headers=j.h)).json()["mundo"]


@pytest.mark.asyncio
async def test_prova_e_feira_pela_api_valor_unico_e_escala_explicada(tmp_path, dados_no_maximo):  # noqa: F811
    j = Jornada(tmp_path)
    await j.entrar(cadastro=True)
    pid = (await j.client.post("/api/personagens", headers=j.h, json=FICHA)).json()["id"]

    await j.prova(pid)
    sid = (await j.client.get("/api/sagas", headers=j.h)).json()[0]["id"]
    prova = (await _mundo(j, sid))["recompensa"]
    # Um valor só, já final: o que o servidor grava é o que a tela escreve (nada de 137/35 no meio).
    assert (prova["runas"]["ganho"], prova["runas"]["saldo"]) == (50, 50)
    assert prova["xp"]["cartao"] == 180  # o cartão da Prova (rank E)
    # O Chamado do Poço "Conclua uma missão" depende dos objetivos sorteados no dia: com ele, 198 (os 110% da Sol)
    # e a escala diz de onde veio o resto; sem ele, 180 = o cartão, e não há o que explicar.
    if any(p["rotulo"] == "Chamado do Poço" for p in prova["xp"]["parcelas"]):
        assert prova["xp"]["ganho"] == 180 + prova["xp"]["parcelas"][1]["xp"]
        assert prova["xp"]["escala"] == "Valor da missão: 180 XP, pago cheio; o resto é bônus (Chamado do Poço)."
    else:
        assert (prova["xp"]["ganho"], prova["xp"]["escala"]) == (180, None)
    assert (await _mundo(j, sid))["recompensa"] == prova  # reler não troca número

    feira = (await j.jogar(pid, "contrato-feira-horas-vagas"))["mundo"]["recompensa"]
    xp = feira["xp"]
    assert xp["cartao"] == 180 and 0 < xp["ganho"] < 180
    pct = round(xp["ganho"] * 100 / 180)
    assert xp["escala"] == f"Valor da missão: 180 XP. Desta vez valeu {pct}% ({xp['ganho']} XP): {xp['motivo']}."
    assert "poucos turnos jogados" in xp["motivo"]
    assert feira["runas"]["saldo"] == prova["runas"]["saldo"] + feira["runas"]["ganho"]  # saldo coerente com o ganho


def test_escala_em_cada_caso():
    missao = [{"rotulo": "Missão de rank E", "xp": 180}]
    assert _escala(180, 180, missao, "") is None  # pagou o valor do cartão: nada a explicar
    assert _escala(180, 45, [{"rotulo": "Missão de rank E", "xp": 45}], "repetição") == (
        "Valor da missão: 180 XP. Desta vez valeu 25% (45 XP): repetição.")
    assert _escala(90, 0, [], "limite de 3 contratos de rotina pagos por dia") == (
        "Valor da missão: 90 XP. Desta vez não rendeu XP: limite de 3 contratos de rotina pagos por dia.")
    duas = [{"rotulo": "Missão de rank E", "xp": 90}, {"rotulo": "Chamado do Poço", "xp": 18}]
    assert _escala(180, 108, duas, "poucos turnos jogados (4 de 8 para o XP cheio)") == (
        "Valor da missão: 180 XP. Desta vez valeu 50% (90 XP): poucos turnos jogados (4 de 8 para o XP cheio);"
        " o resto é bônus (Chamado do Poço).")


def test_sem_rank_no_premio_nao_inventa_cartao():
    r = montar({"inventario": [], "runas": 30}, {"xp": 0}, {"xp": 40}, {"runas": 30}, inventario_antes=[])
    assert "cartao" not in r["xp"] and "escala" not in r["xp"]
