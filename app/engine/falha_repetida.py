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
    return ["Esse caminho emperrou. Tente outra perícia, outra pessoa da cena ou o que você já descobriu."]


# --------------------------------------------------------------------------- cartão 395: o turno parado
# Soft-lock do rodo 100% (QA, 31/12: Praga, Naufrágio na mesa, Sinos solo). A conta acima só anda com teste FALHADO
# no mesmo ponto. O turno que não rola nada (o árbitro julga sem risco, "nada de novo por esse caminho", a repetição,
# o olhar geral), o sucesso que não credita marco e o herói que troca de lugar entre as tentativas nunca chegavam
# lá; o turnosSemMarco de app/desfecho.py chegava a 8, punha a dica e só soltava o fim com um marco impossível.
# A partida ficava sem saída: dica para sempre, nenhum passo andava. Agora, com TURNOS_PARADO_PARA_AVANCAR turnos
# sem marco (a dica já saiu no 8º), fora da luta, a história anda no passo pendente da ordem do roteiro. O chefe
# nunca: com o meio feito, o caminho é ele (o atalho de app/engine/chefe.py sempre leva até ele).
TURNOS_PARADO_PARA_AVANCAR = 10
COMO_PARADO = "a história andou (turnos parados)"


def _passo_pendente(world: dict) -> dict | None:
    """O primeiro passo narrativo aberto, na ordem do roteiro (com ou sem trava de identidade, travessia ou escolha)."""
    from app.story import mission_markers

    progresso = world.get("progressoConclusao") or {}
    return next((m for m in mission_markers(world) if m.get("tipo") == "narrativo" and not progresso.get(m["id"])), None)


def _creditar(world: dict, marco_id: str, linhas: list[str], rotulo: str) -> None:
    from app.story_progresso import registrar_ordem

    progresso = world["progressoConclusao"]
    antes = dict(progresso)
    progresso[marco_id] = True
    registrar_ordem(world, antes)
    for item in world.get("marcosOrdem") or []:
        if item.get("id") == marco_id and item.get("estado") != "pulado":
            item["como"] = COMO_PARADO
    linhas.append(f"📌 {rotulo}.")


def _andar_na_escolha(world: dict, escolha: dict, linhas: list[str]) -> str:
    """A escolha presa ao passo: a saída padrão do roteiro, se ele declara uma e ela já foi oferecida; senão a escolha
    vai para a tela (a saída é do jogador)."""
    from app import escolhas

    if escolhas.disponivel(world) is None:
        return ""
    padrao = next((o for o in escolha["opcoes"] if o["id"] == escolha.get("padrao")), None)
    if padrao is not None and "escolhaOferecida" in world:
        linhas.extend(escolhas._gravar(world, escolha, padrao, padrao=True))
        return "escolha"
    world.setdefault("escolhaOferecida", int(world.get("turnosNaMissao") or 0))
    linhas.append(f"⚖️ Escolha: {escolha['pergunta']}")
    return "escolha"


def _andar_no_ator(world: dict, chave: str, linhas: list[str]) -> str | None:
    """O passo de um ator: a identidade pelas pistas declaradas (revelação só se não bastarem) ou a travessia "por
    pouco". None: o passo não é de ator."""
    from app.engine import npcs

    for ator in npcs.atores(world):
        if ator.get("marcoAoIdentificar") == chave and not ator.get("revelado"):
            for pista in [p for p in ator.get("pistas") or [] if not p.get("revelada")]:
                if ator.get("revelado"):
                    break
                npcs._liberar_pista(world, ator, pista["id"], linhas)
            if not ator.get("revelado"):
                npcs._revelar(world, ator, linhas, "historia")
            return "identidade"
        if npcs._marco_da_travessia(ator) == chave:
            npcs._atravessar(world, ator, "porPouco", linhas)
            return "travessia" if world["progressoConclusao"].get(chave) else ""
    return None


def destravar_parado(world: dict, linhas: list[str]) -> str:
    """Faz andar o passo pendente da ordem do roteiro e diz como: "identidade", "travessia", "escolha" (a escolha
    presa ao passo foi posta na tela; a saída é do jogador), "passo" (o passo livre), "viagem" (em alto-mar quem anda
    é "Seguir viagem"; nada a fazer) ou "" (não havia passo narrativo, ou nada o move: defeito do roteiro, que o
    verificador app/caminho_de_avanco.py reprova antes de a missão nascer)."""
    from app import escolhas
    from app.engine import viagem

    marco = _passo_pendente(world)
    if marco is None or not isinstance(world.get("progressoConclusao"), dict):
        return ""
    chave = marco["id"]
    if viagem.marco_bloqueado(world, chave):
        return "viagem"
    escolha = escolhas.da_missao(world)
    if escolha is not None and escolha.get("marco") == chave:
        return _andar_na_escolha(world, escolha, linhas)
    do_ator = _andar_no_ator(world, chave, linhas)
    if do_ator is not None:
        return do_ator
    _creditar(world, chave, linhas, str(marco.get("rotulo") or chave))
    return "passo"


def retrato_do_turno(world: object) -> dict:
    """O que a rede do turno parado precisa do mundo de antes do turno (o motor muda o mundo no lugar às vezes)."""
    if not isinstance(world, dict):
        return {}
    return {"turnosSemMarco": world.get("turnosSemMarco"), "progressoConclusao": dict(world.get("progressoConclusao") or {})}


def parado_demais(antes: dict, depois: dict) -> bool:
    """O turno que fecha TURNOS_PARADO_PARA_AVANCAR sem marco, numa missão de roteiro em curso, fora da luta, com um
    passo narrativo aberto e o fim por decidir. Em alto-mar a conta é do navio (app/desfecho.py zera)."""
    from app.desfecho import marco_final_pendente
    from app.engine.acao_comum import _in_combat

    if not isinstance(depois, dict) or not depois.get("roteiroId") or isinstance(depois.get("prova"), dict):
        return False
    if depois.get("pvp") or depois.get("derrota") or depois.get("morto"):
        return False
    if str(depois.get("objetivoStatus") or "ativa") not in {"ativa", "desviada"} or _in_combat(depois):
        return False
    if int((antes or {}).get("turnosSemMarco") or 0) + 1 < TURNOS_PARADO_PARA_AVANCAR:
        return False
    marcos = lambda w: {k for k, v in ((w or {}).get("progressoConclusao") or {}).items() if v}  # noqa: E731
    if marcos(depois) - marcos(antes):
        return False  # este turno já andou
    return marco_final_pendente(depois) is not None and _passo_pendente(depois) is not None


def andar_se_parado(antes: dict, depois: dict, linhas: list[str]) -> str:
    """Gancho do motor (app/engine/resolve.py): no turno parado demais, a história anda e a conta recomeça."""
    if not parado_demais(antes, depois):
        return ""
    novas: list[str] = []
    como = destravar_parado(depois, novas)
    if como and como != "viagem":
        depois["turnosSemMarco"] = 0
        linhas.append(f"↷ Depois de {TURNOS_PARADO_PARA_AVANCAR} turnos sem avançar, a história anda:")
        linhas.extend(novas)
    return como
