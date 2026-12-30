"""Combate que não empaca (ajustes gerais, item 2).

- Se o herói não ataca (conversa, observa, hesita, faz um teste), o inimigo usa a vez dele: ataca quem
  está ao alcance ou avança sobre quem se afastou. A luta nunca fica parada.
- Fugir e negociar no meio da luta são testes de verdade, com a CD do árbitro (rótulo → número no
  motor). Sucesso muda o mundo (a luta acaba ou o inimigo aceita o acordo); falha dá a vez ao inimigo.
- Inimigo só sai da luta com dano real ou por um desses testes: o narrador não derruba ninguém sozinho.

As funções usam os auxiliares de ``app.engine.resolve`` (importados na hora, para não haver ciclo).
"""

from __future__ import annotations

import functools

import re

from app.engine import chefe
from app.engine.tipos import pe_atual

FUGA_RE = (
    r"\b(fujo|fugir|fuja|fuga|escapo|escapar|bato em retirada|saio correndo|corro para longe|"
    r"corro dali|dou no pe|me mando)\b"
)
# A negação colada no verbo nega a fuga em vez de pedi-la: "não fujo", "não vou fugir", "nunca fujo", "sem fugir".
_NEGACAO_DA_FUGA = re.compile(r"\b(nao|nunca|jamais|sem)(\s+(vou|quero|pretendo|mais))*\s*$")


def fuga_pedida(folded: str) -> bool:
    """O texto pede fuga de verdade (cartão 150): vale um casamento de FUGA_RE que não esteja negado.

    "Não fujo! Ataco o Guardião" é um ataque claro; sem isto, a palavra negada disparava a pergunta
    "Atacar ou fugir?" (e, vindo do árbitro, a própria fuga)."""
    return any(not _NEGACAO_DA_FUGA.search(folded[: m.start()]) for m in re.finditer(FUGA_RE, folded))
NEGOCIO_RE = (
    r"\b(negoci\w*|tregua|rendo|rende\w*|renda-se|acordo|proponho|proposta|poupe|poupar|"
    r"baixe a arma|abaixe a arma|baixa a arma|parlament\w*|convenc\w*|persuad\w*|intimid\w*|"
    r"deixa eu passar|me deixe passar|me deixa passar|desista|desistir da luta)\b"
)
SOCIAIS = ("persuasao", "enganacao", "intimidacao", "atuacao")


def _sem_rodada_de_luta(world: dict) -> bool:
    """Duelo e campanha em grupo têm turnos próprios; o herói caído já rola contra a morte."""
    return bool(world.get("pvp") or world.get("heroiChave") or world.get("rodadaGrupo") is not None)


def quer_fugir(intent: dict, folded: str) -> bool:
    return intent.get("intencao") in {"fugir", "fuga", "escapar"} or fuga_pedida(folded)


def quer_negociar(intent: dict, folded: str) -> bool:
    if intent.get("tipo") in {"ataque", "tecnica"}:
        return False
    if intent.get("intencao") in {"negociar", "render", "parlamentar", "influenciar", "intimidar"}:
        return True
    if intent.get("pericia") in SOCIAIS:
        return True
    return re.search(NEGOCIO_RE, folded) is not None


def _cd(intent: dict, bonus: int, mode: str, profile: str) -> int:
    from app.engine import testes
    from app.engine.math import dc_from_label

    rotulo = str(intent.get("dificuldade") or "") or "medio"
    cd = testes.calibrar_cd(dc_from_label(rotulo, mode=mode, profile=profile), rotulo, bonus)
    return max(5, min(cd, 20 if mode != "saga" else {"facil": 20, "normal": 25, "brutal": 30}.get(profile, 25)))


def _melhor_pericia(character, sheet: dict, world: dict, opcoes: tuple[tuple[str, str], ...]):
    """A perícia que mais ajuda o herói entre as opções (a escolha mais justa para o jogador)."""
    from app.engine.resolve import _bonus_and_sides
    from app.engine.sheet import pericias_proficientes

    melhor = None
    for pericia, atributo in opcoes:
        proficiente = pericia in pericias_proficientes(sheet)
        flat, adv, dis, notas = _bonus_and_sides(character, sheet, world, kind="pericia", ability=atributo,
                                                 proficient=proficiente, skill=pericia)
        if melhor is None or flat > melhor[2]:
            melhor = (pericia, atributo, flat, adv, dis, notas, proficiente)
    return melhor


def _rolar(character, sheet: dict, world: dict, seed: str, rotulo: str, pericia_escolhida, cd: int,
           vantagem: bool, intent: dict) -> dict:
    from app.engine.resolve import SKILL_NAMES, _merge_advantage, _roll_d20_for
    from app.engine.rng import roller
    from app.engine.math import modifier
    from app.engine.sheet import proficiency_bonus

    pericia, atributo, flat, adv, dis, notas, proficiente = pericia_escolhida
    adv = adv or vantagem  # a fonte (Pés de Corredor, inimigo muito ferido) já sai numa linha própria
    notas = list(notas)
    adv, dis = _merge_advantage(intent.get("vantagem") or "nenhuma", adv, dis, notas)
    dados, usado, modo = _roll_d20_for(sheet, roller(seed + "|" + rotulo), adv, dis)
    total = usado + flat
    sucesso = total >= cd
    nome = SKILL_NAMES.get(pericia, pericia)
    modo_txt = f", {modo} [{', '.join(str(n) for n in dados)}]" if modo != "normal" else ""
    linha = f"🎲 {rotulo} — {nome}{modo_txt}: {usado} + {flat} = {total} vs CD {cd} — {'sucesso' if sucesso else 'falha'}"
    if notas:
        linha += " · " + ", ".join(notas)
    rolagem = {
        "dados": dados, "modo": modo, "usado": usado, "mod": flat,
        "prof": proficiency_bonus(sheet) if proficiente else 0, "total": total, "cd": cd,
        "resultado": "sucesso" if sucesso else "falha", "margem": total - cd, "tipo": "teste", "rotulo": nome,
        "pericia": pericia, "atributo": atributo, "modAtributo": modifier(character.attributes.get(atributo, 10)),
    }
    if intent.get("motivoCd"):
        rolagem["motivoCd"] = intent["motivoCd"]
    return {"linha": linha, "rolagem": rolagem, "sucesso": sucesso}


def fuga_ou_negociacao(character, world: dict, sheet: dict, intent: dict, folded: str, action: str,
                       seed: str, mode: str, profile: str, prefixo: list[str]) -> dict | None:
    """Fugir ou negociar no meio da luta. None = não é nenhum dos dois (ou não há luta)."""
    from app.engine.resolve import _active_enemies, _pick_target

    if _sem_rodada_de_luta(world) or int(world.get("vida") or 0) <= 0:
        return None
    vivos = _active_enemies(world)
    if not vivos:
        return None
    res = None
    if quer_fugir(intent, folded):
        res = _fugir(character, world, sheet, intent, folded, action, seed, mode, profile, prefixo, vivos)
    elif quer_negociar(intent, folded):
        alvo = _pick_target(world, intent, folded)
        if alvo is not None:
            res = _negociar(character, world, sheet, intent, action, seed, mode, profile, prefixo, alvo)
    if res is not None:
        # Falhou (ou sobrou outro inimigo de pé): quem está na luta usa a vez dele.
        res["vezDoInimigo"] = True
    return res


def _fugir(character, world, sheet, intent, folded, action, seed, mode, profile, prefixo, vivos) -> dict:
    from app.engine import habilidades as habs
    from app.engine.resolve import _finish

    escolha = _melhor_pericia(character, sheet, world, (("atletismo", "forca"), ("acrobacia", "agilidade")))
    cd = _cd(intent, escolha[2], mode, profile)
    linhas = list(prefixo)
    vantagem = habs.tem(sheet, "fuga")
    if vantagem:
        linhas.append("Pés de Corredor: vantagem para fugir.")
    teste = _rolar(character, sheet, world, seed, "Fuga", escolha, cd, vantagem, intent)
    linhas.append(teste["linha"])
    nomes = ", ".join(str(e.get("nome") or "Opositor") for e in vivos)
    if teste["sucesso"]:
        # A luta acaba: o inimigo continua vivo (nada de marco de "superado"), só perdeu o herói de vista.
        for inimigo in vivos:
            inimigo["recuou"] = True
            inimigo["heroiFugiu"] = True
        world["zona"] = "longe"
        if (world.get("iniciativa") or {}).get("ativa"):
            world["iniciativa"] = {**world["iniciativa"], "ativa": False}
        linhas.append(f"🏃 Você escapa da luta. {nomes} perde você de vista; ainda está de pé, e a missão segue.")
        world["fugaDoCombate"] = True
    else:
        linhas.append(f"🏃 A fuga falha: {nomes} fecha o caminho.")
    intencao = {**intent, "tipo": "pericia", "intencao": "fugir", "falha": "nenhum", "condicao": ""}
    return _finish(character, world, sheet, action, linhas, teste["rolagem"], intencao, success=teste["sucesso"],
                   seed=seed, mode=mode, profile=profile)


def _negociar(character, world, sheet, intent, action, seed, mode, profile, prefixo, alvo) -> dict:
    from app.engine.resolve import _finish
    from app.story import mission_markers

    pedida = intent.get("pericia") if intent.get("pericia") in SOCIAIS else ""
    atributo_social = "essencia"
    opcoes = ((pedida, atributo_social),) if pedida else (("persuasao", atributo_social), ("intimidacao", atributo_social))
    escolha = _melhor_pericia(character, sheet, world, opcoes)
    cd = _cd(intent, escolha[2], mode, profile)
    linhas = list(prefixo)
    ferido = int(alvo.get("vida") or 0) <= int(alvo.get("vidaMax") or alvo.get("vida") or 1) // 2
    if ferido:
        linhas.append(f"{alvo.get('nome') or 'O inimigo'} está muito ferido: vantagem para negociar.")
    teste = _rolar(character, sheet, world, seed, "Negociação", escolha, cd, ferido, intent)
    # Com o chefe, só o 20 natural (app/engine/chefe.py); render na luta paga o XP inteiro.
    chefe.ajustar_negociacao(alvo, teste, world)
    linhas.append(teste["linha"])
    nome = str(alvo.get("nome") or "O inimigo")
    if teste["sucesso"]:
        # Solução narrativa aceita pelo motor: o inimigo deixa de ser obstáculo, sem cair.
        alvo.update({"ativo": False, "superado": True, "negociado": True})
        linhas.append(f"🤝 {nome} baixa a guarda e aceita o acordo: deixa de ser obstáculo.")
        progresso = world.get("progressoConclusao")
        if alvo.get("final") and isinstance(progresso, dict):
            from app.story_progresso import registrar_ordem

            antes = dict(progresso)
            for marco in mission_markers(world):
                if marco.get("tipo") == "inimigo":
                    progresso[marco["id"]] = True
            registrar_ordem(world, antes)  # cartão 342: o passo narrativo ultrapassado vira "pulado", não trava
        if (world.get("iniciativa") or {}).get("ativa") and not [e for e in world.get("inimigos") or []
                                                                  if e is not alvo and _segue_lutando(e)]:
            world["iniciativa"] = {**world["iniciativa"], "ativa": False}
    else:
        linhas.append(f"🤝 {nome} não aceita a conversa e segue na luta.")
    intencao = {**intent, "tipo": "pericia", "intencao": "negociar", "falha": "nenhum", "condicao": ""}
    return _finish(character, world, sheet, action, linhas, teste["rolagem"], intencao, success=teste["sucesso"],
                   seed=seed, mode=mode, profile=profile)


def _segue_lutando(inimigo: dict) -> bool:
    from app.engine.resolve import _active_enemy

    return isinstance(inimigo, dict) and _active_enemy(inimigo)


def pressao_do_inimigo(character, res: dict, seed: str, mode: str, profile: str, *, zona_antes: str = "corpo") -> None:
    """Depois da ação do herói: quem ainda não agiu nesta rodada age agora (ataca ou avança)."""
    from app.engine.resolve import _active_enemies, _active_enemy, _enemy_key, _enemy_turn

    world = res.get("mundo")
    if not isinstance(world, dict) or res.get("semRodada"):
        return
    if _sem_rodada_de_luta(world) or world.get("morto") or world.get("derrota") or int(world.get("vida") or 0) <= 0:
        return
    if not _active_enemies(world):
        return
    ja_agiram = {str(item) for item in world.get("inimigosAgiram") or []}
    pendentes = [(f"{pos}:{_enemy_key(e)}", e) for pos, e in enumerate(world.get("inimigos") or []) if _active_enemy(e)][:3]
    pendentes = [(slot, e) for slot, e in pendentes if slot not in ja_agiram]
    if not pendentes:
        return
    sheet = res.get("sheet") or character.sheet or {}
    linhas: list[str] = []
    if str(world.get("zona") or "corpo") == "longe" and zona_antes != "longe":
        # O herói acabou de recuar: o inimigo não alcança ainda, mas ameaça e se prepara (vem na próxima).
        world["inimigosAgiram"] = [*ja_agiram, *(slot for slot, _e in pendentes)]
        nomes = ", ".join(str(e.get("nome") or "Opositor") for _slot, e in pendentes)
        linhas.append(f"🛡️ {nomes} ameaça você de longe e se prepara para avançar.")
    elif str(world.get("zona") or "corpo") == "longe":
        # Longe demais para golpear: o inimigo avança (a luta não para porque o herói se afastou).
        world["zona"] = "perto"
        world["inimigosAgiram"] = [*ja_agiram, *(slot for slot, _e in pendentes)]
        nomes = ", ".join(str(e.get("nome") or "Opositor") for _slot, e in pendentes)
        linhas.append(f"🛡️ {nomes} avança na sua direção (zona: longe → perto).")
    else:
        linhas = _enemy_turn(character, world, sheet, seed + "|pressao", mode, profile)
    if not linhas:
        return
    res["linhas"] = [*(res.get("linhas") or []), *linhas]
    world["ultimaLinhas"] = list(res["linhas"])
    world["vida"] = max(0, int(world.get("vida") or 0))


def opcoes_de_combate(world: dict) -> list[dict]:
    """2 a 3 sugestões curtas para o próximo turno de luta. O jogador pode escrever outra coisa."""
    from app.engine.resolve import _active_enemies

    if _sem_rodada_de_luta(world) or int(world.get("vida") or 0) <= 0:
        return []
    vivos = _active_enemies(world)
    if not vivos:
        return []
    alvo = com_artigo(vivos[0])
    vida, vida_max = int(world.get("vida") or 0), int(world.get("vidaMax") or 1)
    machucado = vida * 2 <= vida_max
    tem_pocao = any("pocao" in _dobrar(str(i)) or "poção" in str(i).lower() for i in world.get("inventario") or [])
    pe = pe_atual(world)
    golpe = str((world.get("golpe") or {}).get("texto") or "") if isinstance(world.get("golpe"), dict) else ""
    opcoes = [{"id": "atacar", "rotulo": f"Atacar {alvo}", "texto": f"Ataco {alvo}" + (f" {golpe}" if golpe else "") + "."}]
    if machucado and tem_pocao:
        opcoes.append({"id": "pocao", "rotulo": "Beber a Poção de Cura", "texto": ""})
    elif pe > 0 and int(world.get("peMax") or world.get("energiaMax") or 0) > 0:
        opcoes.append({"id": "tecnica", "rotulo": "Usar técnica", "texto": f"Uso uma técnica contra {alvo}."})
    if machucado:
        opcoes.append({"id": "fugir", "rotulo": "Fugir", "texto": "Fujo da luta, correndo para longe."})
    elif sem_fala(vivos[0]):
        # Boneco de treino, fera, planta: não há com quem negociar (playtest de 15/12, "Negociar com Boneco de Aferição").
        # A sugestão vira a defesa; quem quiser tentar conversar ainda pode escrever.
        opcoes.append({"id": "esquivar", "rotulo": "Esquivar", "texto": "Fico na defensiva e me esquivo dos golpes."})
    else:
        negociar = {"id": "negociar", "rotulo": f"Negociar com {alvo}",
                    "texto": f"Baixo a arma e proponho um acordo {com_artigo(vivos[0], 'a')}."}
        if vivos[0].get("final"):
            negociar["nota"] = chefe.nota_de_negociar(world, vivos[0])  # a regra real, antes da rolagem
        opcoes.append(negociar)
    return [*opcoes[:3], *_opcao_tatica(world)][:4]


# Constructo fica de fora: vários conversam e negociam por desenho (o Guardião do Farol). Quem não fala marca "semFala".
TIPOS_SEM_FALA = frozenset({"besta", "planta", "limo"})


@functools.lru_cache(maxsize=1)
def _tipos_do_bestiario() -> dict[str, str]:
    from app.bestiario import dados

    d = dados()
    return {cid: str(c.get("tipo") or "") for grupo in ("criaturas", "rotina") for cid, c in (d.get(grupo) or {}).items()
            if isinstance(c, dict)}


def sem_fala(inimigo: dict) -> bool:
    """Inimigo com quem não dá para negociar: marcado "semFala" ou de um tipo do bestiário que não conversa."""
    if inimigo.get("semFala"):
        return True
    return _tipos_do_bestiario().get(str(inimigo.get("id") or "")) in TIPOS_SEM_FALA


def _opcao_tatica(world: dict) -> list[dict]:
    """Fase 1: uma saída de posição quando o lugar oferece (cobertura ou luz). Não gasta a ação."""
    from app.engine import tatica

    if tatica.escuro(world) and not world.get("lanternaAcesa"):
        return [{"id": "luz", "rotulo": "Acender a lanterna", "texto": "Acendo a lanterna."}]
    if (str(world.get("zona") or "corpo") != "corpo" and tatica.cobertura_do_lugar(world)
            and not tatica.cobertura_do_heroi(world)):
        return [{"id": "cobertura", "rotulo": "Buscar cobertura", "texto": "Busco cobertura."}]
    return []


def com_artigo(inimigo: dict, prep: str = "") -> str:
    """Nome do inimigo com artigo para as sugestões: "o Guardião", "ao Guardião", "à Sentinela".
    Masculino por padrão; "genero": "f" no inimigo usa o feminino. Nome que já vem com artigo
    ("o contrabandista") só ganha a contração."""
    nome = str(inimigo.get("nome") or "inimigo").strip()
    primeira, _, resto = nome.partition(" ")
    if primeira.casefold() in {"o", "a"} and resto:
        artigo, nome = primeira.casefold(), resto
    else:
        artigo = "a" if str(inimigo.get("genero") or "").casefold().startswith("f") else "o"
    if prep == "a":
        artigo = "à" if artigo == "a" else "ao"
    return f"{artigo} {nome}"


def _dobrar(texto: str) -> str:
    import unicodedata

    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
