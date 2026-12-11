"""Referências F4, peça 3: a saga C "Os Herdeiros do Inverno Parado" (L03 + L05), do nível 5 ao 8, no Gume.

Jogada de ponta a ponta pela API (o mesmo ensaio das outras sagas, com o narrador roteirizado) e conferida nas
regras de todas: 6 atos, níveis crescentes, rank C, chefes na faixa do nível, mapa, pintura prevista, criaturas no
bestiário com ficha, recompensa só de história, gancho e mapeamento em dia, nomes sem vocabulário do mar, e o fio
com A Coroa de Ferrugem (o que se fez com a Brasa muda a entrada do Passo da Geada).
"""

import json
import re
import unicodedata
from pathlib import Path

import pytest

from app import guilda
from app.banners import _PREVISTAS
from app.bestiario import CRIATURAS, dados
from app.engine.equipment import CONJUNTOS, EQUIPMENT
from app.items import ITEMS, descrever
from app.mapas import mapa_da_saga
from app.poderes_mundo import RECOMPENSAS_PODER
from app.sagas import SAGAS
from app.validar_historias import validar_historias
from tests.test_fase1_sagas_api import _jogar_saga, dados_no_maximo  # noqa: F401

SID = "herdeiros-do-inverno-parado"
RAIZ = Path(__file__).resolve().parents[1]
_MAR = ("sal", "mare", "mar", "farol", "conves", "gaivota", "porto", "cais", "onda", "naufrago", "praia", "sereia",
        "cardume", "navio", "ancora", "pirata", "salinas", "afogado", "coral", "faroleiro")


def _fold(texto):
    return unicodedata.normalize("NFKD", str(texto).lower()).encode("ascii", "ignore").decode()


def test_saga_registrada_com_seis_atos_do_nivel_5_ao_8():
    saga = SAGAS[SID]
    assert validar_historias() == []
    assert saga.rank_minimo == "C" and sorted(saga.arco_origem) == ["L03", "L05"]
    assert [a.numero for a in saga.atos] == [1, 2, 3, 4, 5, 6]
    niveis = [a.script.recommended_level for a in saga.atos]
    assert niveis == sorted(niveis) and niveis[0] == 5 and niveis[-1] == 8
    assert all(a.script.lore and a.script.kind == "saga" for a in saga.atos)
    assert all(a.script.final_enemy for a in saga.atos)
    assert all("gume" in _fold(a.script.place) for a in saga.atos)
    mapa = mapa_da_saga(SID, {})
    assert mapa["id"] == f"saga-{SID}" and mapa["resumo"].startswith("1 de 6")
    assert guilda.rank_minimo_de_roteiro("herdeiros-ato-1") == ("C", False, 1)


def test_pintura_prevista_na_capa_e_nos_atos():
    for chave in [SID, *(f"{SID}:{n}" for n in range(1, 7))]:
        assert chave in _PREVISTAS, chave


def test_criaturas_no_bestiario_no_gume_com_ficha_e_rank_c():
    por_id = {c.id: c for c in CRIATURAS}
    planejadas = {"lobo_de_limalha", "corvo_de_estanho", "estatua_de_geada", "guarda_neve_fundida"}
    ids = {a.script.final_enemy[0] for a in SAGAS[SID].atos}
    assert planejadas <= ids
    fichas = dados()["criaturas"]
    for cid in ids:
        criatura = por_id[cid]
        assert (criatura.mundo, criatura.grupo, criatura.rank) == ("Gume", "sagas", "C"), cid
        ficha = fichas[cid]
        assert ficha["lore"] and ficha["pergunta"].endswith("?") and ficha["pista"], cid
    # As vulnerabilidades e imunidades do mapeamento chegaram ao jogo.
    assert fichas["lobo_de_limalha"]["vulnerabilidades"] == ["eletrico"]
    assert fichas["corvo_de_estanho"]["imunidades"] == ["veneno"]
    assert fichas["guarda_neve_fundida"]["vulnerabilidades"] == ["fogo"] and fichas["guarda_neve_fundida"]["imunidades"] == ["frio"]


def test_avental_e_lasca_da_brasa_so_por_historia_e_sem_multiplicar_poder():
    assert CONJUNTOS["avental_tempera"]["soHistoria"] is True
    pecas = [p for p in EQUIPMENT.values() if p.get("conjunto") == "avental_tempera"]
    assert len(pecas) == 4
    for peca in pecas:
        assert len(peca["efeitos"]) == 1 and all(e.get("bonus", 1) == 1 for e in peca["efeitos"]), peca["id"]
        assert ITEMS[peca["id"]]["origem"] == ["historia"]
    entregues = {descrever(n)["id"] for a in SAGAS[SID].atos for n in RECOMPENSAS_PODER.get(a.script.id, {}).get("itens", [])}
    assert {p["id"] for p in pecas} | {"lasca_brasa"} <= entregues
    # A Brasa do mapeamento: protege do frio (como o anel), mas brilha no escuro.
    lasca = EQUIPMENT["lasca_brasa"]
    assert lasca["slot"] == "acessorio"
    assert {"tipo": "resistencia", "dano": "frio"} in lasca["efeitos"]
    assert {"tipo": "desvantagem_pericia", "pericia": "furtividade"} in lasca["efeitos"]
    assert ITEMS["lasca_brasa"]["origem"] == ["historia"]


def test_nomes_sem_vocabulario_do_mar():
    saga = SAGAS[SID]
    nomes = [saga.titulo, CONJUNTOS["avental_tempera"]["nome"], EQUIPMENT["lasca_brasa"]["nome"]]
    nomes += [d["nome"] for _, d in saga.elenco] + [n for _, n in saga.grupos] + [a.titulo for a in saga.atos]
    nomes += [a.script.final_enemy[1] for a in saga.atos] + [a.script.place for a in saga.atos]
    nomes += [p["nome"] for p in EQUIPMENT.values() if p.get("conjunto") == "avental_tempera"]
    assert [n for n in nomes if any(re.search(rf"\b{p}\b", _fold(n)) for p in _MAR)] == []


def test_gancho_e_mapeamento_marcam_a_saga_como_jogavel():
    gancho = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"][SID]
    assert gancho["forma"] == "objeto" and gancho["proximo"] == "coroa-de-ferrugem"
    mapa = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
    peca = next(c for c in mapa["conteudos"] if c["id"] == SID)
    assert peca["status"] == "jogavel" and peca["registro"] == "SAGAS"
    assert all(a["status"] == "jogavel" and a["usado_em"] == [SID] for a in mapa["arcos"] if a["id"] in ("L03", "L05"))
    assert not any(c["id"].startswith("plan-saga-herdeiros") for c in mapa["conteudos"])


def test_o_destino_da_brasa_muda_a_entrada_do_passo_da_geada():
    ato_4 = SAGAS["coroa-de-ferrugem"].atos[3]
    fios = {e["se"]["outraSaga"][1] for e in ato_4.entrada if "outraSaga" in e["se"] and e["se"]["outraSaga"][0] == SID}
    finais = {m["id"] for m in SAGAS[SID].atos[5].marcas if m.get("grupoExclusivo") == "brasa"}
    assert fios == finais == {"brasa_devolvida", "brasa_dividida", "brasa_com_albina"}


@pytest.mark.guilda
@pytest.mark.asyncio
async def test_rank_d_nao_comeca_a_saga(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "rank_d", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        personagem = store.get_character(store.user_by_username("rank_d").id, pid)
        personagem.sheet = {**(personagem.sheet or {}), "guilda": {**((personagem.sheet or {}).get("guilda") or {}), "rank": "D"}}
        store.update_character_sheet(personagem)
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "herdeiros-ato-1"})
        assert r.status_code == 409, r.text
        assert r.json()["codigo"] == "rank_insuficiente" and r.json()["rankMinimo"] == "C"
    store.close()


@pytest.mark.asyncio
async def test_herdeiros_do_inverno_parado_de_ponta_a_ponta_sem_matar_ninguem(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido defender Lúcio diante da Casa."),
        ((), "Decido deixar um vigia da Casa na boca do forno."),
        ((), "Decido aquecer as estátuas uma a uma, agora."),
        ((), "Decido trazer Cássio de volta à Casa."),
        ((), "Decido recusar a oferta e entrar todos juntos."),
        ((), "Decido dividir a Brasa entre as duas irmãs."),
    ]
    urdume = {"cerco-de-urdume": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["muralhas_desfeitas"]}}
    saga, respostas = await _jogar_saga(tmp_path, SID, rota, rank="C", campanhas_antes=urdume)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"lucio_defendido", "lobos_espantados", "iris_revelada", "forno_com_vigia", "corvo_enganado",
            "forneiro_contou", "estatuas_aquecidas", "estatua_acordada", "cassio_desmascarado", "cassio_trazido",
            "cassio_desarmado", "ferrenha_revelada", "oferta_recusada", "guarda_derretida", "camareira_contou",
            "brasa_dividida", "albina_poupada"} <= marcas
    assert not marcas & {"lobos_mortos", "corvo_destruido", "estatua_quebrada", "cassio_caido", "guarda_destruida",
                         "albina_caida", "brasa_falsa", "brasa_devolvida", "brasa_com_albina", "forno_lacrado"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # Sem brasa falsa, sem ninguém caído e sem estátua quebrada, a Regente chega sem escalar.
    abertura = respostas[("herdeiros-ato-6", "abertura")]["mundo"]
    albina = next(e for e in abertura["inimigos"] if e["id"] == "albina_frieza")
    assert albina["vida"] == 64
