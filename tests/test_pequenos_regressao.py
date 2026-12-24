"""Itens pequenos da regressão de 02/12: plano teste no limite, "Reação: Reação:", favicon e mesas de campanha."""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo import MAX_MESAS_ABERTAS
from app.plans import character_limit_message
from app.techniques import TECNICAS, publica

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
SLOTS = {"limite": 1, "assinatura": 3, "teto": 5, "assinante": False}


def test_limite_diz_plano_teste_para_quem_esta_no_teste():
    assert character_limit_message({**SLOTS, "plano": "trial"}).startswith("O plano teste tem 1 personagem ativo")
    assert character_limit_message({**SLOTS, "plano": "free"}).startswith("O plano grátis tem 1 personagem ativo")


def test_efeito_da_tecnica_nao_repete_o_modo():
    escudo = publica(TECNICAS["magia_barreira"])
    assert escudo["modoNome"] == "Reação"
    assert escudo["efeito"].startswith("+5 na defesa")
    for tecnica in TECNICAS.values():
        dados = publica(tecnica)
        assert not dados["efeito"].startswith(dados["modoNome"] + ":"), tecnica["id"]


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


@pytest.fixture
async def site(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        players = {}
        for name in ("rizzo", "sasa"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            headers = {"Authorization": f"Bearer {token}"}
            character = (await client.post("/api/personagens", headers=headers, json={**SHEET, "nome": name.title()})).json()
            players[name] = {"h": headers, "c": character["id"]}
        yield client, players
    app.state.store.close()


@pytest.mark.asyncio
async def test_favicon_responde_com_arte_do_jogo(site):
    client, _ = site
    r = await client.get("/favicon.ico")
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/svg+xml")
    assert "<svg" in r.text
    # Desde a PWA (passo 1 do app Android), o ícone da página é o d20 oficial, o mesmo do manifesto e da Play Store;
    # o kit da TWA pede para trocar o favicon antigo em vez de deixar dois. O /favicon.ico segue com a moeda de runa.
    pagina = (await client.get("/")).text
    assert '<link rel="icon" type="image/png" sizes="192x192" href="/icons/icon-192.png">' in pagina
    assert "moeda-runa.svg" not in pagina


async def _criar(client, p, convidados):
    return await client.post("/api/grupos", headers=p["rizzo"]["h"],
                             json={"historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"], "convidados": convidados})


@pytest.mark.asyncio
async def test_sala_abre_sem_convidado_e_ignora_convite_a_si_mesmo(site):
    # Antes a mesa exigia um convidado. Com o saguão (lobby-amigos), a sala abre vazia e o anfitrião
    # chama amigos com 1 clique ou manda o código; convidar a si mesmo continua não contando.
    client, p = site
    for vazio in ([], ["  "], ["rizzo"]):
        r = await _criar(client, p, vazio)
        assert r.status_code == 200 and [j["usuario"] for j in r.json()["jogadores"]] == ["rizzo"]
        await client.post(f"/api/grupos/{r.json()['id']}/sair", headers=p["rizzo"]["h"])


@pytest.mark.asyncio
async def test_limite_de_mesas_abertas(site):
    client, p = site
    ids = []
    for _ in range(MAX_MESAS_ABERTAS):
        r = await _criar(client, p, ["sasa"])
        assert r.status_code == 200, r.text
        ids.append(r.json()["id"])
    cheia = await _criar(client, p, ["sasa"])
    assert cheia.status_code == 409 and "esperando jogadores" in cheia.json()["mensagem"]
    # Fechar uma mesa libera a vaga.
    assert (await client.post(f"/api/grupos/{ids[0]}/sair", headers=p["rizzo"]["h"])).status_code == 200
    assert (await _criar(client, p, ["sasa"])).status_code == 200


@pytest.mark.asyncio
async def test_convite_nao_revela_se_a_conta_existe(site):
    client, p = site
    r = await _criar(client, p, ["fantasma"])
    assert r.status_code == 400
    texto = r.json()["mensagem"]
    assert texto == "Não deu para convidar fantasma. Confira o nome exato do jogador."
    assert "achei" not in texto and "encontrado" not in texto
    gid = (await _criar(client, p, ["sasa"])).json()["id"]
    r = await client.post(f"/api/grupos/{gid}/convidar", headers=p["rizzo"]["h"], json={"usuario": "fantasma"})
    assert r.status_code == 400 and r.json()["mensagem"] == texto
