"""Habilidades (Etapa 3 do plano de poderes, nomes aprovados em docs/poderes.md).

Sem custo de PE. Ficam na ficha em sheet["habilidades"] (ids neutros, que descrevem a função).
Vêm da classe, da subclasse, do nível e do kit do arquétipo (Etapas 5 e 6). Brado de Ferro e
Ordem de Marcha só valem na campanha em grupo.
"""

from __future__ import annotations

HABILIDADES: dict[str, dict] = {
    "contra_ataque": {
        "nome": "Resposta de Aço", "origem": "neutro: arma",
        "regra": "Reação: quando um inimigo erra você, ataque imediato com desvantagem.",
        "comoUsar": "Dispara sozinha (uma reação por rodada).", "reacao": "contra_ataque",
    },
    "golpe_carregado": {
        "nome": "Golpe Pleno", "origem": "neutro: corpo",
        "regra": "Gasta a rodada carregando; o primeiro acerto da rodada seguinte causa dano dobrado.",
        "comoUsar": "Escreva \"carrego o golpe\" e ataque na rodada seguinte.",
    },
    "ataque_furtivo": {
        "nome": "Lâmina na Sombra", "origem": "neutro",
        "regra": "+2d6 de dano no primeiro acerto quando o alvo não percebeu você (escondido ou não visto).",
        "comoUsar": "Ataque escondido ou sem ser visto.",
    },
    "provocar": {
        "nome": "Brado de Ferro", "origem": "neutro",
        "regra": "Na campanha: os inimigos da sua frente ficam Provocados por 1 rodada e só atacam você.",
        "comoUsar": "Escreva \"brado de ferro\" na campanha em grupo.", "campanha": True,
    },
    "comando": {
        "nome": "Ordem de Marcha", "origem": "neutro",
        "regra": "Na campanha: um aliado ganha vantagem no próximo teste.",
        "comoUsar": "Escreva \"ordem de marcha para <nome do aliado>\".", "campanha": True,
    },
    "combo": {
        "nome": "Corrente de Golpes", "origem": "neutro",
        "regra": "Cada acerto seguido dá +1 no próximo ataque (até +3); um erro zera.",
        "comoUsar": "Automática nos ataques.",
    },
    "ler_adversario": {
        "nome": "Olho de Mestre", "origem": "neutro",
        "regra": "Teste de Percepção (CD 10 + ataque do inimigo): revela resistências, fraquezas e o próximo golpe dele.",
        "comoUsar": "Escreva \"olho de mestre\" ou \"estudo o inimigo\". Uma vez por inimigo.",
    },
    "fuga": {
        "nome": "Pés de Corredor", "origem": "Rasgo",
        "regra": "Trocar de zona nunca provoca ataque de oportunidade; vantagem nos testes para fugir.",
        "comoUsar": "Automática ao se mover ou fugir.",
    },
    "labia": {
        "nome": "Língua de Mercador", "origem": "Véspera",
        "regra": "Vantagem em Persuasão e Enganação quando há dinheiro na conversa (Runas, pagamento, negócio).",
        "comoUsar": "Fale de dinheiro ao convencer.",
    },
    "deducao": {
        "nome": "Fio da Meada", "origem": "neutro",
        "regra": "Com duas pistas de alguém já achadas, revela uma terceira. Uma vez por pessoa na missão.",
        "comoUsar": "Escreva \"fio da meada\" ou \"junto as pistas\".",
    },
    # Criação livre, Fase 3 (anti-magia): a habilidade do Quebra-Encanto. Não gasta PE, então serve ao Nulo.
    "desfazer": {
        "nome": "Corte que Desfaz", "origem": "neutro",
        "regra": "+1d6 de dano contra quem usa técnicas (conjuradores, ecos, herói com Via no duelo). "
                 "No começo da sua vez, corta cada condição que veio de técnica: teste de Força contra a CD dela; no sucesso, ela sai.",
        "comoUsar": "Automática nos ataques e no começo da sua vez.",
    },
    # Referências Fase 3 (Fase C7): seis habilidades sem custo de PE.
    "esquiva_instinto": {
        "nome": "Esquiva por Instinto", "origem": "neutro: corpo",
        "regra": "Reação: quando um ataque inimigo acerta você, o dano cai pela metade.",
        "comoUsar": "Dispara sozinha (uma reação por rodada).", "reacao": "esquiva_instinto",
    },
    "segundo_folego": {
        "nome": "Segundo Fôlego", "origem": "neutro: corpo",
        "regra": "Recupera 1d10 + nível de PV. Uma vez por descanso longo; em combate, gasta a sua vez.",
        "comoUsar": "Escreva \"segundo fôlego\" ou \"recupero o fôlego\".",
    },
    "teimosia": {
        "nome": "Teimosia do Vivo", "origem": "neutro",
        "regra": "Quando cairia a 0 PV, fica com 1 PV. Uma vez por descanso longo.",
        "comoUsar": "Automática.",
    },
    "faro": {
        "nome": "Faro de Rastro", "origem": "neutro",
        "regra": "Vantagem em Sobrevivência, Percepção e Investigação para seguir rastros, pegadas e trilhas.",
        "comoUsar": "Fale do rastro ao procurar (\"sigo as pegadas\").",
    },
    "golpe_no_folego": {
        "nome": "Golpe no Fôlego", "origem": "neutro: corpo",
        "regra": "No primeiro acerto do ataque, o alvo faz salvaguarda de Vigor (CD 8 + proficiência + atributo do ataque) "
                 "ou fica Atordoado: perde a próxima ação e quem o ataca tem vantagem. Uma vez por missão.",
        "comoUsar": "Escreva \"golpe no fôlego\" ao atacar.",
    },
    "mira_paciente": {
        "nome": "Mira Paciente", "origem": "neutro: arma",
        "regra": "Gasta a rodada mirando; o próximo ataque à distância tem vantagem e +2 no dano.",
        "comoUsar": "Escreva \"mira paciente\" e ataque à distância na rodada seguinte.",
    },
}


def da_ficha(sheet: dict | None) -> list[str]:
    """Gravadas na ficha + as que vêm da subclasse e do kit do arquétipo (app/poderes_mundo.py)."""
    from app.poderes_mundo import poderes_da_ficha

    return [h for h in poderes_da_ficha(sheet)["habilidade"] if h in HABILIDADES]


def tem(sheet: dict | None, hid: str) -> bool:
    return hid in da_ficha(sheet)


def conceder(sheet: dict, hid: str) -> bool:
    if hid not in HABILIDADES or hid in (sheet.get("habilidades") or []):
        return False
    sheet["habilidades"] = [*(sheet.get("habilidades") or []), hid]
    return True


def publicas(sheet: dict | None) -> list[dict]:
    return [{"id": h, **{k: v for k, v in HABILIDADES[h].items() if k in {"nome", "origem", "regra", "comoUsar"}}}
            for h in da_ficha(sheet)]
