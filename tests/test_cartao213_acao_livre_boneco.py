"""Cartão 213 (Erick, 26/12): na luta com o Boneco de Aferição, qualquer ação livre virava golpe no boneco.

Ele ditou "tento observar em volta" e a tela contou o personagem batendo no boneco. Duas falhas encadeadas:

1. A IA (árbitro) rotulava a ação como ataque. O motor recusava o ataque (o texto não ataca), mas o trocava por um
   teste do atributo que a IA dera AO GOLPE (Força), antes das regras que leem a ação declarada.
2. Na chamada única, a IA já escreve a narração do golpe que ela previu; a escolha da narração só conferia
   sucesso/falha, não se o motor rolou o mesmo tipo de ação. A narração "seu golpe acerta o Boneco" ia para a tela.

A ação declarada é a que resolve: observar é Percepção, conversar é social, afastar é movimento. Só ataca quem ataca.
"""

import json

import httpx
import pytest

from app import guilda
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine import prova, rng
from app.engine.acao_comum import _fold
from app.engine.acao_fontes import _sanity_intent
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.narrador_unico import ler_resposta_unica, narracao_escolhida
from app.story import Character, initial_world

ATTRS = {"forca": 12, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 10, "essencia": 10}
QUITERIA = "Quitéria Alinhavo"

OBSERVAR = "tento observar em volta"
CONVERSAR = "converso com a Quitéria"
AFASTAR = "me afasto do boneco"
ATACAR = "ataco o boneco"
NAO_OFENSIVAS = [OBSERVAR, CONVERSAR, AFASTAR]

# O que a IA devolvia no relato: ataque de Força contra o Boneco, seja qual for o texto.
IA_ATACA = {"intencao": "atacar", "teste": {"tipo": "ataque", "atributo": "forca", "dificuldade": "medio",
                                            "alvo": prova.BONECO_NOME}}
GOLPE_OK = "Seu golpe acerta o Boneco de Aferição em cheio."
GOLPE_ERRA = "Seu golpe passa raspando no Boneco de Aferição."
UNICA_ATACA = json.dumps({**IA_ATACA, "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                          "narrativa": {"cena": "", "sucesso": GOLPE_OK, "falha": GOLPE_ERRA},
                          "estado": {"beat": "Atacou o boneco."}}, ensure_ascii=False)


def _heroi():
    sheet = ensure_level_one_marks(blank_sheet("espadachim", ATTRS))
    return Character("c", "u", "Brisa", "Vale", "espadachim", "", dict(ATTRS), sheet)


def _luta_com_o_boneco():
    """A Prova na etapa do combate (Centro do salão), com o Boneco ativo e a Quitéria no salão."""
    heroi = _heroi()
    world = prova.preparar(initial_world(heroi, prova.PROVA), heroi.sheet)
    world["prova"]["etapa"] = "combate"
    world["local"] = prova.LOCAL_DA_ETAPA["combate"]
    world["zona"] = "corpo"
    world["npcs"] = [{"nome": QUITERIA, "local": world["local"]}]
    world["inimigos"][0].update({"ativo": True, "zona": "corpo", "local": world["local"]})
    return heroi, world


def _turno(acao, intent, seed="c213"):
    heroi, world = _luta_com_o_boneco()
    vida_antes = world["inimigos"][0]["vida"]
    res = resolve_action(character=heroi, world=world, action=acao, intent=intent, seed=seed,
                         mode="missao", profile="normal", abertura=False, now=0)
    boneco = next(e for e in res["mundo"]["inimigos"] if e.get("id") == prova.BONECO_ID)
    return res, vida_antes, boneco["vida"]


# --------------------------------------------------------------------------- a intenção que vale é a declarada
@pytest.mark.parametrize("acao, tipo, pericia", [
    (OBSERVAR, "pericia", "percepcao"),
    (CONVERSAR, "pericia", "persuasao"),
    (AFASTAR, "nenhum", ""),
    (ATACAR, "ataque", ""),
])
def test_ataque_da_ia_sem_pedido_vira_a_acao_declarada(acao, tipo, pericia):
    checado = _sanity_intent(parse_intent(json.dumps(IA_ATACA)), _fold(acao), _heroi().sheet)
    assert checado["tipo"] == tipo, checado
    if tipo != "ataque":
        assert checado["atributo"] != "forca", "o atributo do golpe não vale para outra ação"
        assert checado.get("pericia", "") == pericia


# --------------------------------------------------------------------------- o motor na luta com o Boneco
@pytest.mark.parametrize("seed", ["c213-a", "c213-b", "c213-c"])
@pytest.mark.parametrize("acao", NAO_OFENSIVAS)
def test_acao_nao_ofensiva_nao_rola_ataque_nem_fere_o_boneco(acao, seed):
    res, antes, depois = _turno(acao, parse_intent(json.dumps(IA_ATACA)), seed)
    assert (res.get("rolagem") or {}).get("tipo") != "ataque", res["linhas"]
    assert depois == antes, res["linhas"]
    assert not any(str(linha).startswith("⚔️") for linha in res["linhas"]), res["linhas"]
    assert not any("Força:" in str(linha) for linha in res["linhas"]), res["linhas"]


def test_cada_acao_resolve_o_que_declara():
    observar, _, _ = _turno(OBSERVAR, parse_intent(json.dumps(IA_ATACA)))
    assert observar["rolagem"]["tipo"] == "teste" and observar["rolagem"]["rotulo"] == "Percepção"
    conversar, _, _ = _turno(CONVERSAR, parse_intent(json.dumps(IA_ATACA)))
    assert conversar["rolagem"]["tipo"] == "teste" and conversar["rolagem"]["rotulo"] == "Persuasão"
    afastar, _, _ = _turno(AFASTAR, parse_intent(json.dumps(IA_ATACA)))
    assert afastar.get("rolagem") is None
    assert afastar["mundo"]["zona"] == "longe" and any("Zona: corpo → longe" in str(l) for l in afastar["linhas"])


@pytest.mark.parametrize("seed", ["c213-a", "c213-b", "c213-c"])
def test_atacar_o_boneco_continua_atacando(seed):
    res, antes, depois = _turno(ATACAR, parse_intent(json.dumps(IA_ATACA)), seed)
    assert res["rolagem"]["tipo"] == "ataque"
    assert any(str(linha).startswith("⚔️ Ataque") for linha in res["linhas"])
    assert depois == max(0, antes - int(res["rolagem"].get("dano") or 0))


# --------------------------------------------------------------------------- a narração pronta da chamada única
def test_narracao_do_golpe_nao_vale_quando_o_motor_rolou_outra_coisa():
    unica = ler_resposta_unica(UNICA_ATACA)
    vivo = {"vida": 9}
    for resultado in ("sucesso", "falha"):
        teste = {"rolagem": {"tipo": "teste", "rotulo": "Percepção", "resultado": resultado}, "mundo": vivo}
        assert narracao_escolhida(unica, {"tipo": "ataque"}, teste) is None
    golpe = narracao_escolhida(unica, {"tipo": "ataque"}, {"rolagem": {"tipo": "ataque", "resultado": "sucesso"},
                                                          "mundo": vivo})
    assert golpe.narrative == GOLPE_OK


# --------------------------------------------------------------------------- de ponta a ponta, como o Erick jogou
class _IaQueAtaca(FakeGateway):
    """Chamada única: rotula toda ação como ataque ao Boneco e já escreve a narração do golpe."""

    def __init__(self):
        super().__init__()
        self.atacar = False

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        self.calls.append((route, messages))
        if expect == "json":
            if self.atacar:
                yield Piece(text=UNICA_ATACA, model="fake")
                return
            teste = {"tipo": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma"}
            yield Piece(text=json.dumps({"intencao": "agir", "teste": teste, "riscos": {"falha": "nenhum"},
                                         "narrativa": {"cena": "O salão ecoa.", "sucesso": "", "falha": ""},
                                         "estado": {"beat": "O salão ecoa."}}, ensure_ascii=False), model="fake")
            return
        yield Piece(text='<narrativa>\nO salão ecoa.\n</narrativa>\n<estado>\n{"beat":"O salão ecoa."}\n</estado>',
                    model="fake")


@pytest.fixture
def dados_no_minimo(monkeypatch):
    """Todo d20 sai 1: o Boneco erra sempre e a luta não termina com o herói no chão no meio do teste."""
    original = rng._Gerador.randint

    def minimo(self, a, b):
        original(self, a, b)
        registro = rng._REGISTRO.get()
        if registro and a == 1:
            registro[-1]["valor"] = 1
        return a

    monkeypatch.setattr(rng._Gerador, "randint", minimo)


@pytest.mark.asyncio
async def test_prova_pela_api_so_narra_golpe_quando_o_jogador_ataca(tmp_path, monkeypatch, dados_no_minimo):
    monkeypatch.setattr(prova, "RODADAS_BONECO", 10)  # a luta segue nas 4 ações
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    ia = _IaQueAtaca()
    app.state.narrator.gateway = app.state.gateway = ia
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    try:
        token = (await client.post("/api/cadastro", json={"usuario": "erick_c213", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Brisa Tecelã", "origem": "Vale", "arquetipo": "Errante", "conceito": "aprendiz de espadachim",
                 "atributos": {n: 6 for n in ATTRS}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        store = app.state.store
        heroi = store.get_character(store.user_by_username("erick_c213").id, pid)
        heroi.sheet = guilda.registrar_feitos(heroi.sheet, [{"tipo": "missao", "id": "farol-de-vespera", "rank": "E"}],
                                              agora=1)
        store.update_character_sheet(heroi)
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": prova.PROVA_ID})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(texto):
            r = await client.post(url, headers=h, json={"texto": texto})
            assert r.status_code == 200, r.text
            return r.json()

        await client.post(url, headers=h, json={"abertura": True})
        await agir("Cumprimento Quitéria e olho o quadro de contratos.")
        await agir("Faço a tentativa com cuidado.")
        ia.atacar = True
        for acao in NAO_OFENSIVAS:
            r = await agir(acao)
            assert r["mundo"]["prova"]["etapa"] == "combate"
            boneco = next(e for e in r["mundo"]["inimigos"] if e.get("id") == prova.BONECO_ID)
            assert boneco["vida"] == boneco["vidaMax"], acao
            narrativa = r.get("narrativa") or ""
            assert GOLPE_OK not in narrativa and GOLPE_ERRA not in narrativa, (acao, narrativa)
            assert "⚔️ Ataque" not in narrativa, (acao, narrativa)
        r = await agir(ATACAR)
        assert "⚔️ Ataque" in (r.get("narrativa") or "")
        assert GOLPE_ERRA in (r.get("narrativa") or "")  # d20 = 1: o golpe erra, e a narração do golpe vale
    finally:
        await client.aclose()
        app.state.store.close()
