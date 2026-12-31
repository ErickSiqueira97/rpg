"""Cartão 365 — Nota 91 · Missões: o marco só conta quando a ação acontece.

Item 3: vencer o Guardião na luta revelava quem ele é (fato) e, junto, dava "Causa do farol descoberta" como
cumprida, sem pista nenhuma. A queda revela o nome; o passo de investigar fica pulado, e tela, Diário e narrador
falam dele pelo objetivo, nunca pelo resultado.
"""

from app import desfecho
from app.catalog import ensure_level_one_marks
from app.diario_guilda import entradas_do_mundo
from app.engine import npcs
from app.engine.sheet import blank_sheet
from app.missions import STARTER
from app.story import Character, initial_world

ATTRS = {"forca": 13, "agilidade": 10, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 15}


def _farol() -> dict:
    sheet = ensure_level_one_marks(blank_sheet("devoto", ATTRS))
    return initial_world(Character("c", "u", "Taro", "Porto", "Devoto", "", dict(ATTRS), sheet), STARTER)


def _guardiao(world: dict) -> dict:
    return next(e for e in world["inimigos"] if e.get("final"))


def test_vencer_o_guardiao_sem_pistas_nao_descobre_a_causa():
    world = _farol()
    _guardiao(world)["vida"] = 0
    npcs.sincronizar(world)
    ator = next(a for a in npcs.atores(world) if a["id"] == "guardiao")
    assert ator["revelado"] is True, "a queda mostra quem ele era"
    valor = world["progressoConclusao"]["causaDescoberta"]
    assert desfecho.foi_pulado(valor) and valor is not True
    textos = [e["texto"] for e in entradas_do_mundo(world) if e["tipo"] == "marco"]
    assert textos and not any("Causa do farol descoberta" in t for t in textos), textos
    assert any(t.endswith("(pulado)") for t in textos)


def test_as_pistas_continuam_cumprindo_a_causa():
    world = _farol()
    ator = next(a for a in npcs.atores(world) if a["id"] == "guardiao")
    npcs._revelar(world, ator, [], "pistas")
    assert world["progressoConclusao"]["causaDescoberta"] is True
    _guardiao(world)["vida"] = 0
    npcs.sincronizar(world)
    assert world["progressoConclusao"]["causaDescoberta"] is True, "a queda depois da descoberta não desfaz nada"


def test_o_narrador_ouve_o_objetivo_contornado_nao_o_resultado():
    world = _farol()
    world["fimLiberado"] = True
    linhas = " ".join(desfecho.linhas_narrador(world))
    assert "FIM LIBERADO" in linhas and "contornados" in linhas
    assert "Causa do farol descoberta" not in linhas


# --------------------------------------------------------------------------- item 1: o chefe não cai num golpe só
def test_faixa_de_vida_passa_do_maior_golpe_do_nivel():
    from app.validar_historias import faixa_de_vida, golpe_maximo
    from scripts.gerador.entrada import faixa_de_vida as faixa_do_importador

    for nivel in range(1, 21):
        vmin, vmax = faixa_de_vida(nivel)
        assert golpe_maximo(nivel) < vmin <= vmax
        assert faixa_do_importador(nivel) == (vmin, vmax), "importador e verificador com a mesma régua"
    assert faixa_de_vida(1)[0] == 16 and STARTER.final_enemy[2] >= 16


def test_verificador_pega_chefe_de_um_golpe_no_catalogo():
    from dataclasses import replace

    from app.validar_historias import validar_historias, validar_roteiro

    assert validar_historias() == []
    fraco = replace(STARTER, final_enemy=("guardiao_farol", "Guardião do Farol de Véspera", 8, 12))
    assert any("vida 8 fora da faixa" in e for e in validar_roteiro(fraco))


# --------------------------------------------------------------------------- itens 5 e 6: a Prova
def _prova_na_decisao() -> dict:
    from app.engine import prova

    sheet = {"nivel": 1, "classeId": "cacador", "pericias": [], "salvaguardas": []}
    world = prova.preparar({"roteiroId": prova.PROVA_ID, "progressoConclusao": {}, "vida": 9, "vidaMax": 9}, sheet)
    world["prova"]["etapa"] = "combate"
    world["inimigos"][0]["vida"] = 0
    prova.depois(world, {"linhas": []})
    return world


def test_as_tres_saidas_da_prova_3_sao_botoes():
    import re

    from app.engine import prova
    from app.engine.npcs import mundo_publico

    world = _prova_na_decisao()
    decisao = mundo_publico(world)["decisaoFinal"]
    assert decisao["ativa"] is True
    assert [o["rotulo"] for o in decisao["opcoes"]] == ["Proteger o recruta", "Pegar o selo", "Recuar com a informação"]
    # Cada botão decide a saída dele no motor (o primeiro padrão que casa é o dela).
    for (nome, _padrao), opcao in zip(((n, p) for n, (p, _c, _e) in prova.DECISOES.items()), decisao["opcoes"]):
        texto = prova._fold(opcao["texto"])
        assert next(n for n, (p, _c, _e) in prova.DECISOES.items() if re.search(p, texto)) == nome
    antes = {**world, "prova": {**world["prova"], "etapa": "combate"}}
    assert "decisaoFinal" not in (mundo_publico(antes) or {}), "fora da etapa da decisão, nada de botões"


def test_objetivos_da_prova_em_ordem_na_previa():
    from app.engine.prova import PROVA
    from app.previa import objetivos_publicos

    textos = [e["objetivo"] for e in objetivos_publicos(PROVA)]
    assert textos[0] != "Por descobrir.", textos
    visiveis = [t != "Por descobrir." for t in textos]
    assert visiveis == sorted(visiveis, reverse=True), f"um passo escondido antes de um visível: {textos}"
