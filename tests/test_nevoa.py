"""Névoa de exploração no mapa da missão (app/nevoa.py): o ponto não explorado fica coberto, revela quando o herói
chega e não volta atrás; onde ele está e o próximo objetivo nunca ficam cobertos."""

import json

import httpx
import pytest

from app import mapas, nevoa
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.desfecho import CONTORNADO
from app.engine.npcs import mundo_publico
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.grupo_historias import HISTORIAS
from app.mapas import mapa_da_missao, mapa_da_saga, mover_por_texto, pontos_da_missao, registrar_visita
from app.missions import CATALOG
from app.rotina import ROTINAS
from app.sagas import ATOS
from app.story import Character, initial_world

FAROL, LABIRINTO = "farol-de-vespera", "labirinto-dos-espelhos-quebrados"
GRUPO = [ato.script.id for h in HISTORIAS.values() for ato in h.atos]
TODAS = [*CATALOG, *ATOS, "prova-da-guilda", *ROTINAS, *GRUPO]
ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _mundo(roteiro=FAROL):
    heroi = Character("c", "u", "Caju Valente", "Porto", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))
    return initial_world(heroi, CATALOG.get(roteiro) or ATOS[roteiro])


def _nos(roteiro, world=None, **extra):
    return {n["id"]: n for n in mapa_da_missao(roteiro, world, **extra)["nos"]}


def _cobertos(roteiro, world=None, **extra):
    return {i for i, n in _nos(roteiro, world, **extra).items() if n["icone"] == nevoa.ICONE}


# ------------------------------------------------------------------ nasce coberto, sem entregar o ponto


def test_ponto_nao_visitado_nasce_sob_a_nevoa_sem_nome_nem_detalhe():
    mapa = mapa_da_missao(FAROL, _mundo())
    nos = {n["id"]: n for n in mapa["nos"]}
    cobertos = [nos["obj-guardiaoDerrotado"], nos["obj-escolhaFinal"]]
    assert [n["titulo"] for n in cobertos] == ["Terra incógnita 1", "Terra incógnita 2"]
    assert all(n["subtitulo"] == "Sob a névoa" and n["objetivos"] == [] and n["progresso"] is None for n in cobertos)
    assert mapa["nevoa"]["raio"] > 0
    for escondido in ("Galeria da lanterna", "Topo do farol", "Passar pelo Guardião", "Escolher o que fazer com a caixa"):
        assert escondido not in json.dumps(mapa, ensure_ascii=False), escondido
    # Missão 31, D1 (Erick, 23/12): sem total de objetivos antes do fim — nem a névoa nem o resumo contam o arco.
    assert mapa["resumo"].startswith("0 objetivos concluídos") and "de 3" not in mapa["resumo"]


def test_mesma_linguagem_do_mapa_da_saga():
    saga = [n for n in mapa_da_saga("cicatriz-do-multiverso", {})["nos"] if n["icone"] == nevoa.ICONE]
    missao = [n for n in _nos(FAROL, _mundo()).values() if n["icone"] == nevoa.ICONE]
    assert saga[0]["titulo"] == missao[0]["titulo"] == "Terra incógnita 1"
    assert saga[0]["subtitulo"] == missao[0]["subtitulo"] == "Sob a névoa"


# ------------------------------------------------------------------ revela ao chegar, e persiste


def test_chegar_revela_e_continua_revelado_ao_remontar_o_mapa():
    world = _mundo()
    assert "obj-guardiaoDerrotado" in _cobertos(FAROL, world)
    assert mover_por_texto(world, "Subo para a galeria da lanterna")
    no = _nos(FAROL, world)["obj-guardiaoDerrotado"]
    # Chegar revela o lugar; o título do Guardião espera a causa descoberta (cartão 131): até lá, o gancho.
    assert no["titulo"] == "Passar pela figura da lanterna azul" and no["subtitulo"] == "Galeria da lanterna" and no["visitado"]
    # O herói vai embora, o mundo é gravado e lido de novo: o ponto segue revelado, e o outro segue coberto.
    mover_por_texto(world, "Volto ao cais")
    salvo = json.loads(json.dumps(world))
    assert _cobertos(FAROL, salvo) == {"obj-escolhaFinal"}
    # O mundo público enriquece cada objetivo com a "dica" do desfecho ("Falta: ...", app/desfecho.py), que o
    # mapa puro não tem; a garantia da névoa é o mapa em si, então a comparação tira o enfeite dos dois lados.
    def _sem_dica(mapa):
        mapa = json.loads(json.dumps(mapa))
        for no in mapa["nos"]:
            for objetivo in no.get("objetivos") or []:
                objetivo.pop("dica", None)
        return mapa

    assert _sem_dica(mundo_publico(salvo)["mapa"]) == _sem_dica(mapa_da_missao(FAROL, world))


def test_visitar_todos_os_pontos_nunca_esquece_o_primeiro():
    # A lista de visitados tinha limite de 12: um ponto esquecido voltaria para a névoa.
    world = {"roteiroId": LABIRINTO, "locaisVisitados": [f"antigo-{i}" for i in range(12)]}
    for ponto in pontos_da_missao(LABIRINTO):
        world["local"] = ponto["nome"]
        registrar_visita(world)
    assert world["locaisVisitados"][0] == "antigo-0" and _cobertos(LABIRINTO, world) == set()
    assert mapa_da_missao(LABIRINTO, world)["nevoa"] is None  # tudo explorado: a carta fica limpa


def test_a_nevoa_so_recua_conforme_a_missao_anda():
    world = _mundo(LABIRINTO)
    antes = _cobertos(LABIRINTO, world)
    for i, ponto in enumerate(pontos_da_missao(LABIRINTO)[1:]):
        world["progressoConclusao"][ponto["id"].removeprefix("obj-")] = CONTORNADO if i == 1 else True
        agora = _cobertos(LABIRINTO, world)
        assert agora <= antes, ponto["id"]
        antes = agora
    assert antes == set()


# ------------------------------------------------------------------ o rumo nunca fica coberto


@pytest.mark.parametrize("roteiro", [FAROL, LABIRINTO, "cicatriz-ato-1", "cripta-de-khorval"])
def test_onde_estou_e_o_proximo_objetivo_nunca_sob_a_nevoa(roteiro):
    pontos = pontos_da_missao(roteiro)
    marcos = [p["id"].removeprefix("obj-") for p in pontos[1:]]
    for feitos in range(len(marcos)):
        for onde in pontos:
            # Só "local", sem visita registrada: vale até antes de o turno fechar.
            world = {"roteiroId": roteiro, "local": onde["nome"], "progressoConclusao": {m: True for m in marcos[:feitos]}}
            cobertos = _cobertos(roteiro, world)
            atual = mapas.ponto_atual(roteiro, world)["id"]
            assert atual not in cobertos and "obj-" + marcos[feitos] not in cobertos, (feitos, onde["nome"])
            jogador = _nos(roteiro, world)["jogador"]
            assert "névoa" not in jogador["subtitulo"] and "incógnita" not in jogador["subtitulo"]


def test_presenca_acompanha_o_heroi_com_a_nevoa():
    world = _mundo()
    for texto, ponto in (("Desço até a escadaria", "obj-causaDescoberta"), ("Vou para o topo do farol", "obj-escolhaFinal")):
        mover_por_texto(world, texto)
        nos = _nos(FAROL, world)
        assert (nos["jogador"]["x"], nos["jogador"]["y"]) == (nos[ponto]["x"], nos[ponto]["y"])


# ------------------------------------------------------------------ gente e objetos


def test_objeto_que_o_roteiro_escondeu_nao_aparece_mas_o_que_foi_largado_sim():
    """O roteiro já põe objetos nos lugares: num ponto coberto, o mapa contaria o que o jogador ainda não achou."""
    achou = 0
    for roteiro, script in {**CATALOG, **ATOS}.items():
        for objeto in script.objetos:
            if not objeto.get("local") or objeto.get("portador"):
                continue
            world = _mundo(roteiro)
            nos = [n for n in mapa_da_missao(roteiro, world)["nos"] if n["icone"] == nevoa.ICONE]
            assert all(objeto["nome"] not in n["itens"] for n in nos), (roteiro, objeto["id"])
            achou += 1
    assert achou
    world = {"progressoConclusao": {}, "objetos": [{"id": "corda", "nome": "a corda", "local": "Topo do farol"}]}
    assert _nos(FAROL, world)["obj-escolhaFinal"]["itens"] == ["a corda"]


# ------------------------------------------------------------------ vale para todas as missões, com os dados de hoje


@pytest.mark.parametrize("roteiro", TODAS)
def test_toda_missao_existente_ganha_a_nevoa(roteiro):
    assert nevoa.conferir(roteiro) == []


def test_mapa_sem_o_campo_nevoa_usa_a_mesma_conta_do_importador():
    piloto = mapas._dados("missao-" + FAROL)
    assert "nevoa" not in piloto and nevoa.RAIO_MIN <= nevoa.raio(piloto) <= nevoa.RAIO_MAX
    gerado = mapas._dados("missao-" + LABIRINTO)
    assert gerado["nevoa"]["raio"] == nevoa.raio({**gerado, "nevoa": None})


def test_conferir_reprova_missao_sem_nevoa(monkeypatch):
    monkeypatch.setattr(nevoa, "cobrir", lambda *a, **k: None)
    assert any("no começo a névoa cobre []" in e for e in nevoa.conferir(LABIRINTO))


def test_conferir_reprova_nevoa_que_nao_abre(monkeypatch):
    monkeypatch.setattr(nevoa, "_revelados", lambda nos, visitados: {"entrada", nos[1]["id"]})
    assert any("não revela" in e for e in nevoa.conferir(LABIRINTO))


# ------------------------------------------------------------------ a prévia da aventura em andamento


def test_previa_mantem_revelado_o_ponto_visitado_sem_o_marco_cumprido():
    assert _cobertos(FAROL) == {"obj-guardiaoDerrotado", "obj-escolhaFinal"}
    assert _cobertos(FAROL, progresso={}, visitados=["entrada", "obj-escolhaFinal"]) == {"obj-guardiaoDerrotado"}


@pytest.mark.asyncio
async def test_api_de_progresso_leva_os_pontos_visitados_para_a_previa(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "cartografa", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = (await client.post("/api/personagens", headers=h, json={
            "nome": "Taro", "origem": "Porto", "arquetipo": "Errante", "conceito": "explora",
            "atributos": dict.fromkeys(ATTRS, 6)})).json()
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": ficha["id"], "roteiroId": FAROL})).json()
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
        store = app.state.store
        user = store.user_by_token(token)
        world = store.saga_memory(user.id, saga["id"])["mundo"]
        mover_por_texto(world, "Vou para o topo do farol")
        store.save_world(user.id, saga["id"], world)
        dados = (await client.get("/api/missoes/progresso", headers=h, params={"personagemId": ficha["id"]})).json()
    cobertos = {n["id"] for n in dados["missoes"][FAROL]["mapa"]["nos"] if n["icone"] == nevoa.ICONE}
    assert cobertos == {"obj-guardiaoDerrotado"}
    app.state.store.close()


# ------------------------------------------------------------------ a prévia do catálogo = o começo da missão (21/12)

IMPORTADAS = ["cripta-de-khorval", "minas-do-rei-sem-sombra", LABIRINTO, "livro-do-sal"]


@pytest.mark.asyncio
async def test_previa_do_catalogo_nasce_sob_a_nevoa_igual_ao_comeco_da_missao(tmp_path):
    # Decisão do Erick (21/12): a prévia mostra o mapa como ele COMEÇA na missão — só a partida e o próximo objetivo à
    # vista, o resto sob a névoa. O que /api/missoes entrega tem de ser o mesmo véu do mapa dentro da missão no turno 1.
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        catalogo = {m["id"]: m for m in (await client.get("/api/missoes")).json()["missoes"]}
    app.state.store.close()
    for roteiro in IMPORTADAS:
        previa = catalogo[roteiro]["mapa"]
        assert previa["nevoa"] and previa["nevoa"]["raio"] > 0, roteiro
        nos = {n["id"]: n for n in previa["nos"]}
        proximo = next(i for i, n in nos.items() if n["estado"] == "disponivel")
        cobertos = {i for i, n in nos.items() if n["icone"] == nevoa.ICONE}
        assert set(nos) - cobertos == {"entrada", proximo}, roteiro
        assert all(nos[i]["titulo"].startswith("Terra incógnita") and not nos[i]["objetivos"] for i in cobertos), roteiro
        world = _mundo(roteiro)
        world["local"] = pontos_da_missao(roteiro)[0]["nome"]
        assert _cobertos(roteiro, world) == cobertos, roteiro
