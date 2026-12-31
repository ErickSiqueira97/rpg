"""Cartão 366 (Nota 91 · Estabilidade, resto): teste de carga nos provedores grátis e rota de reserva.

- O teste de carga sobe o app com o roteador de verdade e provedores SIMULADOS com os limites das contas grátis
  (app/carga_provedores.py). Nenhuma chamada sai para a rede.
- Rota de reserva (NARRADOR_ROTA_RESERVA=paga): quando todo o pool grátis limita (429 ou em pausa), o turno vai
  para a rota paga (LLM_PAID_*), até NARRADOR_ROTA_RESERVA_POR_DIA turnos por dia. Desligada por padrão: gasta
  dinheiro, então quem liga é o dono do jogo. Desligada, nada muda: o turno sem dado rolado é recusado com o
  aviso de narrador no limite e o turno com dado rolado fecha com a narração de reserva do motor.
"""

import time
from pathlib import Path

import pytest

from app.carga_provedores import (
    CHAVE_PAGA_FALSA,
    PAGO_SIMULADO,
    ProvedoresSimulados,
    settings_da_carga,
    simular_provedores,
)
from app.config import load_settings
from app.llm_erros import NarratorUnavailable
from app.llm_gateway import LiteLLMGateway
from app.llm_provedores import build_spec

POOL = ("gpt-oss", "flash-lite", "qwen3-30b")
MENSAGENS = [{"role": "system", "content": "Você narra."}, {"role": "user", "content": "Observo a névoa."}]


def _reserva(**extra):
    base = dict(paid_api_key=CHAVE_PAGA_FALSA, paid_model=PAGO_SIMULADO, narrador_rota_reserva="paga",
                narrador_rota_reserva_por_dia=100)
    base.update(extra)
    return base


def _gateway(provedores, **extra):
    settings = settings_da_carga(":memory:", 1, **extra)
    return LiteLLMGateway(build_spec(settings), settings, complete=provedores)


async def _narrar(gateway):
    pedacos = [p async for p in gateway.stream("free", MENSAGENS, live=True, prazo=time.monotonic() + 20)]
    return "".join(p.text for p in pedacos if not p.reset)


# ------------------------------------------------------------------ rota de reserva no roteador


@pytest.mark.asyncio
async def test_pool_gratis_esgotado_sem_rota_de_reserva_recusa_e_nao_chama_a_rota_paga():
    provedores = ProvedoresSimulados(esgotados=POOL)
    gateway = _gateway(provedores, paid_api_key=CHAVE_PAGA_FALSA, paid_model=PAGO_SIMULADO)
    with pytest.raises(NarratorUnavailable):
        await _narrar(gateway)
    assert provedores.chamadas[PAGO_SIMULADO] == 0


@pytest.mark.asyncio
async def test_pool_gratis_esgotado_com_rota_de_reserva_narra_pela_rota_paga():
    provedores = ProvedoresSimulados(esgotados=POOL)
    gateway = _gateway(provedores, **_reserva())
    texto = await _narrar(gateway)
    assert "névoa" in texto
    assert provedores.chamadas[PAGO_SIMULADO] == 1
    # Os grátis foram tentados antes: a rota paga é só a reserva.
    assert sum(n for m, n in provedores.chamadas.items() if m != PAGO_SIMULADO) >= 1


@pytest.mark.asyncio
async def test_pool_em_pausa_vai_direto_para_a_rota_de_reserva_sem_chamar_os_gratis_de_novo():
    provedores = ProvedoresSimulados(esgotados=POOL)
    gateway = _gateway(provedores, **_reserva())
    await _narrar(gateway)  # os 429 deixam os slots grátis em pausa
    gratis_antes = sum(n for m, n in provedores.chamadas.items() if m != PAGO_SIMULADO)
    await _narrar(gateway)
    gratis_depois = sum(n for m, n in provedores.chamadas.items() if m != PAGO_SIMULADO)
    assert gratis_depois == gratis_antes
    assert provedores.chamadas[PAGO_SIMULADO] == 2
    # Com a reserva livre, o narrador não trata o turno como "sem provedor livre" (fila de vagas continua valendo).
    assert gateway.provedores_livres("free") >= 1


@pytest.mark.asyncio
async def test_rota_de_reserva_respeita_o_teto_do_dia():
    provedores = ProvedoresSimulados(esgotados=POOL)
    gateway = _gateway(provedores, **_reserva(narrador_rota_reserva_por_dia=2))
    await _narrar(gateway)
    await _narrar(gateway)
    with pytest.raises(NarratorUnavailable) as erro:
        await _narrar(gateway)
    assert "limite" in str(erro.value)
    assert provedores.chamadas[PAGO_SIMULADO] == 2
    assert gateway.provedores_livres("free") == 0


@pytest.mark.asyncio
async def test_rota_de_reserva_nao_entra_quando_o_grati_falha_por_outro_motivo():
    class Fora(Exception):
        status_code = 503

    chamadas = []

    async def complete(**kw):
        chamadas.append(kw["model"])
        raise Fora("ServiceUnavailable: overloaded")

    settings = settings_da_carga(":memory:", 1, **_reserva())
    gateway = LiteLLMGateway(build_spec(settings), settings, complete=complete)
    with pytest.raises(NarratorUnavailable):
        await _narrar(gateway)
    assert PAGO_SIMULADO not in chamadas


@pytest.mark.asyncio
async def test_rota_de_reserva_sem_chave_paga_fica_desligada():
    provedores = ProvedoresSimulados(esgotados=POOL)
    gateway = _gateway(provedores, narrador_rota_reserva="paga")
    with pytest.raises(NarratorUnavailable):
        await _narrar(gateway)
    assert provedores.chamadas[PAGO_SIMULADO] == 0


def test_variaveis_da_rota_de_reserva_vem_do_ambiente_e_estao_documentadas():
    padrao = load_settings({})
    assert padrao.narrador_rota_reserva == ""
    assert padrao.narrador_rota_reserva_por_dia == 100
    lida = load_settings({"NARRADOR_ROTA_RESERVA": "paga", "NARRADOR_ROTA_RESERVA_POR_DIA": "40"})
    assert lida.narrador_rota_reserva == "paga"
    assert lida.narrador_rota_reserva_por_dia == 40
    raiz = Path(__file__).resolve().parent.parent
    for arquivo in (".env.example", "README.md"):
        texto = (raiz / arquivo).read_text(encoding="utf-8")
        assert "NARRADOR_ROTA_RESERVA=" in texto or "NARRADOR_ROTA_RESERVA`" in texto
        assert "NARRADOR_ROTA_RESERVA_POR_DIA" in texto


# ------------------------------------------------------------------ teste de carga com os provedores simulados


@pytest.mark.asyncio
async def test_carga_com_provedores_simulados_trinta_jogadores(tmp_path):
    """30 jogadores ao mesmo tempo, abertura e 2 ações, com o roteador e a fila reais. Cada turno termina
    narrado pela IA, pela reserva do motor ou recusado com o aviso de limite; nada quebra, e a fila não insiste
    num slot que já respondeu 429."""
    provedores = ProvedoresSimulados()
    resultado = await simular_provedores(30, database_path=str(tmp_path / "carga.sqlite"), provedores=provedores)
    assert resultado.outras_falhas == 0, resultado.falhas[:5]
    assert resultado.turnos == resultado.pela_ia + resultado.pela_reserva + resultado.recusados
    assert resultado.pela_ia >= 30
    assert all(n <= 2 for n in resultado.cotas.values()), resultado.cotas
    assert resultado.p95_ms < 30_000


@pytest.mark.asyncio
async def test_carga_acima_da_capacidade_gratis_com_rota_de_reserva_nao_recusa_ninguem(tmp_path):
    provedores = ProvedoresSimulados()
    resultado = await simular_provedores(60, database_path=str(tmp_path / "carga.sqlite"), provedores=provedores,
                                         **_reserva(narrador_rota_reserva_por_dia=500))
    assert resultado.outras_falhas == 0, resultado.falhas[:5]
    assert resultado.recusados == 0
    assert resultado.pela_reserva == 0
    assert resultado.chamadas.get(PAGO_SIMULADO, 0) > 0
    # A rota paga só entra depois do pool grátis: os grátis continuam levando a maior parte possível.
    gratis = sum(n for m, n in resultado.chamadas.items() if m != PAGO_SIMULADO)
    assert gratis >= 60


# ------------------------------------------------------------------ o que o teste de carga achou no banco


def test_ler_ficha_que_precisa_de_ajuste_grava_dentro_da_trava_do_banco(tmp_path):
    """A carga de 100 jogadores derrubava, de vez em quando, um cadastro com "cannot commit - no transaction is
    active": ler uma ficha nova (sem a semente do Chamado do Poço) gravava o ajuste FORA da trava do banco, e o
    commit dela fechava a transação de outra requisição no meio. A gravação agora espera a trava."""
    import threading

    from app.db import Store

    store = Store(str(tmp_path / "trava.sqlite"))
    user, _token = store.create_user("trava_teste", "segredo", 1, 7)
    atributos = {"forca": 12, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 10, "essencia": 12}
    character = store.create_character(user.id, "Lia", "Porto", "Errante", "", atributos, 1, {"escala": "5e"})
    with store._lock:
        row = store._db.execute("SELECT * FROM characters WHERE id = ?", (character.id,)).fetchone()

    segurando = threading.Event()
    soltar = threading.Event()

    def outra_requisicao():
        with store._lock:
            segurando.set()
            soltar.wait(5)

    dona = threading.Thread(target=outra_requisicao)
    dona.start()
    segurando.wait(5)
    lida = []
    leitura = threading.Thread(target=lambda: lida.append(store._character(row)))
    leitura.start()
    leitura.join(0.5)
    gravou_sem_trava = not leitura.is_alive()
    soltar.set()
    dona.join(5)
    leitura.join(5)
    store.close()
    assert not gravou_sem_trava
    assert lida and lida[0].sheet.get("chamadoSemente") == character.id
