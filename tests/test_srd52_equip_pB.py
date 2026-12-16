"""SRD 5.2.1, Etapa 2, Parte B: frascos de arremesso, antídoto e venenos (semente fixa)."""

from app import inventory
from app.engine import condicoes as cond
from app.engine import itens_frasco
from app.engine.equipment import EQUIPMENT
from app.engine.itens_srd_frascos import CONSUMIVEIS, GOLPES_DA_LAMINA, PRECOS
from app.engine.resolve import resolve_action
from app.items import ITEMS, validar_catalogo
from app.shop import COMERCIANTES
from app.story import Character
from app.termos import termos_proibidos
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 10, "agilidade": 16, "vigor": 12, "percepcao": 14, "intelecto": 10, "essencia": 10}


def _mundo(*mochila: str, salvaguarda: int = -20, tipo: str = "", **extra) -> dict:
    inimigo = {"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 5, "ativo": True, "zona": "corpo",
               "ataque": 4, "dado": 6, "danoMod": 2, "salvaguarda": salvaguarda}
    if tipo:
        inimigo["tipoCriatura"] = tipo
    base = {"vida": 30, "vidaMax": 30, "pe": 4, "peMax": 14, "zona": "corpo",
            "inventario": [ITEMS[i]["nome"] for i in mochila],
            "equipados": {"arma": {"id": "espada_longa", "nome": EQUIPMENT["espada_longa"]["nome"]}},
            "inimigos": [inimigo, {**inimigo, "id": "guarda2", "nome": "Outro Guarda"}]}
    base.update(extra)
    return base


def test_catalogo_e_loja():
    assert validar_catalogo() == []
    assert len(CONSUMIVEIS) == 19
    ofertas = {o["itemId"]: o["preco"] for o in COMERCIANTES["porto_vespera"]["ofertas"] if o.get("itemId")}
    for pid, preco in PRECOS.items():
        item = ITEMS[pid]
        assert ofertas[pid] == preco, pid
        assert item["categoria"] == "consumivel" and item["empilhavel"], pid
        assert item["origem_srd"].split(":")[0] in {"equipment", "poisons"}, pid
        assert item["arte"].startswith("consumiveis/"), pid
        assert termos_proibidos(item["nome"] + " " + item["descricao"]) == [], pid
    # Tetos dos itens: o veneno do verme roxo fica em 6d6 e CD 17.
    verme = CONSUMIVEIS["veneno_verme_roxo"]["mecanica"]["lamina"]
    assert (verme["dano"], verme["cd"]) == ([6, 6], 17)


def test_acido_gasta_um_e_fere():
    mundo = _mundo("frasco_acido", "frasco_acido")
    linhas = itens_frasco.usar(mundo, {"nivel": 1}, ATTRS, "jogo o acido no guarda", "a")
    assert linhas and "Frasco de Ácido" in linhas[0]
    assert mundo["inventario"].count(ITEMS["frasco_acido"]["nome"]) == 1
    assert mundo["inimigos"][0]["vida"] < 60 and mundo["inimigos"][1]["vida"] == 60
    assert "falha" in linhas[1] and "CD 13" in linhas[1]  # 8 + 3 (Agilidade 16) + 2 (proficiência)


def test_sem_inimigo_o_frasco_fica():
    mundo = _mundo("frasco_acido", inimigos=[])
    assert "fica na mochila" in itens_frasco.usar(mundo, {}, ATTRS, "jogo o acido", "a")[0]
    assert mundo["inventario"] == [ITEMS["frasco_acido"]["nome"]]
    assert itens_frasco.usar(mundo, {}, ATTRS, "ataco o guarda", "a") is None


def test_bolinhas_derrubam_todos_e_agua_so_no_corruptor():
    mundo = _mundo("bolinhas_ferro")
    itens_frasco.usar(mundo, {}, ATTRS, "espalho as bolinhas de ferro", "b")
    assert all(cond.tem(e, "caido") for e in mundo["inimigos"])
    vivo = _mundo("agua_consagrada")
    assert "não faz nada" in itens_frasco.usar(vivo, {}, ATTRS, "jogo a agua consagrada", "c")[1]
    assert vivo["inimigos"][0]["vida"] == 60 and vivo["inventario"] == []
    morto = _mundo("agua_consagrada", tipo="morto_vivo")
    itens_frasco.usar(morto, {}, ATTRS, "jogo a agua consagrada", "c")
    assert morto["inimigos"][0]["vida"] < 60


def test_grilhoes_so_em_quem_ja_esta_preso():
    mundo = _mundo("grilhoes")
    assert "só prende" in itens_frasco.usar(mundo, {}, ATTRS, "prendo os grilhoes no guarda", "g")[0]
    assert mundo["inventario"]
    cond.aplicar(mundo["inimigos"][0], "agarrado", 2)
    itens_frasco.usar(mundo, {}, ATTRS, "prendo os grilhoes no guarda", "g")
    assert cond.tem(mundo["inimigos"][0], "impedido") and not mundo["inventario"]


def test_nevoa_do_sono_atordoa():
    mundo = _mundo("nevoa_sono")
    itens_frasco.usar(mundo, {}, ATTRS, "estouro a nevoa do sono no guarda", "n")
    assert cond.tem(mundo["inimigos"][0], "atordoado")


def test_veneno_na_lamina_vale_em_tres_acertos():
    mundo = _mundo("peconha_serpente")
    linhas = itens_frasco.usar(mundo, {}, ATTRS, "passo a peconha de serpente na espada", "p")
    assert "próximos 3 acertos" in linhas[0] and mundo[itens_frasco.CAMPO_LAMINA]["golpes"] == GOLPES_DA_LAMINA
    alvo = mundo["inimigos"][0]
    dano, rotulos, notas = itens_frasco.na_lamina(mundo, alvo, lambda lados: 1 if lados == 20 else lados, "contundente")
    assert dano == 0 and mundo[itens_frasco.CAMPO_LAMINA]["golpes"] == 3  # contundente não leva o veneno
    for _ in range(GOLPES_DA_LAMINA):
        dano, rotulos, notas = itens_frasco.na_lamina(mundo, alvo, lambda lados: 1 if lados == 20 else lados, "cortante")
        assert dano == 18 and "falha" in notas[0]
    assert itens_frasco.CAMPO_LAMINA not in mundo


def test_ferroada_envenena_e_veneno_simples_nao_pede_salvaguarda():
    mundo = _mundo("ferroada_aranha")
    itens_frasco.usar(mundo, {}, ATTRS, "passo a ferroada de aranha na adaga", "f")
    itens_frasco.na_lamina(mundo, mundo["inimigos"][0], lambda lados: 1, "perfurante")
    assert cond.tem(mundo["inimigos"][0], "envenenado")
    simples = _mundo("veneno_simples")
    itens_frasco.usar(simples, {}, ATTRS, "passo o veneno simples na espada", "s")
    dano, rotulos, notas = itens_frasco.na_lamina(simples, simples["inimigos"][0], lambda lados: lados, "cortante")
    assert (dano, notas) == (4, [])


def test_pela_acao_do_turno_e_no_golpe():
    heroi = Character("c", "u", "Lia", "Porto", "Espadachim", "", dict(ATTRS), {"classeId": "espadachim", "nivel": 3})
    mundo = em_combate(_mundo("frasco_acido"))
    res = resolve_action(character=heroi, world=mundo, action="jogo o acido no guarda", intent={"tipo": "acao"},
                         seed="t", mode="missao", profile="normal", abertura=False, now=0)
    assert any("Frasco de Ácido" in linha for linha in res["linhas"])
    assert res["mundo"]["inventario"] == []
    mundo = em_combate(_mundo(**{itens_frasco.CAMPO_LAMINA: {"nome": "Peçonha de Serpente", "golpes": 3,
                                                             "efeito": CONSUMIVEIS["peconha_serpente"]["mecanica"]["lamina"]}}))
    res = resolve_action(character=heroi, world=mundo, action="ataco o guarda", intent={"tipo": "ataque", "intencao": "atacar"},
                         seed="t2", mode="missao", profile="normal", abertura=False, now=0)
    texto = " ".join(res["linhas"])
    assert "Peçonha de Serpente 3d6 veneno" in texto, texto


def test_antidoto_e_o_botao_da_mochila():
    mundo = _mundo("antidoto", "frasco_acido", condicoes=["envenenado"])
    res = inventory.usar(mundo, ITEMS["antidoto"]["nome"], "x")
    assert res["ok"] and not cond.tem(mundo, "envenenado"), res
    recusa = inventory.usar(mundo, ITEMS["frasco_acido"]["nome"], "y")
    assert not recusa["ok"] and "jogo o frasco" in recusa["linhas"][0]
    assert ITEMS["frasco_acido"]["nome"] in mundo["inventario"]
