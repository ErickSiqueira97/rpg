"""Cartão 329: o narrador perde o fio entre turnos (290/296 reaberto pelo veredito do trio).

Caso do Bambu (lote #622, Livro-caixa do Mercado de Sal, solo): na abertura e depois de "Pergunto a Tico, com calma,
o que ele viu quando deixou o cofre aberto e quem passou por aqui.". O que se prova aqui é o que o narrador RECEBE no
turno seguinte, pelo caminho real (API, banco, montagem do contexto): o fim da cena anterior, onde ela parou, tem de
estar no pacote. Na main ele não estava: a cena gravada começa pelas linhas do motor e o histórico guardava só o
começo de cada mensagem (180 tokens), então o fio (a última fala, o gancho) era cortado e o narrador escrevia a partir
do começo da cena anterior.
"""

from contextlib import asynccontextmanager

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.llm import Piece, fake_intent
from app.story import StoryMessage, assemble_context, initial_world, Character

FICHA = {
    "nome": "Lia", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
    "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}

FRASE_DO_BAMBU = "Pergunto a Tico, com calma, o que ele viu quando deixou o cofre aberto e quem passou por aqui."

_MERCADO = (
    "O Mercado de Sal acorda devagar: as bancas de madeira rangem sob sacos úmidos, o cheiro de peixe seco se mistura "
    "ao da cera das velas e os pregoeiros ainda bocejam entre uma oferta e outra. Os toldos pingam a garoa da noite, "
    "as balanças de cobre brilham fosco e um gato magro atravessa o corredor das especiarias sem pressa nenhuma. "
)
FIM_DA_ABERTURA = "Alguém mexeu no cofre antes do sino das seis"
FIM_DO_TURNO = "Foi um homem de luvas cinzentas, com cheiro de piche"


def _cena(paragrafos: list[str], beat: str) -> str:
    return "<narrativa>\n" + "\n\n".join(paragrafos) + "\n</narrativa>\n<estado>\n{\"beat\":\"" + beat + "\"}\n</estado>"


ABERTURA = _cena([
    _MERCADO * 2,
    "Na banca da contadoria, a mestra Odete confere o livro-caixa com o dedo, linha por linha, e franze a testa "
    "a cada soma que não fecha. Ao lado dela, o cofre de ferro está com a tampa encostada, a fechadura arranhada. " * 2,
    f"Tico, o aprendiz, se aproxima de você sem que a mestra veja e sussurra: — {FIM_DA_ABERTURA}.",
], "Odete confere o livro-caixa; Tico diz que alguém mexeu no cofre.")

RESPOSTA_DE_TICO = _cena([
    "Tico olha para os lados antes de responder, as mãos enfiadas nos bolsos do avental. " + _MERCADO,
    "Ele conta que saiu para buscar água na fonte e deixou a tampa só encostada, por pressa, e que quando voltou a "
    "fechadura já estava riscada e o livro fora do lugar. " * 2,
    f"— {FIM_DO_TURNO} — diz Tico, baixinho. — Ele saiu pela porta dos fundos, para o cais.",
], "Tico conta que viu um homem de luvas cinzentas sair pelos fundos.")


class _Gravador:
    """Gateway falso ao vivo que guarda as mensagens de cada narração (o pacote que o narrador recebe)."""

    suporta_ao_vivo = True

    def __init__(self, narracoes):
        self.narracoes = list(narracoes)
        self.pacotes: list[list[dict]] = []

    async def stream(self, route, messages, *, expect="prose", temperature=None, live=False):
        if expect == "json":
            yield Piece(text=fake_intent([{"content": "conversa"}]), model="fake")
            return
        self.pacotes.append(messages)
        yield Piece(text=self.narracoes.pop(0) if len(self.narracoes) > 1 else self.narracoes[0], model="fake")


@asynccontextmanager
async def _livro_caixa(tmp_path, gateway):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="basic")
    app = create_app(settings, gateway=gateway)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as client:
        conta = await client.post("/api/cadastro", json={"usuario": "bambu1", "senha": "segredo1"})
        headers = {"Authorization": "Bearer " + conta.json()["token"], "Accept": "application/json"}
        pid = (await client.post("/api/personagens", headers=headers, json=FICHA)).json()["id"]
        sid = (await client.post("/api/sagas", headers=headers,
                                 json={"personagemId": pid, "roteiroId": "livro-do-sal"})).json()["id"]
        try:
            yield app, client, headers, sid
        finally:
            app.state.store.close()


def _historico(pacote: list[dict]) -> str:
    """O histórico do pacote: as mensagens entre o bloco canônico (sistema + ficha/mundo) e a ação do turno."""
    return "\n".join(m["content"] for m in pacote[2:-1])


@pytest.mark.asyncio
async def test_o_narrador_recebe_o_fim_da_abertura_e_o_fim_da_resposta_de_tico(tmp_path):
    gateway = _Gravador([ABERTURA, RESPOSTA_DE_TICO, RESPOSTA_DE_TICO])
    async with _livro_caixa(tmp_path, gateway) as (app, client, headers, sid):
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        assert r.status_code == 200, r.text
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": FRASE_DO_BAMBU})
        assert r.status_code == 200, r.text
        # O 1º turno depois da abertura: o narrador precisa saber onde a abertura parou (a fala de Tico).
        assert FIM_DA_ABERTURA in _historico(gateway.pacotes[1])
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers,
                              json={"texto": "Pergunto à mestra Odete se ela conhece alguém assim."})
        assert r.status_code == 200, r.text
        historico = _historico(gateway.pacotes[2])
        # O turno seguinte: o que Tico respondeu (o fim da cena) e o que o jogador declarou.
        assert FIM_DO_TURNO in historico
        assert FRASE_DO_BAMBU in historico


def _heroi():
    attrs = {n: 10 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}
    return Character("c", "u", "Lia", "Porto", "cacador", "", attrs, {})


def test_linhas_do_motor_no_topo_nao_tomam_o_lugar_da_cena():
    """A cena gravada começa pelas linhas do motor (teste, dano, escolha). Elas já estão no estado do turno; no
    histórico, o que conta é a prosa, e o fim dela."""
    linhas = "\n".join(f"Teste de Persuasão {i}: d20 (14) + 3 = 17 contra CD 13 — sucesso." for i in range(8))
    prosa = ("Tico respira fundo. " * 40) + FIM_DO_TURNO + "."
    recentes = [StoryMessage("player", FRASE_DO_BAMBU), StoryMessage("narrator", linhas + "\n\n" + prosa)]
    pacote = assemble_context(character=_heroi(), world=initial_world(_heroi()), summary="", recent=recentes,
                              action="ajo", max_recent=4, max_context_tokens=2800, summary_max_tokens=300,
                              message_max_tokens=180, history_max_tokens=600)
    historico = _historico(pacote.messages)
    assert FIM_DO_TURNO in historico
    assert "d20 (14)" not in historico
    assert FRASE_DO_BAMBU in historico


def test_corte_da_cena_comeca_numa_frase_e_o_do_jogador_guarda_o_comeco():
    from app.story import _clip_message

    curta = "Tico aponta para o cais."
    assert _clip_message(curta, 180, fim=True) == curta  # cabe: vai inteira, com as linhas do motor se houver
    cena = "Primeira frase longa do mercado. " * 40 + "Tico some na multidão."
    cortada = _clip_message(cena, 50, fim=True)
    assert cortada.startswith("…Primeira frase") and cortada.endswith("Tico some na multidão.")
    assert len(cortada) <= 200
    fala = "Eu procuro o homem de luvas cinzentas no cais. " * 30
    assert _clip_message(fala, 50).startswith("Eu procuro o homem")


@pytest.mark.asyncio
async def test_429_fim_da_cena_sobrevive_tres_reservas_seguidas(tmp_path):
    from app.llm_erros import NarratorUnavailable

    class Carga(_Gravador):
        indisponivel = False

        async def stream(self, route, messages, *, expect="prose", temperature=None, live=False):
            if self.indisponivel:
                if expect == "json":
                    yield Piece(text=fake_intent([{"content": "escondo"}]), model="fake")
                    return
                raise NarratorUnavailable("limite simulado", reason="rate_limit")
            async for item in super().stream(route, messages, expect=expect):
                yield item

    gateway = Carga([ABERTURA, RESPOSTA_DE_TICO, RESPOSTA_DE_TICO])
    async with _livro_caixa(tmp_path, gateway) as (app, client, headers, sid):
        async def turno(**dados):
            r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json=dados)
            assert r.status_code == 200, r.text[:300]
            return r.json()

        await turno(abertura=True)
        await turno(texto=FRASE_DO_BAMBU)
        gateway.indisponivel = True
        for lugar in ("banca", "pilha de sacos", "carroça"):
            dados = await turno(texto=f"Me escondo atrás da {lugar}.")
            assert dados["provedor"] == "motor"
            assert "cenaAntesDaReserva" not in dados["mundo"]
        gateway.indisponivel = False
        await turno(texto="Olho ao redor com atenção.")
        assert FIM_DO_TURNO in _historico(gateway.pacotes[-1])
        assert "carroça" in _historico(gateway.pacotes[-1])
        assert len(gateway.pacotes) == 3
        await turno(texto="Pergunto a Odete sobre a chave.")
        assert "Olho ao redor com atenção." in _historico(gateway.pacotes[-1])
