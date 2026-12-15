"""SRD 5.2.1, Etapa 1, Parte 2: itens mágicos raros e os efeitos novos do motor (semente fixa)."""

import json

import pytest

from app import inventory, srd
from app.engine import condicoes as cond
from app.engine import effects, itens_golpe, itens_uso, reacoes
from app.engine.acao_vida import _apply_damage, _character_resistances
from app.engine.equipment import EQUIPMENT
from app.engine.itens_srd_raros import CONSUMIVEIS, JA_EXISTEM, SO_HISTORIA, montar, precos
from app.engine.resolve import resolve_action
from app.items import ITEMS, validar_catalogo
from app.shop import COMERCIANTES
from app.story import Character
from app.termos import termos_proibidos
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 14, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 10, "essencia": 14}
PARTE_2 = set(montar(EQUIPMENT)) | set(CONSUMIVEIS)


def _filtro_itens() -> list[dict]:
    filtro = json.loads((srd.PASTA / "filtro.json").read_text(encoding="utf-8"))
    return filtro["tipos"]["magic-items"]


def _guarda(**extra) -> dict:
    return {"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 5, "ativo": True, "zona": "corpo",
            "ataque": 4, "dado": 6, "danoMod": 2, "salvaguarda": -20, **extra}


def _mundo(*equipados: str, **extra) -> dict:
    base = {"vida": 30, "vidaMax": 30, "pe": 4, "peMax": 14, "energia": 4, "zona": "corpo", "inventario": [],
            "equipados": {EQUIPMENT[i]["slot"]: {"id": i, "nome": EQUIPMENT[i]["nome"]} for i in equipados},
            "inimigos": [_guarda()]}
    base.update(extra)
    return base


def test_parte_2_cobre_os_raros_do_filtro():
    origens = {str(item.get("origem_srd") or "").split(":", 1)[-1] for item in ITEMS.values()}
    raros = {r["index"] for r in _filtro_itens() if r["status"] != "fora" and r.get("raridade") == "Raro"}
    assert len(raros) == 85
    assert raros <= origens, sorted(raros - origens)
    variantes = {"ammunition-2", "belt-of-giant-strength", "potion-of-giant-strength", "feather-token",
                 "figurine-of-wondrous-power", "ioun-stone", "weapon-2", "armor-1", "shield-2"}
    assert variantes <= origens, sorted(variantes - origens)


def test_catalogo_valido_e_raros_na_loja_menos_os_amaldicoados():
    assert validar_catalogo() == []
    ofertas = {o.get("itemId") for o in COMERCIANTES["porto_vespera"]["ofertas"]}
    a_venda = set(precos(montar(EQUIPMENT)))
    assert a_venda <= ofertas and not SO_HISTORIA & ofertas
    assert a_venda | SO_HISTORIA == PARTE_2
    assert all(300 <= preco <= 1200 for preco in precos(montar(EQUIPMENT)).values())
    for chave in PARTE_2:
        assert ITEMS[chave]["raridade"] == "raro", chave
        assert termos_proibidos(ITEMS[chave]["nome"] + " " + ITEMS[chave]["descricao"]) == [], chave
    for chave, srd_id in JA_EXISTEM.items():
        assert ITEMS[chave]["origem_srd"] == f"magic-items:{srd_id}"


def test_amaldicoados_tem_maldicao():
    for chave in SO_HISTORIA:
        assert effects.item_maldito(EQUIPMENT[chave]), chave


@pytest.mark.parametrize("efeito", [
    {"tipo": "dano_extra", "dado": 6, "qtd": 3},
    {"tipo": "dano_extra", "dado": 6, "contra": ["dinossauro"]},
    {"tipo": "no_critico", "dado": 10},
    {"tipo": "imune_condicao", "condicoes": ["voando"]},
    {"tipo": "imune_dano", "dano": "tudo"},
    {"tipo": "atributo_bonus", "atributo": "vigor", "bonus": 3},
    {"tipo": "reacao", "reacao": "teletransporte"},
    {"tipo": "uso_por_missao", "usos": 1, "cura": [5, 8, 2]},
    {"tipo": "uso_por_missao", "usos": 1, "vidaTemp": 11},
    {"tipo": "uso_por_missao", "usos": 1, "tabela": [{"descricao": "só um"}]},
    {"tipo": "uso_por_missao", "usos": 1, "tabela": [{"dano": [9, 6], "tipoDano": "fogo", "alvo": "inimigo"}, {}]},
])
def test_catalogo_recusa_acima_do_teto(efeito):
    assert effects.validar_efeito(efeito)


def test_dano_contra_o_tipo_de_criatura():
    rolar = lambda lados: lados  # noqa: E731 (dado sempre no máximo)
    mundo = _mundo("maca_golpe_certo")
    dano, rotulos, _ = itens_golpe.no_acerto(mundo, _guarda(tipoCriatura="constructo"), False, rolar, "contundente")
    assert dano == 12 and rotulos
    assert itens_golpe.no_acerto(mundo, _guarda(tipoCriatura="humanoide"), False, rolar, "contundente")[0] == 0
    # No crítico, a maça soma os 2d6 do crítico também.
    assert itens_golpe.no_acerto(mundo, _guarda(tipoCriatura="humanoide"), True, rolar, "contundente")[0] == 12


def test_lamina_acesa_respeita_a_resistencia_ao_fogo():
    rolar = lambda lados: lados  # noqa: E731
    mundo = _mundo("lamina_acesa")
    assert itens_golpe.no_acerto(mundo, _guarda(), False, rolar, "cortante")[0] == 12
    assert itens_golpe.no_acerto(mundo, _guarda(resistencias=["fogo"]), False, rolar, "cortante")[0] == 6


def test_dano_contra_tipo_nao_entra_no_limite_de_duas_fontes():
    assert effects.dano_extra_itens(_mundo("lamina_acesa")) == []


def test_tipo_de_criatura_pelo_bestiario():
    assert itens_golpe.tipo_criatura({"tipoCriatura": "dragao"}) == "dragao"
    assert itens_golpe.tipo_criatura({"id": "nao_existe"}) == ""


def test_espada_bebe_vida_cura_no_critico_e_a_ferida_nao_fecha():
    rolar = lambda lados: 3  # noqa: E731
    mundo = _mundo("espada_bebe_vida", vida=10)
    dano, _r, notas = itens_golpe.no_acerto(mundo, _guarda(), True, rolar, "cortante")
    assert dano == 6 and mundo["vida"] == 16 and notas
    assert itens_golpe.no_acerto(_mundo("espada_bebe_vida"), _guarda(), False, rolar, "cortante")[0] == 0
    alvo = _guarda()
    itens_golpe.no_acerto(_mundo("espada_ferida_aberta"), alvo, False, rolar, "cortante")
    assert cond.cura_bloqueada(alvo)


def test_golpe_com_a_lamina_acesa_no_turno_do_motor():
    def turno(mundo):
        heroi = Character("c", "u", "Lia", "Porto", "Espadachim", "", dict(ATTRS), {"classeId": "espadachim", "nivel": 3})
        return resolve_action(character=heroi, world=em_combate(mundo), action="ataco o guarda",
                              intent={"tipo": "ataque", "intencao": "atacar"}, seed="m", mode="missao",
                              profile="normal", abertura=False, now=0)

    res = turno(_mundo("lamina_acesa"))
    assert "a Lâmina Acesa 2d6 fogo" in " ".join(res["linhas"]) or "Lâmina Acesa 2d6 fogo" in " ".join(res["linhas"])


def test_imunidades_de_condicao_e_de_dano():
    mundo = _mundo("anel_passo_solto")
    assert not cond.aplicar(mundo, "contido", 2)
    assert not cond.tem(mundo, "contido")
    assert cond.aplicar(mundo, "cego", 1)
    mundo = _mundo("periapto_antidoto")
    assert _character_resistances({}, mundo)["imunidades"] == ["veneno"]
    assert not cond.aplicar(mundo, "envenenado", 2)
    # Inimigo não veste itens: a condição pega normalmente.
    assert cond.aplicar(_guarda(), "contido", 2)


def test_cinturao_soma_dois_sem_passar_de_vinte_e_bracadeiras_sem_armadura():
    mundo = _mundo("cinturao_pedra_funda")
    assert effects.atributos_com_itens({"vigor": 12}, mundo)["vigor"] == 14
    assert effects.atributos_com_itens({"vigor": 19}, mundo)["vigor"] == 20
    assert effects.atributos_com_itens({"vigor": 20}, mundo)["vigor"] == 20
    assert effects.bonus_ca(_mundo("bracadeiras_guarda"))[0] == 2
    assert effects.bonus_ca(_mundo("bracadeiras_guarda", "couro_batido"))[0] == 0


def test_manto_do_borrao_ate_ser_atingido_e_ver_o_invisivel():
    mundo = _mundo("manto_borrao")
    inimigo = mundo["inimigos"][0]
    assert cond.lados_contra(mundo, atacante=inimigo)[1] is True
    _apply_damage(mundo, 3, mode="missao", profile="normal", crit=False, sheet={})
    assert cond.lados_contra(mundo, atacante=inimigo)[1] is False
    mundo = _mundo("veste_cem_olhos")
    invisivel = _guarda()
    cond.aplicar(invisivel, "invisivel", 2)
    assert cond.lados_contra(mundo, atacante=invisivel)[1] is True  # a desvantagem anula a vantagem do invisível
    assert cond.lados_contra(mundo, atacante=_guarda())[1] is False
    # O herói atacando: nada muda.
    assert cond.lados_contra(invisivel)[1] is False


def test_reacoes_de_item():
    ficha = {}
    perto = _mundo("escudo_apara_flechas")
    longe = _mundo("escudo_apara_flechas", zona="perto")
    assert reacoes.disponivel(perto, ficha, "ao_ser_atingido") is None
    assert reacoes.disponivel(longe, ficha, "ao_ser_atingido")[0] == "apara_flechas"
    anel = _mundo("anel_esquiva")
    assert reacoes.disponivel(anel, ficha, "ao_ser_atingido", tipo="metade_dano")[0] == "esquiva_anel"


def test_cajado_cura_e_colar_de_prece():
    mundo = _mundo("cajado_cura", vida=5)
    itens_uso.usar_citado(mundo, {}, "uso o cajado da cura", "c")
    assert 9 <= mundo["vida"] <= 23
    mundo = _mundo("colar_contas_prece", vida=5)
    cond.aplicar(mundo, "envenenado", 3)
    itens_uso.usar_citado(mundo, {}, "uso o colar", "c")
    assert mundo["vida"] > 5 and not cond.tem(mundo, "envenenado")


def test_varinha_do_acaso_sorteia_da_tabela():
    vistos = set()
    for semente in "abcdefghijkl":
        mundo = _mundo("varinha_acaso")
        linhas = itens_uso.usar_citado(mundo, {}, "uso a varinha", semente)
        vistos.add(linhas[0].split("(restam")[0])
    assert len(vistos) >= 3


def test_anel_do_eco_guardado_paga_a_proxima_tecnica():
    mundo = _mundo("anel_eco_guardado")
    itens_uso.usar_citado(mundo, {}, "uso o anel", "a")
    assert itens_golpe.custo_com_guardada(mundo, 4, 6)[0] == 6  # círculo 4 não cabe
    assert itens_golpe.custo_com_guardada(mundo, 2, 3)[0] == 0
    assert itens_golpe.custo_com_guardada(mundo, 2, 3)[0] == 3  # gasta uma vez só


def test_gema_do_olho_claro_ve_o_invisivel_ate_o_fim_da_missao():
    mundo = _mundo("gema_olho_claro")
    itens_uso.usar_citado(mundo, {}, "olho pela gema e uso a gema", "g")
    assert effects.tem_efeito(mundo, "ve_invisivel")


def test_pocoes_raras():
    def beber(chave, **extra):
        nome = CONSUMIVEIS[chave]["nome"]
        mundo = _mundo(inventario=[nome], **extra)
        assert inventory.usar(mundo, nome, "s")["ok"]
        return mundo

    coragem = beber("pocao_coragem")
    assert coragem["vidaTemp"] == 10 and not cond.aplicar(coragem, "amedrontado", 2)
    assert cond.tem(beber("pocao_sumico"), "invisivel")
    assert effects.resistencias(beber("pocao_pele_pedra")) == effects.TIPOS_DANO
    doente = _mundo()
    for cid in ("cego", "envenenado"):
        cond.aplicar(doente, cid, 3)
    limpo = beber("elixir_saude_limpa", condicoes=list(doente["condicoes"]), condicaoRodadas=dict(doente["condicaoRodadas"]))
    assert not cond.tem(limpo, "cego") and not cond.tem(limpo, "envenenado")
    assert effects.atributos_com_itens({"forca": 10}, beber("pocao_forca_bruta"))["forca"] == 19


def test_manto_anti_encanto_liga_a_resistencia_a_tecnica():
    assert effects.tem_efeito(_mundo("manto_anti_encanto"), "resiste_tecnicas")
