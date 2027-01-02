"""O passo da cena: a ação livre se resolve contra o lugar e o passo de agora (cartão 345, Quati, 30/12, Longa Geada).

Na Orla do bosque, com a matilha por romper, "ataco golpe direto" virava o atalho para Rimo-Pardo (o único inimigo do
estado), com o nome do chefe na tela, a luta com ele na orla e a matilha esquecida. O golpe acertava e o objetivo
seguia "em falta". A causa era uma só: o roteiro declara fatos da cena (o obstáculo do passo, o crédito do motor) que
o motor não lia, e a ação livre ia para listas globais (todos os inimigos), não para a cena atual.

- ``chefe_longe``: o chefe que está em outro ponto do mapa não é alvo de um golpe que não o nomeia. Quem o nomeia
  no próprio texto segue indo ao atalho (app/engine/chefe.py); o alvo que a IA preencheu não conta.
- ``golpe_no_passo``: fora da luta, no lugar de um passo de obstáculo físico (molde ``exploracao``, crédito
  ``teste_do_motor``), o golpe é o teste daquele passo, rolado no servidor ("o narrador o conta como combate",
  docs/fases/fase-grimdale-natal.md).
- ``credita_passo``: o marco de crédito ``teste_do_motor`` dá baixa no motor quando o teste vencido é o do passo
  (o motor o pediu para ele, ou a ação cita o passo), sem esperar o narrador mandar ``marcos``.
- ``credita_chegada`` (cartão 358, Bambu, 30/12, Caverna dos Cogumelos): o marco de crédito ``local_alcancado`` dá
  baixa quando o herói está no ponto dele no mapa. O importador declarava o crédito e o portão exigia o ponto, mas o
  motor não o lia: "Seguir o canto até a gruta" ficava 0/1 com o herói dentro da câmara, e o passo dos esporos (no
  mesmo ponto) nem virava teste, porque o passo da cena era o da chegada.
"""

from __future__ import annotations

from app import dados_missoes
from app.engine import npcs
from app.engine.acao_comum import _active_enemies, _fold
from app.engine.math import SKILLS

TESTE_DO_MOTOR = "teste_do_motor"
LOCAL_ALCANCADO = "local_alcancado"
# O golpe só vira o teste de um passo de obstáculo físico: atacar no passo social ou no enigma não resolve nada.
_TIPOS_DE_GOLPE = frozenset({"exploracao"})
PERICIA_DO_GOLPE = "atletismo"


def _marco_no_molde(world: dict, marco_id: str) -> dict:
    return dados_missoes.marcos_do_molde(str(world.get("roteiroId") or "")).get(marco_id) or {}


def _pendente(world: dict, marco_id: str) -> dict | None:
    """O marco narrativo ainda aberto e livre (sem trava de pista nem de viagem)."""
    from app.desfecho import _marcos_narrativos_abertos

    return next((m for m in _marcos_narrativos_abertos(world) if m["id"] == marco_id), None)


def passo_aqui(world: dict) -> dict | None:
    """O primeiro marco narrativo pendente cujo ponto do mapa é o lugar onde o herói está (dois marcos podem dividir
    o mesmo ponto: na Caverna dos Cogumelos, a origem do canto e os esporos ficam na primeira câmara)."""
    from app.desfecho import _marcos_narrativos_abertos
    from app.engine.objetos import cena_atual, mesmo_local
    from app.mapas import pontos_da_missao

    roteiro = str(world.get("roteiroId") or "")
    aqui = cena_atual(world)
    ids = {str(p["id"]).removeprefix("obj-") for p in (pontos_da_missao(roteiro) if roteiro and aqui else [])
           if str(p["id"]).startswith("obj-") and any(mesmo_local(n, aqui) for n in p.get("nomes") or [p["nome"]])}
    return next((m for m in _marcos_narrativos_abertos(world) if m["id"] in ids), None)


def _mira_pessoa(world: dict, folded: str) -> bool:
    """O golpe nomeia alguém da cena (um NPC do painel ou um ator, como Gerlo): é ataque a pessoa, não ao passo."""
    from app.engine import intencao

    if intencao._npc_citado(world, {}, folded):
        return True
    nomes = [str(a.get("nomePublico") or "").split(",")[0] for a in npcs.atores(world)]
    return any(p in folded for nome in nomes for p in _fold(nome).split() if len(p) >= 4)


def _nomeado(world: dict, enemy: dict, folded: str) -> bool:
    """O jogador escreveu um nome do chefe: o do mundo, o codinome ou o nome real ("Ataco Arquivista Chamuscado",
    o Vulto de luvas queimadas do Recado do Cinzário). Quem o chama pelo nome vai até ele (o atalho)."""
    from app.engine.chefe import citado

    real = str((npcs.ator_do_inimigo(world, enemy) or {}).get("nomeReal") or "").split(",")[0]
    return citado(enemy, folded, world) or any(p in folded.split() for p in _fold(real).split() if len(p) >= 4)


def chefe_longe(world: dict, enemy: dict, folded: str) -> bool:
    """O chefe está em outro ponto do mapa e o jogador não o nomeou: um golpe aqui não o alcança."""
    from app.engine.objetos import cena_atual, mesmo_local
    from app.story import _local_do_inimigo

    if not enemy.get("final") or not world.get("roteiroId") or _nomeado(world, enemy, folded):
        return False
    lugar = _local_do_inimigo(world, enemy)
    return bool(lugar) and not mesmo_local(lugar, cena_atual(world))


def _golpe_livre(world: dict, intent: dict, folded: str) -> bool:
    """Golpe fora da luta, de pé, numa missão, que não mira uma pessoa da cena."""
    if not isinstance(intent, dict) or intent.get("tipo") != "ataque" or not world.get("roteiroId"):
        return False
    if world.get("pvp") or isinstance(world.get("prova"), dict) or int(world.get("vida") or 0) <= 0:
        return False
    if _active_enemies(world) or folded.endswith("?"):
        return False
    vivos = [e for e in world.get("inimigos") or [] if isinstance(e, dict) and int(e.get("vida") or 0) > 0]
    if any(not chefe_longe(world, e, folded) for e in vivos):
        return False  # um inimigo ao alcance: a luta segue a regra de sempre (app/engine/acao_vida._combat_target)
    return not _mira_pessoa(world, folded)


def golpe_no_passo(world: dict, texto: str, intent: dict) -> dict:
    """O golpe no lugar de um passo de obstáculo físico é o teste do motor desse passo. Devolve a intenção."""
    folded = _fold(texto or "").strip()
    if not _golpe_livre(world, intent, folded):
        return intent
    passo = passo_aqui(world)
    if passo is None:
        return intent
    molde = _marco_no_molde(world, passo["id"])
    if molde.get("credito") != TESTE_DO_MOTOR or molde.get("tipo") not in _TIPOS_DE_GOLPE:
        return intent
    from app.desfecho import pericia_do_marco

    pericia = pericia_do_marco(world, passo) or PERICIA_DO_GOLPE
    if pericia not in SKILLS:
        return intent
    novo = {k: v for k, v in intent.items() if k not in {"alvo", "dispensado"}}
    novo.update({"tipo": "pericia", "pericia": pericia, "atributo": SKILLS[pericia], "intencao": "teste",
                 "dificuldade": intent.get("dificuldade") or "medio", "marcoTentado": passo["id"],
                 "corrigido": "golpe_no_passo", "motivoCd": f"o golpe enfrenta o passo da cena: {passo.get('rotulo')}"})
    return novo


def _do_motor(world: dict, marco_id: str) -> dict | None:
    marco = _pendente(world, marco_id) if marco_id else None
    return marco if marco and _marco_no_molde(world, marco_id).get("credito") == TESTE_DO_MOTOR else None


def credita_passo(world: dict, player_text: str, accepted: dict, progresso: dict | None, abertura: bool) -> None:
    """Marco de crédito ``teste_do_motor``: o teste vencido do passo dá baixa no motor, no mesmo turno."""
    if abertura or not world.get("roteiroId") or any(accepted.values()):
        return
    from app.desfecho import marco_citado
    from app.marco_acao import avanca

    for teste in (progresso or {}).get("testes") or []:
        pedido = _do_motor(world, str(teste.get("marcoTentado") or ""))
        if pedido is not None:
            accepted[pedido["id"]] = True
            return
        acao = str(teste.get("acao") or player_text or "")
        citado = marco_citado(world, acao)
        marco = _do_motor(world, citado["id"]) if citado else None
        if marco is not None and avanca(world, marco, acao, {"testes": [teste]}):
            accepted[marco["id"]] = True
            return


def credita_chegada(world: dict, local: object, accepted: dict, abertura: bool) -> None:
    """Marco de crédito ``local_alcancado``: o herói no ponto do marco (pelo mesmo casamento de nomes que desenha o
    herói no mapa) dá baixa no motor, sem teste e sem o narrador mandar ``marcos``. ``local`` é o lugar da cena depois
    deste turno (o que o motor ou a narração aceita trouxe); vazio, vale o de agora. A abertura não cumpre passo."""
    from app.desfecho import _marcos_narrativos_abertos
    from app.mapas import ponto_do_local, pontos_da_missao

    roteiro = str(world.get("roteiroId") or "")
    if abertura or not roteiro or isinstance(world.get("prova"), dict):
        return
    from app.engine.objetos import cenas_dos_herois

    aqui: set[str] = set()
    for lugar in [local] if local else cenas_dos_herois(world):  # na mesa, o lugar de cada herói (cartão 450)
        ponto = ponto_do_local(roteiro, lugar)
        if ponto is None:
            continue
        # Dois marcos podem dividir o ponto (a origem do canto e os esporos, na primeira câmara): vale o nome do lugar.
        nomes = {_fold(n) for n in ponto.get("nomes") or []}
        aqui |= {str(p["id"]).removeprefix("obj-") for p in pontos_da_missao(roteiro)
                 if str(p["id"]).startswith("obj-") and {_fold(n) for n in p.get("nomes") or []} == nomes}
    for marco in _marcos_narrativos_abertos(world):
        if marco["id"] in aqui and _marco_no_molde(world, marco["id"]).get("credito") == LOCAL_ALCANCADO:
            accepted[marco["id"]] = True
