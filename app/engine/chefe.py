"""O chefe (inimigo final) sempre cara a cara (pedido do Erick, 15/12, no PR #227).

- O fim liberado nunca pula o chefe (app/desfecho.py): ele sempre aparece.
- Vale vencê-lo matando, rendendo na luta ou convencendo na frente dele. Convencer (persuadir, enganar, intimidar
  ou atuar) só com um 20 natural no d20: a CD e o bônus não decidem. Na luta, a negociação com o chefe segue a mesma
  regra (app/engine/combate_vivo.py).
- Fora da luta, a tentativa que falha puxa a luta: o chefe toma a iniciativa e ataca na hora.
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


def tentativa(world: dict, intent: dict, folded: str) -> dict | None:
    """O herói tenta convencer o chefe cara a cara, fora da luta: devolve o chefe, ou None."""
    if intent.get("tipo") != "pericia" or intent.get("pericia") not in SOCIAL:
        return None
    if world.get("pvp") or isinstance(world.get("prova"), dict) or _active_enemies(world):
        return None  # na luta, quem cuida é a negociação (app/engine/combate_vivo.py)
    chefe = chefe_de_pe(world)
    if chefe is None or not citado(chefe, f"{folded} {intent.get('alvo') or ''}", world):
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
    teste["sucesso"] = int(rolagem.get("usado") or 0) == NATURAL
    rolagem["resultado"] = "sucesso" if teste["sucesso"] else "falha"
    teste["linha"] = re.sub(r"— (sucesso|falha)", "— " + rolagem["resultado"], teste["linha"], count=1)
    teste["linha"] += f" · {alvo.get('nome') or 'o chefe'} só se rende com um 20 natural"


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

    progresso = world.get("progressoConclusao")
    if not isinstance(progresso, dict):
        return
    for marco in mission_markers(world):
        if marco.get("tipo") == "inimigo" and not progresso.get(marco["id"]):
            progresso[marco["id"]] = True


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
        falha = (f"⚔️ {nome} não aceita e parte para o ataque." if sup is not None
                 else f"⚔️ Só um 20 natural convence {nome}. Ele não se deixa convencer e parte para o ataque.")
        linhas = [falha,
                  *_puxa_a_luta(character, world, res.get("sheet") or {}, chefe, seed, mode, profile)]
    res["linhas"] = [*(res.get("linhas") or []), *linhas]
    world["ultimaLinhas"] = list(res["linhas"])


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
        # A ordem rolada vale da próxima rodada; nesta, quem começa é o chefe (ele ataca logo abaixo). O veredito diz
        # as duas coisas: o playtest do Farol (21/12, achado 7) viu "herói 16 × Elói 14" e "Elói começa", sem o porquê.
        _rolar_iniciativa(character, world, seed + "|chefe")
        ordem = world["iniciativa"]["ordem"]
        depois = _veredito_iniciativa(ordem, False).rstrip(".")
        depois = depois[:1].lower() + depois[1:] if ordem[0]["heroi"] else depois
        totais = " × ".join(f"{'Você' if item['heroi'] else item['nome']} {item['valor']}" for item in ordem)
        veredito = (f"{chefe.get('nome') or 'O chefe'} começa: a conversa falhou e ele ataca antes. "
                    f"Da próxima rodada em diante, {depois} ({totais}).")
        anotar(seed + "|chefe|iniciativa|heroi", veredito=veredito)
        linhas.append(f"🎲 Iniciativa: {veredito}")
    world["inimigosAgiram"] = []
    linhas.extend(_enemy_turn(character, world, sheet, seed + "|chefe|ataque", mode, profile, apenas={chave}))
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
