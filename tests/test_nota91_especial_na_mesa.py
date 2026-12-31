"""Nota 91, frente Motor (auditoria jogada de 30/12): o Bote que Prende do Crocodilo é uma resistência do herói.

A mesa mostrava "Ataque de Crocodilo: d20 = 5" e, logo abaixo, o dano: parecia um ataque que errou a Defesa 17
e mesmo assim tirou vida. O d20 é do herói (resistência de Força contra CD 12); o cartão tem de dizer isso.
"""

from app.engine import acao_especial
from app.engine.dados import montar_pedido
from app.engine.rng import registrar_dados
from app.story import Character

ATTRS = {"forca": 14, "agilidade": 10, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
BOTE = {"nome": "Bote que Prende", "salvaguarda": "forca", "cd": 12, "recarga": 3, "dano": [2, 6], "danoMod": 1,
        "tipoDano": "perfurante", "condicao": "agarrado", "rodadas": 2}


def _pedido(seed: str):
    heroi = Character("c", "u", "Ícaro", "Porto", "Sentinela", "", dict(ATTRS), {"classeId": "sentinela", "nivel": 2})
    inimigo = {"id": "croc", "nome": "Crocodilo", "vida": 8, "ativo": True, "especial": dict(BOTE)}
    mundo = {"vida": 21, "vidaMax": 21, "inimigos": [inimigo], "zona": "corpo"}
    base = f"{seed}|inimigos"
    with registrar_dados() as registro:
        atacam, linhas = acao_especial.separar(heroi, mundo, {"nivel": 2}, [inimigo], base, "missao", "normal")
    assert atacam == [] and "Bote que Prende" in linhas[0]
    return montar_pedido(registro, seed), linhas[0]


def test_d20_do_bote_e_a_resistencia_do_heroi_nao_um_ataque():
    pedido, _linha = _pedido("turno-croc")
    rotulos = [(g["rotulo"], g["quem"]) for g in pedido["grupos"]]
    assert rotulos[0] == ("Sua resistência de Força contra Bote que Prende", "jogador")
    assert rotulos[1] == ("Dano de Bote que Prende", "inimigo")
    assert not any(r.startswith("Ataque de") for r, _ in rotulos)


def test_dano_do_bote_bate_com_a_linha_do_motor():
    for seed in ("a", "b", "c", "d", "e"):
        pedido, linha = _pedido(seed)
        d20 = pedido["grupos"][0]["dados"]
        dano = pedido["grupos"][1]["dados"]
        assert [d["tipo"] for d in d20] == ["d20"] and [d["tipo"] for d in dano] == ["d6", "d6"]
        assert f"resistência de Força {d20[0]['valor']} +" in linha
