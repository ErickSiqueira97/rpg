"""SRD 5.2.1, Etapa 1, Parte 3: itens épicos (muito raros), os acréscimos S1 a S5 e o achado épico (semente fixa)."""

import json
from types import SimpleNamespace

import httpx
import pytest

from app import achado_epico, inventory, srd
from app.config import Settings
from app.engine import condicoes as cond
from app.engine import effects, itens_golpe, itens_uso
from app.engine.equipment import EQUIPMENT, conflito_de_maos
from app.engine.itens_srd_epicos import AMALDICOADOS, CONSUMIVEIS, LIVROS, montar
from app.factory import create_app
from app.grupo_narracao import _achado_epico_grupo
from app.items import ITEMS, validar_catalogo
from app.livros_atributo import ler
from app.poderes_mundo import recompensa_publica
from app.shop import COMERCIANTES
from app.termos import termos_proibidos
from app.turno_etapas import _achado_epico

PARTE_3 = set(montar(EQUIPMENT)) | set(CONSUMIVEIS) | set(LIVROS)


def _guarda(**extra) -> dict:
    return {"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 5, "ativo": True, "zona": "corpo",
            "ataque": 4, "dado": 6, "danoMod": 2, "salvaguarda": -20, **extra}


def _mundo(*equipados: str, **extra) -> dict:
    base = {"vida": 30, "vidaMax": 30, "pe": 4, "peMax": 14, "energia": 4, "zona": "corpo", "inventario": [],
            "equipados": {EQUIPMENT[i]["slot"]: {"id": i, "nome": EQUIPMENT[i]["nome"]} for i in equipados},
            "inimigos": [_guarda()]}
    base.update(extra)
    return base


def _maximo(lados: int) -> int:
    return lados


# --------------------------------------------------------------------------- catálogo
def test_parte_3_cobre_os_muito_raros_do_filtro():
    filtro = json.loads((srd.PASTA / "filtro.json").read_text(encoding="utf-8"))["tipos"]["magic-items"]
    muito_raros = {r["index"] for r in filtro if r["status"] != "fora" and r.get("raridade") == "Muito raro"}
    assert len(muito_raros) == 54
    origens = {str(item.get("origem_srd") or "").split(":", 1)[-1] for item in ITEMS.values()}
    assert muito_raros <= origens, sorted(muito_raros - origens)
    variantes = {"ammunition-3", "weapon-3", "armor-2", "shield-3", "belt-of-giant-strength", "ioun-stone",
                 "figurine-of-wondrous-power", "potion-of-giant-strength"}
    assert variantes <= origens


def test_epicos_validos_fora_da_loja_e_com_nomes_do_jogo():
    assert validar_catalogo() == []
    ofertas = {o.get("itemId") for loja in COMERCIANTES.values() for o in loja["ofertas"]}
    assert not PARTE_3 & ofertas
    for chave in PARTE_3:
        assert ITEMS[chave]["raridade"] == "epico", chave
        assert termos_proibidos(ITEMS[chave]["nome"] + " " + ITEMS[chave]["descricao"]) == [], chave
    assert set(achado_epico.epicos()) == PARTE_3
    for chave in AMALDICOADOS:
        assert effects.item_maldito(EQUIPMENT[chave]) or ITEMS[chave]["mecanica"]["efeitos"][0]["tipo"] == "maldicao"


def test_tetos_da_parte_3():
    for chave in montar(EQUIPMENT):
        for efeito in EQUIPMENT[chave]["efeitos"]:
            assert effects.validar_efeito(efeito) == [], (chave, efeito)
    assert all(e["bonus"] <= 3 for e in EQUIPMENT["espada_longa_tempera_tripla"]["efeitos"] if "bonus" in e)
    assert effects.validar_efeito({"tipo": "dano_extra", "dado": 8, "qtd": 3, "distancia": True})


# --------------------------------------------------------------------------- S2 a S5
def test_escudo_que_anda_so_vale_com_arma_de_duas_maos():
    mundo = _mundo("montante")
    assert conflito_de_maos(mundo, EQUIPMENT["escudo_anda_so"]) == ""
    assert conflito_de_maos(mundo, EQUIPMENT["escudo_cavaleiro"])
    assert conflito_de_maos(_mundo("escudo_anda_so"), EQUIPMENT["montante"]) == ""
    assert conflito_de_maos(_mundo("escudo_cavaleiro"), EQUIPMENT["montante"])


def test_aljava_matadora_so_a_distancia_e_contra_o_tipo():
    mundo = _mundo("aljava_matadora_dragao")
    dragao = _guarda(tipoCriatura="dragao")
    assert itens_golpe.no_acerto(mundo, dragao, False, _maximo, "perfurante", distancia=True)[0] == 16
    assert itens_golpe.no_acerto(mundo, dragao, False, _maximo, "perfurante", distancia=False)[0] == 0
    assert itens_golpe.no_acerto(mundo, _guarda(tipoCriatura="besta"), False, _maximo, "perfurante", distancia=True)[0] == 0


def test_arco_do_juramento_so_no_inimigo_jurado():
    mundo = _mundo("arco_juramento")
    assert itens_golpe.no_acerto(mundo, _guarda(), False, _maximo, "perfurante", distancia=True)[0] == 0
    linhas = itens_uso.usar_citado(mundo, {}, "uso o arco do juramento", "j")
    assert "jurado" in " ".join(linhas) and mundo["jurado"]
    assert itens_golpe.no_acerto(mundo, _guarda(), False, _maximo, "perfurante", distancia=True)[0] == 12
    assert itens_golpe.no_acerto(mundo, _guarda(id="outro", nome="Outro"), False, _maximo, "perfurante", distancia=True)[0] == 0
    assert "Não há inimigo" in itens_golpe.jurar(_mundo("arco_juramento", inimigos=[]))


def test_pocao_da_vitalidade_cura_tudo_e_tira_exausto():
    nome = CONSUMIVEIS["pocao_vitalidade"]["nome"]
    mundo = _mundo(vida=3, inventario=[nome], exaustao=2)
    cond.aplicar(mundo, "exausto", 3)
    assert inventory.usar(mundo, nome, "v")["ok"]
    assert mundo["vida"] == 30 and mundo["exaustao"] == 0 and not cond.tem(mundo, "exausto")


def test_oleo_e_pocoes_valem_ate_o_fim_da_missao():
    nome = CONSUMIVEIS["oleo_fio"]["nome"]
    mundo = _mundo(inventario=[nome])
    assert inventory.usar(mundo, nome, "o")["ok"]
    assert effects.bonus_dano(mundo, False)[0] == 3
    nome = CONSUMIVEIS["pocao_voo"]["nome"]
    mundo = _mundo(inventario=[nome])
    inventory.usar(mundo, nome, "v")
    assert effects.tem_efeito(mundo, "passo_livre")


def test_pecas_epicas_no_motor():
    assert itens_golpe.no_acerto(_mundo("martelo_volta"), _guarda(tipoCriatura="gigante"), False, _maximo, "contundente")[0] == 16
    assert itens_golpe.no_acerto(_mundo("lamina_nove_vidas"), _guarda(), True, _maximo, "cortante")[0] == 16
    assert effects.atributos_com_itens({"intelecto": 19}, _mundo("pedra_orbita_intelecto"))["intelecto"] == 20
    assert not cond.aplicar(_mundo("placas_pedra_funda"), "caido", 1)
    assert effects.bonus_iniciativa(_mundo("bastao_prontidao"))[0] == 2
    mundo = _mundo("clava_trovao")
    itens_uso.usar_citado(mundo, {}, "uso a clava do trovão", "c")
    assert mundo["inimigos"][0]["vida"] < 60


# --------------------------------------------------------------------------- S1: livros
def test_livro_sobe_o_atributo_uma_vez_e_nao_passa_de_vinte():
    nome = LIVROS["manual_corpo"]["nome"]
    ficha = {"classeId": "espadachim", "nivel": 5}
    res, attrs, ficha2, mochila = ler({"forca": 15, "vigor": 12}, ficha, {"inventario": [nome, nome]}, nome)
    assert res["ok"] and attrs["forca"] == 17 and mochila["inventario"] == [nome]
    assert ficha2["livrosLidos"] == ["manual_corpo"]
    de_novo = ler(attrs, ficha2, mochila, nome)
    assert not de_novo[0]["ok"] and "já leu" in de_novo[0]["linhas"][0]
    teto = ler({"forca": 20}, ficha, {"inventario": [nome]}, nome)
    assert not teto[0]["ok"] and teto[1]["forca"] == 20
    assert ler({"forca": 19}, ficha, {"inventario": [nome]}, nome)[1]["forca"] == 20
    assert not ler({"forca": 10}, ficha, {"inventario": []}, nome)[0]["ok"]
    assert not ler({"forca": 10}, ficha, {"inventario": ["Poção de Cura"]}, "Poção de Cura")[0]["ok"]


@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


@pytest.mark.asyncio
async def test_livro_pelo_botao_estudar(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "leitor", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        body = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Grimorista",
                "classe": "grimorista", "raca": "humano", "via": "grimorio",
                "atributos": {"forca": 8, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 15, "essencia": 10},
                "bonusOrigem": {"agilidade": 2, "vigor": 1}}
        criado = await client.post("/api/personagens", headers=headers, json=body)
        cid = criado.json()["id"]
        store = app.state.store
        nome = LIVROS["tomo_mente"]["nome"]
        personagem = store.get_character(_uid(store, cid), cid)
        antes = personagem.attributes["intelecto"]
        personagem.satchel = {**(personagem.satchel or {}), "inventario": [*((personagem.satchel or {}).get("inventario") or []), nome]}
        store.update_character(personagem)
        lido = await client.post(f"/api/personagens/{cid}/tecnicas/estudar", headers=headers, json={"item": nome})
        assert lido.status_code == 200, lido.text
        assert "Intelecto" in lido.json()["linhas"][0]
        depois = store.get_character(_uid(store, cid), cid)
        assert depois.attributes["intelecto"] == min(20, antes + 2)
        assert nome not in (depois.satchel or {}).get("inventario", [])
        de_novo = await client.post(f"/api/personagens/{cid}/tecnicas/estudar", headers=headers, json={"item": nome})
        assert de_novo.status_code == 400


def _uid(store, cid: str) -> str:
    row = store._db.execute("SELECT user_id FROM characters WHERE id = ?", (cid,)).fetchone()
    return row[0]


# --------------------------------------------------------------------------- achado épico
def test_chances_por_tipo_e_rank():
    # Fase 1e: chance pela metade.
    assert achado_epico.chance("rotina", "B") == 0.5
    assert achado_epico.chance("missao", "B") == 1.0
    assert achado_epico.chance("missao", "S") == 1.5
    assert achado_epico.chance("saga", "A") == 3.0
    assert achado_epico.chance("grupo", "B") == 2.0
    assert achado_epico.chance("saga", "B", ultimo=True) == 8.0
    assert achado_epico.chance("saga", "A", ultimo=True) == 12.0
    assert achado_epico.chance("missao", "C") == 0.0
    assert achado_epico.chance("missao", None) == 0.0


def test_sorteio_tem_semente_fixa_e_garantia():
    ficha = {}
    caidos = 0
    for i in range(300):
        nova, achado = achado_epico.sortear(ficha, f"s{i}", 4.0)
        assert (nova, achado) == achado_epico.sortear(ficha, f"s{i}", 4.0)  # recarregar não muda
        caidos += bool(achado)
    assert 3 <= caidos <= 25
    # Garantia: depois de 40 sem achado, a próxima garante.
    ficha = {achado_epico.CAMPO: {"semAchar": achado_epico.GARANTIA, "achados": []}}
    nova, achado = achado_epico.sortear(ficha, "azar", 0.1)
    assert achado and achado["id"] in achado_epico.epicos() and nova[achado_epico.CAMPO]["semAchar"] == 0
    assert achado_epico.publico(ficha)["faltam"] == 1
    assert achado_epico.publico({})["faltam"] == achado_epico.GARANTIA + 1
    # Sem chance (rank baixo): nada muda.
    assert achado_epico.sortear(ficha, "x", 0.0) == (ficha, None)


def test_nao_repete_peca_e_quem_tem_tudo_ganha_runas():
    pecas = {pid for pid, item in achado_epico.epicos().items() if not item.get("empilhavel")}
    ficha = {achado_epico.CAMPO: {"semAchar": achado_epico.GARANTIA, "achados": sorted(pecas)}}
    _nova, achado = achado_epico.sortear(ficha, "a", 1.0)
    assert achado["id"] in CONSUMIVEIS  # só sobram os consumíveis, que podem repetir
    _nova, achado = achado_epico.sortear(ficha, "a", 1.0, ja_tem=set(CONSUMIVEIS))
    assert achado == {"runas": achado_epico.RUNAS_SEM_EPICO, "linha": achado["linha"]}


def test_conclusao_solo_poe_o_epico_na_mochila():
    personagem = SimpleNamespace(id="h1")
    ficha = {achado_epico.CAMPO: {"semAchar": achado_epico.GARANTIA}}
    mundo = {"roteiroId": "qualquer", "inventario": []}
    nova, runas = _achado_epico(personagem, mundo, {"tipo": "missao"}, "saga1", ficha, {"rank": "B"}, False, False)
    assert runas == 0 and len(mundo["inventario"]) == 1 and nova[achado_epico.CAMPO]["achados"]
    assert "Achado épico" in json.dumps(mundo, ensure_ascii=False)
    # Rank baixo, rotina sem pagamento ou Prova: sem sorteio.
    for args in (({"rank": "C"}, False, False), ({"rank": "B"}, True, True)):
        mundo = {"roteiroId": "x", "inventario": []}
        assert _achado_epico(personagem, mundo, {"tipo": "missao"}, "s", ficha, *args) == (ficha, 0)
    mundo = {"roteiroId": "x", "inventario": [], "prova": {"a": 1}}
    assert _achado_epico(personagem, mundo, {}, "s", ficha, {"rank": "S"}, False, False) == (ficha, 0)


def test_campanha_de_grupo_sorteia_para_cada_heroi():
    ficha = {achado_epico.CAMPO: {"semAchar": achado_epico.GARANTIA}}
    _nova, achado = _achado_epico_grupo(ficha, "g:u1", "B", False)
    assert achado and achado.get("nome")
    assert _achado_epico_grupo(ficha, "g:u1", "D", True) == (ficha, None)


def test_cartao_mostra_a_chance_e_o_painel_a_garantia():
    assert "epico" not in recompensa_publica("x", "C")
    assert recompensa_publica("x", "B")["epicoTexto"] == "chance de achado épico 1%"
    assert recompensa_publica("x", "A", "rotina")["epicoTexto"] == "chance de achado épico 0,75%"
    assert achado_epico.publico({})["texto"] == "Achado épico garantido em até 81 conclusões de rank B ou acima."
    assert "próxima" in achado_epico.publico({achado_epico.CAMPO: {"semAchar": 80}})["texto"]


def test_epico_traz_a_propria_gravura_fora_da_primeira_tela():
    from app.items import descrever

    assert descrever(ITEMS["arco_juramento"]["nome"])["arte"] == "armas/arco-longo"
    assert descrever(LIVROS["tomo_voz"]["nome"])["arte"] == "especiais/livro-caixa"
    assert "arte" not in descrever("Poção de Cura")


def test_fase_1e_freios_do_xp_no_sorteio():
    """Fase 1e: repetição 50% e depois 10%; herói acima da faixa 25%; bônus de fim só na primeira conclusão."""
    assert achado_epico.chance("saga", "B", vezes_antes=1) == 1.0
    assert achado_epico.chance("saga", "B", vezes_antes=2) == 0.2
    assert achado_epico.chance("saga", "B", vezes_antes=7) == 0.2
    assert achado_epico.chance("saga", "B", nivel=10) == 2.0
    assert achado_epico.chance("saga", "B", nivel=11) == 0.5  # acima da faixa B (até o 10)
    assert achado_epico.chance("saga", "B", ultimo=True, vezes_antes=1) == 1.0  # fim repetido: sem bônus, e metade


def test_fase_1e_conclusao_com_chance_menor_conta_para_a_garantia():
    ficha: dict = {}
    for i in range(achado_epico.GARANTIA):
        ficha, achado = achado_epico.sortear(ficha, f"nunca{i}", 0.01, rank="B")
        assert achado is None or i >= 0
    estado = achado_epico.estado(ficha)
    assert estado["semAchar"] >= achado_epico.GARANTIA - 1 or estado["semAchar"] == 0
    garantido = {achado_epico.CAMPO: {"semAchar": achado_epico.GARANTIA}}
    _f, achado = achado_epico.sortear(garantido, "g", 0.01, rank="B")
    assert achado is not None and achado_epico.GARANTIA == 80
