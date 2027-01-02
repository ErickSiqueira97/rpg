"""As técnicas: custo em PE, recuo do rancor e o uso de uma técnica (dano, cura, efeito e salvaguarda).

Saíram do ``app/engine/resolve.py`` na Fase 3 do plano de melhoria. O ``resolve.py`` continua exportando os mesmos nomes.
"""

from __future__ import annotations

import re
from app.engine.math import (
    ATTR_NAMES,
    armor_class_cap,
    attack_bonus_cap,
    clamp,
    modifier,
    pe_per_turn_cap,
    technique_dc_cap,
)
from app.engine import antimagia
from app.engine import condicoes as cond
from app.engine import fontes
from app.engine import itens_golpe
from app.engine import magias_m3
from app.engine import magias_m4
from app.engine import magias_srd
from app.engine import pergaminhos
from app.engine import usos
from app.engine import concentracao
from app.engine import testes
from app.engine.rng import anotar, roll_d20, roll_die, roller
from app.engine.sheet import proficiency_bonus
from app.engine.acao_comum import _active_enemies, _enemy_key, _fold, _in_combat, _spend_inspiration, _sync_pe, _wants_inspiration
from app.engine.acao_vida import _apply_damage, _ensure_enemy, _finish, alvo_da_tecnica, technique_dc
from app.engine.acao_inimigos import _enemy_turn, _utility_effect, _weak_enemies
from app.engine.tipos import pe_atual


def _preco_pe(cost: int) -> str:
    """Como o custo aparece no registro: igual à carta ("grátis" no truque, "-2 PE" no resto)."""
    return f"-{cost} PE" if cost else "grátis"


def _recuo_rancor(world: dict, sheet: dict, via_id: str, used: int, seed: str, mode: str, profile: str) -> list[str]:
    """Fraqueza da Via Rancor: 1 natural no d20 de qualquer técnica de Rancor causa 1d6 psíquico em si.

    Vale em todo modo de técnica (ataque, condição, área, utilidade, cura, vigor), no mesmo turno,
    e soma a qualquer outro dano do turno. O d6 sai de um gerador próprio ("|recuo") para não mudar
    os outros dados da técnica e para a mesa mostrar o dado com o nome certo.

    Proteções de vida (as mesmas do resto do motor):
    - Fora de combate (nenhum inimigo de pé depois da técnica, inclusive quando ela derrubou o
      último), o recuo nunca leva abaixo de 1 PV, como o dano de cenário sem aviso: ninguém cai
      a 0 PV sozinho, sem luta para resolver as salvaguardas contra a morte.
    - Em combate, segue o dano comum: pode levar a 0 PV, e aí valem caído, salvaguardas contra a
      morte e o levantar com 1 PV. O recuo nunca é dano massivo (não mata direto na saga Brutal).
    """
    if via_id != "rancor" or used != 1:
        return []
    origem = seed + "|recuo"
    rolled = roll_die(roller(origem), 6)
    antes = int(world.get("vida") or 0)
    amount, poupado = rolled, False
    if not _in_combat(world):
        amount, poupado = testes.limitar_dano_sem_aviso(world, rolled, avisado=False, sempre=True)
    else:
        total = antes + int(world.get("vidaTemp") or 0)
        amount = min(amount, max(0, total + int(world.get("vidaMax") or 1) - 1))
    _apply_damage(world, amount, mode=mode, profile=profile, crit=False, sheet=sheet)
    depois = max(0, int(world.get("vida") or 0))
    # A mesa mostra o d6 como "Recuo de Rancor" com a conta e os PV; o resumo leva o valor aplicado.
    anotar(origem, dano={"mod": 0, "bruto": amount, "final": amount, "tipo": "psíquico"}, pv={"antes": antes, "depois": depois})
    world["_recuoRancor"] = {"psiquico": amount, "d6": rolled, "poupado": poupado}
    vida = f"Vida {depois}/{world.get('vidaMax')}."
    if amount:
        linhas = [f"💥 1 natural! -{amount} de dano psíquico (Recuo de Rancor, d6 = {rolled}). {vida}"]
    else:
        linhas = [f"💥 1 natural! Recuo de Rancor, d6 = {rolled}, sem dano: fora de combate ele não derruba. {vida}"]
    if poupado and amount:
        linhas.append("Fora de combate o recuo não derruba: você fica com 1 PV, ferido mas consciente.")
    if depois <= 0 and not world.get("morto"):
        linhas.append("O recuo derruba você a 0 PV: caído, os testes contra a morte começam na próxima ação.")
    return linhas


def _sem_rolagem(linha: str, world: dict, sheet: dict) -> dict:
    """Resposta de uma técnica que não chega a rolar (bloqueada antes de gastar PE)."""
    return {"linhas": [linha], "rolagem": None, "mundo": world, "sheet": sheet, "semRodada": True, "repetida": True}


def _tecnica_do_pergaminho(item: str) -> dict:
    """A técnica embutida no pergaminho; o limite de usos dela é do herói que a conhece, não do papel."""
    from app.engine.pergaminhos import tecnica_do_item
    from app.techniques import TECNICAS

    tecnica = TECNICAS[tecnica_do_item(item)]
    return {"tecnica": {k: v for k, v in tecnica.items() if k != "usos"}, "citada": True}


def _escolher_tecnica(world: dict, sheet: dict, intent: dict, action: str):
    """Qual técnica, de qual Via e em que modo. Devolve (t, None) ou (None, linha do bloqueio)."""
    from types import SimpleNamespace

    from app.catalog import VIAS
    from app.techniques import escolher

    contract = world.get("contrato") or {}
    if contract.get("travado") and contract.get("equipamento") in {"sem_magia", "comum"}:
        return None, "Contrato da cena bloqueia técnicas mágicas."
    if sheet.get("traco") == "nulo":
        return None, "Traço Nulo impede o uso de Vias e técnicas."
    # Cartão 338: a Via é a da ficha. O "via" que a IA escrevia na intenção abria técnica de graça para quem não tem
    # Via (tier 0, custo 0) e trocava a Via de quem tem. A técnica do catálogo ainda impõe a Via dela, logo abaixo.
    via_id = str(sheet.get("viaId") or "")
    reserva = str(sheet.get("reserva") or "nenhuma")
    # Pergaminho de uso único (app/engine/pergaminhos.py): a magia está no papel; vale para quem não tem Via.
    pergaminho = str(intent.get("pergaminho") or "")
    if not via_id and reserva == "nenhuma" and not pergaminho:
        return None, "A ficha não tem Via nem reserva de energia para técnicas."
    via = next((item for item in VIAS if item["id"] == via_id), None)
    healing = bool(intent.get("cura") or "cura" in _fold(action))
    # Técnica individual do deck (F3). Sem deck, segue a técnica genérica de antes.
    escolha = _tecnica_do_pergaminho(pergaminho) if pergaminho else escolher(sheet, action, healing)
    if escolha.get("erro"):
        return None, escolha["erro"]
    tecnica = escolha.get("tecnica")
    if (tecnica and not escolha.get("citada") and tecnica["modo"] in {"ataque", "area", "condicao"}
            and not _in_combat(world) and not intent.get("alvo")):
        # Fase 1d: fora de combate, sem técnica nomeada nem alvo, o motor não escolhe sozinho uma de ataque e um alvo.
        return None, "Em quem, e com qual técnica? Diga o nome da técnica e o alvo (ex.: “uso Raio de Brasa no lobo”). Nada foi gasto."
    vigor = False
    modo_t = "cura" if healing else "ataque"
    if tecnica:
        if tecnica["via"] and tecnica["via"] != "*":
            via_id = tecnica["via"]
            via = next((item for item in VIAS if item["id"] == via_id), None)
        healing = tecnica["modo"] == "cura"
        vigor = tecnica["modo"] == "vigor"
        modo_t = tecnica["modo"]
    t = SimpleNamespace(via_id=via_id, via=via, reserva=reserva, healing=healing, vigor=vigor, tecnica=tecnica, modo_t=modo_t,
                        pergaminho=pergaminho, efeito=(tecnica or {}).get("efeito") or {})
    return t, None


def _bloqueio_da_tecnica(world: dict, sheet: dict, t, action: str) -> str:
    """Motivo para a técnica escolhida não sair agora (voto quebrado, reação, luz, lacre, cura, usos), ou ""."""
    tecnica, efeito = t.tecnica, t.efeito
    if tecnica and not t.pergaminho and fontes.voto_quebrado(world, tecnica["id"]):
        return f"{tecnica['nome']} está apagada: o voto foi quebrado. Volta no descanso longo."
    t.by_pact = not t.pergaminho and fontes.tem(sheet, "pacto") and re.search(r"\bpacto\b", _fold(action)) is not None
    t.vow = fontes.votos(sheet).get(tecnica["id"]) if tecnica and not t.pergaminho else None
    t.rotulo = ("Pergaminho: " if t.pergaminho else "") + (tecnica["nome"] + " · " if tecnica else "") + (t.via["nome"] if t.via else "Energia")
    if t.modo_t == "reacao":
        # Reação não se lança: fica pronta no deck e o motor dispara no evento (uma por rodada).
        return f"{tecnica['nome']} é uma reação: dispara sozinha quando o momento chega (uma por rodada)."
    if int(world.get("peleEmprestada") or 0) > 0:
        return "Na Pele Emprestada não há técnicas: volte à sua forma primeiro (\"volto à minha forma\")."
    if efeito.get("luzFraca") and (world.get("luzForte") or (world.get("ambiente") or {}).get("luz") == "forte"):
        return f"{tecnica['nome']} só funciona em luz fraca."
    if efeito.get("lacre") and _in_combat(world) and not _weak_enemies(world):
        return "Nenhuma criatura está fraca o bastante para o lacre (abaixo de 25% da vida). Nenhum PE gasto."
    so_no_grupo = (magias_srd.bloqueio(world, tecnica) or magias_m3.bloqueio(world, t, action)
                   or magias_m4.bloqueio(world, t, action))
    if so_no_grupo:
        return so_no_grupo
    blocked = cond.cura_bloqueada(world) if t.healing else ""
    if blocked:
        return f"Você está {cond.nome(blocked).lower()}: a cura não pega. Nenhum PE gasto."
    t.usage = (tecnica or {}).get("usos")
    usage = t.usage
    if usage and usos.restantes(world, sheet, "tecnica:" + tecnica["id"], usage["limite"], usage["periodo"]) <= 0:
        return f"{tecnica['nome']} já foi usada o máximo permitido ({usage['limite']} por {usage['periodo'].replace('_', ' ')})."
    return ""


def _alvo_da_tecnica(world: dict, intent: dict, t, action: str) -> list[str] | None:
    """Alvo de combate para ataque, condição e área. Devolve as linhas do bloqueio quando não há alvo."""
    t.target, t.start = None, []
    if t.modo_t in {"ataque", "condicao", "area"} and not t.healing and not t.vigor:
        nome = str((t.tecnica or {}).get("nome") or "")
        t.target, t.start = alvo_da_tecnica(world, intent, _fold(action), nome, area=t.modo_t == "area")
        if t.target is None:
            return t.start
    if t.via_id == "folego_interior" and set(world.get("condicoes") or []) & {"agarrado", "contido"}:
        return ["Fôlego Interior exige mãos livres: bloqueado por Agarrado/Contido."]
    fora = magias_m3.bloqueio_do_alvo(t)  # Lote M3: Nó na Garganta só em humanoides; Chapa em Brasa só em quem usa metal
    return [fora] if fora else None


def _alvo_da_cura_na_mesa(world: dict, t, action: str) -> list[str] | None:
    """Cartão 150 (Bambu, 24/12): na mesa, a cura vai para o aliado nomeado na ação, não para quem lança.

    Guarda o aliado em ``t.aliado`` ({} = quem lança, "em mim"). Sem ninguém nomeado, devolve a pergunta: nada é pago.
    Aliado em outra frente: a cura não chega lá, e também nada é pago."""
    from app.engine import intencao

    t.aliado = {}
    aliados = [a for a in world.get("aliadosDaMesa") or [] if isinstance(a, dict) and a.get("id")]
    if not world.get("heroiChave") or not aliados or not (t.healing or t.efeito.get("auxilio") == "cura"):
        return None
    nome = str((t.tecnica or {}).get("nome") or "a cura")
    alvo = intencao.alvo_da_cura(_fold(action), aliados, nome)
    if alvo is None:
        return intencao.pergunta_alvo_da_cura(nome, aliados)
    t.aliado = next((a for a in aliados if str(a["id"]) == alvo), {})
    if t.aliado and not t.aliado.get("perto", True):
        return [f"{t.aliado.get('nome')} está em outra frente: {nome} não chega lá. Nada foi gasto."]
    return None


def _pagar_tecnica(world: dict, sheet: dict, intent: dict, t, mode: str) -> str:
    """Círculo, custo em PE e tetos do turno; gasta o PE e o uso. Devolve o motivo do bloqueio, ou ""."""
    from app.techniques import circulo_cobrado, custo_da_tecnica, custo_pe

    t.level = level = int(sheet.get("nivel") or 1)
    circulo = intent.get("circulo")
    # Cartão 338: a técnica genérica (fora do catálogo) é no mínimo do 1º círculo. Grátis é só o truque do catálogo;
    # com o "circulo: 0" da IA, a genérica saía "grátis" todo turno, sem truque nenhum aceso.
    circle = max(1, int(circulo if circulo is not None else 1))
    if t.tecnica:
        circle = int(t.tecnica["circulo"])
    # Mesma conta do painel e da carta (techniques.custo_da_tecnica): o círculo cobrado e o custo dele.
    # Técnica do catálogo paga pela conta única — é ela que traz a sobretaxa da área ofensiva (PR5);
    # ação livre fora do catálogo segue pelo círculo da intenção, limitado pelo tier da ficha.
    t.circle = circle = circulo_cobrado(circle, {"reserva": t.reserva, "nivel": level, "viaId": sheet.get("viaId")})
    cost = custo_da_tecnica(t.tecnica, sheet) if t.tecnica else custo_pe(circle, t.reserva)
    if t.by_pact:
        cost = 0  # Pacto do Avesso: o poder é emprestado; o preço é a marca.
    # Anel do Eco Guardado (SRD 5.2.1, Etapa 1, Parte 2): a técnica guardada sai sem PE.
    t.cost = cost = itens_golpe.custo_com_guardada(world, circle, cost)[0]
    if circle >= 1 and cost > 1 and world.get("tecnicaUsadaNoTurno"):
        return "Só uma técnica de círculo por turno."
    pe_cap = pe_per_turn_cap(level)
    spent_turn = int(world.get("peGastoNoTurno") or 0)
    if spent_turn + cost > pe_cap:
        return f"Teto de PE por turno atingido ({spent_turn}/{pe_cap})."
    current_pe = pe_atual(world)
    if current_pe < cost:
        return f"PE insuficiente ({current_pe}/{cost})."
    _sync_pe(world, sheet, current_pe - cost)
    if t.usage:
        usos.gastar(world, sheet, "tecnica:" + t.tecnica["id"], t.usage["limite"], t.usage["periodo"])
    world["peGastoNoTurno"] = spent_turn + cost
    if circle >= 1 and cost > 1:
        world["tecnicaUsadaNoTurno"] = True
    return ""


def _numeros_da_tecnica(character, sheet: dict, t) -> None:
    """Atributo, CD, bônus de ataque, marcos de classe e tipo de dano."""
    from app import marcos_classe

    from app.techniques import atributo_sem_via

    ability = t.via["atributo"] if t.via else atributo_sem_via(sheet, character.attributes)
    if t.tecnica and t.tecnica.get("atributo"):
        ability = t.tecnica["atributo"]
    t.ability = ability
    t.mod = modifier(character.attributes.get(ability, 10))
    t.prof = proficiency_bonus(sheet)
    t.dc, _cut = technique_dc(t.level, t.mod, t.prof)
    marco_cd, _ = marcos_classe.bonus(sheet, "cd_tecnica")
    if marco_cd:
        t.dc = min(t.dc + marco_cd, technique_dc_cap(t.level))
    t.marco_dano, t.marco_dano_notas = marcos_classe.bonus(sheet, "dano_tecnica")
    # Cartão 122: a maestria da técnica (I, II, III) soma +1 de dano por nível, com nome na linha.
    from app.evolucao import ROMANOS, maestria_de

    t.maestria = maestria_de(sheet, t.tecnica["id"]) if t.tecnica else 0
    if t.maestria:
        t.marco_dano += t.maestria
        t.marco_dano_notas = [*t.marco_dano_notas, f"maestria {ROMANOS[t.maestria]} +{t.maestria}"]
    t.marco_cura, _ = marcos_classe.bonus(sheet, "cura_tecnica")
    t.marco_cura += t.maestria if t.tecnica and t.tecnica["modo"] == "cura" else 0
    t.atk_bonus, _ = clamp(t.mod + t.prof, attack_bonus_cap(t.level))
    t.dmg_type = t.via["dano"] if t.via else "energia"
    if t.tecnica and t.tecnica["dano"]:
        t.dmg_type = t.tecnica["dano"]


def _rolar_tecnica(world: dict, sheet: dict, intent: dict, t, seed: str, action: str) -> list[str]:
    """O d20 da técnica (com vantagem do alvo, Inspiração, pacto e voto) e os dados de efeito."""
    t.side_notes = []
    t_adv = t_dis = False
    ataque = t.modo_t == "ataque" and t.target is not None
    if ataque:
        t_adv, t_dis, t.side_notes = cond.lados_proprios(world, "ataque")
        vs_adv, vs_dis, vs_notes = cond.lados_contra(t.target, dano=t.dmg_type, corpo=str(world.get("zona") or "corpo") == "corpo")
        t_adv, t_dis = t_adv or vs_adv, t_dis or vs_dis
        t.side_notes.extend(vs_notes)
        extra, notas_extra = magias_srd.somar_ataque(world, seed + "|tecnica")  # Bênção do Lume e Bicho Companheiro
        t.atk_bonus += extra
        t.side_notes.extend(notas_extra)
    t.dice, t.used, t.modo = roll_d20(t.rng, t_adv, t_dis)
    from app.techniques import dados_de_dano

    # Lote M2: a magia com dados próprios (Dardos de Tinta 3d4, Esfera Furta-Cor 3d8) não segue os d6 do círculo.
    t.dice_count = t.dados_proprios or dados_de_dano(t.circle, int(sheet.get("nivel") or 1))
    linhas = []
    if ataque and _wants_inspiration(action, intent):
        # Fase 1: Inspiração Heroica também rerrola o d20 de uma técnica de ataque (pedida no mesmo texto).
        ca = min(cond.ca_de(t.target), armor_class_cap(t.level) + 2)
        t.used, insp_line = _spend_inspiration(sheet, seed, t.used, lambda d: not (d == 20 or (d != 1 and d + t.atk_bonus >= ca)))
        if insp_line:
            linhas.append(insp_line)
    if t.by_pact:
        t.dice_count += 1
        total_pact = usos.marcar(sheet, "pacto", motivo=f"usou {t.tecnica['nome'] if t.tecnica else 'uma técnica'} pelo pacto")
        linhas.append(f"🕳️ Pacto do Avesso: sem PE e um dado a mais. Marca de pacto {total_pact}.")
        if total_pact % 3 == 0:
            sheet["favorPendente"] = True
            linhas.append("A entidade do Avesso cobra: ela vai pedir um favor na história.")
    if t.vow and ataque:
        if fontes.voto_cumprido(t.vow, world, t.target):
            t.atk_bonus += 2
            t.dice_count += 1
            linhas.append(f"🤞 Voto cumprido ({fontes.RESTRICOES_VOTO[t.vow]}): +2 no ataque e um dado a mais.")
        else:
            world["votosQuebrados"] = [*(world.get("votosQuebrados") or []), t.tecnica["id"]]
            linhas.append(f"💔 Voto quebrado ({fontes.RESTRICOES_VOTO[t.vow]}): {t.tecnica['nome']} se apaga até o descanso longo.")
    t.affinity = 0
    if fontes.tem(sheet, "afinidade") and t.dmg_type == str(sheet.get("elementoAfinidade") or (t.via or {}).get("dano") or ""):
        t.affinity = 2
    return linhas


def _tecnica_vigor(character, world, sheet, intent, t, linhas, seed, mode, profile) -> dict:
    # Vida Falsa (SRD 5.2): 2d4 + 4 PV temporários, +5 por círculo acima do 1º. Não somam: fica o maior.
    dados = [roll_die(t.rng, 4) for _ in range(2)]
    bonus = 4 + 5 * max(0, t.circle - 1)
    temp = sum(dados) + bonus
    world["vidaTemp"] = max(int(world.get("vidaTemp") or 0), temp)
    # Bug 7 do playtest de 15/12: a mesa mostrava "2d4 = 3 + 4" sem somar. Agora a conta fecha: 2d4 + 4 = 11.
    anotar(seed + "|tecnica", dano={"mod": bonus, "bruto": temp, "final": temp, "tipo": "PV temporários"})
    linhas.append(f"✨ Técnica ({t.rotulo}, {_preco_pe(t.cost)}): 2d4 ({' + '.join(map(str, dados))}) + {bonus} = {temp} "
                  f"PV temporários (fica {world['vidaTemp']}).")
    linhas.extend(_recuo_rancor(world, sheet, t.via_id, t.used, seed, mode, profile))
    roll = {"dados": t.dice, "modo": t.modo, "usado": t.used, "total": t.used + t.atk_bonus, "cd": t.dc, "resultado": "sucesso", "margem": 0,
            "custoPe": t.cost, "tipo": "tecnica", "rotulo": t.rotulo, "efeito": "vigor"}
    return _finish(character, world, sheet, "", linhas, roll, intent, success=True, seed=seed, mode=mode, profile=profile, damage_already=True)


def _tecnica_cura(character, world, sheet, intent, t, linhas, seed, mode, profile) -> dict:
    dados_cura = max(1, t.circle + 1)
    rolados = sum(roll_die(t.rng, 6) for _ in range(dados_cura))
    if magias_m4.cura_maxima(world):
        rolados = 6 * dados_cura  # Fio de Esperança (Lote M4): a cura sai no máximo
    bruto = healed = max(1, rolados + t.mod + t.marco_cura)
    aliado = getattr(t, "aliado", None) or {}
    if sheet.get("racaId") in {"espirito_amaldicoado", "morto_andante"} and not aliado:
        healed = max(1, healed // 2)
    # Fase 1d (mesa de dados): a cura mostra um valor só, o do motor (dados + modificador), não só a soma dos dados.
    anotar(seed + "|tecnica", dano={"mod": t.mod + t.marco_cura, "bruto": bruto, "final": healed, "tipo": "cura"})
    if aliado:
        # Cartão 150: a cura vai para o aliado nomeado; a rodada da mesa entrega (app/grupo_comum.entregar_auxilios).
        world["auxilios"] = [*(world.get("auxilios") or []),
                             {"tipo": "cura", "valor": healed, "fonte": str((t.tecnica or {}).get("nome") or t.rotulo),
                              "de": str(world.get("heroiChave")), "alvo": str(aliado.get("id"))}]
        linhas.append(f"✨ Técnica ({t.rotulo}, {_preco_pe(t.cost)}): cura {healed} PV em {aliado.get('nome')}.")
    else:
        world["vida"] = min(int(world.get("vidaMax") or healed), int(world.get("vida") or 0) + healed)
        linhas.append(f"✨ Técnica ({t.rotulo}, {_preco_pe(t.cost)}): cura {healed} PV. Vida {world['vida']}/{world['vidaMax']}.")
    linhas.extend(_recuo_rancor(world, sheet, t.via_id, t.used, seed, mode, profile))
    roll = {"dados": t.dice, "modo": t.modo, "usado": t.used, "total": t.used + t.atk_bonus, "cd": t.dc, "resultado": "sucesso", "margem": 0,
            "custoPe": t.cost, "tipo": "tecnica", "rotulo": t.rotulo, "efeito": "cura"}
    return _finish(character, world, sheet, "", linhas, roll, intent, success=True, seed=seed, mode=mode, profile=profile, damage_already=True)


def _tecnica_utilidade(character, world, sheet, intent, t, linhas, seed, mode, profile, action) -> dict:
    efeito, tecnica = t.efeito, t.tecnica
    desc = str(efeito.get("descricao") or "efeito fora de combate")
    world["utilidadesUsadas"] = [*(world.get("utilidadesUsadas") or []), tecnica["id"]][-20:]
    linhas.append(f"✨ Técnica ({t.rotulo}, {_preco_pe(t.cost)}): {desc}.")
    linhas.extend(_utility_effect(world, sheet, efeito, intent, action, t.rng, t.dc))
    linhas.extend(magias_srd.utilidade(world, efeito, tecnica["nome"], t.ability, t.rng, action, mod=t.mod, cd=t.dc))
    if concentracao.pede(tecnica["id"]) and magias_m4.pede_concentracao(world, efeito):
        linhas.extend(concentracao.iniciar(world, tecnica))
    linhas.extend(_recuo_rancor(world, sheet, t.via_id, t.used, seed, mode, profile))
    if _in_combat(world):
        linhas.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
    roll = {**t.base_roll, "total": t.used, "resultado": "sucesso", "margem": 0, "efeito": "utilidade"}
    return _finish(character, world, sheet, "", linhas, roll, intent, success=True, seed=seed, mode=mode, profile=profile, damage_already=True)


def _tecnica_condicao(character, world, sheet, intent, t, linhas, seed, mode, profile) -> dict:
    from app.engine.combat import apply_resistance, enemy_save_bonus

    efeito, dc = t.efeito, t.dc
    enemy = t.target
    linhas.extend(t.start)
    save_attr = efeito["salvar"]
    save_bonus = enemy_save_bonus(enemy, save_attr)
    anti = antimagia.resiste_tecnica(enemy)
    _sd, save_used, _sm = roll_d20(t.rng, anti, magias_m4.salva_com_desvantagem(enemy, save_attr))
    save_total = save_used + save_bonus
    resisted = save_total >= dc
    nome_alvo = enemy.get("nome") or "O alvo"
    head = (f"✨ Técnica ({t.rotulo}, {_preco_pe(t.cost)}, CD {dc}): {nome_alvo} faz resistência de {ATTR_NAMES[save_attr]}"
            f"{' com vantagem (anti-magia)' if anti else ''} {save_used} + {save_bonus} = {save_total}")
    if resisted:
        linhas.append(head + " — resiste.")
    else:
        # Cartão 122: a Maestria II (e a III) estende a condição em 1 rodada.
        rounds = int(efeito.get("rodadas") or 1) + (1 if int(getattr(t, "maestria", 0) or 0) >= 2 else 0)
        cond.aplicar(enemy, efeito["condicao"], rounds, cd=dc if efeito.get("sair") else 0, salvar=str(efeito.get("sair") or ""), fonte=str(world.get("heroiChave") or "heroi"),
                     magica=True)
        extras = magias_srd.condicoes_extras(enemy, efeito, rounds, dc, str(world.get("heroiChave") or "heroi"))
        linhas.append(head + f" — falha: fica {cond.nome(efeito['condicao']).lower()}{extras} ({rounds} rodada{'s' if rounds > 1 else ''}).")
        if t.tecnica and concentracao.pede(t.tecnica["id"]):
            linhas.extend(concentracao.iniciar(world, t.tecnica, _enemy_key(enemy)))
        if efeito.get("dano"):
            bruto = sum(roll_die(t.rng, 6) for _ in range(int(efeito["dano"]))) + int(getattr(t, "maestria", 0) or 0)
            hurt = apply_resistance(max(1, bruto), t.dmg_type, enemy)
            enemy["vida"] = max(0, int(enemy.get("vida") or 0) - hurt)
            linhas.append(f"  {hurt} {t.dmg_type}.")
    linhas.extend(magias_srd.hostil(world, None))  # a Trégua acaba
    linhas.extend(_recuo_rancor(world, sheet, t.via_id, t.used, seed, mode, profile))
    linhas.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
    roll = {**t.base_roll, "total": save_total, "cd": dc, "resultado": "falha" if resisted else "sucesso", "margem": dc - save_total, "efeito": "condicao"}
    return _finish(character, world, sheet, "", linhas, roll, intent, success=not resisted, seed=seed, mode=mode, profile=profile, damage_already=True)


def _area_em_um_alvo(world: dict, t, target: dict, index: int, full: int, save_attr: str, seed: str) -> tuple[int, str]:
    """Salvaguarda e dano da área num alvo. Devolve (dano, linha)."""
    from app.engine.combat import apply_resistance, resistance_note

    efeito, dmg_type = t.efeito, t.dmg_type
    target["ativo"] = True
    saved, conta = magias_m3.salvaguarda_da_area(t, target, index, save_attr, seed)  # sem rolagem no semSalvar (Lote M3)
    amount = full // 2 if saved else full
    amount = apply_resistance(amount, dmg_type, target)
    target["vida"] = max(0, int(target.get("vida") or 0) - amount)
    extra = [resistance_note(dmg_type, target)]
    if not saved and efeito.get("condicao"):
        cond.aplicar(target, efeito["condicao"], int(efeito.get("rodadas") or 1), cd=t.dc if efeito.get("sair") else 0,
                     salvar=str(efeito.get("sair") or ""), fonte=str(world.get("heroiChave") or "heroi"), magica=True)
        extra.append(cond.nome(efeito["condicao"]).lower())
    extra.extend([] if saved else magias_m3.falhou_na_area(t, target))  # empurra e arde (Lote M3)
    extra.extend([] if saved else magias_m4.falhou_na_area(world, t, target))  # a zona que prende e a Espiral (Lote M4)
    note = " · " + ", ".join(filter(None, extra)) if any(extra) else ""
    if efeito.get("semDano"):
        return amount, f"  {target.get('nome') or 'Alvo'}: {conta} — {'resiste' if saved else ('pega' if efeito.get('semSalvar') else 'falha')}{note}"
    return amount, f"  {target.get('nome') or 'Alvo'}: {conta} — {'metade' if saved else 'cheio'} · {amount} {dmg_type}{note}"


def _tecnica_area(character, world, sheet, intent, t, linhas, seed, mode, profile) -> dict:
    efeito = t.efeito
    linhas.extend(t.start)
    save_attr = str(efeito.get("salvar") or "agilidade")
    # Sem fogo amigo (Árvore A1 PR5; Decisão 6 da Missão 7): área só monta alvo de inimigos ativos —
    # nunca o próprio herói nem aliados. Fogo amigo só existiria numa técnica que o declarasse
    # expressamente no catálogo; nenhuma declara. As zonas (M3/M4) seguem a mesma régua.
    targets = [t.target, *[e for e in _active_enemies(world) if e is not t.target]][: int(efeito.get("alvos") or 3)]
    nota = f" {efeito['nota'][0].upper()}{efeito['nota'][1:]}." if efeito.get("nota") else ""
    if efeito.get("semDano"):
        # Área sem dano (Canção de Ninar, Fase C7): só a condição em quem falha a salvaguarda.
        full = 0
        linhas.append(f"✨ Técnica ({t.rotulo}, {_preco_pe(t.cost)}, CD {t.dc}): área, "
                      f"{magias_m3.cabecalho_da_area(efeito, save_attr)}." + nota)
    else:
        rolls = [roll_die(t.rng, t.lados) for _ in range(t.dice_count)]
        full = max(1, sum(rolls) + t.fixo_base + t.affinity + t.marco_dano)
        linhas.append(f"✨ Técnica ({t.rotulo}, {_preco_pe(t.cost)}, CD {t.dc}): área, {t.dice_count}d{t.lados} + {t.fixo_base + t.marco_dano} = {full} {t.dmg_type}, "
                      f"{magias_m3.cabecalho_da_area(efeito, save_attr)}." + nota)
    total_damage = 0
    for index, target in enumerate(targets):
        amount, linha = _area_em_um_alvo(world, t, target, index, full, save_attr, seed)
        total_damage += amount
        linhas.append(linha)
    linhas.extend(magias_m3.depois_da_area(world, t))  # empurrão, breu e a zona que fere (Lote M3)
    linhas.extend(magias_m4.depois_da_area(world, t))  # a zona que prende e a Parede de Vento (Lote M4)
    linhas.extend(magias_srd.hostil(world, t.tecnica))  # a Trégua acaba; Raízes Presas e Peso no Ombro concentram
    linhas.extend(_recuo_rancor(world, sheet, t.via_id, t.used, seed, mode, profile))
    linhas.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
    roll = {**t.base_roll, "total": full, "resultado": "sucesso", "margem": 0, "dano": total_damage, "efeito": "area"}
    return _finish(character, world, sheet, "", linhas, roll, intent, success=True, seed=seed, mode=mode, profile=profile, damage_already=True)


def _dano_do_ataque(world: dict, t, enemy: dict, crit: bool) -> int:
    """Dano da técnica de ataque que acertou: dados, afinidade, marcos, resistência e dreno."""
    from app.engine.combat import apply_resistance, resistance_note

    rolls = [roll_die(t.rng, t.lados) for _ in range(t.dice_count * (2 if crit else 1))]
    fixo = t.fixo_base + t.affinity + t.marco_dano
    damage = max(1, sum(rolls) + fixo)
    antes = damage
    # Bug 22 (15/12): a conta inteira do dano, com o modificador à vista ("3d6 + 3 = 13"), na linha e na mesa.
    t.dano_txt = f"{len(rolls)}d{t.lados} {'+' if fixo >= 0 else '-'} {abs(fixo)} = " if fixo else f"{len(rolls)}d{t.lados} = "
    if t.affinity:
        t.side_notes.append(f"afinidade +{t.affinity}")
    t.side_notes.extend(t.marco_dano_notas)
    damage = apply_resistance(damage, t.dmg_type, enemy)
    t.side_notes.extend(filter(None, [resistance_note(t.dmg_type, enemy)]))
    anotar(str(getattr(t.rng, "origem", "")), dano={"mod": fixo, "bruto": antes, "final": damage, "tipo": str(t.dmg_type),
                                                  "fonte": str(t.rotulo)})
    enemy["vida"] = max(0, int(enemy.get("vida") or 0) - damage)
    if t.efeito.get("dreno") and damage > 0:
        # Sede do Avesso (Fase C7): cura metade do dano causado; quem não recebe cura não bebe.
        bebe = damage // 2 if not cond.tem(world, "amaldicoado") else 0
        if bebe:
            world["vida"] = min(int(world.get("vidaMax") or bebe), int(world.get("vida") or 0) + bebe)
            t.side_notes.append(f"dreno +{bebe} PV")
    # SRD 5.2.1, Etapa 4 (Lote M1): condição posta ou tirada no alvo atingido.
    t.side_notes.extend(magias_srd.ao_acertar(t.efeito, enemy, str(world.get("heroiChave") or "heroi")))
    t.side_notes.extend(magias_srd.marca_no_acerto(world, enemy, lambda lados: roll_die(t.rng, lados)))  # Mau-Olhado
    t.side_notes.extend(magias_m3.no_acerto_tecnica(world, t, enemy))  # Chapa em Brasa e Corrosão (Lote M3)
    praga, notas_praga = magias_m4.dano_praga(world, enemy, lambda lados: roll_die(t.rng, lados), crit)  # Lote M4
    if praga:
        enemy["vida"] = max(0, int(enemy.get("vida") or 0) - praga)
        t.side_notes.extend(notas_praga)
    return damage + praga


def _tecnica_ataque(character, world, sheet, intent, t, linhas, seed, mode, profile) -> dict:
    enemy = t.target or _ensure_enemy(world)
    linhas.extend(t.start)
    used, atk_bonus = t.used, t.atk_bonus
    ac = min(cond.ca_de(enemy), armor_class_cap(t.level) + 2)
    total = used + atk_bonus
    # Dardos de Tinta (Lote M2) nunca erram: sem crítico e sem 1 natural.
    crit = used == 20 and not t.nunca_erra
    fumble = used == 1 and not t.nunca_erra
    hit = t.nunca_erra or crit or (not fumble and total >= ac)
    damage = 0
    if hit:
        damage = _dano_do_ataque(world, t, enemy, crit)
        # Técnica de ataque rola contra a CA do alvo; a CD da técnica só vale para salvaguardas.
        linhas.append(
            f"✨ Técnica ({t.rotulo}, {_preco_pe(t.cost)}): ataque {used} + {atk_bonus} = {total} contra a defesa {ac} — {'crítico' if crit else ('nunca erra' if t.nunca_erra else 'acerto')} · dano {getattr(t, 'dano_txt', '')}{damage} {t.dmg_type}"
        )
    else:
        linhas.append(
            f"✨ Técnica ({t.rotulo}, {_preco_pe(t.cost)}): ataque {'1 natural' if fumble else f'{used} + {atk_bonus} = {total}'} contra a defesa {ac} — errou"
        )
    if t.side_notes:
        linhas[-1] += " · " + ", ".join(t.side_notes)
    linhas.extend(magias_m3.raios_extras(world, t, enemy, seed))  # Riscos de Brasa (Lote M3)
    linhas.extend(getattr(t, "linhas_depois", []))
    if cond.ao_atacar(world):
        linhas.append("Você atacou: deixa de estar escondido.")
    linhas.extend(_recuo_rancor(world, sheet, t.via_id, used, seed, mode, profile))
    if fumble and t.via_id == "engenho":
        world["engenhoTravado"] = True
        linhas.append("Engenho travou no 1 natural.")
    linhas.extend(_enemy_turn(character, world, sheet, seed + "|inimigos", mode, profile))
    roll = {"dados": t.dice, "modo": t.modo, "usado": used, "mod": atk_bonus, "total": total, "cd": ac, "resultado": "sucesso" if hit else "falha",
            "margem": total - ac, "dano": damage, "custoPe": t.cost, "tipo": "tecnica", "rotulo": t.rotulo, "atributo": t.ability, "modAtributo": t.mod,
            "prof": t.prof, "critico": crit}
    return _finish(character, world, sheet, "", linhas, roll, intent, success=hit, seed=seed, mode=mode, profile=profile, damage_already=True)


def _technique(character, world: dict, sheet: dict, intent: dict, seed: str, mode: str, profile: str, action: str) -> dict:
    """Uma técnica: escolhe, confere os bloqueios, paga o PE, rola e resolve pelo modo (N2: era uma função só)."""
    t, motivo = _escolher_tecnica(world, sheet, intent, action)
    if t is None:
        return _sem_rolagem(motivo, world, sheet)
    motivo = _bloqueio_da_tecnica(world, sheet, t, action)
    if motivo:
        return _sem_rolagem(motivo, world, sheet)
    sem_alvo = _alvo_da_tecnica(world, intent, t, action)
    if sem_alvo is not None:
        return {"linhas": sem_alvo, "rolagem": None, "mundo": world, "sheet": sheet}
    pergunta = _alvo_da_cura_na_mesa(world, t, action)
    if pergunta is not None:  # cartão 150: sem alvo nomeado, pergunta antes de pagar
        return {"linhas": pergunta, "rolagem": None, "mundo": world, "sheet": sheet, "semRodada": True, "repetida": True}
    motivo = pergaminhos.pagar(world, sheet, t) if t.pergaminho else _pagar_tecnica(world, sheet, intent, t, mode)
    if motivo:
        return _sem_rolagem(motivo, world, sheet)
    _numeros_da_tecnica(character, sheet, t)
    magias_srd.ajustar_tecnica(t, action)  # Lote M2: dados próprios, nunca erra e o tipo dito
    from app.engine.effects import bonus_ataque_tecnica

    t.atk_bonus += bonus_ataque_tecnica(world)  # item de foco (SRD 5.2.1, Etapa 1), teto +3
    t.rng = roller(seed + "|tecnica")
    linhas = _rolar_tecnica(world, sheet, intent, t, seed, action)
    linhas[:0] = magias_m3.ao_lancar(world, t)  # outra técnica desfaz o Sumir de Vista (Lote M3)
    args = (character, world, sheet, intent, t, linhas, seed, mode, profile)
    if t.vigor:
        return _tecnica_vigor(*args)
    if t.healing:
        return _tecnica_cura(*args)
    t.base_roll = {"dados": t.dice, "modo": t.modo, "usado": t.used, "cd": t.dc, "custoPe": t.cost, "tipo": "tecnica", "rotulo": t.rotulo,
                   "atributo": t.ability, "modAtributo": t.mod, "prof": t.prof}
    if t.modo_t == "utilidade":
        return _tecnica_utilidade(*args, action)
    if t.modo_t == "condicao":
        return _tecnica_condicao(*args)
    if t.modo_t == "area":
        return _tecnica_area(*args)
    return _tecnica_ataque(*args)
