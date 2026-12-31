"""Reações: ação fora da vez disparada por um evento (Etapa 0 do plano de poderes).

Uma por rodada (world["reacaoUsada"], zerada a cada ação do jogador). O motor dispara sozinho
quando a reação muda o resultado; o jogador não precisa declarar no meio do turno do inimigo.

Eventos:
- "ao_ser_atingido": um ataque inimigo acertaria o herói
- "inimigo_errou":   um ataque inimigo errou o herói
- "ao_ser_ferido":   um golpe inimigo tirou vida do herói (Lote M2)
- "inimigo_especial": um inimigo vai usar a ação especial (Lote M4)

Efeitos:
- {"tipo": "bonus_ca", "valor": int}          +valor na CA contra esse ataque (só dispara se vira erro)
- {"tipo": "contra_ataque", "desvantagem": bool}  ataque imediato com a arma
- {"tipo": "erra", ...}                          o ataque erra (previsão de ataque)
- {"tipo": "metade_dano"}                        o golpe entra com metade do dano (Esquiva por Instinto)
- {"tipo": "revide"}                             2d10 de fogo em quem feriu (Revide do Rancor, Lote M2)
- {"tipo": "engolir"}                            Vigor ou a ação especial não sai (Palavra Engolida, Lote M4)

De onde vêm: sheet["reacoes"] (habilidades, linhagem) e técnicas preparadas de modo "reacao" e pergaminhos de reação já lidos.
O conteúdo (Escudo de Tinta, Resposta de Aço, Marca de Linhagem) entra nas Etapas 1 a 3.
"""

from __future__ import annotations

from app.engine import pergaminhos
from app.engine.tipos import como_dict, pe_atual

EVENTOS = ("ao_ser_atingido", "inimigo_errou", "ao_ser_ferido", "inimigo_especial")
TIPOS = ("bonus_ca", "contra_ataque", "erra", "metade_dano", "revide", "engolir")

# id -> {"nome", "evento", "efeito", "custoPe" (opcional), "usos" (opcional: {"limite", "periodo"})}
REACOES: dict[str, dict] = {
    # Escudo de Tinta (magia, Etapa 2): parede pintada no ar no último instante.
    "barreira": {"nome": "Escudo de Tinta", "evento": "ao_ser_atingido", "efeito": {"tipo": "bonus_ca", "valor": 5}, "custoPe": 2},
    # Resposta de Aço (habilidade, Etapa 3): contra-ataque com desvantagem.
    "contra_ataque": {"nome": "Resposta de Aço", "evento": "inimigo_errou", "efeito": {"tipo": "contra_ataque", "desvantagem": True}},
    # Marca de Linhagem (fonte de poder): prevê um ataque por missão.
    "prever_ataque": {"nome": "Marca de Linhagem", "evento": "ao_ser_atingido", "efeito": {"tipo": "erra"},
                      "usos": {"limite": 1, "periodo": "missao"}},
    # Esquiva por Instinto (habilidade, Fase C7): o golpe acerta, mas entra pela metade.
    "esquiva_instinto": {"nome": "Esquiva por Instinto", "evento": "ao_ser_atingido", "efeito": {"tipo": "metade_dano"}},
    # Itens raros (SRD 5.2.1, Etapa 1, Parte 2): a reação vem do item equipado (efeito "reacao").
    # Escudo Apara-Flechas: +2 na CA só quando o golpe vem de longe (você fora do corpo a corpo).
    "apara_flechas": {"nome": "Escudo Apara-Flechas", "evento": "ao_ser_atingido", "efeito": {"tipo": "bonus_ca", "valor": 2},
                      "soLonge": True},
    # Anel da Esquiva: três vezes por missão, o golpe entra pela metade.
    "esquiva_anel": {"nome": "Anel da Esquiva", "evento": "ao_ser_atingido", "efeito": {"tipo": "metade_dano"},
                     "usos": {"limite": 3, "periodo": "missao"}},
    # Lendários (Parte 4): Anel do Encanto Devolvido e Pedra de Órbita da Absorção Maior. Só contra quem usa
    # técnicas (app/engine/antimagia.usa_tecnicas), três vezes por missão, o golpe entra pela metade.
    "encanto_devolvido": {"nome": "Encanto Devolvido", "evento": "ao_ser_atingido", "efeito": {"tipo": "metade_dano"},
                          "usos": {"limite": 3, "periodo": "missao"}, "soTecnica": True},
    # Revide do Rancor (SRD 5.2.1, Etapa 4, Lote M2, hellish-rebuke): o golpe te fere e o fogo volta em quem bateu.
    "revide": {"nome": "Revide do Rancor", "evento": "ao_ser_ferido", "efeito": {"tipo": "revide"}, "custoPe": 2},
    # Palavra Engolida (Lote M4, counterspell): só contra quem usa técnicas (app/engine/magias_m4.engolir).
    "engolir": {"nome": "Palavra Engolida", "evento": "inimigo_especial", "efeito": {"tipo": "engolir"}, "custoPe": 5,
                "soTecnica": True},
}


def validar(reacao: dict) -> list[str]:
    from app.engine.usos import PERIODOS

    erros = []
    if reacao.get("evento") not in EVENTOS:
        erros.append("evento inválido")
    efeito = reacao.get("efeito") or {}
    if efeito.get("tipo") not in TIPOS:
        erros.append("efeito inválido")
    if efeito.get("tipo") == "bonus_ca" and not 1 <= int(efeito.get("valor") or 0) <= 5:
        erros.append("bonus_ca fora do limite (1 a 5)")
    usos = reacao.get("usos")
    if usos and usos.get("periodo") not in PERIODOS:
        erros.append("usos inválidos")
    return erros


def conhecidas(sheet: dict, world: dict | None = None) -> list[tuple[str, dict]]:
    """(chave de uso, definição) das reações do herói, na ordem: ficha, técnicas do deck, itens equipados."""
    from app.techniques import TECNICAS, citaveis

    from app.engine.fontes import FONTES, fontes_da_ficha

    saida = []
    for fonte in fontes_da_ficha(sheet):
        rid = FONTES[fonte].get("reacao")
        if rid in REACOES:
            saida.append((rid, {**REACOES[rid], "id": rid}))
    from app.engine.habilidades import HABILIDADES, da_ficha

    for hid in da_ficha(sheet):
        rid = HABILIDADES[hid].get("reacao")
        if rid in REACOES:
            saida.append((rid, {**REACOES[rid], "id": rid}))
    for rid in sheet.get("reacoes") or []:
        if rid in REACOES:
            saida.append((rid, {**REACOES[rid], "id": rid}))
    # Pergaminho de reação já lido (app/engine/pergaminhos.py): antes do deck, porque não custa PE.
    saida.extend(pergaminhos.reacoes_prontas(world))
    # Nota 91 (cartão 364): as técnicas de reação do deck único (deck + Árvore acesa, `citaveis`), as mesmas que o motor
    # conjura na missão. Lendo só o deck preparado, o Escudo de Tinta aprendido na Árvore ou dado na criação (o deck
    # inicial põe ataque e cura antes) nunca disparava.
    for tid in citaveis(sheet):
        tecnica = como_dict(TECNICAS.get(tid))
        rid = (tecnica.get("efeito") or {}).get("reacao")
        if tecnica.get("modo") == "reacao" and rid in REACOES:
            definicao = {**REACOES[rid], "id": rid, "nome": tecnica["nome"]}
            if tecnica.get("usos"):
                definicao["usos"] = tecnica["usos"]
            saida.append((tid, definicao))
    from app.engine.effects import efeitos_equipados

    for _nome, efeito in efeitos_equipados(world):
        if efeito["tipo"] == "reacao" and efeito.get("reacao") in REACOES:
            saida.append((efeito["reacao"], {**REACOES[efeito["reacao"]], "id": efeito["reacao"]}))
    return saida


def disponivel(world: dict, sheet: dict, evento: str, *, tipo: str | None = None,
               now: int | None = None, atacante: dict | None = None) -> tuple[str, dict] | None:
    """Primeira reação do evento que pode ser paga agora (PE e usos), ou None.

    `tipo`: só reações desse efeito. Sem tipo, metade_dano fica de fora: ela dispara depois do dano rolado.
    `atacante`: quem ataca; reação `soTecnica` só vale contra quem usa técnicas."""
    return next(iter(disponiveis(world, sheet, evento, tipo=tipo, now=now, atacante=atacante)), None)


def disponiveis(world: dict, sheet: dict, evento: str, *, tipo: str | None = None,
                now: int | None = None, atacante: dict | None = None) -> list[tuple[str, dict]]:
    """Todas as reações do evento que podem ser pagas agora, na ordem de `conhecidas` (as regras de `disponivel`).

    Nota 91 (cartão 364): quem escolhe entre elas é quem sabe o resultado. No acerto do inimigo, a primeira da lista
    podia ser uma que não basta (o Apara-Flechas, +2) e tapava o Escudo de Tinta (+5) que evitaria o golpe."""
    from app.engine import antimagia, turno, usos

    if turno.usado(world, "reacao"):
        return []
    saida = []
    pe = pe_atual(world)
    perto = str(world.get("zona") or "corpo") == "corpo"
    for chave, definicao in conhecidas(sheet, world):
        if definicao.get("evento") != evento or (definicao.get("soLonge") and perto):
            continue
        if definicao.get("soTecnica") and not antimagia.usa_tecnicas(atacante):
            continue
        tipo_def = (definicao.get("efeito") or {}).get("tipo")
        if (tipo and tipo_def != tipo) or (not tipo and tipo_def == "metade_dano"):
            continue
        if int(definicao.get("custoPe") or 0) > pe:
            continue
        limite = definicao.get("usos")
        if limite and usos.restantes(world, sheet, "reacao:" + chave, limite["limite"], limite["periodo"], now=now) <= 0:
            continue
        saida.append((chave, definicao))
    return saida


def pagar(world: dict, sheet: dict, chave: str, definicao: dict, *, now: int | None = None) -> int:
    """Marca a reação da rodada, gasta usos e devolve o custo em PE (quem chama desconta o PE)."""
    from app.engine import turno, usos

    turno.gastar(world, "reacao", definicao.get("nome") or chave)
    pergaminhos.reacao_disparou(world, chave)
    limite = definicao.get("usos")
    if limite:
        usos.gastar(world, sheet, "reacao:" + chave, limite["limite"], limite["periodo"], now=now)
    return int(definicao.get("custoPe") or 0)
