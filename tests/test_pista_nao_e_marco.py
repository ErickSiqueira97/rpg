"""Pista é fato descoberto, nunca status de marco (relato do Wendel, 20/12, "O relicário perdido").

O narrador nomeou a pista "Pista do relicário seguida (validada)", a tela a mostrou como sucesso e o jogador leu que o
passo estava cumprido. O motor estava certo: faltava o texto honesto e a dica do que falta. Sem rede e sem IA."""

import pytest

from app import desfecho, marco_acao
from app.catalog import ensure_level_one_marks
from app.engine.npcs import mundo_publico
from app.engine.sheet import blank_sheet
from app.rotina import ROTINAS
from app.story import SYSTEM_PROMPT, Character, apply_engine_updates, initial_world, validate_narrator_patch

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
RELICARIO = next(s for s in ROTINAS.values() if s.markers[0][0] == "pistaSeguida")
ROTULO = "Pista do relicário seguida"
FATO = "Pegadas frescas levam ao moinho velho"
ACAO = "Sigo a pista do relicário perdido"
OLHAR = "Olho em volta"
SEM_TESTE = {"testes": [], "inimigoCaiu": False}
VENCIDO = {"testes": [{"tipo": "teste", "pericia": "sobrevivencia", "resultado": "sucesso"}], "inimigoCaiu": False}
FALHOU = {**SEM_TESTE, "falhou": True}


def _mundo():
    hero = Character("c", "u", "Wendel", "Cinzário", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))
    return initial_world(hero, RELICARIO)


def _pistas(*pistas, texto=OLHAR, progresso=SEM_TESTE):
    return validate_narrator_patch(_mundo(), {"pistas": list(pistas)}, texto, progresso=progresso)[1].get("pistas")


@pytest.mark.parametrize("pista", [
    ROTULO,
    ROTULO + " (validada)",
    "pista do RELICARIO seguida.",
    "Nova pista: " + ROTULO,
    "Parcial: " + ROTULO,
    "Guardião do relicário superado",  # rótulo de outro marco aberto
    "Seguir a pista",  # o objetivo da tela também não é um fato
    "Pista cumprida",
    "A pista foi validada pelo grupo",
    "Objetivo concluído",
    "Etapa completa",
    "(validada)",
])
def test_pista_que_declara_marco_e_barrada(pista):
    assert _pistas(pista, FATO) == [FATO]


@pytest.mark.parametrize("pista", [
    FATO + " (validada)",
    FATO + " [CONCLUÍDA]",
    FATO + " — cumprida",
    FATO + ": confirmada.",
    FATO + " (pista validada)",
    "Pista validada: " + FATO,
    "Marco cumprido - " + FATO,
])
def test_selo_de_conclusao_sai_e_o_fato_fica(pista):
    assert _pistas(pista) == [FATO]


@pytest.mark.parametrize("pista", [
    FATO,
    "A pista seguida pelo explorador termina no porto",
    "O relicário guarda a lista completa dos devedores",
    "O moleiro viu o explorador (antes da chuva)",
    "O guardião do relicário teme fogo",
    "Parcial: a tranca cede com calor",
    "O lacre da carta: partido ao meio",
])
def test_pista_normal_passa_intacta(pista):
    assert _pistas(pista) == [pista]


def test_falha_continua_dando_so_uma_parcial():
    assert _pistas(FATO, "Outra marca no chão", progresso=FALHOU) == ["Parcial: " + FATO]
    assert _pistas(FATO + " (validada)", progresso=FALHOU) == ["Parcial: " + FATO]
    assert not _pistas(ROTULO, progresso=FALHOU)


def test_barrar_o_texto_nao_tira_o_credito_do_motor():
    # Teste vencido mirando um marco narrativo comum: o marco fecha como antes, só o texto enganoso não entra no
    # Diário. O relicário não serve mais de exemplo aqui: desde a rotina-achado (investigação), o pistaSeguida dele
    # só fecha quando o motor identifica o guardião (teste abaixo). A praga tem o mesmo molde sem ator.
    praga = next(s for s in ROTINAS.values() if s.markers[0][0] == "origemAchada")
    hero = Character("c", "u", "Wendel", "Cinzário", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))
    world = initial_world(hero, praga)
    _, updates = validate_narrator_patch(world, {"pistas": ["Origem da praga encontrada (validada)"]},
                                         "Sigo os rastros até a origem da praga", progresso=VENCIDO)
    assert not updates.get("pistas")
    assert updates["marcos"] == {"origemAchada": True}
    apply_engine_updates(world, updates)
    assert world["progressoConclusao"]["origemAchada"] and not world.get("pistas")


def test_relicario_so_fecha_a_pista_pela_identificacao_do_guardiao():
    # Rotina-achado: o pistaSeguida do relicário é marcoAoIdentificar do guardião. Teste vencido genérico não o
    # fecha (o texto enganoso continua barrado); a identificação pelo motor fecha.
    from app.engine.npcs import atores, revelar

    world = _mundo()
    _, updates = validate_narrator_patch(world, {"pistas": [ROTULO + " (validada)"]}, ACAO, progresso=VENCIDO)
    assert not updates.get("pistas")
    assert not (updates.get("marcos") or {}).get("pistaSeguida")
    apply_engine_updates(world, updates)
    assert not world["progressoConclusao"].get("pistaSeguida") and not world.get("pistas")
    revelar(world, atores(world)[0]["id"])
    assert world["progressoConclusao"]["pistaSeguida"]


def test_prompt_proibe_dizer_que_o_marco_foi_cumprido():
    regras = SYSTEM_PROMPT.partition("- Responda só neste formato")[0]  # o narrador único usa só esta parte
    for texto in (regras, *marco_acao._NOTAS.values()):
        assert "rótulo de marco" in texto
        for selo in ("validada", "cumprida", "concluída"):
            assert selo in texto


def _no_do_mapa(publico, marco):
    return next(n for n in publico["mapa"]["nos"] if n["id"] == "obj-" + marco)


def test_dica_do_marco_pendente_e_servida_fora_do_fim_travado():
    world = _mundo()
    publico = mundo_publico(world)
    dica = desfecho.dica_do_marco(world)
    assert dica.startswith("Falta: seguir a pista, em ")
    assert "dicaDoMarco" not in world and "decisaoFinal" not in publico  # não está travado
    assert publico["dicaPendente"] == {"marco": "pistaSeguida", "texto": dica}
    assert _no_do_mapa(publico, "pistaSeguida")["objetivos"][0]["dica"] == dica
    # A dica é só do marco pendente: no nó do outro marco ela não aparece. Com a névoa (#313), o
    # guardiaoVencido começa coberto e o ponto coberto não carrega objetivos — a garantia é a mesma.
    assert all("dica" not in objetivo for objetivo in _no_do_mapa(publico, "guardiaoVencido")["objetivos"])


def test_dica_passa_para_o_proximo_marco_pendente():
    world = _mundo()
    world["progressoConclusao"]["pistaSeguida"] = True
    publico = mundo_publico(world)
    assert publico["dicaPendente"]["marco"] == "guardiaoVencido"
    assert "dica" not in _no_do_mapa(publico, "pistaSeguida")["objetivos"][0]


def test_com_o_fim_liberado_a_dica_nao_cobra_o_passo_contornado():
    world = _mundo()
    world["fimLiberado"] = "recusas"
    assert mundo_publico(world)["dicaPendente"]["marco"] == "guardiaoVencido"


@pytest.mark.parametrize("mudanca", [
    {"progressoConclusao": {"pistaSeguida": True, "guardiaoVencido": True}},
    {"objetivoStatus": "concluida"},
    {"objetivoStatus": "falhou"},
    {"derrota": True},
    {"roteiroId": ""},
])
def test_sem_marco_do_meio_a_cumprir_nao_ha_dica(mudanca):
    publico = mundo_publico({**_mundo(), **mudanca})
    assert "dicaPendente" not in publico
    assert not any("dica" in o for n in (publico.get("mapa") or {}).get("nos") or [] for o in n["objetivos"])
