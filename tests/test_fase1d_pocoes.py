"""Fase 1d ("poção contra CD"): todo consumível de beber aplica o efeito pelo texto, sem cair num teste."""
from app.engine.pocao_texto import _bebivel, item_citado
from app.items import ITEMS


def test_pocoes_que_so_tiram_condicao_ou_dao_pv_temporario_sao_bebiveis():
    for nome in ("Poção do Sumiço", "Elixir da Saúde Limpa", "Poção da Vitalidade"):
        assert _bebivel(nome), nome


def test_todo_consumivel_que_nao_e_frasco_veneno_ou_copo_e_bebivel():
    for item in ITEMS.values():
        if item.get("categoria") != "consumivel":
            continue
        m = item.get("mecanica") or {}
        if m.get("arremesso") or m.get("lamina") or m.get("copo"):
            continue
        assert _bebivel(item["nome"]), item["nome"]


def test_bebo_o_elixir_cita_o_item_da_mochila():
    mundo = {"inventario": ["Elixir da Saúde Limpa"]}
    assert item_citado(mundo, "bebo o elixir da saude limpa") == "Elixir da Saúde Limpa"
