"""De onde vem a ação: habilidade, item ou perícia citados pelo jogador, alvo, movimento, crime e ações repetidas.

Saíram do ``app/engine/resolve.py`` na Fase 3 do plano de melhoria. O ``resolve.py`` continua exportando os mesmos nomes.
"""

from __future__ import annotations

from app.frases import plural
import re

from app.engine import condicoes as cond
from app.engine import fontes
from app.engine import habilidades as habs
from app.engine.math import modifier
from app.engine.sheet import pericias_proficientes, proficiency_bonus
from app.engine import usos
from app.engine import itens_oficio
from app.engine import tatica, turno
from app.engine.rng import anotar, roll_d20, roll_die, roller
from app.engine.acao_comum import _NEGADO_ANTES, ATTACK_WORDS, afirma, MOVE_WORDS, TECHNIQUE_WORDS, _active_enemies, _bonus_and_sides, _enemy_key, _fold, _in_combat, _sync_pe, soma_do_teste
from app.engine.acao_inimigos import _enemy_turn
from app.engine.tipos import como_dict, como_lista, pe_atual


def _sanity_intent(intent: dict, folded: str, sheet: dict | None = None) -> dict:
    """O árbitro (IA) não decide sozinho que houve ataque, técnica ou deslocamento.

    O texto do jogador precisa dizer isso. Investigar, abrir uma caixa ou usar um
    dado de bônus nunca viram ataque.
    """
    from app.engine import intencao

    checked = dict(intent)
    if (checked.get("tipo") == "ataque" or checked.get("intencao") == "atacar") and not afirma(ATTACK_WORDS, folded):
        # Cartão 213: vale a ação declarada (observar, conversar, mover), não o atributo que a IA deu ao golpe.
        checked = intencao.sem_ataque(checked, folded)
    # Citar pelo nome uma técnica preparada no deck é pedir a técnica (F3).
    from app.techniques import TECNICAS, citaveis

    cita_deck = any(
        re.search(r"\b" + re.escape(_fold(str(como_dict(TECNICAS[tid])["nome"]))) + r"\b", folded)
        for tid in citaveis(sheet or {})
    )
    # Bug 5 do playtest de 15/12: "mantenho Pele de Ferro ativa" fala de uma técnica que já está valendo. Não conjura
    # de novo nem cobra PE outra vez.
    if cita_deck and re.search(TECNICA_JA_ATIVA, folded):
        checked.update({"tipo": "nenhum", "intencao": "nenhum", "corrigido": "tecnica_ja_ativa"})
        return checked
    # Plano do Bambu, A3: "uso uma técnica contra o Rato" (o botão de técnica da luta, sem nome) também é pedir a
    # técnica. Sem isto, o árbitro dizia ataque, o ataque sem verbo de ataque virava "nenhum" logo acima e a vez
    # passava sem PE nem efeito (ou virava um teste comum, se o árbitro dissesse perícia).
    pede_tecnica = cita_deck or re.search(PEDIDO_DE_TECNICA, folded) is not None
    if pede_tecnica and checked.get("tipo") in {"nenhum", "", None, "ataque", "pericia", "atributo", "salvaguarda"}:
        checked.update({"tipo": "tecnica", "intencao": "tecnica"})
    if (checked.get("tipo") == "tecnica" or checked.get("intencao") == "tecnica") and not cita_deck and not re.search(TECHNIQUE_WORDS, folded):
        checked["tipo"] = "pericia" if checked.get("pericia") else "nenhum"
        checked["intencao"] = "teste" if checked["tipo"] != "nenhum" else "nenhum"
        checked["corrigido"] = "tecnica_sem_pedido"
    # Pergunta honesta não é Enganação; examinar e interrogar não são técnica nem ataque (app/engine/intencao.py).
    checked = intencao.corrigir(checked, folded, cita_deck)
    if checked.get("zona") and not re.search(MOVE_WORDS, folded):
        checked["zona"] = ""
    # Passar sem ser notado é Furtividade (Agilidade), seja qual for a perícia que o árbitro escolheu:
    # o rótulo da mesa, a perícia e o atributo da conta saem desta intenção (Fase 0, item 3).
    if (checked.get("tipo") in {"pericia", "atributo"} and checked.get("pericia") != "furtividade"
            and re.search(STEALTH_WORDS, folded)):
        checked.update({"tipo": "pericia", "pericia": "furtividade", "atributo": "agilidade", "corrigido": "furtividade"})
    return checked


# Pedido de técnica sem nome: verbo de uso com "técnica", "magia" ou "feitiço" de objeto ("uso uma técnica contra o
# Rato", "lanço uma magia de Aura"). É o texto do botão de técnica da luta (app/engine/combate_vivo.opcoes_de_combate).
# "Observo a técnica do Rato" e "falo da técnica dela" não pedem nada.
PEDIDO_DE_TECNICA = (
    r"\b(uso|usar|lanco|lancar|conjuro|conjurar|solto|soltar|aplico|aplicar|canalizo|canalizar)\s+"
    r"(uma\s+|a\s+|minha\s+|outra\s+)?(tecnica|magia|feitico)\b"
)


# Técnica já ativa citada de passagem: manter não é conjurar.
TECNICA_JA_ATIVA = (
    r"\b(mantenho|mantendo|manter|continuo com|continuo|sigo com|seguir com|deixo)\b[^.]{0,40}\bativ[ao]s?\b"
    r"|\b(ja|ainda)\s+(esta\s+|estao\s+)?ativ[ao]s?\b"
)


from app.engine.intencao import STEALTH_WORDS  # noqa: E402 (o resto do motor importa daqui)


def _owned_abilities(sheet: dict) -> list[dict]:
    """Habilidades da ficha (marcosSaga) já liberadas pelo nível."""
    level = int(sheet.get("nivel") or 1)
    owned = []
    for item in sheet.get("marcosSaga") or []:
        if not isinstance(item, dict) or not str(item.get("habilidade") or "").strip():
            continue
        if int(item.get("nivel") or 1) > level:
            continue
        owned.append(item)
    return owned


def _ability_id(name: str, class_id: str) -> str:
    from app.catalog import LEVEL_ONE_MARKS

    folded = _fold(name)
    for mark in como_lista(LEVEL_ONE_MARKS.get(class_id)):
        if _fold(mark["nome"]) == folded:
            return mark["id"]
    return ""


def _cited_ability(sheet: dict, folded: str) -> dict | None:
    """Habilidade da ficha citada pelo nome na ação (a de nome mais longo vence)."""
    best = None
    for item in _owned_abilities(sheet):
        name = _fold(str(item["habilidade"]).strip())
        if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", folded):
            if best is None or len(name) > len(_fold(best["habilidade"])):
                best = item
    if best is None:
        return None
    return {
        "id": _ability_id(best["habilidade"], str(sheet.get("classeId") or "")),
        "nome": str(best["habilidade"]).strip(),
        "pendente": bool(best.get("pendente")),
    }


def _pick_target(world: dict, intent: dict, folded: str) -> dict | None:
    living = _active_enemies(world)
    if not living:
        return None
    wanted = _fold(str(intent.get("alvo") or ""))
    for enemy in living:
        name = _fold(str(enemy.get("nome") or ""))
        if name and (name in folded or (wanted and (wanted in name or name in wanted))):
            return enemy
    return living[0]


_SEGUE = object()  # a etapa não é desta ação: segue para a próxima


def _bonus_de(character, world: dict, sheet: dict):
    """(pericia, atributo) -> (bônus, vantagem, desvantagem) do herói, para os testes que o motor da cena rola."""
    def bonus_de(pericia: str, atributo: str) -> tuple[int, bool, bool]:
        flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="pericia", ability=atributo,
                                                  proficient=pericia in pericias_proficientes(sheet), skill=pericia)
        return flat, adv, dis

    return bonus_de


def _fonte_fuga(character, world: dict, sheet: dict, folded: str, seed: str):
    """Esconder-se, distrair ou atacar a ameaça que não se vence (app/engine/fuga.py)."""
    from app.engine import fuga

    acao = fuga.quer_agir(world, folded, _in_combat(world))
    return fuga.agir(world, acao, folded, seed, _bonus_de(character, world, sheet)) if acao else _SEGUE


def _fonte_viagem(character, world: dict, sheet: dict, folded: str, seed: str):
    """Seguir viagem no navio, se há viagem em curso."""
    from app.engine import viagem

    if not viagem.quer_seguir(world, folded):
        return _SEGUE
    if _in_combat(world):
        return ["Com inimigos a bordo, o navio não segue: primeiro a luta."]
    return viagem.avancar(world, seed, _bonus_de(character, world, sheet))


def _fonte_ambicao(character, world: dict, sheet: dict, folded: str, seed: str, mode: str, profile: str):
    """Ambição de Ver, de Ferro ou de Coroa."""
    found_amb = re.search(r"\bambicao de (ver|ferro|coroa)\b", folded)
    if not (found_amb and fontes.tem(sheet, "ambicao")):
        return _SEGUE
    if found_amb.group(1) == "coroa":
        if not _in_combat(world):
            return ["A Ambição de Coroa é para o meio da luta."]
        lines: list[str] | None = fontes.ambicao_coroa(character, world, sheet, seed, _active_enemies(world))
    else:
        lines = fontes.ambicao(world, sheet, found_amb.group(1))
    if lines and lines[0][:1] in {"👑", "👁", "⚫"} and _in_combat(world):
        lines.extend(_enemy_turn(character, world, sheet, seed + "|ambicao", mode, profile))
    return lines


def _fonte_forma(world: dict, sheet: dict, folded: str):
    """Escolher a forma do Dom."""
    if re.search(r"\b(minha forma|escolho a forma|forma do dom)\b", folded) and fontes.tem(sheet, "dom_forma"):
        return fontes.escolher_forma(sheet, folded)
    return _SEGUE


def _fonte_despertar_liberar_territorio(world: dict, sheet: dict, folded: str):
    """Despertar, Liberação da arma e Território (depois da Ambição, como sempre foi)."""
    if re.search(r"\b(desperto|despertar)\b", folded) and fontes.tem(sheet, "despertar"):
        motivo = fontes.pode_despertar(world, sheet)
        return fontes.despertar(world, sheet) if not motivo else [motivo]
    if re.search(r"\blibero\s+(a\s+|minha\s+)?(arma|lamina|espada)|\bliberacao\b", folded):
        return fontes.liberar_arma(world, sheet)
    if re.search(r"\bterritorio\b", folded) and fontes.tem(sheet, "territorio"):
        regra = next((r for r in ("luz", "cobertura", "ruido") if r in folded), "")
        if not regra:
            return ["Escolha a regra do Território: luz, cobertura ou ruído."]
        return fontes.territorio(world, sheet, {"ruido": "ruído"}.get(regra, regra))
    return _SEGUE


def _fonte_poco(character, world: dict, sheet: dict, folded: str, seed: str, mode: str, profile: str):
    """Restaurar no Poço (Chamado); em combate gasta a ação da rodada."""
    from app.engine import chamado

    if not re.search(chamado.RESTAURAR, folded):
        return _SEGUE
    lines, usou = chamado.restaurar(world, sheet)
    if usou and _in_combat(world):
        # Em combate, a restauração gasta a ação da rodada: os inimigos agem em seguida.
        lines.extend(_enemy_turn(character, world, sheet, seed + "|poco", mode, profile))
    return lines


def _fonte_sombras(character, world: dict, sheet: dict, folded: str, seed: str, mode: str, profile: str):
    """Pastor de Sombras: soltar, erguer ou chamar sombras."""
    from app.engine import sombras

    if not sombras.e_pastor(sheet):
        return _SEGUE
    found_soltar = re.search(sombras.SOLTAR, folded)
    if found_soltar:
        return sombras.soltar(world, sheet, found_soltar.group("nome"))
    erguer = re.search(sombras.ERGUER, folded)
    if not (erguer or re.search(sombras.CHAMAR, folded)):
        return _SEGUE
    em_combate = _in_combat(world)
    if erguer:
        lines, cost = sombras.erguer(world, sheet, character.attributes, folded, em_combate)
    else:
        lines, cost = sombras.chamar(world, sheet, character.attributes, em_combate)
    if cost:
        _sync_pe(world, sheet, sombras._pe(world) - cost)
        if em_combate:
            # Erguer e chamar gastam a ação da rodada: os inimigos (e as sombras) agem em seguida.
            lines.extend(_enemy_turn(character, world, sheet, seed + "|sombras", mode, profile))
    return lines


def _fonte_eco(character, world: dict, sheet: dict, folded: str):
    """Invocar um Eco; para o Pastor de Sombras, o Eco vira uma sombra."""
    from app.engine import sombras

    if not re.search(r"\binvoc\w*\s+(um\s+|o\s+|meu\s+)?eco\b", folded):
        return _SEGUE
    pastor = sombras.e_pastor(sheet)
    if pastor:
        recusa, pode = sombras.eco_como_sombra(world, sheet, character.attributes)
        if not pode:
            return recusa
    lines, cost = fontes.invocar_eco(world, sheet)
    if cost:
        current = pe_atual(world)
        _sync_pe(world, sheet, current - cost)
        if pastor:
            # O Eco do Pastor de Sombras é uma sombra: números da sombra e até o fim do combate.
            world["aliados"] = [*(world.get("aliados") or [])[:-1], sombras.nova_sombra("", sheet, character.attributes)]
            lines = [f"🌑 Uma sombra atende o chamado e luta ao seu lado até o fim do combate (-{cost} PE)."]
    return lines


def _fonte_forja(world: dict, sheet: dict, folded: str, action: str):
    """Forja do Preço (troca equivalente), fora de combate."""
    found = re.search(r"\b(forjo|transmuto|forjar|transmutar)\b\s*(.*)", folded)
    if not (found and fontes.tem(sheet, "troca_equivalente")):
        return _SEGUE
    if _in_combat(world):
        return ["A Forja do Preço pede calma: não dá para transmutar no meio do combate."]
    texto = action[found.start(2):].strip() if found.group(2) else ""
    return fontes.forjar(world, sheet, texto)


def _fonte_fim(world: dict, sheet: dict, folded: str):
    """Saga, voltar da pele emprestada e o Rito do Sino. None = a ação não é de fonte."""
    from app.engine import sagas_motor

    saga_lines = sagas_motor.acao(world, folded)
    if saga_lines is not None:
        return saga_lines
    if world.get("peleEmprestada") and re.search(r"\bvolto\b.*\bforma\b", folded):
        world["peleEmprestada"] = 0
        return ["Você volta à sua forma."]
    if re.search(r"\brito do sino\b", folded):
        return fontes.rito(world, sheet, fontes.tipo_do_rito(folded), _in_combat(world))
    return None


def _sem_nomes_da_cena(world: dict, folded: str) -> str:
    nomes = [str(x.get("nome") or "") for x in [*(world.get("inimigos") or []), *(world.get("npcs") or [])] if isinstance(x, dict)]
    palavras = {w for nome in nomes for w in re.findall(r"\w+", _fold(nome)) if len(w) >= 4}
    if not palavras:
        return folded
    return re.sub(r"\b(" + "|".join(sorted(map(re.escape, palavras), key=len, reverse=True)) + r")\b", " ", folded)


def _source_action(character, world: dict, sheet: dict, folded: str, action: str, seed: str = "", mode: str = "missao", profile: str = "normal") -> list[str] | None:
    """Ações das fontes de poder (app/engine/fontes.py). None = a ação não é de fonte.

    Cada etapa devolve ``_SEGUE`` quando a ação não é dela; a primeira que responde encerra (N2: era uma função só, de complexidade 33).
    """
    # Nomes de quem está na cena (inimigos, o oponente do duelo, NPCs) não disparam as fontes de uma palavra só:
    # "ataco o Guerreiro do Despertar" não é "desperto" (relato da Sasa na ranqueada, 13/12). Itens continuam
    # lendo o texto inteiro ("viro o capataz" com a Máscara de Cera).
    sem_nomes = _sem_nomes_da_cena(world, folded)
    etapas = (
        lambda: _fonte_fuga(character, world, sheet, folded, seed),
        lambda: _fonte_viagem(character, world, sheet, folded, seed),
        lambda: _fonte_forma(world, sheet, sem_nomes),
        lambda: _fonte_ambicao(character, world, sheet, folded, seed, mode, profile),
        lambda: _fonte_despertar_liberar_territorio(world, sheet, sem_nomes),
        lambda: _fonte_poco(character, world, sheet, folded, seed, mode, profile),
        lambda: _fonte_sombras(character, world, sheet, folded, seed, mode, profile),
        lambda: _fonte_eco(character, world, sheet, folded),
        lambda: _fonte_forja(world, sheet, folded, action),
    )
    for etapa in etapas:
        lines = etapa()
        if lines is not _SEGUE:
            return lines
    hab_lines = _skill_action(character, world, sheet, folded, action, seed, mode, profile)
    if hab_lines is not None:
        return hab_lines
    item_lines = _item_action(character, world, sheet, folded, seed)
    if item_lines is not None:
        return item_lines
    return _fonte_fim(world, sheet, folded)


TRACK_WORDS = r"\b(rastr\w*|pegadas?|pistas? no chao|trilha|farej\w*|sigo (o|a|as|os)\b)"


MONEY_WORDS = r"\b(runas?|dinheiro|pago|pagar|pagamento|suborn\w*|ouro|moedas?|preco|negocio|lucro|comissao|recompensa)\b"


def _skill_advantage(character, world: dict, sheet: dict, intent: dict, folded: str) -> tuple[dict, list[str]]:
    """Vantagens que vêm de habilidade e dependem do que o jogador disse."""
    rolls = intent.get("tipo") in {"pericia", "atributo", "ataque", "salvaguarda"}
    if not rolls:
        return intent, []
    lines = []
    intent = dict(intent)
    if habs.tem(sheet, "labia") and intent.get("pericia") in {"persuasao", "enganacao"} and re.search(MONEY_WORDS, folded):
        intent["vantagem"] = "vantagem"
        lines.append("Língua de Mercador: dinheiro na conversa, vantagem.")
    forma = fontes.dom_ativo(world, sheet)
    if forma and intent.get("pericia") == forma["pericia"]:
        intent["vantagem"] = "vantagem"
        lines.append(f"{forma['nome']}: vantagem.")
    if habs.tem(sheet, "faro") and intent.get("pericia") in {"sobrevivencia", "percepcao", "investigacao"} and re.search(TRACK_WORDS, folded):
        intent["vantagem"] = "vantagem"
        lines.append("Faro de Rastro: vantagem para seguir o rastro.")
    if habs.tem(sheet, "fuga") and (intent.get("intencao") == "fugir" or re.search(r"\b(fujo|fugir|escapo|escapar)\b", folded)):
        intent["vantagem"] = "vantagem"
        lines.append("Pés de Corredor: vantagem para fugir.")
    order = world.get("ordemDeMarcha") or {}
    if order.get("para") and _fold(order["para"]) and _fold(order["para"]).split()[0] in _fold(character.name):
        intent["vantagem"] = "vantagem"
        world["ordemDeMarcha"] = None
        lines.append("Ordem de Marcha: vantagem neste teste.")
    # Etapa 2, Parte C: ferramenta, instrumento, jogo ou foco citado na ação dá vantagem no teste do ofício.
    lines.extend(itens_oficio.aplicar(world, intent, folded))
    return intent, lines


def _has_item(world: dict, item_id: str) -> bool:
    from app.items import descrever

    names = [*(world.get("inventario") or []),
             *((e or {}).get("nome", "") for e in (world.get("equipados") or {}).values() if isinstance(e, dict))]
    return any(descrever(name)["id"] == item_id for name in names)


def _item_action(character, world: dict, sheet: dict, folded: str, seed: str) -> list[str] | None:
    """Itens de efeito da Etapa 4 usados pela ação do jogador. None = não é uso de item."""
    if re.search(r"\bbussola\b", folded) and re.search(r"\b(uso|consulto|olho|sigo|pego)\b", folded) and _has_item(world, "bussola_mente"):
        if not usos.gastar(world, sheet, "item:bussola", 1, "dia"):
            return ["A Bússola que Mente já apontou hoje."]
        world["bonusProximoTeste"] = 1
        total = usos.marcar(sheet, "bussola", motivo="seguiu a Bússola que Mente")
        lines = [f"🧭 A Bússola que Mente aponta: +1 no próximo teste. Marca da bússola {total}."]
        if total >= 3 and not sheet.get("bussolaDecisao"):
            sheet["bussolaDecisao"] = True
            lines.append("Três marcas: a bússola vai pesar na decisão final da saga.")
        return lines
    if re.search(r"\bcarta que respira\b|\b(leio|abro|uso) a carta\b", folded) and _has_item(world, "carta_respira"):
        if not usos.gastar(world, sheet, "item:carta:" + str(world.get("roteiroId") or ""), 1, "missao"):
            return ["A Carta que Respira já mostrou o que podia neste ato."]
        from app.mapas import revelar_local
        from app.sagas import saga_do_ato

        found = saga_do_ato(str(world.get("roteiroId") or ""))
        title = revelar_local(sheet, found[0].id) if found else ""
        world["lugarRevelado"] = True
        return [f"🗺️ A Carta que Respira mostra {title} no mapa da saga." if title
                else "🗺️ A Carta que Respira mostra um lugar escondido desta missão."]
    if re.search(r"\bmascara de cera\b", folded) and _has_item(world, "mascara_cera"):
        npcs_seen = [str(n.get("nome") or "") for n in world.get("npcs") or [] if isinstance(n, dict) and n.get("nome")]
        target = next((n for n in npcs_seen if _fold(n) and _fold(n).split()[-1] in folded), "")
        if not target:
            return ["A Máscara de Cera só copia o rosto de alguém que você já viu nesta missão."]
        flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="pericia", ability="essencia",
                                                 proficient="enganacao" in pericias_proficientes(sheet), skill="enganacao")
        _dice, used, _modo = roll_d20(roller(seed + "|mascara"), adv, dis)
        ok = used + flat >= 12
        world["disfarce"] = {"como": target, "mantido": ok}
        return [f"🎭 Máscara de Cera: você assume o rosto de {target}. Enganação {used} + {flat} = {used + flat} vs CD 12 — "
                + ("o disfarce se sustenta." if ok else "algo no rosto não convence; quem olhar com atenção vai perceber.")]
    if re.search(r"\bchave do porteiro\b", folded) and _has_item(world, "chave_porteiro"):
        if not usos.gastar(world, sheet, "item:chave", 1, "missao"):
            return ["A Chave do Porteiro já abriu sua porta nesta missão."]
        world["portaAberta"] = True
        return ["🗝️ A Chave do Porteiro gira sem resistência: uma porta trancada se abre, sem teste."]
    if re.search(r"\blivro.caixa\b", folded) and _has_item(world, "livro_caixa"):
        from app.engine import npcs

        if not usos.gastar(world, sheet, "item:livro", 1, "missao"):
            return ["O Livro-Caixa já contou o que sabia nesta missão."]
        for actor in npcs.atores(world):
            hidden = [c for c in actor.get("pistas") or [] if not c.get("revelada")]
            if hidden:
                lines = [f"📒 O Livro-Caixa tem uma conta em nome de {npcs._nome(actor)}."]
                npcs._liberar_pista(world, actor, hidden[0]["id"], lines)
                return lines
        return ["📒 O Livro-Caixa não tem nada sobre ninguém desta cena."]
    if re.search(r"\bdiario do relojoeiro\b|\b(leio|abro|consulto|uso) o diario\b", folded) and _has_item(world, "diario_relojoeiro"):
        living = _active_enemies(world) or [e for e in world.get("inimigos") or [] if int(e.get("vida") or 0) > 0]
        if not living:
            return ["📓 O Diário do Relojoeiro Mudo não tem nada sobre o que está à sua frente agora."]
        if not usos.gastar(world, sheet, "item:diario", 1, "missao"):
            return ["📓 O Diário do Relojoeiro Mudo já mostrou o que sabia nesta missão."]
        living[0]["lidoOk"] = True  # bestiário: o Diário estuda a criatura (etapa 3)
        return ["📓 Diário do Relojoeiro Mudo: " + _traits_text(living[0])]
    if re.search(r"\bmanual da moldura\b|\b(leio|estudo|abro|consulto) o manual\b", folded) and _has_item(world, "manual_moldura"):
        if not usos.gastar(world, sheet, "item:manual", 1, "missao"):
            return ["📘 O Manual da Moldura já ensinou o que podia nesta missão."]
        world["vantagemProximoTeste"] = "Manual da Moldura"
        return ["📘 Manual da Moldura: você vê onde a pintura acaba. Vantagem no próximo teste."]
    return _itens_do_srd(character, world, sheet, folded, seed)


def _itens_do_srd(character, world: dict, sheet: dict, folded: str, seed: str) -> list[str] | None:
    from app.engine import itens_frasco, itens_uso

    # Frascos e venenos da mochila (SRD 5.2.1, Etapa 2, Parte B): gastam um e resolvem pelos dados do campo.
    frasco = itens_frasco.usar(world, sheet, character.attributes or {}, folded, seed)
    if frasco is not None:
        return frasco
    # Itens com uso por missão (SRD 5.2.1, Etapa 1): resolvidos pelos dados do efeito, sem regra por item.
    return itens_uso.usar_citado(world, sheet, folded, seed)


def _skill_action(character, world: dict, sheet: dict, folded: str, action: str, seed: str = "", mode: str = "missao", profile: str = "normal") -> list[str] | None:
    """Ações das habilidades (app/engine/habilidades.py). None = a ação não é de habilidade."""
    campaign = bool(world.get("heroiChave"))
    if re.search(r"\b(carrego|carregar)\s+(o\s+)?golpe\b|\bgolpe pleno\b", folded) and habs.tem(sheet, "golpe_carregado"):
        world["golpeCarregado"] = True
        lines = ["💪 Golpe Pleno: você gasta a rodada carregando. O primeiro acerto da próxima rodada causa dano dobrado."]
        lines.extend(_enemy_turn(character, world, sheet, seed + "|carga", mode, profile))
        return lines
    if re.search(r"\bsegundo folego\b|\b(recupero|retomo|tomo) (o )?folego\b", folded) and habs.tem(sheet, "segundo_folego"):
        if not usos.gastar(world, sheet, "hab:segundo_folego", 1, "descanso_longo"):
            return ["Segundo Fôlego já foi usado. Volta no descanso longo."]
        anotar(seed + "|segundo_folego", nome="Segundo Fôlego")
        from app.engine.magias_m4 import cura_rolada

        nivel = int(sheet.get("nivel") or 1)
        cura, nota = cura_rolada(world, roll_die(roller(seed + "|segundo_folego"), 10) + nivel, 10 + nivel)
        world["vida"] = min(int(world.get("vidaMax") or cura), int(world.get("vida") or 0) + cura)
        lines = [f"🌬️ Segundo Fôlego: 1d10 + nível = {cura} PV{nota}. Vida {world['vida']}/{world['vidaMax']}."]
        if _in_combat(world):
            lines.extend(_enemy_turn(character, world, sheet, seed + "|folego", mode, profile))
        return lines
    if re.search(r"\bmira paciente\b|\bmiro com calma\b", folded) and habs.tem(sheet, "mira_paciente"):
        world["miraPaciente"] = True
        lines = ["🎯 Mira Paciente: você gasta a rodada mirando. O próximo ataque à distância tem vantagem e +2 no dano."]
        lines.extend(_enemy_turn(character, world, sheet, seed + "|mira", mode, profile))
        return lines
    if re.search(r"\bbrado de ferro\b|\bprovoco\b", folded) and habs.tem(sheet, "provocar"):
        if not campaign:
            return ["Brado de Ferro só vale na campanha em grupo, onde há aliados para proteger."]
        living = _active_enemies(world)
        for enemy in living:
            cond.aplicar(enemy, "provocado", 1, fonte=str(world["heroiChave"]))
        return [f"📣 Brado de Ferro: {plural(len(living), 'inimigo provocado', 'inimigos provocados')} por 1 rodada; só atacam você."]
    found = re.search(r"\bordem de marcha\s+(para|a|ao)\s+(.+)", folded)
    if found and habs.tem(sheet, "comando"):
        if not campaign:
            return ["Ordem de Marcha só vale na campanha em grupo."]
        ally = action[found.start(2):].strip(" .!") if found.start(2) < len(action) else found.group(2)
        world["ordemDeMarcha"] = {"para": ally[:60]}
        return [f"🎖️ Ordem de Marcha: {ally} ganha vantagem no próximo teste."]
    if re.search(r"\bolho de mestre\b|\bestudo o (inimigo|adversario|oponente)\b", folded) and habs.tem(sheet, "ler_adversario"):
        return _read_opponent(character, world, sheet, seed)
    if re.search(r"\bfio da meada\b|\bjunto as pistas\b", folded) and habs.tem(sheet, "deducao"):
        return _connect_clues(world, sheet)
    return None


def _read_opponent(character, world: dict, sheet: dict, seed: str) -> list[str]:
    living = _active_enemies(world) or [e for e in world.get("inimigos") or [] if int(e.get("vida") or 0) > 0]
    if not living:
        return ["Não há adversário para estudar."]
    enemy = living[0]
    if enemy.get("lido"):
        return [f"Você já leu {enemy.get('nome') or 'o adversário'}."]
    dc = 10 + int(enemy.get("ataque") or 4)
    flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="pericia", ability="percepcao",
                                             proficient="percepcao" in pericias_proficientes(sheet), skill="percepcao")
    _dice, used, _modo = roll_d20(roller(seed + "|olho|" + str(enemy.get("id") or "")), adv, dis)
    total = used + flat
    head = f"👁️ Olho de Mestre (Percepção): {used} + {flat} = {total} vs CD {dc}"
    enemy["lido"] = True
    if total < dc:
        return [head + " — o adversário não se entrega."]
    enemy["lidoOk"] = True  # bestiário: leitura bem-sucedida estuda a criatura (etapa 3)
    return [head + " — " + _traits_text(enemy)]


def _traits_text(enemy: dict) -> str:
    """Resistências, fraquezas e o próximo golpe de um inimigo (Olho de Mestre, Diário do Relojoeiro)."""
    traits = []
    for key, label in (("resistencias", "resiste a"), ("vulnerabilidades", "vulnerável a"), ("imunidades", "imune a")):
        if enemy.get(key):
            traits.append(f"{label} {', '.join(enemy[key])}")
    nxt = f"próximo golpe: {enemy.get('tipoDano') or 'contundente'}, +{int(enemy.get('ataque') or 4)} para acertar"
    return f"{enemy.get('nome') or 'o adversário'}: " + "; ".join([*(traits or ["sem resistência nem fraqueza"]), nxt]) + "."


def _connect_clues(world: dict, sheet: dict) -> list[str]:
    from app.engine import npcs

    for actor in npcs.atores(world):
        clues = actor.get("pistas") or []
        found = [c for c in clues if c.get("revelada")]
        hidden = [c for c in clues if not c.get("revelada")]
        if len(found) >= 2 and hidden and usos.gastar(world, sheet, "fio:" + str(actor.get("id")), 1, "missao"):
            lines = [f"🧵 Fio da Meada: as pistas sobre {npcs._nome(actor)} se ligam."]
            npcs._liberar_pista(world, actor, hidden[0]["id"], lines)
            return lines
    return ["Ainda não há duas pistas da mesma pessoa para ligar."]


def usos_de_furia(nivel: int) -> int:
    """Usos de Fúria por descanso longo (SRD 5.2): 2 no 1, 3 no 3, 4 no 6, 5 no 12, 6 no 17."""
    return 2 + sum(1 for marca in (3, 6, 12, 17) if int(nivel or 1) >= marca)


def furias_restantes(world: dict, sheet: dict) -> int:
    return usos.restantes(world, sheet, "hab:furia", usos_de_furia(int(sheet.get("nivel") or 1)), "descanso_longo")


def _activate_rage(world: dict, sheet: dict) -> list[str]:
    usos.gastar(world, sheet, "hab:furia", usos_de_furia(int(sheet.get("nivel") or 1)), "descanso_longo")
    world["furiaAtiva"] = True
    resta = furias_restantes(world, sheet)
    return [f"🔥 Fúria ativada: resistência a dano físico e bônus no corpo a corpo. Usos restantes: {resta}."]


FURIA_ESGOTADA = "Fúria: os usos acabaram; voltam no descanso longo (o curto devolve 1)."


def _second_wind(world: dict, sheet: dict, seed: str) -> list[str]:
    world["retomarFolegoUsado"] = True
    rng = roller(seed + "|retomar")
    from app.engine.magias_m4 import cura_rolada

    nivel = int(sheet.get("nivel") or 1)
    healed, nota = cura_rolada(world, roll_die(rng, 10) + nivel, 10 + nivel)
    world["vida"] = min(int(world.get("vidaMax") or healed), int(world.get("vida") or 0) + healed)
    return [f"💨 Retomar Fôlego: recupera {healed} PV{nota}. Vida {world['vida']}/{world['vidaMax']}."]


# Habilidades cuja regra é um ataque ou uma técnica: rolam pelo caminho próprio.
ATTACK_ABILITIES = {"golpe_de_utensilio", "golpe_oculto", "artes_marciais"}


TECHNIQUE_ABILITIES = {"conjuracao", "selos", "selos_malditos", "magia_de_pacto"}


PASSIVE_ABILITIES = {
    "defesa_sem_armadura", "estilo_de_luta", "maestria_de_arma", "maestria",
    "especializacao", "recuperacao_arcana", "recuperacao", "rituais",
}


def _use_ability(ability: dict, world: dict, sheet: dict, intent: dict, action: str, folded: str, seed: str) -> tuple[list[str], str]:
    """Executa a habilidade pelas regras dela, sem teste de perícia.

    Devolve as linhas e o que vem depois: "" (só a habilidade), "ataque" ou "tecnica"."""
    name = ability["nome"]
    rest = re.sub(r"(?<!\w)" + re.escape(_fold(name)) + r"(?!\w)", " ", folded)
    wants_attack = "ataque" if afirma(ATTACK_WORDS, rest) else ""
    ability_id = ability["id"]

    if ability_id in ATTACK_ABILITIES:
        return [], "ataque"
    if ability_id in TECHNIQUE_ABILITIES:
        return [], "tecnica"
    if ability_id in PASSIVE_ABILITIES:
        return [f"✨ {name}: habilidade passiva, já vale sem ação nem teste."], wants_attack

    if ability_id == "presa_marcada":
        if turno.usado(world, "bonus"):
            return ["Presa Marcada: " + turno.recusa(world, "bonus")], wants_attack
        target = _pick_target(world, intent, folded)
        if target is None:
            return ["🎯 Presa Marcada (ação bônus): nenhuma presa à vista para marcar."], wants_attack
        turno.gastar(world, "bonus", "Presa Marcada")
        world["presaMarcada"] = _enemy_key(target)
        target_name = target.get("nome") or "Opositor"
        return [f"🎯 Presa Marcada (ação bônus, sem custo de PE): {target_name} está marcado · +1d6 de dano nos seus acertos contra ele."], wants_attack

    if ability_id == "furia" and sheet.get("classeId") == "furioso":
        if world.get("furiaAtiva"):
            return ["Fúria já está ativa."], wants_attack
        if furias_restantes(world, sheet) <= 0:
            return [FURIA_ESGOTADA], wants_attack
        if not turno.gastar(world, "bonus", "Fúria"):
            return ["Fúria: " + turno.recusa(world, "bonus")], wants_attack
        return _activate_rage(world, sheet), wants_attack

    if ability_id == "retomar_folego" and sheet.get("classeId") == "espadachim":
        if world.get("retomarFolegoUsado"):
            return ["Retomar Fôlego já foi usado; recupera no descanso."], wants_attack
        if not turno.gastar(world, "bonus", "Retomar Fôlego"):
            return ["Retomar Fôlego: " + turno.recusa(world, "bonus")], wants_attack
        return _second_wind(world, sheet, seed), wants_attack

    if ability.get("pendente"):
        return [f"✨ {name}: falta definir a escolha desta habilidade na ficha; sem efeito mecânico por enquanto."], wants_attack
    return [f"✨ {name}: habilidade usada, sem teste. O efeito é narrativo, sem bônus numérico nas regras."], wants_attack


def _maybe_move(character, world: dict, sheet: dict, intent: dict, folded: str, seed: str, mode: str, profile: str) -> list[str]:
    from app.engine.combat import ZONES, opportunity

    before = str(world.get("zona") or "corpo")
    target = str(intent.get("zona") or "")
    if target not in ZONES:
        if re.search(r"\b(longe|afasto|recuo|distancia)\b", folded):
            target = "longe"
        elif re.search(r"\b(perto|aproximo)\b", folded):
            target = "perto"
        elif re.search(r"\b(corpo a corpo|avan[cç]o|colo)\b", folded):
            target = "corpo"
        else:
            return []
    if target == before:
        return []
    stuck = cond.sem_movimento(world)
    if stuck:
        return [f"Você está {cond.nome(stuck).lower()}: não sai do lugar."]
    world["zona"] = target
    lines = [f"Zona: {before} → {target}.", *tatica.ao_mudar_de_zona(world)]
    from app.engine import magias_m4
    from app.engine.effects import tem_efeito

    disengage = ("desengaj" in folded or intent.get("intencao") == "desengajar" or habs.tem(sheet, "fuga")
                 or tem_efeito(world, "passo_livre") or magias_m4.passo_livre(world))
    # Retardar (maestria, Fase C9): inimigo Lento não acompanha quem sai do corpo a corpo.
    living = [e for e in _active_enemies(world) if not cond.tem(e, "lento")]
    if living and opportunity(before, target, disengage):
        lines.extend(_enemy_turn(character, world, sheet, seed + "|oportunidade", mode, profile, single_opportunity=True))
    return lines


def _maybe_crime(character, sheet: dict, world: dict, action: str, seed: str) -> list[str]:
    from app.engine.world import add_stars, notice_crime

    from app.echo import alvo_citado
    from app.engine.identidade import nome_unico
    from app.reputacao import consequencia_do_crime

    text = _fold(action)
    # Fase 2, item 24: o alvo é um NPC da cena (não um inimigo em combate). "Mato o lobo" na luta não é crime.
    alvo = alvo_citado(world, action)
    nomes = [str(i.get("nome")) for i in world.get("inimigos") or [] if isinstance(i, dict)]
    inimigos = {_fold(n) for nome in nomes for n in (nome, nome_unico(world, nome))}  # revelado, o alvo vem pelo nome único
    alvo_npc = alvo if alvo and _fold(alvo) not in inimigos else ""
    crime = _tipo_de_crime(text, bool(alvo_npc))
    if not crime:
        return []
    proficient = "furtividade" in pericias_proficientes(sheet)
    # Fase 1d: sem `skill`, a especialização em Furtividade (Sombra) ficava fora do teste de crime.
    flat, adv, disadv, _notes = _bonus_and_sides(
        character, sheet, world, kind="pericia", ability="agilidade", proficient=proficient, skill="furtividade"
    )
    rng = roller(seed + "|furtividade")
    _dice, used, _modo = roll_d20(rng, adv, disadv)
    stealth_total = used + flat
    witnesses = list(world.get("testemunhas") or [12])
    noticed = notice_crime(seed, stealth_total, witnesses)
    stars = add_stars(world, crime, noticed)
    world["ultimoCrime"] = {"crime": crime, "furtividade": stealth_total, "visto": noticed, "estrelas": stars}
    prof = proficiency_bonus(sheet)
    soma = soma_do_teste(used, modifier(character.attributes.get("agilidade", 10)), prof if proficient else 0,
                         prof if "furtividade" in set(sheet.get("especializacao") or []) else 0, flat)
    consequencia = consequencia_do_crime(world, crime, alvo_npc, noticed)
    if noticed:
        return [f"👁️ Furtividade no crime: {soma} = {stealth_total} — visto (procurado {stars}★).", *consequencia]
    return [f"👁️ Furtividade no crime: {soma} = {stealth_total} — sem testemunhas (pista deixada).", *consequencia]


_CRIME_EXPLICITO = (
    ("homicidio", r"\bassassin(?:ar|ei)\b|\bcometo (?:um )?homicidio\b|\bassassino (?:o|a)\s+\w+"),
    ("roubo", r"\bassalt(?:o|ar|ei)\b|\broubo armado\b"),
    ("furto", r"\b(?:faco|cometo|tento) (?:o |um )?furto\b|\bfurt(?:o|ar|ei)\s+(?:a|o|um|uma|as|os|sua|seu)\b|"
              r"\bpungo\b|\broubo a (?:carteira|bolsa)\b|\bsurrupi(?:o|ar|ei)\b|\bafano\b|\bbato a carteira\b"),
)
_CRIME_CONTRA_NPC = (
    ("homicidio", r"\b(?:mato|matar|degolo|degolar|estrangulo|envenen(?:o|ar|ei))\b"),
    ("roubo", r"\b(?:roubo|roubar|tomo a forca|arranco (?:a|o) \w+ d[ae])\b"),
    ("agressao", r"\b(?:soco|esmurro|agrido|agredir|espanco|espancar|chuto|esbofeteio|bato n[oa])\b"),
    ("vandalismo", r"\b(?:incendeio|quebro a (?:barraca|banca|vitrine)|depredo)\b"),
)

# Cartão 432 (QA): a faixa "⚖️ … viu o roubo / o assassinato foi visto" saía de frases em que o herói só CITA o crime
# ("pergunto a Bento quem tentou roubar o cofre", "não vou matar Tico", "investigo o furto a casa", "me escondo no
# mato"). O crime é um ato do jogador, então só vale: fora de pergunta, sem negação logo antes do verbo,
# com o infinitivo preso a um "vou / tento / decido" do próprio herói, e sem artigo antes da palavra que também é
# substantivo ("o roubo", "no mato").
_ORACAO = re.compile(r",|;|:|\s+(?:e|mas|porem|entao|enquanto|depois|antes)\s+")
_AUXILIAR = re.compile(r"\b(?:vou|vamos|tento|tentamos|decido|resolvo|quero|preciso|comeco a|passo a|parto para)"
                       r"(?:\s+(?:tentar|logo|entao|mesmo|de vez|tambem))*\s*$")
_TAMBEM_SUBSTANTIVO = {"furto", "roubo", "soco", "assalto", "assassino", "mato", "chuto"}
_ARTIGO = re.compile(r"(?:^|\b(?:investigo|sobre|conto|vejo|viu|vi|foi|houve|teve|com|de|em|que)\s+)\s*"
                     r"(?:o|a|um|uma)\s+$|\b(?:do|da|no|na|pelo|pela|ao|num|numa|dum|duma|esse|este|aquele|desse|"
                     r"deste|daquele|nesse|neste|naquele|seu|sua|meu|minha)\s+$")


def _ato_do_jogador(oracao: str, inicio: int, palavra: str) -> bool:
    """O trecho achado em ``oracao[inicio:]`` é o herói agindo agora, não falando do crime (cartão 432)."""
    antes = oracao[:inicio]
    if _NEGADO_ANTES.search(antes):  # cartão 406: "não vou matar", "nunca roubo" (a mesma leitura de afirma)
        return False
    if re.fullmatch(r"\w+(?:ar|er|ir)", palavra):  # infinitivo: só quando o próprio herói vai fazer
        return bool(_AUXILIAR.search(antes))
    if palavra in _TAMBEM_SUBSTANTIVO and _ARTIGO.search(antes):
        return False
    return True


def _tipo_de_crime(texto: str, contra_npc: bool) -> str:
    """Crime declarado: palavra explícita (furto, assalto, homicídio) ou ato violento contra um NPC da cena.

    Cartão 432: só o ato do próprio herói conta; a pergunta, a negação e o crime citado não viram crime."""
    padroes = [*_CRIME_EXPLICITO, *(_CRIME_CONTRA_NPC if contra_npc else ())]
    for frase in re.split(r"(?<=[.!?\n])", texto):
        if frase.strip().endswith("?"):
            continue
        for oracao in _ORACAO.split(frase):
            for crime, padrao in padroes:
                for achado in re.finditer(padrao, oracao):
                    if _ato_do_jogador(oracao, achado.start(), achado.group(0).split()[0]):
                        return crime
    return ""


def opcoes_de_repeticao(world: dict, sheet: dict) -> list[dict]:
    """2 a 3 caminhos concretos da cena depois de repetir uma ação que falhou: quem está ali, o que
    há no lugar, uma pista já achada. Viram botões de sugestão; o jogador pode escrever outra coisa."""
    from app.engine.apresentacao import apresentado
    from app.engine.objetos import cena_atual, mesmo_local, npcs_presentes, objetos

    opcoes: list[dict] = []
    npcs = [nome for nome in npcs_presentes(world) if apresentado(world, nome)]  # só quem o jogador já leu na narração
    if npcs:
        opcoes.append({"id": "ajuda", "rotulo": f"Pedir ajuda a {npcs[0]}",
                       "texto": f"Peço ajuda a {npcs[0]} com isso."})
    cena = cena_atual(world)
    no_lugar = [o for o in objetos(world)
                if not o.get("portador") and o.get("nome") and (not o.get("local") or mesmo_local(o.get("local"), cena))]
    carregado = [o for o in objetos(world) if o.get("portador") == "protagonista" and o.get("nome")]
    if no_lugar:
        nome = str(no_lugar[0]["nome"])
        opcoes.append({"id": "objeto", "rotulo": f"Examinar {nome}", "texto": f"Examino {nome} de perto."})
    elif carregado:
        nome = str(carregado[0]["nome"])
        opcoes.append({"id": "objeto", "rotulo": f"Usar {nome}", "texto": f"Uso {nome} para tentar de outro jeito."})
    pistas = [str(p) for p in world.get("pistas") or [] if p]
    if pistas:
        pista = pistas[-1]
        curta = pista if len(pista) <= 60 else pista[:57].rstrip() + "…"
        opcoes.append({"id": "pista", "rotulo": "Seguir a última pista", "texto": f"Sigo a pista: {curta}"})
    if len(opcoes) < 3:
        # Texto natural e curto: sem o nome da técnica, da perícia ou outro rótulo interno da rolagem.
        opcoes.append({"id": "outro", "rotulo": "Tentar de outro jeito",
                       "texto": "Tento de outro jeito: "})
    if len(opcoes) < 3:
        opcoes.append({"id": "observar", "rotulo": "Observar melhor",
                       "texto": "Observo o lugar com atenção, procurando outro caminho."})
    return opcoes[:3]


def ideias_da_cena(world: dict | None) -> list[dict]:
    """Até 3 ideias para o jogador parado, tiradas da própria cena (auditoria de UX de 23/12, A13).

    As mesmas fontes de `opcoes_de_repeticao`: quem está ali e a narração já apresentou, o objeto que está no lugar e a
    última pista achada. Sem contexto, a lista fica vazia: nada de "Observar a cena / Andar sem ser visto" repetido no
    salão, no navio e no mercado. Nenhum estado novo: só lê o mundo que o motor já guarda."""
    from app.engine.apresentacao import apresentado
    from app.engine.objetos import cena_atual, mesmo_local, npcs_presentes, objetos

    if not isinstance(world, dict):
        return []
    ideias: list[dict] = []
    for nome in [n for n in npcs_presentes(world) if apresentado(world, n)][:2]:
        ideias.append({"id": "falar", "rotulo": f"Falar com {nome}", "nota": "conversa · o Mestre decide se há teste",
                       "texto": f"Falo com {nome}."})
    cena = cena_atual(world)
    no_lugar = [o for o in objetos(world)
                if not o.get("portador") and o.get("nome") and (not o.get("local") or mesmo_local(o.get("local"), cena))]
    if no_lugar:
        nome = str(no_lugar[0]["nome"])
        ideias.append({"id": "examinar", "rotulo": f"Examinar {nome}", "nota": "o Mestre decide se há teste",
                       "texto": f"Examino {nome} de perto."})
    pistas = [str(p) for p in world.get("pistas") or [] if p]
    if pistas:
        curta = pistas[-1] if len(pistas[-1]) <= 60 else pistas[-1][:57].rstrip() + "…"
        ideias.append({"id": "pista", "rotulo": "Seguir a última pista", "nota": "o que você já achou",
                       "texto": f"Sigo a pista: {curta}"})
    return ideias[:3]


def alternativas_para_repeticao(world: dict, sheet: dict) -> list[str]:
    """A mesma lista de opcoes_de_repeticao em uma linha (a mensagem nunca é um beco)."""
    rotulos = [o["rotulo"][0].lower() + o["rotulo"][1:] for o in opcoes_de_repeticao(world, sheet)]
    return ["Tente algo diferente: " + "; ".join(rotulos) + "."]


# Palavras que não mudam a ação: "de novo", "outra vez", "eu", artigos... ("Procuro pistas no chão." ==
# "procuro pistas no chão de novo").
_SEM_PESO = frozenset(
    "de novo novamente outra vez mais uma vez eu entao e ai ja so agora tento tentar mesmo a o as os um uma"
    " no na nos nas do da dos das".split()
)


def normalizar_acao(texto: str) -> list[str]:
    """Palavras que contam numa ação: minúsculas, sem acento, sem pontuação e sem enchimento."""
    palavras = re.findall(r"[a-z0-9]+", _fold(texto or ""))
    return [p for p in palavras if p not in _SEM_PESO]


def mesma_acao(anterior: str, atual: str) -> bool:
    """Mesma ação ou quase igual: mesmas palavras que contam (ordem livre), uma palavra a mais numa ação
    de 4+ palavras, ou as mesmas palavras com erro de digitação. Trocar o alvo ("farol" -> "navio") não conta."""
    from difflib import SequenceMatcher

    a, b = normalizar_acao(anterior), normalizar_acao(atual)
    if not a or not b:
        return False
    if a == b or set(a) == set(b):
        return True
    menor, maior = sorted((set(a), set(b)), key=len)
    if len(maior) >= 4 and menor <= maior and len(maior - menor) <= 1:
        return True  # uma palavra a mais ("procuro pistas no chão com cuidado" ainda é procurar pistas)
    # Erro de digitação ("procuro pitsas"): mesmas palavras na mesma ordem, cada uma quase igual.
    return len(a) == len(b) and all(SequenceMatcher(None, x, y).ratio() >= 0.8 for x, y in zip(a, b))


# Ações de seguir adiante ou de esperar mudam a cena mesmo repetidas ("sigo pela trilha", "espero").
_AVANCA = re.compile(r"\b(sigo|siga|seguir|continuo|continuar|avanco|avancar|prossigo|ando|caminho|vou|"
                     r"espero|aguardo|descanso|durmo)\b")


# Cartão 355: na mesa, de que herói e rodada é a última ação (app/engine/resolve.resolve_action a marca).
ESCOPO_DA_ULTIMA = "ultimaAcaoEscopo"


def acao_repetida(world: dict, action: str) -> bool:
    """Repetição fora de combate que não muda nada (v99): o mesmo texto, ou quase, de uma ação que
    **falhou** ou que **não pediu teste**. Sucesso de teste repetido segue normal (procurar de novo,
    atacar de novo). A 0 PV e em combate nunca: lá a ação sempre vale (teste contra a morte, rodada)."""
    if not action or int(world.get("vida") or 0) <= 0 or _in_combat(world):
        return False
    if _AVANCA.search(_fold(action)):
        return False
    from app.engine.fuga import quer_agir

    if quer_agir(world, _fold(action), False):
        return False  # na cena de fuga, tentar o trecho de novo é outro teste
    from app.engine.testes import escopo_da_tentativa

    if world.get("heroiChave") and world.get(ESCOPO_DA_ULTIMA) != escopo_da_tentativa(world):
        return False  # cartão 355: na mesa, a ação da rodada seguinte é nova (rola de novo), mesmo com o mesmo texto
    last = str(world.get("ultimaAcao") or "")
    if not last or not mesma_acao(last, action):
        return False
    if world.get("ultimaSemTeste") and world.get("ultimaSemTeste") == last:
        return True  # ação sem teste (só narrada) repetida: nada novo a narrar
    roll = world.get("ultimaRolagem")
    return isinstance(roll, dict) and roll.get("resultado") == "falha"


def _repeat_failure(world: dict, action: str) -> bool:
    return acao_repetida(world, action)
