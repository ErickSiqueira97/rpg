"""Cartão 294: falhar de novo no mesmo ponto não vira beco nem dreno de PV.

O ``desafios`` de ``acao_testes`` só junta tentativas do mesmo alvo e da mesma perícia. Quando o árbitro troca o alvo
ou a perícia a cada tentativa (Intuição no cano, Atletismo no muro, Atletismo na tampa), nada se acumulava, e cada
falha arriscada cobrava PV de novo. Aqui a conta é do ponto: mesma cena e nenhum marco novo desde a primeira falha.
Pista nova não zera a conta, porque o narrador registra uma pista a cada falha.

- No mesmo ponto, só a primeira falha arriscada cobra PV.
- A partir da segunda falha seguida, o servidor aponta a saída: o rumo do ponto pendente (a pista ou a pessoa da
  cena) e os botões de outro caminho.

Cartão 312 (Quati, A Cicatriz): 7 abordagens diferentes no mesmo marco, nenhuma move a história. Na terceira falha
seguida no ponto, a falha passa com custo, como o ``desafio`` já faz no mesmo obstáculo: a história anda. O custo
cresce na missão: o primeiro avanço custa tempo e barulho; do segundo em diante, PV (1, 2, 3...), nunca abaixo de 1.
"""

from __future__ import annotations

from app.engine.testes import _fold

CHAVE = "falhasNoPonto"
FALHAS_PARA_SAIDA = 2
FALHAS_PARA_AVANCAR = 3
AVANCOS = "avancosComCusto"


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


def deve_avancar(world: dict) -> bool:
    return falhas(world) >= FALHAS_PARA_AVANCAR


def custo_do_avanco(world: dict) -> int:
    """Conta o avanço com custo na missão e devolve o PV que ele cobra (0 no primeiro, depois 1, 2, 3...)."""
    world[AVANCOS] = int(world.get(AVANCOS) or 0) + 1
    world.pop(CHAVE, None)  # a história andou: o ponto recomeça a conta
    return world[AVANCOS] - 1


def avancar_o_marco(world: dict, texto: str, linhas: list[str]) -> None:
    """O passo pendente anda: o marco que a ação cita, senão o próximo da ordem. O de identidade ganha a próxima pista
    do NPC (o marco vem quando as pistas fecham, como sempre); o da travessia e o da escolha seguem do motor."""
    if not world.get("roteiroId") or (world.get("_ctxNpc") or {}).get("pista"):
        return  # teste numa pista de NPC: o sucesso com custo a libera no gancho dos NPCs (app/engine/npcs.py)
    from app.desfecho import _marcos_narrativos_abertos, marco_citado
    from app.engine import npcs
    from app.story import mission_markers
    from app.story_progresso import registrar_ordem

    progresso = world.get("progressoConclusao")
    if not isinstance(progresso, dict):
        return
    pendente = next((m for m in mission_markers(world) if m.get("tipo") == "narrativo" and not progresso.get(m["id"])), None)
    marco = marco_citado(world, texto) or pendente
    if marco is None:
        return
    ator = next((a for a in npcs.atores(world) if a.get("marcoAoIdentificar") == marco["id"] and not a.get("revelado")), None)
    if ator is not None:
        oculta = next((p for p in ator.get("pistas") or [] if not p.get("revelada") and p.get("metodo") != "seguir"), None)
        if oculta:
            npcs._liberar_pista(world, ator, oculta["id"], linhas)
        return
    if marco["id"] in {m["id"] for m in _marcos_narrativos_abertos(world)}:
        antes = dict(progresso)
        progresso[marco["id"]] = True
        registrar_ordem(world, antes)
        linhas.append(f"📌 {marco.get('rotulo') or marco['id']}.")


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
