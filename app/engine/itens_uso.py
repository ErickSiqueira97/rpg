"""Uso de item equipado com `uso_por_missao` (SRD 5.2.1, Etapa 1): o motor resolve, o narrador conta.

O jogador cita o item numa ação ("uso a varinha", "sopro a flauta"). O motor confere que o item está
equipado, gasta um uso da missão e aplica o que o efeito diz, sem `if` por item:

- `condicao` + `alvo` (inimigo, inimigos ou proprio), `cd`, `salvaguarda` e `rodadas`: o alvo testa contra a CD
  do item; falhou, fica com a condição (as condições do registro de app/engine/condicoes.py);
- `dano` [quantidade, dado] + `tipoDano`: o alvo testa; falhou, leva o dano todo; passou, a metade;
- `pe`: recupera PE como o Elixir de Bronze;
- `tiraCondicao`: tira a condição do alvo (Invisível dos inimigos, Contido de quem usa);
- `empurra`: o inimigo da frente vai para longe do corpo a corpo;
- `eco` (o nome do aliado): chama um aliado com os números do Eco Invocado (3 rodadas, +4, 1d8 + 2);
- sem nada disso, o uso é um fato de cena: a linha vai para o narrador como fato travado.

Os números ficam no teto do catálogo (CD até 17, até 6 dados, até 3 rodadas; app/engine/effects.py).
"""

from __future__ import annotations

import re

from app.engine import condicoes as cond
from app.engine import usos
from app.engine.rng import anotar, roll_d20, roll_die, roller

VERBOS = r"\b(uso|usar|ativo|aciono|lanco|sopro|toco|jogo|abro|aponto|ergo|acendo|chamo|solto|giro|leio|quebro)\b"
SALVAGUARDA_PADRAO = "essencia"
ECO = {"rodadas": 3, "ataque": 4, "dado": 8, "danoMod": 2}  # os números do Eco Invocado (app/engine/fontes.py)


def _fold(texto: str) -> str:
    from app.engine.acao_comum import _fold as dobrar

    return dobrar(texto)


def _nome_limpo(nome: str) -> str:
    for artigo in ("um par de ", "uma ", "um ", "o ", "a ", "os ", "as "):
        nome = nome.removeprefix(artigo)
    return nome


def _itens_com_uso(world: dict) -> list[tuple[dict, dict]]:
    """(item, efeito de uso) de cada peça equipada que tem uso por missão com nome citável."""
    from app.engine.equipment import SLOT_NAMES, equipped_item

    saida = []
    for slot in SLOT_NAMES:
        item = equipped_item(world, slot)
        efeito = next((e for e in (item or {}).get("efeitos") or [] if e.get("tipo") == "uso_por_missao"), None)
        if item and efeito:
            saida.append((item, efeito))
    return saida


def item_citado(world: dict, folded: str) -> tuple[dict, dict] | None:
    """O item equipado que a ação cita: o nome inteiro, ou a primeira palavra dele junto de um verbo de uso."""
    if not re.search(VERBOS, folded):
        return None
    candidatos = _itens_com_uso(world)
    for item, efeito in candidatos:
        if _fold(_nome_limpo(item["nome"])) in folded:
            return item, efeito
    for item, efeito in candidatos:
        primeira = _fold(_nome_limpo(item["nome"])).split()[0]
        if re.search(rf"\b{re.escape(primeira)}\b", folded):
            return item, efeito
    return None


def _alvos(world: dict, alvo: str) -> list[dict]:
    from app.engine.acao_comum import _active_enemies

    if alvo == "proprio":
        return [world]
    inimigos = _active_enemies(world)
    return inimigos if alvo == "inimigos" else inimigos[:1]


def _salva(alvo: dict, efeito: dict, seed: str) -> tuple[bool, str]:
    from app.engine.combat import enemy_save_bonus

    atributo = str(efeito.get("salvaguarda") or SALVAGUARDA_PADRAO)
    cd = int(efeito.get("cd") or 13)
    anotar(seed, nome=str(alvo.get("nome") or "o alvo"))
    _d, usado, _m = roll_d20(roller(seed), False, False)
    total = usado + enemy_save_bonus(alvo, atributo)
    return total >= cd, f"{usado} + {total - usado} = {total} vs CD {cd}"


def _no_alvo(alvo: dict, efeito: dict, seed: str) -> str:
    """Condição e dano num inimigo, com a salvaguarda dele."""
    from app.engine.combat import apply_resistance

    nome = str(alvo.get("nome") or "o alvo")
    passou, conta = _salva(alvo, efeito, seed)
    partes = []
    if efeito.get("dano"):
        qtd, lados = (int(v) for v in efeito["dano"])
        dano = sum(roll_die(roller(seed + "|dano"), lados) for _ in range(qtd))
        dano = apply_resistance(dano // 2 if passou else dano, str(efeito["tipoDano"]), alvo)
        alvo["vida"] = max(0, int(alvo.get("vida") or 0) - dano)
        partes.append(f"{dano} de dano {efeito['tipoDano']}")
    if efeito.get("condicao") and not passou:
        rodadas = int(efeito.get("rodadas") or 1)
        cond.aplicar(alvo, efeito["condicao"], rodadas, cd=int(efeito.get("cd") or 13),
                     salvar=str(efeito.get("salvaguarda") or SALVAGUARDA_PADRAO), magica=True)
        partes.append(f"{cond.nome(efeito['condicao'])} ({rodadas} rodadas)")
    resultado = "resiste" if passou else "falha"
    return f"  {nome}: {conta} — {resultado}" + (f": {', '.join(partes)}." if partes else ".")


def _efeitos_simples(world: dict, efeito: dict, seed: str) -> list[str]:
    """PE, tirar condição, empurrar e Eco: o que não pede salvaguarda."""
    from app.engine.world import consumable_effect

    linhas = []
    if efeito.get("pe"):
        linhas.extend(consumable_effect(world, None, "pe", seed))
    if efeito.get("tiraCondicao"):
        for alvo in _alvos(world, str(efeito.get("alvo") or "proprio")):
            if cond.tem(alvo, efeito["tiraCondicao"]):
                cond.remover(alvo, efeito["tiraCondicao"])
                linhas.append(f"  {alvo.get('nome') or 'Você'}: sem {cond.nome(efeito['tiraCondicao']).lower()}.")
    if efeito.get("empurra") and str(world.get("zona") or "corpo") == "corpo":
        world["zona"] = "perto"
        linhas.append("  O inimigo é empurrado: você não está mais no corpo a corpo.")
    if efeito.get("eco"):
        nome_eco = efeito["eco"] if isinstance(efeito["eco"], str) else "Eco"
        world["aliados"] = [*(world.get("aliados") or []), {"nome": nome_eco, **ECO}]
        linhas.append(f"  Um eco luta ao seu lado por {ECO['rodadas']} rodadas (+{ECO['ataque']}, 1d{ECO['dado']} + {ECO['danoMod']}).")
    return linhas


def usar_citado(world: dict, sheet: dict, folded: str, seed: str) -> list[str] | None:
    """None = a ação não usa item com uso por missão."""
    achado = item_citado(world, folded)
    if not achado:
        return None
    item, efeito = achado
    nome = _nome_limpo(item["nome"])
    nome = nome[:1].upper() + nome[1:]
    alvo = str(efeito.get("alvo") or "")
    precisa_inimigo = alvo in {"inimigo", "inimigos"} and (efeito.get("condicao") or efeito.get("dano"))
    if precisa_inimigo and not _alvos(world, alvo):
        return [f"{nome}: não há inimigo diante de você para o efeito."]
    if not usos.gastar(world, sheet, f"item:{item['id']}:uso", int(efeito["usos"]), "missao"):
        return [f"{nome}: sem usos nesta missão."]
    restam = usos.restantes(world, sheet, f"item:{item['id']}:uso", int(efeito["usos"]), "missao")
    linhas = [f"✨ {nome}: {efeito.get('descricao') or 'o item responde'} (restam {restam} nesta missão)."]
    if precisa_inimigo:
        for i, inimigo in enumerate(_alvos(world, alvo)):
            linhas.append(_no_alvo(inimigo, efeito, f"{seed}|item|{item['id']}|{i}"))
    elif efeito.get("condicao") and alvo == "proprio":
        rodadas = int(efeito.get("rodadas") or 1)
        cond.aplicar(world, efeito["condicao"], rodadas)
        linhas.append(f"  Você fica {cond.nome(efeito['condicao']).lower()} ({rodadas} rodadas).")
    linhas.extend(_efeitos_simples(world, efeito, f"{seed}|item|{item['id']}"))
    return linhas
