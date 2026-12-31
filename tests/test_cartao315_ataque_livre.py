"""Cartão 315 (D3, playtest geral do Quati, 29/12): ataque declarado em ação livre virava só narração.

O servidor só aceitava como golpe a 1ª pessoa de poucos verbos ("ataco", "golpeio", "corto"). "Brisa ataca o Boneco
com a espada em punho", "golpeia", "dou uma espadada", "invisto contra", "cravo a espada", "bato com a espada" eram
rebaixados a teste mesmo com o árbitro dizendo ataque; e com o árbitro dizendo perícia (Atletismo) ou nada, nem o
golpe na 1ª pessoa com o inimigo nomeado chegava ao motor. Quem declara o golpe contra o inimigo da luta tem o golpe
rolado pelo motor (rolagem, dano, PV).
"""

import json

import httpx
import pytest

from app import guilda
from app.config import Settings
from app.engine import prova, rng
from app.engine.resolve import parse_intent
from app.factory import create_app
from app.llm import Piece
from tests.test_cartao213_acao_livre_boneco import ATTRS, IA_ATACA, _IaQueAtaca, _turno

# A frase da classe do D3: o golpe no inimigo nomeado, com a arma em punho, dito em 3ª pessoa.
ORIGINAL = "Brisa ataca o Boneco com a espada em punho"
NOMEADAS = [
    ORIGINAL, "Ataco o Boneco com a espada em punho", "golpeio o boneco com a espada", "golpeia o boneco",
    "ataquei o boneco", "atacamos o boneco", "dou uma espadada no boneco", "invisto contra o boneco com a espada",
    "cravo a espada no boneco", "bato no boneco com a espada", "golpeando o boneco com minha espada",
    "parto pra cima do boneco com a espada", "estoco o boneco", "brando a espada contra o boneco", "esmurro o boneco",
    "tento acertar o boneco", "chuto o boneco", "arremesso a adaga no boneco", "perfuro o boneco com a adaga",
    "esmago o boneco com a maça", "desço o machado no boneco", "uso minha espada contra o boneco",
    "meto a espada no boneco", "enfio a espada no boneco", "acerto um chute no boneco", "dou um soco no boneco",
    "racho o boneco com o machado", "talho o boneco",
]
# O árbitro (IA) pode rotular o golpe de qualquer jeito: o texto declarado manda.
NENHUM = {"intencao": "agir", "teste": {"tipo": "nenhum"}}
ATLETISMO = {"intencao": "teste", "teste": {"tipo": "pericia", "pericia": "atletismo", "atributo": "forca",
                                            "dificuldade": "medio"}}
ROTULOS = {"ataque": IA_ATACA, "nenhum": NENHUM, "atletismo": ATLETISMO}

# Não é golpe: segue no caminho dela, seja qual for o rótulo do árbitro que não ataca.
NAO_GOLPES = [
    "observo o golpe do boneco", "me esquivo do ataque do boneco", "não ataco o boneco, só observo",
    "pergunto à Quitéria como golpear o boneco", "examino a espada", "chuto a porta", "bato na porta",
    "corro para a porta", "guardo a espada", "atravesso o salão", "converso com a Quitéria sobre o boneco",
]


@pytest.mark.parametrize("rotulo", ROTULOS)
@pytest.mark.parametrize("acao", NOMEADAS)
def test_golpe_declarado_no_inimigo_e_rolado_pelo_motor(acao, rotulo):
    res, vida_antes, vida_depois = _turno(acao, parse_intent(json.dumps(ROTULOS[rotulo])))
    assert (res.get("rolagem") or {}).get("tipo") == "ataque", (acao, rotulo, res.get("linhas"))
    assert vida_depois < vida_antes, (acao, rotulo)  # a semente c213 acerta: o dano chega ao Boneco


def test_golpe_sem_nome_com_o_arbitro_dizendo_ataque_nao_e_rebaixado():
    """Sem o nome do inimigo, vale o rótulo do árbitro: ataque declarado ("acerto ele") não vira teste."""
    res, vida_antes, vida_depois = _turno("acerto ele com a espada", parse_intent(json.dumps(IA_ATACA)))
    assert (res.get("rolagem") or {}).get("tipo") == "ataque"
    assert vida_depois < vida_antes


@pytest.mark.parametrize("rotulo", ["nenhum", "atletismo"])
@pytest.mark.parametrize("acao", NAO_GOLPES)
def test_o_que_nao_e_golpe_nao_vira_ataque(acao, rotulo):
    res, vida_antes, vida_depois = _turno(acao, parse_intent(json.dumps(ROTULOS[rotulo])))
    assert (res.get("rolagem") or {}).get("tipo") != "ataque", (acao, rotulo, res.get("linhas"))
    assert vida_depois == vida_antes, (acao, rotulo)


# --------------------------------------------------------------------------- prova jogada, pela API
class _IaDeAtletismo(_IaQueAtaca):
    """Chamada única que rotula o golpe declarado como teste de Atletismo (o golpe só seria narrado)."""

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        if expect == "json" and self.atacar:
            self.calls.append((route, messages))
            corpo = {**ATLETISMO, "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                     "narrativa": {"cena": "", "sucesso": "Você salta pelo salão.", "falha": "Você tropeça."},
                     "estado": {"beat": "Saltou."}}
            yield Piece(text=json.dumps(corpo, ensure_ascii=False), model="fake")
            return
        async for peca in super().stream(route, messages, expect=expect, temperature=temperature):
            yield peca


@pytest.fixture
def dados_no_maximo(monkeypatch):
    """Todo d20 sai 20: o golpe acerta e o dano tem de mexer no PV do Boneco."""
    original = rng._Gerador.randint

    def maximo(self, a, b):
        original(self, a, b)
        registro = rng._REGISTRO.get()
        if registro and a == 1 and b == 20:
            registro[-1]["valor"] = 20
        return b if (a, b) == (1, 20) else original(self, a, b)

    monkeypatch.setattr(rng._Gerador, "randint", maximo)


@pytest.mark.asyncio
async def test_prova_pela_api_o_golpe_declarado_tira_pv_do_boneco(tmp_path, monkeypatch, dados_no_maximo):
    monkeypatch.setattr(prova, "RODADAS_BONECO", 10)
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    ia = _IaDeAtletismo()
    app.state.narrator.gateway = app.state.gateway = ia
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    try:
        token = (await client.post("/api/cadastro", json={"usuario": "quati_c315", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Brisa Tecelã", "origem": "Vale", "arquetipo": "Errante", "conceito": "aprendiz de espadachim",
                 "atributos": {n: 6 for n in ATTRS}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        store = app.state.store
        heroi = store.get_character(store.user_by_username("quati_c315").id, pid)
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
        r = await agir("Faço a tentativa com cuidado.")
        assert r["mundo"]["prova"]["etapa"] == "combate"
        boneco = next(e for e in r["mundo"]["inimigos"] if e.get("id") == prova.BONECO_ID)
        ia.atacar = True
        r = await agir(ORIGINAL)
        depois = next(e for e in r["mundo"]["inimigos"] if e.get("id") == prova.BONECO_ID)
        narrativa = r.get("narrativa") or ""
        assert "⚔️ Ataque" in narrativa, narrativa
        assert "Você salta pelo salão." not in narrativa  # a narração pronta do Atletismo não conta o golpe
        assert depois["vida"] < boneco["vida"], (boneco["vida"], depois["vida"])
    finally:
        await client.aclose()
        app.state.store.close()
