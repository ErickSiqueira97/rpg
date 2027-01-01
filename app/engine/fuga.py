"""Marco de fuga: a ameaça que não se vence (Fase 4.2+4.4, adendo §5 do estudo da unificação).

O roteiro declara ``ameaca`` (MissionScript.ameaca) e um marco do tipo ``fuga``. A ameaça fica fora da lista de
inimigos: não tem PV, e atacá-la "não surte efeito". Só o motor credita o marco, e só por um predicado: o herói
cumpriu a cota de testes de Furtividade e está no ponto de fuga. Nem abate nem relato do narrador fecham o marco.

Falhar recua o herói ao refúgio, sem perder PV. Da segunda falha no mesmo trecho em diante a CD cai 2; a terceira
abre a rota alternativa. Na mesa a cota é de cada herói, o marco fecha quando todos os que estão de pé chegam, e
distrair a ameaça por um colega tira 2 da CD do próximo teste dele.
"""

from __future__ import annotations

import re
import unicodedata

from app.engine.rng import anotar, roll_d20, roller

CD_MINIMA = 5
ALIVIO = 2  # segunda falha, ajuda de um colega e rota alternativa
FALHAS_PARA_ROTA = 3
SEM_EFEITO = "não surte efeito"

_ESCONDER = (r"\b(escond\w*|esgueir\w*|furtiv\w*|sorrateir\w*|sem ser vist[oa]s?|sem (?:fazer )?(?:barulho|ruido)|"
             r"em silencio|prendo a respiracao|fujo|fugir|fugimos|escap\w*|avanc\w* (?:pela|nas|entre as) sombras?)\b")
_DISTRAIR = r"\b(distrai\w*|distracao|chamo a atencao|atraio|isca|ajudo|ajudar|dou cobertura)\b"


def _fold(texto: object) -> str:
    normal = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(c for c in normal if not unicodedata.combining(c))


def _nome_do_lugar(roteiro_id: str, valor: object) -> str:
    """O roteiro pode apontar um marco (vira o nome do ponto no mapa) ou escrever o lugar."""
    from app.mapas import pontos_da_missao

    chave = str(valor or "")
    return next((p["nome"] for p in pontos_da_missao(roteiro_id) if p["id"] in {chave, "obj-" + chave}), chave)


def iniciar(world: dict, ameaca: dict) -> None:
    """Põe a ameaça no mundo novo da missão, ligada ao marco de fuga dela."""
    marco = next((m["id"] for m in world.get("marcosConclusao") or [] if m.get("tipo") == "fuga"), "")
    if not ameaca or not marco:
        return
    roteiro = str(world.get("roteiroId") or "")
    furtividade = ameaca.get("furtividade") or {}
    alternativa = ameaca.get("rota_alternativa")
    if isinstance(alternativa, dict):
        alternativa = alternativa.get("texto") or alternativa.get("nome") or "um caminho mais longo"
    elif isinstance(alternativa, (list, tuple)):
        alternativa = ", ".join(_nome_do_lugar(roteiro, lugar) for lugar in alternativa)
    world["fuga"] = {
        "id": str(ameaca.get("id") or "ameaca"), "nome": str(ameaca.get("nome") or "A ameaça"), "marco": marco,
        "cd": int(furtividade.get("cd") or 12), "testes": max(1, int(furtividade.get("testes") or 3)),
        "ponto": _nome_do_lugar(roteiro, ameaca.get("ponto_de_fuga")),
        "refugio": _nome_do_lugar(roteiro, ameaca.get("refugio")),
        "rota": [_nome_do_lugar(roteiro, lugar) for lugar in ameaca.get("rota_da_ameaca") or []], "pos": 0,
        "alternativa": str(alternativa or "um caminho mais longo"),
        "instrucao": str(ameaca.get("instrucao_ameaca") or ""),
    }


def estado(world: dict | None) -> dict | None:
    fuga = (world or {}).get("fuga")
    return fuga if isinstance(fuga, dict) and fuga.get("marco") else None


def do_heroi(world: dict) -> dict:
    """O progresso do herói na fuga (na mesa, cada um tem o seu: app/grupo_comum.VITAIS)."""
    return {"feitos": 0, "falhas": 0, "ajuda": 0, "alternativa": False, "chegou": False, **(world.get("fugaHeroi") or {})}


def feita(world: dict) -> bool:
    fuga = estado(world)
    return bool(fuga and (world.get("progressoConclusao") or {}).get(fuga["marco"]))


def em_cena(world: dict | None) -> bool:
    """A cena de fuga está aberta: os marcos de antes dela já valem, ou o fim foi liberado, e ninguém escapou ainda."""
    fuga = estado(world)
    if fuga is None or world is None or feita(world) or world.get("objetivoStatus") in {"concluida", "falhou"}:
        return False
    if world.get("fimLiberado"):
        return True
    progresso = world.get("progressoConclusao") or {}
    for marco in world.get("marcosConclusao") or []:
        if marco.get("id") == fuga["marco"]:
            return True
        if not progresso.get(marco.get("id")):
            return False
    return True


def cd_atual(world: dict) -> int:
    fuga, heroi = estado(world) or {}, do_heroi(world)
    alivio = ALIVIO * max(0, heroi["falhas"] - 1) + (ALIVIO if heroi["alternativa"] else 0) + int(heroi["ajuda"])
    return max(CD_MINIMA, int(fuga.get("cd") or 12) - alivio)


def _cita_a_ameaca(nome: object, folded: str) -> bool:
    palavras = [p for p in re.findall(r"\w+", _fold(nome)) if len(p) >= 4]
    return any(re.search(rf"\b{re.escape(p)}\b", folded) for p in palavras)


def _ataca(world: dict, fuga: dict, folded: str, em_combate: bool) -> bool:
    from app.engine.acao_comum import ATTACK_WORDS, TECHNIQUE_WORDS, afirma

    if not afirma(ATTACK_WORDS, folded) and not re.search(TECHNIQUE_WORDS, folded):
        return False
    if _cita_a_ameaca(fuga["nome"], folded):
        return True
    outro = any(_cita_a_ameaca(i.get("nome"), folded) for i in [*(world.get("inimigos") or []), *(world.get("npcs") or [])]
                if isinstance(i, dict))
    return em_cena(world) and not em_combate and not outro and bool(afirma(ATTACK_WORDS, folded))


def quer_agir(world: dict, folded: str, em_combate: bool) -> str:
    """O que a ação faz com a ameaça: "atacar", "distrair", "esconder" ou "" (a ação não é da fuga)."""
    fuga = estado(world)
    if fuga is None or feita(world):
        return ""
    if _ataca(world, fuga, folded, em_combate):
        return "atacar"
    if em_combate or not em_cena(world):
        return ""
    if world.get("heroiChave") and re.search(_DISTRAIR, folded):
        return "distrair"
    return "esconder" if re.search(_ESCONDER, folded) and not do_heroi(world)["chegou"] else ""


def agir(world: dict, acao: str, folded: str, seed: str, bonus_de) -> list[str]:
    """Resolve a ação da fuga. ``bonus_de(pericia, atributo)`` devolve (bônus, vantagem, desvantagem) do herói."""
    fuga = estado(world)
    if fuga is None:
        return []
    if acao == "atacar":
        if em_cena(world) and fuga["refugio"] and not do_heroi(world)["chegou"]:
            world["local"] = fuga["refugio"]
        volta = f" Você é empurrado de volta: {fuga['refugio']}." if fuga["refugio"] else ""
        return [f"⛔ O golpe {SEM_EFEITO}: {fuga['nome']} não pode ser vencida em combate.{volta} A saída é fugir."]
    if acao == "distrair":
        world["auxilios"] = [*(world.get("auxilios") or []),
                             {"tipo": "fuga_ajuda", "de": str(world.get("heroiChave") or ""), "texto": folded,
                              "fonte": "Distração", "valor": ALIVIO}]
        return [f"📣 Você chama a atenção de {fuga['nome']} para longe de um colega."]
    return _esconder(world, fuga, seed, bonus_de)


def _esconder(world: dict, fuga: dict, seed: str, bonus_de) -> list[str]:
    heroi, cd = do_heroi(world), cd_atual(world)
    trecho = heroi["feitos"] + 1
    bonus, vantagem, desvantagem = bonus_de("furtividade", "agilidade")
    chave = f"{seed}|fuga|{trecho}"
    anotar(chave, nome=f"Furtividade, trecho {trecho}")
    _dados, usado, modo = roll_d20(roller(chave), vantagem, desvantagem)
    total = usado + bonus
    cabeca = (f"🎲 Furtividade, trecho {trecho} de {fuga['testes']}{' (' + modo + ')' if modo != 'normal' else ''}: "
              f"{usado} + {bonus} = {total} vs CD {cd}")
    heroi["ajuda"] = 0
    if total >= cd:
        heroi.update(feitos=trecho, falhas=0)
        if fuga["rota"]:
            fuga["pos"] = (int(fuga.get("pos") or 0) + 1) % len(fuga["rota"])
        linhas = [f"{cabeca} — sucesso: {fuga['nome']} passa sem notar você."]
        if trecho >= fuga["testes"]:
            heroi["chegou"] = True
            world["local"] = fuga["ponto"] or world.get("local") or ""
            linhas.append(f"🏃 Você alcança o ponto de fuga: {world['local']}.")
        world["fugaHeroi"] = heroi
        return linhas
    heroi["falhas"] += 1
    fuga["pos"] = 0
    if fuga["refugio"]:
        world["local"] = fuga["refugio"]
    linhas = [f"{cabeca} — falha: {fuga['nome']} percebe você. Você recua sem ferimento"
              + (f" até {fuga['refugio']}" if fuga["refugio"] else "") + " e tenta o trecho de novo."]
    if heroi["falhas"] >= FALHAS_PARA_ROTA and not heroi["alternativa"]:
        heroi["alternativa"] = True
        linhas.append(f"🗺️ Outra rota se abre: {fuga['alternativa']}. Ela é mais longa e mais fácil.")
    elif heroi["falhas"] == 2:
        linhas.append(f"Um barulho longe distrai {fuga['nome']}: o próximo teste fica mais fácil.")
    world["fugaHeroi"] = heroi
    return linhas


def receber_ajuda(heroi: dict, valor: int) -> str:
    atual = {"feitos": 0, "falhas": 0, "alternativa": False, "chegou": False, **(heroi.get("fugaHeroi") or {})}
    atual["ajuda"] = int(valor)
    heroi["fugaHeroi"] = atual
    return f"faz o próximo teste de Furtividade com CD {int(valor)} menor"


def quem_recebe(herois: dict, de: str, citados: list[str], perto: list[str]) -> list[str]:
    """Quem a distração ajuda: o citado na ação ou o colega mais atrasado na fuga."""
    def fuga_de(uid: str) -> dict:
        return (herois.get(uid) or {}).get("fugaHeroi") or {}

    faltam = [uid for uid in citados or perto
              if uid != de and not fuga_de(uid).get("chegou") and int((herois.get(uid) or {}).get("vida") or 0) > 0]
    return sorted(faltam, key=lambda uid: int(fuga_de(uid).get("feitos") or 0))[:1]


# --------------------------------------------------------------------------- crédito do marco (só daqui)


def _escapou(world: dict, heroi: dict, local: object) -> bool:
    fuga = estado(world) or {}
    cumpriu = bool(heroi.get("chegou")) and int(heroi.get("feitos") or 0) >= int(fuga.get("testes") or 1)
    return cumpriu and (not fuga.get("ponto") or _fold(local) == _fold(fuga["ponto"]))


def _creditar(world: dict, fuga: dict) -> list[str]:
    from app.story_progresso import markers_satisfied, registrar_ordem

    progresso = world.get("progressoConclusao")
    if not isinstance(progresso, dict):
        return []
    antes = dict(progresso)
    progresso[fuga["marco"]] = True
    registrar_ordem(world, antes)
    if not any(m.get("tipo") == "final" for m in world.get("marcosConclusao") or []) and markers_satisfied(world):
        world.update(objetivoStatus="concluida", recompensaElegivel=True)  # a fuga é o fim da missão
    return [f"🏁 Fuga de {fuga['nome']} concluída."]


def conferir_solo(world: dict) -> list[str]:
    fuga = estado(world)
    if fuga is None or feita(world) or world.get("heroiChave") or not em_cena(world):
        return []
    return _creditar(world, fuga) if _escapou(world, do_heroi(world), world.get("local")) else []


def conferir_mesa(mundo: dict) -> list[str]:
    """Na mesa, o marco fecha quando todos os heróis de pé escaparam."""
    fuga = estado(mundo)
    if fuga is None or feita(mundo) or not em_cena(mundo):
        return []
    de_pe = [h for h in ((mundo.get("grupo") or {}).get("herois") or {}).values() if int(h.get("vida") or 0) > 0]
    frentes = bool((mundo.get("grupo") or {}).get("frentes"))  # com frentes, o "local" do herói é a frente dele
    if not de_pe or not all(_escapou(mundo, h.get("fugaHeroi") or {}, fuga["ponto"] if frentes else h.get("local")) for h in de_pe):
        return []
    return _creditar(mundo, fuga)


# --------------------------------------------------------------------------- narrador e tela


def linhas_narrador(world: dict) -> list[str]:
    fuga = estado(world)
    if fuga is None or feita(world):
        return []
    linhas = [f"AMEAÇA INVENCÍVEL: {fuga['nome']}. Não pode ser vencida em combate: nunca a descreva ferida, "
              f"enfraquecida ou derrotada. {fuga['instrucao']}".strip()]
    if em_cena(world):
        linhas.append("CENA DE FUGA: só o motor diz se o herói passou escondido, foi percebido ou escapou. Narre o resultado "
                      "da linha do motor e não dê a fuga por feita antes dela.")
    return linhas


def falta(world: dict, marco_id: str) -> str:
    """A linha "falta: ..." do marco de fuga (vazia se o marco não é ele)."""
    fuga = estado(world)
    if fuga is None or fuga["marco"] != marco_id:
        return ""
    herois = [h for h in ((world.get("grupo") or {}).get("herois") or {}).values() if int(h.get("vida") or 0) > 0]
    if herois:
        chegaram = sum(1 for h in herois if (h.get("fugaHeroi") or {}).get("chegou"))
        return f"fugir de {fuga['nome']} ({chegaram}/{len(herois)} heróis a salvo)"
    return f"fugir de {fuga['nome']} (Furtividade {do_heroi(world)['feitos']}/{fuga['testes']})"


def zona_de_perigo(world: dict | None) -> list[str]:
    """Os lugares onde a ameaça está e os vizinhos dela na rota, para o mapa destacar."""
    fuga = estado(world)
    if fuga is None or world is None or not em_cena(world) or not fuga["rota"]:
        return []
    pos, rota = int(fuga.get("pos") or 0) % len(fuga["rota"]), fuga["rota"]
    return list(dict.fromkeys(rota[i] for i in (pos, pos - 1, pos + 1) if 0 <= i < len(rota)))


def publico(world: dict | None) -> dict | None:
    """A cena de fuga para a tela: progresso, CD e as ações do herói."""
    fuga = estado(world)
    if fuga is None or world is None or not em_cena(world):
        return None
    heroi, cd = do_heroi(world), cd_atual(world)
    acoes = [] if heroi["chegou"] else [
        {"nota": f"Furtividade · CD {cd} · trecho {heroi['feitos'] + 1} de {fuga['testes']}",
         "rotulo": ("Esconder-se", "Mover-se nas sombras", "Esperar e passar")[min(heroi["feitos"], 2)],
         "texto": ("Me escondo e espero a ameaça se afastar.", "Avanço pelas sombras, sem fazer barulho.",
                   "Prendo a respiração até ela passar e sigo escondido.")[min(heroi["feitos"], 2)]}]
    if world.get("heroiChave"):
        acoes.append({"rotulo": "Distrair a ameaça", "nota": f"ajuda um colega · CD {ALIVIO} menor", "texto": "Chamo a atenção da ameaça para ajudar quem ficou para trás."})
    return {"ameaca": fuga["nome"], "feitos": heroi["feitos"], "testes": fuga["testes"], "cd": cd,
            "chegou": heroi["chegou"], "pontoDeFuga": fuga["ponto"], "perigo": zona_de_perigo(world),
            "rotaAlternativa": fuga["alternativa"] if heroi["alternativa"] else "", "acoes": acoes}
