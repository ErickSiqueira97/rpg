"""Cartão 271: os chips de Ação/Bônus/Reação animam ao gastar (Plano de Animação da casa).

O motor zera os três recursos a cada mensagem (app/engine/turno.py), então dois ataques seguidos deixam a Ação
"usada" nas duas respostas. Para o cliente saber que a resposta trouxe um gasto NOVO, o servidor conta as rodadas
(world["rodadaDoTurno"]). A tela mostra o estado final primeiro (chip gasto legível sem animação) e só então carimba
(static/animar.js, gasto: scale/opacity, desligado em movimento reduzido e interrompido pelo toque). A regra do diff e
a animação estão em tests/js/cartao271-chips-gasto.test.mjs; as 3 réguas foram provadas fora do repositório
(provas-cartao271/).
"""

import json
import re
from pathlib import Path

from app.engine import turno
from app.engine.npcs import mundo_publico
from test_fase1_combate import ATAQUE, _cacador, _mundo, _turno

STATIC = Path(__file__).resolve().parent.parent / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def _trecho(js: str, nome: str) -> str:
    return re.search(r"function " + nome + r"\([\s\S]+?\n}", js).group(0)


def test_zerar_conta_a_rodada():
    world: dict = {}
    turno.zerar(world)
    assert world["rodadaDoTurno"] == 1
    turno.gastar(world, "acao", "ataque")
    turno.zerar(world)
    assert world["rodadaDoTurno"] == 2
    assert not turno.usado(world, "acao")


def test_dois_ataques_seguidos_abrem_duas_rodadas_e_o_cliente_ve_o_numero():
    heroi = _cacador()
    primeiro = _turno(heroi, _mundo(), "Ataco o lobo", ATAQUE, seed="r1")
    segundo = _turno(heroi, primeiro["mundo"], "Ataco o lobo", ATAQUE, seed="r2")
    assert turno.usado(primeiro["mundo"], "acao") and turno.usado(segundo["mundo"], "acao")
    assert segundo["mundo"]["rodadaDoTurno"] == primeiro["mundo"]["rodadaDoTurno"] + 1
    publico = mundo_publico(json.loads(json.dumps(segundo["mundo"])))
    assert publico["rodadaDoTurno"] == segundo["mundo"]["rodadaDoTurno"]
    # O formato dos recursos não muda (test_fase1_combate.test_mundo_publico_tem_recursos_do_turno).
    assert set(publico["turno"]) == {"acao", "bonus", "reacao"}


def test_resposta_sem_rodada_nao_conta_rodada():
    # Recusa que não abre rodada (pergaminho fora da mochila): nada foi gasto, o chip não pode pulsar.
    heroi = _cacador()
    primeiro = _turno(heroi, _mundo(), "Ataco o lobo", ATAQUE, seed="sr")
    recusa = _turno(heroi, primeiro["mundo"], "Leio o pergaminho Dragão do Trovão", seed="sr2")
    assert recusa.get("semRodada"), recusa["linhas"]
    assert recusa["mundo"]["rodadaDoTurno"] == primeiro["mundo"]["rodadaDoTurno"]


def test_chip_mantem_o_estado_do_servidor():
    # Estado primeiro: data-usada e a palavra continuam no chip; o carimbo (static/animar.js) é só por cima.
    recursos = _trecho(_ler("app.js"), "recursosDoTurno")
    assert 'item.dataset.usada = chip.usada ? "true" : "false"' in recursos
    assert 'nome + " · " + estado' in recursos


def test_carimbo_fica_fora_da_primeira_tela():
    # O teto da primeira tela (test_peso_do_front) tinha 30 B de folga: a lógica mora no animar.js (baixa com a missão).
    animar = _ler("animar.js")
    assert "gasto, encerrarTodas };" in animar
    assert 'ANIMAR_JS = "/static/animar.js?v=4"' in _ler("app.js")
    css = _ler("gravura.css")
    assert "turno-gasto" not in css and "data-gasto-agora" not in css


def test_chip_gasto_e_obvio_sem_animacao():
    # A regra mora no hud-missao.css (baixa com a saga, antes do primeiro gasto): depois do merge com a main, a primeira
    # tela não tinha folga para ela (test_peso_do_front). Não pode voltar para o gravura.css.
    assert 'turno-recurso[data-usada="true"]' not in _ler("gravura.css")
    # Mexeu no hud-missao.css, sobe o pin (cache de 1 ano): o v=5 é o da main (#648).
    assert 'HUD_MISSAO_CSS = "/static/hud-missao.css?v=10"' in _ler("app.js")
    css = _ler("hud-missao.css")
    regra = re.search(r':is\(#jogo, #grupo-partida, #torre\) \.turno-recursos \.turno-recurso\[data-usada="true"\] \{([^}]+)\}', css).group(1)
    # Antes, o usado só trocava sépia por tinta e ficava MAIS forte que o livre. Agora: borda tracejada (na cor do texto)
    # e o tom claro da sépia (#765a3d sobre o papel #eee2c6, contraste AA); o livre segue sólido.
    assert "border: 1px dashed;" in regra
    assert "color: var(--sepia-claro)" in regra
    assert "var(--tinta" not in regra
