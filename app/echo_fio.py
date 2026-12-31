"""Cartão 291: a consequência tardia nomeada — o jogo diz qual escolha antiga causou o efeito de agora.

O ECHO já guarda o fio: cada consequência persistente (Fase D) traz ``origem_escolha``, o ``dedup`` da escolha
(Fase A) que a causou. Este módulo só lê esse fio e escreve a linha "Porque você …": quem nomeia a escolha é o
dado do ECHO, nunca o narrador. Sem escolha de origem gravada (o encerramento da Guarda, que vem da confiança
somada, ou um save antigo), não há linha: o jogo não adivinha a causa.

As linhas ficam em ``world["ecosTardios"]`` (protegido da IA). Dali vão ao fechamento da missão
(``escolhas.eco``: tela de recompensas e ganhos da conclusão) e ao Diário (``diario_guilda``, como decisão).
"""

from __future__ import annotations

import re

CAMPO = "ecosTardios"
TETO = 6

# O que a escolha foi, dito ao jogador: (com alvo, sem alvo). "{a}" é o alvo ou a vítima gravados na escolha.
ATOS = {
    "furto": ("furtou {a}", "cometeu um furto"),
    "roubo": ("roubou {a}", "cometeu um roubo"),
    "homicidio": ("matou {a}", "matou alguém"),
    "vandalismo": ("depredou o que era de {a}", "depredou o lugar"),
    "agressao": ("agrediu {a}", "agrediu alguém"),
    "matar": ("derrubou {a}", "derrubou um inimigo"),
    "vencer_rendido": ("fez {a} se render", "fez um inimigo se render"),
    "poupar": ("poupou {a}", "poupou um inimigo"),
    "ataque": ("atacou {a}", "atacou alguém"),
    "ameaca": ("ameaçou {a}", "fez uma ameaça"),
    "mentira": ("mentiu para {a}", "contou uma mentira"),
    "persuasao": ("convenceu {a}", "convenceu alguém"),
    "entrega": ("entregou algo a {a}", "entregou algo"),
    "pegar": ("tomou algo de {a}", "pegou algo"),
    "desmascarar": ("desmascarou {a}", "desmascarou alguém"),
    "ajuda": ("ajudou {a}", "ajudou alguém"),
    "promessa": ("fez uma promessa a {a}", "fez uma promessa"),
    "acusacao": ("acusou {a}", "fez uma acusação"),
    "traicao": ("traiu {a}", "traiu alguém"),
}
TENTATIVAS = {"ataque": "tentou atacar", "ameaca": "tentou ameaçar", "mentira": "tentou enganar",
              "persuasao": "tentou convencer"}

# O efeito de agora, pela reação da facção (echo.CONSEQUENCIAS), dito ao jogador. Fora daqui vale a descrição gravada.
EFEITOS = {
    "guarda_vespera:investigar": "a Guarda de Véspera passou a investigar o caso",
    "guarda_vespera:perseguir": "a Guarda de Véspera pôs você na lista de procurados",
    "guarda_vespera:reconhecer": "a Guarda de Véspera reconhece você",
    "fiel_da_balanca:oferecer_recompensa_por_informacao": "a Fiel da Balança oferece recompensa por informações",
    "fiel_da_balanca:ameacar": "a Fiel da Balança mandou avisar que você vai pagar pelo prejuízo",
    "fiel_da_balanca:oferecer_negocio": "a Fiel da Balança quer fazer negócio com você",
    "povo_de_vespera:desconfiar": "o povo de Véspera comenta o caso e desconfia de estranhos",
    "povo_de_vespera:hostilizar": "o povo de Véspera hostiliza você",
    "povo_de_vespera:acolher": "o povo de Véspera acolhe você com gratidão",
    "ordem_do_limiar:desconfiar": "a Ordem do Limiar desconfia de você",
    "ordem_do_limiar:afastar": "a Ordem do Limiar afasta você das decisões",
    "ordem_do_limiar:confiar": "a Ordem do Limiar confia em você",
    "ordem_do_limiar:recrutar": "a Ordem do Limiar quer você entre os seus",
}


def ato(escolha: dict) -> str:
    """A escolha no passado, na segunda pessoa: "poupou o Capanga", "tentou ameaçar Bento"."""
    tipo = str(escolha.get("tipo") or "")
    quem = str(escolha.get("vitima") or escolha.get("alvo") or "").strip()
    if escolha.get("estado") == "tentativa_falhou" and tipo in TENTATIVAS:
        return f"{TENTATIVAS[tipo]} {quem}".strip()
    com, sem = ATOS.get(tipo, ("", "fez uma escolha"))
    return com.format(a=quem) if quem and com else sem


def _efeito(consequencia: dict) -> str:
    efeito = EFEITOS.get(str(consequencia.get("origemReacao") or consequencia.get("origem_reacao") or ""))
    if efeito:
        return efeito
    texto = str(consequencia.get("descricao") or "").strip().rstrip(".")
    return texto[:1].lower() + texto[1:]


def linha(escolha: dict, consequencia: dict, *, missao: str = "", quem: str = "") -> str:
    """ "Porque você furtou Mercador Ilário em «O Sal de Véspera», a Guarda de Véspera pôs você na lista…".
    Na mesa, ``quem`` é o nome do herói (a linha vai ao registro de todos): "Porque Lia furtou…, … pôs Lia na lista…"."""
    onde = f" em «{missao}»" if missao else ""
    efeito = _efeito(consequencia)
    if quem:
        efeito = re.sub(r"\bvocê\b", quem, efeito)
    return f"Porque {quem or 'você'} {ato(escolha)}{onde}, {efeito}."


def _titulo(store, escolha: dict, saga_id: str, user_id: str) -> str:
    """O nome da missão de origem, só quando a escolha veio de outra missão (e ela ainda existe)."""
    origem = str(escolha.get("sagaId") or "")
    if not origem or origem == saga_id or origem.startswith("grupo:"):
        return ""
    return store.saga_title(user_id, origem)


def anotar(store, world: dict, *, user_id: str, character_id: str, saga_id: str, consequencias: list[dict],
           quem: str = "") -> list[str]:
    """Grava em ``world`` as linhas das consequências novas deste turno que têm escolha de origem. Devolve as novas."""
    novas: list[str] = []
    ja = {str(e.get("texto")) for e in world.get(CAMPO) or [] if isinstance(e, dict)}
    for consequencia in consequencias or []:
        origem = str(consequencia.get("origem_escolha") or "")
        if not origem or consequencia.get("estado") == "encerrada":
            continue
        achadas = store.echo_choices_by_dedup(character_id, origem)
        if not achadas:
            continue
        escolha = achadas[-1]
        # Duas missões com o mesmo ato no mesmo turno: o ato é o mesmo, mas a missão de origem fica sem nome.
        unica = len({e.get("sagaId") for e in achadas}) == 1
        texto = linha(escolha, consequencia, missao=_titulo(store, escolha, saga_id, user_id) if unica else "", quem=quem)
        if texto in ja:
            continue
        ja.add(texto)
        novas.append(texto)
    if novas:
        world[CAMPO] = [*(world.get(CAMPO) or []), *({"texto": t} for t in novas)][-TETO:]
    return novas


def linhas(world: dict | None) -> list[str]:
    """As linhas "Porque você …" já anotadas nesta missão, na ordem em que aconteceram."""
    if not isinstance(world, dict):
        return []
    return [str(e["texto"]) for e in world.get(CAMPO) or [] if isinstance(e, dict) and e.get("texto")]
