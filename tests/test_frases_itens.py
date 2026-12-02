"""2b: avisos de item com concordância de gênero e número, e 2f: item da história não se descarta."""

from app.engine.equipment import EQUIPMENT, equip_item, unequip_item
from app.frases import frase, genero_numero, rotulo
from app.inventory import agrupar, descartar, mover_bau, usar
from app.shop import comprar, vitrine


def test_genero_e_numero_vem_do_artigo_ou_da_primeira_palavra():
    assert genero_numero("uma rapieira") == ("f", "s")
    assert genero_numero("um broquel") == ("m", "s")
    assert genero_numero("os óculos do engenho") == ("m", "p")
    assert genero_numero("Poção de Cura") == ("f", "s")
    assert genero_numero("Elixir de Fúria") == ("m", "s")
    assert genero_numero("Bugiganga sem cadastro") is None
    assert rotulo("uma rapieira") == "Rapieira" and rotulo("Poção de Cura") == "Poção de Cura"


def test_equipar_concorda_e_diz_onde_a_peca_ficou():
    assert frase("equipar", "uma rapieira", slot="arma") == "Rapieira equipada na mão principal."
    assert frase("equipar", "um broquel", slot="escudo") == "Broquel equipado na outra mão."
    assert frase("equipar", "os óculos do engenho", slot="cabeca") == "Óculos do engenho equipados na cabeça."
    # Sem dado de gênero: forma neutra.
    assert frase("equipar", "Bugiganga", slot="arma") == "Equipou: Bugiganga, na mão principal."


def test_desequipar_descartar_comprar_usar_e_bau_concordam():
    assert frase("desequipar", "uma rapieira") == "Rapieira desequipada: voltou à mochila."
    assert frase("descartar", "um broquel") == "Broquel descartado."
    assert frase("comprar", "uma rapieira", preco=25) == "Rapieira comprada por 25 Runas."
    assert frase("usar", "Poção de Cura") == "Poção de Cura usada."
    assert frase("usar", "Elixir de Fúria") == "Elixir de Fúria usado."
    assert frase("guardar", "uma adaga") == "Adaga guardada no baú."
    assert frase("retirar", "uma adaga") == "Adaga foi para a mochila."
    assert frase("descartar", "Poção de Cura", quantidade=2) == "Descartou: Poção de Cura ×2."
    assert frase("comprar", "Bugiganga", preco=3) == "Comprou: Bugiganga por 3 Runas."


def test_motor_usa_as_frases_ao_equipar_e_desequipar():
    mundo = {"inventario": ["uma rapieira"], "equipados": {}}
    resultado = equip_item(mundo, "uma rapieira", "espadachim", {"forca": 10, "agilidade": 14})
    assert resultado["ok"], resultado
    assert resultado["linhas"] == ["Rapieira equipada na mão principal."]
    assert "equipado (" not in resultado["linhas"][0] and "uma rapieira" not in resultado["linhas"][0]
    assert unequip_item(mundo, "arma")["linhas"] == ["Rapieira desequipada: voltou à mochila."]


def test_troca_diz_o_que_voltou_sem_artigo():
    mundo = {"inventario": ["uma adaga"], "equipados": {"arma": {"id": "rapieira", "nome": EQUIPMENT["rapieira"]["nome"]}}}
    linha = equip_item(mundo, "uma adaga", "espadachim", {"forca": 10, "agilidade": 14})["linhas"][0]
    assert linha == "Adaga equipada na mão principal. Rapieira voltou à mochila."


def test_mochila_e_loja_usam_as_frases():
    bolsa = {"inventario": ["Poção de Cura", "um broquel"], "casa": True}
    assert descartar(bolsa, "um broquel")["linhas"] == ["Broquel descartado."]
    assert mover_bau(bolsa, "guardar", "Poção de Cura")["linhas"] == ["Poção de Cura guardada no baú."]
    mundo = {"inventario": ["Poção de Cura"], "vida": 3, "vidaMax": 10}
    assert usar(mundo, "Poção de Cura", "s")["linhas"][0] == "Poção de Cura usada."
    oferta = next(o for s in vitrine()["secoes"] for o in s["ofertas"] if o.get("itemId") == "rapieira")
    compra = comprar({"runas": 999, "inventario": []}, vitrine()["id"], oferta["id"])
    assert compra["linhas"][0] == f"Rapieira comprada por {oferta['preco']} Runas."


def test_item_da_historia_nao_se_descarta_e_a_tela_sabe_por_que():
    bolsa = {"inventario": ["um pertence pessoal", "Poção de Cura"]}
    recusa = descartar(bolsa, "um pertence pessoal")
    assert recusa["ok"] is False and "não dá para descartá-lo" in recusa["linhas"][0]
    assert bolsa["inventario"] == ["um pertence pessoal", "Poção de Cura"]
    linhas = {linha["nome"]: linha for linha in agrupar(bolsa["inventario"])}
    assert linhas["um pertence pessoal"]["motivoNaoDescarta"]
    assert linhas["Poção de Cura"]["motivoNaoDescarta"] == ""
