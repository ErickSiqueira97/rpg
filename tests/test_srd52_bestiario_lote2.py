"""SRD 5.2.1, Etapa 3, Lote 2: 19 foras da lei e 5 licantropos entram como Caçada."""

import sys
from pathlib import Path

from app import cacada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import cacada_lutas  # noqa: E402

FORAS_DA_LEI = {
    "bandit", "cultist", "tough", "pirate", "spy", "bandit-captain", "berserker", "cultist-fanatic", "druid", "priest",
    "vampire-familiar", "warrior-veteran", "knight", "tough-boss", "gladiator", "mage", "pirate-captain", "assassin",
    "archmage",
}
LICANTROPOS = {"wererat-hybrid", "werewolf-hybrid", "wereboar-hybrid", "weretiger-hybrid", "werebear-hybrid"}
LOTE2 = FORAS_DA_LEI | LICANTROPOS
# Gente comum ou da lei, e as outras formas dos licantropos (a Caçada usa só a híbrida).
FORA = {"commoner", "guard", "guard-captain", "noble", "warrior-infantry", "priest-acolyte", "scout",
        *(f"were{a}-{f}" for a in ("rat", "wolf", "boar", "tiger", "bear") for f in ("human",)),
        "wererat-rat", "werewolf-wolf", "wereboar-boar", "weretiger-tiger", "werebear-bear"}
CONJURADORES = {"cultist-fanatic", "druid", "priest", "mage", "archmage"}


def _origem(c):
    return c["origem_srd"].split(":", 1)[1]


def _do_lote():
    return {_origem(c): c for c in cacada.criaturas().values() if _origem(c) in LOTE2}


def test_os_24_entram_e_os_de_fora_nao():
    lote = _do_lote()
    assert set(lote) == LOTE2
    assert not {_origem(c) for c in cacada.criaturas().values()} & FORA
    for k, c in lote.items():
        assert c["tipo"] == ("monstruosidade" if k in LICANTROPOS else "humanoide"), k
        assert c["lore"] and c["pergunta"].endswith("?") and c["pista"]
    assert not any("Pirata" in c["nome"] for c in lote.values())  # nomes de terra


def test_conjurador_tem_uma_magia_como_acao_especial():
    lote = _do_lote()
    for k in CONJURADORES:
        esp = lote[k]["especial"]
        assert esp["cd"] <= 17 and (esp.get("dano") or esp.get("condicao")), k
    assert lote["mage"]["especial"]["tipoDano"] == "fogo"
    assert lote["archmage"]["especial"]["dano"][0] <= 6


def test_mordida_do_licantropo_nao_passa_a_maldicao():
    for k in LICANTROPOS:
        esp = _do_lote()[k]["especial"]
        assert esp["nome"].endswith("Maldita") and esp.get("dano") and "condicao" not in esp, k


def test_heroi_do_mesmo_nivel_vence_cada_um():
    for c in _do_lote().values():
        for classe in cacada_lutas.CLASSES:
            assert cacada_lutas.taxa(classe, c["nivel"], c, lutas=20) >= cacada_lutas.MINIMO, (c["nome"], classe)
