"""Etapa 4 do plano de poderes: os 12 itens (semente fixa)."""

from app.engine import condicoes as cond
from app.engine import usos
from app.engine.equipment import CONJUNTOS, EQUIPMENT, equip_item, pecas_do_conjunto, unequip_item
from app.engine.resolve import resolve_action
from app.inventory import usar
from app.items import ITEMS, descrever, portas_reunidas, validar_catalogo
from app.shop import COMERCIANTES
from app.story import Character

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 12, "percepcao": 12, "intelecto": 10, "essencia": 14}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}


def ficha(**extra):
    base = {"classeId": "sombra", "nivel": 1, "reserva": "nenhuma", "salvaguardas": ["agilidade"], "pericias": ["enganacao"]}
    base.update(extra)
    return base


def mundo(**extra):
    base = {"vida": 20, "vidaMax": 20, "pe": 4, "peMax": 8, "energia": 4, "zona": "corpo", "inimigos": [], "inventario": []}
    base.update(extra)
    return base


def turno(acao, sheet=None, world=None, intent=NADA, seed="s"):
    heroi = Character("c", "u", "Lia", "Porto", "Sombra", "", dict(ATTRS), sheet or ficha())
    return resolve_action(character=heroi, world=world or mundo(), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def test_catalogo_valido_e_lendarios_fora_da_loja():
    assert validar_catalogo() == []
    ofertas = str(COMERCIANTES["porto_vespera"]["ofertas"])
    for lendario in ("bussola_mente", "carta_respira", "livro_caixa", "lamina_primeiro_rasgo", "chave_porteiro", "porta_1"):
        assert f"'{lendario}'" not in ofertas, lendario
    for loja in ("agua_relento", "tonico_tinta", "elixir_bronze", "saco_contador", "mascara_cera"):
        assert f"'{loja}'" in ofertas, loja


def test_nomes_aprovados_no_catalogo():
    nomes = {item["nome"] for item in ITEMS.values()}
    for nome in ("Bússola que Mente", "Carta que Respira", "Máscara de Cera", "Chave do Porteiro", "Livro-Caixa",
                 "Água do Relento", "Tônico de Tinta", "Elixir de Bronze", "Primeira Porta", "Sétima Porta"):
        assert nome in nomes, nome
    assert "a Lâmina do Primeiro Rasgo" in nomes and "o Anel de Cinza Negra" in nomes and "o Saco do Contador" in nomes


def test_pocoes_por_mundo():
    world = mundo(vida=10, inventario=["Água do Relento", "Tônico de Tinta", "Elixir de Bronze"])
    cond.aplicar(world, "envenenado", 5)
    cond.aplicar(world, "exausto", 5)
    agua = usar(world, "Água do Relento", "a")
    assert agua["ok"] and world["vida"] > 10 and len(cond.ativas(world)) == 1
    tonico = usar(world, "Tônico de Tinta", "b")
    assert tonico["ok"] and cond.ativas(world) == []
    elixir = usar(world, "Elixir de Bronze", "c")
    assert elixir["ok"] and 7 <= world["pe"] <= 8


def test_anel_maldito_e_lamina_que_escolhe_o_dono():
    world = mundo(inventario=["o Anel de Cinza Negra", "a Lâmina do Primeiro Rasgo"], equipados={})
    assert equip_item(world, "o Anel de Cinza Negra")["ok"]
    assert unequip_item(world, "acessorio")["ok"] is False
    recusa = equip_item(world, "a Lâmina do Primeiro Rasgo", "sombra", ATTRS)
    assert recusa["ok"] is False and "escolhe o dono" in recusa["linhas"][0]
    assert equip_item(world, "a Lâmina do Primeiro Rasgo", "sombra", ATTRS, ["primeiro_rasgo"])["ok"]


def test_lamina_cresce_com_o_heroi():
    from app.engine.combat import weapon_profile

    world = {"equipados": {"arma": {"id": "lamina_primeiro_rasgo", "nome": "a Lâmina do Primeiro Rasgo"}}}
    lados = [weapon_profile("sombra", {"nivel": n, "classeId": "sombra"}, ATTRS, "corpo", world)[0] for n in (1, 5, 11)]
    assert lados == [8, 10, 12]


def test_saco_do_contador_espaco():
    from app.engine.effects import capacidade_mochila

    world = {"equipados": {"acessorio": {"id": "saco_contador", "nome": "o Saco do Contador"}}}
    assert capacidade_mochila(20, world) == 30


def test_bussola_um_por_dia_com_marca():
    world = mundo(inventario=["Bússola que Mente"])
    res = turno("consulto a bússola", world=world)
    assert res["mundo"]["bonusProximoTeste"] == 1 and usos.marcas(res["sheet"], "bussola") == 1
    again = turno("consulto a bússola", sheet=res["sheet"], world=res["mundo"], seed="2")
    assert "já apontou hoje" in again["linhas"][0]
    teste = turno("escalo o muro", sheet=res["sheet"], world=res["mundo"], seed="3",
                  intent={"tipo": "pericia", "intencao": "escalar", "pericia": "atletismo", "atributo": "forca"})
    assert "bússola +1" in " ".join(teste["linhas"]) or teste["rolagem"]["mod"] >= 3


def test_terceira_marca_da_bussola_pesa_na_decisao():
    sheet = ficha(marcas={"bussola": {"total": 2, "historico": []}})
    res = turno("sigo a bússola", sheet=sheet, world=mundo(inventario=["Bússola que Mente"]))
    assert res["sheet"]["bussolaDecisao"] is True


def test_chave_do_porteiro_uma_por_missao():
    world = mundo(inventario=["Chave do Porteiro"])
    res = turno("uso a chave do porteiro na porta", world=world)
    assert res["mundo"]["portaAberta"] is True
    assert "já abriu" in turno("uso a chave do porteiro", world=res["mundo"], seed="2")["linhas"][0]


def test_mascara_de_cera_pede_npc_visto():
    sem = turno("visto a máscara de cera", world=mundo(inventario=["Máscara de Cera"]))
    assert "já viu" in sem["linhas"][0]
    com = turno("visto a máscara de cera e viro o capataz", world=mundo(inventario=["Máscara de Cera"], npcs=[{"nome": "o Capataz"}]))
    assert com["mundo"]["disfarce"]["como"] == "o Capataz"


def test_livro_caixa_revela_segredo():
    world = mundo(inventario=["Livro-Caixa"], segredos={"atores": [{"id": "a", "nomePublico": "o cambista",
                                                                   "pistas": [{"id": "p", "texto": "deve ao porto", "revelada": False}]}]})
    res = turno("leio o livro-caixa", world=world)
    assert "deve ao porto" in res["mundo"]["pistas"]


def test_carta_que_respira_fora_de_saga():
    res = turno("abro a carta que respira", world=mundo(inventario=["Carta que Respira"]))
    assert res["mundo"]["lugarRevelado"] is True


def test_sete_portas_contador():
    assert portas_reunidas(["Primeira Porta", "Terceira Porta", "uma adaga"]) == 2
    assert descrever("Sétima Porta")["id"] == "porta_7"


def test_conjunto_novo_vigilia_do_limiar():
    assert "vigilia_limiar" in CONJUNTOS and len(pecas_do_conjunto("vigilia_limiar")) == 5
    assert all(EQUIPMENT[p["id"]]["conjunto"] == "vigilia_limiar" for p in pecas_do_conjunto("vigilia_limiar"))


def test_nomes_dos_itens_sem_termo_proibido():
    from app.termos import termos_proibidos

    novos = ["bussola_mente", "carta_respira", "mascara_cera", "chave_porteiro", "livro_caixa", "agua_relento",
             "tonico_tinta", "elixir_bronze", "anel_cinza_negra", "saco_contador", "lamina_primeiro_rasgo"]
    texto = " ".join(ITEMS[i]["nome"] + " " + ITEMS[i]["descricao"] for i in novos)
    assert termos_proibidos(texto) == []
