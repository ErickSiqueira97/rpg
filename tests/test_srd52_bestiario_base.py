"""SRD 5.2.1, Etapa 3, PR inicial: conversão das fichas, ação especial do inimigo, a Caçada e as lutas por rank."""

import json
import sys
from pathlib import Path

from app import bestiario, cacada
from app import rotina as R
from app.engine import acao_especial
from app.engine import condicoes as cond
from app.story import Character, initial_world

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import cacada_lutas  # noqa: E402
import srd52_bestiario as conv  # noqa: E402

ATTRS = {"forca": 10, "agilidade": 14, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}

# Ficha no formato do catálogo do SRD (só os campos que a conversão lê).
DRAGAO = {
    "index": "dragao-teste", "name": "Test Dragon", "type": "dragon", "challenge_rating": 17, "hit_points": 256,
    "armor_class": [{"value": 19}], "strength": 27, "dexterity": 10, "constitution": 25, "intelligence": 16,
    "wisdom": 13, "charisma": 23,
    "proficiencies": [{"value": 6, "proficiency": {"index": "saving-throw-dex"}}],
    "damage_immunities": ["fire"], "damage_resistances": [], "damage_vulnerabilities": [],
    "condition_immunities": [{"index": "frightened"}],
    "legendary_actions": [{"name": "x"}],
    "actions": [
        {"name": "Multiattack", "actions": [{"action_name": "Rend", "count": "3"}]},
        {"name": "Rend", "attack_bonus": 14, "damage": [{"damage_type": {"index": "slashing"}, "damage_dice": "1d10+8"},
                                                        {"damage_type": {"index": "fire"}, "damage_dice": "2d4"}]},
        {"name": "Fire Breath", "dc": {"dc_type": {"index": "dex"}, "dc_value": 21},
         "damage": [{"damage_type": {"index": "fire"}, "damage_dice": "17d6"}]},
    ],
}
LOBO = {**DRAGAO, "index": "lobo-teste", "type": "beast", "challenge_rating": 0.25, "hit_points": 11,
        "armor_class": [{"value": 12}], "legendary_actions": [], "condition_immunities": [], "damage_immunities": [],
        "proficiencies": [],
        "actions": [{"name": "Bite", "attack_bonus": 4, "damage": [{"damage_type": {"index": "piercing"}, "damage_dice": "1d6+2"}]},
                    {"name": "Howl", "dc": {"dc_type": {"index": "wis"}, "dc_value": 11}, "desc": "The target is frightened."}]}
TEXTOS = {"id": "x", "nome": "Criatura", "lore": "l", "pergunta": "p", "pista": "q"}


def test_conversao_fica_nas_faixas_do_jogo():
    f = conv.converter(DRAGAO, TEXTOS, [DRAGAO])
    assert (f["nivel"], f["rank"], f["tipo"], f["lugar"]) == (17, "S", "dragao", "cinzario")
    assert conv.faixa_de_vida(17)[0] <= f["vida"] <= conv.faixa_de_vida(17)[1] < 256  # chefe: topo da faixa
    assert f["vida"] == conv.faixa_de_vida(17)[1] and f["chefe"]
    assert f["ca"] == 19 and f["ataque"] == conv.ataque_do_nivel(17) + 1 and f["qtdDados"] <= 4
    assert f["imunidades"] == ["fogo"] and f["imunesCondicao"] == ["amedrontado"]
    assert f["salvaguardas"]["agilidade"] == 6 and max(f["salvaguardas"].values()) <= f["ataque"]
    esp = f["especial"]
    assert esp["cd"] == 17 and esp["salvaguarda"] == "agilidade" and esp["dano"][0] <= 6 and esp["tipoDano"] == "fogo"
    lobo = conv.converter(LOBO, {**TEXTOS, "especialNome": "Uivo"}, [LOBO])
    assert (lobo["nivel"], lobo["rank"], lobo["tipo"]) == (1, "E", "besta")
    assert lobo["especial"] == {"nome": "Uivo", "salvaguarda": "percepcao", "cd": 11, "recarga": 3,
                                "condicao": "amedrontado", "rodadas": 2}
    assert lobo["origem_srd"] == "monsters:lobo-teste"


def test_arquivo_em_dia_com_os_textos():
    catalogo = json.loads(conv.CATALOGO.read_text(encoding="utf-8"))
    filtro = json.loads(conv.FILTRO.read_text(encoding="utf-8"))["tipos"]["monsters"]
    textos = {k: v for k, v in json.loads(conv.TEXTOS.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    assert conv.montar(catalogo, filtro, textos) == cacada.criaturas()


def _mundo_com(inimigo: dict) -> dict:
    return {"vida": 40, "vidaMax": 40, "inimigos": [inimigo], "zona": "corpo"}


def test_acao_especial_no_lugar_do_ataque_e_recarga():
    heroi = Character("c", "u", "Lia", "Porto", "Espadachim", "", dict(ATTRS), {"classeId": "espadachim", "nivel": 3})
    inimigo = {"id": "d", "nome": "Dragão", "vida": 50, "ativo": True,
               "especial": {"nome": "Sopro de Fogo", "salvaguarda": "agilidade", "cd": 40, "dano": [2, 6],
                            "tipoDano": "fogo", "condicao": "cego", "rodadas": 2, "recarga": 2}}
    mundo = _mundo_com(inimigo)
    atacam, linhas = acao_especial.separar(heroi, mundo, {"nivel": 3}, [inimigo], "s", "missao", "normal")
    assert atacam == [] and "Sopro de Fogo" in linhas[0] and "falha" in linhas[0]
    assert mundo["vida"] < 40 and cond.tem(mundo, "cego")
    for _ in range(2):  # recarga 2: as duas vezes seguintes são ataque normal
        atacam, linhas = acao_especial.separar(heroi, mundo, {"nivel": 3}, [inimigo], "s2", "missao", "normal")
        assert atacam == [inimigo] and linhas == []
    atacam, _ = acao_especial.separar(heroi, mundo, {"nivel": 3}, [inimigo], "s3", "missao", "normal")
    assert atacam == []
    # Nem no ataque de oportunidade, nem atordoado.
    assert acao_especial.separar(heroi, mundo, {}, [inimigo], "s4", "missao", "normal", oportunidade=True)[0] == [inimigo]
    cond.aplicar(inimigo, "atordoado", 1)
    assert acao_especial.separar(heroi, mundo, {}, [inimigo], "s5", "missao", "normal")[0] == [inimigo]


def test_criatura_imune_a_condicao():
    inimigo = {"nome": "Golem", "imunesCondicao": ["envenenado"]}
    assert not cond.aplicar(inimigo, "envenenado", 2) and not cond.tem(inimigo, "envenenado")
    assert cond.aplicar(inimigo, "caido", 1)


FICHA = {"nome": "Lobo Cinzento", "nivel": 1, "rank": "E", "lugar": "aquarela", "tipo": "besta", "vida": 9, "ca": 12,
         "ataque": 2, "dado": 6, "qtdDados": 1, "danoMod": 1, "tipoDano": "perfurante", "imunesCondicao": ["caido"],
         "especial": {"nome": "Uivo", "salvaguarda": "percepcao", "cd": 11, "condicao": "amedrontado", "rodadas": 2},
         "lore": "l", "pergunta": "p", "pista": "q"}


def test_cacada_vira_contrato_de_rotina(monkeypatch):
    script = R._montar_cacada("lobo_cinzento", FICHA)
    assert script.id == "rotina-caca-aquarela-e-lobo_cinzento" and R.eh_rotina(script.id)
    assert "Lobo Cinzento" in script.title and "{" not in " ".join(script.beats)
    monkeypatch.setitem(R.ROTINAS, script.id, script)
    assert R.mapa(script.id)["objetivos"][0]["marco"] == "rastroAchado"
    mundo = initial_world(Character("c", "u", "Lia", "Porto", "Espadachim", "", dict(ATTRS), {"classeId": "espadachim"}), script)
    inimigo = mundo["inimigos"][0]
    assert inimigo["id"] == "srd_lobo_cinzento" and inimigo["especial"]["nome"] == "Uivo"
    assert inimigo["imunesCondicao"] == ["caido"] and inimigo["tipoCriatura"] == "besta"
    # Com caçada no rank, ela entra no sorteio do quadro; sem caçada, o quadro é o de antes.
    monkeypatch.setattr(R, "CACADAS", {})
    sem = [s.id for s in R.oferta_do_dia("heroi", {"nivel": 1}, "2026-12-16")]
    monkeypatch.setattr(R, "CACADAS", {script.id: script})
    dias = [[s.id for s in R.oferta_do_dia("heroi", {"nivel": 1}, f"2026-12-{d:02d}")] for d in range(1, 29)]
    assert any(script.id in d for d in dias) and all(len(d) == 3 for d in dias)
    assert not any(s.startswith("rotina-caca") for s in sem)
    assert not any(script.id in [s.id for s in R.oferta_do_dia("heroi", {"nivel": 9}, f"2026-12-{d:02d}")] for d in range(1, 29))


def test_bestiario_tem_o_grupo_e_as_colecoes_nao_mudam():
    assert ("cacadas", "Caçadas") in bestiario.GRUPOS
    assert all(c.grupo != "cacadas" for c in bestiario.COLECIONAVEIS)
    assert len(bestiario.COLECIONAVEIS) == len([c for c in bestiario.CRIATURAS if c.grupo != "cacadas"])


def test_heroi_sozinho_vence_a_criatura_tipica_de_cada_rank():
    rel = cacada_lutas.relatorio()
    fracas = [(rank, classe, v) for rank, linha in rel.items() for classe, v in linha.items() if v < cacada_lutas.MINIMO]
    assert fracas == []
