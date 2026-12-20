"""SRD 5.2.1, Etapa 3, Lote 3: 37 monstruosidades e aberrações entram como Caçada."""

import sys
from pathlib import Path

from app import cacada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import cacada_lutas  # noqa: E402

LOTE3 = {
    "stirge", "flying-snake", "axe-beak", "grimlock", "cockatrice", "darkmantle", "rust-monster", "death-dog", "harpy",
    "hippogriff", "giant-vulture", "ankheg", "ettercap", "gibbering-mouther", "grick", "griffon", "mimic", "basilisk",
    "doppelganger", "manticore", "minotaur-of-baphomet", "owlbear", "phase-spider", "winter-wolf", "chuul", "bulette",
    "otyugh", "roper", "chimera", "drider", "medusa", "cloaker", "hydra", "behir", "remorhaz", "roc", "purple-worm",
}
FORA = {"aboleth", "merrow"}  # o Aboleth é chefe (Lote 8); o Merrow é marinho (adiado)
# Nomes do D&D que não podem aparecer no jogo (os da mitologia ficam).
NOMES_DO_DND = ("Owlbear", "Bulette", "Ankheg", "Otyugh", "Chuul", "Grick", "Grimlock", "Roper", "Cloaker", "Drider",
                "Behir", "Remorhaz", "Ettercap", "Stirge", "Mimic", "Doppelganger", "Baphomet")


def _origem(c):
    return c["origem_srd"].split(":", 1)[1]


def _do_lote():
    return {_origem(c): c for c in cacada.criaturas().values() if _origem(c) in LOTE3}


def test_os_37_entram_com_nome_proprio():
    lote = _do_lote()
    assert set(lote) == LOTE3
    assert not {_origem(c) for c in cacada.criaturas().values()} & FORA
    for c in lote.values():
        assert c["tipo"] in {"monstruosidade", "aberracao"} and c["lore"] and c["pergunta"].endswith("?")
        assert not any(n.lower() in (c["nome"] + c["lore"]).lower() for n in NOMES_DO_DND), c["nome"]


def test_olhar_que_petrifica_e_verme_ajustado():
    lote = _do_lote()
    for k in ("basilisk", "medusa"):
        assert lote[k]["especial"]["condicao"] == "petrificado" and lote[k]["especial"]["rodadas"] == 1
    verme = lote["purple-worm"]
    assert (verme["vida"], verme["ca"], verme["ataque"], verme["qtdDados"], verme["danoMod"]) == (120, 17, 9, 3, 4)


def test_heroi_do_mesmo_nivel_vence_cada_um():
    for c in _do_lote().values():
        for classe in cacada_lutas.CLASSES:
            assert cacada_lutas.taxa(classe, c["nivel"], c, lutas=20) >= cacada_lutas.MINIMO, (c["nome"], classe)
