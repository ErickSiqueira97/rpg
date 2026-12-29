"""Plano de progressão, fase 2: XP e Runas pelo rank da missão, com freio de nível e de repetição."""

import httpx
import pytest

from app import progressao as P
from app.config import Settings
from app.engine.math import XP_BY_LEVEL
from app.factory import create_app
from app.missions import mission_by_id
from test_fase0_missao_farol import NarradorRoteirizado, dados_no_maximo  # noqa: F401 (fixture)
from test_guilda_rank import FICHA_API, _conta


# --------------------------------------------------------------------------- tabela


def test_tabela_por_rank_e_tipo():
    # Fase 1d (18/12): 40% a menos que a tabela de 07/12.
    assert P.recompensa_de_conclusao("E", "missao", 1)["xp"] == 180
    assert P.recompensa_de_conclusao("D", "missao", 3)["xp"] == 480
    assert P.recompensa_de_conclusao("C", "missao", 5)["xp"] == 1080
    assert P.recompensa_de_conclusao("B", "missao", 8)["xp"] == 2040
    assert P.recompensa_de_conclusao("A", "missao", 11)["xp"] == 2820
    assert P.recompensa_de_conclusao("S", "missao", 20)["xp"] == 4320
    # Ato de saga vale 2 contratos; rotina, meio. Fase 4.2+4.4: a noite em grupo vale 1 e o tamanho da mesa soma até
    # 30% (app/mesa_escala.premiar), no lugar do multiplicador de 2.
    assert P.recompensa_de_conclusao("D", "saga", 3)["xp"] == 960
    assert P.recompensa_de_conclusao("C", "grupo", 6)["xp"] == 1080
    assert P.recompensa_de_conclusao("B", "rotina", 9)["xp"] == 1020
    # Runas: tabela por rank, ato 1,5 vez.
    assert P.recompensa_de_conclusao("E", "missao", 1)["runas"] == 50
    assert P.recompensa_de_conclusao("E", "saga", 1)["runas"] == 75
    assert P.recompensa_de_conclusao("S", "missao", 17)["runas"] == 600


def test_rank_e_tipo_desconhecidos_caem_no_padrao():
    assert P.recompensa_de_conclusao(None, None, 1)["xp"] == 180
    assert P.recompensa_de_conclusao("Z", "outro", 1) == P.recompensa_de_conclusao("E", "missao", 1)
    assert P.rank_do_roteiro(None) == "E"


def test_freio_abaixo_do_nivel_so_no_xp():
    no_teto = P.recompensa_de_conclusao("D", "saga", 4)
    acima = P.recompensa_de_conclusao("D", "saga", 5)
    assert no_teto["xp"] == 960 and not no_teto["abaixoDoNivel"]
    assert acima["xp"] == 240 and acima["abaixoDoNivel"]
    assert "abaixo do seu nível" in acima["motivo"]
    assert acima["runas"] == no_teto["runas"]  # dinheiro de missão fácil continua igual
    assert not P.recompensa_de_conclusao("S", "missao", 20)["abaixoDoNivel"]  # S não tem teto


def test_freio_de_repeticao():
    assert [P.recompensa_de_conclusao("C", "missao", 5, vezes)["xp"] for vezes in (0, 1, 2, 7)] == [1080, 540, 108, 108]
    assert [P.recompensa_de_conclusao("C", "missao", 5, vezes)["runas"] for vezes in (0, 1, 2)] == [150, 75, 15]
    # Os dois freios se somam.
    assert P.recompensa_de_conclusao("E", "missao", 9, 1)["xp"] == round(180 * 0.5 * 0.25)


def test_contador_de_conclusoes_e_ficha_antiga():
    assert P.vezes_concluido({}, "farol-de-vespera") == 0
    assert P.vezes_concluido({}, "cicatriz-ato-1", ja_concluido=True) == 1  # ato já em campanhas[saga].concluidos
    sheet = P.marcar_conclusao({"xp": 0}, "farol-de-vespera")
    assert sheet["conclusoesXp"] == {"farol-de-vespera": 1}
    sheet = P.marcar_conclusao(sheet, "farol-de-vespera")
    assert P.vezes_concluido(sheet, "farol-de-vespera") == 2
    assert P.marcar_conclusao({}, "ato", ja_concluido=True)["conclusoesXp"] == {"ato": 2}
    assert P.vezes_concluido({"conclusoesXp": "lixo"}, "x") == 0


def test_ritmo_da_fase_1d_cerca_de_147_contratos_ate_o_20():
    """Com o XP 40% menor (Fase 1d), do 1 ao 20 são uns 147 contratos (eram 88). O ritmo por dia é do teto
    diário e fica conferido em scripts/simular_progressao.py (test_simulacao_progressao.py)."""
    faixas = {"E": (1, 2), "D": (3, 4), "C": (5, 7), "B": (8, 10), "A": (11, 16), "S": (17, 19)}
    total = sum((XP_BY_LEVEL[fim] - XP_BY_LEVEL[ini - 1]) / P.XP_POR_RANK[r] for r, (ini, fim) in faixas.items())
    assert 140 <= total <= 155


def test_heroi_novo_no_farol_livro_e_saga_1_termina_no_4():
    """Era entre o 5 e o 6 com a tabela de 07/12; com 40% a menos (Fase 1d), a primeira saga fecha no 4."""
    from app.engine.math import level_for_xp
    from app.sagas import CICATRIZ

    xp = 0
    for rid in ("farol-de-vespera", "livro-do-sal"):
        xp += P.recompensa_de_conclusao(P.rank_do_roteiro(mission_by_id(rid)), "missao", level_for_xp(xp))["xp"]
    for ato in CICATRIZ.atos:
        xp += P.recompensa_de_conclusao(P.rank_do_roteiro(ato.script), "saga", level_for_xp(xp))["xp"]
    assert level_for_xp(xp) == 4


def _mundo_pedralva(**progresso):
    roteiro = mission_by_id("ferrugem-ato-2")
    return {"roteiroId": roteiro.id, "progressoConclusao": dict(progresso),
            "marcosConclusao": [{"id": i, "rotulo": r, "tipo": t} for i, r, t in roteiro.markers]}


def test_passos_contornados_nao_pagam_xp():
    """Relato do Wendel (15/12): o cerco de Pedralva (rank B) fechou com 4 testes e uma conversa, o Cavaleiro de
    Lingote nunca apareceu e o ato pagou cheio. Com o fim liberado, o que foi contornado não paga."""
    from app.desfecho import CONTORNADO

    cheio = P.recompensa_de_conclusao("B", "saga", 9)
    assert cheio["xp"] == 4080 and cheio["fatorJogado"] == 1.0

    jogado = _mundo_pedralva(cercoArmado=True, intendenteIdentificado=True, cavaleiroSuperado="caiu",
                             destinoDePedralva="poupo a cidade")
    assert P.contornados(jogado) == []
    assert P.recompensa_de_conclusao("B", "saga", 9, 0, P.contornados(jogado))["xp"] == 4080

    sem_cavaleiro = _mundo_pedralva(cercoArmado=True, intendenteIdentificado=True, cavaleiroSuperado=CONTORNADO,
                                    destinoDePedralva="poupo a cidade")
    pulados = P.contornados(sem_cavaleiro)
    assert [m["id"] for m in pulados] == ["cavaleiroSuperado"]
    premio = P.recompensa_de_conclusao("B", "saga", 9, 0, pulados)
    assert premio["xp"] == 2040 and premio["fatorJogado"] == 0.5
    assert "passos pulados (Cavaleiro de Lingote superado)" in premio["motivo"]
    assert premio["runas"] == cheio["runas"]  # Runas não mudam

    quase_nada = _mundo_pedralva(cercoArmado=True, intendenteIdentificado=CONTORNADO, cavaleiroSuperado=CONTORNADO,
                                 destinoDePedralva="poupo a cidade")
    assert P.recompensa_de_conclusao("B", "saga", 9, 0, P.contornados(quase_nada))["xp"] == 1020  # 25%, piso
    tudo = _mundo_pedralva(cercoArmado=CONTORNADO, intendenteIdentificado=CONTORNADO, cavaleiroSuperado=CONTORNADO)
    assert P.recompensa_de_conclusao("B", "saga", 9, 0, P.contornados(tudo))["xp"] == 1020  # nunca abaixo do piso
    # Os freios se somam: repetição e passo contornado.
    assert P.recompensa_de_conclusao("B", "saga", 9, 1, pulados)["xp"] == 1020
    assert P.contornados(None) == [] and P.fator_jogado(None) == 1.0


def test_teto_diario_meio_nivel_por_dia_do_5_ao_10():
    """Fase 1d (decisão 1 da Sasa, opção b): do 5 ao 10, meio nível por dia; o que passa paga 10%. Era um nível
    por dia (decisão do Erick de 15/12, o Wendel no nível 10 jogando um ato a cada ~25 minutos)."""
    assert P.orcamento_do_dia(9) == 8000 and P.orcamento_do_dia(5) == 3750
    ficha = {"nivel": 9, "xp": 48562}
    pagos = []
    for _ in range(3):  # três atos de rank B (4.080 cada) no mesmo dia
        xp, ficha, motivo = P.aplicar_teto_diario(ficha, 4080, "2026-12-14")
        pagos.append((xp, bool(motivo)))
    assert pagos == [(4080, False), (3920 + 16, True), (408, True)]
    assert ficha["xpDia"] == {"dia": "2026-12-14", "ganho": 8000 + 16 + 408, "nivel": 9}
    _xp, _f, motivo = P.aplicar_teto_diario(ficha, 4080, "2026-12-14")
    assert "teto do dia nos níveis 5 a 10: meio nível (8000 XP hoje; o resto paga 10%)" in motivo
    # Dia novo: orçamento novo, pelo nível do começo do dia.
    xp, ficha, motivo = P.aplicar_teto_diario({**ficha, "nivel": 10}, 4080, "2026-12-15")
    assert xp == 4080 and not motivo and ficha["xpDia"]["nivel"] == 10


def test_teto_diario_um_sexto_de_nivel_e_dez_por_cento_de_excedente_do_11_em_diante():
    """Fase 1d: do 11 em diante, um sexto de nível por dia (o pedido era um quinto; a simulação ajustou). O que
    passa paga 10% (Erick, 19/12; era 0%)."""
    assert P.orcamento_do_dia(11) == 2500 and P.orcamento_do_dia(20) == 8333
    assert P.faixa_do_teto(10) == (0.5, 0.1) and P.faixa_do_teto(11) == (1 / 6, 0.1)
    ficha = {"nivel": 12}
    pagos = []
    for _ in range(3):  # três contratos de rank A (2.820 cada) no mesmo dia
        xp, ficha, motivo = P.aplicar_teto_diario(ficha, 2820, "d")
        pagos.append(xp)
    assert P.orcamento_do_dia(12) == 3333
    assert pagos == [2820, 3333 - 2820 + round((2820 - (3333 - 2820)) * 0.1), 282]
    assert "nível 11 em diante: um sexto de nível" in motivo and "o resto paga 10%" in motivo


def test_teto_diario_vale_desde_o_nivel_1_com_um_nivel_por_dia():
    """Erick, 20/12: começo gradual. Até 19/12 não havia teto antes do nível 5."""
    assert [P.orcamento_do_dia(n) for n in (1, 2, 3, 4)] == [300, 600, 1800, 3800]
    assert all(P.faixa_do_teto(n) == (1.0, 0.1) for n in (1, 2, 3, 4))
    ficha = {"nivel": 2}
    pagos = []
    for _ in range(4):  # contratos de rank D no mesmo dia
        xp, ficha, motivo = P.aplicar_teto_diario(ficha, 480, "d")
        pagos.append((xp, bool(motivo)))
    assert pagos == [(480, False), (120 + 36, True), (48, True), (48, True)]
    assert motivo == "teto do dia nos níveis 1 a 4: um nível por dia (600 XP hoje; o resto paga 10%)"


def test_passar_do_nivel_4_no_meio_do_dia_guarda_o_orcamento_do_comeco_do_dia():
    """O orçamento é o do nível em que o dia começou, também na passagem da faixa 1–4 para a 5–10. Até 19/12, quem
    começava o dia abaixo do 5 caía no orçamento do 5, porque a faixa dele não existia."""
    ficha = {"nivel": 5, "xpDia": {"dia": "d", "ganho": 3700, "nivel": 4}}
    xp, ficha, motivo = P.aplicar_teto_diario(ficha, 1080, "d")
    assert xp == 100 + 98 and "nos níveis 1 a 4: um nível por dia (3800 XP hoje" in motivo
    # No dia seguinte vale a faixa do 5: 3.750, meio nível.
    xp, ficha, motivo = P.aplicar_teto_diario(ficha, 3000, "d2")
    assert xp == 3000 and not motivo
    xp, ficha, motivo = P.aplicar_teto_diario(ficha, 1000, "d2")
    assert xp == 750 + 25 and "nos níveis 5 a 10: meio nível (3750 XP hoje" in motivo


def test_niveis_5_em_diante_nao_mudam_com_a_faixa_inicial():
    assert all(P.faixa_do_teto(n) == (0.5, 0.1) for n in range(5, 11))
    assert all(P.faixa_do_teto(n) == (1 / 6, 0.1) for n in range(11, 21))
    assert [P.orcamento_do_dia(n) for n in (5, 10, 11, 20)] == [3750, 10500, 2500, 8333]
    assert P.TETO_DIARIO_EXCEDENTE == 0.1


# --- aceite do começo gradual (Erick, 20/12)


def _concluir(ficha: dict, dia: str, *, xp: int | None = None) -> tuple[int, dict, str]:
    """Uma conclusão pelas mesmas funções do pagamento do solo: prêmio, teto do dia, XP na ficha e contador de
    conclusões, nesta ordem. Sem xp, é um contrato de rank E."""
    from app.engine.sheet import grant_xp

    premio = P.recompensa_de_conclusao("E", "missao", ficha["nivel"])
    pago, ficha, premio = P.teto_no_premio(ficha, premio, premio["xp"] if xp is None else xp, dia)
    return pago, P.marcar_conclusao(grant_xp(ficha, pago, 0), "missao-de-teste"), premio["motivo"]


def _heroi_novo() -> dict:
    return {"nivel": 1, "xp": 0, "classeId": "espadachim", "vidaMax": 10}


def test_aceite_primeira_missao_e_continua_no_nivel_1():
    pago, ficha, motivo = _concluir(_heroi_novo(), "d1")
    assert (pago, ficha["xp"], ficha["nivel"], motivo) == (180, 180, 1, "")
    assert XP_BY_LEVEL[1] == 300  # 180/300


def test_aceite_segunda_missao_e_no_mesmo_dia_chega_ao_nivel_2():
    _pago, ficha, _motivo = _concluir(_heroi_novo(), "d1")
    pago, ficha, motivo = _concluir(ficha, "d1")
    assert pago == 120 + 6  # o que cabe nos 300 do dia e 10% dos 60 que passam
    assert (ficha["xp"], ficha["nivel"]) == (306, 2) and "um nível por dia (300 XP hoje" in motivo


MOTIVO_PRIMEIRA = "primeira missão: o nível 2 vem a partir da segunda"


@pytest.mark.parametrize("xp", [300, 306, 318, 480, 4080])  # saga E, contrato D e mesa forte, entre outros
def test_aceite_primeira_conclusao_para_em_299_no_nivel_1(xp):
    """Erick, 20/12, regra literal: ninguém sobe de nível na primeira conclusão da vida. O excedente não paga 10%."""
    pago, ficha, motivo = _concluir(_heroi_novo(), "d1", xp=xp)
    assert (pago, ficha["xp"], ficha["nivel"], motivo) == (299, 299, 1, MOTIVO_PRIMEIRA)
    assert ficha["xpDia"]["ganho"] == 299  # o contador do dia guarda o que foi pago


def test_primeira_conclusao_que_cabe_em_299_paga_cheio():
    pago, ficha, motivo = _concluir(_heroi_novo(), "d1", xp=299)
    assert (pago, ficha["nivel"], motivo) == (299, 1, "")


def test_primeira_conclusao_conta_o_xp_que_o_heroi_ja_tinha():
    """Guardião e Chamado do Poço somam XP antes da conclusão: o limite é do total, não do pagamento."""
    pago, ficha, motivo = _concluir({**_heroi_novo(), "xp": 43}, "d1", xp=318)
    assert (pago, ficha["xp"], ficha["nivel"], motivo) == (256, 299, 1, MOTIVO_PRIMEIRA)


@pytest.mark.parametrize("primeira, segunda", [(4080, 19), (306, 19), (180, 126)])
def test_aceite_segunda_conclusao_no_mesmo_dia_sobe_para_o_2(primeira, segunda):
    _pago, ficha, _motivo = _concluir(_heroi_novo(), "d1", xp=primeira)
    assert ficha["nivel"] == 1
    pago, ficha, motivo = _concluir(ficha, "d1", xp=180)
    assert pago == segunda and ficha["nivel"] == 2  # o resto dos 300 do dia e 10% do que passa
    assert motivo == P.motivo_do_teto(1)


@pytest.mark.parametrize("nivel, xp", [(1, 299), (2, 300), (6, XP_BY_LEVEL[5]), (2, 0)])
def test_ficha_antiga_sem_contador_nao_perde_na_primeira_conclusao(nivel, xp):
    """Ficha de antes do contador de conclusões, com XP ou nível acima do começo: só vale o teto do dia."""
    pago, _ficha, motivo = P.aplicar_teto_diario({"nivel": nivel, "xp": xp}, 4080, "d")
    orcamento = P.orcamento_do_dia(nivel)
    assert pago == min(4080, orcamento) + round(max(0, 4080 - orcamento) * 0.1)
    assert motivo == (P.motivo_do_teto(nivel) if orcamento < 4080 else "")


def test_contador_de_conclusoes_vazio_ou_invalido_e_primeira_conclusao():
    for contador in ({}, None, "lixo"):
        pago, _ficha, _motivo = P.aplicar_teto_diario({**_heroi_novo(), "conclusoesXp": contador}, 4080, "d")
        assert pago == 299


@pytest.mark.parametrize("ontem", [(180, 180), (4080, 180)])
def test_aceite_dia_seguinte_no_nivel_2_fecha_o_3_sem_pular(ontem):
    ficha = _heroi_novo()
    for xp in ontem:
        _pago, ficha, _motivo = _concluir(ficha, "d1", xp=xp)
    assert ficha["nivel"] == 2 and P.orcamento_do_dia(2) == 600
    antes = ficha["xp"]
    pago, cheia, motivo = _concluir(ficha, "d2", xp=600)  # o orçamento inteiro, sem excedente
    assert (pago, cheia["xp"], cheia["nivel"], motivo) == (600, antes + 600, 3, "")
    pago, forte, _motivo = _concluir(ficha, "d2", xp=4080)  # nem a mesa forte pula o 3
    assert pago == 600 + 348 and forte["nivel"] == 3


# --- o Chamado do Poço na primeira conclusão (Erick, 20/12: fechar o furo)


def _concluir_com_chamado(ficha: dict, *, xp: int) -> tuple[dict, str, dict]:
    """A conclusão do solo e da mesa (app/turno_etapas.pagar_conclusao) até o XP: o prêmio e, logo depois, o objetivo
    "Conclua uma missão" do Chamado. Devolve a ficha, a linha do Poço e o mundo."""
    from types import SimpleNamespace

    from app.engine import chamado
    from app.turno_etapas import _chamado_da_conclusao

    ficha = {**ficha, "chamadoDia": {"dia": chamado.hoje(), "feitos": [], "objetivos": ["concluir", "pocao", "fugir"]}}
    pago, ficha, _motivo = _concluir(ficha, "d1", xp=xp)
    mundo: dict = {"eventos": [{"titulo": f"+{pago} XP (missão de rank E)", "descricao": ""}]}
    heroi = SimpleNamespace(attributes={n: 10 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")})
    ficha = _chamado_da_conclusao(heroi, mundo, ficha)
    assert ficha["chamadoDia"]["feitos"] == ["concluir"]  # o objetivo conta para o 3/3 mesmo com o XP cortado
    assert not ficha.get("xpChamadoPendente")  # o que foi cortado não volta no turno seguinte
    return ficha, mundo["eventos"][-1]["titulo"], mundo


@pytest.mark.parametrize("xp, do_poco", [(4080, 0), (299, 0), (290, 9), (282, 17)])
def test_chamado_na_primeira_conclusao_para_em_299(xp, do_poco):
    from app.turno_etapas import uma_linha_de_xp

    ficha, linha, mundo = _concluir_com_chamado(_heroi_novo(), xp=xp)
    assert (ficha["xp"], ficha["nivel"]) == (299, 1)
    # A linha anuncia o que foi pago, com o motivo do corte.
    assert f"cumprido (+{do_poco} XP). 1/3 hoje." in linha and f"reduzido por {MOTIVO_PRIMEIRA}" in linha
    uma_linha_de_xp(mundo, 0)
    poco = f" · Chamado do Poço +{do_poco}" if do_poco else ""
    assert mundo["eventos"][0]["titulo"] == f"+299 XP: missão de rank E +{299 - do_poco}{poco}"


def test_chamado_na_primeira_conclusao_que_cabe_em_299_paga_integral():
    ficha, linha, _mundo = _concluir_com_chamado(_heroi_novo(), xp=281)
    assert (ficha["xp"], ficha["nivel"]) == (299, 1)
    assert "cumprido (+18 XP). 1/3 hoje." in linha and "reduzido" not in linha  # integral: sem corte


@pytest.mark.parametrize("contador", [{"outra-missao": 1}, {"missao-de-teste": 1}])
def test_chamado_na_segunda_conclusao_paga_integral(contador):
    """Também quando a segunda repete o roteiro da primeira: o contador segue com uma entrada só, de valor 2."""
    ficha, linha, _mundo = _concluir_com_chamado({**_heroi_novo(), "conclusoesXp": contador}, xp=290)
    assert (ficha["xp"], ficha["nivel"]) == (290 + 18, 2)
    assert "cumprido (+18 XP). 1/3 hoje." in linha and "reduzido" not in linha  # integral: sem corte


def test_chamado_de_heroi_acima_do_nivel_1_sem_contador_paga_integral():
    """Ficha antiga, com nível de quem já passou do começo: a primeira conclusão contada não corta o Chamado."""
    ficha, _linha, _mundo = _concluir_com_chamado({**_heroi_novo(), "nivel": 2, "xp": 300}, xp=180)
    assert ficha["xp"] == 300 + 180 + 18


def test_xp_proporcional_aos_turnos_jogados():
    """Fase 1d: missão pede 8 turnos do herói para pagar cheio. 4 turnos = 50%, 2 = piso de 25%, 8 ou mais = cheio.
    Missão sem contador (começada antes do deploy) paga cheio."""
    cheio = P.recompensa_de_conclusao("C", "missao", 6)["xp"]
    assert P.recompensa_de_conclusao("C", "missao", 6, turnos=4)["xp"] == cheio // 2
    assert P.recompensa_de_conclusao("C", "missao", 6, turnos=2)["xp"] == round(cheio * 0.25)
    assert P.recompensa_de_conclusao("C", "missao", 6, turnos=0)["xp"] == round(cheio * 0.25)
    assert P.recompensa_de_conclusao("C", "missao", 6, turnos=8)["xp"] == cheio
    assert P.recompensa_de_conclusao("C", "missao", 6, turnos=30)["xp"] == cheio
    assert P.recompensa_de_conclusao("C", "missao", 6, turnos=None)["xp"] == cheio
    curta = P.recompensa_de_conclusao("C", "missao", 6, turnos=4)
    assert "poucos turnos jogados (4 de 8 para o XP cheio)" in curta["motivo"]
    assert curta["runas"] == P.recompensa_de_conclusao("C", "missao", 6)["runas"]  # Runas não mudam
    # Cada tipo pede o seu: saga 10, grupo 10, rotina 4.
    assert P.TURNOS_PARA_CHEIO == {"missao": 8, "saga": 10, "grupo": 10, "rotina": 4}
    assert P.fator_turnos("saga", 5) == 0.5 and P.fator_turnos("rotina", 2) == 0.5 and P.fator_turnos("grupo", 10) == 1.0


def test_turnos_e_contornados_juntos_fica_o_menor():
    """Decisão própria aprovada: quando o XP proporcional aos turnos e o corte dos passos contornados valem juntos,
    fica o menor dos dois, sem multiplicar."""
    from app.desfecho import CONTORNADO

    sem_cavaleiro = _mundo_pedralva(cercoArmado=True, intendenteIdentificado=True, cavaleiroSuperado=CONTORNADO,
                                    destinoDePedralva="poupo a cidade")
    pulados = P.contornados(sem_cavaleiro)  # 50%
    cheio = P.recompensa_de_conclusao("B", "saga", 9)["xp"]
    assert P.recompensa_de_conclusao("B", "saga", 9, 0, pulados, turnos=8)["xp"] == cheio // 2  # 80% x 50% -> 50%
    premio = P.recompensa_de_conclusao("B", "saga", 9, 0, pulados, turnos=3)  # 30% x 50% -> 30%
    assert premio["xp"] == round(cheio * 0.3) and "poucos turnos" in premio["motivo"]
    assert "passos pulados" not in premio["motivo"]


def test_contador_de_turnos_nasce_na_abertura():
    mundo: dict = {}
    P.contar_turno(mundo, abertura=False, conta=True)
    assert P.turnos_do_mundo(mundo) is None  # missão de antes do deploy: segue sem contador (paga cheio)
    P.contar_turno(mundo, abertura=True, conta=False)
    for conta in (True, True, False, True):
        P.contar_turno(mundo, abertura=False, conta=conta)
    assert P.turnos_do_mundo(mundo) == 3


def test_tabela_publica_vai_para_a_loja():
    t = P.tabela_publica()
    assert t["tetoDiario"]["faixas"] == [{"aPartirDoNivel": 1, "niveisPorDia": 1.0, "excedente": 0.1},
                                         {"aPartirDoNivel": 5, "niveisPorDia": 0.5, "excedente": 0.1},
                                         {"aPartirDoNivel": 11, "niveisPorDia": 1 / 6, "excedente": 0.1}]
    # Os campos soltos (tela antiga) descrevem a primeira faixa, o mesmo par de aPartirDoNivel.
    assert t["tetoDiario"]["aPartirDoNivel"] == 1 and t["tetoDiario"]["niveisPorDia"] == 1.0
    assert t["tetoDiario"]["excedente"] == 0.1
    assert t["turnosParaCheio"]["missao"] == 8 and t["pisoTurnos"] == 0.25
    assert t["runasPorRank"]["E"] == 50 and t["xpPorRank"]["S"] == 4320 and t["repeticao"] == [1.0, 0.5, 0.1]


# --------------------------------------------------------------------------- pela API


async def _jogar_farol(client, h, pid):
    sid = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]
    url = f"/api/sagas/{sid}/turnos"
    await client.post(url, headers=h, json={"abertura": True})
    for texto in ("Falo com Maíra: o que há na caixa?",
                  "Subo a escadaria do farol e examino o símbolo riscado na porta.",
                  "Baixo a arma e proponho um acordo ao Guardião: mostro o símbolo da caixa.",
                  "Subo ao topo do farol.",
                  "Decido: deixo a caixa lacrada sob a guarda do Guardião, aqui no farol."):
        r = await client.post(url, headers=h, json={"texto": texto})
        assert r.status_code == 200, r.text
    assert r.json()["mundo"]["objetivoStatus"] == "concluida"
    return sid


def _xp_runas(store, uid, pid):
    sheet = store.get_character(uid, pid).sheet
    return int(sheet.get("xp") or 0), store.wallet_balance("personagem", pid, "runas", 2_000_000_000), sheet


@pytest.mark.asyncio
async def test_api_farol_paga_pelo_rank_e_repetir_paga_metade(tmp_path, dados_no_maximo):  # noqa: F811 (fixture)
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "prog_farol")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("prog_farol").id

        xp0, runas0, _s = _xp_runas(store, uid, pid)
        sid = await _jogar_farol(client, h, pid)
        xp1, runas1, sheet = _xp_runas(store, uid, pid)
        ganho = xp1 - xp0
        # O Guardião foi convencido sem luta (20 natural): 25% a menos de XP (pedido do Erick, 15/12, PR #227).
        # Fase 1d: o farol foi jogado em 5 turnos de 8 (62,5%), que é menor que os 75% do Guardião: fica o menor.
        assert ganho >= 112  # o Chamado do Poço pode somar o dele no mesmo turno
        mundo1 = store.saga_memory(uid, sid)["mundo"]
        assert mundo1["xpGanho"] == 112 and mundo1["turnosHeroi"] == 5
        assert mundo1["inimigos"][0].get("convencido")
        assert runas1 - runas0 == 50
        assert sheet["conclusoesXp"]["farol-de-vespera"] == 1

        sid2 = await _jogar_farol(client, h, pid)
        xp2, runas2, sheet = _xp_runas(store, uid, pid)
        mundo2 = store.saga_memory(uid, sid2)["mundo"]
        assert mundo2["xpGanho"] == 56  # repetição: metade (o herói, no nível 1 ou 2, ainda está na faixa E)
        assert runas2 - runas1 == 25
        assert sheet["conclusoesXp"]["farol-de-vespera"] == 2
        assert any("reduzido por" in (e.get("titulo") or "") for e in mundo2["eventos"])
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_chamado_do_poco_nao_leva_ao_nivel_2_na_primeira_conclusao(tmp_path, dados_no_maximo):  # noqa: F811 (fixture)
    from app.engine import chamado

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "prog_poco")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("prog_poco").id

        def preparar(**extra):
            personagem = store.get_character(uid, pid)
            personagem.sheet = {**(personagem.sheet or {}), **extra, "chamadoDia": {
                "dia": chamado.hoje(), "feitos": [], "objetivos": ["concluir", "pocao", "fugir"]}}
            store.update_character_sheet(personagem)

        preparar(xp=250)
        sid = await _jogar_farol(client, h, pid)
        xp1, _runas, sheet = _xp_runas(store, uid, pid)
        assert (xp1, sheet["nivel"]) == (299, 1) and sheet["chamadoDia"]["feitos"] == ["concluir"]
        ganhos = store.saga_memory(uid, sid)["mundo"]["ganhosDaConclusao"]
        assert any("O Poço chama" in g and f"reduzido por {MOTIVO_PRIMEIRA}" in g for g in ganhos)
        assert not any("Chamado do Poço +" in g for g in ganhos)

        preparar()
        sid = await _jogar_farol(client, h, pid)  # a segunda, no mesmo roteiro
        xp2, _runas, sheet = _xp_runas(store, uid, pid)
        mundo = store.saga_memory(uid, sid)["mundo"]
        # Além da missão e do Chamado integral, o Guardião paga o dele na luta.
        assert xp2 - xp1 == mundo["xpGanho"] + 18 + mundo["xpGuardiao"] and sheet["nivel"] == 2
        assert any("Chamado do Poço +18" in g for g in mundo["ganhosDaConclusao"])
    app.state.store.close()


def _no_nivel_3(store, *herois):
    """Herói do nível da noite de rank D: o prêmio cabe no teto do dia (1.800) e o teste mede só o prêmio."""
    for heroi in herois:
        personagem = store.get_character(heroi["uid"], heroi["c"])
        personagem.sheet = {**(personagem.sheet or {}), "nivel": 3, "xp": XP_BY_LEVEL[2]}
        store.update_character_sheet(personagem)


@pytest.mark.asyncio
async def test_api_noite_em_grupo_com_poucas_acoes_paga_pelo_jogado(tmp_path):
    """Fase 1d: no grupo, contam as ações de cada herói nas rodadas narradas do ato. Quem agiu 5 vezes de 10 leva
    metade; o motivo aparece na mensagem de recompensa da mesa."""
    from test_grande_contencao import Clock, _comecar, gravar, mundo, rodada
    from test_grande_contencao import SHEET as FICHA_GRUPO

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for nome in ("rizzo", "sasa", "teemo"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            c = (await client.post("/api/personagens", headers=h, json={**FICHA_GRUPO, "nome": nome.title()})).json()
            p[nome] = {"h": h, "c": c["id"], "uid": app.state.store.user_by_token(token).id}
        store = app.state.store
        _no_nivel_3(store, p["rizzo"], p["sasa"], p["teemo"])
        antes = {n: int(store.get_character(p[n]["uid"], p[n]["c"]).sheet.get("xp") or 0) for n in p}
        gid, _m = await _comecar(client, p)
        w, dados, _a = mundo(app, gid)
        store._db.execute("UPDATE grupos SET ato = 2 WHERE id = ?", (gid,))
        w.update(objetivoStatus="concluida", recompensaElegivel=True)
        dados["turnosAto"] = {p["rizzo"]["uid"]: 9, p["sasa"]["uid"]: 4, p["teemo"]["uid"]: 9}
        gravar(app, gid, w, dados)
        fim = await rodada(client, p, gid)
        assert fim["resultado"] == "vitoria"
        ganhos = {n: int(store.get_character(p[n]["uid"], p[n]["c"]).sheet.get("xp") or 0) - antes[n] for n in p}
        assert ganhos["sasa"] * 2 == ganhos["rizzo"] == round(480 * 1.2)
        textos = [r["content"] for r in store._db.execute(
            "SELECT content FROM grupo_mensagens WHERE grupo_id = ? AND role = 'sistema'", (gid,)).fetchall()]
        assert any("Recompensa de Sasa" in t and "poucos turnos jogados (5 de 10" in t for t in textos)
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_heroi_alto_ganha_um_quarto_no_farol(tmp_path, dados_no_maximo):  # noqa: F811 (fixture)
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "prog_alto")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("prog_alto").id
        personagem = store.get_character(uid, pid)
        personagem.sheet = {**(personagem.sheet or {}), "nivel": 6, "xp": XP_BY_LEVEL[5]}
        store.update_character_sheet(personagem)
        sid = await _jogar_farol(client, h, pid)
        assert store.saga_memory(uid, sid)["mundo"]["xpGanho"] == 28  # um quarto de 112 (5 de 8 turnos)
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_noite_em_grupo_paga_pelo_nivel_de_cada_heroi(tmp_path):
    from test_grande_contencao import Clock, _comecar, gravar, mundo, rodada
    from test_grande_contencao import SHEET as FICHA_GRUPO

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for nome in ("rizzo", "sasa", "teemo"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            c = (await client.post("/api/personagens", headers=h, json={**FICHA_GRUPO, "nome": nome.title()})).json()
            p[nome] = {"h": h, "c": c["id"], "uid": app.state.store.user_by_token(token).id}
        store = app.state.store
        # Teemo já está no nível 6: a noite de rank D paga só um quarto para ele.
        teemo = store.get_character(p["teemo"]["uid"], p["teemo"]["c"])
        teemo.sheet = {**(teemo.sheet or {}), "nivel": 6, "xp": XP_BY_LEVEL[5]}
        store.update_character_sheet(teemo)
        _no_nivel_3(store, p["rizzo"])  # Sasa fica no nível 1: a regra da primeira conclusão vale também na mesa
        antes = {n: int(store.get_character(p[n]["uid"], p[n]["c"]).sheet.get("xp") or 0) for n in p}
        nivel_antes = {n: int(store.get_character(p[n]["uid"], p[n]["c"]).sheet.get("nivel") or 1) for n in p}
        gid, _m = await _comecar(client, p)
        w, dados, _a = mundo(app, gid)
        store._db.execute("UPDATE grupos SET ato = 2 WHERE id = ?", (gid,))
        w.update(objetivoStatus="concluida", recompensaElegivel=True)
        # Fase 1d: o ato foi jogado inteiro (9 ações antes desta rodada, 10 com ela): XP cheio pelos turnos.
        dados["turnosAto"] = {p[n]["uid"]: 9 for n in p}
        gravar(app, gid, w, dados)
        fim = await rodada(client, p, gid)
        assert fim["resultado"] == "vitoria"
        ganhos = {n: int(store.get_character(p[n]["uid"], p[n]["c"]).sheet.get("xp") or 0) - antes[n] for n in p}
        # Mesa de 3 heróis: 20% a mais (estudo da unificação, §3.3).
        cheio = round(P.recompensa_de_conclusao("D", "grupo", nivel_antes["rizzo"])["xp"] * 1.2)
        assert ganhos["rizzo"] == cheio == 576
        assert nivel_antes["sasa"] == 1 and ganhos["sasa"] == 299  # primeira conclusão da vida: para antes do nível 2
        assert store.get_character(p["sasa"]["uid"], p["sasa"]["c"]).sheet["nivel"] == 1
        assert ganhos["teemo"] == round(P.XP_POR_RANK["D"] // 4 * 1.2)
    app.state.store.close()
