"""Frascos e venenos da mochila (SRD 5.2.1, Etapa 2, Parte B): o motor resolve, o narrador conta.

O jogador cita o item numa ação ("jogo o ácido no lobo", "passo a peçonha na espada"). O motor acha o consumível
na mochila, gasta um e aplica o que o campo diz (app/engine/itens_srd_frascos.py), com o mesmo resolvedor dos
itens de uso por missão (app/engine/itens_uso.py), sem regra por item:

- `arremesso`: alvo, salvaguarda, CD (sem `cd`: 8 + Agilidade + proficiência, até 17), dano e condição;
  `contra` (tipos de criatura) e `precisa` (o alvo já tem de estar com uma das condições);
- `lamina`: o veneno fica na arma (`world["laminaEnvenenada"]`) e vale nos próximos acertos cortantes ou
  perfurantes (na_lamina, chamado por app/engine/itens_golpe.py).

Sem inimigo à frente (ou sem alvo que sirva), o frasco não sai da mochila.
"""

from __future__ import annotations

import re
from typing import Callable

from app.engine import condicoes as cond
from app.engine.effects import EFEITO_MAX

VERBOS = (r"\b(jogo|jogar|atiro|arremesso|lanco|espalho|derramo|solto|armo|prendo|coloco|sopro|passo|aplico|unto|"
          r"esfrego|uso|usar|estouro|quebro)\b")
CAMPO_LAMINA = "laminaEnvenenada"
TIPOS_DA_LAMINA = {"cortante", "perfurante"}
_PALAVRAS_FRACAS = {"de", "do", "da", "dos", "das", "o", "a"}


def _fold(texto: str) -> str:
    from app.engine.acao_comum import _fold as dobrar

    return dobrar(texto)


def _palavras(nome: str) -> list[str]:
    return [p for p in _fold(nome).split() if p not in _PALAVRAS_FRACAS and len(p) >= 3]


def _definicao(nome: str) -> dict | None:
    from app.items import descrever, item_por_id

    info = descrever(nome)
    return item_por_id(info["id"]) if info["id"] else None


def citado(world: dict, folded: str) -> tuple[str, dict, str] | None:
    """(nome na mochila, item, "arremesso" ou "lamina") do frasco que a ação cita: o que mais casa palavras."""
    if not re.search(VERBOS, folded):
        return None
    melhor, pontos = None, 0
    for nome in world.get("inventario") or []:
        item = _definicao(str(nome))
        mecanica = (item or {}).get("mecanica") or {}
        modo = "arremesso" if mecanica.get("arremesso") else "lamina" if mecanica.get("lamina") else ""
        if not item or not modo:
            continue
        casam = sum(1 for p in _palavras(item["nome"]) if re.search(rf"\b{re.escape(p)}\b", folded))
        if casam > pontos:
            melhor, pontos = (str(nome), item, modo), casam
    return melhor


def _gastar(world: dict, nome: str) -> None:
    mochila = list(world.get("inventario") or [])
    mochila.remove(nome)
    world["inventario"] = mochila


def _cd(efeito: dict, attributes: dict, sheet: dict) -> int:
    from app.engine.math import modifier, proficiency

    if efeito.get("cd"):
        return int(efeito["cd"])
    nivel = max(1, min(20, int(sheet.get("nivel") or 1)))
    return min(EFEITO_MAX["cd_item"], 8 + modifier(int(attributes.get("agilidade", 10))) + proficiency(nivel))


def usar(world: dict, sheet: dict, attributes: dict, folded: str, seed: str) -> list[str] | None:
    """None = a ação não usa frasco nem veneno da mochila."""
    achado = citado(world, folded)
    if not achado:
        return None
    nome_na_mochila, item, modo = achado
    titulo = item["nome"]
    efeito = dict(item["mecanica"][modo])
    if modo == "lamina":
        _gastar(world, nome_na_mochila)
        from app.engine.itens_srd_frascos import GOLPES_DA_LAMINA

        world[CAMPO_LAMINA] = {"nome": titulo, "efeito": efeito, "golpes": GOLPES_DA_LAMINA}
        return [f"🧪 {titulo} na lâmina: vale nos próximos {GOLPES_DA_LAMINA} acertos cortantes ou perfurantes."]
    return _arremessar(world, sheet, attributes, nome_na_mochila, item, efeito, seed)


def _arremessar(world: dict, sheet: dict, attributes: dict, nome_na_mochila: str, item: dict, efeito: dict,
                seed: str) -> list[str]:
    from app.engine.itens_golpe import tipo_criatura
    from app.engine.itens_uso import _alvos, _no_alvo

    titulo = item["nome"]
    alvos = _alvos(world, str(efeito.get("alvo") or "inimigo"))
    if not alvos:
        return [f"{titulo}: não há inimigo diante de você. O frasco fica na mochila."]
    if efeito.get("precisa"):
        alvos = [a for a in alvos if any(cond.tem(a, c) for c in efeito["precisa"])]
        if not alvos:
            precisa = ", ".join(cond.nome(c) for c in efeito["precisa"])
            return [f"{titulo}: só prende quem já está {precisa.lower()}. Fica na mochila."]
    efeito["cd"] = _cd(efeito, attributes, sheet)
    _gastar(world, nome_na_mochila)
    linhas = [f"🧪 {titulo}: {item['descricao'].split(':')[0].lower()}."]
    for i, alvo in enumerate(alvos):
        if efeito.get("contra") and tipo_criatura(alvo) not in efeito["contra"]:
            linhas.append(f"  {alvo.get('nome') or 'O alvo'}: não faz nada contra ele.")
            continue
        linhas.append(_no_alvo(alvo, efeito, f"{seed}|frasco|{item['id']}|{i}", magica=False))
    return linhas


def na_lamina(world: dict, alvo: dict, rolar: Callable[[int], int], tipo_arma: str) -> tuple[int, list[str], list[str]]:
    """Veneno na arma num acerto: (dano já com a resistência, rótulos, notas). Gasta um golpe do veneno."""
    from app.engine.combat import apply_resistance, enemy_save_bonus

    lamina = world.get(CAMPO_LAMINA)
    if not isinstance(lamina, dict) or tipo_arma not in TIPOS_DA_LAMINA or int(alvo.get("vida") or 0) <= 0:
        return 0, [], []
    efeito, nome = lamina.get("efeito") or {}, str(lamina.get("nome") or "veneno")
    lamina["golpes"] = int(lamina.get("golpes") or 1) - 1
    if lamina["golpes"] <= 0:
        world.pop(CAMPO_LAMINA, None)
    passou = False
    notas = []
    if efeito.get("cd"):
        usado = rolar(20)
        total = usado + enemy_save_bonus(alvo, "vigor")
        passou = total >= int(efeito["cd"])
        notas.append(f"{nome}: Vigor {usado} + {total - usado} = {total} vs CD {efeito['cd']} — {'resiste' if passou else 'falha'}")
    dano, rotulos = 0, []
    if efeito.get("dano"):
        qtd, lados = (int(v) for v in efeito["dano"])
        bruto = sum(rolar(lados) for _ in range(qtd))
        dano = apply_resistance(bruto // 2 if passou else bruto, "veneno", alvo)
        rotulos.append(f"{nome} {qtd}d{lados} veneno")
    if efeito.get("condicao") and not passou:
        rodadas = int(efeito.get("rodadas") or 1)
        if cond.aplicar(alvo, efeito["condicao"], rodadas, cd=int(efeito.get("cd") or 0), salvar="vigor"):
            notas.append(f"{cond.nome(efeito['condicao'])} ({rodadas} rodadas)")
    return dano, rotulos, notas
