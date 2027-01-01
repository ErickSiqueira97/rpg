"""Fase 2, Prompt 1: a Inspiração Heroica oferecida pelo motor logo depois da rolagem que falhou.

No fim de cada resolução (`resolve_action`, que serve a missão solo, a mesa em grupo e o duelo), o motor confere se o
herói tem Inspiração e acabou de falhar um ataque, um teste ou uma salvaguarda. Se falhou, a resolução sai com a
pergunta "Usar Inspiração?" nas linhas e os dois botões em `ofertaInspiracao`: é o mesmo canal de "Isso é um
ataque?" (`resolve._confirmar_ataque`): linhas e botões do motor, resposta curta sem IA.

A resposta seguinte (aceitar ou recusar) é parte da rolagem que falhou, não uma ação: não abre rodada (`semRodada`),
inimigo nenhum age e não gasta turno do dia nem o contador da missão (`repetida`). Qualquer outra ação faz a oferta
caducar: a rolagem fica marcada como recusada e a tela para de oferecer.
"""

from __future__ import annotations

import re

from app.engine.acao_comum import ATTACK_WORDS, _fold, afirma
from app.engine.rng import linha_da_rerrolagem, rerrolar_d20, roller

CAMPO = "ofertaInspiracao"
SALVA = "salvaguardaFalhou"  # salvaguarda imposta pelo inimigo (app/engine/acao_especial.py) que falhou nesta ação
RECUSADA = "inspiracaoRecusada"

ACEITA = r"(\b(us\w*|gast\w*) (a |minha )?inspiracao( heroica)?\b|\brerrol\w*\b|\brolo de novo\b|\brolar de novo\b)"
RECUSA = (r"(\b(mant\w*|fico com) o resultado\b|\bguard\w* (a |minha )?inspiracao\b"
          r"|\b(nao|sem) (quero )?(us\w* |gast\w* )?(a |minha )?inspiracao\b|\brecus\w* (a )?(oferta|inspiracao)\b)")
_RESTO = r"\b(eu|vou|quero|agora|entao|e|a|o|minha|meu|de|para|pra|heroica|nao|sim|ok|obrigad\w*)\b"

BOTOES = (
    {"id": "inspiracao_sim", "rotulo": "Rerrolar com Inspiração", "nota": "novo d20, vale mesmo se pior · não gasta turno",
     "texto": "Uso minha inspiração."},
    {"id": "inspiracao_nao", "rotulo": "Manter o resultado", "nota": "guarda a Inspiração · não gasta turno",
     "texto": "Mantenho o resultado e guardo a inspiração."},
)


def _so(folded: str, padrao: str) -> bool:
    """O texto é só a resposta (sem ataque nem outra ação junto)?"""
    if not re.search(padrao, folded) or afirma(ATTACK_WORDS, folded):
        return False
    resto = re.sub(_RESTO, " ", re.sub(padrao, " ", folded))
    return len(re.sub(r"[^a-z]", "", resto)) < 4


def resposta(world: dict | None, action: str) -> str:
    """"recusa", "aceita" ou "" (sem oferta aberta, ou o texto é outra ação). A recusa vem antes: "não uso a
    inspiração" também tem "uso a inspiração" dentro."""
    if not isinstance((world or {}).get(CAMPO), dict) or not action:
        return ""
    folded = _fold(action)
    if _so(folded, RECUSA):
        return "recusa"
    return "aceita" if _so(folded, ACEITA) else ""


def _golpe_que_falhou(roll: dict) -> dict:
    golpes = [g for g in roll.get("golpes") or [] if isinstance(g, dict)]
    return next((g for g in golpes if g.get("resultado") == "falha"), roll)


def oferecer(res: dict, sheet: dict) -> None:
    """Fim da resolução: rolagem que falhou agora, com Inspiração guardada, sai com a pergunta e os botões."""
    from app.engine.acao_testes import pode_rerrolar

    world = res.get("mundo")
    if not isinstance(world, dict) or res.get("repetida") or world.get("morto") or world.get("derrota"):
        return
    salva = world.get(SALVA) if sheet.get("inspiracao") else None
    roll: dict = res["rolagem"] if isinstance(res.get("rolagem"), dict) else {}
    if not salva and not (roll.get("resultado") == "falha" and pode_rerrolar(sheet, world)):
        return
    alvo = salva or _golpe_que_falhou(world.get("ultimaRolagem") or {})
    rotulo = str(alvo.get("rotulo") or "Rolagem")
    oferta = {"rotulo": rotulo, "dado": int(alvo.get("usado") or 0), "tipo": "salvaguarda" if salva else str(alvo.get("tipo") or ""),
              "botoes": [dict(b) for b in BOTOES]}
    linha = (f"✨ Usar Inspiração? {rotulo}: o d20 deu {oferta['dado']} e falhou. Rerrolar troca pelo d20 novo (vale mesmo "
             "se for pior). Aceitar ou recusar não gasta turno nem ação.")
    world[CAMPO] = oferta
    res[CAMPO] = oferta
    res["linhas"] = [*(res.get("linhas") or []), linha]
    world["ultimaLinhas"] = list(res["linhas"])


def responder(character, world: dict, sheet: dict, action: str, seed: str) -> dict | None:
    """Começo da resolução: a oferta anterior sai do mundo. É resposta a ela? Devolve o resultado (aceitar rerrola,
    recusar guarda a Inspiração). None: não é resposta; a oferta caduca e a ação segue o fluxo normal."""
    from app.engine import chefe

    tipo = resposta(world, action)
    antes_da_luta = world.pop(chefe.ANTES_DA_LUTA, None)  # vale só para a resposta a esta oferta
    oferta = world.pop(CAMPO, None)
    salva = world.pop(SALVA, None)
    ultima = world.get("ultimaRolagem") if isinstance(world.get("ultimaRolagem"), dict) else None
    if oferta is None:
        return None
    if tipo != "aceita" and ultima is not None:
        ultima[RECUSADA] = True  # recusada ou caducou: a tela não oferece mais a rerrolagem desta rolagem
    if not tipo:
        return None
    res: dict
    if tipo == "recusa":
        res = {"linhas": [f"✨ Inspiração Heroica guardada. Vale o resultado de {oferta.get('rotulo') or 'antes'}."],
               "rolagem": None, "mundo": world, "sheet": sheet}
    else:
        res = _rerrolar(character, world, sheet, salva, ultima or {}, seed, action)
        venceu = chefe.rerrolagem_contra_o_chefe(world, res.get("rolagem"), antes_da_luta)
        if venceu:
            res["linhas"] = [*(res.get("linhas") or []), *venceu]
            res["mundo"] = world
    res.update({"semRodada": True, "repetida": True, "inspiracaoResposta": True})
    world["ultimaLinhas"] = list(res["linhas"])
    return res


def _rerrolar(character, world: dict, sheet: dict, salva: dict | None, ultima: dict, seed: str, action: str) -> dict:
    if isinstance(salva, dict):
        return rerrolar_salvaguarda(world, sheet, salva, seed)
    if ultima.get("tipo") == "ataque":
        from app.engine.acao_ataque import rerrolar_ataque

        return rerrolar_ataque(character, world, sheet, ultima, seed)
    from app.engine.acao_testes import _maybe_bonus_die

    res = _maybe_bonus_die(world, sheet, action, seed)
    return res if res is not None else {"linhas": ["Nada a rerrolar agora."], "rolagem": None, "mundo": world, "sheet": sheet}


def guardar_salvaguarda(world: dict, sheet: dict, dados: dict) -> None:
    """Salvaguarda imposta pelo inimigo que falhou: guarda o que a rerrolagem precisa para desfazer (metade do dano
    e a condição). Só com Inspiração e o herói de pé (caído, o turno já virou teste contra a morte)."""
    if sheet.get("inspiracao") and int(world.get("vida") or 0) > 0:
        world[SALVA] = dados


def rerrolar_salvaguarda(world: dict, sheet: dict, salva: dict, seed: str) -> dict:
    """Inspiração na salvaguarda que falhou: d20 novo (vale mesmo se pior). Passou: metade do dano e sem a condição."""
    from app.engine import condicoes as cond

    sheet["inspiracao"] = False
    antes, bonus, cd = int(salva.get("usado") or 0), int(salva.get("bonus") or 0), int(salva.get("cd") or 10)
    # Nota 91 (cartão 364): a resistência rolada com desvantagem (Agarrado, Molhado...) segue com desvantagem.
    modo = str(salva.get("modo") or "normal")
    dados, usado, novo = rerrolar_d20(roller(seed + "|inspiracao-salvaguarda"), salva.get("dados"), antes, modo)
    total = usado + bonus
    passou = total >= cd
    linhas = [f"✨ Inspiração Heroica: {linha_da_rerrolagem(antes, usado, novo, dados, modo)} → {total} vs CD {cd} — "
              + ("você resiste" if passou else "falha")]
    if passou:
        linhas.extend(_desfazer_falha(world, salva, cond))
    roll = {"tipo": "teste", "salvaguarda": True, "rotulo": str(salva.get("rotulo") or "Resistência"), "dados": dados,
            "modo": modo if len(dados) == 2 else "normal", "usado": usado, "natural": usado, "mod": bonus, "total": total,
            "cd": cd, "resultado": "sucesso" if passou else "falha", "margem": total - cd, "bonusAplicado": True,
            "inspiracao": {"antes": antes, "depois": usado}}
    world["ultimaRolagem"] = roll
    return {"linhas": linhas, "rolagem": roll, "mundo": world, "sheet": sheet}


def _desfazer_falha(world: dict, salva: dict, cond) -> list[str]:
    linhas = []
    devolve = max(0, int(salva.get("devolve") or 0))
    if devolve:
        world["vida"] = min(int(world.get("vidaMax") or 0) or 10**6, int(world.get("vida") or 0) + devolve)
        linhas.append(f"Metade do dano: você recupera {devolve} PV. Vida {world.get('vida')}/{world.get('vidaMax')}.")
    condicao = str(salva.get("condicao") or "")
    if condicao and cond.tem(world, condicao):
        cond.remover(world, condicao)
        linhas.append(f"Sem {cond.nome(condicao).lower()}: a condição não pega.")
    return linhas
