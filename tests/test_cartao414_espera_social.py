"""Cartão 414 (QA): na Caverna dos Cogumelos Cantores, uma falha em convencer os aldeões trancava a missão por 24 h.

"Convenço os aldeões a sair da gruta" falhava uma vez e, daí em diante, todo teste social da missão respondia
"Influenciar recusado: aguarde 24 horas". O passo "Os aldeões encantados despertados" (crédito do motor) ficava 0/1,
enquanto a narração seguia contando os aldeões saindo. O alvo vazio virava a chave "npc", então a espera travava
também Ivo e a Madre. A espera vinha antes das regras da própria missão para a falha repetida (a mesma frase não
rola de novo; a terceira falha seguida no ponto passa com custo), e trancava sem essas tentativas se esgotarem.

Agora a espera de 24 h vale fora das missões (e depois que a missão termina); dentro dela, valem as regras do ponto.
Sem rede e sem IA: o motor direto e a API com o narrador roteirizado."""

from __future__ import annotations

import httpx
import pytest

from app.config import Settings
from app.engine import acao_testes, falha_repetida
from app.engine.resolve import resolve_action
from app.factory import create_app
from app.missions import CATALOG
from app.story import initial_world
from tests.test_cartao358_cogumelos import MISSAO, PASSOS_INTEIROS
from tests.test_geada_conclusao import NarradorRoteirizado, _heroi

BEIRA = "Beira do lago luminoso"
SOCIAL = {"tipo": "pericia", "pericia": "persuasao", "atributo": "essencia", "intencao": "influenciar",
          "dificuldade": "medio"}
TENTATIVAS = [
    "Convenço os aldeões a sair da gruta comigo.",
    "Persuado os aldeões: as famílias esperam por eles em Brejo Claro.",
    "Convenço os aldeões com calma, prometendo que Nena vai cantar para eles em casa.",
]


@pytest.fixture
def dados(monkeypatch):
    """Os d20 dos testes do motor, na ordem; o teste lê quantos foram rolados."""
    fila: list[int] = []
    rolados: list[int] = []

    def rolar(sheet, rng, vantagem, desvantagem):
        d = fila.pop(0) if fila else 10
        rolados.append(d)
        return [d], d, "normal"

    monkeypatch.setattr(acao_testes, "_roll_d20_for", rolar)
    return fila, rolados


def _beira() -> dict:
    world = initial_world(_heroi(), CATALOG[MISSAO])
    world["local"] = BEIRA
    world["progressoConclusao"].update({"bocaDaGruta": True, "esporosDaEntrada": True})
    return world


def _agir(world: dict, texto: str, n: int, now: int = 1_000_000) -> dict:
    res = resolve_action(character=_heroi(), world=world, action=texto, intent=dict(SOCIAL), seed=f"c414|{n}",
                         mode="missao", profile="normal", abertura=False, now=now)
    return res


def _recusou(res: dict) -> bool:
    return "aguarde 24 horas" in " ".join(res["linhas"])


def test_na_missao_a_falha_social_nao_tranca_a_proxima_tentativa(dados):
    fila, rolados = dados
    fila.extend([2, 18])
    world = _beira()
    a = _agir(world, TENTATIVAS[0], 1)
    assert a["rolagem"]["resultado"] == "falha"
    assert not a["mundo"].get("influenciarBloqueado")
    b = _agir(a["mundo"], TENTATIVAS[1], 2)
    assert not _recusou(b), b["linhas"]
    assert rolados == [2, 18] and b["rolagem"]["resultado"] == "sucesso"


def test_na_missao_a_terceira_falha_social_no_ponto_passa_com_custo(dados):
    """A regra da missão para a falha repetida (cartão 312) volta a alcançar o passo social: antes, a espera de 24 h
    recusava a segunda tentativa e a conta do ponto nunca chegava a 3."""
    fila, rolados = dados
    fila.extend([2, 2, 2])
    world = _beira()
    for n, texto in enumerate(TENTATIVAS):
        res = _agir(world, texto, n)
        assert not _recusou(res), res["linhas"]
        world = res["mundo"]
    assert len(rolados) == falha_repetida.FALHAS_PARA_AVANCAR
    assert res["rolagem"].get("comCusto") is True
    assert any("a história anda" in linha for linha in res["linhas"])


def test_fora_de_missao_a_espera_de_24h_continua(dados):
    fila, rolados = dados
    fila.extend([2, 18])
    world = initial_world(_heroi())  # história livre, sem roteiro
    world["npcs"] = [{"nome": "Severina", "papel": "guardiã", "presente": True}]
    intent = {**SOCIAL, "alvo": "Severina"}
    a = resolve_action(character=_heroi(), world=world, action="Convenço a Severina a abrir o arquivo", intent=dict(intent),
                       seed="livre|1", mode="missao", profile="normal", abertura=False, now=1_000_000)
    assert a["rolagem"]["resultado"] == "falha" and a["mundo"]["influenciarBloqueado"]
    b = resolve_action(character=_heroi(), world=a["mundo"], action="Peço de novo à Severina que abra o arquivo",
                       intent=dict(intent), seed="livre|2", mode="missao", profile="normal", abertura=False,
                       now=1_000_000 + 3600)
    assert _recusou(b) and rolados == [2]


def test_missao_encerrada_volta_a_ter_a_espera():
    world = _beira()
    world["objetivoStatus"] = "concluida"
    assert acao_testes._espera_social_vale(world)
    assert not acao_testes._espera_social_vale(_beira())


@pytest.fixture
def d20(monkeypatch):
    """O d20 do servidor fixo no valor da vez (o resto dos dados no máximo), como no teste do cartão 358."""
    from app.engine import rng

    valor = {"d20": 15}
    original = rng._Gerador.randint

    def fixo(self, a, b):
        original(self, a, b)
        v = valor["d20"] if (a, b) == (1, 20) else b
        registro = rng._REGISTRO.get()
        if registro:
            registro[-1]["valor"] = v
        return v

    monkeypatch.setattr(rng._Gerador, "randint", fixo)
    return valor


@pytest.mark.asyncio
async def test_a_caverna_segue_depois_de_falhar_com_os_aldeoes(tmp_path, d20):
    """O caso do QA pela API: falha com os aldeões e, no turno seguinte, outra abordagem. Na main c6ebd12 a segunda
    tentativa sai "Influenciar recusado: aguarde 24 horas" e o marco fica 0/1 (a narração conta os aldeões saindo)."""
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado(PASSOS_INTEIROS)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "qa414", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Alexandrina", "origem": "Porto", "arquetipo": "Errante", "conceito": "andarilha do brejo",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": MISSAO})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(corpo):
            r = await client.post(url, headers=h, json=corpo if isinstance(corpo, dict) else {"texto": corpo})
            assert r.status_code == 200, r.text
            return r.json()

        def seguir(mundo):
            return next(n["acao"]["texto"] for n in mundo["mapa"]["nos"] if (n.get("acao") or {}).get("tipo") == "seguir")

        mundo = (await agir({"abertura": True}))["mundo"]
        mundo = (await agir(seguir(mundo)))["mundo"]
        mundo = (await agir("ataco golpe direto"))["mundo"]
        mundo = (await agir(seguir(mundo)))["mundo"]
        assert mundo["local"] == BEIRA
        await agir("Sento com os aldeões, canto junto e ouço a melodia até o fim.")
        d20["d20"] = 2
        falha = await agir(TENTATIVAS[0])
        assert "falha" in falha["narrativa"] and not falha["mundo"]["progressoConclusao"]["aldeoesEncantados"]
        d20["d20"] = 15
        segunda = await agir(TENTATIVAS[2])
        assert "aguarde 24 horas" not in segunda["narrativa"]
        assert "sucesso" in segunda["narrativa"]
        assert segunda["mundo"]["progressoConclusao"]["aldeoesEncantados"] is True
    app.state.store.close()
