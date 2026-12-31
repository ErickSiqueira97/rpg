"""Cartão 374: o narrador do Discord ficou mudo na chamada do evento do Krampus (bot-discord/).

Diagnóstico em docs/fases/fase-cartao374-discord-voz.md. O lado do jogo já entregava a narração da mesa (a mesa do
Krampus jogada pela API, aqui embaixo). Os jeitos de o bot ficar mudo eram do bot. Este arquivo cobre os que
dá para provar sem o Discord:
- voz do servidor baixando (``503 voz_baixando``, o Kokoro frio depois de um deploy) não pula a frase em ~11 s:
  ela espera o download;
- o canal da call é o de quem chamou (inclusive Palco), com o canal do .env como reserva;
- a voz caída não joga áudio fora: espera a reconexão e, se não volta, reconecta.
"""

import sys
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest

from app import voz_servidor
from app.config import Settings
from app.factory import create_app
from app.grupo_krampus import ID as KRAMPUS
from app.voz_servidor import Vozes, VozErro
from tests import test_grupo_c5 as c5
from tests.test_bot_discord import CHAVE, SEGREDO, _app, _cliente
from tests.test_bot_narracao import NARRADO, JogoPeloApp, _anfitriao_mutado, _sem_espera, _tocado

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bot-discord"))
from chamada import escolher_canal, garantir_na_call  # noqa: E402
from narracao import BAIXANDO_MAX, TENTATIVAS, Narracao  # noqa: E402

sys.path.pop(0)


@pytest.fixture(autouse=True)
def _motor_falso(monkeypatch):
    """O motor de voz falso de tests/test_bot_discord.py: nenhuma síntese de verdade, nenhuma rede."""
    async def edge_falso(self, texto, voz, velocidade, tom):
        return b"ID3" + texto.encode(), "audio/mpeg"

    monkeypatch.setattr(Vozes, "_edge", edge_falso)
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)


# --------------------------------------------------------------------------- o lado do jogo, na mesa do Krampus


@pytest.mark.asyncio
async def test_mesa_do_krampus_jogada_chega_ao_bot_pelo_codigo_e_pelo_id(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              bot_segredo=SEGREDO), now=c5.Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for nome in ("ana", "bia"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ch = (await client.post("/api/personagens", headers=h, json={**c5.SHEET, "nome": nome.title()})).json()
            ficha = app.state.store.get_character(app.state.store.user_by_token(token).id, ch["id"])
            ficha.sheet = {**(ficha.sheet or {}), "nivel": 15, "guilda": {"rank": "A"}}
            app.state.store.update_character_sheet(ficha)
            p[nome] = {"h": h, "c": ch["id"]}
        sala = (await client.post("/api/grupos", headers=p["ana"]["h"], json={
            "historiaId": KRAMPUS, "personagemId": p["ana"]["c"], "convidados": ["bia"]})).json()
        gid = sala["id"]
        codigo = (await client.post(f"/api/grupos/{gid}/aceitar", headers=p["ana"]["h"],
                                    json={"personagemId": p["ana"]["c"]})).json()["link"]
        await client.post(f"/api/grupos/{gid}/aceitar", headers=p["bia"]["h"], json={"personagemId": p["bia"]["c"]})
        assert (await client.post(f"/api/grupos/{gid}/iniciar", headers=p["ana"]["h"])).status_code == 200
        # O código colado no saguão vale com a partida rolando, e o bot passa a seguir pelo id.
        pelo_codigo = await client.get(f"/api/bot/mesas/{codigo}/narracao", params={"desde": 0}, headers=CHAVE)
        assert pelo_codigo.status_code == 200 and pelo_codigo.json()["mesa"] == gid
        abertura = pelo_codigo.json()["mensagens"]
        assert len(abertura) == 1 and abertura[0]["texto"].strip()
        await c5._rodada(client, p, gid, ["ana", "bia"])
        depois = (await client.get(f"/api/bot/mesas/{gid}/narracao", params={"desde": abertura[0]["id"]},
                                   headers=CHAVE)).json()["mensagens"]
        assert len(depois) == 1 and depois[0]["texto"].strip()
    app.state.store.close()


# --------------------------------------------------------------------------- a voz do servidor baixando


def _baixando_nas_primeiras(monkeypatch, vezes: int) -> list[int]:
    """O modelo da voz baixando no servidor nas ``vezes`` primeiras sínteses (o Kokoro frio depois de um deploy)."""
    chamadas = [0]

    def garantir(self, motor, voz):
        chamadas[0] += 1
        if chamadas[0] <= vezes:
            raise VozErro(503, "voz_baixando", "A voz está sendo baixada no servidor (uma vez só).")

    monkeypatch.setattr(Vozes, "garantir_modelo", garantir)
    return chamadas


@pytest.mark.asyncio
async def test_voz_baixando_espera_o_download_em_vez_de_pular_a_frase(tmp_path, monkeypatch):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _anfitriao_mutado(app, client)
        esperas: list[float] = []

        async def esperar(segundos):
            esperas.append(segundos)

        narracao = Narracao(JogoPeloApp(client), tmp_path / "audio", esperar=esperar)
        narracao.mesa_id, narracao.narrando = "mesa-bot", True
        # Antes, 3 tentativas em ~11 s e a frase sumia: aqui o download leva 6 consultas (mais de 1 min).
        _baixando_nas_primeiras(monkeypatch, 6)
        assert await narracao.uma_passada() == 2
        assert _tocado(narracao) == NARRADO
        assert sum(esperas) >= 60
    app.state.store.close()


@pytest.mark.asyncio
async def test_voz_que_nunca_termina_de_baixar_desiste_com_teto(tmp_path, monkeypatch):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _anfitriao_mutado(app, client)
        narracao = Narracao(JogoPeloApp(client), tmp_path / "audio", esperar=_sem_espera)
        narracao.mesa_id, narracao.narrando = "mesa-bot", True
        chamadas = _baixando_nas_primeiras(monkeypatch, 10_000)
        assert await narracao.uma_passada() == 0
        assert _tocado(narracao) == [] and chamadas[0] <= 2 * (BAIXANDO_MAX + TENTATIVAS)
    app.state.store.close()


@pytest.mark.asyncio
async def test_calar_durante_o_download_para_de_esperar(tmp_path, monkeypatch):
    app = _app(tmp_path)
    async with await _cliente(app) as client:
        await _anfitriao_mutado(app, client)
        narracao = Narracao(JogoPeloApp(client), tmp_path / "audio")

        async def esperar_e_calar(_segundos):
            narracao.narrando = False  # o !calar chegou enquanto a voz baixava

        narracao.esperar = esperar_e_calar
        narracao.mesa_id, narracao.narrando = "mesa-bot", True
        _baixando_nas_primeiras(monkeypatch, 10_000)
        assert await narracao.uma_passada() == 0 and _tocado(narracao) == []
    app.state.store.close()


# --------------------------------------------------------------------------- o canal da call


@dataclass(frozen=True)
class Canal:
    id: int
    nome: str
    palco: bool = False


def test_canal_de_quem_chamou_vence_o_do_env():
    jogos, evento = Canal(1, "Jogos"), Canal(2, "Evento do Krampus")
    assert escolher_canal(evento, jogos) == (evento, True)
    assert escolher_canal(Canal(3, "Palco", palco=True), jogos)[0].palco


def test_sem_estar_numa_call_vale_o_canal_do_env():
    jogos = Canal(1, "Jogos")
    assert escolher_canal(None, jogos) == (jogos, False)
    assert escolher_canal(None, None) == (None, False)


# --------------------------------------------------------------------------- a voz caída


class Call:
    """A conexão de voz de mentira: ``cai`` faz ela cair; ``volta_sozinha_em`` = o discord.py reconectando."""

    def __init__(self, conectada=True, volta_sozinha_em=None, reconecta=True):
        self.conectada = conectada
        self.volta_sozinha_em = volta_sozinha_em
        self.reconecta = reconecta
        self.esperas = 0
        self.reconexoes = 0

    def conectado(self) -> bool:
        return self.conectada

    async def esperar(self, _segundos):
        self.esperas += 1
        if self.volta_sozinha_em is not None and self.esperas >= self.volta_sozinha_em:
            self.conectada = True

    async def reconectar(self) -> bool:
        self.reconexoes += 1
        self.conectada = self.reconecta
        return self.reconecta


@pytest.mark.asyncio
async def test_call_conectada_toca_sem_esperar():
    call = Call()
    assert await garantir_na_call(call.conectado, call.reconectar, call.esperar) is True
    assert call.esperas == 0 and call.reconexoes == 0


@pytest.mark.asyncio
async def test_queda_curta_espera_a_reconexao_do_discord():
    call = Call(conectada=False, volta_sozinha_em=3)
    assert await garantir_na_call(call.conectado, call.reconectar, call.esperar) is True
    assert call.reconexoes == 0


@pytest.mark.asyncio
async def test_queda_que_nao_volta_reconecta_em_vez_de_jogar_o_audio_fora():
    call = Call(conectada=False)
    assert await garantir_na_call(call.conectado, call.reconectar, call.esperar) is True
    assert call.reconexoes == 1


@pytest.mark.asyncio
async def test_reconexao_que_falha_avisa_quem_chama():
    call = Call(conectada=False, reconecta=False)
    assert await garantir_na_call(call.conectado, call.reconectar, call.esperar) is False
    assert call.reconexoes == 1


def test_imagem_do_bot_leva_todos_os_modulos_que_ele_importa():
    """A imagem do EasyPanel copia os .py um a um: um módulo novo fora do COPY derruba o bot no boot."""
    pasta = Path(__file__).resolve().parents[1] / "bot-discord"
    locais = {p.stem for p in pasta.glob("*.py")}
    importados = set()
    for nome in ("bot", "jogo", "narracao", "chamada", "comandos", "frases"):
        for linha in (pasta / f"{nome}.py").read_text().splitlines():
            partes = linha.split()
            if partes[:1] in (["import"], ["from"]) and len(partes) > 1 and partes[1] in locais:
                importados.add(partes[1])
    copiados = next(linha for linha in (pasta / "Dockerfile").read_text().splitlines() if linha.startswith("COPY bot.py"))
    assert "chamada" in importados
    assert all(f"{m}.py" in copiados.split() for m in importados | {"bot"})
