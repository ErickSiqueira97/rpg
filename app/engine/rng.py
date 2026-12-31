"""Gerador determinístico. A mesma chave de turno devolve os mesmos dados.

Cada gerador sabe de onde veio (o sufixo da semente: "|teste", "|ataque", "|inimigos|0"...).
Dentro de `registrar_dados()`, todo dado rolado é anotado com essa origem, para a mesa
de dados mostrar exatamente o que o motor rolou. Anotar não muda a sequência sorteada.

Segredo do servidor (``RPG_SEMENTE_SEGREDO``): a semente de todo gerador passa por um HMAC com ele,
para o jogador não calcular o próximo d20 a partir do id da saga e do número do turno. Sem segredo,
o gerador é o mesmo de antes (testes e simulações ficam estáveis).
"""

from __future__ import annotations

import hashlib
import hmac
import random
from contextlib import contextmanager
from contextvars import ContextVar

_REGISTRO: ContextVar[list | None] = ContextVar("registro_de_dados", default=None)
_SEGREDO: bytes = b""


def definir_segredo(segredo: str) -> None:
    """Liga (ou desliga, com texto vazio) o segredo do servidor nas sementes. Chamado ao criar o app."""
    global _SEGREDO
    _SEGREDO = str(segredo or "").encode()


def tem_segredo() -> bool:
    return bool(_SEGREDO)


def _resumo(seed: str) -> bytes:
    if _SEGREDO:
        return hmac.new(_SEGREDO, seed.encode(), hashlib.sha256).digest()
    return hashlib.sha256(seed.encode()).digest()


def turn_key(saga_id: str, message_count: int, action: str) -> str:
    blob = f"{saga_id}|{message_count}|{action}".encode()
    return hashlib.sha256(blob).hexdigest()


def state_seed(saga_id: str, message_count: int) -> str:
    """Semente presa ao estado da saga, não ao texto: reescrever a ação não troca os dados."""
    return turn_key(saga_id, message_count, "estado")


class _Gerador(random.Random):
    """random.Random que anota cada dado (randint(1, n)) no registro ativo."""

    origem = ""

    def randint(self, a, b):
        valor = super().randint(a, b)
        registro = _REGISTRO.get()
        if registro is not None and a == 1:
            registro.append({"origem": self.origem, "lados": int(b), "valor": int(valor)})
        return valor


def roller(seed: str):
    digest = _resumo(seed)
    gerador = _Gerador(int.from_bytes(digest[:8], "big"))
    gerador.origem = seed
    return gerador


@contextmanager
def registrar_dados():
    """Coleta, em ordem, todos os dados rolados dentro do bloco."""
    registro: list[dict] = []
    token = _REGISTRO.set(registro)
    try:
        yield registro
    finally:
        _REGISTRO.reset(token)


def anotar(origem: str, **dados) -> None:
    """Anota um dado de apresentação (nome de quem rolou, conta do dano) para a mesa.

    Não rola nem muda nada: só entra no registro ativo, se houver um."""
    registro = _REGISTRO.get()
    if registro is not None:
        registro.append({"origem": origem, "lados": 0, "nota": dados})


def roll_die(rng: random.Random, sides: int) -> int:
    return rng.randint(1, sides)


def roll_d20(rng: random.Random, advantage: bool, disadvantage: bool) -> tuple[list[int], int, str]:
    if advantage and disadvantage:
        advantage = False
        disadvantage = False
    if advantage or disadvantage:
        dice = [rng.randint(1, 20), rng.randint(1, 20)]
        used = max(dice) if advantage else min(dice)
        return dice, used, "vantagem" if advantage else "desvantagem"
    rolled = rng.randint(1, 20)
    return [rolled], rolled, "normal"


def rerrolar_d20(rng: random.Random, dados: list | None, usado: int, modo: str) -> tuple[list[int], int, int]:
    """Inspiração Heroica (Nota 91, cartão 364): rerrola o d20 que valeu e mantém a vantagem ou a desvantagem.

    No SRD 5.2 a Inspiração rerrola um dado e o novo vale. Na rolagem com desvantagem (ou vantagem), o outro d20
    continua na mesa: o par volta a valer o menor (ou o maior), como a Sorte do Pequenino (`_roll_d20_for`).
    Devolve (dados, d20 que vale agora, d20 novo)."""
    novo = roll_die(rng, 20)
    par = [int(d) for d in (dados or []) if isinstance(d, (int, float))]
    if modo not in ("vantagem", "desvantagem") or len(par) != 2:
        return [novo], novo, novo
    idx = par.index(int(usado)) if int(usado) in par else 0
    par[idx] = novo
    return par, (max(par) if modo == "vantagem" else min(par)), novo


def linha_da_rerrolagem(antes: int, usado: int, novo: int, dados: list[int], modo: str) -> str:
    """'d20 2 → 7 (+5)'; com desvantagem, diz qual d20 saiu e qual ficou ('d20 3 → 15, desvantagem: fica o 4')."""
    if modo in ("vantagem", "desvantagem") and len(dados) == 2:
        outro = dados[1] if dados[0] == novo else dados[0]
        lado = "menor" if modo == "desvantagem" else "maior"
        return (f"d20 {antes} → {novo}, {modo}: vale o {lado} entre {novo} e {outro}, {usado} ({usado - antes:+d})")
    return f"d20 {antes} → {novo} ({novo - antes:+d})"
