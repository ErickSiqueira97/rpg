"""Cartão 279 (Sol, 26/12): o Farol concluído revelava o chefe e as opções da caixa.

Reprodução (docs/fases/fase-cartao279-farol-concluido.md): o detalhe do Farol em Aventuras listava "Passar pelo
Guardião" e "Decidir o destino da caixa" (riscados, depois de concluir; à vista, antes), e o Diário da missão contava
desde o 1º turno o lugar do Guardião e as opções da caixa ("entregue a quem a espera, esconda, abra ou use…"). O mapa
dos dois lugares cobre esses passos com a névoa (tests/test_nevoa.py). Causa: as listas de objetivos não seguiam a
névoa do mapa. O corte do 131 só valia para missões com texto em app/previa.OBJETIVOS, e o Farol não tem.

Os dois estados: quem ainda não concluiu segue com o 1º passo à vista. No Diário, o passo sob a névoa fica com a
tarefa neutra, sem lugar nem "como" (a régua do marco guardado), e as opções da caixa entram na hora da decisão. Quem
concluiu vê o estado de concluído, sem chefe nem opções.
"""

import json

import httpx
import pytest

from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine.npcs import mundo_publico
from app.engine.prova import PROVA
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.mapas import mapa_da_missao, marcos_sob_nevoa
from app.missions import CATALOG, STARTER
from app.pontos import objetivos_da_historia
from app.previa import objetivos_publicos
from app.story import Character, initial_world
from tests.test_farol_conclusao_bambu import NarradorDoBambu, d20_em_15  # noqa: F401

FAROL = "farol-de-vespera"
NEUTRO = ["Investigar o farol", "Por descobrir.", "Por descobrir."]
# O que o 279 viu: o chefe pelo passo e as opções da caixa (o "como" da decisão final), e os lugares sob a névoa.
SPOILERS = ("Passar pelo Guardião", "Escolher o que fazer com a caixa", "Galeria da lanterna", "Topo do farol",
            "esconda, abra ou use")
# No Diário, a tarefa neutra do passo fica (como no marco guardado); o lugar e o como, não.
SPOILERS_DO_DIARIO = ("Galeria da lanterna", "Topo do farol", "esconda, abra ou use")
OPCOES = "A caixa de Maíra está nas suas mãos: entregue a quem a espera, esconda, abra ou use contra quem reacendeu o farol"
ATTRS = {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}


def _heroi():
    return Character("c", "u", "Luna Bambu", "Porto", "cacador", "", dict(ATTRS), ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _diario(mundo):
    return {o["id"]: o for o in mundo["pontosDeInteresse"]["objetivos"]}


# ------------------------------------------------------------------ a prévia segue a névoa do mapa


def test_previa_do_farol_guarda_o_chefe_e_a_decisao():
    objetivos = objetivos_publicos(STARTER)
    assert [o["objetivo"] for o in objetivos] == NEUTRO
    assert not any(s in json.dumps(objetivos, ensure_ascii=False) for s in SPOILERS)


@pytest.mark.parametrize("script", [*CATALOG.values(), PROVA], ids=lambda s: s.id)
def test_nenhuma_previa_nomeia_o_passo_que_o_mapa_cobre(script):
    """A regra vale para todo o catálogo: passo sob a névoa da prévia nunca sai com nome na lista."""
    cobertos = marcos_sob_nevoa(script.id)
    for etapa in objetivos_publicos(script):
        if etapa["id"] in cobertos:
            assert etapa["objetivo"] == "Por descobrir.", (script.id, etapa)


def test_o_passo_a_vista_no_mapa_segue_com_nome():
    # O 1º passo é o rumo: o mapa o mostra e a lista também (o fluxo normal de quem ainda não jogou).
    mapa = mapa_da_missao(FAROL)
    assert "causaDescoberta" not in marcos_sob_nevoa(FAROL, mapa=mapa)
    assert marcos_sob_nevoa(FAROL, mapa=mapa) == {"guardiaoDerrotado", "escolhaFinal"}
    assert objetivos_publicos(STARTER)[0]["objetivo"] == "Investigar o farol"


def test_missao_sem_mapa_nao_cobre_nada():
    assert marcos_sob_nevoa("roteiro-que-nao-existe") == set()


# ------------------------------------------------------------------ o Diário segue a névoa do mapa


@pytest.mark.parametrize("script", list(CATALOG.values()), ids=lambda s: s.id)
def test_diario_do_1o_turno_nao_conta_o_que_o_mapa_cobre(script):
    world = initial_world(_heroi(), script)
    cobertos = marcos_sob_nevoa(script.id, world)
    for objetivo in objetivos_da_historia(world):
        if objetivo["id"] in cobertos:
            assert (objetivo["onde"], objetivo["como"]) == ("", ""), (script.id, objetivo)
            assert objetivo["texto"], (script.id, objetivo)


def test_diario_do_farol_no_1o_turno():
    diario = _diario(mundo_publico(initial_world(_heroi(), STARTER)))
    assert (diario["causaDescoberta"]["texto"], diario["causaDescoberta"]["onde"]) == ("Investigar o farol", "Escadaria do farol")
    # Cartão 131 (Sol): antes da revelação, a tarefa neutra é um gancho; nem o título do Guardião nem a caixa.
    assert [(diario[c]["texto"], diario[c]["onde"], diario[c]["como"]) for c in ("guardiaoDerrotado", "escolhaFinal")] == [
        ("Passar pela figura da lanterna azul", "", ""), ("Escolher o que fazer com o que você carrega", "", "")]
    assert not any(s in json.dumps(list(diario.values()), ensure_ascii=False) for s in SPOILERS_DO_DIARIO)


def test_o_diario_usa_o_mapa_ja_montado_e_da_o_mesmo():
    world = initial_world(_heroi(), STARTER)
    assert objetivos_da_historia(world, mapa_da_missao(FAROL, world)) == objetivos_da_historia(world)


# ------------------------------------------------------------------ os dois estados, jogando pela API


@pytest.mark.guilda  # o portão do jogador novo ligado, como em produção
@pytest.mark.asyncio
async def test_farol_antes_e_depois_de_concluir(tmp_path, d20_em_15):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorDoBambu()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "sol_279", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Sol", "origem": "Porto", "arquetipo": "Errante", "conceito": "devota da Via da Fé", "atributos": ATTRS}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]

        async def farol_no_quadro():
            quadro = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]
            return next(m for m in quadro if m["id"] == FAROL)

        # Antes: o Farol abre (portão), com o 1º passo à vista e nada do chefe nem da caixa.
        antes = await farol_no_quadro()
        assert antes["liberada"] is True and [o["objetivo"] for o in antes["objetivos"]] == NEUTRO
        assert not any(s in json.dumps(antes["objetivos"], ensure_ascii=False) for s in SPOILERS)

        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": FAROL})).json()

        async def agir(corpo):
            r = await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json=corpo)
            assert r.status_code == 200, r.text
            return r.json()["mundo"]

        def seguir(mundo):
            return next(n["acao"]["texto"] for n in mundo["mapa"]["nos"] if (n.get("acao") or {}).get("tipo") == "seguir")

        mundo = await agir({"abertura": True})
        diario = _diario(mundo)
        assert diario["guardiaoDerrotado"]["onde"] == diario["escolhaFinal"]["onde"] == diario["escolhaFinal"]["como"] == ""
        assert not any(s in json.dumps(mundo["pontosDeInteresse"], ensure_ascii=False) for s in SPOILERS_DO_DIARIO)

        mundo = await agir({"texto": "Desço nas pedras e socorro o guarda preso."})
        mundo = await agir({"texto": "Examino o símbolo riscado no poste."})
        mundo = await agir({"texto": seguir(mundo)})
        mundo = await agir({"texto": "Olho as pegadas nos degraus."})
        assert mundo["progressoConclusao"]["causaDescoberta"] is True
        # Causa descoberta: o Guardião é o próximo passo, o mapa o revela e o Diário também. A caixa segue guardada.
        diario = _diario(mundo)
        assert (diario["guardiaoDerrotado"]["texto"], diario["guardiaoDerrotado"]["onde"]) == ("Passar pelo Guardião", "Galeria da lanterna")
        assert (diario["escolhaFinal"]["onde"], diario["escolhaFinal"]["como"]) == ("", "")

        mundo = await agir({"texto": seguir(mundo)})
        mundo = await agir({"texto": "Falo com Elói Varela e peço que me deixe passar."})
        assert mundo["progressoConclusao"]["guardiaoDerrotado"] is True
        # Guardião superado: a decisão é a vez, e as opções da caixa entram no Diário e nos chips (o fluxo normal).
        diario = _diario(mundo)
        assert (diario["escolhaFinal"]["texto"], diario["escolhaFinal"]["onde"], diario["escolhaFinal"]["como"]) == (
            "Escolher o que fazer com a caixa", "Topo do farol", OPCOES)
        assert "Entregar a caixa a quem a espera" in [o["rotulo"] for o in (mundo.get("decisaoFinal") or {}).get("opcoes") or []]

        mundo = await agir({"texto": "Entrego a caixa a Elói Varela."})
        assert mundo["objetivoStatus"] == "concluida"
        # Depois: o Diário diz o que foi cumprido, sem lugar nem como.
        assert all(o["feito"] and not o["onde"] and not o["como"] for o in mundo["pontosDeInteresse"]["objetivos"])

        # O cartão do Farol concluído: os mesmos passos guardados (a tela diz "Etapa cumprida",
        # tests/js/aventura-objetivos-guardados.test.mjs), e o banner do herói que já viveu a revelação.
        depois = await farol_no_quadro()
        assert [o["objetivo"] for o in depois["objetivos"]] == NEUTRO
        assert not any(s in json.dumps(depois["objetivos"], ensure_ascii=False) for s in SPOILERS)
        assert not any(s in json.dumps(depois["mapa"], ensure_ascii=False) for s in SPOILERS)
    app.state.store.close()
