"""Cartão 158: o narrador perde o fio e trava os controles da missão por até um minuto.

O resto do cartão 158 que o 290 (PRs #634 e #636) deixou de fora: o "orçamento único da mesa". No solo, o turno
inteiro espera a IA dentro de um prazo só (NARRADOR_ORCAMENTO_SEGUNDOS, ~20 s). Na mesa em grupo, os árbitros
dividiam esse prazo e a narração da rodada ganhava OUTRO prazo inteiro, contado do zero. Com o provedor lento, o
árbitro gastava o prazo dele e, quando o narrador perdia o fio (a tentativa que escrevia cai e a próxima não
responde), a rodada ficava presa mais um prazo inteiro: ~40 s com "Aguarde a cena" no Agir, a pausa e os votos
recusados ("o mestre está narrando"), mais a espera da vaga.

Agora a rodada tem um prazo só, como o solo: a narração usa o que sobrou dele e, se não sobrou, a rodada fecha
com a narração de reserva do que o motor resolveu (como no solo com os dados rolados).
"""

import asyncio
import time
from types import SimpleNamespace

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.llm import LiteLLMGateway, build_spec

INTENCAO = '{"intencao": "ataque", "teste": {"tipo": "nenhum"}, "riscos": {"falha": "nenhum"}}'
SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
ORCAMENTO = 3.0
# A proporção dos tempos de produção (20 s de orçamento, 20 s de 1º texto, 6 s de reserva), em escala menor.
TEMPOS = dict(narrador_orcamento_segundos=ORCAMENTO, llm_first_token_live_seconds=ORCAMENTO, llm_call_seconds=6.0,
              llm_live_budget_seconds=6.3, narrador_reserva_segundos=0.9, llm_timeout=4.5, first_token_seconds=2.0,
              queue_wait_seconds=1.0, turn_budget_seconds=6.5)


def _chunk(texto, fim=None):
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=texto), finish_reason=fim)],
                           model="gemini/m", usage=None)


class ProvedorQuePerdeOFio:
    """Antes de ``ligar``: responde rápido (a abertura da mesa). Depois: o árbitro não responde (gasta o prazo dele) e
    o narrador começa a cena, cai no meio, e o próximo provedor da fila também não responde."""

    def __init__(self):
        self.ligado = False
        self.prosas = 0

    async def __call__(self, **kw):
        json = "response_format" in kw
        if not self.ligado:
            texto = INTENCAO if json else "<narrativa>\nO grupo chega ao cais ao cair da noite.\n</narrativa>"

            async def rapido():
                yield _chunk(texto)
                yield _chunk("", "stop")
            return rapido()
        if json:
            await asyncio.sleep(1000)
        self.prosas += 1
        if self.prosas == 1:
            async def cai_no_meio():
                yield _chunk("<narrativa>\nAs tábuas do cais rangem e ")
                await asyncio.sleep(0.05)
                raise ConnectionError("o provedor caiu no meio da cena")
            return cai_no_meio()
        await asyncio.sleep(1000)


@pytest.fixture
async def mesa(tmp_path):
    provedor = ProvedorQuePerdeOFio()
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                        gemini_api_key="AIzaCHAVESECRETA123456", groq_api_key="gsk_" + "x" * 24, **TEMPOS)

    async def sem_pausa(_segundos):
        return None

    app = create_app(settings, gateway=LiteLLMGateway(build_spec(settings), settings, complete=provedor,
                                                      pause=sem_pausa))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")
    p = {}
    for nome in ("ana", "bia"):
        token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
        p[nome] = {"h": h, "c": ficha["id"]}
    gid = (await client.post("/api/grupos", headers=p["ana"]["h"], json={
        "historiaId": "grupo-corvo-marinho", "personagemId": p["ana"]["c"], "convidados": ["bia"]})).json()["id"]
    for nome in p:
        await client.post(f"/api/grupos/{gid}/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
    assert (await client.post(f"/api/grupos/{gid}/iniciar", headers=p["ana"]["h"])).status_code == 200
    provedor.ligado = True
    pronto = await client.post(f"/api/grupos/{gid}/acao", headers=p["ana"]["h"],
                               json={"texto": "Ataco o bandido com a espada.", "pronto": True})
    assert pronto.status_code == 200, pronto.text
    try:
        yield app, client, p, gid
    finally:
        await client.aclose()
        app.state.store.close()


def _espiar_prazos(app):
    """Os prazos que a mesa passa a cada chamada de IA da rodada: (o que espera, prazo)."""
    narrador = app.state.grupos.narrator
    original = narrador._gather
    prazos = []

    async def espiar(rota, mensagens, *, expect, prazo=None, **kw):
        prazos.append((expect, prazo))
        return await original(rota, mensagens, expect=expect, prazo=prazo, **kw)

    narrador._gather = espiar
    return prazos


def _cenas(resposta):
    estado = resposta if isinstance(resposta, dict) else resposta.json()
    return [m for m in estado["mensagens"] if m["papel"] == "narrador"]


@pytest.mark.asyncio
async def test_a_narracao_da_rodada_nao_ganha_um_prazo_novo_depois_dos_arbitros(mesa):
    app, client, p, gid = mesa
    prazos = _espiar_prazos(app)
    r = await client.post(f"/api/grupos/{gid}/acao", headers=p["bia"]["h"],
                          json={"texto": "Ataco o bandido com a adaga.", "pronto": True})
    assert r.status_code == 200, r.text
    arbitros = [prazo for expect, prazo in prazos if expect == "json"]
    narracao = [prazo for expect, prazo in prazos if expect == "prose"]
    assert arbitros and narracao, prazos
    # Um prazo só para a rodada: a narração termina no mesmo instante que os árbitros (antes: um prazo inteiro depois).
    assert narracao[0] <= max(arbitros) + 1e-6


@pytest.mark.asyncio
async def test_narrador_que_perde_o_fio_nao_prende_a_mesa_alem_do_orcamento(mesa):
    app, client, p, gid = mesa
    cenas = _cenas(await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"]))
    inicio = time.monotonic()
    r = await client.post(f"/api/grupos/{gid}/acao", headers=p["bia"]["h"],
                          json={"texto": "Ataco o bandido com a adaga.", "pronto": True})
    gasto = time.monotonic() - inicio
    assert r.status_code == 200, r.text
    # Antes: o árbitro gastava ~o orçamento e a narração ganhava outro inteiro (~2× ORCAMENTO com o Agir travado).
    assert gasto < ORCAMENTO + 0.6, f"a mesa ficou {gasto:.1f} s narrando, com orçamento de {ORCAMENTO:.0f} s"
    estado = (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()
    assert estado["narrando"] is False
    # A rodada fechou (a narração de reserva com o que o motor resolveu), não caiu em "tente de novo".
    assert len(_cenas(estado)) == len(cenas) + 1
    assert estado["minhaAcao"]["pronto"] is False  # rodada nova, o Agir livre
