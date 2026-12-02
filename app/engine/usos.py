"""Usos limitados e marcas (Etapa 0 do plano de poderes).

Usos: contador por chave (técnica, item, habilidade) com período:
- "rodada":         zera a cada ação do jogador (world)
- "missao":         vive no world da missão; missão nova começa zerada
- "descanso_longo": zera no descanso longo (world)
- "dia":            vive na ficha (sheet), com a data; troca de dia zera

Marcas: contador narrativo por herói (pacto, bússola, forja...), na ficha. A história e a
memória ECHO leem o total; o motor decide quando sobe.
"""

from __future__ import annotations

import time

PERIODOS = ("rodada", "missao", "descanso_longo", "dia")


def _hoje(now: int | None = None) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(now if now is not None else time.time()))


def _caixa(world: dict, sheet: dict, periodo: str) -> dict:
    alvo = sheet if periodo == "dia" else world
    chave = "usosDia" if periodo == "dia" else "usos"
    caixa = alvo.get(chave)
    if not isinstance(caixa, dict):
        caixa = {}
        alvo[chave] = caixa
    return caixa


def usados(world: dict, sheet: dict, chave: str, periodo: str, *, now: int | None = None) -> int:
    if periodo not in PERIODOS:
        raise ValueError(f"período inválido: {periodo}")
    registro = _caixa(world, sheet, periodo).get(chave) or {}
    if registro.get("periodo") != periodo:
        return 0
    if periodo == "dia" and registro.get("dia") != _hoje(now):
        return 0
    return int(registro.get("usados") or 0)


def restantes(world: dict, sheet: dict, chave: str, limite: int, periodo: str, *, now: int | None = None) -> int:
    return max(0, int(limite) - usados(world, sheet, chave, periodo, now=now))


def gastar(world: dict, sheet: dict, chave: str, limite: int, periodo: str, *, now: int | None = None) -> bool:
    """Gasta um uso se houver. Devolve False (sem gastar) quando acabou."""
    atual = usados(world, sheet, chave, periodo, now=now)
    if atual >= int(limite):
        return False
    registro = {"periodo": periodo, "usados": atual + 1}
    if periodo == "dia":
        registro["dia"] = _hoje(now)
    _caixa(world, sheet, periodo)[chave] = registro
    return True


def zerar(world: dict, periodo: str) -> None:
    """Zera os usos do world de um período (rodada a cada ação, descanso_longo no descanso longo)."""
    caixa = world.get("usos")
    if isinstance(caixa, dict):
        world["usos"] = {k: v for k, v in caixa.items() if (v or {}).get("periodo") != periodo}


# ---------------------------------------------------------------- marcas

def marcar(sheet: dict, chave: str, quantidade: int = 1, motivo: str = "") -> int:
    marcas = dict(sheet.get("marcas") or {})
    atual = dict(marcas.get(chave) or {"total": 0, "historico": []})
    atual["total"] = max(0, int(atual.get("total") or 0) + int(quantidade))
    if motivo:
        atual["historico"] = [*(atual.get("historico") or []), str(motivo)[:120]][-10:]
    marcas[chave] = atual
    sheet["marcas"] = marcas
    return atual["total"]


def marcas(sheet: dict | None, chave: str) -> int:
    return int((((sheet or {}).get("marcas") or {}).get(chave) or {}).get("total") or 0)


def resumo_marcas(sheet: dict | None) -> str:
    """Linha de fato travado para o narrador: "pacto 2, bussola 1"."""
    itens = [(k, int((v or {}).get("total") or 0)) for k, v in ((sheet or {}).get("marcas") or {}).items()]
    return ", ".join(f"{k} {n}" for k, n in itens if n > 0)
