"""Fim liberado: nenhum passo do meio trava o fim da missão (relato do Wendel, Herdeiros do Inverno Parado, Ato 1).

Na missão de descobrir quem viu o ladrão da Brasa e decidir o destino da acusação contra Lúcio, o Wendel decidia
e a opção de finalizar nunca aparecia: o desfecho só abria com todos os marcos do meio cumpridos, e um deles
(a testemunha, NPC com segredo que só o motor revela) não fechava. Os consertos anteriores eram caso a caso.
A regra agora é geral (app/desfecho.py): quando a história mostra que chegou ao fim e o motor segue recusando,
o fim fica liberado, os chips da decisão aparecem e a decisão fecha a missão. Desde 15/12 (rede mínima, pedido do
Erick depois do playtest da saga) só libera se um marco ficou impossível (NPC morto sem se revelar, objeto
destruído); antes disso, a tela mostra a dica concreta do marco que falta.

Sem rede e sem IA: motor puro."""

import copy

from app import desfecho
from app.catalog import ensure_level_one_marks
from app.engine.npcs import mundo_publico
from app.engine.sheet import blank_sheet
from app.saga_herdeiros import ATO_1
from app.story import Character, apply_engine_updates, apply_patch, initial_world, validate_narrator_patch

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
SEM_TESTE = {"testes": [], "inimigoCaiu": False}
DECIDE = "Defendo o Lúcio diante da Casa: ele não roubou a Brasa."


def _hero():
    return Character("c", "u", "Wendel", "Gume", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _herdeiros(*cumpridos):
    world = initial_world(_hero(), ATO_1)
    for chave in cumpridos:
        world["progressoConclusao"][chave] = True
    if "loboSuperado" in cumpridos:
        for inimigo in world.get("inimigos") or []:
            if inimigo.get("final"):
                inimigo.update({"ativo": False, "superado": True})
    return world


def _turno(world, texto, patch=None, progresso=SEM_TESTE):
    antes = copy.deepcopy(world)
    limpo, updates = validate_narrator_patch(world, dict(patch or {}), texto, progresso=progresso)
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    desfecho.atualizar(novo, antes, updates)
    return novo, updates


def test_chips_da_acusacao_vem_do_roteiro_e_nao_do_rotulo():
    world = _herdeiros("casaConhecida", "testemunhaIdentificada", "loboSuperado")
    assert desfecho.em_desfecho(world)
    assert desfecho.opcoes(world) == ["Defendê-lo diante da Casa", "Entregá-lo para ser julgado", "Fugir com ele atrás da Brasa"]


def _testemunha_morta(world):
    """Íris (a testemunha, NPC com segredo) morreu sem se revelar: o marco dela ficou impossível."""
    world["inimigos"] = [*(world.get("inimigos") or []), {"id": "npc-iris", "nome": "Íris Têmpera", "vida": 0, "vidaMax": 11,
                                                         "ca": 13, "ativo": False, "deNpc": True}]
    return world


def test_testemunha_travada_viva_nao_libera_e_mostra_a_dica_do_marco():
    # Rede mínima (Erick, 15/12): decidir antes da hora duas vezes não libera o fim enquanto a testemunha
    # puder ser achada; a tela mostra o caminho do marco que falta.
    world = _herdeiros("casaConhecida", "loboSuperado")
    world, _ = _turno(world, DECIDE)
    world, _ = _turno(world, "Já disse: defendo o Lúcio, ele fica comigo diante da Casa.")
    assert not world.get("fimLiberado") and not desfecho.em_desfecho(world)
    tela = mundo_publico(world)["decisaoFinal"]
    assert not tela["ativa"] and tela["dica"].startswith("Falta: ")
    assert "dicaDoMarco" not in mundo_publico(world)


def test_wendel_decide_duas_vezes_com_a_testemunha_morta_e_o_fim_libera():
    world = _testemunha_morta(_herdeiros("casaConhecida", "loboSuperado"))  # Íris morreu sem se revelar
    assert not desfecho.em_desfecho(world)
    world, updates = _turno(world, DECIDE)
    assert updates.get("decisaoAntesDaHora") and not world.get("fimLiberado")
    world, _ = _turno(world, "Já disse: defendo o Lúcio, ele fica comigo diante da Casa.")
    assert world.get("fimLiberado") == "decisoes"
    assert desfecho.em_desfecho(world)
    tela = mundo_publico(world)["decisaoFinal"]
    assert tela["ativa"] and tela["liberado"] and tela["podeEncerrar"]
    assert tela["contornados"] == ["Descobrir quem viu o ladrão da Brasa"]  # cartão 365: o pulado se diz pelo objetivo
    assert [o["rotulo"] for o in tela["opcoes"]][0] == "Defendê-lo diante da Casa"
    # Um toque no chip fecha a missão.
    world, updates = _turno(world, tela["opcoes"][0]["texto"])
    assert world["objetivoStatus"] == "concluida" and world.get("recompensaElegivel")
    assert world["progressoConclusao"]["testemunhaIdentificada"] == desfecho.CONTORNADO
    assert world["progressoConclusao"]["destinoDaAcusacao"]


def test_uma_decisao_antes_da_hora_so_nao_libera():
    world = _herdeiros("casaConhecida", "loboSuperado")
    world, _ = _turno(world, DECIDE)
    world, _ = _turno(world, "Olho a forja vazia.")
    assert not world.get("fimLiberado") and not desfecho.em_desfecho(world)


def test_narrador_encerrando_duas_vezes_libera_e_a_decisao_seguinte_fecha():
    # Marco narrativo comum pendente: a insistência do narrador não o aceita (pede teste vencido), e antes
    # disso o encerramento era recusado para sempre.
    # Desde 15/12 (rede mínima) isso não libera mais: o marco comum ainda pode ser cumprido, e o jogo aponta como.
    world = _herdeiros("testemunhaIdentificada", "loboSuperado")
    for _ in range(2):
        world, updates = _turno(world, "Falo com Dona Ferrenha", {"objetivoStatus": "concluida"})
        assert updates.get("encerramentoRecusado")
        assert world.get("objetivoStatus") != "concluida"
    assert not world.get("fimLiberado")
    assert world["dicaDoMarco"].startswith("Falta: ")
    world, _ = _turno(world, "Entrego o Lúcio para ser julgado pela Casa.")
    assert world.get("objetivoStatus") != "concluida"


def test_fim_liberado_nao_pula_o_chefe():
    """Regra do Erick (15/12, PR #227): o fim liberado fecha os passos de história, mas o chefe sempre aparece.
    Com o Lobo de pé, a decisão não fecha o ato, e o narrador é mandado trazer o chefe cara a cara."""
    world = _herdeiros("casaConhecida", "testemunhaIdentificada")
    world["fimLiberado"] = "recusas"
    assert not desfecho.em_desfecho(world)
    linhas = " ".join(desfecho.linhas_narrador(world))
    assert "CHEFE NÃO SE PULA" in linhas and "20 natural" in linhas
    world, _ = _turno(world, "Fujo com o Lúcio atrás da Brasa.")
    assert world.get("objetivoStatus") != "concluida"
    assert world["progressoConclusao"]["loboSuperado"] is False
    lobo = next(i for i in world["inimigos"] if i.get("final"))
    assert not lobo.get("superado")
    # Vencido o Lobo, a mesma decisão fecha o ato.
    lobo.update({"ativo": False, "vida": 0})
    world["progressoConclusao"]["loboSuperado"] = True
    assert desfecho.em_desfecho(world)
    assert "CHEFE NÃO SE PULA" not in " ".join(desfecho.linhas_narrador(world))
    world, _ = _turno(world, "Fujo com o Lúcio atrás da Brasa.")
    assert world["objetivoStatus"] == "concluida"


def test_missao_parada_muitos_turnos_so_da_dica():
    world = _herdeiros("casaConhecida", "loboSuperado")
    for _ in range(desfecho.TURNOS_PARADO_PARA_LIBERAR):
        world, _ = _turno(world, "Ando pelo pátio.")
    assert not world.get("fimLiberado")
    assert world["dicaDoMarco"].startswith("Falta: ")


def test_missao_parada_muitos_turnos_libera_o_fim_com_marco_impossivel():
    world = _testemunha_morta(_herdeiros("casaConhecida", "loboSuperado"))
    for _ in range(desfecho.TURNOS_PARADO_PARA_LIBERAR - 1):
        world, _ = _turno(world, "Ando pelo pátio.")
    assert not world.get("fimLiberado")
    world, _ = _turno(world, "Ando pelo pátio.")
    assert world.get("fimLiberado") == "parado"
    tela = desfecho.publico(world)
    assert tela["ativa"] and not tela["podeEncerrar"]  # parado: os chips na hora, o botão no tempo de sempre


def test_marco_novo_zera_a_contagem_de_turnos_parados():
    world = _herdeiros("loboSuperado")
    for _ in range(desfecho.TURNOS_PARADO_PARA_LIBERAR - 1):
        world, _ = _turno(world, "Ando pelo pátio.")
    antes = copy.deepcopy(world)
    world["progressoConclusao"]["casaConhecida"] = True
    desfecho.atualizar(world, antes, {})
    assert world["turnosSemMarco"] == 0 and not world.get("fimLiberado")


def test_em_combate_o_fim_nao_libera_nem_contorna_o_inimigo():
    world = _herdeiros("casaConhecida", "testemunhaIdentificada")
    for inimigo in world["inimigos"]:
        if inimigo.get("final"):
            inimigo["ativo"] = True
    for _ in range(3):
        world, _ = _turno(world, "Falo com Dona Ferrenha", {"objetivoStatus": "concluida"})
    assert not world.get("fimLiberado")
    assert not desfecho.em_desfecho(world)
    # Liberado de antes e a luta começa: o desfecho espera a luta acabar.
    world["fimLiberado"] = "recusas"
    assert not desfecho.em_desfecho(world)


def test_campos_internos_do_fim_liberado_nao_vao_para_a_tela():
    world = _herdeiros("casaConhecida", "loboSuperado")
    world.update({"fimLiberado": "parado", "turnosSemMarco": 9, "recusasEncerramento": 1, "decisoesAntesDaHora": 0})
    publico = mundo_publico(world)
    for campo in ("fimLiberado", "turnosSemMarco", "recusasEncerramento", "decisoesAntesDaHora"):
        assert campo not in publico


def test_narrador_recebe_o_que_foi_contornado():
    world = _herdeiros("casaConhecida", "loboSuperado")
    world["fimLiberado"] = "decisoes"
    linhas = " ".join(desfecho.linhas_narrador(world))
    assert "FIM LIBERADO" in linhas and "Descobrir quem viu o ladrão da Brasa" in linhas


def test_chefe_contornado_de_save_antigo_paga_metade_do_xp():
    """Relato do Wendel (15/12, cerco de Pedralva): o fim liberado fechou o ato sem o chefe e o XP veio cheio.
    Hoje o chefe não se pula; um save antigo com o chefe contornado ainda paga a metade (app/progressao.py)."""
    from app.progressao import contornados, recompensa_de_conclusao

    world = _herdeiros("casaConhecida", "testemunhaIdentificada")
    world["progressoConclusao"]["loboSuperado"] = desfecho.CONTORNADO
    pulados = contornados(world)
    assert [m["id"] for m in pulados] == ["loboSuperado"]
    assert recompensa_de_conclusao("C", "saga", 5, 0, pulados)["xp"] == recompensa_de_conclusao("C", "saga", 5)["xp"] // 2


def test_chefe_convencido_sem_luta_paga_um_quarto_a_menos():
    """Pedido do Erick (15/12): convencer o chefe fora da luta (só com 20 natural) tira 25% do XP."""
    from app.progressao import contornados, recompensa_de_conclusao

    world = _herdeiros("casaConhecida", "testemunhaIdentificada", "loboSuperado")
    next(i for i in world["inimigos"] if i.get("final"))["convencido"] = True
    pulados = contornados(world)
    assert [(m["id"], m["como"]) for m in pulados] == [("loboSuperado", "convencido")]
    cheio = recompensa_de_conclusao("C", "saga", 5)["xp"]
    assert recompensa_de_conclusao("C", "saga", 5, 0, pulados)["xp"] == round(cheio * 0.75)


def test_marco_pulado_aparece_como_pulado_e_na_ordem_do_evento():
    """Fase 1d: com o fim liberado, o marco que faltava fica "pulado" (não "cumprido") e entra antes da decisão final,
    na ordem em que a história aconteceu. Mundos antigos com "contornado pela história" continuam valendo."""
    world = _testemunha_morta(_herdeiros("casaConhecida", "loboSuperado"))
    world, _ = _turno(world, DECIDE)
    world, _ = _turno(world, "Já disse: defendo o Lúcio, ele fica comigo diante da Casa.")
    world, updates = _turno(world, mundo_publico(world)["decisaoFinal"]["opcoes"][0]["texto"])
    progresso = world["progressoConclusao"]
    assert progresso["testemunhaIdentificada"].startswith("pulado")
    ordem = list(progresso)
    assert ordem.index("testemunhaIdentificada") < ordem.index("destinoDaAcusacao")
    assert desfecho.foi_pulado("contornado pela história") and desfecho.foi_pulado(desfecho.CONTORNADO)
    assert not desfecho.foi_pulado(True)
    from pathlib import Path

    tela = (Path(__file__).resolve().parent.parent / "static" / "app.js").read_text(encoding="utf-8")
    assert '"Marco pulado: " + (marco.objetivo' in tela  # as consequências do turno dizem "Marco pulado" pelo objetivo
