"""Adendo da Prova da Guilda: o ataque que erra diz "— errou", nunca "— erro" (o jogador lia como falha do sistema)."""

import re
from pathlib import Path

from app.engine import duel

RAIZ = Path(__file__).resolve().parent.parent
FONTES = ["app/engine/acao_ataque.py", "app/engine/acao_tecnicas.py", "app/engine/duel.py", "app/engine/maestria.py",
          "app/engine/acao_inimigos.py", "app/engine/magias_m3.py", "app/pvp.py", "app/grupo_mesa.py"]


class _Dados:
    def __init__(self, valores):
        self.valores = list(valores)

    def randint(self, _a, _b):
        return self.valores.pop(0)


def test_nenhuma_fonte_gera_a_linha_com_erro():
    for nome in FONTES:
        texto = (RAIZ / nome).read_text(encoding="utf-8")
        assert not re.search(r"— erro\b", texto), nome
        assert not re.search(r"else \"erro\.\"", texto), nome


def test_linha_do_duelo_diz_errou():
    atacante = {"nome": "Rizzo", "ataque": 5, "classe": "exorcista", "nivel": 1, "raca": "humano", "dado": 6, "mod": 0}
    alvo = {"nome": "Boneco", "ca": 15, "vida": 20, "vidaMax": 20}
    dano, linha = duel._strike(_Dados([1]), atacante, alvo, False)
    assert dano == 0 and "— errou ·" in linha and "— erro " not in linha
