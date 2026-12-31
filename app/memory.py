"""Multiverso Memory Engine 2.0: extração, recuperação e validação de memória.

Regra de ouro: o motor determina o que aconteceu; a memória preserva; os NPCs sabem o
que descobriram; o narrador conta respeitando tudo isso.

Hierarquia de fontes (aplicada na montagem do contexto e nos conflitos):
1. estado atual do motor; 2. eventos mecânicos confirmados; 3. estado salvo do mundo;
4. memória episódica; 5. memória semântica; 6. resumo; 7. histórico textual; 8. inferências.

Tudo aqui é determinístico (sem chamada de IA). A persistência fica em
``app/memory_store.py``; os objetos e o alcance de diálogo, em ``app/engine/objetos.py``.
"""

from __future__ import annotations

import hashlib
import logging
import re
import unicodedata

from app.disposicao import confirmada
from app.engine import npcs as npcs_engine
from app.engine import objetos as objetos_engine

log = logging.getLogger("rpg.memoria")

HIERARQUIA = (
    "Em caso de conflito vale, nesta ordem: estado atual do mundo > eventos confirmados > "
    "estado salvo do mundo > eventos > fatos > resumo > histórico de mensagens > inferências."
)

# Critérios estruturados de importância (não dependem da IA): 5 nunca some do contexto.
IMPORTANCIA_TEXTO = (
    (5, "promessa", r"\b(promet\w*|jur\w*|juramento|pacto|acordo selado|dou minha palavra)\b"),
    (5, "traicao", r"\b(trai\w*|apunhal\w* pelas costas|vir\w* a casaca)\b"),
    (5, "morte", r"\b(morre\w*|morto|morta|mata\w*|assassin\w*)\b"),
    (4, "escolha", r"\b(escolh\w*|decid\w*|irreversivel|para sempre)\b"),
    (4, "relacao", r"\b(alian\w*|aliad\w*|amizade|inimig\w*|confian\w*|divida|deve um favor)\b"),
    (3, "descoberta", r"\b(descobr\w*|revela\w*|encontr\w*|passagem secreta|segredo)\b"),
    (3, "abandono", r"\b(abandon\w*|deix\w* para tras|larg\w*)\b"),
)

# Linha do motor sem emoji (app/engine/objetos.alcance_dialogo); o 🗣️ antigo ainda é reconhecido.
DIALOGO_SEM_ALCANCE = re.compile(r"^(?:🗣️?\s*)?.+ não está aqui para ouvir você")

LINHA_MOTOR = (
    ("🧩", "identidade_revelada", 5),
    ("🔎", "descoberta", 4),
    ("📦", "objeto", 3),
    ("⚠️", "complicacao", 2),
    ("👁", "reacao_npc", 2),
    ("🤫", "furtividade", 1),
    ("👂", "furtividade", 2),
    ("🗡️", "ataque", 2),
    ("⚔️", "ataque", 2),
    ("🛡️", "ataque_inimigo", 2),
    ("🎲", "rolagem", 1),
)


def _fold(text: object) -> str:
    normalized = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _hash(*partes: object) -> str:
    return hashlib.sha1("|".join(str(p) for p in partes).encode()).hexdigest()[:16]


def estimar_tokens(texto: str) -> int:
    return max(1, len(texto) // 4)


def importancia_do_texto(texto: str) -> tuple[int, str]:
    folded = _fold(texto)
    for nivel, tipo, padrao in IMPORTANCIA_TEXTO:
        if re.search(padrao, folded):
            return nivel, tipo
    return 2, "narrado"


# --------------------------------------------------------------------------- presença e local dos NPCs


def sincronizar_presenca(world: dict, local_antes: str, patch: dict, player_text: str) -> None:
    """Cada NPC fica onde foi visto pela última vez. Só muda de local se acompanhar o protagonista
    (dito pelo jogador ou marcado pelo narrador) ou se o narrador disser que ele chegou."""
    from app.engine import identidade

    local = str(world.get("local") or world.get("lugar") or "")
    moveu = not objetos_engine.mesmo_local(local_antes, local) and bool(local_antes)
    folded = _fold(player_text)
    citados = {_fold(item.get("nome")): item for item in (patch.get("npcs") or []) if isinstance(item, dict) and item.get("nome")}
    for npc in world.get("npcs") or []:
        if not isinstance(npc, dict) or not npc.get("nome"):
            continue
        chave = _fold(npc["nome"])
        primeiro = chave.split()[0] if chave.split() else chave
        no_patch = citados.get(chave) or {}
        acompanha = bool(no_patch.get("acompanha")) or bool(
            re.search(r"\b(com|levo|chamo)\s+(a |o )?" + re.escape(primeiro) + r"\b", folded)
            or re.search(re.escape(primeiro) + r"\s+(vem|me acompanha|me segue|vai comigo)", folded)
        ) or npcs_engine.acompanha(identidade.ator_da_entrada(world, npc))  # o guia da missão (cartão 345)
        if not objetos_engine.local_do_npc(npc, world):
            # Local desconhecido (ou só a região): quem o narrador mostra agora, ou quem estava na cena
            # que está sendo aberta, fica aqui; os demais ficam onde a cena estava.
            npc["local"] = local if (no_patch or not local_antes) else (local_antes or local)
        if moveu and acompanha and objetos_engine.mesmo_local(npc.get("local"), local_antes):
            npc["local"] = local
        elif no_patch.get("chegou") and not moveu:
            npc["local"] = local
        # A marca segue a mesma regra da lista de presentes (objetos_engine.npcs_presentes).
        npc["presente"] = objetos_engine.npc_na_cena(npc, world)


def testemunhas(world: dict) -> list[str]:
    """Quem está na cena e pode ver o protagonista agora."""
    for ator in npcs_engine.atores(world):
        npcs_engine.em_cena(ator, world)  # marca quem entrou em cena (emCena), como antes
    return objetos_engine.npcs_presentes(world)


# --------------------------------------------------------------------------- extração


def extrair(*, antes: dict, depois: dict, resolved: dict, player_text: str, beat: str, patch: dict,
            narracao_valida: bool, turno: int, personagem: str) -> dict:
    """Transforma o turno confirmado em eventos, fatos e conhecimentos (com idempotência)."""
    from app.engine.identidade import nome_conhecido

    eventos: list[dict] = []
    conhecimentos: list[dict] = []
    local = str(depois.get("local") or depois.get("lugar") or "")
    vistos = testemunhas(depois)
    escondido = bool((depois.get("furtivo") or {}).get("escondido"))
    publico_vistos = [] if escondido else vistos

    def evento(tipo, descricao, *, origem, confirmacao, importancia, entidades=(), participantes=(), dedup, testem=None):
        item = {
            "tipo": tipo, "descricao": " ".join(str(descricao).split())[:400], "local": local, "turno": turno,
            "origem": origem, "confirmacao": confirmacao, "importancia": importancia,
            "entidades": [e for e in entidades if e], "participantes": [personagem, *participantes],
            "testemunhas": list(publico_vistos if testem is None else testem), "dedup": dedup,
        }
        eventos.append(item)
        return item

    texto = " ".join(str(player_text or "").split())
    if texto:
        alvo = [n for n in vistos if _fold(n).split()[:1] and re.search(r"\b" + re.escape(_fold(n).split()[0]) + r"\b", _fold(texto))]
        evento("acao_jogador", f"{personagem}: {texto[:200]}", origem="jogador", confirmacao="informado", importancia=1,
               participantes=alvo, dedup=f"t{turno}|jogador")
        for nome in alvo:  # quem ouviu o protagonista sabe o que ele disse, com a origem
            if not escondido and re.search(objetos_engine.FALAR + r"|^\s*\w+\s*,", _fold(texto)):
                conhecimentos.append({"npc": nome, "tipo": "recebido", "conteudo": f"{personagem} disse: {texto[:200]}",
                                      "evento": f"t{turno}|jogador", "origem": personagem, "turno": turno})

    for indice, linha in enumerate(resolved.get("linhas") or []):
        tipo, nivel = "motor", 1
        for prefixo, nome_tipo, peso in LINHA_MOTOR:
            if str(linha).startswith(prefixo):
                tipo, nivel = nome_tipo, peso
                break
        else:
            if DIALOGO_SEM_ALCANCE.search(str(linha)):
                tipo, nivel = "dialogo_sem_alcance", 2
        entidades = [o.get("nome") for o in objetos_engine.objetos(depois) if objetos_engine.citado(o, _fold(linha))]
        privado = tipo in {"furtividade", "rolagem"}
        evento(tipo, linha, origem="motor", confirmacao="confirmado", importancia=nivel, entidades=entidades,
               dedup=f"t{turno}|motor|{indice}|{_hash(linha)}", testem=[] if privado else None)

    local_antes = str(antes.get("local") or antes.get("lugar") or "")
    if local and not objetos_engine.mesmo_local(local_antes, local):
        evento("mudanca_local", f"{personagem} foi de {local_antes or 'o início'} para {local}.", origem="motor",
               confirmacao="confirmado", importancia=3, entidades=[local_antes, local], dedup=f"t{turno}|local|{_hash(local)}")

    for inimigo in depois.get("inimigos") or []:
        anterior = next((i for i in antes.get("inimigos") or [] if i.get("id") == inimigo.get("id")), {})
        if int(inimigo.get("vida") or 0) <= 0 < int(anterior.get("vida") or 0):
            evento("inimigo_derrotado", f"{inimigo.get('nome')} foi derrotado.", origem="motor", confirmacao="confirmado",
                   importancia=4, entidades=[inimigo.get("nome")], dedup=f"t{turno}|derrota|{inimigo.get('id')}")

    progresso_antes = antes.get("progressoConclusao") or {}
    for chave, valor in (depois.get("progressoConclusao") or {}).items():
        if valor and not progresso_antes.get(chave):
            rotulo = next((m.get("rotulo") for m in depois.get("marcosConclusao") or [] if m.get("id") == chave), chave)
            evento("marco", f"Marco cumprido: {rotulo}.", origem="motor", confirmacao="confirmado", importancia=4,
                   dedup=f"marco|{chave}")
    if (depois.get("objetivoStatus") or "ativa") != (antes.get("objetivoStatus") or "ativa"):
        evento("missao", f"Missão {depois.get('objetivoStatus')}: {depois.get('objetivo') or ''}", origem="motor",
               confirmacao="confirmado", importancia=5, dedup=f"t{turno}|missao|{depois.get('objetivoStatus')}")
    if depois.get("derrota") and not antes.get("derrota"):
        evento("derrota", f"{personagem} foi derrotado.", origem="motor", confirmacao="confirmado", importancia=5,
               dedup=f"t{turno}|derrota_pj")

    if narracao_valida and beat:
        nivel, tipo = importancia_do_texto(beat)
        evento(tipo, beat, origem="narrador", confirmacao="narrado", importancia=nivel, dedup=f"t{turno}|beat|{_hash(beat)}")
        for pista in (patch.get("pistas") or [])[:3]:
            evento("pista_narrada", pista, origem="narrador", confirmacao="narrado", importancia=3,
                   dedup=f"pista|{_hash(_fold(pista))}")

    # Conhecimento individual: só quem viu (e só eventos visíveis), nada de saber global.
    for item in eventos:
        if item["importancia"] < 2 or item["tipo"] == "acao_jogador":
            continue
        for nome in item["testemunhas"]:
            conhecimentos.append({"npc": nome, "tipo": "presenciado", "conteudo": item["descricao"], "evento": item["dedup"],
                                  "origem": "visto", "turno": turno})
    for ator in npcs_engine.atores(depois):
        antes_ator = next((a for a in npcs_engine.atores(antes) if a.get("id") == ator.get("id")), {})
        if int(ator.get("suspeita") or 0) > int(antes_ator.get("suspeita") or 0):
            conhecimentos.append({"npc": nome_conhecido(ator), "tipo": "suspeita",
                                  "conteudo": f"Desconfia de movimentação perto de {local or 'onde está'}.",
                                  "origem": "percepcao", "turno": turno, "evento_id": None})

    return {"eventos": eventos, "fatos": fatos_do_mundo(depois, turno), "conhecimentos": conhecimentos}


def fatos_do_mundo(world: dict, turno: int) -> list[dict]:
    """Memória semântica derivada do estado do motor (fonte de maior prioridade)."""
    fatos = []

    def fato(entidade, chave, conteudo, categoria="estado", origem="motor", confianca="confirmado"):
        if conteudo:
            fatos.append({"entidade": entidade, "chave": chave, "conteudo": str(conteudo)[:300], "categoria": categoria,
                          "origem": origem, "confianca": confianca})

    fato("protagonista", "local", world.get("local") or world.get("lugar"), "localizacao")
    fato("protagonista", "objetivo", f"[{world.get('objetivoStatus') or 'ativa'}] {world.get('objetivo') or ''}", "missao")
    for objeto in objetos_engine.objetos(world):
        fato(f"objeto:{objeto['id']}", "posicao", objetos_engine.descrever(objeto), "objeto")
    for npc in world.get("npcs") or []:
        if isinstance(npc, dict) and npc.get("nome"):
            fato(f"npc:{_fold(npc['nome'])}", "local", f"{npc['nome']} está em {npc.get('local') or 'lugar desconhecido'}", "npc")
            if npc.get("disposicao"):
                fato(f"npc:{_fold(npc['nome'])}", "disposicao", f"{npc['nome']}: {npc['disposicao']}", "relacao",
                     **({} if confirmada(npc) == npc["disposicao"] else {"origem": "narrador", "confianca": "narrado"}))
    for inimigo in world.get("inimigos") or []:
        estado = "derrotado" if int(inimigo.get("vida") or 0) <= 0 else ("superado" if inimigo.get("superado") else (
            "em combate" if inimigo.get("ativo") else "fora de combate"))
        fato(f"inimigo:{inimigo.get('id')}", "estado", f"{inimigo.get('nome')}: {estado}", "combate")
    for chave, valor in (world.get("progressoConclusao") or {}).items():
        fato(f"marco:{chave}", "status", f"{chave}: {'cumprido' if valor else 'pendente'}", "missao")
    return fatos


def semear_campanha_antiga(store, saga_id: str, world: dict, summary: str) -> dict:
    """Campanha anterior à Memory Engine: registra o que existe como 'não verificado', sem inventar
    conhecimento de NPC. Idempotente (chaves fixas)."""
    if store.memory_event_count(saga_id) > 0:
        return {"eventos": 0}
    eventos = []
    for indice, item in enumerate(world.get("eventos") or []):
        if isinstance(item, dict) and item.get("descricao"):
            eventos.append({"tipo": str(item.get("tipo") or "registro"), "descricao": f"{item.get('titulo') or ''}: {item['descricao']}",
                            "local": str(item.get("local") or ""), "origem": "migracao", "confirmacao": "nao_verificado",
                            "importancia": 4 if item.get("tipo") in {"derrota", "objetivo"} else 3, "turno": 0,
                            "dedup": f"migr|evento|{indice}|{_hash(item['descricao'])}"})
    for indice, linha in enumerate(line for line in (summary or "").split("\n") if line.strip()):
        texto = linha.strip().lstrip("-").strip()
        nivel, tipo = importancia_do_texto(texto)
        eventos.append({"tipo": tipo, "descricao": texto, "origem": "migracao", "confirmacao": "nao_verificado",
                        "importancia": nivel, "turno": 0, "dedup": f"migr|resumo|{indice}|{_hash(texto)}"})
    for pista in world.get("pistas") or []:
        eventos.append({"tipo": "pista", "descricao": pista, "origem": "migracao", "confirmacao": "nao_verificado",
                        "importancia": 3, "turno": 0, "dedup": f"pista|{_hash(_fold(pista))}"})
    return store.memory_record(saga_id, {"eventos": eventos, "fatos": fatos_do_mundo(world, 0)}, int(world.get("agora") or 0))


# --------------------------------------------------------------------------- recuperação


def _termos_da_acao(world: dict, action: str) -> list[str]:
    folded = _fold(action)
    termos = [w for w in re.findall(r"[a-z]{5,}", folded)][:6]
    for objeto in objetos_engine.objetos(world):
        if objetos_engine.citado(objeto, folded):
            termos.append(str(objeto.get("nome")))
    for npc in world.get("npcs") or []:
        if isinstance(npc, dict) and npc.get("nome") and _fold(npc["nome"]).split()[0] in folded:
            termos.append(str(npc["nome"]))
    return list(dict.fromkeys(termos))


def _linha_evento(evento: dict) -> str:
    selo = {"confirmado": "confirmado", "informado": "dito pelo jogador", "narrado": "narrado",
            "inferido": "inferência", "nao_verificado": "não verificado"}.get(evento["confirmacao"], evento["confirmacao"])
    onde = f" em {evento['local']}" if evento.get("local") else ""
    return f"- [#{evento['ordem']}{onde}; {selo}] {evento['descricao']}"


def _saber_da_pessoa(store, saga_id: str, world: dict, nome: str) -> list[dict]:
    """O que o NPC sabe, também o que foi guardado com o codinome antes da revelação: a pessoa é uma só."""
    from app.engine.identidade import nomes_da_pessoa

    itens = [i for n in nomes_da_pessoa(world, nome) for i in store.npc_knowledge(saga_id, n)]
    return sorted(itens, key=lambda i: int(i.get("turno") or 0))


def recuperar(store, saga_id: str, *, world: dict, action: str, orcamento: int = 500,
              echo_secoes: list | None = None) -> dict:
    """Seleciona o que o narrador precisa, por prioridade, dentro do orçamento de tokens."""
    secoes: list[tuple[str, list[str], str]] = []
    conflitos: list[str] = []

    fatos = store.memory_facts(saga_id)
    vistos: dict[tuple, dict] = {}
    for fato in fatos:
        chave = (fato["entidade"], fato["chave"])
        if chave in vistos:
            conflitos.append(f"{chave[0]}.{chave[1]}")  # dois ativos: vale o mais recente
        vistos[chave] = fato
    # O estado do motor vence: objeto/NPC atuais vêm do mundo, não do fato salvo.
    atuais = [f"- {objetos_engine.descrever(o)}" for o in objetos_engine.objetos(world)]
    presentes = set(objetos_engine.npcs_presentes(world))
    atuais += [f"- {npc['nome']}: {'presente' if npc['nome'] in presentes else 'fora de cena'}"
               f" ({npc.get('local') or 'local não registrado'})"
               for npc in world.get("npcs") or [] if isinstance(npc, dict) and npc.get("nome")]
    secoes.append(("ESTADO ATUAL DE OBJETOS E NPCs (vale sobre qualquer lembrança)", atuais, "estado"))
    # ECHO: consequências ativas e o que os NPCs presentes lembram vêm logo depois do estado do motor.
    secoes.extend(echo_secoes or [])

    termos = _termos_da_acao(world, action)
    relacionados = store.memory_events_about(saga_id, termos, limite=6) if termos else []
    secoes.append(("RELACIONADO À AÇÃO", [_linha_evento(e) for e in relacionados], "relacionado"))
    recentes = [e for e in store.memory_events(saga_id, importancia_min=2, limite=6)]
    secoes.append(("ACONTECIMENTOS RECENTES", [_linha_evento(e) for e in reversed(recentes)], "recente"))
    importantes = store.memory_events(saga_id, importancia_min=4, limite=12)
    secoes.append(("REGISTRO DE FATOS IMPORTANTES (não podem ser esquecidos)", [_linha_evento(e) for e in reversed(importantes)], "importante"))

    conhecimento: dict[str, list[dict]] = {}
    linhas_npc = []
    for nome in testemunhas(world):
        itens = _saber_da_pessoa(store, saga_id, world, nome)
        conhecimento[nome] = itens
        if itens:
            partes = [f"{i['tipo']}{' de ' + i['origem'] if i['tipo'] == 'recebido' else ''}: {i['conteudo']}" for i in itens[-5:]]
            linhas_npc.append(f"- {nome} sabe só isto: " + " | ".join(partes) + ". Não sabe de mais nada que não viu ou não lhe contaram.")
        else:
            linhas_npc.append(f"- {nome} não presenciou nada registrado com o herói; não conhece acontecimentos anteriores.")
    secoes.append(("O QUE CADA NPC PRESENTE SABE (conhecimento individual)", linhas_npc, "npc"))

    usados, descartados, linhas, ja = 0, 0, [HIERARQUIA], set()
    gasto = estimar_tokens(HIERARQUIA)
    for titulo, itens, _motivo in secoes:
        novos = [i for i in itens if i not in ja]
        if not novos:
            continue
        cabecalho = f"{titulo}:"
        if gasto + estimar_tokens(cabecalho) + estimar_tokens(novos[0]) > orcamento:
            descartados += len(novos)
            continue
        linhas.append(cabecalho)
        gasto += estimar_tokens(cabecalho)
        for item in novos:
            custo = estimar_tokens(item)
            if gasto + custo > orcamento:
                descartados += 1
                continue
            linhas.append(item)
            ja.add(item)
            gasto += custo
            usados += 1
    metricas = {"recuperadas": usados, "descartadas": descartados, "tokens": gasto, "conflitos": conflitos,
                "eventosRelevantes": len(relacionados), "termos": termos[:8]}
    log.info("memoria.recuperar", extra={"saga": saga_id, **{k: v for k, v in metricas.items() if k != "termos"}})
    return {"texto": "\n".join(linhas), "metricas": metricas, "conhecimento": conhecimento}


# --------------------------------------------------------------------------- validação da narração

FALA = r"(diz|disse|fala|falou|responde|respondeu|pergunta|perguntou|grita|gritou|sussurra|sussurrou|murmura|comenta)"
# Verbos e expressões que põem alguém NA cena (assistindo a luta, ao lado, reagindo).
PRESENCA = (
    r"(assist\w*|observ\w*|olh\w*|torc\w*|aplaud\w*|acompanh\w*|encar\w*|vigi\w*|testemunh\w*|"
    r"recu\w*|se aproxim\w*|aparec\w*|surg\w*|chega\w*|ao seu lado|ao lado|a seu lado|na plateia|da beira|"
    r"esta(?:o)? (?:ali|aqui|perto)|segur\w* o folego|prend\w* a respiracao)"
)
# Menção legítima de quem está longe: lembrança, plano ou o lugar onde ele está.
# Cartão 326: dizer que a pessoa NÃO está ("Lucrécio não está aqui") é a narração certa, não presença.
AUSENCIA = r"(nao (?:esta|estao|aparec\w*|se ve)|lembr\w*|record\w*|pens\w* em|saudade|em outra cidade|longe daqui|ficou em|ficaram em|esta em|estao em|espera\w* em)"


# Criatura hostil genérica (o motor não cria inimigo pela prosa: só os do roteiro lutam).
CRIATURA = (
    r"(criatura|monstro|fera|besta|bicho|predador|abominacao|aberracao|horda|vulto|coisa|garras|presas|"
    r"lobo|aranha|serpente|cobra|urso|javali|goblin|orc|ogro|troll|esqueleto|zumbi|morto-vivo|demonio|"
    r"bandido|salteador|assaltante|atacante|inimigo|agressor)s?"
)
# Só o presente: "os bandidos atacaram a caravana ontem" é lembrança, não luta agora.
ATAQUE_HOSTIL = (
    r"(atacam?|investem?|arremetem?|saltam? sobre|lancam?-se sobre|se lancam? sobre|avancam? (?:contra|sobre|em sua direcao)|"
    r"cravam?|mordem?|abocanham?|golpeiam?|arranham?|dilaceram?|irrompem?|emergem?|surgem?|partem? para cima)"
)
NEGACAO = r"\b(nada|nenhum|nenhuma|ninguem|nao|nem)\b"
DERROTA = r"(jaz\w*|derrotad[ao]s?|abatid[ao]s?|ja (?:esta|estava|foi) mort[ao]|caid[ao]s? sem vida|sem vida no chao)"


def _inimigos_de_pe(world: dict) -> list[dict]:
    """Mesmo critério de app/story.enemy_engaged: de pé e em combate (ativo ou já ferido)."""
    saida = []
    for inimigo in world.get("inimigos") or []:
        if not isinstance(inimigo, dict) or inimigo.get("superado"):
            continue
        vida = int(inimigo.get("vida") or 0)
        if vida > 0 and (inimigo.get("ativo", True) is not False or vida < int(inimigo.get("vidaMax") or vida)):
            saida.append(inimigo)
    return saida


def inimigo_fantasma(narrativa: str, world: dict, linhas_motor: list[str] | None = None) -> list[str]:
    """Narração com luta que o motor não tem: criatura atacando sem inimigo em combate,
    ou, quando o motor disse que não há inimigo de pé, um inimigo "já derrotado" que nunca existiu."""
    if _inimigos_de_pe(world):
        return []
    problemas = []
    texto = _fold(narrativa)
    for frase in re.split(r"(?<=[.!?…])\s+", texto):
        if re.search(NEGACAO, frase):
            continue
        if re.search(r"\b" + CRIATURA + r"\b[^.!?]{0,60}\b" + ATAQUE_HOSTIL + r"\b", frase):
            problemas.append(
                "INIMIGO: nenhum inimigo está em combate neste momento, e nenhum entrou em cena. "
                "Não descreva criatura atacando nem surgindo para lutar; se o jogador procurou briga, "
                "narre que nada responde por enquanto (silêncio, ruídos, rastros)."
            )
            break
    sem_alvo = any("Não há inimigo de pé" in str(linha) for linha in linhas_motor or [])
    derrotados = [i for i in world.get("inimigos") or [] if isinstance(i, dict) and int(i.get("vida") or 0) <= 0]
    if sem_alvo and not derrotados:
        for frase in re.split(r"(?<=[.!?…])\s+", texto):
            if re.search(r"\b" + CRIATURA + r"\b[^.!?]{0,60}\b" + DERROTA, frase):
                problemas.append("INIMIGO: nenhum inimigo foi derrotado até agora; não diga que um já jaz morto ou derrotado.")
                break
    return problemas


# Cartão 296: grupo ou criatura NOVA chegando à luta ("uma ninhada de tinta surge", "surgem mais dois coelhos").
_NOVOS = (r"(ninhadas?|enxames?|bandos?|matilhas?|hordas?|reforcos?|filhotes|crias|"
          r"mais (?:um|uma|dois|duas|tres|alguns|algumas|\d+) \w+|(?:nov[oa]s?|outr[oa]s?) " + CRIATURA + ")")
_CHEGADA = r"(surgem?|irrompem?|emergem?|aparecem?|brotam?|chegam?|se juntam?)"
REFORCO = re.compile(r"\b" + _NOVOS + r"\b[^.!?]{0,60}\b" + _CHEGADA + r"\b|\b" + _CHEGADA + r"\s+(?:\w+\s+){0,2}?" + _NOVOS + r"\b")


def reforco_inventado(narrativa: str, world: dict) -> list[str]:
    """Na luta, só lutam os inimigos do motor: reforço que a narração faz surgir e o motor não criou é recusado."""
    de_pe = _inimigos_de_pe(world)
    if not de_pe:
        return []  # sem luta, quem cuida é inimigo_fantasma
    nomes = {p for i in world.get("inimigos") or [] if isinstance(i, dict)
             for p in _fold(str(i.get("nome") or "")).split() if len(p) >= 4}
    for frase in re.split(r"(?<=[.!?…])\s+", _fold(narrativa)):
        if re.search(NEGACAO, frase) or not REFORCO.search(frase):
            continue
        if any(re.search(r"\b" + re.escape(n), frase) for n in nomes):
            continue  # é um inimigo que o motor tem
        return [f"INIMIGO: na luta só estão {', '.join(str(i.get('nome')) for i in de_pe)}; o motor não criou "
                "inimigo novo. Não faça surgir reforço, ninhada nem criatura nova: narre só quem está no combate."]
    return []


def _paragrafos(narrativa: str) -> list[str]:
    return [p for p in re.split(r"\n\s*\n|\n", narrativa) if p.strip()]


def conclusao_aceita(world: dict, patch: dict, player_text: str, abertura: bool = False,
                     progresso: dict | None = None) -> bool:
    """O motor aceitaria encerrar a missão com este <estado>? (mesma regra de validate_narrator_patch)."""
    from app.story import validate_narrator_patch

    limpo, updates = validate_narrator_patch(world, dict(patch or {}), player_text, abertura=abertura, progresso=progresso)
    pedido = str(limpo.get("objetivoStatus") or limpo.get("objetivo_status") or "").lower()
    return pedido.startswith("conclu") and not updates.get("encerramentoRecusado")


ACUSACOES = {
    "roubou": ("roubo", "furto"), "furtou": ("furto",), "matou": ("matar", "homicidio"), "assassinou": ("homicidio", "matar"),
    "traiu": ("traicao",), "mentiu": ("mentira",), "atacou": ("ataque",), "ameacou": ("ameaca",),
}


# Ferimento no protagonista (2ª pessoa). Só vale se o PV de fato caiu neste turno.
FERIMENTO = re.compile(
    r"\b(?:"
    r"voce\s+(?:e|foi|esta|fica|acaba)\s+(?:\w+\s+)?(?:ferid[oa]|atingid[oa]|cortad[oa]|machucad[oa]|perfurad[oa]|mordid[oa]|queimad[oa])"
    r"|voce\s+(?:sangra|se\s+fere|se\s+machuca|se\s+corta|leva\s+(?:um|o)\s+golpe|sente\s+(?:a|uma)\s+(?:dor|lamina|pontada))"
    r"|(?:te|lhe)\s+(?:fere|feriu|acerta|acertou|atinge|atingiu|corta|cortou|morde|mordeu|rasga|rasgou|perfura|queima|machuca)"
    r"|(?:seu|sua|teu|tua)\s+(?:braco|ombro|perna|costela|costas|rosto|mao|flanco|peito|testa|lado)\s+(?:sangra|arde|lateja|se\s+abre)"
    r"|(?:corte|ferida|ferimento|talho)\s+(?:fundo\s+|novo\s+)?(?:no|na|em)\s+(?:seu|sua|teu|tua)\b"
    r"|sangue\s+(?:escorre|brota)\s+d[oa]\s+(?:seu|sua)"
    r")"
)


ESTABILIZA = re.compile(r"\b(estabiliz\w*|estavel|estaveis|fora de perigo)\b")
DESPERTA = re.compile(
    r"\b(desperta\w*|acorda\w*|(recobra|recupera)\w* (a |os )?(consciencia|sentidos)|volta a si|"
    r"abre os olhos|(voce|ele|ela) se levanta\w*|levanta-se|fica de pe|poe-se de pe|de pe outra vez|"
    r"volta a ficar de pe|esta consciente)\b"
)
_NEGA = re.compile(r"\b(nao|nem|sem|ainda nao|quase|longe de)\s+(\w+\s+){0,2}$")


def _afirma(regex: re.Pattern, texto: str) -> bool:
    """A frase afirma (não nega) o termo: "não está estável" e "sem despertar" não contam."""
    for match in regex.finditer(texto):
        antes = texto[max(0, match.start() - 30) : match.start()]
        if not _NEGA.search(antes):
            return True
    return False


def contradiz_contra_a_morte(narrativa: str, world: dict) -> list[str]:
    """A prosa diz que o herói caído estabilizou ou despertou sem o motor ter decidido isso."""
    if int(world.get("vida") or 0) > 0 or world.get("morto") or world.get("derrota"):
        return []
    morte = world.get("morte") if isinstance(world.get("morte"), dict) else {}
    texto = _fold(narrativa)
    sucessos, falhas = int(morte.get("sucessos") or 0), int(morte.get("falhas") or 0)
    if not morte.get("estavel") and _afirma(ESTABILIZA, texto):
        return [f"MORTE: o herói NÃO está estável ({sucessos} de 3 sucessos, {falhas} falhas contra a morte). "
                "Só 3 sucessos estabilizam. Narre que ele segue caído e inconsciente, por um fio."]
    if _afirma(DESPERTA, texto):
        estado = "estável, mas inconsciente" if morte.get("estavel") else f"caído ({sucessos} de 3 sucessos)"
        return [f"MORTE: o herói está a 0 PV, {estado}. Ele não desperta, não se levanta e não volta a si "
                "neste turno: isso só acontece com 1 PV (3 sucessos com a luta acabada, ou 20 natural)."]
    return []


def narra_ferimento(narrativa: str) -> bool:
    return FERIMENTO.search(_fold(narrativa)) is not None


# Fase 1d (narração do duelo e da missão): termos da mesa que vazam para a prosa. A mesa já mostra os números;
# a narração conta a cena. Pega "é de perfurantes", "cai para /", "12/20", "INT +0", "CA 15", "3 PV", "d20".
_VAZAMENTO_MECANICO = re.compile(
    r"\be de (?:perfurante|cortante|contundente|fogo|frio|gelo|necrotico|radiante|psiquico|veneno|acido|eletrico|"
    r"relampago|trovao|energetico|forca)s?\b"
    r"|\bcai para\s*/|\b\d+\s*/\s*\d+\b"
    r"|\b(?:for|agi|vig|per|int|ess)\s*[+\u2212-]\s*\d"
    r"|\b(?:ca|cd)\s*\d|\b\d+\s*(?:pv|de dano|pontos de vida)\b|\bd(?:4|6|8|10|12|20)\b"
    # Fase 2, item 13: número em branco ("cai para  PV", "fica com /24", "causa  de dano", "total de , o golpe").
    r"|(?:^|[\s(])/\s*\d|\b(?:para|com|restam|causa\w*|tira\w*|total de|soma\w*)\s{1,3}(?:pv|de dano|de vida|"
    r"pontos de vida|[,.;:])"
)
# Golpe que errou contado como impacto ("ameaça certeira ao peito" com 6 vs CA 15): erro é narrado como erro.
_IMPACTO = re.compile(
    r"\b(?:acerta\w*|atinge|atingiu|atingid[oa]|crava\w*|perfura\w*|rasga\w*|fere|feriu|certeir[oa]s?|em cheio|"
    r"abre um corte|tira sangue|encontra (?:a carne|o peito|o alvo))\b"
)
_ERRO_NA_FRASE = re.compile(r"\b(?:quase|por pouco|raspao|passa (?:rente|longe|perto)|desvia\w*|esquiva\w*|bloqueia\w*|"
                            r"apara\w*|erra\w*|em vao|no vazio|no ar)\b")


def mecanica_na_prosa(narrativa: str, resolved: dict) -> list[str]:
    """Números e termos da mesa na prosa, e o golpe que errou narrado como impacto."""
    problemas = []
    texto = _fold(narrativa)
    if _VAZAMENTO_MECANICO.search(texto):
        problemas.append("MECÂNICA: a narração repete números ou termos da mesa (tipo de dano, PV, CA, CD, dado, "
                         "atributo). Conte a cena sem números: a mesa já mostra o resultado.")
    roll = resolved.get("rolagem") or {}
    # Com um inimigo acertando no mesmo turno, o impacto pode ser dele: a conferência do erro fica de fora.
    inimigo_acertou = any("ataca" in str(linha) and re.search(r"— (?:acerto|crítico)", str(linha))
                          for linha in resolved.get("linhas") or [])
    if roll.get("tipo") in {"ataque", "tecnica"} and roll.get("resultado") not in {"sucesso", "critico"} \
            and not roll.get("efeito") and not inimigo_acertou:
        for frase in re.split(r"(?<=[.!?…])\s+", texto):
            if _IMPACTO.search(frase) and not re.search(NEGACAO, frase) and not _ERRO_NA_FRASE.search(frase):
                problemas.append("MECÂNICA: o golpe ERROU (a mesa mostra o erro). Narre o erro: o golpe passa, é "
                                 "desviado ou bloqueado; nada de acerto, ferida ou impacto certeiro.")
                break
    return problemas



def _fora_de_cena(world: dict) -> list[tuple[str, str]]:
    """(nome, onde está) de quem o estado põe fora da cena: os NPCs do painel e, cartão 326 (Lucrécio no Cais), o ator
    com segredo que ainda não entrou no painel. Só ator com nome próprio ("Lucrécio Dízimo"); o descrito pela
    aparência ("a rival de outra turma") não tem uma palavra que o identifique na prosa."""
    from app.engine.identidade import ator_da_entrada, nome_conhecido

    presentes = {_fold(n) for n in testemunhas(world)}
    npcs = [n for n in world.get("npcs") or [] if isinstance(n, dict) and n.get("nome")]
    fora = [(str(n["nome"]), str(n.get("local") or "outro lugar")) for n in npcs if _fold(n["nome"]) not in presentes]
    no_painel = {a["id"] for n in npcs if (a := ator_da_entrada(world, n))} | {_fold(n["nome"]) for n in npcs}
    for ator in npcs_engine.atores(world):
        nome = nome_conhecido(ator)
        if nome[:1].isupper() and _fold(nome) not in presentes and ator.get("id") not in no_painel \
                and _fold(nome) not in no_painel:
            fora.append((nome, "outro lugar"))
    return fora


def conferir_ausentes(texto: str, world: dict) -> list[str]:
    """PERCEPÇÃO (quem está fora de cena falando com você) e PRESENÇA (descrito na cena, assistindo, reagindo)."""
    problemas: list[str] = []
    for nome, onde in _fora_de_cena(world):
        primeiro = _fold(nome).split()[0]
        if len(primeiro) < 3:
            continue
        if re.search(r"\b" + re.escape(primeiro) + r"\b[^.!?]{0,40}\b" + FALA + r"\b", texto):
            problemas.append(f"PERCEPÇÃO: {nome} está em {onde} e não pode falar com você agora.")
        for frase in re.split(r"(?<=[.!?…])\s+", texto):
            if not re.search(r"\b" + re.escape(primeiro) + r"\b", frase) or re.search(r"\b" + AUSENCIA + r"\b", frase):
                continue
            perto = (r"\b" + re.escape(primeiro) + r"\b[^.!?]{0,60}\b" + PRESENCA + r"\b",
                     r"\b" + PRESENCA + r"\b[^.!?]{0,30}\b" + re.escape(primeiro) + r"\b")
            if any(re.search(padrao, frase) for padrao in perto):
                problemas.append(f"PRESENÇA: {nome} não está nesta cena (está em {onde}); "
                                 "não o descreva aqui, assistindo nem reagindo.")
                break
    return problemas

def validar(narrativa: str, *, world: dict, resolved: dict, conhecimento: dict | None = None,
            missao_encerra: bool = False, certezas: dict | None = None, vida_antes: int | None = None) -> list[str]:
    """Contradições objetivas entre a prosa e o que o motor/memória confirmam."""
    problemas: list[str] = []
    texto = _fold(narrativa)
    roll = resolved.get("rolagem") or {}

    # MORTE (v99): caído a 0 PV só "estabiliza" com 3 sucessos e só desperta/levanta com 1 PV (3 sucessos
    # e luta acabada, ou 20 natural). O motor decide; a prosa não adianta.
    problemas.extend(contradiz_contra_a_morte(narrativa, world))

    # VIDA: ferimento narrado precisa de PV perdido; sem dano do motor, o texto não diz que feriu.
    if vida_antes is not None and narra_ferimento(narrativa):
        vida_agora = int(world.get("vida") or 0) + int(world.get("vidaTemp") or 0)
        if vida_agora >= int(vida_antes):
            problemas.append(
                "VIDA: a narração diz que você foi ferido, mas você não perdeu PV neste turno. "
                "Descreva o golpe passando de raspão, bloqueado ou evitado, sem ferimento."
            )

    # MECÂNICA: número do dado diferente do rolado; missão concluída sem estar.
    for match in re.finditer(r"\b(tirou|tira|rolou|rola|o dado (?:deu|mostra|marca)|resultado de)\s+(?:um |uma )?(\d{1,2})\b", texto):
        numero = int(match.group(2))
        validos = {int(roll.get(k) or -1) for k in ("usado", "total")} | {int(d) for d in roll.get("dados") or []}
        if roll and numero not in validos:
            problemas.append(f"MECÂNICA: a narração cita o dado {numero}, mas o dado deu {roll.get('usado')} (total {roll.get('total')}).")
    if not missao_encerra and (world.get("objetivoStatus") or "ativa") != "concluida" and re.search(
        r"\b(missao|objetivo)\s+(esta\s+|foi\s+)?(concluid[ao]|cumprid[ao]|complet[ao])\b", texto
    ):
        problemas.append("MISSÃO: a narração dá a missão como concluída, mas ela continua ativa.")

    problemas.extend(mecanica_na_prosa(narrativa, resolved))
    # Fase 2, item 23: alvo, atores, PV, mochila e decisão contra o motor e o Diário.
    problemas.extend(conferir_alvo_e_atores(narrativa, world, resolved))
    problemas.extend(conferir_vida_e_mochila(narrativa, world, resolved))
    problemas.extend(conferir_de_pe_e_preso(narrativa, world))
    problemas.extend(conferir_golpes_contados(narrativa, resolved))
    problemas.extend(conferir_decisao(narrativa, world))

    # INVENTÁRIO e OBJETOS.
    local = world.get("local") or world.get("lugar")
    for objeto in objetos_engine.objetos(world):
        for termo in objetos_engine.termos(objeto):
            alvo = r"(?:a |o |as |os |sua |seu )?" + re.escape(termo)
            carrega = re.search(r"\bvoce\s+(?:ainda\s+)?(carrega|segura|leva|traz|tem nas maos|abraca)\s+" + alvo, texto)
            if carrega and objeto.get("portador") != "protagonista":
                problemas.append(f"INVENTÁRIO: a narração diz que você carrega {objeto.get('nome')}, mas {objetos_engine.descrever(objeto)}.")
            pega = re.search(r"\bvoce\s+(pega|apanha|recolhe|agarra)\s+" + alvo, texto)
            if pega and objeto.get("portador") != "protagonista" and not objetos_engine.mesmo_local(objeto.get("local"), local):
                problemas.append(f"OBJETOS: {objeto.get('nome')} não está neste local ({objetos_engine.descrever(objeto)}).")
    problemas.extend(objeto_com_outra_pessoa(narrativa, world))

    # PERCEPÇÃO/ALCANCE e PRESENÇA: quem está fora de cena não fala com você nem é descrito aqui.
    problemas.extend(conferir_ausentes(texto, world))

    # INIMIGO: luta que o motor não sustenta (monstro inventado, ou "já derrotado" sem derrota).
    # Turno com luta resolvida pelo motor (golpe, ataque inimigo): a prosa pode contá-la mesmo
    # que o último inimigo tenha caído agora. Só vale sem luta nenhuma no turno.
    linhas_motor = [str(linha) for linha in resolved.get("linhas") or []]
    luta_no_turno = (roll.get("tipo") in {"ataque", "tecnica"}
                     or any(linha.startswith(("⚔️", "🛡️", "↺", "🗡️", "✨", "🎲 Iniciativa")) for linha in linhas_motor))
    if not luta_no_turno:
        problemas.extend(inimigo_fantasma(narrativa, world, linhas_motor))
    problemas.extend(reforco_inventado(narrativa, world))

    # CONHECIMENTO: NPC presente citando objeto/pessoa que só conhece quem viu.
    if conhecimento:
        entidades = {str(o.get("nome")): o for o in objetos_engine.objetos(world)}
        for nome, itens in conhecimento.items():
            sabe = _fold(" ".join(i["conteudo"] for i in itens))
            primeiro = _fold(nome).split()[0] if _fold(nome).split() else ""
            for paragrafo in _paragrafos(narrativa):
                fp = _fold(paragrafo)
                if not primeiro or primeiro not in fp or not re.search(FALA + r"|[\"“«—]", fp):
                    continue
                pares = re.findall(r"[\"“«]([^\"”»]+)[\"”»]|—\s*([^—\n]+)", paragrafo)
                falas = " ".join(x or y for x, y in pares)
                ff = _fold(falas)
                for entidade, objeto in entidades.items():
                    termo = _fold(entidade)
                    visivel = objetos_engine.mesmo_local(objeto.get("local"), local) or objeto.get("portador") == "protagonista"
                    if termo and termo in ff and termo not in sabe and not visivel:
                        problemas.append(f"CONHECIMENTO: {nome} fala de {entidade}, mas não presenciou nem soube disso.")
    # ECHO: NPC não afirma como fato o que só suspeita ou ouviu dizer.
    for nome, por_tipo in (certezas or {}).items():
        primeiro = _fold(nome).split()[0] if _fold(nome).split() else ""
        for paragrafo in _paragrafos(narrativa):
            fp = _fold(paragrafo)
            if not primeiro or primeiro not in fp:
                continue
            for verbo, tipos in ACUSACOES.items():
                if re.search(r"\bvoce\s+(\w+\s+)?" + verbo + r"\b", fp):
                    certeza = max((por_tipo.get(t, -1) for t in tipos), default=-1)
                    if certeza < 2:
                        problemas.append(f"CONHECIMENTO: {nome} afirma como fato que você {verbo}, mas "
                                         + ("só tem rumor ou suspeita." if certeza >= 0 else "não sabe disso."))
    # Os segredos de NPC já têm guarda própria (app/engine/npcs.py, vazamentos).
    return list(dict.fromkeys(problemas))


def narrativa_segura(resolved: dict, world: dict, acao: str = "") -> str:
    """Quando o narrador insiste em contradizer: uma cena curta e fiel ao resultado do motor."""
    roll = resolved.get("rolagem") or {}
    local = world.get("local") or world.get("lugar") or "o lugar"
    if int(world.get("vida") or 0) <= 0 and not world.get("morto") and not world.get("derrota"):
        morte = world.get("morte") if isinstance(world.get("morte"), dict) else {}
        if morte.get("estavel"):
            return "Você está estável, mas segue caído e inconsciente. O mundo continua à sua volta, sem você."
        return (f"Você segue caído, entre a consciência e o escuro ({int(morte.get('sucessos') or 0)} de 3 sucessos "
                "contra a morte). Ainda não está estável.")
    if roll.get("resultado") == "sucesso":
        nucleo = "A tentativa dá certo, do jeito que os dados mostraram."
    elif roll.get("resultado") == "falha":
        nucleo = "A tentativa não sai como você queria, do jeito que os dados mostraram."
    elif _acao_curta(acao):
        nucleo = f"Você faz o que disse: “{_acao_curta(acao)}”."
    else:
        nucleo = "Você age, e o mundo responde sem pressa."
    return f"{nucleo} Em {local}, a cena continua à sua volta, à espera do seu próximo passo."


def _alvo_ferido(antes: dict, depois: dict) -> tuple[str, int, bool]:
    """Inimigo que perdeu PV neste turno: (nome, PV perdidos, caiu)."""
    vida_antes = {str(e.get("nome")): int(e.get("vida") or 0)
                  for e in (antes.get("inimigos") or []) if isinstance(e, dict) and e.get("nome")}
    for inimigo in depois.get("inimigos") or []:
        if not isinstance(inimigo, dict) or not inimigo.get("nome"):
            continue
        nome = str(inimigo["nome"])
        perdeu = vida_antes.get(nome, 0) - int(inimigo.get("vida") or 0)
        if perdeu > 0:
            return nome, perdeu, int(inimigo.get("vida") or 0) <= 0
    return "", 0, False


def _alvo_provavel(antes: dict) -> str:
    vivos = [str(e.get("nome")) for e in (antes.get("inimigos") or [])
             if isinstance(e, dict) and e.get("nome") and int(e.get("vida") or 0) > 0
             and not e.get("superado") and not e.get("recuou")]
    return vivos[0] if len(vivos) == 1 else ""


def _contexto_da_cena(depois: dict, acao: str) -> list[str]:
    """Uma frase de cena para a narração de reserva: onde o herói está e quem acompanha. Nada mecânico."""
    from app.engine.objetos import npcs_presentes

    local = str(depois.get("local") or depois.get("lugar") or "").strip()
    nomes = npcs_presentes(depois)[:3]
    if not local and not nomes:
        return []
    frase = f"Em {local}, a cena segue à sua volta" if local else "A cena segue à sua volta"
    if nomes:
        quem = nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]
        frase += f"; {quem} {'acompanha' if len(nomes) == 1 else 'acompanham'} o que você faz"
    return [frase + "."]


def _acao_curta(acao: str) -> str:
    texto = re.sub(r"\s+", " ", str(acao or "")).strip().rstrip(".!;,")
    return texto if len(texto) <= 90 else texto[:87].rstrip() + "…"


def narrativa_de_reserva(resolved: dict, antes: dict, acao: str = "") -> str:
    """Narração curta quando o narrador (IA) falha depois que os dados já rolaram.

    Só conta o que o motor já decidiu (acerto, dano, teste), para o turno seguir sem perder nem
    repetir o resultado. Ex.: "Seu golpe acerta o Guardião: 5 de dano."
    """
    roll = resolved.get("rolagem") or {}
    depois = resolved.get("mundo") or antes
    tipo = str(roll.get("tipo") or "")
    resultado = str(roll.get("resultado") or "")
    rotulo = str(roll.get("rotulo") or "").strip()
    nome, dano, caiu = _alvo_ferido(antes, depois)
    alvo = nome or _alvo_provavel(antes)
    frases: list[str] = []
    if tipo in {"ataque", "tecnica"}:
        golpe = "Sua técnica" if tipo == "tecnica" else "Seu golpe"
        if resultado == "sucesso":
            # Cartão 290c: o dano que o motor mostrou, não os PV que restavam (golpe que mata: "dano 8" virava "2").
            dano = int(roll.get("dano") or 0) or dano
            if alvo and dano:
                frases.append(f"{golpe} acerta: {alvo} sofre {dano} de dano.")
            else:
                frases.append(f"{golpe} acerta.")
            if caiu:
                frases.append(f"{alvo} cai.")
        else:
            frases.append(f"{golpe} erra; {alvo} segue de pé." if alvo else f"{golpe} erra desta vez.")
    else:
        # Teste ou ação sem rolagem: o resultado do motor, a ação dita pelo jogador e a cena (Fase 0, item 10).
        citada = _acao_curta(acao)
        if resultado == "sucesso":
            frases.append((f"Você consegue ({rotulo})" if rotulo else "A tentativa dá certo")
                          + (f": “{citada}”." if citada else "."))
        elif resultado == "falha":
            frases.append((f"Não dá certo desta vez ({rotulo})" if rotulo else "A tentativa não dá certo desta vez")
                          + (f": “{citada}”." if citada else "."))
        else:
            frases.append(f"Você faz o que disse: “{citada}”." if citada else "Você age, e o mundo responde.")
        frases.extend(_contexto_da_cena(depois, acao))
    vida_antes = int(antes.get("vida") or 0)
    vida_depois = int(depois.get("vida") or 0)
    if vida_depois < vida_antes:
        frases.append(f"Você perde {vida_antes - vida_depois} PV.")
    from app.desfecho import frase_da_decisao

    # Nota 91: a escolha que fecha a missão não termina perguntando o próximo passo, como um turno comum.
    frases.append(frase_da_decisao(antes, depois) or "O que você faz agora?")
    return " ".join(frases)


def transmissoes(store, saga_id: str, world: dict, patch: dict, turno: int) -> list[dict]:
    """NPC A conta a B: só vale se os dois estão na cena e A sabe do assunto. A origem fica gravada."""
    presentes = {_fold(n): n for n in testemunhas(world)}
    novos = []
    for item in (patch.get("transmissoes") or [])[:4]:
        if not isinstance(item, dict):
            continue
        de, para = presentes.get(_fold(item.get("de"))), presentes.get(_fold(item.get("para")))
        sobre = [w for w in re.findall(r"[a-z]{5,}", _fold(item.get("sobre")))]
        if not de or not para or de == para or not sobre:
            continue
        for saber in _saber_da_pessoa(store, saga_id, world, de):
            if saber["tipo"] in {"presenciado", "recebido", "conhecimento"} and any(w in _fold(saber["conteudo"]) for w in sobre):
                novos.append({"npc": para, "tipo": "recebido", "conteudo": saber["conteudo"], "evento_id": saber["evento"],
                              "origem": de, "turno": turno})
                break
    return novos


def diagnostico(tipo: str, turno: int, dados: dict) -> dict:
    log.info("memoria.%s", tipo, extra={"turno": turno})
    return {"tipo": tipo, "turno": turno, "dados": dados}


# --------------------------------------------------------------------------- Fase 2, item 23: conferência ampliada
# Atores, alvo, resultado, PV, decisão e inventário conferidos contra o evento do motor e o Diário da Guilda.
_GOLPE_NO_ALVO = (r"(?:acerta\w*|atinge|atingiu|fere|feriu|corta|cortou|rasga|rasgou|perfura|perfurou|crava\w*|"
                  r"derruba\w*|golpeia|golpeou|abate|abateu)")
_ATAQUE_DO_ATOR = r"(?:ataca\w*|avanca\w*|investe|golpeia|morde|desfere|arremete\w*|salta sobre|parte para cima|" \
                  r"recua\w*|foge|fugiu|se afasta\w*|se levanta\w*|se ergue\w*|rosna\w*)"  # Nota 91: morto não recua
_ILESO = re.compile(r"\bvoce\s+(?:esta|segue|continua|permanece)\s+(?:ainda\s+)?(?:ileso|ilesa|intact[oa]|inteir[oa])\b"
                    r"|\bsem um (?:unico )?arranhao\b|\bnenhum ferimento em voce\b")
_QUASE_MORTO = re.compile(r"\b(?:a beira da morte|quase mort[oa]|mal (?:se aguenta|consegue ficar) de pe|"
                          r"por um fio|ferimentos graves|sangrando muito)\b")
_BEBE_POCAO = re.compile(r"\bvoce\s+(?:bebe|toma|engole|vira)\s+(?:a |uma |sua |o |seu )?(?:ultima\s+)?"
                         r"(?:pocao|frasco|elixir|tonico)\b")
_PERGUNTA_DECISAO = re.compile(r"\b(?:o que (?:voce )?(?:vai )?(?:decide|escolhe|fara)|qual (?:sera a sua|e a sua) "
                               r"(?:escolha|decisao)|voce (?:decide|escolhe)\s*\?)")


def _primeiros_nomes(nome: str) -> list[str]:
    return [p for p in re.findall(r"\w+", _fold(nome)) if len(p) >= 4]


def _cita(frase: str, nome: str) -> bool:
    return any(re.search(r"\b" + re.escape(p) + r"\b", frase) for p in _primeiros_nomes(nome))


def conferir_alvo_e_atores(narrativa: str, world: dict, resolved: dict) -> list[str]:
    """O golpe narrado cai no alvo que o motor rolou, e inimigo caído não volta a atacar."""
    problemas: list[str] = []
    texto = _fold(narrativa)
    frases = re.split(r"(?<=[.!?…])\s+", texto)
    roll = resolved.get("rolagem") or {}
    inimigos = [i for i in world.get("inimigos") or [] if isinstance(i, dict) and i.get("nome")]
    chave = str(roll.get("alvoChave") or "")
    if chave and roll.get("tipo") in {"ataque", "tecnica"} and roll.get("resultado") in {"sucesso", "critico"}:
        alvo = next((i for i in inimigos if _fold(str(i.get("id") or i.get("nome"))) == chave), None)
        outros = [i for i in inimigos if i is not alvo and not set(_primeiros_nomes(i["nome"]))
                  & set(_primeiros_nomes((alvo or {}).get("nome") or ""))]
        for frase in frases:
            if not re.search(r"\b" + _GOLPE_NO_ALVO + r"\b", frase) or re.search(NEGACAO, frase):
                continue
            errado = next((i for i in outros if _cita(frase, i["nome"]) and not (alvo and _cita(frase, alvo["nome"]))), None)
            if errado:
                problemas.append(f"ALVO: a rolagem do golpe foi contra {alvo['nome'] if alvo else 'outro alvo'}, não "
                                 f"contra {errado['nome']}. Narre o golpe no alvo certo.")
                break
    linhas = " ".join(str(linha) for linha in resolved.get("linhas") or [])
    golpe_no_turno = roll.get("tipo") in {"ataque", "tecnica"}
    for inimigo in inimigos:
        alvo_do_golpe = golpe_no_turno and (not chave or _fold(str(inimigo.get("id") or inimigo.get("nome"))) == chave)
        if int(inimigo.get("vida") or 0) > 0 or alvo_do_golpe or _cita(_fold(linhas), inimigo["nome"]):
            continue  # de pé, ou caiu neste turno (a prosa pode contar o último golpe dele)
        for frase in frases:
            if _cita(frase, inimigo["nome"]) and re.search(r"\b" + _ATAQUE_DO_ATOR + r"\b", frase) \
                    and not re.search(NEGACAO, frase):
                problemas.append(f"ATORES: {inimigo['nome']} já caiu (confirmado). Ele não ataca, não avança nem recua; "
                                 "narre só quem está de pé.")
                break
    return problemas


# Nota 91 (auditoria jogada de 30/12, Caçada do Crocodilo): a prosa dizia que o crocodilo "tomba imóvel" e ele seguia
# na luta com 1 PV; dizia "você se solta, escapando do aperto" e o motor mantinha o herói Agarrado.
_QUEDA_FINAL = (r"(?:tomba\w*|morre|morreu|sem vida|jaz|inerte|cai morto|desaba morto|"
                r"(?:da|deu|solta|soltou) (?:o|seu) ultimo suspiro|para de respirar)")
_SE_SOLTA = re.compile(r"\bvoce\s+(?:enfim\s+|finalmente\s+|consegue\s+)?(?:se solta|se livra|se desvencilha|se liberta|"
                       r"escapa d[oa] (?:aperto|agarr\w*|mandibula|bocarra|presa|abraco)|arranca[- ]se)\b"
                       r"|\bse solta\w*,? escapando\b|\bescapando do aperto\b")


def conferir_de_pe_e_preso(narrativa: str, world: dict) -> list[str]:
    """Inimigo de pé não tomba nem morre na prosa; herói Agarrado não se solta sem o motor soltar."""
    from app.engine import condicoes as cond

    problemas: list[str] = []
    texto = _fold(narrativa)
    frases = re.split(r"(?<=[.!?…])\s+", texto)
    de_pe = _inimigos_de_pe(world)
    for inimigo in de_pe:
        if not inimigo.get("nome") or cond.tem(inimigo, "caido"):
            continue  # Caído (Derrubar) pode tombar na prosa: está no chão, vivo
        sozinho = len(de_pe) == 1
        for frase in frases:
            citado = _cita(frase, str(inimigo["nome"])) or (sozinho and re.search(r"\b" + CRIATURA + r"\b", frase))
            if citado and re.search(r"\b" + _QUEDA_FINAL + r"\b", frase) and not re.search(NEGACAO, frase):
                problemas.append(f"INIMIGO DE PÉ: {inimigo['nome']} segue na luta ({int(inimigo.get('vida') or 0)} PV). "
                                 "Não narre que ele tomba, morre ou fica sem vida; narre que ele cambaleia e continua.")
                break
    if cond.tem(world, "agarrado") and int(world.get("vida") or 0) > 0:
        if any(_SE_SOLTA.search(frase) and not re.search(NEGACAO, frase) for frase in frases):
            problemas.append("AGARRADO: você continua Agarrado (o motor não soltou). Não narre que se solta ou escapa; "
                             "narre o aperto que continua.")
    return problemas


# Nota 91: a mesa rolou 1 golpe e a prosa contava 3 ("você desfere três golpes"). A prosa não conta mais golpes do
# herói do que o motor rolou (roll["golpes"] só existe com 2 ou mais).
_NUMEROS = {"dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5}
_GOLPES_CONTADOS = re.compile(
    r"\b(?:voce|seus|suas)\b[^.!?]{0,40}?\b(dois|duas|tres|quatro|cinco)\s+(?:\w+\s+)?"
    r"(?:golpes|cortes|estocadas|ataques|investidas|socos|talhos|disparos|flechas)\b"
    r"|\bvoce\s+(?:\w+\s+)?(?:golpeia|corta|ataca|acerta|fere|estoca|atinge|dispara)\w*\s+(?:\w+\s+){0,3}?"
    r"(duas|tres|quatro|cinco) vezes\b")


def conferir_golpes_contados(narrativa: str, resolved: dict) -> list[str]:
    """Golpe do herói que a prosa multiplica: "três golpes" quando o motor rolou um."""
    roll = resolved.get("rolagem") or {}
    if roll.get("tipo") not in {"ataque", "tecnica"}:
        return []
    rolados = len(roll.get("golpes") or []) or 1
    for match in _GOLPES_CONTADOS.finditer(_fold(narrativa)):
        if _NUMEROS[match.group(1) or match.group(2)] > rolados:
            return [f"GOLPES: o motor rolou {rolados} golpe(s) seu(s) neste turno. Narre {rolados}, não mais."]
    return []


def conferir_vida_e_mochila(narrativa: str, world: dict, resolved: dict) -> list[str]:
    """PV dito na prosa bate com o do motor, e poção bebida existe ou foi gasta pelo motor."""
    problemas: list[str] = []
    texto = _fold(narrativa)
    vida, vida_max = int(world.get("vida") or 0), max(1, int(world.get("vidaMax") or 1))
    if vida > 0 and vida * 2 < vida_max and _ILESO.search(texto):
        problemas.append(f"VIDA: o herói está ferido ({vida} de {vida_max} PV). Não diga que está ileso.")
    if vida >= vida_max and _QUASE_MORTO.search(texto):
        problemas.append("VIDA: o herói está com a Vida cheia. Não diga que está à beira da morte.")
    if _BEBE_POCAO.search(texto):
        linhas = _fold(" ".join(str(linha) for linha in resolved.get("linhas") or []))
        gasta_pelo_motor = re.search(r"\b(pocao|frasco|elixir|tonico|bebe|cura)\b", linhas)
        tem = any(re.search(r"\b(pocao|frasco|elixir|tonico)\b", _fold(item.get("nome") if isinstance(item, dict) else item))
                  for item in world.get("inventario") or [])
        if not gasta_pelo_motor and not tem:
            problemas.append("INVENTÁRIO: o herói não tem poção na mochila e não gastou nenhuma neste turno. "
                             "Não narre que ele bebe uma.")
    return problemas


_SEGURA = r"(?:segura|seguram|carrega|carregam|leva|levam|traz|trazem|abraca|abracam|guarda|guardam|aperta|apertam|tem)"


def _pessoas_da_cena(world: dict) -> list[list[str]]:
    """Cada pessoa conhecida com os nomes dela: o ator junta codinome e, depois da revelação, nome real e termos."""
    grupos: list[list[str]] = []
    for ator in npcs_engine.atores(world):
        nomes = [ator.get("nomePublico"), ator.get("referencia")]
        if ator.get("revelado"):
            nomes += [ator.get("nomeReal"), *(ator.get("termos") or [])]
        grupos.append([str(n) for n in nomes if n])
    soltos = [str(item.get("nome")) for item in [*(world.get("npcs") or []), *(world.get("inimigos") or [])]
              if isinstance(item, dict) and item.get("nome")]
    for nome in soltos:
        if not any(npcs_engine.mesma_pessoa(nome, outro) for grupo in grupos for outro in grupo):
            grupos.append([nome])
    return grupos


def _pessoa_citada(grupos: list[list[str]], palavras: list[str]) -> list[str] | None:
    citadas = {p for p in palavras if len(p) >= 3 and p not in {"voce", "ela", "ele", "elas", "eles", "que", "quem"}}
    return next((g for g in grupos if citadas & {w for nome in g for w in npcs_engine.chave_npc(nome).split()}), None)


def objeto_com_outra_pessoa(narrativa: str, world: dict) -> list[str]:
    """Playtest do Farol (21/12, achado 8): a caixa de Maíra apareceu nas mãos de Elói sem o motor ter movido nada.

    A prosa que põe um objeto rastreado nas mãos de uma pessoa conhecida que não é quem está com ele é barrada."""
    texto = _fold(narrativa)
    grupos = _pessoas_da_cena(world)
    problemas: list[str] = []
    for objeto in objetos_engine.objetos(world):
        portador = str(objeto.get("portador") or "")
        for grupo in _quem_segura(texto, objeto, grupos):
            if portador and portador != "protagonista" and any(npcs_engine.mesma_pessoa(portador, n) for n in grupo):
                continue
            problemas.append(f"OBJETOS: a narração põe {objeto.get('nome')} com {grupo[0]}, mas "
                             f"{objetos_engine.descrever(objeto)}. A narração não muda um objeto de mãos.")
            break
    return problemas


def _quem_segura(texto: str, objeto: dict, grupos: list[list[str]]) -> list[list[str]]:
    """As pessoas conhecidas que a prosa põe segurando o objeto ("nas mãos de Elói", "Elói segura a caixa")."""
    achados: list[list[str]] = []
    for termo in objetos_engine.termos(objeto):
        alvo = re.escape(termo)
        trechos = [m.group(1) for m in re.finditer(r"\b" + alvo + r"\b[^.!?]{0,40}?\bnas maos d[eoa]s?\s+((?:\w+\s*){1,2})", texto)]
        trechos += [m.group(1) for m in re.finditer(r"((?:\w+\s+){1,3})" + _SEGURA + r"\s+(?:a |o |as |os |sua |seu )?" + alvo + r"\b", texto)]
        achados += [g for g in (_pessoa_citada(grupos, t.split()) for t in trechos) if g is not None]
    return achados


def conferir_decisao(narrativa: str, world: dict) -> list[str]:
    """Decisão já registrada (escolha consequente ou marco de decisão) não volta como pergunta."""
    if not _PERGUNTA_DECISAO.search(_fold(narrativa)):
        return []
    from app.escolhas import da_missao, feita
    from app.story_progresso import mission_markers

    progresso = world.get("progressoConclusao") or {}
    finais = [m for m in mission_markers(world) if m.get("tipo") == "final"]
    final_pendente = any(not progresso.get(m.get("id")) for m in finais)
    escolha_pendente = bool(da_missao(world)) and not feita(world)
    algo_decidido = bool(feita(world)) or any(progresso.get(m.get("id")) for m in finais)
    if algo_decidido and not final_pendente and not escolha_pendente \
            and (world.get("objetivoStatus") or "ativa") != "concluida":
        return ["DECISÃO: a decisão desta missão já foi tomada e está no Diário da Guilda. Não pergunte de novo; "
                "narre a consequência dela."]
    return []
