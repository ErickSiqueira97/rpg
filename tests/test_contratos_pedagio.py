"""Contrato rank C — O pedágio da Vila Seca: a mecânica existe no motor, não só no texto.

INVESTIGAÇÃO com testemunha comprometida + INFILTRAÇÃO (docs/fases/fase-contratos-pedagio.md):
- Rosália em duas camadas (campo ``coacao`` de app/engine/npcs.py): o peso das pistas revela a COLABORAÇÃO e o motor
  marca ferroRastreado; a COERÇÃO (o pai no porão) só com a pista certa (``noite``) ou com o porão (paiLocalizado).
  Confrontá-la só com a colaboração a faz fugir para o casarão e põe o capataz em alerta; sabendo da coerção, ela
  vira aliada e entrega a hora em que os fundos ficam sem vigia.
- Marco novo paiLocalizado: o capataz do casarão guarda o porão. Seguido sem ser visto, ele mostra o porão; percebido,
  fica alerta e, hostil, chama os capangas. Pai localizado: Rosália aliada e a vila para de pagar, e Bráulio luta
  sem os capangas.
"""

import json

import pytest

from app import desfecho, pontos
from app.catalog import ensure_level_one_marks
from app.contratos import PEDAGIO
from app.engine import npcs
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character, apply_engine_updates, apply_patch, initial_world, validate_narrator_patch
from app.validar_historias import validar_roteiro

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 14, "essencia": 12}
ATAQUE = parse_intent(json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque"}}))


def heroi():
    sheet = ensure_level_one_marks(blank_sheet("sombra", ATTRS))
    return Character("c", "u", "Lia", "Gume", "sombra", "", dict(ATTRS), sheet)


def pedido(pericia):
    return parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": pericia}}))


def turno(world, acao, intent, seed="s"):
    return resolve_action(character=heroi(), world=world, action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def achar(world, acao, intent, condicao):
    """A primeira semente cujo resultado satisfaz a condição (as rolagens são determinísticas)."""
    for n in range(600):
        res = turno(json.loads(json.dumps(world)), acao, intent, seed=f"semente{n}")
        if condicao(res):
            return res
    pytest.fail("nenhuma semente produziu o resultado esperado")


def grau(res):
    return (res.get("rolagem") or {}).get("grau")


def passou(res):
    return grau(res) in {"sucesso", "critico"}


def sucesso_simples(res):
    return grau(res) == "sucesso"


def falhou(res):
    return grau(res) == "falha"


def ator(world, ator_id):
    return next(a for a in npcs.atores(world) if a["id"] == ator_id)


def reveladas(world, ator_id):
    return {p["id"] for p in ator(world, ator_id)["pistas"] if p["revelada"]}


def chefe(world):
    return next(e for e in world["inimigos"] if e.get("final"))


def capangas(world):
    return next((e for e in world.get("inimigos") or [] if e.get("id") == "capangas_braulio"), None)


def vila():
    """O herói na cancela da ponte, com Rosália."""
    return initial_world(heroi(), PEDAGIO)


def no_casarao(world):
    world = json.loads(json.dumps(world))
    world["local"] = "Casarão da ponte"
    return world


def marcos(world):
    return world["progressoConclusao"]


def narrador_marca(world, marco):
    limpo, updates = validate_narrator_patch(world, {"marcos": {marco: True}}, "examino tudo com cuidado")
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    return novo


def colaboracao_revelada():
    """Recibos (peso 2) + mastins (peso 1): o motor revela a colaboração e marca ferroRastreado."""
    passo = achar(vila(), "examino os recibos que Bráulio assina", pedido("investigacao"), sucesso_simples)["mundo"]
    return achar(passo, "observo os mastins de ferro quando Rosália passa", pedido("percepcao"), sucesso_simples)["mundo"]


def coercao_pela_noite(world):
    """A pista certa: seguir Rosália de longe à noite até a grade dos fundos do casarão."""
    return achar(world, "sigo Rosália sem ser visto quando ela sai à noite", pedido("furtividade"), sucesso_simples)


# --------------------------------------------------------------------------- o retrofit não reescreve o contrato


def test_contrato_mantem_identidade_e_declara_a_mecanica():
    assert PEDAGIO.id == "contrato-pedagio-da-vila-seca" and PEDAGIO.title == "O pedágio da Vila Seca"
    assert PEDAGIO.rank_minimo == "C" and PEDAGIO.recommended_level == 6 and PEDAGIO.contrato
    assert PEDAGIO.final_enemy == ("braulio_pedagio", "Bráulio Pedágio", 60, 15)
    assert dict(PEDAGIO.final_enemy_stats)["ataque"] == 6 and PEDAGIO.span == "cerca de 12 a 15 turnos"
    assert [m[0] for m in PEDAGIO.markers] == ["ferroRastreado", "paiLocalizado", "braulioSuperado", "destinoDoPedagio"]
    assert validar_roteiro(PEDAGIO) == []
    specs = {a["id"]: a for a in PEDAGIO.atores}
    assert specs["rosalia"]["marcoAoIdentificar"] == "ferroRastreado"
    assert specs["capataz"]["marcoAoIdentificar"] == "paiLocalizado"
    for spec in specs.values():
        pesos = sum(p["peso"] for p in spec["pistas"])
        assert 4 <= len(spec["pistas"]) <= 5 and pesos > spec["pistasParaIdentificar"] >= 3
        assert len({p["metodo"] for p in spec["pistas"]}) == len(spec["pistas"])  # rotas diferentes
        ids = {p["id"] for p in spec["pistas"]}
        do_ator = [p for p in PEDAGIO.pontos if p["ator"] == spec["id"]]
        assert {pid for p in do_ator for pid in p["pistas"]} == ids  # toda pista tem ponto no Diário
        assert all(p["alimenta"] == spec["marcoAoIdentificar"] for p in do_ator)
    coacao = specs["rosalia"]["coacao"]
    assert coacao["marco"] == "paiLocalizado" and coacao["avisa"] == "capataz" == coacao["vila"]["ator"]
    assert set(coacao["pistas"]) <= {p["id"] for p in specs["rosalia"]["pistas"]}
    assert coacao["entrega"]["pista"] in {p["id"] for p in specs["capataz"]["pistas"]}
    # A pista certa pesa pouco: sozinha ela prova a coerção, não fecha a colaboração.
    assert next(p for p in specs["rosalia"]["pistas"] if p["id"] == "noite")["peso"] == 1


def test_beats_nao_entregam_o_segredo_ao_narrador():
    texto = " ".join(PEDAGIO.beats).lower()
    assert "pai preso" not in texto and "às escondidas" not in texto and "anselmo" not in texto
    assert "motor" in PEDAGIO.beats[1] and "motor" in PEDAGIO.beats[2]


def test_rosalia_acompanha_desde_a_cancela_e_o_capataz_so_no_casarao():
    world = vila()
    assert npcs.em_cena(ator(world, "rosalia"), world) is True
    assert npcs.em_cena(ator(world, "capataz"), world) is False
    assert npcs.em_cena(ator(no_casarao(world), "capataz"), no_casarao(world)) is True
    publico = json.dumps(npcs.mundo_publico(world), ensure_ascii=False).lower()
    assert "segredos" not in publico and "anselmo" not in publico and "coleira" not in publico
    assert "obj-paiLocalizado" in {n["id"] for n in npcs.mundo_publico(world)["mapa"]["nos"]}


def test_narrador_nao_marca_as_duas_camadas_sem_as_pistas():
    world = narrador_marca(vila(), "ferroRastreado")
    assert marcos(world)["ferroRastreado"] is False and ator(world, "rosalia")["revelado"] is False
    world = narrador_marca(no_casarao(vila()), "paiLocalizado")
    assert marcos(world)["paiLocalizado"] is False and ator(world, "capataz")["revelado"] is False


# --------------------------------------------------------------------------- camada 1: a colaboração


def test_pistas_acumulam_ate_a_colaboracao_e_a_suspeita_fica_incompleta():
    passo = achar(vila(), "examino os recibos que Bráulio assina", pedido("investigacao"), sucesso_simples)["mundo"]
    assert reveladas(passo, "rosalia") == {"recibos"} and marcos(passo)["ferroRastreado"] is False  # peso 2 de 3
    assert pontos.estados(passo)["recibos"] == "achado"
    world = colaboracao_revelada()
    rosalia = ator(world, "rosalia")
    assert reveladas(world, "rosalia") == {"recibos", "mastins"}
    assert rosalia["revelado"] is True and marcos(world)["ferroRastreado"] is True  # o motor marca
    # Suspeita incompleta: o estado sabe da colaboração, não da coerção.
    assert npcs.coacao_sabida(world, rosalia) is False and not rosalia.get("aliada")
    assert marcos(world)["paiLocalizado"] is False
    nota = " ".join(npcs.contexto_narrador(world))
    assert "SEGREDO até o motor confirmar" in nota and "porão do casarão" in nota


def test_pista_repetida_nao_soma_peso():
    passo = achar(vila(), "examino os recibos que Bráulio assina", pedido("investigacao"), sucesso_simples)["mundo"]
    res = turno(passo, "examino os recibos que Bráulio assina", pedido("investigacao"))
    assert (res.get("rolagem") or {}).get("repetida") or not passou(res)  # já resolvido: não rola de novo
    de_novo = res["mundo"]
    assert reveladas(de_novo, "rosalia") == {"recibos"} and marcos(de_novo)["ferroRastreado"] is False


def test_conversar_com_rosalia_sobre_o_casarao_so_reforca_a_suspeita_errada():
    world = achar(vila(), "converso com Rosália sobre o casarão", pedido("intuicao"), sucesso_simples)["mundo"]
    assert reveladas(world, "rosalia") == {"silencio"}
    assert npcs.coacao_sabida(world, ator(world, "rosalia")) is False


# --------------------------------------------------------------------------- confronto: colaboração x coerção


def test_confrontar_so_com_a_colaboracao_ela_foge_e_o_casarao_fica_alerta():
    world = colaboracao_revelada()
    res = turno(world, "Sei que é você quem escreve os recibos, Rosália", pedido("intimidacao"))
    mundo = res["mundo"]
    rosalia, capataz = ator(mundo, "rosalia"), ator(mundo, "capataz")
    assert rosalia["fugiu"] is True and rosalia["estado"] == "evasivo" and not rosalia.get("aliada")
    assert rosalia["locais"] == ["casarao"] and any("casarão de Bráulio" in p for p in mundo["pistas"])
    # Ela correu para o vilão: o capataz do casarão fica alerta (procura ativamente, protege os fundos).
    assert capataz["estado"] == "alerta" and rosalia["avisou"] is True
    assert any("mastins do casarão latem" in linha for linha in res["linhas"])
    casarao = no_casarao(mundo)
    assert npcs.percepcao_passiva(ator(casarao, "capataz"), casarao)[0] == 18
    contexto = npcs.contexto_do_teste(casarao, pedido("investigacao"), "examino os fundos do casarao")
    assert contexto["pista"] == "grade" and contexto["cd"] == 17  # investigar +2 com ele em alerta
    assert marcos(mundo)["paiLocalizado"] is False  # o porão segue escondido


def test_sabendo_da_coercao_confrontar_a_faz_aliada_e_ela_entrega_os_fundos():
    world = colaboracao_revelada()
    res = coercao_pela_noite(world)
    mundo = res["mundo"]
    assert "noite" in reveladas(mundo, "rosalia") and npcs.coacao_sabida(mundo, ator(mundo, "rosalia")) is True
    assert not ator(mundo, "rosalia").get("aliada")  # saber não é confrontar
    assert "já sabe da coerção" in " ".join(npcs.contexto_narrador(mundo))
    res = turno(mundo, "Sei que é você quem escreve os recibos, Rosália", pedido("intimidacao"))
    mundo = res["mundo"]
    rosalia = ator(mundo, "rosalia")
    # A mesma acusação, outro resultado: ela não foge, vira aliada e o casarão não é avisado.
    assert rosalia["aliada"] is True and rosalia["fugiu"] is False and rosalia["estado"] == "normal"
    assert ator(mundo, "capataz")["estado"] == "normal" and not rosalia.get("avisou")
    assert "troca" in reveladas(mundo, "capataz")  # ela entrega a hora em que os fundos ficam sem vigia
    assert any("Rosália desaba" in linha for linha in res["linhas"])
    assert "ALIADA do protagonista" in " ".join(npcs.contexto_narrador(mundo))
    # Aliada, ela não foge nem da violência.
    depois = turno(mundo, "Sei que você mentiu para mim, Rosália", pedido("intimidacao"))["mundo"]
    assert ator(depois, "rosalia")["aliada"] is True and ator(depois, "rosalia")["fugiu"] is False


def test_a_pista_certa_antes_da_colaboracao_leva_a_confissao():
    """Só a pista da noite (peso 1): falar com ela já sabendo da coerção a faz confessar; o motor marca ferroRastreado."""
    mundo = coercao_pela_noite(vila())["mundo"]
    assert ator(mundo, "rosalia")["revelado"] is False and marcos(mundo)["ferroRastreado"] is False
    res = turno(mundo, "converso com Rosália sobre o pai dela", pedido("persuasao"))
    assert ator(res["mundo"], "rosalia")["aliada"] is True
    assert ator(res["mundo"], "rosalia")["revelado"] is True and marcos(res["mundo"])["ferroRastreado"] is True


# --------------------------------------------------------------------------- marco novo: o porão


def test_seguir_o_capataz_despercebido_acha_o_porao_e_vira_o_tabuleiro():
    world = no_casarao(colaboracao_revelada())
    res = achar(world, "sigo o capataz sem ser visto pela porta dos fundos", pedido("furtividade"), sucesso_simples)
    mundo = res["mundo"]
    capataz, rosalia = ator(mundo, "capataz"), ator(mundo, "rosalia")
    # porao pelo seguir; troca, entregue pela Rosália ao virar aliada com o pai localizado.
    assert reveladas(mundo, "capataz") == {"porao", "troca"} and capataz["revelado"] is True
    assert marcos(mundo)["paiLocalizado"] is True and capataz["percebe"] == "nada"  # o motor marca, ninguém viu
    # Pai localizado: Rosália vira aliada e a vila para de pagar; o capataz fica sem os capangas.
    assert rosalia["aliada"] is True and mundo["vilaParouDePagar"] is True and "aliado" not in capataz
    assert any("ninguém paga o pedágio hoje" in linha for linha in res["linhas"])
    assert "Bráulio está sem capangas" in " ".join(npcs.contexto_narrador(mundo))


def test_percebido_no_caminho_o_capataz_fica_atento_e_o_porao_segue_escondido():
    world = no_casarao(colaboracao_revelada())
    mundo = achar(world, "sigo o capataz sem ser visto pela porta dos fundos", pedido("furtividade"), falhou)["mundo"]
    capataz = ator(mundo, "capataz")
    assert capataz["percebe"] in {"movimento", "presenca"} and capataz["suspeita"] >= 3
    assert capataz["estado"] != "normal" and marcos(mundo)["paiLocalizado"] is False
    assert reveladas(mundo, "capataz") == set()


def test_percebido_com_o_casarao_alerta_ele_chama_os_capangas():
    world = colaboracao_revelada()
    world = turno(world, "Sei que é você quem escreve os recibos, Rosália", pedido("intimidacao"))["mundo"]
    casarao = no_casarao(world)
    assert ator(casarao, "capataz")["estado"] == "alerta"
    mundo = achar(casarao, "sigo o capataz sem ser visto pela porta dos fundos", pedido("furtividade"), falhou)["mundo"]
    capataz = ator(mundo, "capataz")
    assert capataz["estado"] == "hostil" and capataz["aliadoChamado"] is True
    assert capangas(mundo) is not None and capangas(mundo)["ativo"] is True  # ser visto vira luta
    assert marcos(mundo)["paiLocalizado"] is False


def test_vencer_os_capangas_acha_o_porao_a_forca():
    world = colaboracao_revelada()
    world = turno(world, "Sei que é você quem escreve os recibos, Rosália", pedido("intimidacao"))["mundo"]
    mundo = achar(no_casarao(world), "sigo o capataz sem ser visto pela porta dos fundos", pedido("furtividade"),
                  falhou)["mundo"]
    capangas(mundo)["vida"] = 0
    npcs.sincronizar(mundo)
    # Cartão 365: a queda revela, o passo fica pulado (não cumprido); a coerção segue sabida pelo marco.
    assert ator(mundo, "capataz")["revelado"] is True and desfecho.foi_pulado(marcos(mundo)["paiLocalizado"])
    linhas: list[str] = []
    npcs.coacao_no_mundo(mundo, linhas)
    # Fugida e já no casarão, Rosália vê o pai localizado e passa para o lado do herói.
    assert ator(mundo, "rosalia")["aliada"] is True and ator(mundo, "rosalia")["fugiu"] is False


def test_distrair_o_capataz_baixa_a_percepcao_dele():
    world = no_casarao(colaboracao_revelada())
    antes = npcs.percepcao_passiva(ator(world, "capataz"), world)[0]
    mundo = achar(world, "jogo uma pedra para distrair o capataz", pedido("enganacao"), passou)["mundo"]
    assert ator(mundo, "capataz")["distraido"] > 0
    assert npcs.percepcao_passiva(ator(mundo, "capataz"), mundo)[0] == antes - 5 == 8


def test_interrogatorio_e_observacao_tambem_acham_o_porao():
    world = no_casarao(colaboracao_revelada())
    passo = achar(world, "interrogo o capataz sobre o casarão", pedido("persuasao"),
                  sucesso_simples)["mundo"]
    assert reveladas(passo, "capataz") == {"bebida"} and marcos(passo)["paiLocalizado"] is False  # peso 2 de 3
    mundo = achar(passo, "observo o que o capataz leva no cinto", pedido("percepcao"), sucesso_simples)["mundo"]
    assert {"bebida", "chave"} <= reveladas(mundo, "capataz") and marcos(mundo)["paiLocalizado"] is True
    assert ator(mundo, "rosalia")["aliada"] is True  # o porão prova a coerção: ela vira e entrega a "troca"


# --------------------------------------------------------------------------- o que muda no Bráulio


def _diante_de_braulio(vila_parada):
    """Casarão visitado (o capataz em cena), colaboração revelada; com ou sem a vila parada."""
    world = no_casarao(colaboracao_revelada())
    if vila_parada:
        world = achar(world, "sigo o capataz sem ser visto pela porta dos fundos", pedido("furtividade"),
                      sucesso_simples)["mundo"]
        assert world["vilaParouDePagar"] is True
    return world


def test_atacar_braulio_sem_a_vila_parada_traz_os_capangas():
    mundo = turno(_diante_de_braulio(False), "Ataco Bráulio Pedágio com a espada", ATAQUE)["mundo"]
    assert chefe(mundo)["ativo"] is True
    assert capangas(mundo) is not None and capangas(mundo)["ativo"] is True


def test_com_a_vila_parada_braulio_luta_sem_capangas():
    mundo = turno(_diante_de_braulio(True), "Ataco Bráulio Pedágio com a espada", ATAQUE)["mundo"]
    assert chefe(mundo)["ativo"] is True and capangas(mundo) is None
    assert ator(mundo, "rosalia")["aliada"] is True and ator(mundo, "rosalia")["fugiu"] is False


def test_a_vila_parada_tira_da_luta_os_capangas_que_ja_estavam_nela():
    world = colaboracao_revelada()
    world = turno(world, "Sei que é você quem escreve os recibos, Rosália", pedido("intimidacao"))["mundo"]
    mundo = achar(no_casarao(world), "sigo o capataz sem ser visto pela porta dos fundos", pedido("furtividade"),
                  falhou)["mundo"]
    assert capangas(mundo)["ativo"] is True
    mundo["progressoConclusao"]["paiLocalizado"] = True  # o porão achado (o motor, no turno seguinte)
    linhas: list[str] = []
    npcs.coacao_no_mundo(mundo, linhas)
    assert mundo["vilaParouDePagar"] is True
    assert capangas(mundo)["ativo"] is False and capangas(mundo)["superado"] is True


def test_estado_das_duas_camadas_sobrevive_a_retomada():
    mundo = turno(coercao_pela_noite(colaboracao_revelada())["mundo"],
                  "converso com Rosália sobre o pai dela", pedido("persuasao"))["mundo"]
    retomado = json.loads(json.dumps(mundo))
    assert ator(retomado, "rosalia")["aliada"] is True and "troca" in reveladas(retomado, "capataz")
    assert npcs.coacao_sabida(retomado, ator(retomado, "rosalia")) is True
