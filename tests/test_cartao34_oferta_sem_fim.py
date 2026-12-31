"""Cartão 34 (fluxo de batalha): a oferta de Inspiração não pede dado sem fim.

O defeito: com a oferta "✨ Usar Inspiração?" aberta, a vez fica com quem rolou. No Pátio de Treinamento
(``app/treino_patio.py``), outra carta por cima (Atacar, técnica, Esconder) rolava um d20 novo na mesma vez; errando, a
oferta reabria e a vez não passava. Com o d20 forçado a 1, o herói atacava para sempre na rodada 1 e o instrutor nunca
jogava. O duelo já tinha fechado esse buraco no servidor (cartão 150, caso 4, ``tests/test_cartao150_caso4_oferta.py``)
e o PR #456, que tratava o mesmo defeito, foi fechado como superado.

Agora, no treino como no duelo, a carta que não responde faz a oferta caducar e vale como "Manter o resultado": a
Inspiração fica guardada, nenhum d20 novo rola, a jogada que falhou fecha e a vez passa. A tela (``static/duelo-tela.js``)
mostra só "Rerrolar com Inspiração" e "Manter o resultado" enquanto a oferta está aberta (``ofertaInspiracao``).
"""
import uuid
from contextlib import closing

import pytest

from app.db import Store
from app.engine import acao_comum
from app.engine.sheet import blank_sheet
from app.treino_patio import INSTRUTOR_NOME, TreinoErro, TreinoService

NOW = 1_800_000_000
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 10, "essencia": 10}
CADUCOU = "✨ A oferta de Inspiração caducou: vale o resultado de"


class Relogio:
    def __init__(self):
        self.t = NOW

    def __call__(self):
        return self.t


@pytest.fixture
def store(tmp_path):
    with closing(Store(str(tmp_path / "rpg.sqlite"))) as s:
        yield s


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def servico(store, relogio):
    return TreinoService(store, relogio)


@pytest.fixture
def d20_sempre_1(monkeypatch):
    """Todo d20 do motor dá 1 (o ataque sempre erra) e conta quantos foram rolados."""
    rolados = []

    def rolar(*_args):
        rolados.append(1)
        return [1], 1, "normal"

    monkeypatch.setattr(acao_comum, "roll_d20", rolar)
    return rolados


def _heroi_com_inspiracao(store):
    user, _token = store.create_user(f"ana-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    sheet = {**blank_sheet("espadachim", FORTE, level=5), "inspiracao": True}
    character = store.create_character(user.id, "Ana", "Porto", "Errante", "", dict(FORTE), NOW, sheet)
    store.get_character(user.id, character.id)  # a 1ª leitura completa a ficha (antes da foto do treino)
    return user, character.id


def _eu(sessao):
    return next(f for f in sessao["lutadores"] if f["voce"])


def _com_oferta_aberta(servico, relogio, user, cid):
    """Abre o treino, deixa o herói na vez e faz o ataque errar: a oferta abre e a vez segura."""
    sessao = servico.abrir(user, cid)
    if not sessao["suaVez"]:
        sessao = servico.vez_do_adversario(user, sessao["id"])
    relogio.t += 5
    sessao = servico.jogar(user, sessao["id"], "atacar")
    eu = _eu(sessao)
    assert sessao["suaVez"] and eu["ofertaInspiracao"] and eu["podeRerrolar"] and eu["inspiracao"]
    return sessao


@pytest.mark.parametrize("carta", ["atacar", "esconder", "atacar_inspiracao"])
def test_carta_por_cima_da_oferta_fecha_a_vez_sem_rolar_de_novo(store, servico, relogio, d20_sempre_1, carta):
    user, cid = _heroi_com_inspiracao(store)
    sessao = _com_oferta_aberta(servico, relogio, user, cid)
    rodada, rolados, vida_dele = sessao["rodada"], len(d20_sempre_1), sessao["lutadores"][1]["vida"]
    antes = len(sessao["mensagens"])
    relogio.t += 5
    depois = servico.jogar(user, sessao["id"], carta)
    eu = _eu(depois)
    # nenhum d20 novo: a carta não sai, a jogada que falhou fecha
    assert len(d20_sempre_1) == rolados
    assert depois["lutadores"][1]["vida"] == vida_dele
    # a vez passa ao instrutor (antes: a vez ficava e a oferta reabria sem fim)
    assert depois["suaVez"] is False and depois["vezDoAdversario"] is True
    assert depois["rodada"] >= rodada
    # a oferta caducou como "Manter o resultado": some, a Inspiração segue guardada
    assert not eu["ofertaInspiracao"] and not eu["podeRerrolar"] and eu["inspiracao"] is True
    novas = [m["texto"] for m in depois["mensagens"][antes:]]
    assert any(t.startswith(CADUCOU) and "A vez passa." in t for t in novas), novas
    with pytest.raises(TreinoErro) as erro:
        servico.jogar(user, sessao["id"], carta)
    assert erro.value.code == "vez" and INSTRUTOR_NOME in erro.value.message


def test_luta_que_sempre_erra_alterna_a_vez_e_nao_pede_dado_sem_fim(store, servico, relogio, d20_sempre_1):
    """O caso do cartão: o herói repete o ataque com a oferta aberta. A vez tem de andar a cada duas cartas, no máximo."""
    user, cid = _heroi_com_inspiracao(store)
    sessao = _com_oferta_aberta(servico, relogio, user, cid)
    cartas_na_vez = 1
    for _ in range(12):
        relogio.t += 5
        if sessao["suaVez"]:
            sessao = servico.jogar(user, sessao["id"], "atacar")
            cartas_na_vez += 1
            assert cartas_na_vez <= 2, "a vez do herói não passou: a oferta reabriu"
        else:
            sessao = servico.vez_do_adversario(user, sessao["id"])
            cartas_na_vez = 0
    assert sessao["rodada"] > 2


@pytest.mark.parametrize("carta,guardada", [("inspiracao_manter", True), ("inspiracao_usar", False)])
def test_responder_a_oferta_segue_como_antes(store, servico, relogio, d20_sempre_1, carta, guardada):
    user, cid = _heroi_com_inspiracao(store)
    sessao = _com_oferta_aberta(servico, relogio, user, cid)
    rolados = len(d20_sempre_1)
    relogio.t += 5
    depois = servico.jogar(user, sessao["id"], carta)
    eu = _eu(depois)
    assert depois["suaVez"] is False and not eu["ofertaInspiracao"]
    assert eu["inspiracao"] is guardada
    textos = [m["texto"] for m in depois["mensagens"]]
    assert not any(t.startswith(CADUCOU) for t in textos)
    if guardada:  # manter não rola nada
        assert len(d20_sempre_1) == rolados and any("✨ Inspiração Heroica guardada" in t for t in textos)
    else:  # rerrolar troca o d20 que falhou, uma vez
        assert any("✨ Inspiração Heroica: d20 1 →" in t for t in textos)
