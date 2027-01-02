"""Nota 91, frente Motor (auditoria jogada de 30/12): no Treino, o Enfraquecer não dava desvantagem ao instrutor.

Cada assento luta no próprio mundo e o oponente é um retrato. O golpe punha "Enfraquecido" no retrato e o mundo do
instrutor nunca sabia: ele atacava normal. Agora a condição chega ao mundo dele e vale no ataque seguinte (e só nele).
"""

import uuid
from contextlib import closing

import pytest

from app.db import Store
from app.engine.sheet import blank_sheet
from app.pvp import _sincronizar_vidas
from app.treino_patio import TreinoService

NOW = 1_800_000_000
SESSAO_DO_TESTE = "00000000-0000-0000-0000-000000000001"
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 10, "essencia": 10}


class Relogio:
    def __init__(self):
        self.t = NOW

    def __call__(self):
        return self.t


@pytest.fixture
def store(tmp_path):
    with closing(Store(str(tmp_path / "rpg.sqlite"))) as s:
        yield s


def _sentinela(store):
    user, _token = store.create_user(f"senti-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    sheet = blank_sheet("sentinela", FORTE, level=3)
    character = store.create_character(user.id, "Ícaro", "Porto", "Errante", "", dict(FORTE), NOW, sheet)

    def equipar(satchel):
        satchel["equipados"] = {"arma": {"id": "espada_longa"}}
        return {"ok": True}

    store.mutate_satchel(user.id, character.id, equipar)
    store.get_character(user.id, character.id)
    return user, character.id


def test_enfraquecer_do_heroi_da_desvantagem_ao_instrutor_no_ataque_seguinte(store, monkeypatch):
    relogio = Relogio()
    servico = TreinoService(store, relogio)
    user, cid = _sentinela(store)
    # Cartão 444: toda rolagem da sessão nasce de semente com o id dela, e o id era um uuid solto — a
    # luta inteira virava loteria a cada execução e, em ~1 de 60, o herói caía antes de acertar um
    # Enfraquecer (e PR inocente avermelhava). Com o id fixo é a MESMA luta de verdade, com os dados
    # do motor, rodando igual sempre: o Enfraquecer acerta no 3º lance e a vez seguinte é a provada.
    monkeypatch.setattr(uuid, "uuid4", lambda: uuid.UUID(SESSAO_DO_TESTE))
    sessao = servico.abrir(user, cid)
    monkeypatch.undo()
    visto = False
    for _ in range(120):
        if sessao["estado"] != "ativa":
            break
        relogio.t += 5
        antes = len(sessao["mensagens"])
        if sessao["suaVez"]:
            sessao = servico.jogar(user, sessao["id"], "atacar")
            novas = sessao["mensagens"][antes:]
            if any("Enfraquecer:" in m["texto"] for m in novas if m["papel"] == "narrador"):
                relogio.t += 5
                antes = len(sessao["mensagens"])
                sessao = servico.vez_do_adversario(user, sessao["id"])
                ataque = next(m["texto"] for m in sessao["mensagens"][antes:] if m["papel"] == "narrador" and m["assento"] == 1)
                assert "enfraquecido" in ataque.lower(), ataque
                visto = True
                break
        else:
            sessao = servico.vez_do_adversario(user, sessao["id"])
    assert visto, "o herói não acertou nenhum golpe com a espada longa"


def test_condicao_do_retrato_chega_ao_mundo_do_outro_com_uma_rodada_a_mais():
    mundo_a = {"vida": 20, "condicoes": [], "inimigos": [{"id": "oponente", "vida": 15, "condicoes": ["enfraquecido"],
                                                          "condicaoRodadas": {"enfraquecido": 1}}]}
    mundo_b = {"vida": 20, "condicoes": [], "inimigos": [{"id": "oponente", "vida": 20}]}
    estado = {"mundos": {"0": {}, "1": mundo_b}}
    _sincronizar_vidas(estado, 0, {"mundo": mundo_a})
    # O mundo do instrutor desconta 1 rodada no começo da vez dele: chega com 2 para valer nessa vez.
    assert mundo_b["condicoes"] == ["enfraquecido"] and mundo_b["condicaoRodadas"] == {"enfraquecido": 2}
    assert mundo_b["vida"] == 15
    # O retrato no mundo do herói espelha o mundo do instrutor.
    assert mundo_a["inimigos"][0]["condicaoRodadas"] == {"enfraquecido": 2}


def test_desconto_da_rodada_no_retrato_nao_vale_duas_vezes_e_condicao_que_saiu_sai():
    retrato = {"id": "oponente", "vida": 20, "condicoes": ["caido"], "condicaoRodadas": {"caido": 1}}
    mundo_a = {"vida": 20, "condicoes": [], "inimigos": [retrato]}
    mundo_b = {"vida": 20, "condicoes": ["caido", "enfraquecido"], "condicaoRodadas": {"caido": 2, "enfraquecido": 1},
               "inimigos": [{"id": "oponente", "vida": 20}]}
    _sincronizar_vidas({"mundos": {"0": {}, "1": mundo_b}}, 0, {"mundo": mundo_a})
    assert mundo_b["condicoes"] == ["caido"] and mundo_b["condicaoRodadas"] == {"caido": 2}


def test_sem_condicao_nada_muda():
    mundo_a = {"vida": 20, "inimigos": [{"id": "oponente", "vida": 18}]}
    mundo_b = {"vida": 20, "condicoes": [], "inimigos": [{"id": "oponente", "vida": 20}]}
    _sincronizar_vidas({"mundos": {"0": {}, "1": mundo_b}}, 0, {"mundo": mundo_a})
    assert not mundo_b.get("condicoes") and "condicaoRodadas" not in mundo_b and mundo_b["vida"] == 18
