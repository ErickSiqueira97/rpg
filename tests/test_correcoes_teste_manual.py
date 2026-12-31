"""Correções do teste manual (dez/2026): arma do atalho de ataque, NPCs ausentes no combate
e o campo "Do arquétipo" na revisão da criação."""

from pathlib import Path

import httpx
import pytest

from app import memory as memoria
from app.config import Settings
from app.engine.equipment import golpe_do_heroi
from app.engine.npcs import mundo_publico
from app.engine.resolve import format_locked
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.story import REGRA_PRESENTES, format_world

RAIZ = Path(__file__).resolve().parent.parent
APP_JS = (RAIZ / "static" / "app.js").read_text(encoding="utf-8")


# ------------------------------------------------------------------ 1a) arma do atalho de ataque
def test_golpe_desarmado_diz_com_os_punhos():
    mundo = {"zona": "corpo", "equipados": {}, "inventario": []}
    assert golpe_do_heroi(mundo) == {"texto": "com os punhos", "arma": "", "desarmado": True}
    # O mundo público leva o texto para o atalho "Atacar" da tela.
    assert mundo_publico(mundo)["golpe"]["texto"] == "com os punhos"


def test_golpe_usa_a_arma_equipada_e_a_de_distancia_quando_longe():
    mundo = {"zona": "corpo", "equipados": {"arma": {"id": "espada_longa", "nome": "uma espada longa"},
                                            "distancia": {"id": "arco_longo", "nome": "um arco longo"}}}
    assert golpe_do_heroi(mundo)["texto"] == "com uma espada longa"
    mundo["zona"] = "longe"
    assert golpe_do_heroi(mundo)["texto"] == "com um arco longo"


def test_narrador_recebe_a_arma_real_e_nao_inventa_outra():
    desarmado = {"zona": "corpo", "equipados": {}, "inventario": [], "npcs": []}
    assert "desarmado, com os punhos (não invente arma" in format_world(desarmado)
    travado = format_locked({"rolagem": {"tipo": "ataque", "resultado": "sucesso"}, "mundo": desarmado, "linhas": []})
    assert '"golpe": "com os punhos"' in travado
    armado = {**desarmado, "equipados": {"arma": {"id": "adaga", "nome": "uma adaga"}}}
    assert "Ataque do protagonista: com uma adaga" in format_world(armado)


def test_atalho_de_ataque_monta_o_texto_pelo_golpe_do_servidor():
    # Cartão 375: as opções de combate (solo e mesa) são do componente único.
    tela = (Path(__file__).resolve().parent.parent / "static" / "missao-tela.js").read_text(encoding="utf-8")
    assert "mundo.golpe && mundo.golpe.texto" in tela
    assert '"Ataco " + alvo + " " + golpe + "."' in tela
    assert "const alvo = comArtigo(inimigos[0]);" in tela  # "Ataco o Guardião" (Fase 0, item 9)


# ------------------------------------------------------------------ 2) NPCs ausentes no combate
def _cidade_com_ausentes():
    return {
        "local": "praça do mercado de Véspera",
        "lugar": "Véspera",
        "npcs": [
            {"nome": "Severina", "papel": "guia", "local": "porto de Sal-Amargo", "presente": False},
            {"nome": "Tácito", "papel": "escriba", "local": "porto de Sal-Amargo", "presente": False},
            {"nome": "Bento", "papel": "guarda", "local": "praça do mercado de Véspera", "presente": True},
        ],
        "inimigos": [{"id": "e0", "nome": "Bandido", "vida": 10, "vidaMax": 10, "ca": 12, "ativo": True}],
    }


def test_regra_de_presenca_cobre_quem_assiste_a_luta():
    assert "Não cite como presentes NPCs que não estão nessa lista" in REGRA_PRESENTES
    texto = format_world(_cidade_com_ausentes())
    assert "NPCs presentes na cena (lista do motor, vale sobre qualquer lembrança): Bento" in texto


def test_validador_rejeita_npc_ausente_assistindo_a_luta():
    mundo = _cidade_com_ausentes()
    problemas = memoria.validar("Severina e Tácito assistem à luta da beira da praça, tensos.", world=mundo, resolved={})
    assert any(p.startswith("PRESENÇA: Severina") for p in problemas)
    assert any(p.startswith("PRESENÇA: Tácito") for p in problemas)
    # Quem está na cena pode assistir; lembrar de quem está longe também pode.
    assert not memoria.validar("Bento observa a luta, com a mão na lança.", world=mundo, resolved={})
    assert not memoria.validar("Você lembra do conselho de Severina antes de erguer a guarda.", world=mundo, resolved={})


class NarradorQueInventaPlateia(FakeGateway):
    """Na primeira prosa põe Severina e Tácito assistindo; na reescrita, obedece."""

    def __init__(self):
        super().__init__()
        self.prosas = 0

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        if expect == "json":
            async for piece in super().stream(route, messages, expect=expect, temperature=temperature):
                yield piece
            return
        self.calls.append((route, messages))
        self.prosas += 1
        texto = ("Severina e Tácito assistem à luta, prendendo a respiração." if self.prosas == 2
                 else "O bandido recua diante do seu golpe.")
        yield Piece(text=f"<narrativa>\n{texto}\n</narrativa>\n<estado>\n{{\"beat\":\"luta\"}}\n</estado>", model="fake")


@pytest.mark.asyncio
async def test_narracao_com_npc_ausente_e_refeita(tmp_path):
    # Modo de duas chamadas (NARRADOR_CHAMADA_UNICA=0): a reescrita da prosa do narrador.
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                        trial_turns_per_day=20, free_turns_per_day=20, narrador_chamada_unica=False)
    app = create_app(settings)
    gateway = NarradorQueInventaPlateia()
    app.state.gateway = gateway
    app.state.narrator.gateway = gateway
    sheet = {"nome": "Lia", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
             "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        personagem = (await client.post("/api/personagens", headers=h, json=sheet)).json()
        saga_id = (await client.post("/api/sagas", headers=h, json={"personagemId": personagem["id"]})).json()["id"]
        assert (await client.post(f"/api/sagas/{saga_id}/turnos", headers=h, json={"abertura": True})).status_code == 200
        store = app.state.store
        user_id = store._db.execute("SELECT user_id FROM sagas WHERE id = ?", (saga_id,)).fetchone()[0]

        def preparar(mundo):
            mundo.update({k: v for k, v in _cidade_com_ausentes().items() if k != "inimigos"})
            return {"ok": True}

        store.mutate_saga_world(user_id, saga_id, preparar)
        turno = await client.post(f"/api/sagas/{saga_id}/turnos", headers=h, json={"texto": "Olho em volta da praça."})
        assert turno.status_code == 200, turno.text
        narracoes = [m["content"] for m in store.saga_memory(user_id, saga_id)["mensagens"] if m["role"] == "narrator"]
        assert "Severina" not in narracoes[-1] and "Tácito" not in narracoes[-1]
        assert gateway.prosas >= 3  # a primeira prosa do turno foi recusada e refeita
    app.state.store.close()


# ------------------------------------------------------------------ 3a) "Do arquétipo" só com escolha
@pytest.fixture
async def cliente(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "vela", "senha": "segredo"})).json()["token"]
        yield client, {"Authorization": f"Bearer {token}"}
    app.state.store.close()


def _corpo(**extra):
    return {
        "nome": "Vela", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Espadachim",
        "classe": "espadachim", "raca": "humano", "conceito": "duelista",
        "atributos": {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8},
        "bonusOrigem": {"agilidade": 2, "vigor": 1}, **extra,
    }


@pytest.mark.asyncio
async def test_revisao_sem_arquetipo_escolhido_nao_cita_arquetipo(cliente):
    client, h = cliente
    poderes = (await client.post("/api/personagens/detalhamento", headers=h, json=_corpo())).json()["poderesIniciais"]
    assert poderes["arquetipoEscolhido"] is False
    assert "...(poderes.arquetipoEscolhido ? [[\"Do arquétipo\", poderes.arquetipo]] : [])" in APP_JS


@pytest.mark.asyncio
async def test_revisao_com_arquetipo_escolhido_mostra_o_certo(cliente):
    client, h = cliente
    poderes = (await client.post("/api/personagens/detalhamento", headers=h,
                                 json=_corpo(arquetipoId="duelista"))).json()["poderesIniciais"]
    assert poderes["arquetipoEscolhido"] is True and poderes["arquetipo"] == "Duelista"
    # Arquétipo de outra classe não vale: o kit vem da classe e o campo some.
    outro = (await client.post("/api/personagens/detalhamento", headers=h,
                               json=_corpo(arquetipoId="lamina_dupla_inexistente"))).json()["poderesIniciais"]
    assert outro["arquetipoEscolhido"] is False
