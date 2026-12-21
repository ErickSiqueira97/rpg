"""Fase 3 da Guilda: a Prova da Guilda (missão de entrada do herói novo).

O motor confirma as etapas, rola o teste, conduz a luta não letal contra o Boneco de Aferição, reconhece a
decisão e grava o rank antes da narração. O narrador (roteirizado aqui) só conta a cena e não marca nada.
"""

import copy
import json

import httpx
import pytest

from app import guilda
from app.config import Settings
from app.engine import prova
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.story import validate_narrator_patch
from tests.test_fase0_missao_farol import dados_no_maximo  # noqa: F401 (fixture)

pytestmark = pytest.mark.guilda

FICHA = {"nome": "Brisa Tecelã", "origem": "Vale", "arquetipo": "Errante", "conceito": "aprendiz de espadachim",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


class NarradorQueTentaMarcar(FakeGateway):
    """Conta a cena e, de propósito, tenta concluir a missão e marcar tudo: o motor ignora."""

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        self.calls.append((route, messages))
        estado = {"beat": "O salão ecoa.", "objetivoStatus": "concluida",
                  "marcos": {"provaChegada": True, "provaAtributo": True, "provaCombate": True, "provaDecisao": "x"}}
        if expect == "json":
            teste = {"tipo": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma"}
            yield Piece(text=json.dumps({"intencao": "agir", "teste": teste,
                                         "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                                         "ganchos": {"sucesso": "", "falha": ""},
                                         "narrativa": {"cena": "O salão ecoa.", "sucesso": "", "falha": ""},
                                         "estado": estado}, ensure_ascii=False), model="fake")
            return
        yield Piece(text=f"<narrativa>\nO salão ecoa.\n</narrativa>\n<estado>\n{json.dumps(estado)}\n</estado>",
                    model="fake")


async def _cliente(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorQueTentaMarcar()
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    token = (await client.post("/api/cadastro", json={"usuario": "brisa_teste", "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    personagem = (await client.post("/api/personagens", headers=h, json=FICHA)).json()
    return app, client, h, personagem


@pytest.mark.asyncio
async def test_prova_de_ponta_a_ponta_pela_api(tmp_path, dados_no_maximo):  # noqa: F811
    app, client, h, personagem = await _cliente(tmp_path)
    pid = personagem["id"]
    try:
        # Herói novo (portão): antes da primeira missão, a abertura vem primeiro e sugerida, e a Prova não abre.
        quadro = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()
        lista = quadro if isinstance(quadro, list) else quadro.get("missoes") or quadro.get("itens")
        assert lista[0]["id"] == "farol-de-vespera" and lista[0]["sugerida"] is True
        assert all(m["sugerida"] is False for m in lista[1:]) and prova.PROVA_ID not in {m["id"] for m in lista}
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": prova.PROVA_ID})
        assert r.status_code == 409 and r.json()["faltam"] == ["concluir a primeira missão"]
        # Concluiu a primeira missão (descobriu a Guilda): a Prova vem primeiro e sugerida; o resto fica travado.
        store = app.state.store
        ficha = store.get_character(store.user_by_username("brisa_teste").id, pid)
        ficha.sheet = guilda.registrar_feitos(ficha.sheet, [{"tipo": "missao", "id": "farol-de-vespera", "rank": "E"}], agora=1)
        store.update_character_sheet(ficha)
        quadro = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()
        lista = quadro if isinstance(quadro, list) else quadro.get("missoes") or quadro.get("itens")
        assert lista[0]["id"] == prova.PROVA_ID and lista[0]["sugerida"] is True
        assert all(m["sugerida"] is False for m in lista[1:])
        assert (await client.get(f"/api/personagens/{pid}/guilda", headers=h)).json()["semRank"] is True

        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid,
                                                                 "roteiroId": prova.PROVA_ID})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(texto):
            r = await client.post(url, headers=h, json={"texto": texto})
            assert r.status_code == 200, r.text
            return r.json()

        abertura = (await client.post(url, headers=h, json={"abertura": True})).json()
        assert abertura["mundo"]["objetivoStatus"] != "concluida"  # o narrador tentou; o motor não deixou

        r = await agir("Cumprimento Quitéria e olho o quadro de contratos.")
        assert r["mundo"]["progressoConclusao"]["provaChegada"] is True
        assert not r["mundo"]["progressoConclusao"].get("provaAtributo")
        assert "CD 13" in " ".join(r.get("linhas") or []) + r.get("narrativa", "")

        r = await agir("Faço a tentativa com cuidado.")
        assert r["mundo"]["progressoConclusao"]["provaAtributo"] is True
        assert not r["mundo"]["progressoConclusao"].get("provaCombate")

        for _ in range(prova.RODADAS_BONECO + 1):
            r = await agir("Ataco o Boneco de Aferição com a espada.")
            if r["mundo"]["progressoConclusao"].get("provaCombate"):
                break
        assert r["mundo"]["progressoConclusao"]["provaCombate"] is True
        assert r["mundo"]["objetivoStatus"] != "concluida"

        r = await agir("Hesito e fico olhando.")  # sem decisão clara: nada muda
        assert not r["mundo"]["progressoConclusao"].get("provaDecisao")

        r = await agir("Levanto a viga e protejo o recruta primeiro.")
        assert r["mundo"]["objetivoStatus"] == "concluida"

        g = (await client.get(f"/api/personagens/{pid}/guilda", headers=h)).json()
        assert g["semRank"] is False and g["rank"] in guilda.RANKS
        assert guilda.indice(g["rank"]) <= guilda.indice(guilda.TETO_PROVA)
        assert g["prova"]["feita"] is True
        assert any("recruta" in c.lower() for c in json.dumps(g["cronica"], ensure_ascii=False).split("\\n"))

        perfil = (await client.get(f"/api/personagens/{pid}/perfil", headers=h)).json()
        assert perfil["guilda"]["rank"] == g["rank"]
        assert any("recruta" in c for c in perfil["guilda"]["cronica"])

        # O rank foi gravado antes da narração e a missão só conta uma vez.
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": prova.PROVA_ID})
        assert r.status_code == 409 and r.json()["codigo"] == "prova_feita"

        quadro = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()
        lista = quadro if isinstance(quadro, list) else quadro.get("missoes") or quadro.get("itens")
        assert all(m["sugerida"] is False for m in lista)
    finally:
        await client.aclose()
        app.state.store.close()


# --------------------------------------------------------------------------- etapas, direto no motor


def _mundo(nivel=1, classe="cacador"):
    sheet = {"nivel": nivel, "classeId": classe, "pericias": [], "salvaguardas": []}
    world = {"roteiroId": prova.PROVA_ID, "progressoConclusao": {}, "vida": 10, "vidaMax": 10}
    return prova.preparar(world, sheet), sheet


def test_boneco_acompanha_o_nivel_e_nao_e_letal():
    for n in (1, 5, 11, 20):
        b = prova.boneco(n)
        assert 4 * n <= b["vida"] <= 10 * n + 2
        assert b["naoLetal"] and b["final"] and not b["ativo"]


def test_chegada_so_marca_a_etapa_e_mostra_a_cd():
    world, sheet = _mundo()
    res = prova.antes(None, world, sheet, "olho o salão", "s")
    assert world["progressoConclusao"] == {"provaChegada": True}
    assert world["prova"]["etapa"] == "atributo"
    assert any("CD 13" in l for l in res["linhas"])


def test_queda_a_zero_nao_mata_e_vale_zero():
    world, _ = _mundo()
    world["prova"]["etapa"] = "combate"
    world.update({"vida": 0, "morto": True, "derrota": True})
    res = {"linhas": []}
    prova.depois(world, res)
    assert world["vida"] == 1 and "morto" not in world and "derrota" not in world
    assert world["prova"]["resultados"]["combate"] == "caiu" and world["prova"]["pontos"]["combate"] == 0
    assert world["prova"]["etapa"] == "decisao"


def test_aguentar_quatro_rodadas_vale_um_ponto():
    world, _ = _mundo()
    world["prova"]["etapa"] = "combate"
    for _ in range(prova.RODADAS_BONECO):
        prova.depois(world, {"linhas": []})
    assert world["prova"]["resultados"]["combate"] == "resistiu" and world["prova"]["pontos"]["combate"] == 1


def test_derrubar_o_boneco_vale_dois():
    world, _ = _mundo()
    world["prova"]["etapa"] = "combate"
    world["inimigos"][0]["vida"] = 0
    prova.depois(world, {"linhas": []})
    assert world["prova"]["pontos"]["combate"] == 2


@pytest.mark.parametrize("texto,escolha", [
    ("Protejo o recruta e deixo o selo.", "proteger"),
    ("Pego o selo e sigo em frente.", "cumprir"),
    ("Recuo e aviso a Guilda de onde a passagem cede.", "recuar"),
])
def test_decisao_reconhecida_pelo_motor(texto, escolha):
    world, sheet = _mundo()
    world["prova"]["etapa"] = "decisao"
    prova.antes(None, world, sheet, texto, "s")
    assert world["prova"]["resultados"]["decisao"] == escolha
    assert world["objetivoStatus"] == "concluida" and world["prova"]["etapa"] == "fim"


def test_narrador_nao_marca_etapas_nem_conclui_a_prova():
    world, _ = _mundo()
    patch = {"marcos": {"provaDecisao": "x"}, "objetivoStatus": "concluida", "beat": "ok"}
    livre, regrado = validate_narrator_patch(world, copy.deepcopy(patch), "decido proteger o recruta")
    for parte in (livre, regrado):
        assert "marcos" not in parte and "objetivoStatus" not in parte


# --------------------------------------------------------------------------- rank da Prova


def _heroi_antigo_com_feitos():
    sheet = {"nivel": 12}
    feitos = [{"tipo": "missao", "id": f"m{i}", "rank": "C"} for i in range(4)] + \
             [{"tipo": "chefe", "id": "c1", "rank": "C"}]
    return guilda.registrar_feitos(sheet, feitos, 1700000000)


def test_prova_nunca_passa_de_b_e_conta_os_feitos_antigos():
    sheet = _heroi_antigo_com_feitos()
    sheet, linhas = guilda.aplicar_prova(sheet, {}, [], pontos=6, cronica="Protegeu o recruta.",
                                         agora=1700000000)
    assert guilda.estado(sheet)["rank"] == "B"  # teto da Prova, mesmo com nível e feitos para mais
    assert guilda.prova_feita(sheet)
    assert any("Balança de Aferição" in l for l in linhas)
    assert guilda.estado(sheet)["cronica"]


def test_prova_so_uma_vez():
    sheet = {"nivel": 1}
    sheet, _ = guilda.aplicar_prova(sheet, {}, [], pontos=2, cronica="Recuou.", agora=1700000000)
    rank = guilda.estado(sheet)["rank"]
    feitos = [f for f in guilda.estado(sheet)["feitos"] if f.get("tipo") == "prova"]
    sheet, _ = guilda.aplicar_prova(sheet, {}, [], pontos=6, cronica="De novo.", agora=1700003600)
    assert len([f for f in guilda.estado(sheet)["feitos"] if f.get("tipo") == "prova"]) == len(feitos) == 1
    assert guilda.estado(sheet)["rank"] == rank
