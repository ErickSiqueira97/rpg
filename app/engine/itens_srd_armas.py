"""SRD 5.2.1, Etapa 2, Parte A: as armas do SRD que faltavam e as duas armas de fogo.

Mesmo formato das armas que já existem (app/engine/equipment.py): dado, tipo de dano, propriedades e maestria do
SRD. Nenhuma é mágica nem tem efeito: são as armas comuns da Loja do Porto, pelo custo do SRD em ouro (mínimo 1).

Propriedades de arma do SRD (os 10 registros de weapon-properties):
- acuidade, arremesso, duas mãos, leve, munição, pesada e versátil já eram regra do jogo;
- Alcance (Reach) vira `alcance`: na zona perto, o herói golpeia com essa arma de mão mesmo levando uma arma à
  distância (app/engine/combat.py, equipped_weapon); sem ela, na zona perto vale a arma à distância;
- Distância (Range) já é a regra das zonas;
- Recarga (Loading) vira `recarga`: só texto na ficha, porque o jogo resolve uma ação por mensagem.
A munição continua sem contagem.
"""

from __future__ import annotations


def _arma(pid: str, nome: str, srd: str, *, categoria: str, dado: int, dano: str, maestria: str,
          props: tuple[str, ...] = (), distancia: bool = False, **extra) -> dict:
    return {"id": pid, "nome": nome, "slot": "distancia" if distancia else "arma", "categoria": categoria,
            "dado": dado, "maestria": maestria, "tipoDano": dano, "propriedades": list(props),
            "origem_srd": f"equipment:{srd}", **extra}


ARMAS: dict[str, dict] = {a["id"]: a for a in (
    # Simples, corpo a corpo.
    _arma("clava", "uma clava", "club", categoria="simples", dado=4, dano="contundente", maestria="retardar", props=("leve",)),
    _arma("clava_grande", "uma clava grande", "greatclub", categoria="simples", dado=8, dano="contundente",
          maestria="empurrao", props=("duas_maos",)),
    _arma("foice", "uma foice", "sickle", categoria="simples", dado=4, dano="cortante", maestria="corte_ligeiro", props=("leve",)),
    _arma("machadinha", "uma machadinha", "handaxe", categoria="simples", dado=6, dano="cortante", maestria="acossar",
          props=("leve", "arremesso")),
    _arma("martelo_leve", "um martelo leve", "light-hammer", categoria="simples", dado=4, dano="contundente",
          maestria="corte_ligeiro", props=("leve", "arremesso")),
    _arma("azagaia", "uma azagaia", "javelin", categoria="simples", dado=6, dano="perfurante", maestria="retardar",
          props=("arremesso",)),
    _arma("lanca", "uma lança", "spear", categoria="simples", dado=6, dano="perfurante", maestria="enfraquecer",
          props=("arremesso", "versatil"), dadoVersatil=8),
    # Simples, à distância.
    _arma("dardo", "um dardo", "dart", categoria="simples", dado=4, dano="perfurante", maestria="acossar",
          props=("acuidade", "arremesso"), distancia=True),
    _arma("funda", "uma funda", "sling", categoria="simples", dado=4, dano="contundente", maestria="retardar",
          props=("municao",), distancia=True),
    # Marciais, corpo a corpo.
    _arma("machado_batalha", "um machado de batalha", "battleaxe", categoria="marcial", dado=8, dano="cortante",
          maestria="derrubar", props=("versatil",), dadoVersatil=10),
    _arma("mangual", "um mangual", "flail", categoria="marcial", dado=8, dano="contundente", maestria="enfraquecer"),
    _arma("maca_estrela", "uma maça-estrela", "morningstar", categoria="marcial", dado=8, dano="perfurante",
          maestria="enfraquecer"),
    _arma("martelo_guerra", "um martelo de guerra", "warhammer", categoria="marcial", dado=8, dano="contundente",
          maestria="empurrao", props=("versatil",), dadoVersatil=10),
    _arma("picareta_guerra", "uma picareta de guerra", "war-pick", categoria="marcial", dado=8, dano="perfurante",
          maestria="enfraquecer", props=("versatil",), dadoVersatil=10),
    _arma("cimitarra", "uma cimitarra", "scimitar", categoria="marcial", dado=6, dano="cortante", maestria="corte_ligeiro",
          props=("acuidade", "leve")),
    _arma("tridente", "um tridente", "trident", categoria="marcial", dado=8, dano="perfurante", maestria="derrubar",
          props=("arremesso", "versatil"), dadoVersatil=10),
    _arma("marreta", "uma marreta", "maul", categoria="marcial", dado=6, qtdDados=2, dano="contundente", maestria="derrubar",
          props=("pesada", "duas_maos")),
    _arma("lamina_haste", "uma lâmina de haste", "glaive", categoria="marcial", dado=10, dano="cortante", maestria="raspao",
          props=("pesada", "duas_maos", "alcance")),
    _arma("alabarda", "uma alabarda", "halberd", categoria="marcial", dado=10, dano="cortante", maestria="trespassar",
          props=("pesada", "duas_maos", "alcance")),
    _arma("pique", "um pique", "pike", categoria="marcial", dado=10, dano="perfurante", maestria="empurrao",
          props=("pesada", "duas_maos", "alcance")),
    _arma("chicote", "um chicote", "whip", categoria="marcial", dado=4, dano="cortante", maestria="retardar",
          props=("acuidade", "alcance")),
    # Marciais, à distância (a zarabatana fere 1: dado de 1 lado).
    _arma("zarabatana", "uma zarabatana", "blowgun", categoria="marcial", dado=1, dano="perfurante", maestria="acossar",
          props=("municao", "recarga"), distancia=True),
    _arma("besta_mao", "uma besta de mão", "hand-crossbow", categoria="marcial", dado=6, dano="perfurante",
          maestria="acossar", props=("municao", "leve", "recarga"), distancia=True),
    _arma("pistola", "uma pistola", "pistol", categoria="marcial", dado=10, dano="perfurante", maestria="acossar",
          props=("municao", "recarga"), distancia=True),
    _arma("mosquete", "um mosquete", "musket", categoria="marcial", dado=12, dano="perfurante", maestria="retardar",
          props=("municao", "recarga", "duas_maos"), distancia=True),
)}

# Preço na Loja do Porto: o custo do SRD em ouro (prata e cobre ficam em 1 Runa).
PRECOS = {
    "clava": 1, "clava_grande": 1, "foice": 1, "machadinha": 5, "martelo_leve": 2, "azagaia": 1, "lanca": 1, "dardo": 1,
    "funda": 1, "machado_batalha": 10, "mangual": 10, "maca_estrela": 15, "martelo_guerra": 15, "picareta_guerra": 5,
    "cimitarra": 25, "tridente": 5, "marreta": 10, "lamina_haste": 20, "alabarda": 20, "pique": 5, "chicote": 2,
    "zarabatana": 10, "besta_mao": 75, "pistola": 250, "mosquete": 500,
}

# Gravura provisória: a da arma do jogo mais parecida, até a arte própria (fica no item, fora da primeira tela).
ARTE_PROVISORIA = {
    "clava": "maca", "clava_grande": "maca", "foice": "adaga", "machadinha": "machado-grande", "martelo_leve": "maca",
    "azagaia": "bordao", "lanca": "bordao", "dardo": "adaga", "funda": "arco-curto", "machado_batalha": "machado-grande",
    "mangual": "maca", "maca_estrela": "maca", "martelo_guerra": "maca", "picareta_guerra": "machado-grande",
    "cimitarra": "espada-curta", "tridente": "bordao", "marreta": "maca", "lamina_haste": "bordao",
    "alabarda": "machado-grande", "pique": "bordao", "chicote": "bordao", "zarabatana": "bordao",
    "besta_mao": "besta-leve", "pistola": "besta-leve", "mosquete": "besta-pesada",
}

# Armas, armaduras e escudo que o jogo já tinha: só ganham o rastreio (regra 3, não duplicar).
JA_EXISTEM = {
    "adaga": "dagger", "bordao": "quarterstaff", "maca": "mace", "espada_curta": "shortsword",
    "espada_longa": "longsword", "rapieira": "rapier", "montante": "greatsword", "machado_grande": "greataxe",
    "arco_curto": "shortbow", "arco_longo": "longbow", "besta_leve": "light-crossbow", "besta_pesada": "heavy-crossbow",
    "acolchoada": "padded-armor", "couro": "leather-armor", "couro_batido": "studded-leather-armor",
    "gibao_peles": "hide-armor", "camisao_malha": "chain-shirt", "brunea": "scale-mail", "peitoral_aco": "breastplate",
    "meia_armadura": "half-plate-armor", "cota_aneis": "ring-mail", "cota_malha": "chain-mail", "talas": "splint-armor",
    "placas": "plate-armor", "broquel": "shield",
}


_TEXTO_ALCANCE = " De haste: na zona perto, o golpe é com ela, mesmo levando uma arma à distância."
_TEXTO_RECARGA = " Recarga: um disparo por vez."


def _descricao(arma: dict) -> str:
    base = "Arma à distância do SRD 5.2." if arma["slot"] == "distancia" else "Arma corpo a corpo do SRD 5.2."
    props = arma["propriedades"]
    return base + (_TEXTO_ALCANCE if "alcance" in props else "") + (_TEXTO_RECARGA if "recarga" in props else "")


def montar(equipamento: dict) -> dict:
    """As armas novas (sem sobrescrever nada) e o rastreio nas que já existiam."""
    for pid, srd in JA_EXISTEM.items():
        if pid in equipamento:
            equipamento[pid]["origem_srd"] = f"equipment:{srd}"
    novas = {pid: {**arma, "catalogo": {"descricao": _descricao(arma), "arte": "armas/" + ARTE_PROVISORIA[pid]}}
             for pid, arma in ARMAS.items() if pid not in equipamento}
    azagaia = equipamento.get("azagaia") or novas.get("azagaia")
    if azagaia and "azagaia_relampago" not in equipamento:
        novas["azagaia_relampago"] = _azagaia_relampago(azagaia)
    return novas


def _azagaia_relampago(base: dict) -> dict:
    """A Azagaia do Relâmpago (javelin-of-lightning, SRD 5.2.1, Etapa 4, Lote M4): a azagaia do jogo que, uma vez
    por missão, vira um raio em linha (o mesmo raio da Descarga em Linha, mais fraco)."""
    copia = {k: v for k, v in base.items() if k not in {"id", "nome", "catalogo", "origem_srd", "efeitos"}}
    raio = {"tipo": "uso_por_missao", "usos": 1, "descricao": "a azagaia vira um raio em linha", "alvo": "inimigos",
            "dano": [4, 6], "tipoDano": "eletrico", "cd": 13, "salvaguarda": "agilidade"}
    return {**copia, "id": "azagaia_relampago", "nome": "a Azagaia do Relâmpago", "efeitos": [*(base.get("efeitos") or []), raio],
            "catalogo": {"raridade": "incomum", "origem": ["loja"], "arte": "armas/" + ARTE_PROVISORIA["azagaia"],
                         "descricao": "Azagaia que guarda um raio. Uma vez por missão, lançada, vira um raio em linha: "
                                      "4d6 de dano elétrico nos inimigos à frente (Agilidade CD 13 reduz à metade)."},
            "origem_srd": "magic-items:javelin-of-lightning"}
