"""Referências F4, peça 1: a saga D "As Fendas do Chamado" (A27 + J04), do nível 3 ao 6, no Relento de Véspera.

Jogada de ponta a ponta pela API (o mesmo ensaio das outras sagas, com o narrador roteirizado) e conferida nas
regras de todas: 6 atos, níveis crescentes, rank D, chefes na faixa do nível, mapa, pintura prevista, criaturas no
bestiário com ficha, recompensa só de história, gancho e mapeamento em dia, nomes sem vocabulário do mar.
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

SID = "fendas-do-chamado"
RAIZ = Path(__file__).resolve().parents[1]
_MAR = ("sal", "mare", "mar", "farol", "conves", "gaivota", "porto", "cais", "onda", "naufrago", "praia", "sereia",
        "cardume", "navio", "ancora", "pirata", "salinas", "afogado", "coral", "faroleiro")


def _fold(texto):
    return unicodedata.normalize("NFKD", str(texto).lower()).encode("ascii", "ignore").decode()


def test_saga_registrada_com_seis_atos_do_nivel_3_ao_6():
    saga = SAGAS[SID]
    assert validar_historias() == []
    assert saga.rank_minimo == "D" and sorted(saga.arco_origem) == ["A27", "J04"]
    assert [a.numero for a in saga.atos] == [1, 2, 3, 4, 5, 6]
    niveis = [a.script.recommended_level for a in saga.atos]
    assert niveis == sorted(niveis) and niveis[0] == 3 and niveis[-1] == 6
    assert all(a.script.lore and a.script.kind == "saga" for a in saga.atos)
    assert all(a.script.final_enemy for a in saga.atos)
    mapa = mapa_da_saga(SID, {})
    assert mapa["id"] == f"saga-{SID}" and mapa["resumo"].startswith("1 de 6")
    assert guilda.rank_minimo_de_roteiro("fendas-ato-1") == ("D", False, 1)


def test_pintura_prevista_na_capa_e_nos_atos():
    for chave in [SID, *(f"{SID}:{n}" for n in range(1, 7))]:
        assert chave in _PREVISTAS, chave


def test_criaturas_no_bestiario_em_vespera_com_ficha_e_rank_d():
    por_id = {c.id: c for c in CRIATURAS}
    planejadas = {"rastejador_de_fenda", "cao_de_limiar", "sentinela_pedra_poco", "guardiao_duas_portas"}
    ids = {a.script.final_enemy[0] for a in SAGAS[SID].atos}
    assert planejadas <= ids
    fichas = dados()["criaturas"]
    for cid in ids:
        criatura = por_id[cid]
        assert (criatura.mundo, criatura.grupo, criatura.rank) == ("Véspera", "sagas", "D"), cid
        ficha = fichas[cid]
        assert ficha["lore"] and ficha["pergunta"].endswith("?") and ficha["pista"], cid
    # As vulnerabilidades do mapeamento chegaram ao jogo.
    assert fichas["guardiao_duas_portas"]["vulnerabilidades"] == ["radiante"]
    assert fichas["sentinela_pedra_poco"]["imunidades"] == ["veneno"]


def test_vestes_do_chamado_so_por_historia_e_sem_multiplicar_poder():
    assert CONJUNTOS["vestes_chamado"]["soHistoria"] is True
    pecas = [p for p in EQUIPMENT.values() if p.get("conjunto") == "vestes_chamado"]
    assert len(pecas) == 4
    for peca in pecas:
        assert len(peca["efeitos"]) == 1 and all(e.get("bonus", 1) == 1 for e in peca["efeitos"]), peca["id"]
        assert ITEMS[peca["id"]]["origem"] == ["historia"]
    entregues = {descrever(n)["id"] for a in SAGAS[SID].atos for n in RECOMPENSAS_PODER.get(a.script.id, {}).get("itens", [])}
    assert {p["id"] for p in pecas} <= entregues


def test_nomes_sem_vocabulario_do_mar():
    saga = SAGAS[SID]
    nomes = [saga.titulo, CONJUNTOS["vestes_chamado"]["nome"]]
    nomes += [d["nome"] for _, d in saga.elenco] + [n for _, n in saga.grupos] + [a.titulo for a in saga.atos]
    nomes += [a.script.final_enemy[1] for a in saga.atos] + [a.script.place for a in saga.atos]
    nomes += [p["nome"] for p in EQUIPMENT.values() if p.get("conjunto") == "vestes_chamado"]
    assert [n for n in nomes if any(re.search(rf"\b{p}\b", _fold(n)) for p in _MAR)] == []


def test_gancho_e_mapeamento_marcam_a_saga_como_jogavel():
    gancho = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"][SID]
    assert gancho["forma"] == "criatura_foge" and gancho["proximo"] == "contrato-ninho-raso"
    mapa = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
    peca = next(c for c in mapa["conteudos"] if c["id"] == SID)
    assert peca["status"] == "jogavel" and peca["registro"] == "SAGAS"
    assert all(a["status"] == "jogavel" and a["usado_em"] == [SID] for a in mapa["arcos"] if a["id"] in ("A27", "J04"))
    assert not any(c["id"].startswith("plan-saga-fendas") for c in mapa["conteudos"])


@pytest.mark.guilda
@pytest.mark.asyncio
async def test_rank_e_nao_comeca_a_saga(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "rank_e", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        personagem = store.get_character(store.user_by_username("rank_e").id, pid)
        personagem.sheet = {**(personagem.sheet or {}), "guilda": {**((personagem.sheet or {}).get("guilda") or {}), "rank": "E"}}
        store.update_character_sheet(personagem)
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "fendas-ato-1"})
        assert r.status_code == 409, r.text
        assert r.json()["codigo"] == "rank_insuficiente" and r.json()["rankMinimo"] == "D"
    store.close()


@pytest.mark.asyncio
async def test_fendas_do_chamado_de_ponta_a_ponta_sem_matar_ninguem(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido fechar a fenda muda eu mesmo, sozinho."),
        ((), "Decido desfazer o nó ali mesmo, sem lucro para ninguém."),
        ((), "Decido recusar o carimbo e seguir sem rank."),
        ((), "Decido deixar as sentinelas de guarda na pedreira."),
        ((), "Decido poupar Jonas em troca do que ele sabe da segunda porta."),
        ((), "Decido levar a chave e dividir a vigília com ela."),
    ]
    cicatriz = {"cicatriz-do-multiverso": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["no_estabilizado"]}}
    saga, respostas = await _jogar_saga(tmp_path, SID, rota, rank="D", campanhas_antes=cicatriz)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"fenda_fechada_sozinho", "rastejador_afastado", "no_desfeito", "cao_acalmado", "rank_recusado",
            "otavio_poupado", "sentinelas_de_guarda", "sentinela_acalmada", "jonas_poupado", "jonas_rendido",
            "chave_levada", "guardiao_convencido"} <= marcas
    assert not marcas & {"rastejador_morto", "cao_morto", "otavio_derrubado", "sentinela_quebrada", "jonas_morto",
                         "jonas_fugiu", "portas_fechadas", "porta_aberta"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # Sem mortes e sem Jonas solto, o Guardião chega sem escalar, e quem recusou o carimbo pode falar com ele.
    abertura = respostas[("fendas-ato-6", "abertura")]["mundo"]
    guardiao = next(e for e in abertura["inimigos"] if e["id"] == "guardiao_duas_portas")
    assert guardiao["vida"] == 56
