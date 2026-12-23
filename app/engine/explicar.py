"""Explicações na primeira vez (playtest de 15/12): regra que dispara sem o jogador pedir ganha uma linha que diz
o que ela é, uma vez por ficha. Também a linha da subida de nível, com o ganho de PV e de onde ele veio.

O motor já resolveu tudo; aqui só se escreve o porquê. A marca fica em sheet["explicados"] (campo opcional:
ficha antiga sem ele só vê as explicações uma vez, como uma ficha nova)."""

from __future__ import annotations

import re

# termo (como aparece na linha do motor) -> (chave, explicação)
EXPLICACOES: tuple[tuple[re.Pattern, str, str], ...] = (
    (re.compile(r"\bAcossar\b"), "acossar",
     "ⓘ Acossar é a maestria da sua arma: quando você acerta, o próximo ataque contra o mesmo alvo tem vantagem "
     "(rola 2d20 e fica o maior). Acontece sozinho, sem gastar nada."),
    (re.compile(r"\bgolpe oculto\b", re.IGNORECASE), "golpe_oculto",
     "ⓘ Golpe Oculto é da classe Sombra: no primeiro acerto do turno, com vantagem ou um aliado perto do alvo, "
     "o golpe leva dados de d6 a mais de dano. Acontece sozinho."),
    (re.compile(r"O Poço chama"), "chamado",
     "ⓘ Chamado do Poço: três objetivos por dia (veja a faixa no topo e a aba Técnicas). Cada um cumprido dá XP "
     "extra; os três juntos carregam a Restauração do Poço."),
)


def explicar_primeira_vez(linhas: list[str], sheet: dict | None) -> list[str]:
    """As linhas de explicação que ainda não apareceram para esta ficha (e marca na ficha)."""
    if not isinstance(sheet, dict) or not linhas:
        return []
    vistos = set(sheet.get("explicados") or [])
    texto = "\n".join(str(linha) for linha in linhas)
    novas = []
    for padrao, chave, explicacao in EXPLICACOES:
        if chave not in vistos and padrao.search(texto):
            vistos.add(chave)
            novas.append(explicacao)
    if novas:
        sheet["explicados"] = sorted(vistos)
    return novas


def linha_de_nivel(antes: dict | None, depois: dict | None) -> str:
    """"▲ Nível 2! Role o d10 de vida..." quando o nível subiu; "" se não subiu.

    Desde 23/12 o PV do nível novo espera a rolagem do jogador (``vidaPendente``): a linha chama para o dado. Se o PV
    máximo já mudou junto (ficha refeita), mostra o ganho."""
    from app.engine.sheet import hit_die, niveis_pendentes

    antes, depois = antes or {}, depois or {}
    n0, n1 = int(antes.get("nivel") or 1), int(depois.get("nivel") or 1)
    if n1 <= n0:
        return ""
    v0, v1 = int(antes.get("vidaMax") or 0), int(depois.get("vidaMax") or 0)
    dado = hit_die(str(depois.get("classeId") or ""))
    niveis = f"Nível {n1}!" if n1 == n0 + 1 else f"Níveis {n0 + 1} a {n1}!"
    pendentes = [n for n in niveis_pendentes(depois) if n > n0]
    if pendentes:
        vezes = "o d" + str(dado) if len(pendentes) == 1 else f"o d{dado} {len(pendentes)} vezes, uma por nível,"
        return (f"▲ {niveis} Role {vezes} para subir sua vida: o dado de vida mais o modificador de Vigor entra no PV "
                "máximo e no atual.")
    return f"▲ {niveis} Vida máxima {v0} → {v1} (+{v1 - v0}: d{dado} de vida mais o modificador de Vigor)."
