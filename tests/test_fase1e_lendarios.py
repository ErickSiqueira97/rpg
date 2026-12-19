"""Fase 1e (decisão 2 da Sasa): lendários que vêm da história.

- Os três da Cicatriz do Multiverso (rank E, começo do jogo) viram épicos nas recompensas de agora em diante, com o
  mesmo item e o mesmo efeito. Quem já ganhou mantém item, efeito e raridade.
- O Ponteiro da Meia-Noite (Escadaria) segue lendário e as Portas seguem relíquias míticas.
- Todos uma vez por herói para sempre: a recompensa da campanha em grupo não volta quando o item saiu da mochila.
"""

import pytest

from app import achado_epico
from app.inventory import agrupar
from app.items import ITEMS, LENDARIOS_DA_CICATRIZ, descrever, historia_epica
from app.poderes_mundo import conceder_recompensas, recompensa_publica
from test_grande_contencao import _comecar, gravar, mesa, mundo, rodada  # noqa: F401 (fixture)


def test_cicatriz_entrega_os_lendarios_como_epicos_com_o_mesmo_item():
    sheet: dict = {}
    world: dict = {"inventario": []}
    linhas = conceder_recompensas(sheet, world, "cicatriz-ato-6")
    assert {"Bússola que Mente", "a Lâmina do Primeiro Rasgo"} <= set(world["inventario"])  # mesmo item, mesmo nome
    assert "Bússola que Mente (épico)" in " ".join(linhas) and "Quinta Porta" in " ".join(linhas)
    assert historia_epica(sheet) == {"bussola_mente", "lamina_primeiro_rasgo"}
    conceder_recompensas(sheet, world, "cicatriz-ato-5")
    assert historia_epica(sheet) == set(LENDARIOS_DA_CICATRIZ)
    # A mochila mostra épico para quem ganhou agora...
    novo = {linha["id"]: linha for linha in agrupar(world["inventario"], historia_epica=historia_epica(sheet))}
    assert novo["bussola_mente"]["raridade"] == "epico" and novo["carta_respira"]["raridade"] == "epico"
    assert novo["lamina_primeiro_rasgo"]["raridade"] == "epico"
    # ...e as Portas seguem míticas.
    assert novo[descrever("Quinta Porta")["id"]]["raridade"] == ITEMS[descrever("Quinta Porta")["id"]]["raridade"]
    # Uma vez por herói: concluir o ato de novo não entrega nem marca de novo.
    assert conceder_recompensas(sheet, world, "cicatriz-ato-6") == []


def test_quem_ja_tinha_mantem_a_raridade_lendaria():
    antigo = {linha["id"]: linha for linha in agrupar(["Bússola que Mente", "Carta que Respira"], historia_epica=historia_epica({}))}
    assert antigo["bussola_mente"]["raridade"] == "lendario" and antigo["carta_respira"]["raridade"] == "lendario"
    # O efeito é o mesmo: o catálogo não mudou.
    assert ITEMS["bussola_mente"]["mecanica"] == {"uso": "bussola"}


def test_ponteiro_da_meia_noite_segue_lendario_e_fora_do_achado():
    assert ITEMS["ponteiro_da_meia_noite"]["raridade"] == "lendario"
    assert "ponteiro_da_meia_noite" not in achado_epico.lendarios()
    assert not set(LENDARIOS_DA_CICATRIZ) & set(achado_epico.lendarios())


def test_cartao_mostra_os_da_cicatriz_como_epicos():
    assert "Bússola que Mente (épico)" in recompensa_publica("cicatriz-ato-6")["itens"]


@pytest.mark.asyncio
async def test_item_da_campanha_em_grupo_vem_uma_vez_por_heroi(mesa):  # noqa: F811
    """Antes, a recompensa só não se repetia se o item ainda estivesse na mochila: quem vendeu ou guardou no baú
    ganhava de novo. Agora fica registrado na ficha."""
    client, p, app = mesa
    store = app.state.store
    rizzo = store.get_character(p["rizzo"]["uid"], p["rizzo"]["c"])
    rizzo.sheet = {**(rizzo.sheet or {}), "campanhasPremiadas": ["grupo-grande-contencao"]}
    store.update_character_sheet(rizzo)
    gid, _m = await _comecar(client, p)
    w, dados, _a = mundo(app, gid)
    store._db.execute("UPDATE grupos SET ato = 2 WHERE id = ?", (gid,))
    w.update(objetivoStatus="concluida", recompensaElegivel=True)
    gravar(app, gid, w, dados)
    fim = await rodada(client, p, gid)
    assert fim["resultado"] == "vitoria"
    rizzo = store.get_character(p["rizzo"]["uid"], p["rizzo"]["c"])
    sasa = store.get_character(p["sasa"]["uid"], p["sasa"]["c"])
    assert "Sino de Bolso" not in (rizzo.satchel or {}).get("inventario", [])  # já tinha recebido um dia
    assert "Sino de Bolso" in (sasa.satchel or {}).get("inventario", [])
    assert "grupo-grande-contencao" in sasa.sheet["campanhasPremiadas"]
