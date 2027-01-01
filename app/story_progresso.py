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


def markers_satisfied(world: dict, progress: dict | None = None, *, kinds: tuple[str, ...] = ("narrativo", "inimigo", "fuga", "final")) -> bool:
    """Os marcos exigidos pelo roteiro (dos tipos pedidos) estão cumpridos."""
    progress = progress if progress is not None else (world.get("progressoConclusao") or {})
    return all(bool(progress.get(item["id"])) for item in mission_markers(world) if item.get("tipo") in kinds)


def pronto_para_decidir(world: dict, progress: dict | None = None) -> bool:
    """A decisão final já pode fechar a missão: os marcos do meio cumpridos, ou o fim liberado porque a história
    contornou os passos narrativos (app/desfecho.py, FIM LIBERADO). O chefe nunca é pulado: ele precisa ter sido
    vencido (morto, rendido ou convencido cara a cara, app/engine/chefe.py)."""
    if markers_satisfied(world, progress, kinds=("narrativo", "inimigo", "fuga")):
        return True
    from app.desfecho import fim_liberado

    return fim_liberado(world) and markers_satisfied(world, progress, kinds=("inimigo", "fuga"))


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
            acao = str(((res or {}).get("mundo") or {}).get("ultimaAcao") or "")
            testes.append({**roll, "acao": acao} if acao else roll)  # de quem rolou: na mesa, cada um tem a sua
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
    r"\b(decid(?!ir\b)\w*|escolh(?!er\b)\w*|entreg\w*|devolv\w*|escond\w*|abr[eoi]\w*|destru\w*|queim\w*|guard\w*|"
    r"fico com|levo|levar|jog\w*|quebr\w*|confront\w*|us[oa]r?|prometo|prometer|aceit\w*|recus\w*|"
    r"confi[oa]r?|confiar|libert\w*|lacr\w*|sel[oa]r?|dou|dar|vend\w*|rasg\w*|enterr\w*|afund\w*|defend\w*|proteg\w*)\b"
    r"|" + _COMER
)


# "Ainda não decidi": a escolha segue por fazer.
_SEM_DECIDIR = re.compile(r"\bnao (?:\w+ )?decid\w*")


_PALAVRAS_GENERICAS_MARCO = {"destino", "decidido", "decidida", "decidir", "escolhido", "escolhida", "quem"}


def decisao_final_explicita(world: dict, player_text: str, marco: dict | None = None, *, sem_volta: bool = False,
                            ignorar: str = "") -> bool:
    """O jogador tomou a decisão final do objetivo com as próprias palavras, citando o objeto dela.

    "Entrego a caixa a Maíra" decide "Destino da caixa decidido"; "desligo o mecanismo da lanterna" não.
    O objeto sai do rótulo do marco final (palavras de 4+ letras, comparadas pelo começo).
    Viajar não decide: nem a finalidade da viagem ("sigo para o topo para decidir o destino da caixa", o botão do
    mapa) nem o nome do lugar contam como verbo (playtest do Farol, 21/12). ``ignorar`` é a expressão com o nome do
    chefe ("Guardião" não é "guardo"); sai só depois da viagem, para não cortar o nome do lugar ("Topo do farol")."""
    folded = _fold_text(player_text or "")
    if folded.rstrip().endswith("?"):
        return False  # "devo entregar a caixa?" é pergunta, não decisão
    from app.engine.objetos import entrega_recusada

    if entrega_recusada(world, player_text) is not None:
        # A entrega que o motor recusou ("Ninguém com esse nome está aqui...") não aconteceu: não decide o fim, nem
        # pelo narrador nem pelo desfecho, e nada é pago sem o ato final (reteste do Bambu, 23/12).
        return False
    from app.desfecho import decisao_no_desfecho
    from app.marco_acao import _sem_nomes, sem_viagem

    folded = _SEM_DECIDIR.sub(" ", sem_viagem(world, folded))
    verbos = _sem_nomes(world, folded)
    if ignorar:
        folded, verbos = re.sub(ignorar, " ", folded), re.sub(ignorar, " ", verbos)
    if not sem_volta and decisao_no_desfecho(world, verbos):
        # Desfecho (só falta a decisão): qualquer verbo forte de decisão basta, sem a palavra do rótulo.
        return True
    if not folded or re.search(_DECISAO_SEM_VOLTA if sem_volta else _DECISAO_WORDS, verbos) is None:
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


# ---------------------------------------------------------------------------
# Fase 1d+1e (Frente A, campanha em grupo): marco de chegada e marco ligado a um inimigo.
# ---------------------------------------------------------------------------
# Marco de chegada ("A Ponte Velha do Relento alcançada"): chegar é um evento, não um teste. Antes ele só contava
# com um teste novo vencido no mesmo turno; "chego à Ponte" nem pedia teste e o marco travava.
_CHEGADA_ROTULO = re.compile(r"\b(alcancad[oa]s?|chegad[oa]s?|chegar|alcancar|atingid[oa]s?)\b")
_CHEGADA_ACAO = re.compile(
    r"\b(chego|chegamos|chegar|chegando|alcanco|alcancamos|alcancar|atinjo|vou ate|vamos ate|sigo ate|seguimos ate|"
    r"corro ate|corremos ate|atravesso|atravessamos|entro|entramos|subo|desco|avanco ate|avancamos ate)\b")


def marco_de_chegada(item: dict | None) -> bool:
    return bool(item) and bool(_CHEGADA_ROTULO.search(_fold_text(str((item or {}).get("rotulo") or ""))))


def acao_de_chegada(folded: str) -> bool:
    return bool(_CHEGADA_ACAO.search(folded or ""))


# Marco narrativo que pertence a um inimigo (roteiro, marco) -> id do inimigo. "Descobrir quem oferece o atalho"
# estava ligado à Zuleica, que RECUSA o atalho; quem oferece é o Severino. Agora descobrir, vencer, entregar ou
# acusar o Severino credita o marco (a pista da Zuleica continua valendo: o cartão dela leva a ele).
MARCO_DO_INIMIGO = {("grupo-provas-1", "atalhoDescoberto"): "severino_atalho"}
_ACUSAR = re.compile(r"\b(acuso|acusar|denuncio|denunciar|entrego|entregar|aponto|apontar|desmascaro|desmascarar|"
                     r"desminto|desmentir|revelo|revelar|descubro|descobrir|identifico|identificar)\b")


_LUGAR_AMBIGUO = frozenset({"tarde", "ultimo", "fundo", "centro", "linha", "cidade"})
_PALAVRAS_DE_LUGAR_VAZIAS = frozenset({"alcancada", "alcancado", "chegada", "chegado", "chegar", "alcancar", "atingida",
                                        "atingido", "segura", "seguro", "aberta", "aberto"})


def chegada_pelo_evento(world: dict, folded: str, moved: bool, progress: dict) -> list[str]:
    """Marcos de chegada que a ação cumpre sozinha: o jogador diz que vai até o lugar do marco ("chego à Ponte")."""
    if not (moved or acao_de_chegada(folded)):
        return []
    cumpridos = []
    for item in mission_markers(world):
        if item.get("tipo") != "narrativo" or progress.get(item["id"]) or not marco_de_chegada(item):
            continue
        lugar = [w for w in re.findall(r"[a-z]+", _fold_text(str(item.get("rotulo") or "")))
                 if len(w) >= 4 and w not in _PALAVRAS_DE_LUGAR_VAZIAS]
        # O substantivo do lugar ("ponte" em "A Ponte Velha do Relento alcançada"): "Estrada do Relento" não vale.
        # Lugar ambíguo ("A tarde guardada", "O último patamar", "O fundo do Poço") fica com o narrador.
        if not lugar or lugar[0] in _LUGAR_AMBIGUO:
            continue
        from app.engine import viagem
        from app.engine.npcs import marco_bloqueado

        if marco_bloqueado(world, item["id"]) or viagem.marco_bloqueado(world, item["id"]):
            continue  # identidade (pistas) e chegada do navio continuam com o motor
        if re.search(rf"\b{re.escape(lugar[0])}\b", folded or ""):
            cumpridos.append(item["id"])
    return cumpridos


def marcos_do_inimigo(world: dict, folded: str, avancou: bool, progress: dict) -> list[str]:
    """Os marcos de MARCO_DO_INIMIGO que este turno cumpre: o inimigo caiu, foi superado ou rendido, ou o jogador
    o acusou ou entregou pelo nome (com teste vencido, ou com o verbo de acusar e o nome dele)."""
    roteiro = str(world.get("roteiroId") or "")
    cumpridos = []
    for (rid, marco), inimigo_id in MARCO_DO_INIMIGO.items():
        if rid != roteiro or progress.get(marco):
            continue
        inimigo = next((e for e in world.get("inimigos") or [] if isinstance(e, dict) and e.get("id") == inimigo_id), None)
        if inimigo is None:
            continue
        vencido = int(inimigo.get("vida") or 0) <= 0 or inimigo.get("superado") or inimigo.get("rendido")
        nomes = [w for w in _fold_text(str(inimigo.get("nome") or "")).split() if len(w) >= 4]
        citado = any(re.search(rf"\b{re.escape(w)}\b", folded or "") for w in nomes)
        if vencido or (citado and (avancou or _ACUSAR.search(folded or ""))):
            cumpridos.append(marco)
    return cumpridos


def falta_do_marco(world: dict, item: dict, progress: dict | None = None) -> str:
    """O que falta para um marco aberto, em uma frase curta para a tela ("falta: …"). Vazio se já cumprido."""
    progress = progress if progress is not None else (world.get("progressoConclusao") or {})
    chave, tipo = str(item.get("id") or ""), item.get("tipo")
    if progress.get(chave):
        return ""
    inimigo_id = MARCO_DO_INIMIGO.get((str(world.get("roteiroId") or ""), chave))
    if inimigo_id:
        inimigo = next((e for e in world.get("inimigos") or [] if e.get("id") == inimigo_id), None)
        nome = (inimigo or {}).get("nome") or "o responsável"
        return f"descobrir, vencer ou acusar {nome}"
    from app.engine.npcs import atores

    for ator in atores(world):
        if ator.get("marcoAoIdentificar") == chave and not ator.get("revelado"):
            reveladas = sum(int(p.get("peso") or 1) for p in ator.get("pistas") or [] if p.get("revelada"))
            precisa = int(ator.get("pistasParaIdentificar") or 1)
            from app.engine.npcs import nome_em_cena

            return f"identificar {nome_em_cena(world, ator)} ({min(reveladas, precisa)}/{precisa} pistas)"
        if (ator.get("travessia") or {}).get("marco") == chave:
            return f"passar por {ator.get('nomePublico') or 'quem guarda o lugar'} (Furtividade; às claras, ele vem em alerta; ou à força)"
    if tipo == "inimigo":
        final = _final_enemy(world)
        return f"superar {final.get('nome')}" if final else "superar o inimigo final"
    if tipo == "fuga":
        from app.engine import fuga

        return fuga.falta(world, chave)
    if tipo == "final":
        return "decidir juntos, depois dos outros marcos"
    if marco_de_chegada(item):
        return "chegar lá (diga que vai até o lugar)"
    return "agir e passar no teste de dado"


def chegada_conta(item: dict, moved: bool, folded: str, avancou: bool = False) -> bool:
    """O marco narrativo conta: houve teste ou luta vencida, ou é marco de chegada e o herói se moveu ou a ação diz
    que chegou (Fase 1d: chegar é evento, sem teste)."""
    return avancou or (marco_de_chegada(item) and (moved or acao_de_chegada(folded)))


def marcos_por_evento(world: dict, folded: str, avancou: bool, moved: bool, progress: dict, accepted: dict,
                      abertura: bool = False) -> None:
    """Fase 1d: o marco do inimigo vem do próprio inimigo (Severino) e chegar ao lugar do marco é o evento."""
    if abertura:
        return
    for chave in marcos_do_inimigo(world, folded, avancou, {**progress, **accepted}):
        accepted[chave] = True
    for chave in chegada_pelo_evento(world, folded, moved, {**progress, **accepted}):
        accepted[chave] = True


def _ordem_do_turno(ordem: list[dict], turno: int, marcos: list[dict]) -> list[dict]:
    """Cartão 154: o bloco final de ``ordem`` que é deste turno fica na ordem do roteiro (estável); o que veio de
    turnos anteriores não se move. Os pulados do turno continuam antes do primeiro inimigo/final que os ultrapassou,
    mesmo que o roteiro ponha o passo narrativo depois dele."""
    inicio = len(ordem)
    while inicio and ordem[inicio - 1].get("turno") == turno:
        inicio -= 1
    if len(ordem) - inicio < 2:
        return ordem
    posicao = {m["id"]: i for i, m in enumerate(marcos)}
    tipo = {m["id"]: m.get("tipo") for m in marcos}
    bloco = sorted(ordem[inicio:], key=lambda item: posicao.get(item.get("id"), len(marcos)))
    corte = next((i for i, item in enumerate(bloco) if tipo.get(item.get("id")) in {"inimigo", "final"}), None)
    if corte is not None:
        atrasados = [item for item in bloco[corte:] if item.get("estado") == "pulado"]
        resto = [item for item in bloco[corte:] if item.get("estado") != "pulado"]
        bloco = bloco[:corte] + atrasados + resto
    return ordem[:inicio] + bloco


def registrar_ordem(world: dict, antes: dict | None) -> list[str]:
    """Fase 2, item 3: marcos na ordem do evento, e o marco ultrapassado aparece como "pulado".

    - Cada marco que passou a valer neste turno entra em ``world["marcosOrdem"]`` com o turno e o estado
      ("cumprido" ou "pulado"); a tela lista os feitos nessa ordem.
    - Quando o chefe cai ou a decisão final é tomada com passos narrativos ainda abertos, esses passos foram
      ultrapassados: viram "pulado" na hora (antes do marco que os ultrapassou), nunca em silêncio.
    Devolve os ids que viraram "pulado" agora.
    """
    from app.desfecho import CONTORNADO, foi_pulado

    progresso = world.get("progressoConclusao")
    if not isinstance(progresso, dict):
        return []
    antes = antes or {}
    marcos = mission_markers(world)
    novos = [m for m in marcos if progresso.get(m["id"]) and not antes.get(m["id"])]
    pulados: list[str] = []
    if any(m.get("tipo") in {"inimigo", "final"} for m in novos):
        for m in marcos:
            if m.get("tipo") == "narrativo" and not progresso.get(m["id"]):
                progresso[m["id"]] = CONTORNADO
                pulados.append(m["id"])
    # Cartão 398: o passo que estava pulado e foi jogado depois sai da posição de pulado e entra agora, cumprido.
    cumpridos_depois = {m["id"] for m in marcos if foi_pulado(antes.get(m["id"]))
                        and progresso.get(m["id"]) and not foi_pulado(progresso.get(m["id"]))}
    novos += [m for m in marcos if m["id"] in cumpridos_depois and m not in novos]
    ordem = [dict(item) for item in world.get("marcosOrdem") or [] if isinstance(item, dict)
             and item.get("id") not in cumpridos_depois]
    ja = {item.get("id") for item in ordem}
    turno = int(world.get("turnoAtual") or 0)
    por_id = {m["id"]: m for m in marcos}
    # Os pulados entram antes do marco que os ultrapassou; dentro do turno, _ordem_do_turno põe o resto na do roteiro.
    sequencia = [por_id[i] for i in pulados] + [m for m in novos if m["id"] not in pulados]
    sequencia += [m for m in marcos if progresso.get(m["id"]) and m["id"] not in ja
                  and m not in sequencia]  # mundos gravados antes desta versão: entram uma vez, na ordem do roteiro
    for m in sequencia:
        if m["id"] in ja:
            continue
        estado = "pulado" if foi_pulado(progresso.get(m["id"])) else "cumprido"
        ordem.append({"id": m["id"], "turno": turno, "estado": estado})
        ja.add(m["id"])
    world["marcosOrdem"] = _ordem_do_turno(ordem, turno, marcos)
    world["progressoConclusao"] = progresso
    return pulados


def chefe_creditado_pelo_motor(world: dict, antes: dict) -> None:
    """Cartão 342: o motor creditou o chefe (dano, convencido, negociado). Pelo atalho pago (app/engine/chefe.py), os
    passos narrativos que o herói foi direto ultrapassar viram "pulado": sem isto a Praga ficava com o rastro 0/1 para
    sempre. Sem atalho o passo segue aberto e ainda se cumpre depois do chefe (o diário do Corvo-Marinho, bug 1)."""
    if world.get("atalhoChefePago"):
        registrar_ordem(world, antes)


def como_creditou(world: dict, aceitos: dict, progresso: dict | None) -> dict[str, str]:
    """O caminho de cada marco narrativo aceito neste turno, pelo que o motor confirmou: o teste vencido ou a luta."""
    testes = (progresso or {}).get("testes") or []
    rotulo = str(testes[0].get("rotulo") or "").strip() if testes else ""
    como = f"teste de {rotulo}" if rotulo else "em combate" if (progresso or {}).get("inimigoCaiu") and not testes else ""
    if not como:
        return {}
    return {m["id"]: como for m in mission_markers(world) if m.get("tipo") == "narrativo" and aceitos.get(m["id"]) is True}


def anotar_caminho(world: dict, como: dict | None) -> None:
    """Guarda em ``marcosOrdem`` como cada marco foi creditado, para o Diário (app/diario_guilda.py)."""
    for item in world.get("marcosOrdem") or []:
        if (como or {}).get(item.get("id")) and item.get("estado") != "pulado":
            item["como"] = como[item["id"]]
