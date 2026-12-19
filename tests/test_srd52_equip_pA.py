"""SRD 5.2.1, Etapa 2, Parte A: as armas que faltavam, as armas de fogo e as propriedades Alcance e Recarga."""

from app.engine.combat import equipped_weapon, weapon_dice_count, weapon_profile
from app.engine.equipment import EQUIPMENT, golpe_do_heroi
from app.engine.itens_srd_armas import ARMAS, JA_EXISTEM, PRECOS
from app.engine.maestria import MAESTRIAS
from app.items import ITEMS, PROPRIEDADES, detalhar, genero, validar_catalogo
from app.shop import COMERCIANTES
from app.termos import termos_proibidos


def _ofertas() -> dict[str, int]:
    return {o["itemId"]: o["preco"] for o in COMERCIANTES["porto_vespera"]["ofertas"] if o.get("itemId")}


def test_as_25_armas_entram_com_o_formato_do_motor():
    assert len(ARMAS) == 25
    for pid, arma in ARMAS.items():
        peca = EQUIPMENT[pid]
        assert peca["slot"] in {"arma", "distancia"}, pid
        assert peca["categoria"] in {"simples", "marcial"}, pid
        assert peca["maestria"] in MAESTRIAS, pid
        assert all(p in PROPRIEDADES for p in peca["propriedades"]), pid
        assert peca["origem_srd"] == arma["origem_srd"] and peca["origem_srd"].startswith("equipment:"), pid
        item = ITEMS[pid]
        assert item["categoria"] == "arma" and item["raridade"] == "comum", pid
        assert termos_proibidos(item["nome"] + " " + item["descricao"]) == [], pid
        # Fase 1d: as armas de fogo não usam a gravura da besta (confundia); têm desenho próprio (forma arma_fogo).
        if pid in {"pistola", "mosquete"}:
            assert "arte" not in item and item["forma"] == "arma_fogo", pid
        else:
            assert item["arte"].startswith("armas/"), pid
    assert validar_catalogo() == []


def test_numeros_do_srd():
    assert (EQUIPMENT["marreta"]["dado"], EQUIPMENT["marreta"]["qtdDados"]) == (6, 2)
    assert weapon_dice_count({"equipados": {"arma": {"id": "marreta"}}}) == 2
    assert EQUIPMENT["machado_batalha"]["dadoVersatil"] == 10
    assert EQUIPMENT["zarabatana"]["dado"] == 1
    assert EQUIPMENT["mosquete"]["dado"] == 12 and "duas_maos" in EQUIPMENT["mosquete"]["propriedades"]
    assert {pid for pid, a in ARMAS.items() if "alcance" in a["propriedades"]} == {"lamina_haste", "alabarda", "pique", "chicote"}
    assert {pid for pid, a in ARMAS.items() if "recarga" in a["propriedades"]} == {"zarabatana", "besta_mao", "pistola", "mosquete"}


def test_loja_vende_pelo_custo_do_srd():
    ofertas = _ofertas()
    assert set(PRECOS) == set(ARMAS)
    for pid, preco in PRECOS.items():
        assert ofertas[pid] == preco >= 1, pid
    assert (ofertas["pistola"], ofertas["mosquete"], ofertas["cimitarra"]) == (250, 500, 25)


def test_genero_da_loja():
    assert genero("pique", EQUIPMENT["pique"]) == "hastes"
    assert genero("lanca", EQUIPMENT["lanca"]) == "hastes"
    assert genero("machadinha", EQUIPMENT["machadinha"]) == "machados"
    assert genero("maca_estrela", EQUIPMENT["maca_estrela"]) == "machados"
    assert genero("cimitarra", EQUIPMENT["cimitarra"]) == "espadas"
    assert genero("pistola", EQUIPMENT["pistola"]) == "distancia"
    assert detalhar(ITEMS["alabarda"]["nome"])["propriedades"] == ["Pesada", "Duas mãos", "Alcance"]


def test_as_que_ja_existiam_so_ganham_o_rastreio():
    assert len(JA_EXISTEM) == 25
    for pid, srd in JA_EXISTEM.items():
        assert EQUIPMENT[pid]["origem_srd"] == f"equipment:{srd}", pid
        assert ITEMS[pid]["origem_srd"] == f"equipment:{srd}", pid
    assert not set(JA_EXISTEM) & set(ARMAS)


def _mundo(arma: str, distancia: str, zona: str) -> dict:
    return {"zona": zona, "equipados": {"arma": {"id": arma}, "distancia": {"id": distancia}}}


def test_alcance_golpeia_da_zona_perto():
    assert equipped_weapon(_mundo("pique", "arco_longo", "perto"), "perto")["id"] == "pique"
    assert equipped_weapon(_mundo("pique", "arco_longo", "longe"), "longe")["id"] == "arco_longo"
    assert equipped_weapon(_mundo("pique", "arco_longo", "corpo"), "corpo")["id"] == "pique"
    # Sem Alcance, como antes: fora do corpo a corpo vale o arco.
    assert equipped_weapon(_mundo("espada_longa", "arco_longo", "perto"), "perto")["id"] == "arco_longo"
    assert golpe_do_heroi(_mundo("chicote", "arco_curto", "perto"))["arma"] == "um chicote"
    sides, tipo, ranged, atributo = weapon_profile("espadachim", {"nivel": 3}, {"forca": 10, "agilidade": 16},
                                                   "perto", _mundo("chicote", "arco_curto", "perto"))
    assert (sides, tipo, ranged, atributo) == (4, "cortante", False, "agilidade")


def test_arma_de_fogo_e_a_distancia_marcial():
    sides, tipo, ranged, atributo = weapon_profile("artifice", {"nivel": 1}, {"agilidade": 14}, "longe",
                                                   {"zona": "longe", "equipados": {"distancia": {"id": "pistola"}}})
    assert (sides, tipo, ranged, atributo) == (10, "perfurante", True, "agilidade")
