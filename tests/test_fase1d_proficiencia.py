"""Fase 1d, item 1: perícia da raça na ficha, especialização no teste de crime e a linha itemizada
("5 + 0 + 2 proficiência")."""

import json
import re

from app.catalog import ensure_level_one_marks
from app.engine.acao_comum import soma_do_teste
from app.engine.acao_fontes import _maybe_crime
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import apply_sheet_traits, blank_sheet, pericias_da_raca, pericias_proficientes
from app.missions import STARTER
from app.story import Character, initial_world

ATTRS = {"forca": 10, "agilidade": 10, "vigor": 14, "percepcao": 10, "intelecto": 10, "essencia": 10}


def _heroi(classe="cacador", raca="humano", **extra):
    sheet = blank_sheet(classe, ATTRS, race_id=raca)
    sheet.update(extra)
    sheet = apply_sheet_traits(sheet, ATTRS)
    return Character("c", "u", "Rizzo", "Porto", classe, "", ATTRS, ensure_level_one_marks(sheet))


def test_humano_ganha_a_pericia_da_raca_na_ficha():
    heroi = _heroi()
    assert heroi.sheet["periciasRaca"] == ["intuicao"]  # percepção já vinha da classe
    assert "intuicao" in heroi.sheet["pericias"]


def test_escolha_da_criacao_vale_e_raca_sem_pericia_nao_ganha():
    assert _heroi(periciasRaca=["atletismo"]).sheet["periciasRaca"] == ["atletismo"]
    rochoso = _heroi(raca="rochoso")
    assert "periciasRaca" not in rochoso.sheet
    assert pericias_da_raca(rochoso.sheet) == []


def test_ficha_antiga_de_humano_conta_a_pericia_no_teste():
    antiga = blank_sheet("cacador", ATTRS)  # nunca passou por apply_sheet_traits com a regra nova
    assert "intuicao" not in antiga["pericias"]
    assert "intuicao" in pericias_proficientes(antiga)


def test_linha_do_teste_itemiza_atributo_e_proficiencia():
    assert soma_do_teste(5, 0, 2, 0, 2) == "5 + 0 + 2 proficiência"
    assert soma_do_teste(5, -1, 2, 2, 4) == "5 − 1 + 2 proficiência + 2 especialização + 1 outros"
    world = initial_world(_heroi(), STARTER)
    intent = parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": "intuicao",
                                                                      "dificuldade": "medio", "alvo": "guarda"}}))
    res = resolve_action(character=_heroi(), world=world, action="Leio o guarda.", intent=intent,
                         seed="s", mode="missao", profile="normal", abertura=False, now=0)
    linha = next(x for x in res["linhas"] if x.startswith("🎲"))
    assert re.search(r": \d+ \+ 0 \+ 2 proficiência = \d+ vs CD", linha), linha
    assert res["rolagem"]["prof"] == 2


def test_especializacao_volta_ao_teste_de_crime():
    sombra = _heroi(classe="sombra")
    assert "furtividade" in sombra.sheet["especializacao"]
    world = initial_world(sombra, STARTER)
    linha = _maybe_crime(sombra, sombra.sheet, world, "Faço o furto da bolsa do mercador.", "s")[0]
    assert "+ 2 proficiência + 2 especialização =" in linha, linha
    dado = int(re.search(r"crime: (\d+)", linha).group(1))
    assert world["ultimoCrime"]["furtividade"] == dado + 0 + 2 + 2
