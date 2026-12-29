"""Cartão 313: o herói caído que ficou sozinho na mesa não trava a 0 PV.

Na mesa, ninguém golpeia o caído e o estável só se levanta quando a luta acabar: quem luta é o colega. Quando o colega
deixa a mesa (state 'saiu'), o herói dele fica de pé no mundo comum ("todos caíram" nunca fecha) e quem sobrou ficava
estável a 0 PV para sempre, com o inimigo de pé: a única saída era Abandonar. Agora, sem aliado de pé na mesma luta,
o estável se levanta com 1 PV, como se a luta tivesse acabado para ele."""

import json

from test_vida_presa import _agir, _caido

ESTAVEL = {"sucessos": 0, "falhas": 0, "estavel": True}
COLEGA = {"id": "u2", "nome": "Bia", "perto": True}


def _na_mesa(aliados, **extra):
    """O mundo como a mesa entrega ao motor (app/grupo_narracao.py): a rodada, a vez e os aliados presentes."""
    return _caido(rodadaGrupo=3, heroiChave="u1", aliadosDaMesa=aliados, **extra)


def test_sozinho_na_mesa_o_estavel_se_levanta_com_1_pv():
    res = _agir(_na_mesa([], morte=dict(ESTAVEL)))
    mundo = res["mundo"]
    assert mundo["vida"] == 1 and mundo["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
    assert "caido" not in mundo["condicoes"] and "inconsciente" not in mundo["condicoes"]
    assert any("se levanta com 1 PV" in linha for linha in res["linhas"]), res["linhas"]
    assert mundo["inimigos"][0]["vida"] == 5  # a luta segue: o herói volta a ela, não a vence


def test_colega_caido_ou_em_outra_frente_nao_luta_por_voce():
    for colega in ({**COLEGA, "dePe": False}, {**COLEGA, "dePe": True, "perto": False}):
        assert _agir(_na_mesa([colega], morte=dict(ESTAVEL)))["mundo"]["vida"] == 1, colega


def test_com_colega_de_pe_na_luta_segue_o_desenho_do_grupo():
    res = _agir(_na_mesa([{**COLEGA, "dePe": True}], morte=dict(ESTAVEL)))
    assert res["mundo"]["vida"] == 0 and res["mundo"]["morte"] == ESTAVEL
    assert not any("ataca você caído" in linha for linha in res["linhas"])


def test_sozinho_na_mesa_cai_estabiliza_e_volta_a_lutar():
    """A sequência inteira, só com o motor: caído, testes contra a morte até 3 sucessos, de pé e atacando."""
    mundo, estabilizou = _na_mesa([]), False
    for i in range(40):
        res = _agir(mundo, seed=f"q{i}")
        mundo = res["mundo"]
        assert not any("ataca você caído" in linha for linha in res["linhas"])  # na mesa ninguém golpeia o caído
        estabilizou |= any("· estável" in linha for linha in res["linhas"])
        if mundo["vida"] > 0 or mundo.get("derrota"):
            break
    assert estabilizou and not mundo.get("derrota"), res["linhas"]  # sementes q*: 3 sucessos antes de 3 falhas
    assert mundo["vida"] == 1 and "caido" not in mundo["condicoes"] and i < 10
    mundo = json.loads(json.dumps(mundo))
    mundo.update(rodadaGrupo=4, aliadosDaMesa=[])
    res = _agir(mundo, acao="ataco o guardião", intent={"tipo": "ataque", "intencao": "atacar", "alvo": "Guardião"}, seed="q-golpe")
    assert res["rolagem"] and res["rolagem"].get("tipo") == "ataque"
    assert not any(linha.startswith("💀 Contra a morte") for linha in res["linhas"])
