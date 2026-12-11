"""Fase C8: pendências das fichas por obra. Montante, Dom da Forma, Marca de Ambição e o navio como sistema de
viagem (o Corvo-Marinho fora da campanha em grupo). Semente fixa; as travessias são jogadas pela API."""

import httpx
import pytest

from app import guilda, mapas
from app.banners import _PREVISTAS
from app.bestiario import CRIATURAS
from app.config import Settings
from app.engine import condicoes as cond
from app.engine import fontes, viagem
from app.engine.equipment import EQUIPMENT, ITEM_INICIAL_OPCOES
from app.engine.resolve import _character_resistances, resolve_action
from app.factory import create_app
from app.items import ITEMS, detalhar
from app.missions import CATALOG
from app.poderes_mundo import INSTRUTORES, RECOMPENSAS_PODER, validar as validar_poderes_no_mundo
from app.shop import COMERCIANTES
from app.story import Character
from app.travessias import TRAVESSIAS
from app.validar_historias import validar_roteiro
from conftest import em_combate  # noqa: E402
from tests.test_fase1_sagas_api import NarradorRoteirizado, _passo, _roteiro_do_ato, dados_no_maximo  # noqa: F401

ATTRS = {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 14}
ATAQUE = {"tipo": "ataque", "intencao": "atacar"}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}


def ficha(*fontes_extra, nivel=5, **extra):
    base = {"classeId": "furioso", "nivel": nivel, "salvaguardas": ["forca", "vigor"], "pericias": ["atletismo"],
            "fontes": list(fontes_extra)}
    base.update(extra)
    return base


def mundo(**extra):
    base = {"vida": 40, "vidaMax": 40, "zona": "corpo", "equipados": {"arma": {"id": "montante", "nome": "um montante"}},
            "inimigos": [{"id": "guarda", "nome": "Guarda", "vida": 90, "vidaMax": 90, "ca": 10, "ativo": True, "zona": "corpo",
                          "ataque": 5, "dado": 6, "danoMod": 2, "salvaguarda": -20, "resistencias": ["cortante"]}]}
    base.update(extra)
    return base


def turno(acao, sheet, world=None, intent=NADA, seed="s"):
    heroi = Character("c", "u", "Lia", "Porto", "Furioso", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=em_combate(world if world is not None else mundo()), action=acao,
                          intent=intent, seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def _texto(res) -> str:
    return " ".join(res["linhas"])


# ---------------------------------------------------------------- Montante

def test_montante_e_a_espada_grande_do_srd_na_loja_e_no_kit():
    assert EQUIPMENT["montante"]["dado"] == 6 and EQUIPMENT["montante"]["qtdDados"] == 2
    assert set(EQUIPMENT["montante"]["propriedades"]) == {"duas_maos", "pesada"}
    assert ITEMS["montante"]["mecanica"]["qtdDados"] == 2
    assert any("2d6 cortante" in a["valor"] for a in detalhar("um montante")["atributos"])
    assert {o["id"]: o["preco"] for o in COMERCIANTES["porto_vespera"]["ofertas"]}["montante"] == 50
    assert ["montante"] in ITEM_INICIAL_OPCOES["furioso"]


def test_montante_rola_dois_dados(monkeypatch):
    import app.engine.acao_ataque as ataque  # o dano da arma rola aqui desde a divisão do resolve.py

    monkeypatch.setattr(ataque, "roll_die", lambda rng, lados: lados)  # todo dado no máximo
    world = mundo()
    world["inimigos"][0]["resistencias"] = []
    for i in range(30):
        res = turno("ataco o guarda", ficha(nivel=1), world=world, intent=ATAQUE, seed=f"m{i}")
        if res["rolagem"]["resultado"] == "sucesso":
            # 2d6 no máximo (12) + Força 16 (+3) = 15; no crítico 4d6 = 24 + 3 = 27.
            assert 90 - res["mundo"]["inimigos"][0]["vida"] in {15, 27}
            return
    raise AssertionError


# ---------------------------------------------------------------- Dom da Forma

def test_dom_da_forma_escolhe_uma_vez_e_da_resistencia_e_vantagem():
    sheet = ficha("dom_forma")
    assert fontes.forma_do_dom(sheet) is None
    res = turno("minha forma: elástica", sheet, world=mundo(inimigos=[]))
    assert "Forma Elástica" in res["linhas"][0] and res["sheet"]["domForma"] == "elastica"
    sheet = res["sheet"]
    assert "já tem forma" in turno("minha forma: brasa", sheet, world=mundo(inimigos=[]))["linhas"][0]
    assert "contundente" in _character_resistances(sheet, mundo())["resistencias"]
    intent = {"tipo": "pericia", "intencao": "forcar", "pericia": "atletismo", "atributo": "forca"}
    assert turno("empurro a porta emperrada", sheet, world=mundo(inimigos=[]), intent=intent)["rolagem"]["modo"] == "vantagem"


def test_dom_da_forma_afunda_na_agua_e_dorme_molhado():
    sheet = ficha("dom_forma", domForma="brasa")
    res = turno("pulo no rio e tento nadar até a outra margem", sheet, world=mundo(inimigos=[]))
    assert "afunda" in _texto(res)
    assert cond.tem(res["mundo"], "molhado")
    assert "fogo" not in _character_resistances(sheet, res["mundo"])["resistencias"]
    assert "fogo" in _character_resistances(sheet, mundo())["resistencias"]
    assert fontes.agua_funda(mundo(), ficha(), "nado ate a margem") == []  # sem o Dom, nada muda


# ---------------------------------------------------------------- Marca de Ambição

def test_ambicao_de_ferro_passa_por_cima_da_resistencia():
    sheet = ficha("ambicao")
    assert fontes.vontade(mundo(), sheet) == 3  # proficiência do nível 5
    for i in range(30):
        res = turno("ataco o guarda com ambição de ferro", sheet, world=mundo(), intent=ATAQUE, seed=f"f{i}")
        assert "Ambição de Ferro" in res["linhas"][0]
        if res["rolagem"]["resultado"] == "sucesso":
            assert "ignora resistências" in _texto(res) and "resistente" not in _texto(res).lower()
            return
    raise AssertionError


def test_ambicao_de_ver_da_desvantagem_ao_proximo_golpe_e_gasta_vontade():
    sheet = ficha("ambicao", nivel=1)  # proficiência 2: duas Ambições por descanso
    res = turno("ambição de ver", sheet)
    assert "Ambição de Ver: desvantagem" in _texto(res) and not res["mundo"].get("ambicaoVer")
    res2 = turno("ambição de ver", sheet, world=res["mundo"], seed="2")
    assert "Ambição de Ver" in res2["linhas"][0]
    assert "Sem Vontade" in turno("ambição de ver", sheet, world=res2["mundo"], seed="3")["linhas"][0]


def test_ambicao_de_coroa_so_no_nivel_9_e_amedronta():
    assert "nível 9" in turno("ambição de coroa", ficha("ambicao", nivel=5))["linhas"][0]
    res = turno("ambição de coroa", ficha("ambicao", nivel=9))
    assert "Ambição de Coroa" in res["linhas"][0] and "Amedrontado" in _texto(res)
    assert cond.tem(res["mundo"]["inimigos"][0], "amedrontado")
    assert fontes.vontade(res["mundo"], ficha("ambicao", nivel=9)) == 4 - 2


def test_fontes_novas_vem_da_historia_e_de_instrutor():
    assert validar_poderes_no_mundo() == []
    assert RECOMPENSAS_PODER["travessia-fruto-que-nao-apodrece"]["poderes"] == ["dom_forma"]
    assert RECOMPENSAS_PODER["travessia-imediato-partido"]["poderes"] == ["ambicao"]
    assert "ambicao" in INSTRUTORES["capita_benedita"]["ensina"]


# ---------------------------------------------------------------- navio e viagem

def _mundo_de_viagem(rota="vespera_relento"):
    world = {"vida": 30, "vidaMax": 30, "zona": "corpo", "inimigos": [], "progressoConclusao": {viagem.MARCO: False}}
    viagem.iniciar(world, rota)
    return world


def test_viagem_passa_dias_com_encontros_e_tripulacao():
    world = _mundo_de_viagem("cinzario_metronomo")
    assert [n["nome"] for n in world["npcs"]][:1] == ["Capitã Benedita Brisa"]
    assert viagem.marco_bloqueado(world, viagem.MARCO)
    linhas_todas = []
    for i in range(12):
        res = turno("seguimos viagem", ficha(), world=world, seed=f"v{i}")
        world = res["mundo"]
        linhas_todas += res["linhas"]
        for inimigo in world.get("inimigos") or []:
            if inimigo.get("ativo") and inimigo["vida"] > 0:
                assert "primeiro a luta" in turno("seguimos viagem", ficha(), world=world, seed="x")["linhas"][0]
                inimigo["vida"] = 0
                inimigo["ativo"] = False
        if world["viagem"]["chegou"]:
            break
    assert world["viagem"]["chegou"] and world["progressoConclusao"][viagem.MARCO] is True
    assert world["local"] == "Docas do Metrônomo"
    assert any(l.startswith("⛵ Dia 1") for l in linhas_todas)
    assert not viagem.marco_bloqueado(world, viagem.MARCO)


def test_tripulante_ajuda_uma_vez_por_viagem():
    world = _mundo_de_viagem()
    viagem_ = world["viagem"]
    assert viagem._ajudante(viagem_, "atletismo")["nome"] == "Tibério Cordame"
    viagem_["ajudaram"].append("tiberio")
    assert viagem._ajudante(viagem_, "atletismo") is None


def test_encontros_sao_do_motor_com_semente_fixa():
    assert viagem.encontro_do_dia("vespera_relento", "a", 1) == viagem.encontro_do_dia("vespera_relento", "a", 1)
    for rota in viagem.ROTAS.values():
        assert all(e in viagem.ENCONTROS for e in rota["encontros"])


# missão -> (rank, nível, decisão final, mundo no bestiário, poder ganho)
TRAVESSIAS_C8 = {
    "travessia-livro-de-contas": ("E", 2, "Decido entregar o livro de contas à Guarda das Salinas.", None),
    "travessia-fruto-que-nao-apodrece": ("C", 6, "Decido comer um dos frutos e enterrar os outros em Cinzário.", "dom_forma"),
    "travessia-imediato-partido": ("B", 9, "Decido perdoar a dívida e devolver o velho companheiro ao navio.", "ambicao"),
}


def test_travessias_registradas_com_mapa_pintura_e_rota():
    assert {m.id for m in TRAVESSIAS} == set(TRAVESSIAS_C8)
    for m in TRAVESSIAS:
        rank, nivel, _d, _p = TRAVESSIAS_C8[m.id]
        assert CATALOG[m.id] is m and m.viagem in viagem.ROTAS
        assert (m.rank_minimo, m.recommended_level, guilda.rank_por_nivel(m.recommended_level)) == (rank, nivel, rank)
        assert validar_roteiro(m) == [], m.id
        assert mapas.mapa_da_missao(m.id) is not None and m.id in _PREVISTAS
        assert any(c.id == m.final_enemy[0] for c in CRIATURAS)
        assert viagem.MARCO in [k for k, _l, _t in m.markers]


@pytest.mark.asyncio
@pytest.mark.parametrize("mid", list(TRAVESSIAS_C8))
async def test_travessia_de_ponta_a_ponta(tmp_path, dados_no_maximo, monkeypatch, mid):
    # A abordagem de saqueadores tem teste próprio (acima); aqui todo dia é de destroços, para o ensaio não depender
    # da semente da saga nem de um herói de nível 1 aguentar a luta.
    monkeypatch.setattr(viagem, "encontro_do_dia", lambda rota, seed, dia: "destrocos")
    script = CATALOG[mid]
    rank, _nivel, decisao, poder = TRAVESSIAS_C8[mid]
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    narrador = NarradorRoteirizado()
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "ensaio_c8", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        p = (await client.post("/api/personagens", headers=h, json={
            "nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
            "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}})).json()
        store = app.state.store
        user_id = store.user_by_username("ensaio_c8").id
        ficha_db = store.get_character(user_id, p["id"])
        ficha_db.sheet = {**(ficha_db.sheet or {}), "guilda": {"rank": rank}}
        store.update_character_sheet(ficha_db)
        narrador.roteiro = _roteiro_do_ato(script)
        r = await client.post("/api/sagas", headers=h, json={"personagemId": p["id"], "roteiroId": mid})
        assert r.status_code == 200, r.text
        url = f"/api/sagas/{r.json()['id']}/turnos"

        async def agir(texto):
            resp = await client.post(url, headers=h, json={"texto": texto})
            assert resp.status_code == 200, (texto, resp.text)
            return resp.json()

        await client.post(url, headers=h, json={"abertura": True})
        # O narrador tenta marcar a chegada antes da hora: o motor recusa.
        narrador.roteiro["seguimos"] = _passo(estado={"marcos": {viagem.MARCO: True}})
        r = await agir("Seguimos viagem.")
        for _ in range(20):
            mundo_ = r["mundo"]
            if mundo_["viagem"]["chegou"]:
                break
            assert mundo_["progressoConclusao"][viagem.MARCO] is False
            r = await agir("Seguimos viagem.")
        assert r["mundo"]["viagem"]["chegou"] and r["mundo"]["progressoConclusao"][viagem.MARCO] is True
        assert "Poção de Cura" in r["mundo"]["inventario"]  # os destroços do caminho
        r = await agir(f"Baixo a arma e proponho uma trégua a {script.final_enemy[1]}.")
        inimigo = next(m[0] for m in script.markers if m[2] == "inimigo")
        assert r["mundo"]["progressoConclusao"][inimigo] is True, r["mundo"]["progressoConclusao"]
        final = await agir(decisao)
        assert final["mundo"]["objetivoStatus"] == "concluida", final["mundo"]["progressoConclusao"]
        if poder:
            assert poder in (store.get_character(user_id, p["id"]).sheet.get("fontes") or [])
    app.state.store.close()
