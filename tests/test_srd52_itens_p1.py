"""SRD 5.2.1, Etapa 1, Parte 1: itens mágicos comuns e incomuns e os efeitos novos do motor (semente fixa)."""

import json

import pytest

from app import inventory, srd
from app.engine import condicoes as cond
from app.engine import effects, itens_uso, tatica
from app.engine.acao_vida import _apply_damage, _short_rest
from app.engine.equipment import EQUIPMENT
from app.engine.itens_srd import CONSUMIVEIS, JA_EXISTEM, PRECOS
from app.engine.resolve import resolve_action
from app.items import ITEMS, validar_catalogo
from app.shop import COMERCIANTES
from app.story import Character
from app.termos import termos_proibidos
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 10, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 10, "essencia": 14}
# Registros Comum e Incomum que esperam outra etapa (munição, tridente; a azagaia entrou no Lote M4; a varinha dos mísseis entrou no Lote M2) e as famílias
# genéricas (o +1 entrou em itens prontos; +2 e +3 vêm nas Partes 2 e 3).
ESPERAM = {"ammunition", "ammunition-1", "trident-of-fish-command",
           "weapon", "shield", "wand-of-the-war-mage"}


def _filtro_itens() -> list[dict]:
    filtro = json.loads((srd.PASTA / "filtro.json").read_text(encoding="utf-8"))
    return filtro["tipos"]["magic-items"]


def _mundo(*equipados: str, **extra) -> dict:
    base = {"vida": 30, "vidaMax": 30, "pe": 4, "peMax": 14, "energia": 4, "zona": "corpo", "inventario": [],
            "equipados": {EQUIPMENT[i]["slot"]: {"id": i, "nome": EQUIPMENT[i]["nome"]} for i in equipados},
            "inimigos": [{"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 11, "ativo": True,
                          "zona": "corpo", "ataque": 4, "dado": 6, "danoMod": 2, "salvaguarda": -20}]}
    base.update(extra)
    return base


def test_parte_1_cobre_os_comuns_e_incomuns_do_filtro():
    origens = {str(item.get("origem_srd") or "").split(":", 1)[-1] for item in ITEMS.values()}
    parte_1 = {r["index"] for r in _filtro_itens()
               if r["status"] != "fora" and str(r.get("raridade") or "").startswith(("Comum", "Incomum"))}
    assert len(parte_1) == 81
    assert parte_1 - ESPERAM <= origens, sorted(parte_1 - ESPERAM - origens)
    assert {"potions-of-healing", "spell-scroll"} <= origens


def test_catalogo_valido_e_tudo_a_venda_menos_o_frasco():
    assert validar_catalogo() == []
    ofertas = {o.get("itemId") for o in COMERCIANTES["porto_vespera"]["ofertas"]}
    assert set(PRECOS) <= ofertas and "frasco_enganoso" not in ofertas
    from app.engine import itens_srd

    parte_1 = set(itens_srd.montar(EQUIPMENT)) | set(CONSUMIVEIS)
    novos = [k for k, item in ITEMS.items() if item.get("origem_srd") and k in parte_1]
    assert set(novos) == set(PRECOS) | {"frasco_enganoso"}
    for chave in novos:
        assert ITEMS[chave]["raridade"] in {"comum", "incomum"}, chave
        assert termos_proibidos(ITEMS[chave]["nome"] + " " + ITEMS[chave]["descricao"]) == [], chave
        assert "mitral" not in ITEMS[chave]["nome"].lower() and "mithril" not in ITEMS[chave]["nome"].lower()


@pytest.mark.parametrize("efeito", [
    {"tipo": "bonus_dano", "bonus": 4},
    {"tipo": "atributo_minimo", "atributo": "forca", "valor": 21},
    {"tipo": "atributo_minimo", "atributo": "sorte", "valor": 19},
    {"tipo": "uso_por_missao", "usos": 1, "condicao": "cego", "alvo": "inimigo", "cd": 18},
    {"tipo": "uso_por_missao", "usos": 1, "dano": [7, 6], "tipoDano": "fogo", "alvo": "inimigo"},
    {"tipo": "uso_por_missao", "usos": 1, "condicao": "voando", "alvo": "inimigo"},
    {"tipo": "uso_por_missao", "usos": 1, "condicao": "cego", "alvo": "todos"},
    {"tipo": "uso_por_missao", "usos": 1, "rodadas": 4, "condicao": "cego", "alvo": "inimigo"},
])
def test_catalogo_recusa_acima_do_teto(efeito):
    assert effects.validar_efeito(efeito)


def test_dano_fixo_a_distancia_e_teto_de_tres():
    mundo = _mundo("bracadeiras_arqueiro")
    assert effects.bonus_dano(mundo, distancia=True)[0] == 2
    assert effects.bonus_dano(mundo, distancia=False)[0] == 0
    mundo = _mundo("bracadeiras_arqueiro", "espada_longa_tempera", "arco_longo_tempera")
    assert effects.bonus_dano(mundo, distancia=True)[0] == 3


def test_arma_de_tempera_soma_no_ataque_e_no_dano():
    item = EQUIPMENT["espada_longa_tempera"]
    base = EQUIPMENT["espada_longa"]
    assert item["dado"] == base["dado"] and item["slot"] == "arma"
    flat, _a, _d, _n = effects.bonus_teste(_mundo("espada_longa_tempera"), kind="ataque", ability="forca")
    assert flat == 1


def test_duas_armas_so_a_do_golpe_soma_cartao_298():
    """Relato real: machado + arco equipados, o golpe de machado somava o +3 do arco."""
    corpo = _mundo("matadora_colossos", "arco_longo_tempera_tripla")
    longe = {**corpo, "zona": "longe"}
    dano, notas = effects.bonus_dano(corpo, distancia=False)
    assert (dano, notas) == (1, ["a Matadora de Colossos +1"])
    dano, notas = effects.bonus_dano(longe, distancia=True)
    assert (dano, notas) == (3, ["o arco longo de têmpera tripla +3"])
    assert effects.bonus_teste(corpo, kind="ataque", ability="forca")[0] == 1
    assert effects.bonus_teste(longe, kind="ataque", ability="agilidade")[0] == 3
    # Fora do golpe as duas continuam equipadas (a ficha lista as duas).
    assert len([n for n, e in effects.efeitos_equipados(corpo) if e["tipo"] == "bonus_dano"]) == 2


def test_batuta_vale_so_na_tecnica():
    mundo = _mundo("batuta_compasso")
    assert effects.bonus_teste(mundo, kind="ataque", ability="forca")[0] == 0
    assert effects.bonus_ataque_tecnica(mundo) == 1


def test_manoplas_fixam_forca_em_19_sem_abaixar():
    mundo = _mundo("manoplas_ogro")
    assert effects.atributos_com_itens({"forca": 10}, mundo)["forca"] == 19
    assert effects.atributos_com_itens({"forca": 20}, mundo)["forca"] == 20
    assert effects.atributos_com_itens({"forca": 10}, _mundo())["forca"] == 10


def test_manoplas_valem_no_turno_do_motor():
    vistos = {}

    def turno(mundo):
        heroi = Character("c", "u", "Lia", "Porto", "Espadachim", "", dict(ATTRS), {"classeId": "espadachim", "nivel": 3})
        return resolve_action(character=heroi, world=em_combate(mundo), action="ataco o guarda",
                              intent={"tipo": "ataque", "intencao": "atacar"}, seed="m", mode="missao",
                              profile="normal", abertura=False, now=0)

    for chave, mundo in (("sem", _mundo()), ("com", _mundo("manoplas_ogro"))):
        res = turno(mundo)
        vistos[chave] = " ".join(res["linhas"])
    assert vistos["sem"] != vistos["com"]


def test_visao_no_escuro_pelo_item():
    assert not tatica.visao_no_escuro({"racaId": "humano"}, _mundo())
    assert tatica.visao_no_escuro({"racaId": "humano"}, _mundo("oculos_breu"))


def test_passo_livre_e_sem_critico_ligam_pelo_item():
    assert effects.tem_efeito(_mundo("botas_passo_alto"), "passo_livre")
    assert effects.tem_efeito(_mundo("couraca_inquebravel"), "sem_critico")
    assert not effects.tem_efeito(_mundo(), "passo_livre")


def test_periapto_estabiliza_ao_cair_e_dobra_os_dados_de_vida():
    mundo = _mundo("periapto_ferida_fechada", vida=3)
    _apply_damage(mundo, 10, mode="missao", profile="normal", crit=False, sheet={})
    assert mundo["vida"] == 0 and mundo["morte"]["estavel"] is True
    sem = _mundo(vida=1, idRolagem="r")
    com = _mundo("periapto_ferida_fechada", vida=1, idRolagem="r")
    heroi = Character("c", "u", "Lia", "Porto", "Espadachim", "", dict(ATTRS), {})
    _short_rest(heroi, sem, {"dado": 8, "dadosVidaMax": 1}, "saga")
    _short_rest(heroi, com, {"dado": 8, "dadosVidaMax": 1}, "saga")
    assert com["vida"] - 1 == 2 * (sem["vida"] - 1)


def test_varinha_prende_os_inimigos_e_conta_os_usos():
    mundo, ficha = _mundo("varinha_fio_preso"), {}
    linhas = itens_uso.usar_citado(mundo, ficha, "uso a varinha no guarda", "v")
    assert linhas and "Varinha do Fio Preso" in linhas[0]
    assert cond.tem(mundo["inimigos"][0], "contido")  # salvaguarda -20: sempre falha
    itens_uso.usar_citado(mundo, ficha, "uso a varinha", "v2")
    itens_uso.usar_citado(mundo, ficha, "uso a varinha", "v3")
    assert "sem usos" in itens_uso.usar_citado(mundo, ficha, "uso a varinha", "v4")[0]


def test_item_de_inimigo_sem_inimigo_nao_gasta_uso():
    mundo, ficha = _mundo("gema_clarao", inimigos=[]), {}
    assert "não há inimigo" in itens_uso.usar_citado(mundo, ficha, "uso a gema", "g")[0]
    assert not (mundo.get("usos") or {})


def test_diadema_causa_dano_com_resistencia_do_alvo():
    mundo = _mundo("diadema_brasa")
    itens_uso.usar_citado(mundo, {}, "ativo o diadema", "d")
    assert mundo["inimigos"][0]["vida"] < 60


def test_po_do_sumico_pearl_e_bolsa():
    mundo = _mundo("po_sumico")
    itens_uso.usar_citado(mundo, {}, "jogo o po do sumico", "p")
    assert cond.tem(mundo, "invisivel")
    mundo = _mundo("perola_folego")
    itens_uso.usar_citado(mundo, {}, "uso a perola", "p")
    assert mundo["pe"] > 4
    mundo = _mundo("bolsa_bichos")
    itens_uso.usar_citado(mundo, {}, "abro a bolsa", "b")
    assert mundo["aliados"][0]["nome"] == "a fera da bolsa" and mundo["aliados"][0]["rodadas"] == 3


def test_item_de_cena_vira_fato_e_acao_sem_verbo_nao_usa():
    mundo = _mundo("corda_obediente")
    assert itens_uso.usar_citado(mundo, {}, "olho a corda", "c") is None
    linhas = itens_uso.usar_citado(mundo, {}, "uso a corda obediente", "c")
    assert "a corda sobe e amarra sozinha" in linhas[0]


def test_pocao_de_resistencia_vale_ate_o_fim_da_missao():
    nome = CONSUMIVEIS["pocao_pele_firme_fogo"]["nome"]
    mundo = _mundo(inventario=[nome])
    res = inventory.usar(mundo, nome, "s")
    assert res["ok"] and "fogo" in effects.resistencias(mundo)
    assert mundo["inventario"] == []


def test_frasco_enganoso_envenena_e_nao_cura():
    nome = CONSUMIVEIS["frasco_enganoso"]["nome"]
    mundo = _mundo(inventario=[nome], vida=10)
    for semente in ("a", "b", "c", "d", "e", "f"):
        mundo["inventario"] = [nome]
        inventory.usar(mundo, nome, semente)
    assert mundo["vida"] == 10
