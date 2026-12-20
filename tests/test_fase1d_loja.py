"""Fase 1d (loja): Pistola e Mosquete com o selo "Novo", visíveis mesmo com "Só o que minha classe usa"."""
from pathlib import Path

from app.shop import NOVIDADES_DA_LOJA, vitrine


def test_pistola_e_mosquete_vem_marcados_como_novos():
    ofertas = [o for s in vitrine()["secoes"] for o in s["ofertas"] if o.get("itemId") in NOVIDADES_DA_LOJA]
    assert {o["itemId"] for o in ofertas} == {"pistola", "mosquete"}
    assert all(o.get("novo") for o in ofertas)


def test_filtro_da_classe_mantem_o_novo_e_o_cartao_mostra_o_selo():
    loja = Path("static/loja.js").read_text(encoding="utf-8")
    assert "o.permitido !== false || o.novo" in loja
    assert 'if (o.novo) b.append(P.html("span", "inv-novo", "Novo"));' in loja
