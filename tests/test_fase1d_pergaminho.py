"""Fase 1d (pergaminho de herança, o único que ensina): o detalhe mostra o custo de PE e avisa quando a Via do herói não aprende."""
from app.items import ITEMS, detalhar, marcar_requisitos



def _um_pergaminho_de_aura():
    for v in ITEMS.values():
        tid = (v.get("mecanica") or {}).get("ensina") or ""
        if tid.startswith("aura_"):
            return v["nome"]
    raise AssertionError("nenhum pergaminho de Aura no catálogo")


def test_detalhe_do_pergaminho_mostra_o_custo_de_pe():
    attrs = {a["rotulo"]: a["valor"] for a in detalhar(_um_pergaminho_de_aura())["atributos"]}
    assert "PE" in attrs["Custo"] or "grátis" in attrs["Custo"]


def test_pergaminho_avisa_quando_a_via_nao_aprende():
    nome = _um_pergaminho_de_aura()
    outra = marcar_requisitos(nome, "mago", {}, {"classeId": "mago", "nivel": 5, "viaId": "grimorio", "reserva": "arcana"})
    mesma = marcar_requisitos(nome, "guerreiro", {}, {"classeId": "guerreiro", "nivel": 5, "viaId": "aura", "reserva": "marcial"})
    assert outra[0]["ok"] is False and "você não tem" in outra[0]["texto"]
    assert mesma[0]["ok"] is True
