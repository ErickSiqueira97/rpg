"""Fase 1e (17/12): freio da progressão e lendários mais raros.

Motivo: um jogador chegou ao nível 15 em cerca de uma semana com 4 a 5 lendários. Os números novos estão em
app/progressao.py e app/achado_epico.py; a simulação do ritmo está em scripts/simular_progressao.py.
"""

from app import achado_epico as A
from app import progressao as P
from app.engine.math import XP_BY_LEVEL
from app.items import ITEMS


# --------------------------------------------------------------------------- teto diário por faixa


def test_teto_meio_nivel_e_zero_por_cento_a_partir_do_11():
    meio_11 = (XP_BY_LEVEL[11] - XP_BY_LEVEL[10]) // 2
    assert P.orcamento_do_dia(11) == meio_11
    assert P.orcamento_do_dia(10) == XP_BY_LEVEL[10] - XP_BY_LEVEL[9]  # 5 a 10: um nível inteiro
    assert P.excedente_do_dia(10) == 0.1 and P.excedente_do_dia(11) == 0.0
    ficha = {"nivel": 11}
    pago, ficha, motivo = P.aplicar_teto_diario(ficha, meio_11 + 3000, "d")
    assert pago == meio_11  # o excedente não paga
    assert "meio nível por dia a partir do nível 11" in motivo and "o resto não paga" in motivo
    pago, ficha, motivo = P.aplicar_teto_diario(ficha, 2000, "d")
    assert pago == 0 and motivo


def test_teto_do_5_ao_10_segue_um_nivel_com_10_por_cento():
    orcamento = P.orcamento_do_dia(7)
    pago, _f, motivo = P.aplicar_teto_diario({"nivel": 7}, orcamento + 1000, "d")
    assert pago == orcamento + 100 and "o resto paga 10%" in motivo


# --------------------------------------------------------------------------- XP proporcional aos turnos


def test_xp_proporcional_aos_turnos_jogados():
    cheio = P.recompensa_de_conclusao("C", "missao", 5)["xp"]
    assert P.recompensa_de_conclusao("C", "missao", 5, turnos=8)["xp"] == cheio
    assert P.recompensa_de_conclusao("C", "missao", 5, turnos=20)["xp"] == cheio
    assert P.recompensa_de_conclusao("C", "missao", 5, turnos=4)["xp"] == cheio // 2  # 50%
    assert P.recompensa_de_conclusao("C", "missao", 5, turnos=2)["xp"] == cheio // 4  # piso
    assert P.recompensa_de_conclusao("C", "missao", 5, turnos=0)["xp"] == cheio // 4  # nunca abaixo do piso
    assert P.recompensa_de_conclusao("C", "missao", 5, turnos=None)["xp"] == cheio  # missão de antes do contador
    curta = P.recompensa_de_conclusao("C", "missao", 5, turnos=4)
    assert "missão curta demais: 4 turnos jogados" in curta["motivo"]
    assert curta["runas"] == P.recompensa_de_conclusao("C", "missao", 5)["runas"]  # Runas não mudam


def test_minimo_de_turnos_por_tipo():
    assert P.MINIMO_DE_TURNOS == {"missao": 8, "saga": 10, "grupo": 10, "rotina": 4}
    assert P.fator_turnos("saga", 5) == 0.5 and P.fator_turnos("grupo", 10) == 1.0
    assert P.fator_turnos("rotina", 2) == 0.5 and P.fator_turnos("rotina", 1) == 0.25


def test_turnos_e_passos_contornados_valem_o_menor_dos_dois():
    from app.desfecho import CONTORNADO
    from app.missions import mission_by_id

    roteiro = mission_by_id("ferrugem-ato-2")
    mundo = {"roteiroId": roteiro.id,
             "progressoConclusao": {"cercoArmado": True, "intendenteIdentificado": True,
                                    "cavaleiroSuperado": CONTORNADO, "destinoDePedralva": "poupo"},
             "marcosConclusao": [{"id": i, "rotulo": r, "tipo": t} for i, r, t in roteiro.markers]}
    pulados = P.contornados(mundo)  # inimigo contornado: 50%
    cheio = P.recompensa_de_conclusao("B", "saga", 9)["xp"]
    assert P.recompensa_de_conclusao("B", "saga", 9, 0, pulados, turnos=10)["xp"] == cheio // 2
    assert P.recompensa_de_conclusao("B", "saga", 9, 0, pulados, turnos=3)["xp"] == round(cheio * 0.3)
    assert P.recompensa_de_conclusao("B", "saga", 9, 0, pulados, turnos=8)["xp"] == cheio // 2  # 80% > 50%


def test_contador_de_turnos_so_em_missao_nova():
    from app.engine.acao_vida import fresh_world

    class Heroi:
        sheet = {"vidaMax": 10, "peMax": 2}
        attributes = {"vigor": 12}

    mundo = fresh_world(Heroi(), "Farol", "Subir")
    assert P.turnos_do_mundo(mundo) == 0
    P.contar_turno(mundo)
    P.contar_turno(mundo)
    assert P.turnos_do_mundo(mundo) == 2
    antigo = {"vida": 10}  # missão começada antes da regra: não começa a contar no meio
    P.contar_turno(antigo)
    assert P.turnos_do_mundo(antigo) is None


def test_linha_unica_de_xp_da_missao_solo():
    """Fase 1d: +75/+25/+180 em três mensagens na mesma missão viram uma linha itemizada."""
    from app.turno_etapas import linha_unica_de_xp

    mundo = {"xpDaConclusao": {"missao": 75, "rank": "E", "motivo": "missão curta demais: 3 turnos jogados", "chamado": 180},
             "xpGuardiao": 25}
    assert linha_unica_de_xp(mundo) == ("+280 XP: 75 da missão de rank E (reduzido por missão curta demais: 3 turnos "
                                        "jogados), 25 do guardião e 180 do Chamado do Poço")
    assert linha_unica_de_xp({"xpDaConclusao": {"missao": 180, "rank": "E", "motivo": ""}}) == "+180 XP da missão de rank E"
    assert linha_unica_de_xp({"xpDaConclusao": {"missao": 0}}, rotina_sem_pagamento=True) == ""


# --------------------------------------------------------------------------- achado épico e lendário


def test_chance_com_repeticao_abaixo_do_nivel_e_fim_so_na_primeira_vez():
    assert A.chance("missao", "B") == 1.0
    assert A.chance("missao", "B", vezes_antes=1) == 0.5
    assert A.chance("missao", "B", vezes_antes=2) == 0.1 and A.chance("missao", "B", vezes_antes=9) == 0.1
    assert A.chance("missao", "B", abaixo=True) == 0.25
    assert A.chance("saga", "B", ultimo=True) == 8.0
    assert A.chance("saga", "A", ultimo=True) == 12.0
    # O bônus de fim só na primeira conclusão do roteiro; depois, a chance do tipo com a repetição.
    assert A.chance("saga", "B", ultimo=True, vezes_antes=1) == A.chance("saga", "B", vezes_antes=1) == 1.0
    assert A.chance("missao", "C") == 0.0


def test_chance_reduzida_ainda_conta_para_a_garantia():
    ficha = {}
    for i in range(5):
        ficha, achado = A.sortear(ficha, f"nada{i}", 0.01)
        assert achado is None
    assert A.estado(ficha)["semAchar"] == 5


def test_garantia_em_80():
    assert A.GARANTIA == 80
    quase = {A.CAMPO: {"semAchar": 79, "achados": []}}
    _f, achado = A.sortear(quase, "azar-seguro", 0.0001)
    assert achado is None
    _f, achado = A.sortear({A.CAMPO: {"semAchar": 80, "achados": []}}, "azar-seguro", 0.0001)
    assert achado is not None


def test_conversao_lendaria_so_no_fim_ou_no_rank_s():
    garantia = {A.CAMPO: {"semAchar": A.GARANTIA}}

    def raridades(rank, ultimo, n=300):
        return {ITEMS[A.sortear(garantia, f"c{i}", 1.0, rank=rank, ultimo=ultimo)[1]["id"]]["raridade"] for i in range(n)}

    assert raridades("A", False) == {"epico"}  # achado comum de rank A fica épico
    assert raridades("B", True) == {"epico"}
    assert raridades("A", True) == {"epico", "lendario"}
    assert raridades("S", False) == {"epico", "lendario"}
    assert A.UM_EM_LENDARIO == {"A": 10, "S": 6}
    assert A.momento_grande("S") and A.momento_grande("A", ultimo=True) and not A.momento_grande("A")


def test_taxa_de_conversao_perto_de_1_em_10_e_1_em_6():
    garantia = {A.CAMPO: {"semAchar": A.GARANTIA}}
    for rank, n in (("A", 10), ("S", 6)):
        lendarios = sum(ITEMS[A.sortear(garantia, f"t{i}", 1.0, rank=rank, ultimo=True)[1]["id"]]["raridade"] == "lendario"
                        for i in range(3000))
        assert abs(lendarios / 3000 - 1 / n) < 0.03


# --------------------------------------------------------------------------- auditoria das fontes de lendário


def test_lendario_de_equipamento_so_existe_no_achado():
    """Auditoria da Fase 1e: fora dos cosméticos (só visuais, por Diamantes) e das relíquias míticas da história, todo
    item lendário é do SRD e só cai no achado. Os quatro prêmios fixos de história viraram épicos."""
    lendarios = {k: v for k, v in ITEMS.items() if v.get("raridade") == "lendario"}
    fora_do_achado = {k for k, v in lendarios.items()
                      if v.get("categoria") != "cosmetico" and not str(v.get("origem_srd") or "").startswith("magic-items:")}
    assert fora_do_achado == set()
    for pid in ("lamina_primeiro_rasgo", "bussola_mente", "carta_respira", "ponteiro_da_meia_noite"):
        assert ITEMS[pid]["raridade"] == "epico"
        assert pid not in A.epicos()  # não entram no sorteio: seguem só da história


def test_loja_nao_vende_lendario_de_poder():
    import app.shop as shop

    vitrine = shop.vitrine()
    ids = {o.get("itemId") or o.get("id") for sec in vitrine["secoes"] for o in (sec.get("itens") or sec.get("ofertas") or [])}
    assert not {i for i in ids if ITEMS.get(i, {}).get("raridade") in {"lendario", "mitico"}
                and ITEMS[i].get("categoria") != "cosmetico"}


def test_recompensas_fixas_de_historia_nao_dao_lendario():
    from app.grupo_historias import HISTORIAS
    from app.items import descrever
    from app.poderes_mundo import RECOMPENSA_GUARDIAO, RECOMPENSAS_PODER

    nomes = [n for regra in RECOMPENSAS_PODER.values() for n in regra.get("itens") or []] + list(RECOMPENSA_GUARDIAO.values())
    assert not [n for n in nomes if ITEMS.get(descrever(n)["id"], {}).get("raridade") == "lendario"]
    campanhas = [i for h in HISTORIAS.values() for i in (h.recompensa_item, *h.recompensa_extra) if i]
    assert not [i for i in campanhas if ITEMS.get(i, {}).get("raridade") == "lendario"]
