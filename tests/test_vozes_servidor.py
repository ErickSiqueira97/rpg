"""Vozes do servidor para o narrador (app/voz_servidor.py, app/rotas_voz.py): edge-tts, Kokoro e Piper.

A síntese de verdade não roda no CI (edge-tts precisa da rede da Microsoft e Kokoro/Piper de modelos de
100 MB): aqui os motores são trocados por funções falsas, e o resto (validação, cache, limite, download em
segundo plano, rota, MP3) é o código de verdade."""

import asyncio
import io
import wave

import httpx
import pytest

from app import voz_servidor
from app.config import Settings
from app.factory import create_app
from app.voz_servidor import MOTORES, Vozes, VozErro, mp3_de_wav, taxa_edge, tom_edge, wav_de_amostras, KOKORO_MISTURAS
from tests.test_feedback_jogadores import _entrar


def _vozes(tmp_path, **kw):
    return Vozes(tmp_path / "vozes", **kw)


def test_ajustes_do_edge():
    assert taxa_edge(1.0) == "+0%" and taxa_edge(1.3) == "+30%" and taxa_edge(0.8) == "-20%"
    assert tom_edge(1.0) == "+0Hz" and tom_edge(1.5) == "+25Hz" and tom_edge(0.5) == "-25Hz"


def test_mp3_menor_que_o_wav():
    import numpy as np

    amostras = np.sin(np.linspace(0, 2000, 24000)).astype("float32") * 0.3
    wav = wav_de_amostras(amostras, 24000)
    with wave.open(io.BytesIO(wav)) as arquivo:
        assert arquivo.getframerate() == 24000 and arquivo.getnframes() == 24000
    mp3, tipo = mp3_de_wav(wav)
    assert tipo == "audio/mpeg" and len(mp3) < len(wav) / 5


def test_cada_motor_tem_vozes_pt_br():
    assert set(MOTORES) == {"edge", "kokoro", "piper"}
    assert all(v.startswith("pt-BR-") for v in MOTORES["edge"]["vozes"])
    assert all(v[:3] in {"pf_", "pm_"} or v in KOKORO_MISTURAS for v in MOTORES["kokoro"]["vozes"])
    assert all(v.startswith("pt_BR-") for v in MOTORES["piper"]["vozes"])


@pytest.mark.asyncio
async def test_validacao(tmp_path):
    v = _vozes(tmp_path)
    for motor, voz, texto, codigo in (("eleven", "x", "Oi.", "voz_motor"), ("edge", "en-US-Aria", "Oi.", "voz_nome"),
                                      ("edge", "pt-BR-FranciscaNeural", "  ", "voz_texto"),
                                      ("edge", "pt-BR-FranciscaNeural", "a" * 401, "voz_texto")):
        with pytest.raises(VozErro) as erro:
            await v.falar("u", motor, voz, texto)
        assert erro.value.codigo == codigo


@pytest.mark.asyncio
async def test_edge_com_cache_e_limite_do_dia(tmp_path, monkeypatch):
    chamadas = []

    async def edge_falso(self, texto, voz, velocidade, tom):
        chamadas.append((texto, voz, velocidade, tom))
        return b"ID3mp3", "audio/mpeg"

    monkeypatch.setattr(Vozes, "_edge", edge_falso)
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)
    v = _vozes(tmp_path, limite_dia=30)
    assert await v.falar("u", "edge", "pt-BR-FranciscaNeural", "Olá, herói.", 1.2, 0.9) == (b"ID3mp3", "audio/mpeg")
    assert await v.falar("u", "edge", "pt-BR-FranciscaNeural", "Olá,   herói.", 1.2, 0.9) == (b"ID3mp3", "audio/mpeg")
    assert len(chamadas) == 1  # a mesma frase (espaços normalizados) sai do cache
    with pytest.raises(VozErro) as erro:
        await v.falar("u", "edge", "pt-BR-FranciscaNeural", "Uma frase bem mais comprida que passa do limite.")
    assert erro.value.status == 429
    # Outro jogador tem o próprio limite.
    await v.falar("outro", "edge", "pt-BR-AntonioNeural", "Oi.")


@pytest.mark.asyncio
async def test_falha_do_motor_vira_502(tmp_path, monkeypatch):
    async def edge_quebrado(self, *a):
        raise ConnectionError("sem rede")

    monkeypatch.setattr(Vozes, "_edge", edge_quebrado)
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)
    with pytest.raises(VozErro) as erro:
        await _vozes(tmp_path).falar("u", "edge", "pt-BR-FranciscaNeural", "Oi.")
    assert erro.value.status == 502 and erro.value.codigo == "voz_falhou"


@pytest.mark.asyncio
async def test_modelo_ausente_baixa_em_segundo_plano(tmp_path, monkeypatch):
    baixados = []

    def baixar_falso(self, chave, arquivos):
        for url, destino in arquivos:
            baixados.append(url)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(b"modelo")
        with self._trava:
            self._baixando.discard(chave)

    monkeypatch.setattr(Vozes, "_baixar", baixar_falso)
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)
    monkeypatch.setattr(Vozes, "_kokoro_sintetizar", lambda self, texto, voz, vel, tom=1.0: (b"mp3-" + texto.encode(), "audio/mpeg"))
    v = _vozes(tmp_path)
    with pytest.raises(VozErro) as erro:
        await v.falar("u", "kokoro", "pf_dora", "Oi.")
    assert erro.value.status == 503 and erro.value.codigo == "voz_baixando"
    for _ in range(50):
        if v.pronto("kokoro", "pf_dora"):
            break
        await asyncio.sleep(0.02)
    assert [u.rsplit("/", 1)[1] for u in baixados] == ["kokoro-v1.0.int8.onnx", "voices-v1.0.bin"]
    assert await v.falar("u", "kokoro", "pf_dora", "Oi.") == (b"mp3-Oi.", "audio/mpeg")
    # Piper: cada voz tem o próprio .onnx e .onnx.json no piper-voices.
    assert [u for u, _ in v._arquivos("piper", "pt_BR-faber-medium")] == [
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx.json"]


@pytest.mark.asyncio
async def test_motor_nao_instalado_responde_503(tmp_path, monkeypatch):
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: False)
    with pytest.raises(VozErro) as erro:
        await _vozes(tmp_path).falar("u", "piper", "pt_BR-faber-medium", "Oi.")
    assert erro.value.codigo == "voz_indisponivel"


@pytest.mark.asyncio
async def test_rotas(tmp_path, monkeypatch):
    async def edge_falso(self, texto, voz, velocidade, tom):
        return b"ID3" + texto.encode(), "audio/mpeg"

    monkeypatch.setattr(Vozes, "_edge", edge_falso)
    monkeypatch.setattr(voz_servidor, "instalado", lambda motor: True)
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        corpo = {"motor": "edge", "voz": "pt-BR-FranciscaNeural", "texto": "Olá.", "velocidade": 1, "tom": 1}
        assert (await client.post("/api/voz/falar", json=corpo)).status_code == 401  # só com login
        headers = await _entrar(client)
        motores = (await client.get("/api/voz/motores", headers=headers)).json()["motores"]
        assert [m["id"] for m in motores] == ["edge", "kokoro", "piper"]
        assert motores[1]["vozes"][0] == {"id": "santa_narrador", "nome": "Santa grave", "pronta": False}
        audio = await client.post("/api/voz/falar", headers=headers, json=corpo)
        assert audio.status_code == 200 and audio.headers["content-type"] == "audio/mpeg"
        assert audio.content == "ID3Olá.".encode()
        ruim = await client.post("/api/voz/falar", headers=headers, json={**corpo, "voz": "outra"})
        assert ruim.status_code == 400 and ruim.json()["codigo"] == "voz_nome"
    # Os modelos ficam ao lado do banco, no volume.
    assert app.state.vozes.pasta == (tmp_path / "vozes").resolve()
    app.state.store.close()


def test_csp_deixa_tocar_o_audio_da_voz():
    from app.cabecalhos import CSP

    assert "media-src 'self' blob: data:" in CSP


def test_santa_narrador_mistura_santa_e_onyx(tmp_path):
    """A "Santa grave" (id santa_narrador) pede ao Kokoro a média dos estilos (70% Santa, 30% Onyx)."""
    import numpy as np

    v = Vozes(tmp_path)

    class KokoroFalso:
        def get_voice_style(self, nome):
            return np.full(4, {"pm_santa": 1.0, "am_onyx": 2.0}[nome], dtype="float32")

        def create(self, texto, voice, speed, lang):
            self.estilo, self.speed = voice, speed
            return np.zeros(2400, dtype="float32"), 24000

    v._kokoro = KokoroFalso()
    audio, tipo = v._kokoro_sintetizar("Oi.", "santa_narrador", 1.0)
    assert np.allclose(v._kokoro.estilo, 1.3) and tipo in ("audio/mpeg", "audio/wav") and audio
    v._kokoro_sintetizar("Oi.", "pm_santa", 1.0)
    assert v._kokoro.estilo == "pm_santa"



def test_tela_das_vozes_sem_nome_de_motor_nem_santa_repetida():
    """Achado jogando em 30/12: "Kokoro", "Piper" e "Microsoft Edge" na tela, e "Santa (narrador)" ao lado de "Santa"."""
    from pathlib import Path

    from app.voz_servidor import MOTORES

    html = (Path(__file__).resolve().parents[1] / "static" / "index.html").read_text(encoding="utf-8")
    inicio = html.index('<select id="voz-fonte">')
    fontes = html[inicio:html.index("</select>", inicio)]
    textos = [m["nome"] for m in MOTORES.values()] + [fontes]
    for motor in ("Kokoro", "Piper", "Microsoft", "Edge"):
        assert all(motor not in t for t in textos), motor
    for motor_id, motor in MOTORES.items():
        assert f'<option value="{motor_id}">{motor["nome"]}</option>' in fontes, motor_id
        nomes = list(motor["vozes"].values())
        assert len(nomes) == len(set(nomes)), motor_id
    assert MOTORES["kokoro"]["vozes"]["santa_narrador"] != MOTORES["kokoro"]["vozes"]["pm_santa"]
