"""Progresso da missão no turno: marcos do roteiro, inimigo final engajado, vitória sem luta e decisão final
explícita do jogador.

Saiu do ``app/story.py`` na Fase 3 do plano de melhoria. O ``story.py`` continua exportando os mesmos nomes.
"""

from __future__ import annotations

import re
import unicodedata


# ---------------------------------------------------------------------------
# Validação do que a IA devolve no <estado>. A IA sugere; o jogo decide.
# ---------------------------------------------------------------------------
MARKER_KEYS = {
    "causa_descoberta": "causaDescoberta",
    "guardiao_derrotado": "guardiaoDerrotado",
    "escolha_final": "escolhaFinal",
}


_LEGACY_MARKERS = {
    "causa_descoberta": ("causaDescoberta", "Causa do farol descoberta", "narrativo"),
    "guardiao_derrotado": ("guardiaoDerrotado", "Guardião superado", "inimigo"),
    "escolha_final": ("escolhaFinal", "Destino da caixa decidido", "final"),
}


def mission_markers(world: dict) -> list[dict]:
    """Marcos de conclusão da missão. Missões salvas antes desta versão usam a lista antiga."""
    markers = world.get("marcosConclusao")
    if isinstance(markers, list) and markers:
        return [item for item in markers if isinstance(item, dict) and item.get("id")]
    legacy = []
    for marker in world.get("marcosConclusaoRequeridos") or []:
        if marker in _LEGACY_MARKERS:
            key, label, kind = _LEGACY_MARKERS[marker]
            legacy.append({"id": key, "rotulo": label, "tipo": kind})
    return legacy


_PROVOKE_WORDS = r"\b(provoco|provocar|ameaco|ameacar|desafio|desafiar|insulto|grito com|empurro|invado|arrombo)\b"


# Formas de superar um inimigo sem luta (5e: social, furtividade, astúcia). Precisam vir do jogador.
_PEACEFUL_WORDS = (
    r"\b(mostro|mostrar|apresento|exibo|ergo|levanto|convenco|convencer|persuado|negocio|negociar|"
    r"converso|conversar|falo com|explico|peco passagem|peco para passar|ofereco|suborno|subornar|"
    r"me rendo|trato|acordo|me esgueiro|esgueirar|passo escondido|contorno|contornar|distraio|distrair|"
    r"engano|enganar|blefo|acalmo|acalmar|intimido|intimidar)\b"
)


def markers_satisfied(world: dict, progress: dict | None = None, *, kinds: tuple[str, ...] = ("narrativo", "inimigo", "final")) -> bool:
    """Os marcos exigidos pelo roteiro (dos tipos pedidos) estão cumpridos."""
    progress = progress if progress is not None else (world.get("progressoConclusao") or {})
    return all(bool(progress.get(item["id"])) for item in mission_markers(world) if item.get("tipo") in kinds)


def pronto_para_decidir(world: dict, progress: dict | None = None) -> bool:
    """A decisão final já pode fechar a missão: os marcos do meio cumpridos, ou o fim liberado porque a história
    contornou os passos narrativos (app/desfecho.py, FIM LIBERADO). O chefe nunca é pulado: ele precisa ter sido
    vencido (morto, rendido ou convencido cara a cara, app/engine/chefe.py)."""
    if markers_satisfied(world, progress, kinds=("narrativo", "inimigo")):
        return True
    from app.desfecho import fim_liberado

    return fim_liberado(world) and markers_satisfied(world, progress, kinds=("inimigo",))


def _final_enemy(world: dict) -> dict | None:
    return next((item for item in world.get("inimigos") or [] if item.get("final")), None)


def enemy_engaged(enemy: dict | None) -> bool:
    """De pé e em combate: marcado como ativo ou já ferido (esteve na luta)."""
    if not enemy or enemy.get("superado") or enemy.get("recuou"):
        return False
    hp = int(enemy.get("vida") or 0)
    if hp <= 0:
        return False
    return enemy.get("ativo", True) is not False or hp < int(enemy.get("vidaMax") or hp)


# Perícias que superam o chefe sem zerar o PV dele: as sociais, cara a cara e só com o 20 natural (app/engine/chefe.py).
# Passar escondido (furtividade) não vence o chefe desde 15/12 (o chefe sempre aparece, pedido do Erick).
PERICIAS_SEM_LUTA = frozenset({"persuasao", "enganacao", "intimidacao", "atuacao"})


# Regra do inimigo final (item 5 do ajuste origem/admin/CD/marcos):
# "dano_ou_teste": PV a 0, ou teste de PERICIAS_SEM_LUTA com o 20 natural no turno, contra o chefe.
# "teste_ferido": igual, mas convencer/render só com o inimigo a metade do PV ou menos.
# "so_dano": só PV a 0 (o motor marca em _mark_engine_progress).
REGRA_INIMIGO_FINAL = "dano_ou_teste"


def progresso_do_turno(resolvidos: list[dict] | dict | None, antes: dict | None = None) -> dict:
    """O que o motor confirmou neste turno: teste bem-sucedido e/ou inimigo caído.

    Marco narrativo só avança com progresso real (teste vencido ou combate vencido); ação trivial
    sem teste nunca completa marco sozinha. O olhar geral da cena ("Observar a cena", app/engine/npcs.olhar_geral)
    também não conta: é teste fácil sem alvo, e contava como progresso (relato do Wendel, 15/12)."""
    if isinstance(resolvidos, dict) or resolvidos is None:
        resolvidos = [resolvidos] if resolvidos else []
    testes = []
    for res in resolvidos:
        roll = (res or {}).get("rolagem") or {}
        if roll.get("tipo") == "teste" and roll.get("resultado") == "sucesso" and not roll.get("repetida") \
                and not roll.get("olharGeral"):
            testes.append(roll)
    de_pe_antes = {
        str(e.get("id") or e.get("nome")) for e in (antes or {}).get("inimigos") or []
        if isinstance(e, dict) and int(e.get("vida") or 0) > 0
    }
    caiu = False
    for res in resolvidos:
        for e in ((res or {}).get("mundo") or {}).get("inimigos") or []:
            if isinstance(e, dict) and str(e.get("id") or e.get("nome")) in de_pe_antes and int(e.get("vida") or 0) <= 0:
                caiu = True
    # Bug 14 (15/12): teste que falhou neste turno (e nenhum vencido): a pista da falha é só parcial, com custo.
    falhou = not testes and any(((res or {}).get("rolagem") or {}).get("tipo") == "teste"
                                and ((res or {}).get("rolagem") or {}).get("resultado") == "falha" for res in resolvidos)
    return {"testes": testes, "inimigoCaiu": caiu, **({"falhou": True} if falhou else {})}


def _venceu_sem_luta(progresso: dict | None, enemy: dict | None) -> bool:
    """Inimigo final superado sem zerar o PV, pela regra escolhida (REGRA_INIMIGO_FINAL). Só cara a cara: o teste
    social contra o próprio chefe, com o 20 natural (app/engine/chefe.py). Passar escondido não vence o chefe."""
    from app.engine.chefe import convenceu

    if REGRA_INIMIGO_FINAL == "so_dano" or not enemy or int(enemy.get("vida") or 0) <= 0:
        return False
    testes = [r for r in (progresso or {}).get("testes") or [] if r.get("pericia") in PERICIAS_SEM_LUTA and convenceu(r)]
    if not testes:
        return False
    if REGRA_INIMIGO_FINAL == "teste_ferido":
        return int(enemy.get("vida") or 0) * 2 <= int(enemy.get("vidaMax") or enemy.get("vida") or 0)
    return True


# Comer o objeto também decide o destino dele (relato do Wendel: "comi os frutos"). "como" sozinho é ambíguo
# ("como assim?"): só vale seguido de artigo ou número ("como um dos frutos", "como os frutos").
_COMER = (r"\b(comi|comer|comemos|comeu|devor\w*|engul\w*|engol\w*|mord[oi])\b"
          r"|\bcomo (?:o|a|os|as|um|uma|dois|duas|tres|todos|todas|mais|outro|outra|esse|este|aquele)\b")

# Decisões que não têm volta: valem mesmo antes da hora (app/story._decisao_antecipada). "Guardo os frutos" ou
# "entrego a caixa à capitã" no começo da missão não decidem o destino; comer, queimar e enterrar, sim.
_DECISAO_SEM_VOLTA = (r"\b(destru\w*|queim\w*|enterr\w*|afund\w*|sepult\w*|rasg\w*)\b"
                      r"|\b(jog\w*|atir\w*|lan[cç]\w*)\b.{0,40}\b(ao mar|no mar|na agua|no fogo|na fogueira)\b|" + _COMER)


# Decisão final explícita: o jogador diz o que faz com o objeto do objetivo (entregar, abrir, queimar...).
_DECISAO_WORDS = (
    r"\b(decid\w*|escolh\w*|entreg\w*|devolv\w*|escond\w*|abr[eoi]\w*|destru\w*|queim\w*|guard\w*|"
    r"fico com|levo|levar|jog\w*|quebr\w*|confront\w*|us[oa]r?|prometo|prometer|aceit\w*|recus\w*|"
    r"confi[oa]r?|confiar|libert\w*|lacr\w*|sel[oa]r?|dou|dar|vend\w*|rasg\w*|enterr\w*|afund\w*|defend\w*|proteg\w*)\b"
    r"|" + _COMER
)


_PALAVRAS_GENERICAS_MARCO = {"destino", "decidido", "decidida", "decidir", "escolhido", "escolhida", "quem"}


def decisao_final_explicita(world: dict, player_text: str, marco: dict | None = None, *, sem_volta: bool = False) -> bool:
    """O jogador tomou a decisão final do objetivo com as próprias palavras, citando o objeto dela.

    "Entrego a caixa a Maíra" decide "Destino da caixa decidido"; "desligo o mecanismo da lanterna" não.
    O objeto sai do rótulo do marco final (palavras de 4+ letras, comparadas pelo começo)."""
    folded = _fold_text(player_text or "")
    if folded.rstrip().endswith("?"):
        return False  # "devo entregar a caixa?" é pergunta, não decisão
    from app.desfecho import decisao_no_desfecho

    if not sem_volta and decisao_no_desfecho(world, player_text):
        # Desfecho (só falta a decisão): qualquer verbo forte de decisão basta, sem a palavra do rótulo.
        return True
    if not folded or re.search(_DECISAO_SEM_VOLTA if sem_volta else _DECISAO_WORDS, folded) is None:
        return False
    if marco is None:
        marco = next((m for m in mission_markers(world) if m.get("tipo") == "final"), None)
    if not marco:
        return False
    alvo = [w for w in re.findall(r"\w+", _fold_text(str(marco.get("rotulo") or ""))) if len(w) >= 4]
    alvo = [w for w in alvo if w not in _PALAVRAS_GENERICAS_MARCO]
    palavras = [w for w in re.findall(r"\w+", folded) if len(w) >= 4]
    return any(p[:5] == a[:5] for a in alvo for p in palavras)


def _fold_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))
