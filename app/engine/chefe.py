"""O chefe (inimigo final) sempre cara a cara (pedido do Erick, 15/12, no PR #227).

- O fim liberado nunca pula o chefe (app/desfecho.py): ele sempre aparece.
- Vale vencê-lo matando, rendendo na luta ou convencendo na frente dele. Convencer (persuadir, enganar, intimidar
  ou atuar) só com um 20 natural no d20: a CD e o bônus não decidem. Na luta, a negociação com o chefe segue a mesma
  regra (app/engine/combate_vivo.py).
- Fora da luta, a tentativa que falha puxa a luta: rola a iniciativa; se o chefe tirar mais, ataca na hora; se o herói
  tirar mais ou empatar, a próxima ação é do herói (reteste do Bambu, 22/12).
- Convencer o chefe fora da luta pula a luta com ele: o chefe fica marcado "convencido" e a missão paga 25% a menos
  de XP (app/progressao.py). Matar ou render na luta paga cheio.
- Superação pelo segredo (contratos do Lote 2): o ator ligado ao chefe pode declarar ``superacao`` (perícias e CD).
  Com o segredo dele já descoberto (ator revelado pelas pistas), o teste dessas perícias contra o chefe vale a CD
  declarada, cara a cara ou negociando na luta: a conversa tem matéria. Sem o segredo, segue o 20 natural.
- Superação generalizada (Classe 4, docs/fases/fase-superacao-generalizada.md): cada rota pode declarar o que o
  herói precisa saber (``exige``: ator revelado, marco cumprido, pistas do ator), e ``rotas`` extras somam outras
  perícias e CDs. Vale a rota de menor CD entre as cumpridas; sem nenhuma, segue o 20 natural.
"""

from __future__ import annotations

import copy
import re

from app.engine.acao_comum import SOCIAL, _active_enemies, _enemy_key, _fold
from app.engine.npcs import ator_do_inimigo
from app.engine.rng import anotar

NATURAL = 20


def chefe_de_pe(world: dict) -> dict | None:
    """O inimigo final, vivo e ainda obstáculo."""
    chefe = next((e for e in world.get("inimigos") or [] if isinstance(e, dict) and e.get("final")), None)
    if not chefe or int(chefe.get("vida") or 0) <= 0 or chefe.get("superado") or chefe.get("recuou"):
        return None
    return chefe


def citado(chefe: dict, texto: str, world: dict | None = None) -> bool:
    """O texto fala com o chefe: uma palavra do nome dele (4 letras ou mais), como em story.validate_narrator_patch.
    Depois da revelação, o nome é o real e o codinome continua valendo: "o homem de capa" é o Contrabandista."""
    ator = ator_do_inimigo(world or {}, chefe) or {}
    codinome = ator.get("referencia") or ator.get("nomePublico") or ""
    nome = {w for w in re.findall(r"\w+", _fold(f"{chefe.get('nome') or ''} {codinome}")) if len(w) >= 4}
    return bool(nome & set(re.findall(r"\w+", _fold(texto))))


# Cartão 420 (QA): a Persuasão pedia 20 natural para todo mundo. A tentativa contra o chefe casava com qualquer palavra
# do nome dele, e muitas são nome de lugar ou palavra comum: "Convenço a Maíra a me deixar subir ao farol" virava
# conversa com o Guardião do Farol de Véspera (só o 20 natural, e a falha puxava a luta); "o homem do balcão", com o
# Homem de capa encerada. Na conversa, o chefe é chamado pelo nome inteiro ou por uma palavra própria do nome: a que
# não é de um lugar da missão nem serve para qualquer pessoa. Sem nenhuma própria (o Autômato do Contrapeso, na
# Masmorra do Contrapeso), valem as do nome, como antes.
QUALQUER_UM = frozenset({"homem", "mulher", "pessoa", "sujeito", "figura", "velho", "velha", "velhos", "velhas",
                         "jovem", "moco", "moca", "menino", "menina", "senhor", "senhora", "chefe", "mestre",
                         "primeiro", "primeira"})


def _palavras(texto: str) -> set[str]:
    return {w for w in re.findall(r"\w+", _fold(texto)) if len(w) >= 4}


def _palavras_de_lugar(world: dict) -> set[str]:
    """As palavras dos lugares da missão: o roteiro, o local da cena, os pontos do mapa e os locais dos atores."""
    from app.engine.npcs import atores
    from app.mapas import pontos_da_missao

    roteiro = str(world.get("roteiroId") or "")
    nomes = [roteiro.replace("-", " "), str(world.get("local") or "")]
    for ponto in pontos_da_missao(roteiro):
        nomes += [str(ponto.get("nome") or ""), *map(str, ponto.get("nomes") or []), *map(str, ponto.get("apelidos") or [])]
    nomes += [str(lugar) for ator in atores(world) for lugar in ator.get("locais") or []]
    return _palavras(" ".join(nomes))


def chamado_na_conversa(chefe: dict, texto: str, world: dict | None = None) -> bool:
    """O texto dirige a conversa ao chefe: o nome inteiro (ou o codinome), ou uma palavra própria do nome."""
    world = world or {}
    ator = ator_do_inimigo(world, chefe) or {}
    nomes = [str(n) for n in (chefe.get("nome"), ator.get("referencia") or ator.get("nomePublico")) if n]
    dobrado = _fold(texto)
    if any(re.search(r"\b" + re.escape(_fold(n)) + r"\b", dobrado) for n in nomes):
        return True
    palavras = _palavras(" ".join(nomes))
    proprias = (palavras - QUALQUER_UM - _palavras_de_lugar(world)) or (palavras - QUALQUER_UM) or palavras
    return bool(proprias & set(re.findall(r"\w+", dobrado)))


def tentativa(world: dict, intent: dict, folded: str) -> dict | None:
    """O herói tenta convencer o chefe cara a cara, fora da luta: devolve o chefe, ou None."""
    if intent.get("tipo") != "pericia" or intent.get("pericia") not in SOCIAL:
        return None
    if world.get("pvp") or isinstance(world.get("prova"), dict) or _active_enemies(world):
        return None  # na luta, quem cuida é a negociação (app/engine/combate_vivo.py)
    chefe = chefe_de_pe(world)
    if chefe is None or not chamado_na_conversa(chefe, f"{folded} {intent.get('alvo') or ''}", world):
        return None
    from app.engine.npcs import distracao_preparada, fala_com_testemunha

    if distracao_preparada(world, chefe, folded, intent):
        return None  # distrair o guardião que se engana pelo segredo (o ritmo falso) não é convencê-lo
    if fala_com_testemunha(world, folded):
        return None  # perguntar à testemunha sobre o chefe não é falar com ele (pista de testemunha, app/engine/npcs.py)
    return chefe


def rotas_da_superacao(sup: dict) -> list[dict]:
    """A rota principal (o formato do #337) e as ``rotas`` extras, cada uma com perícias, CD e ``exige`` próprios."""
    principal = {k: v for k, v in sup.items() if k != "rotas"}
    extras = [r for r in sup.get("rotas") or [] if isinstance(r, dict)]
    return [r for r in (principal, *extras) if r.get("pericias")]


def exigencia_cumprida(world: dict, ator: dict, exige: object) -> bool:
    """O herói já sabe o que a rota exige: o ator revelado, um marco cumprido e/ou pistas do ator reveladas.

    Sem ``exige``, vale o do #337: o ator revelado pelas pistas."""
    regra: dict = exige if isinstance(exige, dict) else {"revelado": True}
    if regra.get("revelado") and not ator.get("revelado"):
        return False
    marco = str(regra.get("marco") or "")
    if marco and not (world.get("progressoConclusao") or {}).get(marco):
        return False
    reveladas = {str(p.get("id")) for p in ator.get("pistas") or [] if isinstance(p, dict) and p.get("revelada")}
    exigidas = regra.get("pistas") or []
    return {str(p) for p in exigidas} <= reveladas


def superacao_pelo_segredo(world: dict, chefe: dict | None, pericia: object) -> dict | None:
    """A rota de ``superacao`` do ator ligado ao chefe que vale para esta perícia: a de menor CD entre as que declaram
    a perícia e têm o ``exige`` cumprido. Sem rota que sirva (ou sem declaração), None: segue o 20 natural."""
    from app.engine.npcs import ator_do_inimigo

    ator = ator_do_inimigo(world, chefe)
    sup = (ator or {}).get("superacao")
    if ator is None or not isinstance(sup, dict):
        return None
    validas = [r for r in rotas_da_superacao(sup)
               if pericia in r["pericias"] and exigencia_cumprida(world, ator, r.get("exige"))]
    if not validas:
        return None
    rota = min(validas, key=lambda r: int(r.get("cd") or 15))
    return {**rota, "linha": rota.get("linha") or sup.get("linha"), "motivo": rota.get("motivo") or sup.get("motivo")}


def intencao_contra(world: dict, chefe: dict, intent: dict) -> dict:
    """A intenção do teste contra o chefe: só o 20 natural, ou a CD da superação pelo segredo."""
    sup = superacao_pelo_segredo(world, chefe, intent.get("pericia"))
    if sup is None:
        return {**intent, "contraOChefe": True}
    return {**intent, "contraOChefe": True, "cdSegredo": int(sup.get("cd") or 15),
            "motivoCd": str(sup.get("motivo") or "o segredo descoberto abre a conversa")}


def sucesso(total: int, cd: int, natural: int, intent: dict) -> bool:
    """Teste comum: o total contra a CD. Contra o chefe: só o 20 natural (ou a CD, pelo segredo descoberto)."""
    if intent.get("contraOChefe") and not intent.get("cdSegredo"):
        return int(natural) == NATURAL
    return total >= cd


# Reteste do Bambu (22/12): "Persuasão 17 vs CD 13 — falha" e, depois, "só se rende com um 20 natural". A regra real
# (o 20 natural) é o que a tela mostra, na linha, na mesa e na sugestão de negociar: a CD que não decide some.
def so_natural(rolagem: dict, nome: str, rotulo: str, verbo: str = "se rende") -> str:
    """Marca a rolagem decidida só pelo 20 natural (a mesa mostra o d20 contra 20) e devolve a linha da tela."""
    usado = int(rolagem.get("usado") or 0)
    sucesso = usado == NATURAL
    rolagem.update({"cd": NATURAL, "soNatural": True, "margem": usado - NATURAL,
                    "resultado": "sucesso" if sucesso else "falha"})
    dados = rolagem.get("dados") or [usado]
    modo = rolagem.get("modo") or "normal"
    modo_txt = f", {modo} [{', '.join(str(n) for n in dados)}]" if modo != "normal" and len(dados) > 1 else ""
    return (f"🎲 {rotulo}{modo_txt}: d20 {usado} · {nome} só {verbo} com um 20 natural (bônus e CD não contam) — "
            f"{rolagem['resultado']}")


def linha_do_teste(world: dict, intent: dict, rolagem: dict, rotulo: str, linha: str) -> str:
    """Teste social contra o chefe sem o segredo, fora da luta: a linha da regra real; os outros, a linha de sempre."""
    if not intent.get("contraOChefe") or intent.get("cdSegredo"):
        return linha
    sufixo = re.split(r" — (?:sucesso|falha)", linha, maxsplit=1)[-1]
    return so_natural(rolagem, _nome_do_chefe(world, chefe_de_pe(world) or {}), rotulo, "se deixa convencer") + sufixo


def rerrolagem_so_natural(world: dict, ultima: dict, novo: int | None, sucesso: bool, linha: str) -> tuple[bool, str]:
    """Rerrolagem do teste contra o chefe sem o segredo: só o 20 natural vale, e a linha diz isso."""
    if not so_o_20_natural(ultima):
        return sucesso, linha
    d20 = novo if novo is not None else ultima.get("usado")
    return d20 == NATURAL, (f"✨ Inspiração Heroica: d20 {ultima.get('usado')} → {d20} · "
                            f"{_nome_do_chefe(world, chefe_de_pe(world) or {})} só se deixa convencer com um 20 natural "
                            "(bônus e CD não contam)")


def nota_de_negociar(world: dict, chefe: dict) -> str:
    """O que a sugestão "Negociar" diz antes da rolagem: a regra que vai decidir de verdade."""
    sup = superacao_pelo_segredo(world, chefe, "persuasao")
    if sup is not None:
        return f"teste com CD {int(sup.get('cd') or 15)} · o segredo abre a conversa"
    return "só um 20 natural convence · bônus e CD não contam"


def ajustar_negociacao(alvo: dict, teste: dict, world: dict | None = None) -> None:
    """Negociar na luta: com o chefe, só o 20 natural decide (ou a CD, pelo segredo); com os outros, a CD de sempre."""
    if not alvo.get("final"):
        return
    rolagem = teste["rolagem"]
    rolagem["contraOChefe"] = True
    sup = superacao_pelo_segredo(world or {}, alvo, rolagem.get("pericia"))
    if sup is not None:
        _negociacao_pelo_segredo(teste, int(sup.get("cd") or 15), str(sup.get("motivo") or "o segredo abre a conversa"))
        return
    rotulo = teste["linha"].split(":", 1)[0].removeprefix("🎲 ").split(", ")[0]
    teste["linha"] = so_natural(rolagem, _nome_do_chefe(world or {}, alvo), rotulo)
    teste["sucesso"] = rolagem["resultado"] == "sucesso"


def _negociacao_pelo_segredo(teste: dict, cd: int, motivo: str) -> None:
    rolagem = teste["rolagem"]
    total = int(rolagem.get("total") or 0)
    teste["sucesso"] = total >= cd
    rolagem.update({"cd": cd, "margem": total - cd, "resultado": "sucesso" if teste["sucesso"] else "falha",
                    "peloSegredo": True})
    teste["linha"] = re.sub(r"vs CD \d+ — (sucesso|falha)", f"vs CD {cd} — {rolagem['resultado']}", teste["linha"], count=1)
    teste["linha"] += f" · {motivo}"


def foi_convencido(world: dict | None) -> dict | None:
    """O chefe convencido fora da luta nesta missão (para o corte de XP em app/progressao.py), ou None."""
    for inimigo in (world or {}).get("inimigos") or []:
        if isinstance(inimigo, dict) and inimigo.get("final") and inimigo.get("convencido"):
            return inimigo
    return None


def convenceu(rolagem: dict | None) -> bool:
    """Teste social contra o chefe vencido com o 20 natural (para app/story_progresso._venceu_sem_luta)."""
    return bool(isinstance(rolagem, dict) and rolagem.get("contraOChefe") and rolagem.get("resultado") == "sucesso"
                and (int(rolagem.get("usado") or 0) == NATURAL or rolagem.get("peloSegredo")))


def _marcar_convencido(world: dict) -> None:
    from app.story import mission_markers
    from app.story_progresso import chefe_creditado_pelo_motor

    progresso = world.get("progressoConclusao")
    if not isinstance(progresso, dict):
        return
    antes = dict(progresso)
    for marco in mission_markers(world):
        if marco.get("tipo") == "inimigo" and not progresso.get(marco["id"]):
            progresso[marco["id"]] = True
    chefe_creditado_pelo_motor(world, antes)  # cartão 342


def depois_da_tentativa(character, res: dict, chefe: dict, seed: str, mode: str, profile: str) -> None:
    """Depois do teste contra o chefe: 20 natural, ele é convencido; senão, toma a iniciativa e ataca."""
    rolagem = res.get("rolagem")
    world = res.get("mundo")
    if not isinstance(rolagem, dict) or not isinstance(world, dict):
        return
    rolagem["contraOChefe"] = True
    nome = str(chefe.get("nome") or "O chefe")
    sup = superacao_pelo_segredo(world, chefe, rolagem.get("pericia"))
    if sup is not None:
        rolagem["peloSegredo"] = True
    if rolagem.get("resultado") == "sucesso":
        chefe.update({"ativo": False, "superado": True, "convencido": True})
        _marcar_convencido(world)
        linhas = [f"🤝 {sup.get('linha') or nome + ' deixa de ser obstáculo.'}" if sup is not None
                  else f"👑 20 natural: {nome} se deixa convencer e deixa de ser obstáculo."]
    else:
        if isinstance(world.get("ultimaRolagem"), dict):
            world["ultimaRolagem"].update({"contraOChefe": True, **({"peloSegredo": True} if sup is not None else {})})
        guardar_antes_da_luta(world, res.get("sheet") or getattr(character, "sheet", None) or {})
        falha = (f"⚔️ {nome} não aceita e parte para o ataque." if sup is not None
                 else f"⚔️ Só um 20 natural convence {nome}. Ele não se deixa convencer e parte para o ataque.")
        linhas = [falha,
                  *_puxa_a_luta(character, world, res.get("sheet") or {}, chefe, seed, mode, profile)]
    res["linhas"] = [*(res.get("linhas") or []), *linhas]
    world["ultimaLinhas"] = list(res["linhas"])


# Reteste do Bambu (22/12, 15:14): Persuasão 11 × CD 13 falhou, o Elói atacou e derrubou a Luna; a rerrolagem com
# Inspiração tirou 20 × CD 13, sucesso, e nada mudou: a heroína seguiu caída, em combate, e o Elói a matou. A Inspiração
# troca o d20 do teste (SRD 5.2), então a consequência da falha (a luta puxada, o golpe do chefe) não pode ficar. O mundo
# de antes da luta fica guardado enquanto a oferta de rerrolar está aberta; a rerrolagem que vence o devolve.
ANTES_DA_LUTA = "antesDaLutaComOChefe"


def guardar_antes_da_luta(world: dict, sheet: dict) -> None:
    """Falhou contra o chefe com Inspiração guardada: o mundo antes da luta, para a rerrolagem que vencer."""
    from app.engine.acao_testes import pode_rerrolar

    world.pop(ANTES_DA_LUTA, None)
    if pode_rerrolar(sheet, world):
        world[ANTES_DA_LUTA] = copy.deepcopy(world)


def so_o_20_natural(roll: dict) -> bool:
    """O teste contra o chefe só passa com o 20 natural (ou a CD, pelo segredo descoberto)."""
    return bool(roll.get("contraOChefe")) and not roll.get("peloSegredo")


def rerrolagem_contra_o_chefe(world: dict, roll: dict | None, antes: dict | None) -> list[str]:
    """A rerrolagem com Inspiração venceu o teste contra o chefe: a luta que a falha puxou não aconteceu (o mundo
    volta ao de antes dela) e o chefe é convencido, como se o d20 novo fosse o primeiro."""
    if not isinstance(roll, dict) or not roll.get("contraOChefe") or roll.get("resultado") != "sucesso":
        return []
    if not isinstance(antes, dict):
        return []
    world.clear()
    world.update(antes)
    world["ultimaRolagem"] = roll
    chefe = next((e for e in world.get("inimigos") or [] if isinstance(e, dict) and e.get("final")), None)
    if chefe is None:
        return []
    chefe.update({"ativo": False, "superado": True, "convencido": True})
    _marcar_convencido(world)
    sup = superacao_pelo_segredo(world, chefe, roll.get("pericia"))
    nome = str(chefe.get("nome") or "O chefe")
    sucesso = (f"🤝 {sup.get('linha') or nome + ' deixa de ser obstáculo.'}" if sup is not None
               else f"👑 20 natural: {nome} se deixa convencer e deixa de ser obstáculo.")
    return [f"↩️ Com o d20 novo, a conversa vence: a luta não chega a começar (Vida {world.get('vida')}/"
            f"{world.get('vidaMax')}).", sucesso]


def _puxa_a_luta(character, world: dict, sheet: dict, chefe: dict, seed: str, mode: str, profile: str) -> list[str]:
    """O chefe entra na luta, começa a iniciativa e ataca antes da próxima ação do herói."""
    from app.engine.acao_inimigos import _enemy_turn, _iniciativa_suportada, _rolar_iniciativa, _veredito_iniciativa

    chefe["ativo"] = True
    chefe["zona"] = chefe.get("zona") or world.get("zona") or "corpo"
    if str(world.get("zona") or "corpo") == "longe":
        world["zona"] = "perto"  # cara a cara: ele alcança
    chave = _enemy_key(chefe)
    linhas: list[str] = []
    if _iniciativa_suportada(world):
        # Reteste do Bambu (22/12, 15:13): a iniciativa empatou 6 = 6 ("no empate, você começa") e mesmo assim o chefe
        # atacou primeiro. A conversa falha puxa a luta (#227), mas quem age primeiro é quem a iniciativa disser: se
        # for o herói (empate incluído), o chefe só entra na luta e a próxima ação é dele; se for o chefe, ele ataca.
        _rolar_iniciativa(character, world, seed + "|chefe")
        ordem = world["iniciativa"]["ordem"]
        totais = " × ".join(f"{'Você' if item['heroi'] else item['nome']} {item['valor']}" for item in ordem)
        nome = chefe.get("nome") or "O chefe"
        if ordem[0]["heroi"]:
            quem = _veredito_iniciativa(ordem, False).rstrip(".")
            veredito = f"a conversa falhou e {nome} parte para a luta, mas {quem[:1].lower() + quem[1:]} ({totais})."
            anotar(seed + "|chefe|iniciativa|heroi", veredito=veredito[:1].upper() + veredito[1:])
            linhas.append(f"🎲 Iniciativa: {veredito[:1].upper() + veredito[1:]} A próxima ação é sua.")
            world["inimigosAgiram"] = []
            world["vezDoHeroi"] = True  # resolve._testar: sem a vez do inimigo (combate_vivo.pressao) neste turno
            return linhas
        veredito = f"{nome} começa: a conversa falhou e ele tirou mais na iniciativa ({totais})."
        anotar(seed + "|chefe|iniciativa|heroi", veredito=veredito)
        linhas.append(f"🎲 Iniciativa: {veredito}")
    world["inimigosAgiram"] = []
    # A semente termina em "inimigos": a mesa de dados (app/engine/dados._origem) lê o sufixo para dizer de quem é o
    # dado. Com "|chefe|ataque" o golpe do chefe saía rotulado "Seu ataque" (reteste do Bambu, 22/12, 15:14).
    linhas.extend(_enemy_turn(character, world, sheet, seed + "|chefe|inimigos", mode, profile, apenas={chave}))
    return linhas


# ---------------------------------------------------------------- Fase 2, item 16: o clímax vem depois da exploração
def exploracao_previa(world: dict) -> bool:
    """Há algo registrado antes do clímax: um passo narrativo cumprido, uma pista, uma conversa revelada ou uma escolha.

    Missão sem passo narrativo (rotina, contrato curto) não tem o que explorar: o chefe está liberado."""
    if not world.get("roteiroId") or isinstance(world.get("prova"), dict) or world.get("atalhoChefePago"):
        return True
    marcos = [m for m in world.get("marcosConclusao") or [] if isinstance(m, dict) and m.get("tipo") == "narrativo"]
    if not marcos:
        return True
    progresso = world.get("progressoConclusao") or {}
    if any(progresso.get(str(m.get("id") or "")) for m in marcos):
        return True
    if world.get("pistas") or world.get("escolhasFeitas") or world.get("decisaoAntecipada"):
        return True
    return any(isinstance(n, dict) and (n.get("revelado") or n.get("conversou")) for n in world.get("npcs") or [])


def custo_do_atalho(world: dict) -> int:
    """O preço visível de ir direto ao chefe: um quinto da vida máxima (mínimo 1), sem nunca derrubar o herói."""
    return max(1, int(world.get("vidaMax") or 1) // 5)


def atalho_ao_chefe(world: dict, chefe: dict) -> tuple[bool, list[str]]:
    """Ir direto ao chefe sem pista, conversa nem escolha. Na primeira vez, o motor avisa o custo e nada acontece;
    repetir aceita o custo: perde PV (à vista) e o primeiro ataque do chefe vem com vantagem. Devolve (pode lutar, linhas)."""
    if not chefe.get("final") or exploracao_previa(world):
        return True, []
    nome = chefe.get("nome") or "o chefe"
    custo = custo_do_atalho(world)
    if not world.get("atalhoChefeAvisado"):
        world["atalhoChefeAvisado"] = True
        return False, [f"🧭 Atalho direto a {nome}: você ainda não tem pista, conversa nem escolha nesta missão. "
                       f"Ir agora custa {custo} PV e {nome} te vê chegando (o primeiro ataque dele vem com vantagem). "
                       "Repita para aceitar o custo, ou explore antes. Nada foi gasto."]
    world["atalhoChefePago"] = True
    world.pop("atalhoChefeAvisado", None)
    world["vida"] = max(1, int(world.get("vida") or 0) - custo)
    chefe["emboscada"] = True  # o primeiro ataque dele vem com vantagem (app/engine/acao_inimigos.py)
    world.setdefault("escolhasFeitas", []).append({"tipo": "atalho", "texto": f"foi direto a {nome}, sem explorar"})
    return True, [f"🧭 Atalho aceito: −{custo} PV no caminho (Vida {world['vida']}/{world.get('vidaMax')}). "
                  f"{nome} te vê chegando: o primeiro ataque dele vem com vantagem."]


# ---------------------------------------------------------------- relato do Bambu (22/12): falar com o chefe é a tentativa
# Só o narrador decidia se a conversa com o chefe era um teste social. Quando ele classificava "Falo com Elói Varela e
# peço passagem" como sem teste (ou como Intuição), o motor nunca testava contra o chefe, o marco do inimigo nunca virava
# e a missão ficava em "Falta: passar pelo Guardião" para sempre. Com o chefe como o passo da vez, a abordagem cara a
# cara dita pelo jogador é a tentativa de convencê-lo, com a regra de sempre (20 natural, ou a CD pelo segredo).
ABORDAGEM = (
    r"\b(falo com|falar com|falando com|convers\w*|convenc\w*|persuad\w*|negoci\w*|proponho|propor|acordo|tregua|"
    r"acalm\w*|explico|explicar|chamo \w+ pelo nome|peco passagem|pedir passagem|"
    r"(?:peco|pedir|pedindo|implor\w*|suplic\w*)\b[^.!?]{0,40}\b(?:passar|passagem)|deix\w* (?:me )?passar)\b"
)
# Ler, examinar ou se esconder dele não é conversa: fica com a perícia que o narrador escolheu.
_NAO_E_CONVERSA = (r"\b(examin\w*|investig\w*|analis\w*|observo|observar|vasculh\w*|procur\w*|me escond\w*|"
                   r"furtiv\w*|sorrateir\w*|ataco|atacar|golpe\w*|luto|lutar)\b")


def abordagem_ao_chefe(world: dict, texto: str, intent: dict) -> dict:
    """A conversa cara a cara com o chefe que é o passo da vez vira o teste social contra ele.

    Só quando: a missão espera o chefe agora (é o primeiro marco do meio que falta), fora da luta, o jogador se dirige
    a ele pelo nome com uma abordagem de conversa, e o narrador não pediu teste social. Pergunta ("?"), exame,
    esconderijo, ataque e fala com outra pessoa ficam como estão. Mentir é Enganação; ameaçar é Intimidação."""
    from app.engine import intencao

    if not isinstance(intent, dict) or intent.get("pericia") in SOCIAL or intent.get("tipo") in {"ataque", "tecnica"}:
        return intent
    if intent.get("tipo") not in {None, "", "nenhum", "pericia", "atributo"} or intent.get("marcoTentado"):
        return intent
    dobrado = _fold(texto or "").strip()
    if not dobrado or dobrado.endswith("?") or not world.get("roteiroId") or int(world.get("vida") or 0) <= 0:
        return intent
    if re.search(ABORDAGEM, dobrado) is None or re.search(_NAO_E_CONVERSA, dobrado):
        return intent
    from app.desfecho import _marco_da_dica

    proximo = _marco_da_dica(world)
    if not proximo or proximo.get("tipo") != "inimigo":
        return intent
    if intencao._npc_citado(world, {}, dobrado):
        return intent  # fala com outra pessoa da cena (sobre o chefe, talvez): não é a conversa com ele
    pericia = ("enganacao" if re.search(intencao.MENTIRA, dobrado)
               else "intimidacao" if re.search(intencao.AMEACA, dobrado) else "persuasao")
    from app.engine.math import SKILLS

    novo = {**intent, "tipo": "pericia", "intencao": "teste", "pericia": pericia, "atributo": SKILLS[pericia],
            "dificuldade": intent.get("dificuldade") or "medio", "corrigido": "conversa_com_o_chefe"}
    novo.pop("dispensado", None)
    return novo if tentativa(world, novo, dobrado) is not None else intent


# Reteste do Bambu (22/12, 15:12): "Tento passar pelo Guardião" foi narrado como "ele não bloqueia seu caminho" e o
# marco não virou (nem podia: só conversa cara a cara ou luta superam o chefe). O motor diz que a passagem segue
# barrada, na tela e ao narrador, para a cena não contradizer o Mapa.
PASSAR = (r"\b(passo|passar|passando|atravess\w*|subo|subir|sigo em frente|avanco|avancar|contorn\w*|"
          r"desvio dele|deixo ele para tras)\b")


def _nome_do_chefe(world: dict, chefe: dict) -> str:
    ator = ator_do_inimigo(world, chefe) or {}
    return (str(ator.get("nomeReal") or "").split(",")[0] if ator.get("revelado") else "") \
        or ator.get("referencia") or chefe.get("nome") or "o chefe"


def barra_a_passagem(world: dict) -> dict | None:
    """O chefe é o passo da vez, de pé, fora da luta e no lugar onde o herói está: devolve o chefe, ou None."""
    from app.desfecho import _marco_da_dica
    from app.engine.objetos import _ator_na_cena

    if not world.get("roteiroId") or _active_enemies(world) or int(world.get("vida") or 0) <= 0:
        return None
    chefe = chefe_de_pe(world)
    proximo = _marco_da_dica(world) if chefe else None
    if not proximo or proximo.get("tipo") != "inimigo":
        return None
    ator = ator_do_inimigo(world, chefe)
    return chefe if ator is None or _ator_na_cena(ator, world) else None


def passagem_barrada(world: dict, texto: str, rolagem: dict | None) -> str:
    """Linha do motor quando o jogador tenta passar pelo chefe sem conversa nem luta ("Tento passar pelo Guardião")."""
    if isinstance(rolagem, dict) and rolagem.get("contraOChefe"):
        return ""  # houve a tentativa de verdade: o resultado já está na tela
    chefe = barra_a_passagem(world)
    dobrado = _fold(texto or "")
    if chefe is None or re.search(PASSAR, dobrado) is None or not citado(chefe, dobrado, world):
        return ""
    return f"🚧 A passagem segue barrada. Para passar, {como_superar(world)}."


def como_superar(world: dict) -> str:
    """Para a dica do marco do chefe (app/desfecho.dica_do_marco): o que o jogador faz, sem jargão de regra."""
    chefe = chefe_de_pe(world)
    if chefe is None:
        return ""
    ator = ator_do_inimigo(world, chefe) or {}
    nome = _nome_do_chefe(world, chefe)
    rotas = [r for r in rotas_da_superacao(ator.get("superacao") or {}) if exigencia_cumprida(world, ator, r.get("exige"))]
    if rotas:
        return f"fale com {nome} cara a cara para convencê-lo, ou vença-o em luta"
    return f"vença {nome} em luta, ou tente convencê-lo cara a cara (só um 20 natural convence)"
