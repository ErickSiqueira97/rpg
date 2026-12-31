"""Vozes do servidor para o narrador (teste de 12/12, docs/voz-do-narrador.md): edge-tts, Kokoro e Piper.

O jogador escolhe a fonte da voz nos ajustes; o jogo manda cada frase já limpa para ``POST /api/voz/falar`` e
toca o MP3 que volta. Tudo é opcional e grátis: se a biblioteca não estiver instalada, o modelo ainda estiver
baixando, o serviço externo cair ou o limite do dia acabar, a rota responde erro e o jogo lê aquela frase com a
voz do aparelho. O turno nunca espera por aqui.

- **edge-tts** (LGPL/MIT): vozes neurais do "Ler em voz alta" do Edge (Francisca, Antônio, Thalita). Rede da
  Microsoft, sem chave. Não é um serviço oficial para apps: pode parar a qualquer momento.
- **Kokoro** (kokoro-onnx, Apache; o fonemizador usa o espeak-ng, GPL): roda no próprio servidor, em CPU. O
  modelo (~90 MB, int8) e as vozes (~28 MB) são baixados uma vez dos releases do kokoro-onnx no GitHub.
- **Piper** (piper-tts, GPL): roda no servidor, leve. Cada voz (~60 MB) é baixada uma vez do rhasspy/piper-voices.

Os modelos ficam em ``RPG_VOZES_DIR`` (padrão: a pasta ``vozes`` ao lado do banco, no volume). Kokoro e Piper
rodam numa thread, no máximo ``RPG_VOZ_SIMULTANEAS`` ao mesmo tempo, para não travar o servidor.

Pré-síntese do bot do Discord (25/12): quando a narração da mesa é gravada, o servidor agenda a síntese dos
primeiros pedaços na voz do bot (``Vozes.presintetizar``, chamada de app/grupo_narracao.py) — quando o bot
pede a frase, ela já está no cache e volta em milissegundos, em vez de pagar a síntese do Kokoro em CPU na
hora de tocar. Pedidos iguais ao mesmo tempo dividem a mesma síntese (``_em_andamento``): quem chega com a
síntese em andamento espera por ela, não dispara outra.
"""

from __future__ import annotations

import asyncio
import hashlib
import importlib.util
import io
import logging
import os
import re
import threading
import time
import urllib.request
import wave
from collections import OrderedDict
from pathlib import Path

from app.texto_interface import texto_visivel

log = logging.getLogger(__name__)

KOKORO_BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
KOKORO_ARQUIVOS = ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin")
PIPER_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/"

# Achado jogando em 30/12: a tela mostrava o nome do motor ("Kokoro", "Piper", "Microsoft Edge"), que não diz nada ao
# jogador, e duas vozes "Santa (narrador)" e "Santa". Os nomes abaixo são os da tela: as vozes que cada fonte tem, e a
# mistura do narrador (70% Santa, 30% Onyx) como "Santa grave". O id continua o mesmo, e as fichas salvas seguem valendo.
MOTORES: dict[str, dict] = {
    "edge": {
        "nome": "Vozes do jogo (Francisca, Antônio, Thalita)",
        "modulo": "edge_tts",
        "vozes": {"pt-BR-FranciscaNeural": "Francisca", "pt-BR-AntonioNeural": "Antônio",
                  "pt-BR-ThalitaMultilingualNeural": "Thalita"},
    },
    "kokoro": {
        "nome": "Vozes do jogo (Santa, Dora, Alex)",
        "modulo": "kokoro_onnx",
        "vozes": {"santa_narrador": "Santa grave", "pm_santa": "Santa", "pf_dora": "Dora", "pm_alex": "Alex"},
    },
    "piper": {
        "nome": "Vozes do jogo (Faber, Cadu, Jeff)",
        "modulo": "piper",
        "vozes": {"pt_BR-faber-medium": "Faber", "pt_BR-cadu-medium": "Cadu", "pt_BR-jeff-medium": "Jeff"},
    },
}
TEXTO_MAX = 400
CACHE_MAX = 300


class VozErro(Exception):
    def __init__(self, status: int, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.status = status
        self.codigo = codigo
        self.mensagem = mensagem


def instalado(motor: str) -> bool:
    try:
        return importlib.util.find_spec(MOTORES[motor]["modulo"]) is not None
    except (KeyError, ImportError, ValueError):
        return False


def limpar_texto(texto: str) -> str:
    texto = re.sub(r"[\x00-\x1f\x7f]", " ", str(texto or ""))
    texto = re.sub("[•·⟶]", " ", texto)
    return re.sub(r"\s+", " ", texto_visivel(texto)).strip()


def taxa_edge(velocidade: float) -> str:
    return f"{round((velocidade - 1) * 100):+d}%"


def tom_edge(tom: float) -> str:
    return f"{round((tom - 1) * 50):+d}Hz"


def wav_de_amostras(amostras, taxa: int) -> bytes:
    """float -1..1 (numpy) → WAV 16 bits mono."""
    import numpy as np

    dados = (np.clip(amostras, -1, 1) * 32767).astype("<i2").tobytes()
    saida = io.BytesIO()
    with wave.open(saida, "wb") as arquivo:
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(taxa)
        arquivo.writeframes(dados)
    return saida.getvalue()


def mudar_tom(amostras, tom: float):
    """Sobe ou desce o tom reamostrando: o áudio fica 1/tom mais curto, e por isso a síntese é pedida
    com a velocidade dividida pelo tom (a duração volta ao normal). Tom 1 devolve o mesmo áudio."""
    import numpy as np

    if abs(tom - 1) < 0.005 or len(amostras) < 2:
        return amostras
    tamanho = max(2, int(len(amostras) / tom))
    return np.interp(np.linspace(0, len(amostras) - 1, tamanho), np.arange(len(amostras)), amostras).astype("float32")


def mp3_de_wav(wav: bytes) -> tuple[bytes, str]:
    """WAV → MP3 (lameenc), ~10x menor para o celular. Sem lameenc, devolve o WAV como está."""
    try:
        import lameenc
    except ImportError:
        return wav, "audio/wav"
    with wave.open(io.BytesIO(wav), "rb") as arquivo:
        taxa, canais = arquivo.getframerate(), arquivo.getnchannels()
        pcm = arquivo.readframes(arquivo.getnframes())
    codificador = lameenc.Encoder()
    codificador.set_bit_rate(48)
    codificador.set_in_sample_rate(taxa)
    codificador.set_channels(canais)
    codificador.set_quality(5)
    return bytes(codificador.encode(pcm) + codificador.flush()), "audio/mpeg"


# Vozes do Kokoro feitas de mistura de estilos (o Kokoro aceita a média dos vetores de voz). A "Santa
# (narrador)" é 70% Santa e 30% Onyx, escolhida pela Sasa em 12/12: mais grave e com o ritmo menos duro.
KOKORO_MISTURAS = {"santa_narrador": (("pm_santa", 0.7), ("am_onyx", 0.3))}


class Vozes:
    """Motores, cache e limites. Uma instância por app (``app.state.vozes``)."""

    def __init__(self, pasta: str | os.PathLike, limite_dia: int = 40000, simultaneas: int = 2, clock=time.time,
                 limites: dict[str, int] | None = None):
        self.pasta = Path(pasta)
        self.limite_dia = limite_dia
        # Cota própria de quem não é jogador (o bot do Discord, app/rotas_bot.py); o resto usa ``limite_dia``.
        self.limites = dict(limites or {})
        self.clock = clock
        self._cpu = asyncio.Semaphore(max(1, simultaneas))
        self._cache: OrderedDict[str, tuple[bytes, str]] = OrderedDict()
        # Síntese em andamento por chave do cache: pedidos iguais ao mesmo tempo esperam a mesma tarefa.
        self._em_andamento: dict[str, asyncio.Task] = {}
        # Tarefas de pré-síntese vivas (a referência segura a tarefa até ela acabar).
        self._presinteses: set[asyncio.Task] = set()
        self._uso: dict[tuple[str, str], int] = {}
        self._baixando: set[str] = set()
        self._falhou: dict[str, str] = {}
        self._trava = threading.Lock()
        # Cartão 274: o aquecimento do boot e um pedido chegando junto carregam o modelo uma vez só.
        self._trava_modelo = threading.Lock()
        self._kokoro = None
        self._piper: dict[str, object] = {}

    # ---------------------------------------------------------------- modelos
    def _arquivos(self, motor: str, voz: str) -> list[tuple[str, Path]]:
        if motor == "kokoro":
            return [(KOKORO_BASE + nome, self.pasta / "kokoro" / nome) for nome in KOKORO_ARQUIVOS]
        if motor == "piper":
            _, nome, qualidade = voz.split("-")
            base = f"{PIPER_BASE}{nome}/{qualidade}/{voz}.onnx"
            return [(base, self.pasta / "piper" / f"{voz}.onnx"), (base + ".json", self.pasta / "piper" / f"{voz}.onnx.json")]
        return []

    def pronto(self, motor: str, voz: str) -> bool:
        return all(destino.exists() for _, destino in self._arquivos(motor, voz))

    def _baixar(self, chave: str, arquivos: list[tuple[str, Path]]) -> None:
        try:
            for url, destino in arquivos:
                if destino.exists():
                    continue
                destino.parent.mkdir(parents=True, exist_ok=True)
                temporario = destino.with_suffix(destino.suffix + ".parcial")
                with urllib.request.urlopen(url, timeout=60) as resposta, open(temporario, "wb") as saida:  # noqa: S310
                    while bloco := resposta.read(1 << 20):
                        saida.write(bloco)
                temporario.replace(destino)
            self._falhou.pop(chave, None)
        except Exception as erro:  # noqa: BLE001 - qualquer falha de rede ou disco vira "indisponível"
            log.warning("voz %s: download falhou: %s", chave, erro)
            self._falhou[chave] = str(erro)
        finally:
            with self._trava:
                self._baixando.discard(chave)

    def garantir_modelo(self, motor: str, voz: str) -> None:
        """Começa o download em segundo plano (uma vez) e avisa que a voz está sendo preparada."""
        if self.pronto(motor, voz):
            return
        chave = motor if motor == "kokoro" else f"{motor}:{voz}"
        with self._trava:
            if chave not in self._baixando:
                self._baixando.add(chave)
                threading.Thread(target=self._baixar, args=(chave, self._arquivos(motor, voz)), daemon=True).start()
        raise VozErro(503, "voz_baixando", "A voz está sendo baixada no servidor (uma vez só). Por enquanto, a voz do aparelho lê.")

    # ---------------------------------------------------------------- síntese
    async def _edge(self, texto: str, voz: str, velocidade: float, tom: float) -> tuple[bytes, str]:
        import edge_tts

        comunicar = edge_tts.Communicate(texto, voz, rate=taxa_edge(velocidade), pitch=tom_edge(tom), receive_timeout=20)
        audio = bytearray()
        async for parte in comunicar.stream():
            if parte.get("type") == "audio":
                audio.extend(parte["data"])
        if not audio:
            raise VozErro(502, "voz_falhou", "A voz da Microsoft não respondeu.")
        return bytes(audio), "audio/mpeg"

    def _kokoro_sintetizar(self, texto: str, voz: str, velocidade: float, tom: float = 1.0) -> tuple[bytes, str]:
        if self._kokoro is None:
            with self._trava_modelo:
                if self._kokoro is None:
                    inicio = time.monotonic()
                    from kokoro_onnx import Kokoro

                    self._kokoro = Kokoro(str(self.pasta / "kokoro" / KOKORO_ARQUIVOS[0]),
                                          str(self.pasta / "kokoro" / KOKORO_ARQUIVOS[1]))
                    log.info("voz kokoro: modelo carregado em %.2fs", time.monotonic() - inicio)
        estilo = voz
        if voz in KOKORO_MISTURAS:
            estilo = sum(self._kokoro.get_voice_style(nome) * peso for nome, peso in KOKORO_MISTURAS[voz])
        amostras, taxa = self._kokoro.create(texto, voice=estilo, speed=min(2.0, max(0.5, velocidade / tom)), lang="pt-br")
        return mp3_de_wav(wav_de_amostras(mudar_tom(amostras, tom), taxa))

    def _piper_sintetizar(self, texto: str, voz: str, velocidade: float, tom: float = 1.0) -> tuple[bytes, str]:
        import numpy as np
        from piper import PiperVoice, SynthesisConfig

        modelo = self._piper.get(voz)
        if modelo is None:
            modelo = self._piper[voz] = PiperVoice.load(str(self.pasta / "piper" / f"{voz}.onnx"))
        pedacos = list(modelo.synthesize(texto, syn_config=SynthesisConfig(length_scale=tom / velocidade)))
        if not pedacos:
            raise VozErro(502, "voz_falhou", "O Piper não gerou áudio para esta frase.")
        amostras = np.concatenate([p.audio_float_array for p in pedacos])
        return mp3_de_wav(wav_de_amostras(mudar_tom(amostras, tom), pedacos[0].sample_rate))

    def _gastar(self, usuario: str, caracteres: int) -> None:
        dia = time.strftime("%Y-%m-%d", time.gmtime(self.clock()))
        chave = (usuario, dia)
        usado = self._uso.get(chave, 0)
        if usado + caracteres > self.limites.get(usuario, self.limite_dia):
            raise VozErro(429, "voz_limite", "A voz do servidor chegou ao limite de hoje. A voz do aparelho segue lendo.")
        # Guarda só o dia de hoje.
        self._uso = {k: v for k, v in self._uso.items() if k[1] == dia}
        self._uso[chave] = usado + caracteres

    @staticmethod
    def _chave_cache(motor: str, voz: str, velocidade: float, tom: float, texto: str) -> str:
        """A chave do cache: motor, voz, velocidade e tom já normalizados, e o texto já limpo."""
        return hashlib.sha256(f"{motor}|{voz}|{velocidade:.2f}|{tom:.2f}|{texto}".encode()).hexdigest()

    async def falar(self, usuario: str, motor: str, voz: str, texto: str, velocidade: float = 1.0,
                    tom: float = 1.0) -> tuple[bytes, str]:
        if motor not in MOTORES:
            raise VozErro(400, "voz_motor", "Fonte de voz desconhecida.")
        if voz not in MOTORES[motor]["vozes"]:
            raise VozErro(400, "voz_nome", "Voz desconhecida para essa fonte.")
        texto = limpar_texto(texto)
        if not texto or len(texto) > TEXTO_MAX:
            raise VozErro(400, "voz_texto", f"Mande uma frase de 1 a {TEXTO_MAX} caracteres.")
        velocidade = min(1.3, max(0.8, float(velocidade)))
        tom = min(1.5, max(0.5, float(tom)))
        chave = self._chave_cache(motor, voz, velocidade, tom, texto)
        if chave in self._cache:
            self._cache.move_to_end(chave)
            log.info("voz %s/%s: cache (%d caracteres)", motor, voz, len(texto))
            return self._cache[chave]
        tarefa = self._em_andamento.get(chave)
        if tarefa is not None:
            # A mesma frase já está sintetizando (a pré-síntese da gravação, ou um pedido gêmeo):
            # espera essa síntese em vez de pagar outra — o shield protege a tarefa de um cancelamento só deste pedido.
            inicio = time.monotonic()
            resultado = await asyncio.shield(tarefa)
            log.info("voz %s/%s: veio da síntese em andamento, %.2fs de espera (%d caracteres)",
                     motor, voz, time.monotonic() - inicio, len(texto))
            return resultado
        return await asyncio.shield(self._agendar(chave, usuario, motor, voz, texto, velocidade, tom))

    def _agendar(self, chave: str, usuario: str, motor: str, voz: str, texto: str, velocidade: float, tom: float,
                 depois: asyncio.Task | None = None) -> asyncio.Task:
        """Cria a síntese e já a registra em ``_em_andamento``: um pedido igual espera esta tarefa."""
        tarefa = asyncio.get_running_loop().create_task(
            self._produzir(chave, usuario, motor, voz, texto, velocidade, tom, depois))
        self._em_andamento[chave] = tarefa
        tarefa.add_done_callback(lambda _tarefa, c=chave: self._em_andamento.pop(c, None))
        return tarefa

    async def _produzir(self, chave: str, usuario: str, motor: str, voz: str, texto: str, velocidade: float,
                        tom: float, depois: asyncio.Task | None = None) -> tuple[bytes, str]:
        """A síntese de verdade (a cota é cobrada aqui, uma vez por áudio produzido) e a guarda no cache.
        Com ``depois``, só começa quando essa tarefa acabar (bem ou mal): a fila da pré-síntese."""
        if depois is not None:
            await asyncio.wait([depois])
        if not instalado(motor):
            raise VozErro(503, "voz_indisponivel", f"{MOTORES[motor]['nome']} não está instalado no servidor.")
        self.garantir_modelo(motor, voz)
        self._gastar(usuario, len(texto))
        inicio = time.monotonic()
        try:
            if motor == "edge":
                resultado = await asyncio.wait_for(self._edge(texto, voz, velocidade, tom), timeout=25)
            else:
                funcao = self._kokoro_sintetizar if motor == "kokoro" else self._piper_sintetizar
                async with self._cpu:
                    resultado = await asyncio.wait_for(asyncio.to_thread(funcao, texto, voz, velocidade, tom), timeout=40)
        except VozErro:
            raise
        except Exception as erro:  # noqa: BLE001 - a voz é opcional: qualquer falha vira "use a do aparelho"
            log.warning("voz %s/%s falhou: %s", motor, voz, erro)
            raise VozErro(502, "voz_falhou", "A voz do servidor falhou nesta frase. A voz do aparelho leu no lugar.") from erro
        self._cache[chave] = resultado
        while len(self._cache) > CACHE_MAX:
            self._cache.popitem(last=False)
        log.info("voz %s/%s: síntese em %.2fs (%d caracteres)", motor, voz, time.monotonic() - inicio, len(texto))
        return resultado

    def presintetizar(self, usuario: str, motor: str, voz: str, frases: list[str], velocidade: float = 1.0,
                      tom: float = 1.0, limite: int = 2) -> int:
        """Agenda em segundo plano a síntese dos primeiros pedaços de uma narração recém-gravada, para o
        pedido de quem vai ouvir (o bot do Discord) cair no cache em vez de pagar a síntese na hora de tocar.
        Devolve quantos pedaços agendou. É um atalho best-effort: sem loop rodando, com o pedaço já no cache
        ou com a síntese falhando, nada acontece — quem pede sintetiza na hora, como sempre foi."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return 0
        velocidade = min(1.3, max(0.8, float(velocidade)))
        tom = min(1.5, max(0.5, float(tom)))
        # Cartão 274: em sequência, não juntos. Juntos, os pedaços disputavam a CPU e o 1º (o que o jogador
        # espera) ficava pronto mais tarde. Cada pedaço já entra em ``_em_andamento`` agora, então o pedido
        # do bot pelo 2º espera esta fila em vez de abrir uma síntese paralela.
        tarefas: list[asyncio.Task] = []
        anterior: asyncio.Task | None = None
        for frase in frases[:limite]:
            texto = limpar_texto(frase)
            if not texto or len(texto) > TEXTO_MAX:
                continue
            chave = self._chave_cache(motor, voz, velocidade, tom, texto)
            if chave in self._cache:
                continue
            if chave in self._em_andamento:  # o bot já pediu este pedaço: o próximo espera essa síntese
                anterior = self._em_andamento[chave]
                continue
            anterior = self._agendar(chave, usuario, motor, voz, texto, velocidade, tom, depois=anterior)
            tarefas.append(anterior)
        if tarefas:
            vigia = loop.create_task(self._vigiar_presintese(tarefas))
            self._presinteses.add(vigia)
            vigia.add_done_callback(self._presinteses.discard)
            log.info("voz %s/%s: pré-síntese de %d pedaço(s) agendada", motor, voz, len(tarefas))
        return len(tarefas)

    @staticmethod
    async def _vigiar_presintese(tarefas: list[asyncio.Task]) -> None:
        """Recolhe o resultado da pré-síntese. Nunca levanta: quem espera o pedaço recebe o erro dele."""
        for tarefa in tarefas:
            try:
                await asyncio.shield(tarefa)
            except VozErro as erro:
                log.info("pré-síntese não saiu (%s): %s", erro.codigo, erro.mensagem)
            except Exception as erro:  # noqa: BLE001 - a pré-síntese é um atalho; o erro vai para o log
                log.warning("pré-síntese falhou: %s", erro)

    async def aquecer(self, motor: str, voz: str) -> float | None:
        """Cartão 274: carrega o modelo e faz uma síntese descartável, para a 1ª narração depois do deploy
        não pagar import + carga. Sem cota, sem cache e sem download: só aquece motor local já baixado.
        Devolve os segundos gastos, ou None quando não há o que aquecer ou a síntese falhou."""
        if motor not in ("kokoro", "piper") or voz not in MOTORES[motor]["vozes"]:
            return None
        if not instalado(motor) or not self.pronto(motor, voz):
            return None
        funcao = self._kokoro_sintetizar if motor == "kokoro" else self._piper_sintetizar
        inicio = time.monotonic()
        try:
            async with self._cpu:
                await asyncio.to_thread(funcao, "Olá.", voz, 1.0)
        except Exception as erro:  # noqa: BLE001 - aquecer é opcional: o 1º pedido carrega, como antes
            log.warning("voz %s/%s: aquecimento falhou: %s", motor, voz, erro)
            return None
        segundos = time.monotonic() - inicio
        log.info("voz %s/%s: aquecida no boot em %.2fs", motor, voz, segundos)
        return segundos

    def publico(self) -> list[dict]:
        motores = []
        for motor_id, motor in MOTORES.items():
            vozes = [{"id": vid, "nome": texto_visivel(nome) or "Voz", "pronta": motor_id == "edge" or self.pronto(motor_id, vid)}
                     for vid, nome in motor["vozes"].items()]
            motores.append({"id": motor_id, "nome": texto_visivel(motor["nome"]) or "Vozes do jogo", "instalado": instalado(motor_id), "vozes": vozes})
        return motores
