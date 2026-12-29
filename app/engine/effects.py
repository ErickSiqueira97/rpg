"""Efeitos tipados de equipamento (E4a).

Um efeito só existe se estiver aqui E for aplicado pelo motor. Descrição textual não vira
efeito. Tipos suportados e onde o motor aplica:

- ca                {"tipo": "ca", "bonus": int}                         -> armor_class_breakdown
- salvaguarda       {"tipo": "salvaguarda", "atributo": id|"todas", "bonus": int} -> _bonus_and_sides
- pericia           {"tipo": "pericia", "pericia": id, "bonus": int}    -> _bonus_and_sides
- vantagem_pericia  {"tipo": "vantagem_pericia", "pericia": id}         -> _bonus_and_sides
- desvantagem_pericia {"tipo": "desvantagem_pericia", "pericia": id}    -> _bonus_and_sides
- resistencia       {"tipo": "resistencia", "dano": tipo}               -> _character_resistances
Etapa 0 do plano de poderes:
- bonus_ataque      {"tipo": "bonus_ataque", "bonus": int}               -> _bonus_and_sides (ataques)
- dano_extra        {"tipo": "dano_extra", "dado": 4|6|8}               -> _extra_damage (conta no limite de 2 fontes)
- uso_por_missao    {"tipo": "uso_por_missao", "usos": int}             -> usar_efeito_item (app/engine/usos.py)
- maldicao          {"tipo": "maldicao", "custo_pv": int}               -> não sai do espaço; -PV por rodada de combate
- espaco_mochila    {"tipo": "espaco_mochila", "bonus": int}            -> capacidade_mochila
- revelar_mapa      {"tipo": "revelar_mapa", "usos": int}               -> usar_efeito_item (por roteiro/ato)
Fase 1 do plano de conteúdo:
- iniciativa        {"tipo": "iniciativa", "bonus": int}                 -> _rolar_iniciativa (resolve.py)
SRD 5.2.1, Etapa 1 (itens mágicos), todos com teto:
- bonus_ataque com "tecnica": true vale só no ataque de técnica              -> acao_tecnicas
- bonus_dano        {"tipo": "bonus_dano", "bonus": int, "distancia"?: bool} -> dano da arma (acao_ataque)
- passo_livre       {"tipo": "passo_livre"}  trocar de zona sem ataque de oportunidade -> acao_fontes._maybe_move
- visao_escuro      {"tipo": "visao_escuro"}                             -> tatica.visao_no_escuro
- atributo_minimo   {"tipo": "atributo_minimo", "atributo": id, "valor": 19} -> resolve.resolve_action
- sem_critico       {"tipo": "sem_critico"}  crítico contra quem veste vira acerto normal -> acao_inimigos
- fecha_feridas     {"tipo": "fecha_feridas"} estabiliza sozinho a 0 PV e dobra a cura dos dados de vida -> acao_vida
- uso_por_missao ganha o que o uso faz (app/engine/itens_uso.py): condição num alvo, dano, PE, tirar
  condição, empurrar, Eco Invocado. Sem esses campos, o uso é um fato de cena para o narrador.
- Consumível com `efeitos` vale até o fim da missão (world["efeitosTemporarios"]).
SRD 5.2.1, Etapa 1, Parte 2 (raros), a conta em app/engine/itens_golpe.py:
- imune_condicao   {"tipo": "imune_condicao", "condicoes": [id, ...]}    -> condicoes.aplicar recusa
- imune_dano       {"tipo": "imune_dano", "dano": tipo}                   -> _character_resistances
- dano_extra com "contra" (tipo de criatura), "tipoDano" ou "qtd" (até 2 dados) -> itens_golpe.no_acerto
- no_critico       {"tipo": "no_critico", "dado": 4|6|8, "qtd"?, "dreno"?: bool} -> itens_golpe.no_acerto
- ferida           {"tipo": "ferida"}  o alvo atingido não cura até o fim do combate
- reacao           {"tipo": "reacao", "reacao": id de reacoes.REACOES}    -> reacoes.conhecidas
- ve_invisivel / desvia_ataques                                           -> condicoes.lados_contra
- resiste_tecnicas vantagem para sair de condição de técnica              -> acao_testes
- atributo_bonus   {"tipo": "atributo_bonus", "atributo": id, "bonus": 1|2} sem passar de 20
- ca com "semArmadura": true só vale sem armadura e sem escudo; resistencia "todos" vale por todos os tipos
- uso_por_missao ganha cura, vidaTemp, veInvisivel, guardaTecnica e tabela (sorteio)
SRD 5.2.1, Etapa 1, Parte 3 (épicos):
- dano_extra com "distancia": true só vale no golpe à distância; com "jurado": true, só no inimigo jurado
- uso_por_missao com "jura": true marca o inimigo da frente como jurado (world["jurado"]) até o fim da missão
SRD 5.2.1, Etapa 1, Parte 4 (lendários):
- uso_por_missao com "inspiracao": true dá Inspiração Heroica (sheet["inspiracao"]), a rolagem de novo
- reacao "encanto_devolvido" (reacoes.REACOES, "soTecnica"): metade do dano de quem usa técnicas

Bônus numéricos são limitados (EFEITO_MAX) para nenhum item inflar o personagem.
"""

from __future__ import annotations

from app.frases import plural
from app.engine.math import ATTR_NAMES, SKILL_NAMES

TIPOS_DANO = {
    "acido", "contundente", "frio", "fogo", "energia", "eletrico", "necrotico",
    "perfurante", "veneno", "psiquico", "radiante", "cortante", "trovao",
}
EFEITO_MAX = {"iniciativa": 2, "ca": 2, "salvaguarda": 2, "pericia": 5, "bonus_ataque": 3, "espaco_mochila": 10, "custo_pv": 3, "usos": 3,
              "bonus_dano": 3, "atributo_minimo": 19, "cd_item": 17, "dados_item": 6, "rodadas_item": 3,
              # Parte 2 (Raro): dano no golpe até 2 dados, +2 num atributo (nunca passa de 20), cura até 4 dados, vida temporária até 10.
              "dados_golpe": 2, "atributo_bonus": 2, "dados_cura": 4, "vida_temp": 10, "tabela": 6}
TIPOS_EFEITO = {
    "ca", "salvaguarda", "pericia", "vantagem_pericia", "desvantagem_pericia", "resistencia",
    "bonus_ataque", "dano_extra", "uso_por_missao", "maldicao", "espaco_mochila", "revelar_mapa", "iniciativa",
    "bonus_dano", "passo_livre", "visao_escuro", "atributo_minimo", "sem_critico", "fecha_feridas",
    "imune_condicao", "imune_dano", "no_critico", "ferida", "reacao", "ve_invisivel", "desvia_ataques",
    "resiste_tecnicas", "atributo_bonus",
}
# Campos que um efeito pode ter (fora os do uso).
CAMPOS_EFEITO = {"tipo", "bonus", "atributo", "pericia", "dano", "dado", "usos", "custo_pv", "descricao", "distancia",
                 "tecnica", "valor", "qtd", "contra", "tipoDano", "dreno", "condicoes", "reacao", "semArmadura", "jurado"}
# Campos do que um uso faz (uso_por_missao), validados em _erros_do_uso.
CAMPOS_USO = {"condicao", "alvo", "cd", "salvaguarda", "rodadas", "dano", "tipoDano", "pe", "tiraCondicao", "empurra", "eco", "tecnica",
              "cura", "vidaTemp", "tabela", "guardaTecnica", "veInvisivel", "jura",
              "inspiracao",
              # Lote M2 das magias (Varinha dos Dardos de Tinta): dano fixo somado aos dados e ataque que nunca erra.
              "danoMais", "nuncaErra"}
ALVOS_USO = {"inimigo", "inimigos", "proprio"}


def validar_efeito(efeito: object) -> list[str]:
    if not isinstance(efeito, dict):
        return ["efeito não é um objeto"]
    tipo = efeito.get("tipo")
    erros = []
    if tipo in {"ca", "salvaguarda", "pericia", "bonus_ataque", "espaco_mochila", "iniciativa", "bonus_dano", "atributo_bonus"}:
        bonus = efeito.get("bonus")
        if not isinstance(bonus, int) or bonus <= 0 or bonus > EFEITO_MAX[tipo]:
            erros.append(f"{tipo}: bônus fora do limite (1 a {EFEITO_MAX[tipo]})")
    erro = _erro_do_tipo(tipo, efeito)
    if erro:
        erros.append(erro)
    if tipo == "uso_por_missao":
        erros.extend(_erros_do_uso(efeito))
    extras = set(efeito) - CAMPOS_EFEITO - (CAMPOS_USO if tipo == "uso_por_missao" else set())
    if extras:
        erros.append(f"campos desconhecidos: {sorted(extras)}")
    return erros


def _entre(valor: object, minimo: int, maximo: int) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool) and minimo <= valor <= maximo


def _dano_extra_ok(e: dict) -> bool:
    """Dano extra de item: um dado; com `contra` (tipo de criatura), `tipoDano` ou `qtd` (até 2 dados)."""
    from app.engine.itens_golpe import TIPOS_CRIATURA

    return (e.get("dado") in {4, 6, 8} and _entre(e.get("qtd", 1), 1, EFEITO_MAX["dados_golpe"])
            and set(e.get("contra") or []) <= TIPOS_CRIATURA and e.get("tipoDano", "fogo") in TIPOS_DANO)


def _condicoes_ok(lista: object) -> bool:
    from app.engine.condicoes import CONDICOES

    return isinstance(lista, list) and bool(lista) and set(lista) <= set(CONDICOES)


# tipo -> (o campo próprio está certo?, a mensagem de erro). Sem `if` por tipo.
_CAMPO_DO_TIPO = {
    "salvaguarda": (lambda e: e.get("atributo") in {*ATTR_NAMES, "todas"}, "salvaguarda: atributo inválido"),
    "pericia": (lambda e: e.get("pericia") in SKILL_NAMES, "pericia: perícia inválida"),
    "vantagem_pericia": (lambda e: e.get("pericia") in SKILL_NAMES, "vantagem_pericia: perícia inválida"),
    "desvantagem_pericia": (lambda e: e.get("pericia") in SKILL_NAMES, "desvantagem_pericia: perícia inválida"),
    "resistencia": (lambda e: e.get("dano") in TIPOS_DANO | {"todos"}, "resistencia: tipo de dano inválido"),
    "imune_dano": (lambda e: e.get("dano") in TIPOS_DANO, "imune_dano: tipo de dano inválido"),
    "imune_condicao": (lambda e: _condicoes_ok(e.get("condicoes")), "imune_condicao: condições inválidas"),
    "dano_extra": (_dano_extra_ok, "dano_extra: dado 4, 6 ou 8; até 2 dados; contra tipo de criatura do bestiário"),
    "no_critico": (lambda e: e.get("dado") in {4, 6, 8} and _entre(e.get("qtd", 1), 1, EFEITO_MAX["dados_golpe"]),
                   "no_critico: dado 4, 6 ou 8 e até 2 dados"),
    "maldicao": (lambda e: _entre(e.get("custo_pv"), 1, EFEITO_MAX["custo_pv"]),
                 f"maldicao: custo_pv fora do limite (1 a {EFEITO_MAX['custo_pv']})"),
    "uso_por_missao": (lambda e: _entre(e.get("usos"), 1, EFEITO_MAX["usos"]), f"uso_por_missao: usos fora do limite (1 a {EFEITO_MAX['usos']})"),
    "revelar_mapa": (lambda e: _entre(e.get("usos"), 1, EFEITO_MAX["usos"]), f"revelar_mapa: usos fora do limite (1 a {EFEITO_MAX['usos']})"),
    "atributo_minimo": (lambda e: e.get("atributo") in ATTR_NAMES and e.get("valor") == EFEITO_MAX["atributo_minimo"],
                        f"atributo_minimo: atributo válido e valor {EFEITO_MAX['atributo_minimo']}"),
    "atributo_bonus": (lambda e: e.get("atributo") in ATTR_NAMES, "atributo_bonus: atributo inválido"),
    "reacao": (lambda e: _reacao_conhecida(e.get("reacao")), "reacao: reação desconhecida"),
}


def _reacao_conhecida(rid: object) -> bool:
    from app.engine.reacoes import REACOES

    return rid in REACOES


def _erro_do_tipo(tipo: object, efeito: dict) -> str | None:
    """O erro do campo próprio de cada tipo (atributo, perícia, dado, usos...)."""
    if tipo not in TIPOS_EFEITO:
        return f"tipo de efeito desconhecido: {tipo}"
    confere, mensagem = _CAMPO_DO_TIPO.get(str(tipo), (lambda e: True, ""))
    return None if confere(efeito) else mensagem


def _erros_do_uso(efeito: dict) -> list[str]:
    """O que um uso por missão faz, dentro dos tetos (CD até 17, até 6 dados, até 3 rodadas)."""
    erros = _erros_do_que_faz(efeito)
    tabela = efeito.get("tabela")
    if tabela is not None:
        if not (isinstance(tabela, list) and 2 <= len(tabela) <= EFEITO_MAX["tabela"]):
            return [*erros, f"uso: tabela de 2 a {EFEITO_MAX['tabela']} efeitos"]
        for linha in tabela:
            extras = set(linha) - CAMPOS_USO - {"descricao"} | ({"tabela"} & set(linha))
            erros.extend(_erros_do_que_faz(linha) + ([f"uso: campos desconhecidos na tabela: {sorted(extras)}"] if extras else []))
    return erros


def _erros_do_que_faz(efeito: dict) -> list[str]:
    from app.engine.condicoes import CONDICOES

    erros = []
    if "condicao" in efeito and efeito["condicao"] not in CONDICOES:
        erros.append("uso: condição desconhecida")
    if "tiraCondicao" in efeito and efeito["tiraCondicao"] not in CONDICOES:
        erros.append("uso: condição a tirar desconhecida")
    if ("condicao" in efeito or "dano" in efeito) and efeito.get("alvo") not in ALVOS_USO:
        erros.append("uso: alvo inválido (inimigo, inimigos ou proprio)")
    if "salvaguarda" in efeito and efeito["salvaguarda"] not in ATTR_NAMES:
        erros.append("uso: salvaguarda inválida")
    if "cd" in efeito and not _entre(efeito["cd"], 10, EFEITO_MAX["cd_item"]):
        erros.append(f"uso: CD fora do limite (10 a {EFEITO_MAX['cd_item']})")
    if "rodadas" in efeito and not _entre(efeito["rodadas"], 1, EFEITO_MAX["rodadas_item"]):
        erros.append(f"uso: rodadas fora do limite (1 a {EFEITO_MAX['rodadas_item']})")
    if "vidaTemp" in efeito and not _entre(efeito["vidaTemp"], 1, EFEITO_MAX["vida_temp"]):
        erros.append(f"uso: vida temporária fora do limite (1 a {EFEITO_MAX['vida_temp']})")
    erros.extend(_erros_de_dados(efeito))
    return erros


def _dados_ok(dados: object, lados: set[int], maximo: int) -> bool:
    return (isinstance(dados, list) and len(dados) in {2, 3} and _entre(dados[0], 1, maximo) and dados[1] in lados
            and _entre(dados[2] if len(dados) == 3 else 0, 0, 4))


def _erros_de_dados(efeito: dict) -> list[str]:
    erros = []
    dano = efeito.get("dano")
    if dano is not None and not _dados_ok(dano, {4, 6, 8, 10}, EFEITO_MAX["dados_item"]):
        erros.append("uso: dano [quantidade até 6, dado 4/6/8/10]")
    if dano is not None and efeito.get("tipoDano") not in TIPOS_DANO:
        erros.append("uso: tipo de dano inválido")
    if "cura" in efeito and not _dados_ok(efeito["cura"], {4, 8}, EFEITO_MAX["dados_cura"]):
        erros.append("uso: cura [até 4 dados de 4 ou 8, + até 4]")
    return erros


def _descrever_bonus(efeito: dict) -> str:
    if efeito["tipo"] == "salvaguarda":
        alvo = "todas as resistências" if efeito["atributo"] == "todas" else "resistência de " + ATTR_NAMES[efeito["atributo"]]
        return f"+{efeito['bonus']} em {alvo}"
    return f"+{efeito['bonus']} em {SKILL_NAMES[efeito['pericia']]}"


_DESCRICOES = {
    "ca": lambda e: f"+{e['bonus']} de defesa",
    "salvaguarda": _descrever_bonus,
    "pericia": _descrever_bonus,
    "vantagem_pericia": lambda e: f"vantagem em {SKILL_NAMES[e['pericia']]}",
    "desvantagem_pericia": lambda e: f"desvantagem em {SKILL_NAMES[e['pericia']]}",
    "resistencia": lambda e: "resistência a todo dano" if e["dano"] == "todos" else f"resistência a dano {e['dano']}",
    "bonus_ataque": lambda e: f"+{e['bonus']} " + ("no ataque das técnicas" if e.get("tecnica") else "nos ataques"),
    "iniciativa": lambda e: f"+{e['bonus']} na iniciativa",
    "dano_extra": lambda e: _descrever_dano_extra(e),
    "uso_por_missao": lambda e: e.get("descricao") or f"{plural(e['usos'], 'uso', 'usos')} por missão",
    "maldicao": lambda e: f"maldito: não sai; -{e['custo_pv']} PV por rodada de combate",
    "espaco_mochila": lambda e: f"+{e['bonus']} espaços na mochila",
    "revelar_mapa": lambda e: f"revela um lugar escondido do mapa ({e['usos']} por ato)",
    "bonus_dano": lambda e: f"+{e['bonus']} de dano" + (" à distância" if e.get("distancia") else ""),
    "passo_livre": lambda e: "troca de zona sem ataque de oportunidade",
    "visao_escuro": lambda e: "visão no escuro",
    "atributo_minimo": lambda e: f"{ATTR_NAMES[e['atributo']]} pelo menos {e['valor']}",
    "sem_critico": lambda e: "crítico contra você vira acerto normal",
    "fecha_feridas": lambda e: "estabiliza sozinho a 0 PV; dados de vida curam o dobro",
    "imune_condicao": lambda e: "imune a " + ", ".join(_nome_condicao(c) for c in e["condicoes"]),
    "imune_dano": lambda e: f"imune a dano {e['dano']}",
    "no_critico": lambda e: f"+{e.get('qtd', 1)}d{e['dado']} no crítico" + (" (e cura o mesmo)" if e.get("dreno") else ""),
    "ferida": lambda e: "o golpe abre uma ferida: o alvo não cura até o fim do combate",
    "reacao": lambda e: "reação: " + _nome_reacao(e["reacao"]),
    "ve_invisivel": lambda e: "vê o invisível",
    "desvia_ataques": lambda e: "quem ataca tem desvantagem até você ser atingido na rodada",
    "resiste_tecnicas": lambda e: "vantagem para sair de condição de técnica",
    "atributo_bonus": lambda e: f"+{e['bonus']} em {ATTR_NAMES[e['atributo']]} (até 20)",
}


def _nome_condicao(cid: str) -> str:
    from app.engine.condicoes import nome

    return nome(cid).lower()


def _nome_reacao(rid: str) -> str:
    from app.engine.reacoes import REACOES

    return str((REACOES.get(rid) or {}).get("nome") or rid)


def _descrever_dano_extra(e: dict) -> str:
    texto = f"+{e.get('qtd', 1)}d{e['dado']}" + (f" {e['tipoDano']}" if e.get("tipoDano") else "") + " de dano"
    texto += " contra " + ", ".join(e["contra"]) if e.get("contra") else ""
    texto += " contra o inimigo jurado" if e.get("jurado") else ""
    return texto + (" à distância" if e.get("distancia") else "")


def descrever_efeito(efeito: dict) -> str:
    descrever = _DESCRICOES.get(efeito["tipo"])
    return descrever(efeito) if descrever else efeito["tipo"]


def efeitos_equipados(world: dict | None, golpe: bool = False) -> list[tuple[str, dict]]:
    """(nome do item, efeito) de tudo que está equipado. Item no inventário não conta.

    golpe=True (cartão 298): das duas armas equipadas, só vale a que ataca na zona atual (combat.equipped_weapon)."""
    from app.engine.combat import equipped_weapon
    from app.engine.equipment import SLOT_NAMES, equipped_item

    lista = []
    arma_do_golpe = equipped_weapon(world, str((world or {}).get("zona") or "corpo")) if golpe else None
    for slot in SLOT_NAMES:
        item = equipped_item(world or {}, slot)
        if not item or (golpe and slot in {"arma", "distancia"} and item is not arma_do_golpe):
            continue
        nome = item["nome"]
        for artigo in ("um par de ", "uma ", "um "):
            nome = nome.removeprefix(artigo)
        for efeito in item.get("efeitos") or []:
            lista.append((nome, efeito))
    # Bônus de conjunto: calculados das peças vestidas agora (trocar peça liga/desliga na hora).
    from app.engine.equipment import bonus_de_conjunto

    lista.extend(bonus_de_conjunto(world or {}))
    # Consumíveis com efeito (SRD 5.2.1, Etapa 1): valem até o fim da missão.
    for temporario in (world or {}).get("efeitosTemporarios") or []:
        if isinstance(temporario, dict) and isinstance(temporario.get("efeito"), dict):
            lista.append((str(temporario.get("nome") or "poção"), temporario["efeito"]))
    return lista


def tem_efeito(world: dict | None, tipo: str) -> bool:
    return any(efeito["tipo"] == tipo for _nome, efeito in efeitos_equipados(world))


def bonus_dano(world: dict | None, distancia: bool) -> tuple[int, list[str]]:
    """Dano fixo dos itens no golpe com arma (teto +3 no total)."""
    total, notas = 0, []
    for nome, efeito in efeitos_equipados(world, golpe=True):
        if efeito["tipo"] == "bonus_dano" and (distancia or not efeito.get("distancia")):
            total += int(efeito["bonus"])
            notas.append(f"{nome} +{efeito['bonus']}")
    return min(total, EFEITO_MAX["bonus_dano"]), notas


def bonus_ataque_tecnica(world: dict | None) -> int:
    total = sum(int(e["bonus"]) for _n, e in efeitos_equipados(world) if e["tipo"] == "bonus_ataque" and e.get("tecnica"))
    return min(total, EFEITO_MAX["bonus_ataque"])


def atributos_com_itens(atributos: dict, world: dict | None) -> dict:
    """Atributos com os itens que fixam um mínimo (19); nunca abaixam nem passam de 20."""
    return atributos_e_origem(atributos, world)[0]


def atributos_e_origem(atributos: dict, world: dict | None) -> tuple[dict, dict[str, list[dict]]]:
    """Os atributos com itens e, por atributo, o que cada item mudou: {item, tipo, total, delta}.

    Primeiro os itens que fixam um mínimo, depois os que somam (até 20). Item que não muda nada fica fora da origem."""
    saida = dict(atributos or {})
    origem: dict[str, list[dict]] = {}
    efeitos = efeitos_equipados(world)
    for tipo in ("atributo_minimo", "atributo_bonus"):
        for nome, efeito in efeitos:
            if efeito["tipo"] != tipo:
                continue
            chave = efeito["atributo"]
            atual = int(saida.get(chave, 10))
            alvo = int(efeito["valor"]) if tipo == "atributo_minimo" else min(20, atual + int(efeito["bonus"]))
            saida[chave] = max(atual, alvo)
            if alvo > atual:
                origem.setdefault(chave, []).append(
                    {"item": _sem_artigo(nome), "tipo": tipo, "total": alvo, "delta": alvo - atual})
    return saida, origem


def _sem_artigo(nome: str) -> str:
    """"as Manoplas do Ogro" -> "Manoplas do Ogro" (efeitos_equipados já tira o "um" e o "uma")."""
    artigo, _espaco, resto = nome.partition(" ")
    return resto if resto and artigo in {"o", "a", "os", "as"} else nome


def aplicar_temporarios(world: dict, nome: str, efeitos: list[dict]) -> list[str]:
    """Efeitos de um consumível, até o fim da missão. O mesmo consumível não acumula."""
    atuais = [t for t in world.get("efeitosTemporarios") or [] if isinstance(t, dict) and t.get("nome") != nome]
    world["efeitosTemporarios"] = atuais + [{"nome": nome, "efeito": dict(e)} for e in efeitos]
    return [f"{nome}: {descrever_efeito(e)} até o fim da missão." for e in efeitos]


def _veste_armadura(world: dict | None) -> bool:
    from app.engine.equipment import equipped_item

    return bool(equipped_item(world or {}, "armadura") or equipped_item(world or {}, "escudo"))


def bonus_ca(world: dict | None) -> tuple[int, list[str]]:
    total, notas = 0, []
    sem_armadura = not _veste_armadura(world)
    for nome, efeito in efeitos_equipados(world):
        if efeito["tipo"] == "ca" and (sem_armadura or not efeito.get("semArmadura")):
            total += efeito["bonus"]
            notas.append(f"{nome} +{efeito['bonus']}")
    return total, notas


def bonus_teste(world: dict | None, *, kind: str, ability: str, skill: str = "") -> tuple[int, bool, bool, list[str]]:
    """Soma dos efeitos de equipamento num teste (perícia, salvaguarda)."""
    flat, vantagem, desvantagem, notas = 0, False, False, []
    for nome, efeito in efeitos_equipados(world, golpe=kind == "ataque"):
        tipo = efeito["tipo"]
        if tipo == "salvaguarda" and kind == "salvaguarda" and efeito["atributo"] in {"todas", ability}:
            flat += efeito["bonus"]
            notas.append(f"{nome} +{efeito['bonus']}")
        elif tipo == "pericia" and skill and efeito["pericia"] == skill:
            flat += efeito["bonus"]
            notas.append(f"{nome} +{efeito['bonus']}")
        elif tipo == "vantagem_pericia" and skill and efeito["pericia"] == skill:
            vantagem = True
            notas.append(f"{nome}: vantagem")
        elif tipo == "desvantagem_pericia" and skill and efeito["pericia"] == skill:
            desvantagem = True
            notas.append(f"{nome}: desvantagem")
        elif tipo == "bonus_ataque" and kind == "ataque" and not efeito.get("tecnica"):
            flat += efeito["bonus"]
            notas.append(f"{nome} +{efeito['bonus']}")
    return flat, vantagem, desvantagem, notas


def dano_extra_itens(world: dict | None) -> list[tuple[int, str]]:
    """(lados do dado, rótulo) de cada dano extra equipado."""
    return [(int(efeito["dado"]), f"{nome} 1d{efeito['dado']}") for nome, efeito in efeitos_equipados(world, golpe=True)
            if efeito["tipo"] == "dano_extra" and not set(efeito) & {"contra", "tipoDano", "qtd"}]


def custo_maldicao(world: dict | None) -> tuple[int, list[str]]:
    """PV perdidos por rodada de combate pelos itens malditos equipados."""
    total, nomes = 0, []
    for nome, efeito in efeitos_equipados(world):
        if efeito["tipo"] == "maldicao":
            total += int(efeito["custo_pv"])
            nomes.append(nome)
    return total, nomes


def item_maldito(item: dict | None) -> bool:
    return any((efeito or {}).get("tipo") == "maldicao" for efeito in (item or {}).get("efeitos") or [])


def bonus_iniciativa(world: dict | None) -> tuple[int, list[str]]:
    """Soma dos efeitos de iniciativa equipados (com teto: nenhum item passa de +2 no total)."""
    total, notas = 0, []
    for nome, efeito in efeitos_equipados(world):
        if efeito["tipo"] == "iniciativa":
            total += int(efeito["bonus"])
            notas.append(f"{nome} +{efeito['bonus']}")
    return min(total, EFEITO_MAX["iniciativa"]), notas


def espaco_extra(world: dict | None) -> int:
    return sum(int(efeito["bonus"]) for _nome, efeito in efeitos_equipados(world) if efeito["tipo"] == "espaco_mochila")


def capacidade_mochila(base: int | None, world: dict | None) -> int | None:
    """Capacidade com os itens de espaço. Mochila sem limite (None) continua sem limite."""
    return None if base is None else base + espaco_extra(world)


def usar_efeito_item(world: dict, sheet: dict, item_id: str, tipo: str) -> tuple[bool, str]:
    """Gasta um uso de item: uso_por_missao (por missão) ou revelar_mapa (por roteiro, isto é, por ato)."""
    from app.engine import usos
    from app.engine.equipment import EQUIPMENT

    item = EQUIPMENT.get(item_id) or {}
    efeito = next((e for e in item.get("efeitos") or [] if e.get("tipo") == tipo), None)
    if efeito is None:
        return False, "Esse item não tem esse efeito."
    equipados = (world.get("equipados") or {}).values()
    if not any(isinstance(entry, dict) and entry.get("id") == item_id for entry in equipados):
        return False, "O item precisa estar equipado."
    chave = f"item:{item_id}:{tipo}"
    if tipo == "revelar_mapa":
        chave += ":" + str(world.get("roteiroId") or "")
    if not usos.gastar(world, sheet, chave, int(efeito["usos"]), "missao"):
        return False, f"{item['nome']}: sem usos agora."
    return True, f"{item['nome']}: {descrever_efeito(efeito)}."


def resistencias(world: dict | None) -> set[str]:
    """Tipos de dano resistidos; "todos" (Poção da Pele de Pedra) vale por todos."""
    tipos = {efeito["dano"] for _nome, efeito in efeitos_equipados(world) if efeito["tipo"] == "resistencia"}
    return set(TIPOS_DANO) if "todos" in tipos else tipos


def imunidades(world: dict | None) -> set[str]:
    return {efeito["dano"] for _nome, efeito in efeitos_equipados(world) if efeito["tipo"] == "imune_dano"}


def imune_a_condicao(world: dict | None, cid: str) -> bool:
    return any(cid in efeito["condicoes"] for _nome, efeito in efeitos_equipados(world) if efeito["tipo"] == "imune_condicao")
