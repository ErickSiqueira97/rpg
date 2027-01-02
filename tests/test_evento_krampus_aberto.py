"""Mesa de evento aberta para todos os ranks ENQUANTO o evento está no ar (decisão do Erick, 22/12/2026).

O defeito: a mesa do Krampus ("Os Sinos da Noite Longa", rank mínimo A) aparecia "Bloqueada" para a
comunidade que votou nela — a conferência de produção abriu porque a conta era ADM (atalho do
`guilda.acesso`), e o playtest da frente só usou heróis rank A. E o evento nem citava a mesa: a chamada
(`eventos.chamada`) só carregava a PRIMEIRA missão do registro, então o sino/portal só levava à missão
do cervo.

A correção provada aqui:
- durante a janela do evento, herói de qualquer rank (e até sem rank) abre E entra na mesa — anfitrião
  e convidado passam pelo mesmo porteiro (`grupo._personagem` → `guilda.acesso(evento_no_ar=...)`);
- fora da janela, a trava de rank A volta inteira (cartão "Bloqueada" com as faltas e 409 ao abrir);
- a chamada do evento carrega TODAS as missões (`missoes`), para o sino mostrar a mesa também.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx
import pytest

from app import eventos, guilda
from app.config import Settings
from app.factory import create_app
from app.grupo_krampus import ID
from tests import test_grupo_c5 as c5

BRT = timezone(timedelta(hours=-3))
JANELA = "grimdale-natal@2026-12-22..2027-01-06"  # a janela acesa pelo Erick em 22/12 (override da env)
SESSAO = "2026-12-23"  # o dia da sessão dos jogadores


def _ts(dia: str, hora: str = "20:00") -> int:
    return int(datetime.fromisoformat(f"{dia}T{hora}").replace(tzinfo=BRT).timestamp())


class Relogio:
    def __init__(self, t: int):
        self.t = t

    def __call__(self) -> int:
        return self.t


def _settings(tmp_path, nome: str, env: str = JANELA) -> Settings:
    return Settings(database_path=str(tmp_path / f"{nome}.sqlite"), fake=True, moderation="off", eventos=env)


async def _jogador(client, app, nome: str, *, rank: str | None, nivel: int) -> dict:
    token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    ch = (await client.post("/api/personagens", headers=headers, json={**c5.SHEET, "nome": nome.title()})).json()
    uid = app.state.store.user_by_token(token).id
    ficha = app.state.store.get_character(uid, ch["id"])
    guilda_bloco = {"rank": rank} if rank else {}
    ficha.sheet = {**(ficha.sheet or {}), "nivel": nivel, "guilda": guilda_bloco}
    app.state.store.update_character_sheet(ficha)
    return {"h": headers, "c": ch["id"], "uid": uid}


async def _abrir_app(tmp_path, nome: str, dia: str, env: str = JANELA):
    app = create_app(_settings(tmp_path, nome, env), now=Relogio(_ts(dia)))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    return app, client


# ------------------------------------------------------------------ unidade


def test_unidade_evento_no_ar_e_a_chave_da_trava():
    cfg = Settings(eventos=JANELA)
    assert eventos.missao_de_evento_no_ar(cfg, _ts(SESSAO), ID)
    assert eventos.missao_de_evento_no_ar(cfg, _ts("2026-12-22", "00:01"), ID)
    assert not eventos.missao_de_evento_no_ar(cfg, _ts("2026-12-21"), ID)       # véspera: ainda não
    assert not eventos.missao_de_evento_no_ar(cfg, _ts("2027-01-07"), ID)       # depois do fim: já era
    assert not eventos.missao_de_evento_no_ar(Settings(eventos=""), _ts(SESSAO), ID)  # desligado na env
    assert not eventos.missao_de_evento_no_ar(cfg, _ts(SESSAO), "grupo-cacada-cervo")  # outra mesa: não

    ficha_baixa = {"nivel": 3, "guilda": {"rank": "E"}}
    travado = guilda.acesso(ficha_baixa, "A", alvo="campanha", roteiro_id=ID)
    assert not travado["liberada"] and "chegar ao rank A" in travado["faltam"]
    aberto = guilda.acesso(ficha_baixa, "A", alvo="campanha", roteiro_id=ID, evento_no_ar=True)
    assert aberto["liberada"] and aberto["faltam"] == []


def test_chamada_do_evento_carrega_as_duas_missoes():
    cfg = Settings(eventos=JANELA)
    chamada = eventos.lista_do_topo(cfg, _ts(SESSAO))[0]
    assert [m["id"] for m in chamada["missoes"]] == ["longa-geada-de-vau-das-candeias", ID]
    assert chamada["missoes"][1]["titulo"] == "Os Sinos da Noite Longa"
    assert chamada["missaoId"] == "longa-geada-de-vau-das-candeias"  # a entrada principal não muda


# ------------------------------------------------------------------ API: dentro da janela


@pytest.mark.asyncio
async def test_sessao_de_ranks_mistos_monta_a_sala_durante_o_evento(tmp_path):
    app, client = await _abrir_app(tmp_path, "sessao", SESSAO)
    async with client:
        # O anfitrião é um herói de rank E, nível 3 — o caso do print do Erick, sem ser ADM.
        anfitriao = await _jogador(client, app, "anfitriao", rank="E", nivel=3)
        # O cartão dele: sem "Bloqueada" durante o evento.
        aventuras = (await client.get(f"/api/aventuras?personagemId={anfitriao['c']}", headers=anfitriao["h"])).json()
        cartao = next(c for c in aventuras["campanhas"] if c["id"] == ID)
        assert cartao["liberada"] is True and cartao["faltam"] == []
        assert cartao["eventoNoAr"] is True
        # O sino carrega a mesa: o evento do topo lista as duas missões.
        topo = (await client.get(f"/api/topo?personagemId={anfitriao['c']}", headers=anfitriao["h"])).json()
        assert [m["id"] for m in topo["eventos"][0]["missoes"]] == ["longa-geada-de-vau-das-candeias", ID]

        sala = await client.post("/api/grupos", headers=anfitriao["h"], json={
            "historiaId": ID, "personagemId": anfitriao["c"], "convidados": []})
        assert sala.status_code == 200, sala.text
        gid = sala.json()["id"]
        # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados; o link é de quem está pronto
        # (parte 2), então vem na resposta do aceite.
        aceite = await client.post(f"/api/grupos/{gid}/aceitar", headers=anfitriao["h"], json={"personagemId": anfitriao["c"]})
        assert aceite.status_code == 200
        link = aceite.json()["link"]

        # Sete convidados de ranks mistos — inclusive rank B (o caso do Tizatto) e um herói sem rank.
        for nome, rank, nivel in (("bia", "E", 2), ("caio", "D", 5), ("duda", "C", 8), ("edu", "B", 10),
                                  ("fabi", "B", 12), ("gil", "A", 16), ("hana", None, 1)):
            convidado = await _jogador(client, app, nome, rank=rank, nivel=nivel)
            entrou = await client.post("/api/salas/entrar", headers=convidado["h"], json={"token": link})
            assert entrou.status_code == 200, (nome, entrou.text)
            assert entrou.json()["meuEstado"] == "aceito"

        vista = (await client.get(f"/api/grupos/{gid}", headers=anfitriao["h"])).json()
        assert [j["estado"] for j in vista["jogadores"]] == ["aceito"] * 8
        inicio = await client.post(f"/api/grupos/{gid}/iniciar", headers=anfitriao["h"])
        assert inicio.status_code == 200, inicio.text
        assert inicio.json()["estado"] == "ativo" and len(inicio.json()["jogadores"]) == 8
    app.state.store.close()


# ------------------------------------------------------------------ API: fora da janela


@pytest.mark.asyncio
async def test_fora_da_janela_a_trava_de_rank_volta(tmp_path):
    for nome, dia in (("vespera", "2026-12-21"), ("depois", "2027-01-07")):
        app, client = await _abrir_app(tmp_path, nome, dia)
        async with client:
            heroi = await _jogador(client, app, "baixo" + nome, rank="E", nivel=3)
            aventuras = (await client.get(f"/api/aventuras?personagemId={heroi['c']}", headers=heroi["h"])).json()
            cartao = next(c for c in aventuras["campanhas"] if c["id"] == ID)
            assert cartao["liberada"] is False and "chegar ao rank A" in cartao["faltam"], (nome, cartao)
            sala = await client.post("/api/grupos", headers=heroi["h"], json={
                "historiaId": ID, "personagemId": heroi["c"], "convidados": []})
            assert sala.status_code == 409 and "rank" in sala.text.lower(), (nome, sala.text)
            # E quem TEM o rank segue entrando fora do evento: a trava é a de sempre, não um fechamento.
            dono = await _jogador(client, app, "alto" + nome, rank="A", nivel=16)
            sala_a = await client.post("/api/grupos", headers=dono["h"], json={
                "historiaId": ID, "personagemId": dono["c"], "convidados": []})
            assert sala_a.status_code == 200, (nome, sala_a.text)
        app.state.store.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("rank", [None, *guilda.RANKS])
@pytest.mark.parametrize("no_ar", [False, True])
async def test_matriz_evento_catalogo_solo_e_mesa(tmp_path, monkeypatch, rank, no_ar):
    # A Geada só aceita solo. Incluímos uma missão de rank A que também abre mesa.
    roteiro = "contrato-fenda-rubra"
    natal = eventos.registro()["grimdale-natal"]
    monkeypatch.setitem(natal, "missoes", [*natal["missoes"], roteiro])
    app, client = await _abrir_app(tmp_path, "matriz", SESSAO if no_ar else "2027-01-07")
    livre = no_ar or rank in ("A", "S")
    async with client:
        for modo in ("solo", "mesa"):
            jogador = await _jogador(client, app, modo, rank=rank, nivel=3)
            pid, h = jogador["c"], jogador["h"]
            dados = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()
            cartao = next(m for m in dados["missoes"] if m["id"] == roteiro)
            assert cartao["liberada"] is livre
            assert bool(cartao.get("eventoNoAr")) is no_ar
            if modo == "solo":
                r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": roteiro})
            else:
                r = await client.post("/api/grupos", headers=h, json={
                    "personagemId": pid, "historiaId": roteiro, "convidados": []})
            assert r.status_code == (200 if livre else 409), r.text[:200]
            if not livre:
                assert r.json()["codigo"] == "rank_insuficiente"


@pytest.mark.asyncio
async def test_geada_antes_da_prova_com_pintura_do_cervo_no_cartao_liberado(tmp_path):
    app, client = await _abrir_app(tmp_path, "geada", SESSAO)
    async with client:
        heroi = await _jogador(client, app, "novato", rank=None, nivel=1)
        pid, h = heroi["c"], heroi["h"]
        dados = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()
        roteiro = "longa-geada-de-vau-das-candeias"
        geada = next(m for m in dados["missoes"] if m["id"] == roteiro)
        assert geada["eventoNoAr"] and geada["liberada"] and geada["banner"]["imagem"].endswith(roteiro + ".webp")
        assert not any(m.get("eventoNoAr") for m in dados["missoes"] if m["id"] != roteiro)
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": roteiro})
        assert r.status_code == 200, r.text[:200]
