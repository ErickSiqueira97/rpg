"""Cartão 294: falhar de novo no mesmo ponto não vira beco nem dreno de PV.

O ``desafios`` de ``acao_testes`` só junta tentativas do mesmo alvo e da mesma perícia. Quando o árbitro troca o alvo
ou a perícia a cada tentativa (Intuição no cano, Atletismo no muro, Atletismo na tampa), nada se acumulava, e cada
falha arriscada cobrava PV de novo. Aqui a conta é do ponto: mesma cena e nenhum marco novo desde a primeira falha.
Pista nova não zera a conta, porque o narrador registra uma pista a cada falha.

- No mesmo ponto, só a primeira falha arriscada cobra PV.
- A partir da segunda falha seguida, o servidor aponta a saída: o rumo do ponto pendente (a pista ou a pessoa da
  cena) e os botões de outro caminho.
"""

from __future__ import annotations

from app.engine.testes import _fold

CHAVE = "falhasNoPonto"
FALHAS_PARA_SAIDA = 2


def _ponto(world: dict) -> list:
    marcos = sorted(k for k, v in (world.get("progressoConclusao") or {}).items() if v)
    return [_fold(str(world.get("local") or "")), marcos]


def _estado(world: dict) -> dict:
    estado = world.get(CHAVE)
    if not isinstance(estado, dict) or estado.get("ponto") != _ponto(world):
        return {}
    return estado


def falhas(world: dict) -> int:
    return int(_estado(world).get("falhas") or 0)


def ja_cobrou(world: dict) -> bool:
    return bool(_estado(world).get("cobrou"))


def registrar(world: dict, *, sucesso: bool, cobrou: bool) -> None:
    if sucesso:
        world.pop(CHAVE, None)
        return
    estado = _estado(world)
    world[CHAVE] = {"ponto": _ponto(world), "falhas": int(estado.get("falhas") or 0) + 1,
                    "cobrou": bool(estado.get("cobrou")) or cobrou}


def linhas_da_saida(world: dict, sheet: dict) -> list[str]:
    """Depois da segunda falha seguida no ponto: o rumo e os botões de outro caminho."""
    if falhas(world) < FALHAS_PARA_SAIDA:
        return []
    from app.engine.acao_fontes import opcoes_de_repeticao
    from app.pontos import texto_do_rumo

    if not world.get("heroiChave"):  # na mesa o mundo é comum: a linha basta
        world["opcoesRepeticao"] = opcoes_de_repeticao(world, sheet)
    if world.get("roteiroId"):
        return [texto_do_rumo(world)]
    return ["Rumo: esse caminho emperrou. Tente outra perícia, outra pessoa da cena ou o que você já descobriu."]
