"""Árvore de Habilidades, Lote A1, PR6 — A VIRADA: taxas dos Mestres por reserva (aprovadas pelo Erick em
21/12 20:14) e a porta da migração (`rotas_arvore.garantir_arvore`).

- Taxas: plena/pacto 75/300/750; meia 150/800/1800; marcial e sem reserva só têm o 1º Mestre (75) — os
  Mestres 2 e final não existem pra eles (recusa clara, sem mutar nada; a tela nem os mostra).
- A porta: com a Árvore ligada, o herói sem Árvore migra na primeira rota dela, uma vez só; técnica sem nó
  vira Runas na carteira com chave de idempotência. Os casos-modelo oficiais (Wendel e Tizatto) passam pela
  porta de verdade, pela API, e não perdem nada.
"""

import httpx
import pytest

from app import arvore
from app.arvore import (MESTRES, TAXAS_MESTRES, arvore_nova, concluir_mestre, mestres_do_heroi, nos,
                        taxa_do_mestre, utilizaveis)
from app.arvore_tela import estado_arvore
from app.config import Settings
from app.factory import create_app
from app.techniques import aprendidas_legado
from tests import test_arvore as _casos

ALTOS = {"FOR": 18, "DES": 18, "CON": 18, "INT": 18, "SAB": 18, "CAR": 18}


class _Ligada:
    feature_arvore = True


LIGADA = _Ligada()


def _proprios(via: str, quantidade: int) -> dict:
    """Nós próprios acesos (origem ponto) das camadas 0–1 do tronco — investimento pros Mestres."""
    ids = [tid for tid, no in nos().items() if no["tronco"] == via and no["camada"] <= 1]
    return {tid: {"origem": "ponto"} for tid in ids[:quantidade]}


def heroi(reserva="plena", via="grimorio", nivel=9, proprios=9, mestres=()):
    sheet = {"classeId": "grimorista", "nivel": nivel, "reserva": reserva, "viaId": via,
             "guilda": {"rank": "B"}, "peMax": 8}
    arv = arvore_nova()
    arv["nos"] = _proprios(via, proprios)
    arv["gastos"] = proprios
    arv["mestres"] = {m: {"em": 1, "runas": 0} for m in mestres}
    sheet["arvore"] = arv
    return sheet


# ------------------------------------------------------------------ a tabela aprovada


def test_tabela_das_taxas_e_a_aprovada_e_a_fonte_unica():
    assert TAXAS_MESTRES == {"plena": (75, 300, 750), "pacto": (75, 300, 750), "meia": (150, 800, 1800),
                             "marcial": (75,), "nenhuma": (75,)}
    # O `runas` de MESTRES é a taxa da reserva plena — as duas escritas da mesma régua não divergem.
    assert tuple(m["runas"] for m in MESTRES) == TAXAS_MESTRES["plena"] == TAXAS_MESTRES["pacto"]
    assert [m["id"] for m in mestres_do_heroi(heroi(reserva="meia"))] == ["1", "2", "3"]
    assert [m["id"] for m in mestres_do_heroi(heroi(reserva="marcial", via="aura"))] == ["1"]
    assert [m["id"] for m in mestres_do_heroi(heroi(reserva="nenhuma"))] == ["1"]
    assert taxa_do_mestre(heroi(reserva="meia"), MESTRES[1]) == 800
    assert taxa_do_mestre(heroi(reserva="marcial", via="aura"), MESTRES[1]) is None


def test_concluir_mestre_cobra_a_taxa_da_reserva_plena():
    sheet, satchel = heroi(reserva="plena"), {"runas": 75 + 300 + 750}
    for mestre, taxa in (("1", 75), ("2", 300), ("3", 750)):
        saida = concluir_mestre(sheet, satchel, mestre, agora=2, settings=LIGADA)
        assert saida["ok"] is True and saida["runasCobradas"] == taxa
    assert satchel["runas"] == 0
    assert sheet["arvore"]["historico"][-1]["runas"] == 750


def test_concluir_mestre_meia_reserva_paga_o_dobro_da_regua():
    sheet, satchel = heroi(reserva="meia", nivel=17), {"runas": 150}
    saida = concluir_mestre(sheet, satchel, "1", agora=2, settings=LIGADA)
    assert saida["ok"] is True and saida["runasCobradas"] == 150 and satchel["runas"] == 0
    pobre = heroi(reserva="meia", nivel=17)
    saida = concluir_mestre(pobre, {"runas": 149}, "1", agora=2, settings=LIGADA)
    assert saida["ok"] is False and "cobra 150 Runas" in saida["linhas"][0]


@pytest.mark.parametrize("reserva,via", [("marcial", "aura"), ("nenhuma", "grimorio")])
def test_mestre_2_e_final_nao_existem_para_marcial_e_sem_reserva(reserva, via):
    sheet, satchel = heroi(reserva=reserva, via=via), {"runas": 99_999}
    for mestre in ("2", "3"):
        saida = concluir_mestre(sheet, satchel, mestre, agora=2, settings=LIGADA)
        assert saida["ok"] is False and "não existe para a sua reserva" in saida["linhas"][0]
    assert satchel["runas"] == 99_999 and sheet["arvore"]["mestres"] == {}
    # O 1º existe e libera o dip, a 75 — como a decisão manda.
    saida = concluir_mestre(sheet, satchel, "1", agora=2, settings=LIGADA)
    assert saida["ok"] is True and saida["runasCobradas"] == 75


def test_portao_do_aprender_cobra_a_taxa_da_reserva():
    meia = heroi(reserva="meia", nivel=5, proprios=3)
    motivo, mestre = arvore._portao_de_mestre(meia, {"runas": 149}, 2)
    assert "cobra 150 Runas" in motivo and mestre["runas"] == 150
    motivo, mestre = arvore._portao_de_mestre(meia, {"runas": 150}, 2)
    assert motivo == "" and mestre["runas"] == 150


def test_tela_mostra_so_os_mestres_da_reserva_com_a_taxa_dela():
    marcial = estado_arvore(heroi(reserva="marcial", via="aura"), ALTOS, 0)
    assert [(m["id"], m["runas"]) for m in marcial["mestres"]] == [("1", 75)]
    meia = estado_arvore(heroi(reserva="meia", nivel=17), ALTOS, 0)
    assert [(m["id"], m["runas"]) for m in meia["mestres"]] == [("1", 150), ("2", 800), ("3", 1800)]


# ------------------------------------------------------------------ a porta da migração (pela API)


def _app(tmp_path):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                               feature_arvore=True))


def _todas(store):
    rows = store._db.execute("SELECT user_id, id FROM characters").fetchall()
    return [store.get_character(r["user_id"], r["id"]) for r in rows]


async def _heroi_legado(client, store, sheet):
    token = (await client.post("/api/cadastro", json={"usuario": "porta", "senha": "segredo123",
                                                      "termo": True})).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    body = {"nome": "Lis", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Grimorista",
            "classe": "grimorista", "raca": "longevo", "via": "grimorio",
            "atributos": {"forca": 8, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 15,
                          "essencia": 10},
            "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    cid = (await client.post("/api/personagens", headers=h, json=body)).json()["id"]
    character = next(c for c in _todas(store) if c.id == cid)
    character.sheet = {**sheet, "escala": "5e"}  # sem a escala, a leitura reconstrói a ficha do arquétipo
    store.update_character(character)
    return h, cid


def _ficha(store, cid):
    return next(c for c in _todas(store) if c.id == cid)


@pytest.mark.asyncio
async def test_porta_migra_o_tizatto_na_primeira_visita_e_nunca_de_novo(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, cid = await _heroi_legado(client, store, _casos.tizatto_like())
        # O "antes" honesto é a ficha como o jogo a lê (a leitura enriquece marcos e grava de volta).
        antes = aprendidas_legado(_ficha(store, cid).sheet)
        estado = (await client.get(f"/api/personagens/{cid}/arvore", headers=h)).json()
        assert estado["temArvore"] is True
        gravada = _ficha(store, cid).sheet
        assert len(gravada["arvore"]["nos"]) == 24  # o caso oficial: 24 nós de herança, excesso zero
        assert sorted(utilizaveis(gravada)) == sorted(antes)  # nada se perdeu na virada
        assert [e["tipo"] for e in gravada["arvore"]["historico"]] == ["migracao"]
        # Segunda visita: a porta não remigra nem mexe em nada.
        await client.get(f"/api/personagens/{cid}/arvore", headers=h)
        de_novo = _ficha(store, cid).sheet
        assert de_novo["arvore"] == gravada["arvore"]


@pytest.mark.asyncio
async def test_porta_migra_o_wendel_sem_tocar_nas_habilidades(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, cid = await _heroi_legado(client, store, _casos.wendel_like())
        estado = (await client.get(f"/api/personagens/{cid}/arvore", headers=h)).json()
        assert estado["temArvore"] is True and estado["saldo"] == 20
        gravada = _ficha(store, cid).sheet
        assert gravada["habilidades"] == _casos.WENDEL_HABILIDADES
        assert gravada["arvore"]["nos"] == {} and utilizaveis(gravada) == []


@pytest.mark.asyncio
async def test_virada_o_app_padrao_serve_a_arvore_e_migra(tmp_path):
    # Sem passar feature_arvore: o padrão do Settings É a Árvore ligada (a virada).
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        saude = (await client.get("/api/saude")).json()
        assert saude["arvore"] is True
        h, cid = await _heroi_legado(client, store, _casos.tizatto_like())
        estado = (await client.get(f"/api/personagens/{cid}/arvore", headers=h)).json()
        assert estado["temArvore"] is True and len(estado["nos"]) == 209


@pytest.mark.asyncio
async def test_porta_credita_as_runas_da_tecnica_sem_no_uma_unica_vez(tmp_path, monkeypatch):
    migrar_real = arvore.migrar

    def migrar_com_sem_no(sheet, satchel=None, agora=None, indice=None):
        resultado = migrar_real(sheet, satchel, agora, indice)
        resultado["relatorio"] = {**resultado["relatorio"], "runas": 350,
                                  "semNo": [{"id": "grimorio_relampago", "circulo": 2, "runas": 350}]}
        return resultado

    monkeypatch.setattr(arvore, "migrar", migrar_com_sem_no)
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, cid = await _heroi_legado(client, store, _casos.tizatto_like())
        await client.get(f"/api/personagens/{cid}/arvore", headers=h)
        await client.get(f"/api/personagens/{cid}/arvore", headers=h)
        assert store.wallet_balance("personagem", cid, "runas", 10) == 350
