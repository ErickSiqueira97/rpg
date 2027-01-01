"""Missões geradas pelo importador (scripts/gerar_missao.py): leitura dos arquivos data/missoes/<id>.json.

Este módulo não importa nada do jogo, para que cada registro (catálogo, escolhas, equipamento, entregas,
banners) possa somar as missões geradas no fim do próprio arquivo sem import circular. O roteiro vira
MissionScript em app/missoes_geradas.py; os outros registros leem daqui:

- app/escolhas_dados.py: ESCOLHAS ganha a escolha consequente de cada missão;
- app/engine/equipment.py: EQUIPMENT e ALIASES ganham o item de recompensa;
- app/poderes_mundo.py: RECOMPENSAS_PODER ganha a entrega na conclusão (uma vez por herói);
- app/banners.py: _PREVISTAS ganha o banner da missão.

O formato do arquivo está em scripts/gerador/LEIA-ME.md. Os campos do molde unificado que o motor ainda não
usa (mesa até 8, voto, ameaça invencível, caça) ficam em "molde" e só são lidos pelas fases que os usarem.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

PASTA = Path(__file__).resolve().parents[1] / "data" / "missoes"


@lru_cache(maxsize=1)
def missoes() -> tuple[dict, ...]:
    """Todas as missões geradas, em ordem de id (a ordem do catálogo é a do arquivo, determinística)."""
    if not PASTA.is_dir():
        return ()
    return tuple(json.loads(p.read_text(encoding="utf-8")) for p in sorted(PASTA.glob("*.json")))


def ids() -> tuple[str, ...]:
    return tuple(m["id"] for m in missoes())


def escolhas() -> dict[str, dict]:
    """Escolha consequente no formato de app/escolhas_dados.py (opções como tuplas, palavras como tuplas)."""
    out = {}
    for m in missoes():
        e = m.get("escolha")
        if not e:
            continue
        opcoes = tuple({"id": o["id"], "rotulo": o["rotulo"], "texto": o["texto"], "palavras": tuple(o["palavras"]),
                        "diario": o["diario"], "eco": o["eco"], "efeito": dict(o.get("efeito") or {})}
                       for o in e["opcoes"])
        # Cartão 394: quem a escolha põe em cena; sem o campo, a varredura do CI acusa (tests/test_cartao394_npc_lista.py).
        encontro = {"encontro": tuple(e["encontro"])} if "encontro" in e else {}
        out[m["id"]] = {"pergunta": e["pergunta"], "opcoes": opcoes, **encontro, **_marco_da_escolha(m)}
    return out


@lru_cache(maxsize=1)
def _marcos_dos_moldes() -> dict[str, dict]:
    return {m["id"]: dict((m.get("molde") or {}).get("marcos") or {}) for m in missoes()}


def marcos_do_molde(missao_id: str) -> dict[str, dict]:
    """Tipo e crédito de cada marco, como o molde declara ({"matilhaRepelida": {"tipo": ..., "credito": ...}})."""
    return _marcos_dos_moldes().get(missao_id, {})


def _marco_da_escolha(m: dict) -> dict:
    """O marco que a escolha cumpre, quando o molde diz que ele credita por "escolha_resolvida" (relato do Bambu,
    23/12, A Longa Geada): a escolha só abre quando esse marco é o passo da vez, e fazê-la cumpre o marco."""
    molde = m.get("molde") or {}
    marco = (molde.get("escolha") or {}).get("marco")
    credito = ((molde.get("marcos") or {}).get(marco) or {}).get("credito") if marco else None
    return {"marco": marco} if credito == "escolha_resolvida" else {}


def itens() -> dict[str, dict]:
    """Itens de recompensa no formato de EQUIPMENT."""
    return {m["item"]["id"]: dict(m["item"]) for m in missoes() if m.get("item")}


def apelidos() -> dict[str, str]:
    """Nomes que o jogador escreve para o item (o nome sem artigo, por exemplo), para ALIASES."""
    out = {}
    for m in missoes():
        item = m.get("item")
        if item:
            for apelido in m.get("item_apelidos") or ():
                out[" ".join(apelido.casefold().split())] = item["id"]
    return out


def entregas() -> dict[str, dict]:
    """Entrega na conclusão, no formato de RECOMPENSAS_PODER."""
    return {m["id"]: {"poderes": list(m["entrega"].get("poderes") or ()), "itens": list(m["entrega"].get("itens") or ())}
            for m in missoes() if m.get("entrega")}


def banners() -> dict[str, str]:
    """Banner fixo de cada missão (nome do arquivo em static/art/banners/)."""
    return {m["id"]: m["banner"] for m in missoes() if m.get("banner")}


def bestas() -> tuple[str, ...]:
    """Ids das bestas do clímax das missões geradas (cada uma tem ficha em data/bestiario.json)."""
    return tuple(m["inimigo_final"]["id"] for m in missoes() if m.get("inimigo_final"))
