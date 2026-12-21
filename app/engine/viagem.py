"""Viagem de navio como sistema (Fase C8): o Corvo-Marinho, reerguido depois do naufrágio, leva o herói entre lugares.

Tudo é do motor; o narrador só conta a cena:
- A rota tem um número de dias. "Seguimos viagem" passa um dia: o motor sorteia (semente fixa) um encontro da
  rota e rola o teste dele. Falha pode custar vida ou um dia a mais; destroços bem revistados dão um item.
- Saqueadores abordam: vira combate normal (o inimigo entra ativo). Enquanto houver luta, o navio não anda.
- A tripulação é de NPCs com um ofício cada. Quem entende do perigo do dia ajuda uma vez por viagem: vantagem.
- No último dia o navio chega: o motor marca o marco da travessia. O narrador não pode marcá-lo antes.
"""

from __future__ import annotations

from typing import Any

import hashlib
import re
import unicodedata

from app.disposicao import confirmar
from app.engine.math import ATTR_NAMES, SKILL_NAMES
from app.engine.rng import anotar, roll_d20, roll_die, roller

NAVIOS: dict[str, Any] = {
    "corvo_marinho": {
        "nome": "o Corvo-Marinho",
        "tripulacao": (
            {"id": "benedita", "nome": "Capitã Benedita Brisa", "papel": "capitã do Corvo-Marinho", "pericia": "sobrevivencia",
             "ajuda": "lê o céu e corrige o rumo"},
            {"id": "tiberio", "nome": "Tibério Cordame", "papel": "contramestre", "pericia": "atletismo",
             "ajuda": "segura o cabo junto com você"},
            {"id": "iracema", "nome": "Iracema do Cesto", "papel": "vigia no alto do mastro", "pericia": "percepcao",
             "ajuda": "grita do alto o que viu primeiro"},
            {"id": "anselmo", "nome": "Mestre Anselmo Pena", "papel": "escrivão de bordo", "pericia": "investigacao",
             "ajuda": "confere o inventário de cabeça"},
        ),
    },
}

# Encontros do caminho. Sem "pericia": o dia só passa (calmaria). "inimigo": combate (números por rota).
ENCONTROS: dict[str, Any] = {
    "tempestade": {"nome": "Tempestade", "texto": "o céu fecha e o vento vira de uma vez", "pericia": "sobrevivencia",
                   "atributo": "percepcao", "cd": 13, "falha": {"dano": 6, "atraso": 1},
                   "sucesso": "o casco aguenta e o rumo se mantém"},
    "cabo_partido": {"nome": "Cabo partido", "texto": "um cabo da vela grande arrebenta no meio do vento", "pericia": "atletismo",
                     "atributo": "forca", "cd": 12, "falha": {"dano": 4},
                     "sucesso": "você segura o cabo e a vela não se perde"},
    "neblina": {"nome": "Neblina", "texto": "uma neblina branca engole o casco", "pericia": "percepcao", "atributo": "percepcao",
                "cd": 13, "falha": {"atraso": 1}, "sucesso": "você acha o rumo pelo som da arrebentação"},
    "destrocos": {"nome": "Destroços", "texto": "caixas de outro barco boiam ao lado do casco", "pericia": "investigacao",
                  "atributo": "intelecto", "cd": 12, "falha": {}, "sucesso": "uma das caixas guarda algo útil",
                  "item": "Poção de Cura"},
    "calmaria": {"nome": "Calmaria", "texto": "o vento morre e o dia passa parado", "falha": {"atraso": 1}},
    "saqueadores": {"nome": "Saqueadores", "texto": "um barco baixo encosta com ganchos", "inimigo": True},
}

ROTAS: dict[str, Any] = {
    "vespera_relento": {"navio": "corvo_marinho", "origem": "Porto de Véspera", "destino": "Salinas do Relento", "dias": 2,
                        "encontros": ("neblina", "cabo_partido", "destrocos", "calmaria"),
                        "saqueador": {"nome": "Saqueador de Ganchos", "vida": 18, "ca": 12, "ataque": 4, "dado": 6, "danoMod": 2}},
    "relento_cinzario": {"navio": "corvo_marinho", "origem": "Salinas do Relento", "destino": "Margem de Cinzário", "dias": 3,
                         "encontros": ("tempestade", "saqueadores", "destrocos", "neblina", "cabo_partido"),
                         "saqueador": {"nome": "Saqueador de Ganchos", "vida": 36, "ca": 14, "ataque": 6, "dado": 8, "danoMod": 3}},
    "cinzario_metronomo": {"navio": "corvo_marinho", "origem": "Margem de Cinzário", "destino": "Docas do Metrônomo", "dias": 4,
                           "encontros": ("tempestade", "saqueadores", "neblina", "destrocos", "cabo_partido", "calmaria"),
                           "saqueador": {"nome": "Saqueador de Ganchos", "vida": 58, "ca": 15, "ataque": 7, "dado": 10, "danoMod": 4}},
}
MARCO = "travessiaFeita"  # marco da missão que só o motor marca, na chegada
ATRASO_MAXIMO = 2  # dias a mais que a rota aceita; depois disso o navio chega de qualquer jeito
SEGUIR = r"\b(sig\w* (a )?viagem|segu\w* (a )?viagem|zarp\w*|naveg\w*|velej\w*|avanc\w* (a|na) viagem|mais um dia (de|no) (viagem|navio))\b"
# Ir rumo ao destino com outras palavras ("sigo para a Margem de Cinzário", o chip "Seguir" do mapa, "vamos a
# Cinzário"): também é seguir viagem enquanto o navio não chegou. Relato do Wendel no fruto que não apodrece: só
# "seguimos viagem" passava o dia, o chip do mapa mandava "Sigo para ..." e o navio nunca chegava.
_IR_RUMO = (r"\b(vou|ir|vamos|sigo|seguimos|seguir|segue|continu\w*|rum\w*|parto|partimos|levo|levamos|levar|"
            r"cheg\w*|aport\w*|atrac\w*|desembarc\w*)\b")
TEXTO_SEGUIR = "Seguimos viagem."


def _fold(texto: object) -> str:
    normalized = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def chave_do_destino(rota_id: str) -> str:
    """A palavra do destino que a origem não tem ("cinzario", "relento", "metronomo")."""
    rota = ROTAS[rota_id]
    origem = set(re.findall(r"\w+", _fold(rota["origem"])))
    palavras = [w for w in re.findall(r"\w+", _fold(rota["destino"])) if len(w) >= 5 and w not in origem]
    return palavras[-1] if palavras else ""


def quer_seguir(world: dict, folded: str) -> bool:
    """A ação do jogador faz o navio andar: "seguimos viagem" e afins, ou ir rumo ao destino antes de chegar."""
    viagem = estado(world)
    if viagem is None:
        return False
    if re.search(SEGUIR, folded):
        return True
    if viagem.get("chegou") or folded.rstrip().endswith("?"):
        return False
    chave = chave_do_destino(viagem["rota"])
    return bool(chave and re.search(r"\b" + chave[:6], folded) and re.search(_IR_RUMO, folded))


def chegou_na_cena(world: dict) -> bool:
    """A cena já está no destino (o narrador levou o herói até lá) e o navio ainda não chegou para o motor."""
    viagem = estado(world)
    if viagem is None or viagem.get("chegou"):
        return False
    chave = chave_do_destino(viagem["rota"])
    return bool(chave and chave[:6] in _fold(world.get("local")))


def chegar_pela_historia(world: dict) -> list[str]:
    """Saída de trava: o narrador insistiu na chegada (ou a cena já está no destino) e o navio não tinha chegado.

    Os dias que faltavam passam sem encontro. Só para não prender a missão: o caminho normal é seguir viagem."""
    viagem = estado(world)
    if viagem is None or viagem.get("chegou"):
        return []
    viagem["dia"] = max(int(viagem.get("dia") or 0), int(ROTAS[viagem["rota"]]["dias"]))
    return _chegar(world, viagem)


def linhas_narrador(world: dict) -> list[str]:
    """O que o narrador precisa saber da viagem em curso: quem faz o navio andar é o motor."""
    viagem = estado(world)
    if viagem is None or viagem.get("chegou"):
        return []
    rota = ROTAS[viagem["rota"]]
    total = rota["dias"] + int(viagem.get("atraso") or 0)
    return [f"VIAGEM EM CURSO: {NAVIOS[viagem['navio']]['nome']} vai de {rota['origem']} a {rota['destino']}, dia "
            f"{viagem['dia']} de {total}. Só o motor faz o navio chegar, quando o jogador segue viagem. Não narre a "
            f"chegada a {rota['destino']} antes da linha do motor; se a cena parar, ofereça ao jogador seguir viagem. "
            "Escolhas do protagonista a bordo (comer, lutar, esconder algo) não tiram o herói do navio: ele segue "
            "viagem a bordo mesmo que o mar o rejeite."]


def iniciar(world: dict, rota_id: str, marco: str = MARCO) -> dict:
    """Estado da viagem no mundo novo da missão, com a tripulação a bordo como NPCs."""
    rota = ROTAS[rota_id]
    navio = NAVIOS[rota["navio"]]
    world["viagem"] = {"rota": rota_id, "navio": rota["navio"], "dia": 0, "dias": rota["dias"], "atraso": 0,
                       "marco": marco, "chegou": False, "ajudaram": [], "diario": []}
    tripulacao = [{"nome": t["nome"], "papel": t["papel"], "acompanha": True, "notas": t["ajuda"]} for t in navio["tripulacao"]]
    for npc in tripulacao:
        confirmar(npc, "amigável", npc["papel"])
    world["npcs"] = [*(world.get("npcs") or []), *tripulacao][:8]
    return world["viagem"]


def estado(world: dict | None) -> dict | None:
    viagem = (world or {}).get("viagem")
    return viagem if isinstance(viagem, dict) and viagem.get("rota") in ROTAS else None


def marco_bloqueado(world: dict, chave: str) -> bool:
    """O marco da travessia só vale quando o motor faz o navio chegar."""
    viagem = estado(world)
    return bool(viagem and viagem.get("marco") == chave and not viagem.get("chegou"))


def encontro_do_dia(rota_id: str, seed: str, dia: int) -> str:
    rota = ROTAS[rota_id]
    h = int(hashlib.sha256(f"{seed}|{rota_id}|{dia}".encode()).hexdigest(), 16)
    return rota["encontros"][h % len(rota["encontros"])]


def _ajudante(viagem: dict, pericia: str) -> dict | None:
    for tripulante in NAVIOS[viagem["navio"]]["tripulacao"]:
        if tripulante["pericia"] == pericia and tripulante["id"] not in viagem["ajudaram"]:
            return tripulante
    return None


def _chegar(world: dict, viagem: dict) -> list[str]:
    viagem["chegou"] = True
    progresso = world.get("progressoConclusao")
    if isinstance(progresso, dict) and viagem.get("marco") in progresso:
        progresso[viagem["marco"]] = True
    rota = ROTAS[viagem["rota"]]
    world["local"] = rota["destino"]
    return [f"⚓ Dia {viagem['dia']}: {NAVIOS[viagem['navio']]['nome'].capitalize()} chega a {rota['destino']}. A travessia acabou."]


def _rodada_da_mesa(world: dict, viagem: dict) -> list[str] | None:
    """Na mesa, o navio anda um dia por rodada, não um por herói que pede: consome a rodada
    da viagem e devolve a recusa quando ela já andou nesta rodada (None = pode seguir)."""
    rodada = world.get("rodadaGrupo")
    if rodada is None:
        return None
    if viagem.get("rodada") == rodada:
        return ["O navio já seguiu viagem nesta rodada."]
    viagem["rodada"] = rodada
    return None


def _falha_do_encontro(world: dict, viagem: dict, seed: str, falha: dict, cabeca: str) -> list[str]:
    """A falha do encontro do dia: dano do mar (que não mata) e/ou um dia a mais de viagem."""
    partes = []
    if falha.get("dano"):
        dano = roll_die(roller(f"{seed}|viagem|dano|{viagem['dia']}"), int(falha["dano"]))
        # O mar machuca, mas não mata: a viagem deixa o herói com 1 PV no pior caso.
        world["vida"] = max(1, int(world.get("vida") or 1) - dano)
        partes.append(f"{dano} de dano (vida {world['vida']}/{world.get('vidaMax')})")
    if _atrasar(viagem, int(falha.get("atraso") or 0)):
        partes.append("um dia a mais de viagem")
    return [f"{cabeca} — falha" + (": " + ", ".join(partes) if partes else "") + "."]


def avancar(world: dict, seed: str, bonus_de) -> list[str]:
    """Passa um dia de viagem. `bonus_de(pericia, atributo)` devolve (bônus, vantagem, desvantagem) do herói."""
    viagem = estado(world)
    if viagem is None:
        return ["Você não está numa viagem."]
    if viagem.get("chegou"):
        return [f"O navio já chegou a {ROTAS[viagem['rota']]['destino']}."]
    rota = ROTAS[viagem["rota"]]
    repetida = _rodada_da_mesa(world, viagem)
    if repetida is not None:
        return repetida
    viagem["dia"] = int(viagem.get("dia") or 0) + 1
    total_dias = rota["dias"] + int(viagem.get("atraso") or 0)
    if viagem["dia"] >= total_dias:
        return _chegar(world, viagem)
    eid = encontro_do_dia(viagem["rota"], seed, viagem["dia"])
    encontro = ENCONTROS[eid]
    viagem["diario"] = [*viagem.get("diario", []), eid][-10:]
    linhas = [f"⛵ Dia {viagem['dia']} de {total_dias}: {encontro['nome']}: {encontro['texto']}."]
    if encontro.get("inimigo"):
        ficha = dict(rota["saqueador"])
        inimigo = {"id": f"saqueador_dia_{viagem['dia']}", **ficha, "vidaMax": ficha["vida"], "ativo": True,
                   "tipoDano": "cortante", "zona": "corpo"}
        world["inimigos"] = [*(world.get("inimigos") or []), inimigo]
        linhas.append(f"⚔️ {inimigo['nome']} salta a amurada. Combate! O navio só segue depois da luta.")
        return linhas
    falha = encontro.get("falha") or {}
    if not encontro.get("pericia"):
        atraso = _atrasar(viagem, int(falha.get("atraso") or 0))
        if atraso:
            linhas.append("O navio perde um dia.")
        return linhas
    pericia, atributo, cd = encontro["pericia"], encontro["atributo"], int(encontro["cd"])
    bonus, vantagem, desvantagem = bonus_de(pericia, atributo)
    ajudante = _ajudante(viagem, pericia)
    if ajudante:
        viagem["ajudaram"] = [*viagem["ajudaram"], ajudante["id"]]
        vantagem = True
        linhas.append(f"🤝 {ajudante['nome']} ({ajudante['papel']}) {ajudante['ajuda']}: vantagem.")
    anotar(f"{seed}|viagem|{viagem['dia']}", nome=encontro["nome"])
    _dados, usado, modo = roll_d20(roller(f"{seed}|viagem|{viagem['dia']}"), vantagem, desvantagem)
    total = usado + bonus
    rotulo = SKILL_NAMES.get(pericia) or ATTR_NAMES.get(atributo, atributo)
    cabeca = f"🎲 {rotulo}{' (' + modo + ')' if modo != 'normal' else ''}: {usado} + {bonus} = {total} vs CD {cd}"
    if total >= cd:
        linhas.append(f"{cabeca} — sucesso: {encontro['sucesso']}.")
        if encontro.get("item"):
            world["inventario"] = [*(world.get("inventario") or []), encontro["item"]]
            linhas.append(f"Você guarda {encontro['item']} na mochila.")
        return linhas
    linhas += _falha_do_encontro(world, viagem, seed, falha, cabeca)
    return linhas


def _atrasar(viagem: dict, dias: int) -> bool:
    if dias <= 0 or int(viagem.get("atraso") or 0) >= ATRASO_MAXIMO:
        return False
    viagem["atraso"] = int(viagem.get("atraso") or 0) + dias
    return True


def publico(world: dict | None) -> dict | None:
    """O que a tela pode mostrar da viagem (dia, destino, tripulação)."""
    viagem = estado(world)
    if viagem is None:
        return None
    rota = ROTAS[viagem["rota"]]
    return {"navio": NAVIOS[viagem["navio"]]["nome"], "origem": rota["origem"], "destino": rota["destino"],
            "dia": viagem["dia"], "dias": rota["dias"] + int(viagem.get("atraso") or 0), "chegou": bool(viagem.get("chegou")),
            "tripulacao": [t["nome"] for t in NAVIOS[viagem["navio"]]["tripulacao"]]}
