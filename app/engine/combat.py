"""Combate por zonas. No máximo cinco ataques no turno, fora o Surto do Espadachim."""

from __future__ import annotations

ZONES = ("corpo", "perto", "longe")
COVER = {"": 0, "meia": 2, "tres_quartos": 5, "total": None}

DAMAGE = (
    "acido", "contundente", "frio", "fogo", "energia", "eletrico", "necrotico",
    "perfurante", "veneno", "psiquico", "radiante", "cortante", "trovao",
)


# Ataque Desarmado (SRD 5.2): dano fixo 1 + modificador de Força, contundente. Sem dado para rolar.
UNARMED_SIDES = 0
UNARMED_DAMAGE = 1


def cover_bonus(kind: str) -> int | None:
    return COVER.get(kind, 0)


def apply_resistance(amount: int, damage_type: str, profile: dict) -> int:
    if profile.get("enxame"):
        # A Colmeia de Bronze: o enxame aprende o tipo de dano que sofre (vale no próximo ato).
        from app.engine.sagas_motor import aprender_dano

        aprender_dano(profile, damage_type)
    immunities = set(profile.get("imunidades") or [])
    resistances = set(profile.get("resistencias") or [])
    vulnerabilities = set(profile.get("vulnerabilidades") or [])
    if damage_type in immunities:
        return 0
    if damage_type in resistances and damage_type in vulnerabilities:
        return amount
    if damage_type in resistances:
        return amount // 2
    if damage_type in vulnerabilities:
        return amount * 2
    return amount


DANO_NOMES = {
    "acido": "ácido", "contundente": "contundente", "frio": "frio", "fogo": "fogo", "energia": "energia",
    "eletrico": "elétrico", "necrotico": "necrótico", "perfurante": "perfurante", "veneno": "veneno",
    "psiquico": "psíquico", "radiante": "radiante", "cortante": "cortante", "trovao": "trovão",
}


def resistance_note(damage_type: str, profile: dict) -> str:
    """Aviso na rolagem para afinidade: "vulnerável a fogo: dano dobrado"."""
    nome = DANO_NOMES.get(damage_type, damage_type)
    immunities = set(profile.get("imunidades") or [])
    resistances = set(profile.get("resistencias") or [])
    vulnerabilities = set(profile.get("vulnerabilidades") or [])
    if damage_type in immunities:
        return f"imune a {nome}: sem dano"
    if damage_type in resistances and damage_type in vulnerabilities:
        return ""
    if damage_type in resistances:
        return f"resiste a {nome}: metade do dano"
    if damage_type in vulnerabilities:
        return f"vulnerável a {nome}: dano dobrado"
    return ""


def enemy_save_bonus(enemy: dict, ability: str) -> int:
    """Salvaguarda do inimigo: a do roteiro, se houver; senão o ataque dele menos 2 (mínimo 0). Agourado (Peso no
    Ombro, SRD 5.2.1, Etapa 4, Lote M2) tira 1d4."""
    from app.engine.magias_srd import penalidade

    saves = enemy.get("salvaguardas") or {}
    agouro = penalidade(enemy)[0]
    if isinstance(saves, dict) and ability in saves:
        return int(saves[ability]) - agouro
    if enemy.get("salvaguarda") is not None:
        return int(enemy["salvaguarda"]) - agouro
    return max(0, int(enemy.get("ataque") or 4) - 2) - agouro


def ranged_disadvantage(zone: str, ranged: bool) -> bool:
    return bool(ranged) and zone == "corpo"


def opportunity(before: str, after: str, disengage: bool) -> bool:
    return before == "corpo" and after != "corpo" and not disengage


def attack_count(base: int, bonus_action: int = 0, surge: bool = False) -> int:
    total = base + bonus_action
    if surge:
        return total + base
    return min(5, total)


def initiative(modifier_value: int, surprised: bool, rng) -> int:
    first = rng.randint(1, 20)
    if not surprised:
        return first + modifier_value
    second = rng.randint(1, 20)
    return min(first, second) + modifier_value


def passive_perception(modifier_value: int, proficient: bool, prof: int) -> int:
    return 10 + modifier_value + (prof if proficient else 0)


def weapon_profile(class_id: str, sheet: dict, attributes: dict, zone: str = "corpo", world: dict | None = None) -> tuple[int, str, bool, str]:
    """Dado da arma/golpe, tipo de dano, se é à distância e atributo principal.

    Com `world`, usa a arma realmente equipada (regra 5e: dado e propriedades da arma).
    Com `world` que traz `equipados` e sem arma equipada, é o Ataque Desarmado do SRD 5.2: dano 1 + Força,
    contundente, sem dado (lados 0). O Punho de Aura usa o dado de Artes Marciais.
    Sem `world` ou sem `equipados` (perfil de duelo de treino, mundos antigos), cai no golpe padrão da classe.
    """
    from app.engine.math import modifier

    level = max(1, min(20, int(sheet.get("nivel") or 1)))
    agi_mod = modifier(attributes.get("agilidade", 10))
    for_mod = modifier(attributes.get("forca", 10))
    finesse = "agilidade" if agi_mod > for_mod else "forca"

    if world is not None:
        equipped = _equipped_weapon_profile(class_id, sheet, world, zone, finesse, level)
        if equipped is not None:
            return equipped
        if class_id != "punho_de_aura" and isinstance(world.get("equipados"), dict):
            # O mundo sabe o que o herói veste e não há arma: ele luta de mãos nuas.
            return UNARMED_SIDES, "contundente", False, "forca"

    if class_id == "punho_de_aura":
        sides = 6 if level < 5 else (8 if level < 11 else (10 if level < 17 else 12))
        return sides, "contundente", False, finesse
    if class_id == "furioso":
        return 12, "cortante", False, "forca"
    if class_id == "espadachim":
        return 10, "cortante", False, finesse
    if class_id == "sentinela":
        return 8, "cortante", False, "forca"
    if class_id == "cacador":
        ranged = zone != "corpo"
        return 8, "perfurante", ranged, "agilidade" if ranged else finesse
    if class_id == "artifice":
        return 10, "perfurante", True, "agilidade"
    if class_id == "sombra":
        return 8, "perfurante", False, "agilidade"  # rapieira (fase 4 do balanceamento; antes d6)
    if class_id == "cozinheiro_de_batalha":
        return 8, "contundente", False, finesse  # cutelo pesado (fase 4 do balanceamento; antes d6)
    return 6, "contundente", False, finesse


def equipped_weapon(world: dict | None, zone: str = "corpo") -> dict | None:
    """A arma que o ataque usa nessa zona (a mesma escolha de _equipped_weapon_profile)."""
    from app.engine.equipment import equipped_item

    if not isinstance(world, dict):
        return None
    return _arma_da_zona(equipped_item(world, "arma"), equipped_item(world, "distancia"), zone)


def _arma_da_zona(melee: dict | None, ranged: dict | None, zone: str) -> dict | None:
    """Fora do corpo a corpo vale a arma à distância, menos na zona perto com arma de Alcance (SRD Reach)."""
    if zone != "corpo" and ranged and not (zone == "perto" and melee and "alcance" in (melee.get("propriedades") or [])):
        return ranged
    return melee or ranged


def weapon_dice_count(world: dict | None, zone: str = "corpo") -> int:
    """Quantos dados a arma equipada rola (o Montante rola 2d6). Mãos nuas e golpe de classe: 1."""
    return max(1, min(4, int((equipped_weapon(world, zone) or {}).get("qtdDados") or 1)))


def _martial_arts_die(level: int) -> int:
    return 6 if level < 5 else (8 if level < 11 else (10 if level < 17 else 12))


def _equipped_weapon_profile(class_id: str, sheet: dict, world: dict, zone: str, finesse: str, level: int):
    from app.engine.equipment import SHIELD_IN_BASE_AC, equipped_item

    # Só arma à distância no corpo a corpo: desvantagem (5e).
    weapon = _arma_da_zona(equipped_item(world, "arma"), equipped_item(world, "distancia"), zone)
    if weapon is None:
        return None
    props = weapon.get("propriedades") or []
    is_ranged = weapon["slot"] == "distancia"
    sides = int(weapon["dado"])
    if weapon.get("escala"):
        # Arma lendária que sobe com o herói (Lâmina do Primeiro Rasgo): d8, d10 no nível 5, d12 no 11.
        sides = 8 if level < 5 else (10 if level < 11 else 12)
    has_shield = equipped_item(world, "escudo") is not None or class_id in SHIELD_IN_BASE_AC
    if "versatil" in props and weapon.get("dadoVersatil") and not has_shield:
        sides = int(weapon["dadoVersatil"])
    if class_id == "punho_de_aura" and not is_ranged and "duas_maos" not in props:
        # Artes Marciais (5e): arma de monge pode usar o dado de Artes Marciais.
        sides = max(sides, _martial_arts_die(level))
        return sides, weapon["tipoDano"], False, finesse
    if is_ranged:
        ability = "agilidade"
    elif "acuidade" in props:
        ability = finesse
    else:
        ability = "forca"
    return sides, weapon["tipoDano"], is_ranged, ability
