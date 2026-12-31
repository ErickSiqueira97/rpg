"""Latência da voz do bot do Discord (bot-discord/narracao.py e frases.py), sem Discord nem rede.

Relato do Erick (25/12, ao vivo): a 1ª narração levou ~10 s para começar a falar e a 2ª ~5 s. O pipeline era
todo em fila indiana: o ``!narrar`` só acompanhava a mesa depois de a frase de chegada sintetizar, as frases de
uma narração sintetizavam uma por vez e a mesa só era consultada de novo depois do intervalo cheio. Aqui a voz
é um falso controlado por eventos: cada frase termina quando o teste manda, na ordem que o teste quiser.
"""

import asyncio
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bot-discord"))
from frases import PEDACO_MIN, PRIMEIRA_LONGA, frases_para_falar, partir_inicio  # noqa: E402
from narracao import FRASE_DE_CHEGADA, PARALELAS, JogoErro, Narracao  # noqa: E402

sys.path.pop(0)


class VozNaMao:
    """O jogo com a voz segurada: ``falar`` só devolve quando o teste solta a frase (``soltar``)."""

    def __init__(self, mensagens: list[dict] | None = None):
        self.mensagens = list(mensagens or [])
        self.pedidas: list[str] = []
        self.soltas: dict[str, asyncio.Event] = {}
        self.ao_mesmo_tempo = 0
        self.pico = 0
        self.consultas: list[int] = []

    def _evento(self, texto: str) -> asyncio.Event:
        return self.soltas.setdefault(texto, asyncio.Event())

    def soltar(self, *textos: str) -> None:
        for texto in textos:
            self._evento(texto).set()

    async def narracoes_novas(self, mesa_id: str, desde: int):
        self.consultas.append(desde)
        novas = [m for m in self.mensagens if m["id"] > desde]
        return novas, (novas[-1]["id"] if novas else desde)

    async def falar(self, texto: str) -> bytes:
        self.pedidas.append(texto)
        self.ao_mesmo_tempo += 1
        self.pico = max(self.pico, self.ao_mesmo_tempo)
        try:
            await self._evento(texto).wait()
        finally:
            self.ao_mesmo_tempo -= 1
        return b"ID3" + texto.encode()


def _na_fila(narracao: Narracao) -> list[str]:
    audios = []
    while not narracao.fila.empty():
        caminho = Path(narracao.fila.get_nowait())
        audios.append(caminho.read_bytes().removeprefix(b"ID3").decode())
        caminho.unlink()
    return audios


async def _ate(condicao, passos: int = 200) -> None:
    """Deixa o laço rodar até a condição valer (sem relógio: só dá a vez às tarefas)."""
    for _ in range(passos):
        if condicao():
            return
        await asyncio.sleep(0)
    raise AssertionError("a condição não chegou")


async def _sem_espera(_segundos):
    await asyncio.sleep(0)


FRASES = ["A porta range.", "A sala respira poeira.", "Algo se move no escuro."]


@pytest.mark.asyncio
async def test_aquecimento_lento_nao_segura_a_primeira_narracao(tmp_path):
    """(i) Com a frase de chegada presa, a 1ª narração já é lida e sintetizada; entra na fila logo depois dela."""
    jogo = VozNaMao([{"id": 7, "texto": FRASES[0]}])
    narracao = Narracao(jogo, tmp_path, esperar=_sem_espera)
    narracao.mesa_id, narracao.narrando = "mesa", True
    aquecimento, acompanhamento = narracao.comecar(intervalo=60)

    await _ate(lambda: FRASES[0] in jogo.pedidas)  # a narração já está na voz, com a chegada ainda presa
    assert jogo.pedidas == [FRASE_DE_CHEGADA, FRASES[0]] and not aquecimento.done()
    jogo.soltar(FRASES[0])
    await _ate(lambda: jogo.ao_mesmo_tempo == 1)  # a narração pronta; só a chegada segue na voz
    for _ in range(20):
        await asyncio.sleep(0)
    assert narracao.fila.empty() and narracao.ultimo_id == 0  # pronta, mas esperando a chegada entrar

    jogo.soltar(FRASE_DE_CHEGADA)
    assert await aquecimento is None
    assert _na_fila(narracao) == [FRASE_DE_CHEGADA, FRASES[0]]  # a chegada toca primeiro
    narracao.narrando = False
    acompanhamento.cancel()


@pytest.mark.asyncio
async def test_aquecimento_que_falha_libera_a_narracao(tmp_path):
    jogo = VozNaMao([{"id": 3, "texto": FRASES[0]}])

    async def voz_recusa_a_chegada(texto, falar=jogo.falar):
        if texto == FRASE_DE_CHEGADA:
            raise JogoErro("voz respondeu 429", 429, passageiro=False)
        return await falar(texto)

    jogo.falar = voz_recusa_a_chegada
    narracao = Narracao(jogo, tmp_path, esperar=_sem_espera)
    narracao.mesa_id, narracao.narrando = "mesa", True
    aquecimento, acompanhamento = narracao.comecar(intervalo=60)
    jogo.soltar(FRASES[0])
    assert "429" in await aquecimento
    await _ate(lambda: not narracao.fila.empty())
    assert _na_fila(narracao) == [FRASES[0]]
    narracao.narrando = False
    acompanhamento.cancel()


@pytest.mark.asyncio
async def test_frases_sintetizam_em_paralelo_limitado_e_entram_na_ordem(tmp_path):
    """(ii) Até PARALELAS por vez; a 2ª fica pronta antes da 1ª e mesmo assim entra depois dela; a 1ª entra
    assim que fica pronta, sem esperar as irmãs."""
    jogo = VozNaMao([{"id": 1, "texto": " ".join(FRASES)}])
    narracao = Narracao(jogo, tmp_path, esperar=_sem_espera)
    narracao.mesa_id, narracao.narrando = "mesa", True
    passada = asyncio.create_task(narracao.uma_passada())

    await _ate(lambda: len(jogo.pedidas) == PARALELAS)
    assert PARALELAS == 2 and jogo.pedidas == FRASES[:2]  # a 3ª espera vaga: o servidor só faz 2 por vez
    jogo.soltar(FRASES[1])  # a 2ª termina primeiro
    await _ate(lambda: FRASES[2] in jogo.pedidas)  # a vaga dela vai para a 3ª
    assert narracao.fila.empty()  # a 2ª não passa na frente da 1ª
    jogo.soltar(FRASES[0])
    await _ate(lambda: narracao.fila.qsize() == 2)
    assert not passada.done()  # a 1ª e a 2ª já na fila enquanto a 3ª ainda sintetiza
    jogo.soltar(FRASES[2])
    assert await passada == 3
    assert _na_fila(narracao) == FRASES and jogo.pico == PARALELAS and narracao.ultimo_id == 1


@pytest.mark.asyncio
async def test_aquecimento_e_narracao_dividem_as_duas_vagas(tmp_path):
    jogo = VozNaMao([{"id": 1, "texto": " ".join(FRASES)}])
    narracao = Narracao(jogo, tmp_path, esperar=_sem_espera)
    narracao.mesa_id, narracao.narrando = "mesa", True
    aquecimento, acompanhamento = narracao.comecar(intervalo=60)
    await _ate(lambda: len(jogo.pedidas) == 2)
    for _ in range(20):
        await asyncio.sleep(0)
    assert jogo.pedidas == [FRASE_DE_CHEGADA, FRASES[0]] and jogo.pico == PARALELAS
    jogo.soltar(FRASE_DE_CHEGADA, *FRASES)
    await aquecimento
    await _ate(lambda: narracao.fila.qsize() == 4)
    assert _na_fila(narracao) == [FRASE_DE_CHEGADA, *FRASES]
    narracao.narrando = False
    acompanhamento.cancel()


@pytest.mark.asyncio
async def test_calar_no_meio_descarta_tudo_e_nao_pede_mais_voz(tmp_path):
    """(iii) O !calar no meio de uma narração longa (#441): nada mais entra na fila, nenhuma frase é pedida
    depois dele, o que já estava na fila sai e nenhum MP3 fica na pasta."""
    jogo = VozNaMao([{"id": 1, "texto": " ".join(FRASES)}, {"id": 2, "texto": "Outra cena começa."}])
    narracao = Narracao(jogo, tmp_path, esperar=_sem_espera)
    narracao.mesa_id, narracao.narrando = "mesa", True
    passada = asyncio.create_task(narracao.uma_passada())
    await _ate(lambda: len(jogo.pedidas) == 2)
    jogo.soltar(FRASES[0])
    await _ate(lambda: narracao.fila.qsize() == 1)

    await _ate(lambda: jogo.ao_mesmo_tempo == 2)  # a vaga da 1ª já foi para a 3ª
    assert jogo.pedidas == FRASES

    narracao.narrando = False  # o !calar: bot.calar() desliga, cancela as tarefas e esvazia a fila
    narracao.esvaziar()
    jogo.soltar(FRASES[1])  # a que estava sintetizando termina depois do calar
    assert await passada == 1  # só a que entrou antes do !calar
    await _ate(lambda: jogo.ao_mesmo_tempo == 0)  # a 3ª, ainda sintetizando, foi cancelada
    for _ in range(20):
        await asyncio.sleep(0)
    assert jogo.pedidas == FRASES  # nada pedido depois do !calar: a outra mensagem nunca foi à voz
    assert narracao.fila.empty() and not list(Path(tmp_path).glob("*.mp3"))
    assert narracao.ultimo_id == 0  # a narração interrompida não conta como narrada


@pytest.mark.asyncio
async def test_calar_cancelando_a_tarefa_cancela_as_sinteses(tmp_path):
    """O bot.calar() cancela o acompanhamento: as sínteses em voo daquela passada caem junto."""
    jogo = VozNaMao([{"id": 1, "texto": " ".join(FRASES)}])
    narracao = Narracao(jogo, tmp_path, esperar=_sem_espera)
    narracao.mesa_id, narracao.narrando = "mesa", True
    acompanhamento = asyncio.create_task(narracao.acompanhar(intervalo=60))
    await _ate(lambda: jogo.ao_mesmo_tempo == 2)
    narracao.narrando = False
    acompanhamento.cancel()
    with pytest.raises(asyncio.CancelledError):
        await acompanhamento
    await _ate(lambda: jogo.ao_mesmo_tempo == 0)
    assert jogo.pedidas == FRASES[:2] and narracao.fila.empty()


@pytest.mark.asyncio
async def test_depois_de_narrar_consulta_na_hora_e_mesa_quieta_espera_o_intervalo(tmp_path):
    esperas: list[float] = []
    jogo = VozNaMao([{"id": 4, "texto": FRASES[0]}])
    jogo.soltar(FRASES[0])

    async def esperar(segundos):
        esperas.append(segundos)
        if len(esperas) == 2:
            narracao.narrando = False
        await asyncio.sleep(0)

    narracao = Narracao(jogo, tmp_path, esperar=esperar)
    narracao.mesa_id, narracao.narrando = "mesa", True
    await narracao.acompanhar(intervalo=1.0)
    # 1ª consulta trouxe a narração → 2ª na hora; a 2ª e a 3ª vieram vazias → uma espera cheia depois de cada
    assert jogo.consultas == [0, 4, 4] and esperas == [1.0, 1.0]


def test_primeira_frase_longa_parte_na_primeira_pausa_natural():
    longa = ("Quando a última tocha se apaga no corredor de pedra, um vento frio sobe da escada, "
             "e você escuta, bem baixo, passos que não são seus descendo devagar.")
    assert len(longa) >= PRIMEIRA_LONGA
    partes = partir_inicio(frases_para_falar(longa + " A porta range."))
    assert partes == ["Quando a última tocha se apaga no corredor de pedra,",
                      "um vento frio sobe da escada, e você escuta, bem baixo, passos que não são seus descendo devagar.",
                      "A porta range."]
    assert " ".join(partes[:2]) == longa  # nada some nem muda: só o corte
    assert len(partes[0]) >= len(longa) // 4 and len(partes[0]) <= 0.6 * len(longa)


@pytest.mark.parametrize("texto", [
    "A porta range e a sala respira poeira.",  # curta: não vale partir
    "Sem pausa nenhuma a frase longa segue reto pelo corredor escuro até a porta que range sem parar nunca mais.",
    "Lá no fundo, a frase longa só tem a vírgula muito cedo e depois corre sem parada até o fim do corredor escuro.",
    "A frase longa corre sem parada nenhuma pelo corredor escuro e pela escada de pedra até perto do fim, aqui.",
])
def test_primeira_frase_sem_pausa_boa_fica_inteira(texto):
    assert partir_inicio(frases_para_falar(texto)) == frases_para_falar(texto)


def test_nao_corta_no_meio_de_uma_fala_entre_aspas():
    texto = ("“Fiquem atrás de mim, todos, e não toquem em nada”, diz a guarda, erguendo a lanterna "
             "para a parede coberta de runas antigas.")
    partes = partir_inicio([texto])
    assert partes == ["“Fiquem atrás de mim, todos, e não toquem em nada”,",
                      "diz a guarda, erguendo a lanterna para a parede coberta de runas antigas."]
    assert all(len(p) >= PEDACO_MIN for p in partes)


def test_so_a_primeira_frase_e_partida():
    segunda = ("Mais tarde, depois de horas de caminhada, o grupo chega à clareira onde a fogueira "
               "antiga ainda fumega entre as pedras.")
    assert partir_inicio(["Curta.", segunda]) == ["Curta.", segunda]
