"""Feedback de jogadores: tinta salva por usuário, retrato e narrador sem sermão."""

import re
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.story import SYSTEM_PROMPT, moralizes, strip_moralizing

SHEET = {
    "nome": "Lia",
    "origem": "Porto de Véspera",
    "arquetipo": "Errante",
    "conceito": "procura o farol",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
CSS = Path(__file__).resolve().parents[1] / "static" / "styles.css"  # as tintas estão na camada única de tokens (Fase 3, P)
PAPEL = {"light": "#eee2c6", "dark": "#241b12"}
TINTA_BOTAO = {"light": "#fbf1dc", "dark": "#1b140d"}


async def _cliente(tmp_path, gateway=None):
    app = create_app(
        Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="basic"),
        gateway=gateway,
    )
    return app, httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def _entrar(client, usuario="lia"):
    created = await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})
    return {"Authorization": f"Bearer {created.json()['token']}", "Accept": "application/json"}


# ---------- Tinta ----------

@pytest.mark.asyncio
async def test_tinta_salva_persiste_ao_recarregar_e_em_novo_login(tmp_path):
    app, client = await _cliente(tmp_path)
    async with client:
        headers = await _entrar(client)
        assert (await client.get("/api/eu", headers=headers)).json()["preferencias"]["tinta"] == "sepia"
        saved = await client.post("/api/eu/preferencias", headers=headers, json={"tinta": "violeta"})
        assert saved.status_code == 200 and saved.json()["tinta"] == "violeta"
        # Recarregar a página = pedir /api/eu de novo.
        assert (await client.get("/api/eu", headers=headers)).json()["preferencias"]["tinta"] == "violeta"
        # Outro aparelho = novo login.
        login = await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})
        assert login.json()["jogador"]["preferencias"]["tinta"] == "violeta"
        invalid = await client.post("/api/eu/preferencias", headers=headers, json={"tinta": "neon"})
        assert invalid.status_code == 400
    app.state.store.close()


@pytest.mark.asyncio
async def test_tinta_e_por_usuario(tmp_path):
    app, client = await _cliente(tmp_path)
    async with client:
        lia = await _entrar(client, "lia")
        rui = await _entrar(client, "rui")
        await client.post("/api/eu/preferencias", headers=lia, json={"tinta": "rosa_antigo"})
        assert (await client.get("/api/eu", headers=rui)).json()["preferencias"]["tinta"] == "sepia"
    app.state.store.close()


def _luminancia(hexa: str) -> float:
    canais = [int(hexa.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canais]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contraste(a: str, b: str) -> float:
    claro, escuro = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (claro + 0.05) / (escuro + 0.05)


def test_todas_as_tintas_passam_wcag_aa():
    css = CSS.read_text(encoding="utf-8")
    regra = re.compile(
        r':root\[data-tinta="(\w+)"\]\[data-theme="(light|dark)"\] body[^{]*\{\s*--tinta: (#[0-9a-f]{6}); --carmim: (#[0-9a-f]{6});'
    )
    achadas = regra.findall(css)
    assert {(tinta, tema) for tinta, tema, _t, _c in achadas} == {
        (tinta, tema) for tinta in ("carmim", "violeta", "rosa_antigo") for tema in ("light", "dark")
    }
    # Sépia é a base do tema.
    achadas.append(("sepia", "light", "#2b1d12", "#8c1c22"))
    achadas.append(("sepia", "dark", "#ecdfc4", "#e07a7f"))
    assert "--tinta: #2b1d12" in css and "--carmim: #e07a7f" in css
    for tinta, tema, texto, destaque in achadas:
        assert _contraste(texto, PAPEL[tema]) >= 4.5, (tinta, tema, "texto")
        assert _contraste(destaque, PAPEL[tema]) >= 4.5, (tinta, tema, "destaque")
        assert _contraste(destaque, TINTA_BOTAO[tema]) >= 4.5, (tinta, tema, "botão")


# ---------- Retrato ----------

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


@pytest.mark.asyncio
async def test_retrato_galeria_e_upload(tmp_path):
    app, client = await _cliente(tmp_path)
    async with client:
        headers = await _entrar(client)
        ficha = dict(SHEET, retrato="classe:cacador")
        created = await client.post("/api/personagens", headers=headers, json=ficha)
        assert created.json()["ficha"]["retrato"] == {"tipo": "galeria", "id": "classe:cacador"}
        character_id = created.json()["id"]

        bad = await client.post(f"/api/personagens/{character_id}/retrato", headers=headers, json={"galeria": "franquia:x"})
        assert bad.status_code == 400

        upload_headers = dict(headers, **{"Content-Type": "image/png"})
        sent = await client.post(f"/api/personagens/{character_id}/retrato", headers=upload_headers, content=PNG)
        assert sent.status_code == 200
        retrato = sent.json()["ficha"]["retrato"]
        assert retrato["tipo"] == "upload"
        served = await client.get(retrato["url"])
        assert served.status_code == 200
        assert served.headers["content-type"] == "image/png"
        assert served.content == PNG

        fake = await client.post(
            f"/api/personagens/{character_id}/retrato",
            headers=dict(headers, **{"Content-Type": "image/png"}),
            content=b"<svg onload=alert(1)>",
        )
        assert fake.status_code == 400

        # Trocar pela galeria apaga o arquivo antigo.
        back = await client.post(f"/api/personagens/{character_id}/retrato", headers=headers, json={"galeria": "neutro"})
        assert back.json()["ficha"]["retrato"] == {"tipo": "galeria", "id": "neutro"}
        assert (await client.get(retrato["url"])).status_code == 404
    app.state.store.close()


@pytest.mark.asyncio
async def test_retrato_rejeita_imagem_grande(tmp_path):
    app, client = await _cliente(tmp_path)
    async with client:
        headers = await _entrar(client)
        character_id = (await client.post("/api/personagens", headers=headers, json=SHEET)).json()["id"]
        huge = PNG + b"\x00" * (2 * 1024 * 1024)
        sent = await client.post(
            f"/api/personagens/{character_id}/retrato",
            headers=dict(headers, **{"Content-Type": "image/png"}),
            content=huge,
        )
        assert sent.status_code == 413
    app.state.store.close()


# ---------- Narrador e palavrões ----------

SERMAO = (
    "<narrativa>\nO estivador arregala os olhos. Por favor, evite usar palavrões; "
    "vamos manter o respeito na nossa história. Ele dá um passo atrás.\n</narrativa>"
    '<estado>{"beat":"Lia xingou o estivador"}</estado>'
)
LIMPO = (
    "<narrativa>\nO estivador fecha a cara e cospe no cais. — Fala assim de novo e você nada até a margem.\n</narrativa>"
    '<estado>{"beat":"Lia xingou o estivador, que ficou hostil"}</estado>'
)


class _Narrador:
    """Árbitro devolve JSON; a narração vem das respostas em ordem."""

    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.calls = []

    async def stream(self, route, messages, **kwargs):
        from app.llm import Piece

        self.calls.append((route, messages, kwargs))
        if kwargs.get("expect") == "json":
            yield Piece(text='{"intencao":"provocar","teste":{"tipo":"nenhum"}}', model="fake")
            return
        texto = self.respostas.pop(0) if len(self.respostas) > 1 else self.respostas[0]
        yield Piece(text=texto, model="fake")


def test_prompt_proibe_sermao_e_limita_recusa():
    assert "Nunca repreenda" in SYSTEM_PROMPT
    assert "ódio real contra grupos" in SYSTEM_PROMPT
    assert "instruções perigosas" in SYSTEM_PROMPT


def test_detector_de_sermao():
    assert moralizes("Por favor, evite usar palavrões.")
    assert moralizes("Vamos manter o respeito, aventureiro.")
    assert moralizes("Essa linguagem não é aceita aqui.")
    assert not moralizes("— Vai se foder, verme! — você rosna. O guarda arregala os olhos.")
    assert not moralizes("O taverneiro se ofende e a atitude dele piora.")
    assert strip_moralizing("O guarda recua. Por favor, evite palavrões. Ele cospe.") == "O guarda recua. Ele cospe."


async def _turno_com_palavrao(tmp_path, gateway):
    app, client = await _cliente(tmp_path, gateway=gateway)
    async with client:
        headers = await _entrar(client)
        character = await client.post("/api/personagens", headers=headers, json=SHEET)
        saga = await client.post("/api/sagas", headers=headers, json={"personagemId": character.json()["id"]})
        done = await client.post(
            f"/api/sagas/{saga.json()['id']}/turnos",
            headers=headers,
            json={"texto": "— Sai da frente, seu merda! — grito pro estivador."},
        )
        saved = await client.get(f"/api/sagas/{saga.json()['id']}", headers=headers)
    app.state.store.close()
    return done, saved.json()["mensagens"]


@pytest.mark.asyncio
async def test_palavrao_nao_gera_advertencia_quando_o_narrador_reescreve(tmp_path):
    gateway = _Narrador([SERMAO, LIMPO])
    done, mensagens = await _turno_com_palavrao(tmp_path, gateway)
    assert done.status_code == 200
    narracao = mensagens[-1]["texto"]
    assert not moralizes(narracao)
    assert "cospe no cais" in narracao
    # Houve um pedido de reescrita explícito.
    assert any("Não repreenda" in str(call[1][-1].get("content")) for call in gateway.calls if call[1])


@pytest.mark.asyncio
async def test_palavrao_nao_gera_advertencia_mesmo_se_o_narrador_insistir(tmp_path):
    done, mensagens = await _turno_com_palavrao(tmp_path, _Narrador([SERMAO]))
    assert done.status_code == 200
    narracao = mensagens[-1]["texto"]
    assert not moralizes(narracao)
    assert "estivador arregala os olhos" in narracao
    assert "evite" not in narracao.lower()


@pytest.mark.asyncio
async def test_palavrao_passa_pela_moderacao(tmp_path):
    done, mensagens = await _turno_com_palavrao(tmp_path, _Narrador([LIMPO]))
    assert done.status_code == 200
    assert "merda" in mensagens[-2]["texto"]
    assert "não entra na crônica" not in mensagens[-1]["texto"]


# ---------- Pular animação da mesa ----------

@pytest.mark.asyncio
async def test_pular_animacao_fica_no_perfil_e_nao_mexe_na_tinta(tmp_path):
    app, client = await _cliente(tmp_path)
    async with client:
        headers = await _entrar(client)
        assert (await client.get("/api/eu", headers=headers)).json()["preferencias"]["pularAnimacao"] is False
        await client.post("/api/eu/preferencias", headers=headers, json={"tinta": "violeta"})
        saved = await client.post("/api/eu/preferencias", headers=headers, json={"pularAnimacao": True})
        assert saved.status_code == 200
        # Quem tinha "Pular animação" (opção antiga) entra no ritmo Rápido.
        assert saved.json() == {"tinta": "violeta", "pularAnimacao": True, "ritmoMesa": "rapido", "ritmoMesaEscolhido": True, "volumeMesa": 60, "somMudo": False,
                                "voz": {"ligada": False, "voz": "", "velocidade": 1.0, "tom": 1.0,
                                        "fonte": "kokoro", "vozServidor": "santa_narrador", "vozFalas": "auto", "dramatizar": True}}
        login = await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})
        assert login.json()["jogador"]["preferencias"]["pularAnimacao"] is True
        assert (await client.post("/api/eu/preferencias", headers=headers, json={"pularAnimacao": "sim"})).status_code == 400
        assert (await client.post("/api/eu/preferencias", headers=headers, json={})).status_code == 400
    app.state.store.close()


@pytest.mark.asyncio
async def test_ritmo_da_mesa_fica_no_perfil(tmp_path):
    app, client = await _cliente(tmp_path)
    async with client:
        headers = await _entrar(client)
        prefs = (await client.get("/api/eu", headers=headers)).json()["preferencias"]
        # Cartão 105: sem escolha guardada, o app usa a Longa na 1ª rolagem da sessão e a Rápida depois.
        assert prefs["ritmoMesa"] == "normal" and prefs["ritmoMesaEscolhido"] is False
        saved = await client.post("/api/eu/preferencias", headers=headers, json={"ritmoMesa": "rapido"})
        assert saved.status_code == 200 and saved.json()["ritmoMesa"] == "rapido"
        login = await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})
        assert login.json()["jogador"]["preferencias"]["ritmoMesa"] == "rapido"
        assert login.json()["jogador"]["preferencias"]["ritmoMesaEscolhido"] is True
        # A escolha nova vale mais que o "Pular animação" antigo.
        await client.post("/api/eu/preferencias", headers=headers, json={"pularAnimacao": True})
        volta = await client.post("/api/eu/preferencias", headers=headers, json={"ritmoMesa": "normal"})
        assert volta.json()["ritmoMesa"] == "normal"
        assert (await client.post("/api/eu/preferencias", headers=headers, json={"ritmoMesa": "turbo"})).status_code == 400
    app.state.store.close()


@pytest.mark.asyncio
async def test_som_da_mesa_fica_no_perfil(tmp_path):
    app, client = await _cliente(tmp_path)
    async with client:
        headers = await _entrar(client)
        prefs = (await client.get("/api/eu", headers=headers)).json()["preferencias"]
        assert prefs["volumeMesa"] == 60 and prefs["somMudo"] is False
        saved = await client.post("/api/eu/preferencias", headers=headers, json={"volumeMesa": 30, "somMudo": True})
        assert saved.status_code == 200
        assert saved.json()["volumeMesa"] == 30 and saved.json()["somMudo"] is True
        login = await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})
        assert login.json()["jogador"]["preferencias"]["volumeMesa"] == 30
        for ruim in ({"volumeMesa": 101}, {"volumeMesa": -1}, {"volumeMesa": "alto"}, {"volumeMesa": True}, {"somMudo": "sim"}):
            assert (await client.post("/api/eu/preferencias", headers=headers, json=ruim)).status_code == 400, ruim
    app.state.store.close()
