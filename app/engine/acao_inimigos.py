"""O lado dos inimigos: turno do inimigo, iniciativa, aliados, sombra, fuga e as reações ao acerto e ao erro.

Saíram do ``app/engine/resolve.py`` na Fase 3 do plano de melhoria. O ``resolve.py`` continua exportando os mesmos nomes.
"""

from __future__ import annotations

import json
from typing import Any

from app.frases import plural
from app.engine.math import (
    attack_bonus_cap,
    clamp,
    modifier,
)
from app.engine import acao_especial
from app.engine import antimagia
from app.engine import magias_m3
from app.engine import magias_m4
from app.engine import magias_srd
from app.engine.combat import DANO_NOMES
from app.engine import condicoes as cond
from app.engine.rng import anotar, roll_d20, roll_die, roller
from app.engine.acao_comum import _active_enemies, _active_enemy, _bonus_and_sides, _enemy_key, _fold, _sync_pe
from app.engine.acao_vida import _apply_damage, _character_resistances, _conferir_concentracao, teto_do_golpe
from app.engine.tipos import pe_atual



def _dano_mod(criatura: dict) -> int:
    """Modificador de dano da criatura; +2 só quando o roteiro não diz. Fase 2, item 14: o `or 2` trocava um 0
    declarado (o Boneco da Prova no nível 1, três feras do bestiário) por +2."""
    valor = criatura.get("danoMod")
    return 2 if valor is None or valor == "" else int(valor)

def _conta_do_golpe(enemy: dict, bruto: int, antes_do_teto: int, final: int, tipo: str, cortou: bool) -> dict:
    """A conta do golpe para a mesa de dados. Quando o teto da mesa (o Krampus) corta, a nota diz que foi o teto e
    quanto o golpe valia antes dele: sem isso, a mesa punha o corte na conta da resistência e mostrava o total cru
    como se fosse o golpe (reteste do Bambu, 24/12: "o Correntado bateu 10 e 17")."""
    conta = {"mod": _dano_mod(enemy), "bruto": int(bruto), "final": int(final), "tipo": tipo}
    if cortou:
        conta.update(teto=True, antesDoTeto=int(antes_do_teto))
    return conta


def _weak_enemies(world: dict) -> list[dict]:
    return [e for e in _active_enemies(world) if int(e.get("vida") or 0) * 4 <= int(e.get("vidaMax") or e.get("vida") or 1)]


def _npc_resists(rng, dc: int, bonus: int = 2) -> tuple[bool, str]:
    """Teste de um NPC contra a CD da técnica (NPC sem ficha: +2)."""
    _dice, used, _modo = roll_d20(rng, False, False)
    total = used + bonus
    return total >= dc, f"{used} + {bonus} = {total} vs CD {dc}"


def _utility_effect(world: dict, sheet: dict, efeito: dict, intent: dict, action: str, rng, dc: int) -> list[str]:
    """Efeitos das técnicas de utilidade (magias da Etapa 2). Tudo vira fato travado para o narrador."""
    lines: list[str] = []
    if efeito.get("zona"):
        from app.engine.combat import ZONES

        before = str(world.get("zona") or "corpo")
        target = str(intent.get("zona") or "")
        if target not in ZONES or target == before:
            target = "longe" if before == "corpo" else "corpo"
        world["zona"] = target
        lines.append(f"Zona: {before} → {target}, sem ataque de oportunidade.")
    if efeito.get("condicaoPropria"):
        rounds = int(efeito.get("rodadas") or 1)
        cond.aplicar(world, efeito["condicaoPropria"], rounds)
        lines.append(f"Você fica {cond.nome(efeito['condicaoPropria']).lower()} ({plural(rounds, 'rodada', 'rodadas')}).")
    if efeito.get("ilusao"):
        resisted, roll_txt = _npc_resists(rng, dc)
        world["ilusaoCriada"] = not resisted
        lines.append(f"Quem vê testa Percepção: {roll_txt} — " + ("não acredita." if resisted else "acredita na imagem."))
    if efeito.get("ordem"):
        resisted, roll_txt = _npc_resists(rng, dc)
        world["ordemAceita"] = not resisted
        lines.append(f"O alvo resiste com Essência: {roll_txt} — " + ("resiste." if resisted else "obedece (nada que o fira)."))
    if efeito.get("eco"):
        world["perguntasAoEco"] = 3
        lines.append("Três perguntas. O morto só conta o que viu em vida.")
    if efeito.get("adivinhacao"):
        _dice, used, _modo = roll_d20(rng, False, False)
        clara = used >= 8
        world["leituraDoAmanha"] = "clara" if clara else "vaga"
        lines.append(f"Leitura: {used} — a resposta vem {'clara e verdadeira' if clara else 'vaga, em imagens'}.")
    if efeito.get("forma"):
        world["peleEmprestada"] = int(efeito.get("rodadas") or 10)
        lines.append("Sem técnicas enquanto durar; vantagem em Percepção pelos sentidos do animal.")
    if efeito.get("lacre"):
        weak = _weak_enemies(world)
        if weak:
            from app.engine.combat import enemy_save_bonus

            enemy = weak[0]
            bonus = enemy_save_bonus(enemy, str(efeito.get("salvar") or "essencia"))
            _dice, used, _modo = roll_d20(rng, antimagia.resiste_tecnica(enemy), False)
            if used + bonus >= dc:
                lines.append(f"{enemy.get('nome') or 'O alvo'} resiste ao lacre: {used} + {bonus} = {used + bonus} vs CD {dc}.")
            else:
                enemy["vida"] = 0
                enemy["selado"] = True
                lines.append(f"{enemy.get('nome') or 'O alvo'} é selado: {used} + {bonus} = {used + bonus} vs CD {dc}. Fora da luta.")
        else:
            world["lacreFeito"] = True
            lines.append("A porta ou o objeto fica selado.")
    return lines


def _enemy_turn(character, world: dict, sheet: dict, seed: str, mode: str, profile: str, *, single_opportunity: bool = False,
                apenas: set[str] | None = None) -> list[str]:
    from app.engine.combat import apply_resistance
    from app.engine.sheet import armor_class

    if int(world.get("vida") or 0) <= 0:
        return []
    # Duelo entre jogadores: o oponente age no próprio turno; só a reação (oportunidade) é automática.
    if world.get("pvp") and not single_opportunity:
        return []
    living = _active_enemies(world)
    if not living:
        return []
    if single_opportunity:
        # Reação: no máximo 1 ataque de oportunidade por rodada.
        if world.get("oportunidadeUsada"):
            return []
        living = [e for e in living if not cond.tem(e, "lento")]
        if not living:
            return []
        world["oportunidadeUsada"] = True
        targets = living[:1]
    else:
        # Cada inimigo age no máximo 1 vez por rodada (reações à parte).
        acted = [str(item) for item in (world.get("inimigosAgiram") or [])]
        slots = [
            (f"{pos}:{_enemy_key(item)}", item)
            for pos, item in enumerate(world.get("inimigos") or [])
            if _active_enemy(item)
        ][:3]
        if apenas is not None:
            # Só quem ganhou a iniciativa do herói (age antes dele na primeira rodada).
            slots = [(slot, item) for slot, item in slots if _enemy_key(item) in apenas]
        targets = [item for slot, item in slots if slot not in acted]
        world["inimigosAgiram"] = [*acted, *(slot for slot, _item in slots if slot not in acted)]
    player_ac = armor_class(character.attributes, sheet, world)
    disadv = bool(world.get("defesa"))
    lines: list[str] = [] if single_opportunity else _allies_act(world, seed + "|aliados")
    # SRD 5.2.1, Etapa 3: quem tem a ação especial pronta a usa no lugar do ataque (app/engine/acao_especial.py).
    targets, especiais = acao_especial.separar(character, world, sheet, targets, seed, mode, profile,
                                               oportunidade=single_opportunity)
    lines.extend(especiais)
    for index, enemy in enumerate(targets):
        if int(world.get("vida") or 0) <= 0:
            break
        name = enemy.get("nome") or "Opositor"
        taunter = (enemy.get("condicaoFonte") or {}).get("provocado") if cond.tem(enemy, "provocado") else ""
        if taunter and taunter != str(world.get("heroiChave") or "heroi") and not single_opportunity:
            lines.append(f"📣 {name} está provocado por outro herói e ignora você.")
            continue
        # Trégua (SRD 5.2.1, Etapa 4, Lote M2): quem falha a salvaguarda perde o golpe, como quem perde a ação.
        parado = (cond.consumir_acao(enemy) and f"⏸️ {name} perde a ação.") or magias_srd.tregua(world, enemy, f"{seed}|tregua|{index}")
        # Lote M4: quem está Fascinado não age e o Passo Piscante some com você nesta rodada.
        parado = parado or magias_m4.golpe_impedido(world, enemy, f"{seed}|m4")
        if parado:
            lines.append(parado)
            continue
        if cond.nao_ataca(enemy, str(world.get("heroiChave") or "heroi")):
            lines.append(f"💗 {name} está enfeitiçado e não ataca você.")
            continue
        head = f"⚡ Ataque de oportunidade — {name}" if single_opportunity else f"🛡️ {name} ataca"
        # Só para a mesa de dados: quem rola este ataque (não muda nenhum número).
        anotar(f"{seed}|{index}", nome=str(name))
        rng = roller(f"{seed}|{index}")
        hidden = bool((world.get("furtivo") or {}).get("escondido")) and not world.get("pvp")
        ambush = bool(enemy.pop("emboscada", False))
        dmg_type = str(enemy.get("tipoDano") or "contundente")
        own_adv, own_dis, own_notes = cond.lados_proprios(enemy, "ataque")
        vs_adv, vs_dis, vs_notes = cond.lados_contra(world, dano=dmg_type, corpo=str(world.get("zona") or "corpo") == "corpo",
                                                     atacante=enemy, chave_defensor=str(world.get("heroiChave") or "heroi"))
        read_ahead = bool(world.pop("ambicaoVer", False))
        _dice, used, _modo = roll_d20(rng, ambush or own_adv or vs_adv, disadv or hidden or own_dis or vs_dis or read_ahead)
        if read_ahead:
            head += " (Ambição de Ver: desvantagem)"
        agouro, agouro_notas = magias_srd.penalidade(enemy, f"{seed}|agouro|{index}")  # Peso no Ombro (Lote M2)
        atk = int(enemy.get("ataque") or 4) - agouro
        total = used + atk
        from app.engine.effects import tem_efeito

        # Item que tira o crítico (SRD 5.2.1, Etapa 1): o 20 natural acerta, mas não dobra os dados.
        crit = used == 20 and not tem_efeito(world, "sem_critico") and not enemy.get("semCritico")
        hit = used == 20 or (used != 1 and total >= player_ac)
        if hidden:
            head += " (você escondido: desvantagem)"
        if ambush:
            head += " (emboscada: vantagem)"
        cond_notes = [*own_notes, *agouro_notas, *(note.replace("alvo ", "você ") for note in vs_notes)]
        if cond_notes:
            head += f" ({', '.join(cond_notes)})"
        world["ultimoAtacante"] = str(name)
        reaction_lines: list[str] = []
        evitou: dict = {}
        if hit and used != 20:
            reaction_lines, hit = _react_on_hit(world, sheet, total, player_ac, evitou)
        if hit:
            from app.engine import sombras

            guarda = sombras.guarda_absorve(world) or magias_m3.copia_absorve(world, f"{seed}|copia|{index}")
            if guarda:
                lines.append(f"{head}: {used} + {atk} = {total} vs defesa {player_ac} — acertaria, mas {guarda} entra na frente e absorve o golpe.")
                lines.extend(_enemy_escape(enemy, f"{seed}|sair|{index}"))
                continue
        # Só para a mesa de dados: a conta do ataque como o motor a fechou (não muda nenhum número).
        anotar(f"{seed}|{index}", ataque=_nota_do_ataque(used, atk, total, player_ac, crit, hit, evitou))
        if not hit:
            # Com reação: o ataque acertaria a CA, e a reação o desfaz (linha seguinte).
            fim = "acertaria, mas a sua reação responde." if reaction_lines else "errou."
            lines.append(f"{head}: {used} + {atk} = {total} vs defesa {player_ac} — {fim}")
            lines.extend(reaction_lines)
            if not reaction_lines:
                lines.extend(_react_on_miss(character, world, sheet, enemy, f"{seed}|reacao|{index}"))
            lines.extend(_enemy_escape(enemy, f"{seed}|sair|{index}"))
            continue
        sides = int(enemy.get("dado") or 6)
        # Chefe de rank alto rola mais de um dado (qtdDados, do roteiro); o crítico dobra os dados (SRD 5.2).
        qtd = max(1, min(4, int(enemy.get("qtdDados") or 1)))
        rolls = [roll_die(rng, sides) for _ in range(qtd * (2 if crit else 1))]
        raw = max(1, sum(rolls) + _dano_mod(enemy) - magias_m3.dano_menos(enemy, f"{seed}|encolhido|{index}"))
        damage = apply_resistance(raw, dmg_type, _character_resistances(sheet, world))
        resistido = damage
        damage, halve_lines = _react_halve(world, sheet, damage, enemy)
        antes_do_teto = damage
        damage, cortou = teto_do_golpe(world, damage)  # anti-one-shot da mesa que o declara (o Krampus)
        # A mesa mostra a conta inteira do dano: dados + modificador = total (e a resistência e o teto, se houver).
        anotar(f"{seed}|{index}", nome=str(name), dano=_conta_do_golpe(enemy, raw, antes_do_teto, damage, dmg_type, cortou))
        vida_antes = int(world.get("vida") or 0)
        temp_antes = int(world.get("vidaTemp") or 0)
        _apply_damage(world, damage, mode=mode, profile=profile, crit=crit, sheet=sheet)
        absorvido = temp_antes - int(world.get("vidaTemp") or 0)
        # Só para a mesa: PV do herói antes e depois deste golpe, como o motor deixou.
        anotar(f"{seed}|{index}", pv={"antes": vida_antes, "depois": int(world.get("vida") or 0), "absorvido": absorvido})
        if damage > 0:
            enemy["feriuHeroi"] = True
        tag = "crítico" if crit else "acerto"
        # Bug 7 do playtest de 15/12: o dano que os PV temporários seguraram aparece na linha.
        segurou = f" ({absorvido} nos PV temporários, restam {world.get('vidaTemp') or 0})" if absorvido else ""
        # Fase 1d (Fúria): a resistência aparece na conta, "27 → 13 (resistência)".
        resistiu = f"{raw} → " if resistido < raw or cortou else ""
        motivo = (" (resistência)" if resistido < raw else "") + (" (teto do golpe)" if cortou else "")
        lines.append(f"{head}: {used} + {atk} = {total} vs defesa {player_ac} — {tag} · {resistiu}{damage} {dmg_type}{motivo}{segurou}. "
                     f"Vida {world.get('vida')}/{world.get('vidaMax')}.")
        lines.extend(halve_lines)
        if world.pop("teimosiaAgora", False):
            lines.append("🪨 Teimosia do Vivo: você fica de pé com 1 PV.")
        lines.extend(_react_revide(character, world, sheet, enemy, damage, f"{seed}|revide|{index}"))
        lines.extend(_conferir_concentracao(character, world, sheet, f"{seed}|concentracao|{index}"))
        lines.extend(_enemy_escape(enemy, f"{seed}|sair|{index}"))
    return lines


def _iniciativa_suportada(world: dict) -> bool:
    # Duelo e campanha em grupo têm ordem própria (app/engine/duel.py e app/grupo.py).
    return not world.get("pvp") and not world.get("heroiChave")


def _veredito_iniciativa(ordem: list[dict], abriu: bool) -> str:
    """Quem começa, em palavras, com a regra do empate quando ela decidiu."""
    primeiro = ordem[0]
    if primeiro["heroi"]:
        empatados = [item["nome"] for item in ordem[1:] if item["valor"] == primeiro["valor"]]
        quem = "você começa" if not empatados else (
            f"empate em {primeiro['valor']} com {', '.join(empatados)}: no empate, você começa")
    else:
        # Na ordem, o herói fica à frente de qualquer empatado: aqui o inimigo tirou mais.
        quem = f"{primeiro['nome']} começa"
    if abriu:
        return f"Você abriu a luta e agiu primeiro. Da próxima rodada em diante, {quem}."
    return quem[0].upper() + quem[1:] + "."


EXPLICA_INICIATIVA = (
    "Iniciativa decide quem age primeiro na luta: cada lado rola um d20 e soma a Agilidade. "
    "Maior total começa; no empate, você começa."
)


def _rolar_iniciativa(character, world: dict, seed: str, abriu: bool = False) -> list[str]:
    """Rola d20 + Agilidade do herói e d20 + iniciativa de cada inimigo ativo e grava a ordem.

    5.2: quem é surpreendido (herói escondido ao começar a luta) rola com Desvantagem. Empate: o herói antes.
    `abriu`: o herói começou a luta nesta ação (já golpeou); a ordem vale da próxima rodada."""
    from app.engine.math import bonus_de_iniciativa

    from app.engine.effects import bonus_iniciativa

    hero_mod = bonus_de_iniciativa(character.attributes) + bonus_iniciativa(world)[0]
    hero_rng = roller(seed + "|iniciativa|heroi")
    _d, hero_d20, _m = roll_d20(hero_rng, False, False)
    nome_heroi = str(getattr(character, "name", "") or "Você")
    ordem: list[dict[str, Any]] = [{"chave": "heroi", "nome": nome_heroi, "heroi": True, "d20": hero_d20, "mod": hero_mod, "valor": hero_d20 + hero_mod}]
    surpresos = bool((world.get("furtivo") or {}).get("escondido"))
    for index, enemy in enumerate(_active_enemies(world)):
        nome = str(enemy.get("nome") or "Opositor")
        mod = int(enemy.get("iniciativa") or 0)
        anotar(f"{seed}|iniciativa|{index}", nome=nome, mod=mod)
        _d, d20, _m = roll_d20(roller(f"{seed}|iniciativa|{index}"), False, surpresos)
        anotar(f"{seed}|iniciativa|{index}", total=d20 + mod)
        ordem.append({"chave": _enemy_key(enemy), "nome": nome, "heroi": False, "d20": d20, "mod": mod, "valor": d20 + mod})
    # Ordem estável: maior total primeiro; empate fica com o herói (e entre inimigos, a ordem de entrada).
    ordem.sort(key=lambda item: (-item["valor"], 0 if item["heroi"] else 1))
    world["iniciativa"] = {"ativa": True, "ordem": ordem, "vez": "heroi", "rodada": 1}
    veredito = _veredito_iniciativa(ordem, abriu)
    # A mesa mostra o veredito depois dos dados da iniciativa (app/engine/dados.py).
    anotar(seed + "|iniciativa|heroi", veredito=veredito, abriu=abriu, explicacao=EXPLICA_INICIATIVA,
           mod=hero_mod, total=hero_d20 + hero_mod, atributo="Agilidade")
    partes = [f"{'Você' if item['heroi'] else item['nome']} {item['valor']} (d20 {item['d20']} {'+' if item['mod'] >= 0 else '−'} {abs(item['mod'])})"
              for item in ordem]
    return ["🎲 Iniciativa rolada: " + ", ".join(partes) + ". " + veredito + (" (Inimigos surpresos: Desvantagem.)" if surpresos else "")]


def _iniciativa_antes_da_acao(character, world: dict, seed: str, mode: str, profile: str, *,
                              action: str = "", intent: dict | None = None) -> tuple[dict, list[str]]:
    if not _iniciativa_suportada(world) or not _active_enemies(world) or (world.get("iniciativa") or {}).get("ativa"):
        return world, []
    if int(world.get("vida") or 0) <= 0:
        return world, []
    from app.engine.combate_vivo import quer_negociar

    if action and quer_negociar(intent or {}, _fold(action)):
        # Ninguém atacou ainda e o herói abre com um acordo: não é combate (Fase 0, item 7). Se a
        # negociação falhar, o inimigo usa a vez dele e a iniciativa rola depois da ação.
        return world, []
    world = json.loads(json.dumps(world))
    sheet = json.loads(json.dumps(character.sheet or {}))
    lines = [linha.replace("🎲 Iniciativa rolada", "🎲 Iniciativa") for linha in _rolar_iniciativa(character, world, seed)]
    ordem = world["iniciativa"]["ordem"]
    pos_heroi = next(i for i, item in enumerate(ordem) if item["heroi"])
    antes = {item["chave"] for item in ordem[:pos_heroi]}
    if antes:
        world["inimigosAgiram"] = []
        world["iniciativa"]["vez"] = ordem[0]["chave"]
        lines.append("⏩ Quem ganhou a iniciativa age antes de você.")
        lines.extend(_enemy_turn(character, world, sheet, seed + "|iniciativa|inimigos", mode, profile, apenas=antes))
        world["agiramAntesDoHeroi"] = list(world.get("inimigosAgiram") or [])
        world["iniciativa"]["vez"] = "heroi"
    return world, lines


def _iniciativa_depois_da_acao(character, world: dict, seed: str) -> list[str]:
    if not _iniciativa_suportada(world):
        return []
    ativos = _active_enemies(world)
    estado = world.get("iniciativa") or {}
    if not ativos or int(world.get("vida") or 0) <= 0 and world.get("morto"):
        if estado.get("ativa"):
            world["iniciativa"] = {**estado, "ativa": False}
        return []
    if not estado.get("ativa"):
        linhas = _rolar_iniciativa(character, world, seed, abriu=True)
        world["iniciativa"]["rodada"] = 2  # a rodada em que a luta começou já foi do herói
        return linhas
    # Combate seguindo: próxima rodada, a vez volta para o herói (o motor espera a ação dele).
    # Inimigo que entrou no meio da luta rola e entra na ordem.
    conhecidos = {item["chave"] for item in estado.get("ordem") or []}
    novos = [e for e in ativos if _enemy_key(e) not in conhecidos]
    ordem = list(estado.get("ordem") or [])
    for index, enemy in enumerate(novos):
        nome = str(enemy.get("nome") or "Opositor")
        mod = int(enemy.get("iniciativa") or 0)
        anotar(f"{seed}|iniciativa|novo|{index}", nome=nome, mod=mod)
        _d, d20, _m = roll_d20(roller(f"{seed}|iniciativa|novo|{index}"), False, False)
        anotar(f"{seed}|iniciativa|novo|{index}", total=d20 + mod)
        ordem.append({"chave": _enemy_key(enemy), "nome": nome, "heroi": False, "d20": d20, "mod": mod, "valor": d20 + mod})
    vivos = {_enemy_key(e) for e in ativos}
    ordem = [item for item in ordem if item["heroi"] or item["chave"] in vivos]
    ordem.sort(key=lambda item: (-item["valor"], 0 if item["heroi"] else 1))
    world["iniciativa"] = {**estado, "ordem": ordem, "vez": "heroi", "rodada": int(estado.get("rodada") or 1) + 1}
    return []


def _allies_act(world: dict, seed: str) -> list[str]:
    """Aliados agem antes dos inimigos. Ecos atacam o primeiro inimigo ativo; as sombras do Pastor
    escolhem o alvo (app/engine/sombras.py), têm crítico e uma delas pode ficar de guarda."""
    from app.engine import sombras

    lines = []
    world.pop("guardaUsada", None)
    lider_usado = False
    for index, ally in enumerate(world.get("aliados") or []):
        living = _active_enemies(world)
        if not living:
            break
        if ally.get("sombra"):
            if ally.get("nome") == world.get("guardaSombra"):
                continue
            lider = not ally.get("menor") and not lider_usado
            lider_usado = lider_usado or lider
            lines.extend(_sombra_ataca(world, ally, sombras.escolher_alvo(world, living), lider, f"{seed}|{index}"))
            continue
        # A Matilha Chamada (Lote M4) ataca até ``alvos`` inimigos; os outros aliados, o primeiro.
        for vez, target in enumerate(living[: max(1, int(ally.get("alvos") or 1))]):
            sufixo = f"|{vez}" if vez else ""
            lines.append(_aliado_ataca(ally, target, f"{seed}|{index}{sufixo}"))
    return lines


def _aliado_ataca(ally: dict, target: dict, seed: str) -> str:
    """Um golpe de um aliado comum (Eco, Arma do Lume, Servo de Osso, Matilha) num inimigo. Devolve a linha."""
    from app.engine.combat import apply_resistance

    anotar(seed, nome=str(ally.get("nome") or "Eco"))
    rng = roller(seed)
    _dice, used, _modo = roll_d20(rng, *cond.lados_contra(target)[:2])
    atk = int(ally.get("ataque") or 4)
    ac = cond.ca_de(target)
    hit = used == 20 or (used != 1 and used + atk >= ac)
    head = f"{ally.get('icone') or '👻'} {ally.get('nome') or 'Eco'} ataca {target.get('nome') or 'o inimigo'}: {used} + {atk} = {used + atk} vs defesa {ac}"
    if not hit:
        return head + " — errou."
    # A Arma do Lume (Lote M3) traz o tipo de dano; o Eco fere com necrótico.
    tipo = str(ally.get("tipoDano") or "necrotico")
    damage = apply_resistance(max(1, roll_die(rng, int(ally.get("dado") or 8)) + _dano_mod(ally)), tipo, target)
    target["vida"] = max(0, int(target.get("vida") or 0) - damage)
    return head + f" — acerto · {damage} {DANO_NOMES.get(tipo, tipo)}."


def _sombra_ataca(world: dict, ally: dict, target: dict, lider: bool, seed: str) -> list[str]:
    from app.engine import sombras
    from app.engine.combat import apply_resistance

    nome = str(ally.get("nome") or "Sombra")
    anotar(seed, nome=nome)
    rng = roller(seed)
    _dice, used, _modo = roll_d20(rng, *cond.lados_contra(target)[:2])
    atk = int(ally.get("ataque") or 4)
    ac = cond.ca_de(target)
    crit = used == 20
    hit = crit or (used != 1 and used + atk >= ac)
    head = f"🌑 {nome} ataca {target.get('nome') or 'o inimigo'}: {used} + {atk} = {used + atk} vs defesa {ac}"
    if not hit:
        return [head + " — errou."]
    damage = apply_resistance(sombras.dano(ally, lider, crit, lambda lados: roll_die(rng, lados)), "necrotico", target)
    target["vida"] = max(0, int(target.get("vida") or 0) - damage)
    return [head + f" — {'crítico' if crit else 'acerto'} · {damage} necrótico."]


def _enemy_escape(enemy: dict, seed: str) -> list[str]:
    """Fim da vez do inimigo: o dano por rodada que o herói deixou nele (Lote M2) e a salvaguarda para sair das
    condições que permitem."""
    arde = magias_srd.dano_continuo(enemy, seed + "|arde")
    if not enemy.get("condicaoSalvar"):
        return arde
    from app.engine.combat import enemy_save_bonus

    anotar(seed, nome=str(enemy.get("nome") or "o inimigo"))
    return arde + cond.tentar_sair(enemy, roller(seed), lambda a: (enemy_save_bonus(enemy, a), False, False), enemy.get("nome") or "O inimigo",
                            resiste_magia=antimagia.resiste_tecnica(enemy))


def _nota_do_ataque(used: int, atk: int, total: int, ca: int, crit: bool, hit: bool, evitou: dict) -> dict:
    """A conta do ataque inimigo para a mesa de dados, como o motor a fechou (não muda nenhum número).

    Cartão 421: quando a sua reação desfaz um golpe que passava da defesa, o resultado é "evitado" e leva a reação e o
    PE que ela custou. Antes a mesa mostrava "15 contra a defesa 14 · Erro" e o PE sumia sem nada na mesa dizer por quê."""
    nota: dict = {"usado": used, "mod": atk, "total": total, "ca": ca,
                  "resultado": "critico" if crit else ("acerto" if hit else "erro")}
    if evitou and not hit:
        nota.update(resultado="evitado", reacao=dict(evitou))
    return nota


def _react_on_hit(world: dict, sheet: dict, total: int, player_ac: int,
                  registro: dict | None = None) -> tuple[list[str], bool]:
    """Reação "ao_ser_atingido": só dispara se transforma o acerto em erro. Devolve (linhas, ainda acerta).

    `registro` (cartão 421): recebe o nome da reação, o efeito e o PE gasto, para a mesa de dados mostrar.

    Nota 91 (cartão 364): dispara a primeira reação que evita o acerto. Antes o motor olhava só a primeira da lista;
    se ela não bastava (+2 contra um golpe que passava por 3), o Escudo de Tinta (+5) ficava parado."""
    from app.engine import reacoes

    def evita(reaction: dict) -> bool:
        effect = reaction["efeito"]
        if effect["tipo"] == "bonus_ca":
            return total < player_ac + int(effect["valor"])
        return effect["tipo"] == "erra"

    found = next((r for r in reacoes.disponiveis(world, sheet, "ao_ser_atingido") if evita(r[1])), None)
    if not found:
        return [], True
    key, reaction = found
    effect = reaction["efeito"]
    cost = reacoes.pagar(world, sheet, key, reaction)
    if cost:
        current = pe_atual(world)
        _sync_pe(world, sheet, current - cost)
    price = f", -{cost} PE" if cost else ""
    what = f"+{effect['valor']} de defesa" if effect["tipo"] == "bonus_ca" else "antevê o golpe"
    if registro is not None:
        registro.update(nome=str(reaction["nome"]), efeito=what, pe=cost)
    return [f"↺ Reação: {reaction['nome']} ({what}{price}): o golpe não entra."], False


def _react_revide(character, world: dict, sheet: dict, enemy: dict, damage: int, seed: str) -> list[str]:
    """Reação "ao_ser_ferido" (Revide do Rancor, Lote M2): quem feriu o herói leva 2d10 de fogo."""
    from app.catalog import VIAS
    from app.engine import reacoes
    from app.engine.acao_vida import technique_dc
    from app.engine.sheet import proficiency_bonus

    found = reacoes.disponivel(world, sheet, "ao_ser_ferido", tipo="revide") if damage > 0 else None
    if not found or int(world.get("vida") or 0) <= 0 or int(enemy.get("vida") or 0) <= 0:
        return []
    key, reaction = found
    _sync_pe(world, sheet, pe_atual(world) - reacoes.pagar(world, sheet, key, reaction))
    via = next((item for item in VIAS if item["id"] == "rancor"), {})
    mod = modifier(character.attributes.get(str(via.get("atributo") or "essencia"), 10))
    cd, _corte = technique_dc(int(sheet.get("nivel") or 1), mod, proficiency_bonus(sheet))
    return magias_srd.revide(enemy, cd, str(reaction["nome"]), seed)


def _react_halve(world: dict, sheet: dict, damage: int, enemy: dict | None = None) -> tuple[int, list[str]]:
    """O golpe que entra: o Laço de Guarda (Lote M3) manda metade para quem o lançou, e a reação do tipo metade_dano
    (Esquiva por Instinto) corta à metade o que sobra."""
    damage, laco = magias_m3.laco_divide(world, damage)
    damage, reacao = _reacao_metade(world, sheet, damage, enemy)
    return damage, [*laco, *reacao]


def _reacao_metade(world: dict, sheet: dict, damage: int, enemy: dict | None = None) -> tuple[int, list[str]]:
    """Reação "ao_ser_atingido" do tipo metade_dano (Esquiva por Instinto): o golpe entra, com metade do dano."""
    from app.engine import reacoes

    if damage <= 1:
        return damage, []
    found = reacoes.disponivel(world, sheet, "ao_ser_atingido", tipo="metade_dano", atacante=enemy)
    if not found:
        return damage, []
    key, reaction = found
    reacoes.pagar(world, sheet, key, reaction)
    metade = damage // 2
    return metade, [f"↺ Reação: {reaction['nome']}: você gira o corpo e o golpe entra pela metade ({damage} → {metade})."]


def _react_on_miss(character, world: dict, sheet: dict, enemy: dict, seed: str) -> list[str]:
    """Reação "inimigo_errou": contra-ataque imediato com a arma."""
    from app.engine import reacoes
    from app.engine.combat import UNARMED_DAMAGE, apply_resistance, resistance_note, weapon_profile

    if int(enemy.get("vida") or 0) <= 0 or int(world.get("vida") or 0) <= 0:
        return []
    found = reacoes.disponivel(world, sheet, "inimigo_errou")
    if not found or found[1]["efeito"]["tipo"] != "contra_ataque":
        return []
    key, reaction = found
    cost = reacoes.pagar(world, sheet, key, reaction)
    if cost:
        current = pe_atual(world)
        _sync_pe(world, sheet, current - cost)
    zone = str(world.get("zona") or "corpo")
    sides, dmg_type, _ranged, ability = weapon_profile(sheet.get("classeId") or "espadachim", sheet, character.attributes, zone, world)
    flat, adv, dis, _notes = _bonus_and_sides(character, sheet, world, kind="ataque", ability=ability, proficient=True)
    flat = clamp(flat, attack_bonus_cap(int(sheet.get("nivel") or 1)))[0]
    dis = dis or bool(reaction["efeito"].get("desvantagem"))
    anotar(seed, nome=str(reaction["nome"]))
    rng = roller(seed)
    _dice, used, _modo = roll_d20(rng, adv, dis)
    ac = cond.ca_de(enemy)
    total = used + flat
    hit = used == 20 or (used != 1 and total >= ac)
    head = f"↺ Reação: {reaction['nome']} contra {enemy.get('nome') or 'o inimigo'}{' (desvantagem)' if dis else ''}: {used} + {flat} = {total} vs defesa {ac}"
    if not hit:
        return [head + " — errou."]
    from app.engine.combat import weapon_dice_count

    die = sum(roll_die(rng, sides) for _ in range(weapon_dice_count(world, zone))) if sides else UNARMED_DAMAGE
    damage = max(1, die + modifier(character.attributes.get(ability, 10)))
    damage = apply_resistance(damage, dmg_type, enemy)
    enemy["vida"] = max(0, int(enemy.get("vida") or 0) - damage)
    note = resistance_note(dmg_type, enemy)
    return [head + f" — acerto · {damage} {dmg_type}" + (f" · {note}" if note else "") + "."]
