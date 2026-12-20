"""Maestria de arma (Fase C9, SRD 5.2): cada arma tem uma propriedade de maestria, e as classes marciais a usam.

O motor aplica o efeito uma vez por turno, no primeiro golpe da ação (acerto ou erro, conforme a propriedade).
As rolagens extras (Trespassar, Corte Ligeiro, salvaguarda do Derrubar) passam pelo registrador de dados, então a
mesa de dados as anima como as outras.

| Propriedade | SRD 5.2 | Efeito aqui |
| --- | --- | --- |
| Trespassar | Cleave | No acerto, ataque extra contra outro inimigo ativo; dano só do dado. |
| Raspão | Graze | No erro, o alvo leva dano igual ao modificador do atributo do ataque. |
| Corte Ligeiro | Nick | No acerto, um golpe extra rápido contra o mesmo alvo; dano só do dado. |
| Empurrão | Push | No acerto, o alvo é jogado uma zona para longe (corpo → perto → longe). |
| Enfraquecer | Sap | No acerto, o alvo fica Enfraquecido: desvantagem no próximo ataque dele. |
| Retardar | Slow | No acerto, o alvo fica Lento: não troca de zona nem foge na próxima rodada. |
| Derrubar | Topple | No acerto, salvaguarda de Vigor (CD 8 + proficiência + atributo) ou Caído. |
| Acossar | Vex | No acerto, o próximo ataque seu contra o mesmo alvo tem vantagem. |
"""

from __future__ import annotations

from app.engine import condicoes as cond
from app.engine.rng import anotar, roll_d20, roll_die, roller

MAESTRIAS = {
    "trespassar": {"nome": "Trespassar", "quando": "acerto", "regra": "No acerto, ataca outro inimigo ativo; dano só do dado."},
    "raspao": {"nome": "Raspão", "quando": "erro", "regra": "No erro, o alvo leva dano igual ao modificador do atributo."},
    "corte_ligeiro": {"nome": "Corte Ligeiro", "quando": "acerto", "regra": "No acerto, um golpe extra contra o mesmo alvo; dano só do dado."},
    "empurrao": {"nome": "Empurrão", "quando": "acerto", "regra": "No acerto, o alvo vai uma zona para longe."},
    "enfraquecer": {"nome": "Enfraquecer", "quando": "acerto", "regra": "No acerto, o alvo tem desvantagem no próximo ataque."},
    "retardar": {"nome": "Retardar", "quando": "acerto", "regra": "No acerto, o alvo não troca de zona nem foge na próxima rodada."},
    "derrubar": {"nome": "Derrubar", "quando": "acerto", "regra": "No acerto, salvaguarda de Vigor ou Caído."},
    "acossar": {"nome": "Acossar", "quando": "acerto", "regra": "No acerto, vantagem no próximo ataque contra o mesmo alvo."},
}

# Classes com Maestria de Arma no SRD 5.2 (Guerreiro, Bárbaro, Paladino, Patrulheiro e Ladino, nas classes do jogo).
CLASSES_COM_MAESTRIA = {"espadachim", "furioso", "sentinela", "cacador", "sombra"}
ZONAS = ("corpo", "perto", "longe")


def da_arma(arma: dict | None) -> str:
    mid = str((arma or {}).get("maestria") or "")
    return mid if mid in MAESTRIAS else ""


def ativa(sheet: dict | None, arma: dict | None) -> str:
    """Id da maestria que vale agora: a classe tem Maestria e a arma equipada tem a propriedade."""
    if str((sheet or {}).get("classeId") or "") not in CLASSES_COM_MAESTRIA:
        return ""
    return da_arma(arma)


def nome(mid: str) -> str:
    return MAESTRIAS.get(mid, {}).get("nome", "")


def no_erro(mid: str, alvo: dict, mod: int) -> list[str]:
    if mid != "raspao" or mod <= 0 or int(alvo.get("vida") or 0) <= 0:
        return []
    alvo["vida"] = max(0, int(alvo["vida"]) - mod)
    return [f"Raspão: o golpe pega de raspão ({mod} de dano)."]


def no_acerto(mid: str, *, world: dict, alvo: dict, outros: list[dict], seed: str, ataque: int, lados: int, dados: int,
              cd: int, chave_alvo: str) -> list[str]:
    """Efeito da maestria num acerto. `ataque` é o bônus do ataque; `cd` a CD do Derrubar."""
    if mid == "trespassar":
        vivo = next((o for o in outros if o is not alvo and int(o.get("vida") or 0) > 0), None)
        if vivo is None:
            return []
        return [_golpe_extra("Trespassar", vivo, seed + "|trespassar", ataque, lados, dados)]
    if mid == "corte_ligeiro":
        if int(alvo.get("vida") or 0) <= 0:
            return []
        return [_golpe_extra("Corte Ligeiro", alvo, seed + "|ligeiro", ataque, lados, 1)]
    if int(alvo.get("vida") or 0) <= 0:
        return []
    if mid == "empurrao":
        zona = str(world.get("zona") or "corpo")
        if zona == "longe":
            return []
        world["zona"] = ZONAS[ZONAS.index(zona) + 1] if zona in ZONAS else "perto"
        return [f"Empurrão: {alvo.get('nome') or 'o alvo'} é jogado para longe (zona {world['zona']})."]
    if mid == "enfraquecer":
        cond.aplicar(alvo, "enfraquecido", 1)
        return [f"Enfraquecer: {alvo.get('nome') or 'o alvo'} tem desvantagem no próximo ataque."]
    if mid == "retardar":
        cond.aplicar(alvo, "lento", 1)
        return [f"Retardar: {alvo.get('nome') or 'o alvo'} não troca de zona nem foge na próxima rodada."]
    if mid == "derrubar":
        from app.engine.combat import enemy_save_bonus

        anotar(seed + "|derrubar", nome=str(alvo.get("nome") or "o inimigo"))
        _d, usado, _m = roll_d20(roller(seed + "|derrubar"), False, False)
        total = usado + enemy_save_bonus(alvo, "vigor")
        if total >= cd:
            return [f"Derrubar: {alvo.get('nome') or 'o alvo'} se firma ({total} vs CD {cd})."]
        cond.aplicar(alvo, "caido", 1)
        return [f"Derrubar: {alvo.get('nome') or 'o alvo'} vai ao chão ({total} vs CD {cd}): Caído."]
    if mid == "acossar":
        world["acossar"] = chave_alvo
        return [f"Acossar: o próximo ataque seu contra {alvo.get('nome') or 'o alvo'} tem vantagem."]
    return []


def _golpe_extra(rotulo: str, alvo: dict, seed: str, ataque: int, lados: int, dados: int) -> str:
    anotar(seed, nome=rotulo)
    rng = roller(seed)
    _d, usado, _m = roll_d20(rng, False, False)
    total = usado + ataque
    ca = int(alvo.get("ca") or 13)
    if usado == 1 or (usado != 20 and total < ca):
        return f"{rotulo} contra {alvo.get('nome') or 'o alvo'}: {usado} + {ataque} = {total} vs CA {ca} — errou."
    dano = sum(roll_die(rng, lados) for _ in range(max(1, dados))) if lados else 1
    alvo["vida"] = max(0, int(alvo.get("vida") or 0) - dano)
    alvo["ativo"] = True
    return f"{rotulo} contra {alvo.get('nome') or 'o alvo'}: {usado} + {ataque} = {total} vs CA {ca} — acerto · {dano} de dano."


def vantagem_acossar(world: dict, chave_alvo: str) -> bool:
    """Consome a marca do Acossar se o ataque é contra o alvo marcado."""
    if world.get("acossar") and world["acossar"] == chave_alvo:
        world.pop("acossar", None)
        return True
    return False
