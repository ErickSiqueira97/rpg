"""SRD 5.2.1, Etapa 3, Lote 1: as 50 feras e enxames caçáveis entram como Caçada."""

import sys
from pathlib import Path

from app import cacada
from app import rotina as R

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import cacada_lutas  # noqa: E402

# Os índices do SRD aprovados no Lote 1 (CR 0, montarias e marinhas ficaram para depois).
LOTE1 = {
    "giant-weasel", "blood-hawk", "mastiff", "giant-rat", "venomous-snake", "elk", "giant-wolf-spider",
    "giant-centipede", "constrictor-snake", "swarm-of-ravens", "swarm-of-bats", "swarm-of-rats", "boar",
    "giant-lizard", "wolf", "giant-bat", "panther", "pteranodon", "giant-frog", "giant-venomous-snake",
    "giant-badger", "giant-goat", "crocodile", "swarm-of-insects", "ape", "black-bear", "giant-wasp",
    "giant-spider", "giant-hyena", "lion", "dire-wolf", "giant-toad", "tiger", "brown-bear", "allosaurus",
    "giant-constrictor-snake", "swarm-of-venomous-snakes", "giant-boar", "rhinoceros", "saber-toothed-tiger",
    "polar-bear", "ankylosaurus", "giant-scorpion", "elephant", "hippopotamus", "giant-crocodile", "triceratops",
    "mammoth", "giant-ape", "tyrannosaurus-rex",
}
FORA = {"cat", "rat", "owl", "camel", "warhorse", "riding-horse", "reef-shark", "giant-octopus", "killer-whale"}


def _do_lote():
    return {c["origem_srd"].split(":", 1)[1]: c for c in cacada.criaturas().values()
            if c["origem_srd"].split(":", 1)[1] in LOTE1}


def test_as_50_entram_e_as_adiadas_nao():
    lote = _do_lote()
    assert set(lote) == LOTE1
    origens = {c["origem_srd"].split(":", 1)[1] for c in cacada.criaturas().values()}
    assert not origens & FORA
    lugares = {item["id"] for item in R.LUGARES}
    for c in lote.values():
        assert c["tipo"] == "besta" and c["lugar"] in lugares
        assert c["lore"] and c["pergunta"].endswith("?") and c["pista"]
        if "especial" in c:
            assert c["especial"]["nome"][0].isupper() and c["especial"]["cd"] <= 17
    assert len({c["nome"] for c in lote.values()}) == len(lote)


def test_enxames_resistem_a_golpe_comum():
    enxames = [c for k, c in _do_lote().items() if k.startswith("swarm-")]
    assert len(enxames) == 5
    for c in enxames:
        assert {"contundente", "perfurante", "cortante"} <= set(c["resistencias"])
        assert "agarrado" in c["imunesCondicao"]


def test_heroi_do_mesmo_nivel_vence_cada_fera():
    for c in _do_lote().values():
        for classe in cacada_lutas.CLASSES:
            assert cacada_lutas.taxa(classe, c["nivel"], c, lutas=20) >= cacada_lutas.MINIMO, (c["nome"], classe)


def test_cacada_nao_passa_do_nivel_do_heroi():
    for dia in range(1, 29):
        for nivel in (1, 3):
            for s in R.oferta_do_dia("heroi", {"nivel": nivel}, f"2026-12-{dia:02d}"):
                assert s.recommended_level <= nivel
