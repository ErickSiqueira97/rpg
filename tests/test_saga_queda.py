"""Plano de melhoria de 15/12, item 1c: a saga A "O Dia em que Véspera Caiu" (A09 + L09), do nível 13 ao 16.

Jogada de ponta a ponta pela API (o mesmo ensaio das outras sagas, com o narrador roteirizado) e conferida nas
regras de todas: 6 atos, níveis crescentes, rank A, chefes na faixa do nível e no passo de As Seis Eras de Véspera
(a outra saga A desses níveis), mapa, pintura prevista, criaturas no bestiário com ficha, recompensa só de história,
gancho e mapeamento em dia, nomes sem vocabulário do mar, os fios com A Cicatriz do Multiverso e A Companhia que Bebe a Terra, e o
vilão que pode ser vencido convencendo.
"""

import json
import re
import unicodedata
from pathlib import Path

import pytest

from app import guilda
from app.banners import _PREVISTAS
from app.bestiario import CRIATURAS, dados
from app.engine.equipment import EQUIPMENT
from app.items import ITEMS, descrever
from app.mapas import mapa_da_saga
from app.poderes_mundo import RECOMPENSAS_PODER, tipo_de
from app.sagas import SAGAS
from app.validar_historias import validar_historias
from tests.test_fase1_sagas_api import _jogar_saga, dados_no_maximo  # noqa: F401

SID = "dia-em-que-vespera-caiu"
RAIZ = Path(__file__).resolve().parents[1]
_MAR = ("sal", "mare", "mar", "farol", "conves", "gaivota", "porto", "cais", "onda", "naufrago", "praia", "sereia",
        "cardume", "navio", "ancora", "pirata", "salinas", "afogado", "coral", "faroleiro")


def _fold(texto):
    return unicodedata.normalize("NFKD", str(texto).lower()).encode("ascii", "ignore").decode()


def test_saga_registrada_com_seis_atos_do_nivel_13_ao_16_em_vespera():
    saga = SAGAS[SID]
    assert validar_historias() == []
    assert saga.rank_minimo == "A" and sorted(saga.arco_origem) == ["A09", "L09"]
    assert [a.numero for a in saga.atos] == [1, 2, 3, 4, 5, 6]
    niveis = [a.script.recommended_level for a in saga.atos]
    assert niveis == sorted(niveis) and niveis[0] == 13 and niveis[-1] == 16
    assert all(a.script.lore and a.script.kind == "saga" and a.script.final_enemy for a in saga.atos)
    assert all("vespera" in _fold(a.script.place) for a in saga.atos)
    mapa = mapa_da_saga(SID, {})
    assert mapa["id"] == f"saga-{SID}" and mapa["resumo"].startswith("1 de 6")
    assert guilda.rank_minimo_de_roteiro("queda-ato-1") == ("A", False, 1)


def test_chefes_crescem_e_seguem_o_passo_da_outra_saga_a():
    vidas = [a.script.final_enemy[2] for a in SAGAS[SID].atos]
    cas = [a.script.final_enemy[3] for a in SAGAS[SID].atos]
    assert vidas == sorted(vidas) and cas == sorted(cas)
    areal = {a.script.recommended_level: a.script.final_enemy[2]
             for a in SAGAS["seis-eras-de-vespera"].atos if a.script.final_enemy}
    for ato in SAGAS[SID].atos:
        nivel, vida = ato.script.recommended_level, ato.script.final_enemy[2]
        if nivel in areal:
            assert abs(vida - areal[nivel]) <= 10, (ato.script.id, vida, areal[nivel])


def test_pintura_prevista_na_capa_e_nos_atos():
    for chave in [SID, *(f"{SID}:{n}" for n in range(1, 7))]:
        assert chave in _PREVISTAS, chave


def test_criaturas_no_bestiario_em_vespera_com_ficha_e_rank_a():
    por_id = {c.id: c for c in CRIATURAS}
    planejadas = {"gaviao_de_ruina", "corpo_emprestado", "eco_de_escombro", "peso_que_cai"}
    ids = {a.script.final_enemy[0] for a in SAGAS[SID].atos}
    assert planejadas <= ids
    fichas = dados()["criaturas"]
    for cid in ids:
        criatura = por_id[cid]
        assert (criatura.mundo, criatura.grupo, criatura.rank) == ("Véspera", "sagas", "A"), cid
        ficha = fichas[cid]
        assert ficha["lore"] and ficha["pergunta"].endswith("?") and ficha["pista"], cid
    assert fichas["corpo_emprestado"]["vulnerabilidades"] == ["eletrico"] and fichas["corpo_emprestado"]["imunidades"] == ["veneno"]
    assert fichas["eco_de_escombro"]["vulnerabilidades"] == ["radiante"]
    assert fichas["peso_que_cai"]["vulnerabilidades"] == ["radiante"] and fichas["peso_que_cai"]["imunidades"] == ["psiquico"]


def test_recompensas_ja_existem_no_motor_e_o_elmo_nao_multiplica_poder():
    golpes = [RECOMPENSAS_PODER[f"queda-ato-{n}"]["poderes"] for n in (2, 4)]
    assert golpes == [["deducao"], ["faro"]] and all(tipo_de(g[0]) == "habilidade" for g in golpes)
    elmo = descrever(RECOMPENSAS_PODER["queda-ato-6"]["itens"][0])
    assert elmo["id"] == "elmo_sem_rosto" and ITEMS["elmo_sem_rosto"]["origem"] == ["historia"]
    # A mesma resistência do Broche do Anteparo, com um preço: ninguém reconhece quem o usa.
    efeitos = EQUIPMENT["elmo_sem_rosto"]["efeitos"]
    assert EQUIPMENT["broche_anteparo"]["efeitos"][0] in efeitos
    assert {"tipo": "desvantagem_pericia", "pericia": "persuasao"} in efeitos and len(efeitos) == 2


def test_nomes_sem_vocabulario_do_mar():
    saga = SAGAS[SID]
    nomes = [saga.titulo, EQUIPMENT["elmo_sem_rosto"]["nome"]]
    nomes += [d["nome"] for _, d in saga.elenco] + [n for _, n in saga.grupos] + [a.titulo for a in saga.atos]
    nomes += [a.script.final_enemy[1] for a in saga.atos] + [a.script.place for a in saga.atos]
    assert [n for n in nomes if any(re.search(rf"\b{p}\b", _fold(n)) for p in _MAR)] == []


def test_gancho_e_mapeamento_marcam_a_saga_como_jogavel():
    gancho = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"][SID]
    assert gancho["forma"] == "npc_volta" and gancho["proximo"] == "seis-eras-de-vespera"
    mapa = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
    peca = next(c for c in mapa["conteudos"] if c["id"] == SID)
    assert peca["status"] == "jogavel" and peca["registro"] == "SAGAS"
    assert all(a["status"] == "jogavel" and a["usado_em"] == [SID] for a in mapa["arcos"] if a["id"] in ("A09", "L09"))
    assert not any(c["id"] == "plan-saga-dia-em-que-a-cidade-caiu" for c in mapa["conteudos"])
    assert all(c["status"] == "jogavel" for c in mapa["criaturas"] if c["universo"] == "uni-saga-dia-em-que-a-cidade-caiu")


def test_fios_e_entradas_usam_marcas_que_existem():
    for ato in SAGAS[SID].atos:
        for regra in ato.entrada:
            if "outraSaga" in regra["se"]:
                outra, marca = regra["se"]["outraSaga"]
                assert marca in {m["id"] for a in SAGAS[outra].atos for m in a.marcas}, (ato.numero, outra, marca)
    vistas: set[str] = set()
    for ato in SAGAS[SID].atos:
        citadas = set(re.findall(r"'marca': '(\w+)'", str(ato.entrada)))
        assert citadas <= vistas, (ato.numero, citadas - vistas)
        vistas |= {m["id"] for m in ato.marcas}


@pytest.mark.guilda
@pytest.mark.asyncio
async def test_rank_b_nao_comeca_a_saga(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "rank_b", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        personagem = store.get_character(store.user_by_username("rank_b").id, pid)
        personagem.sheet = {**(personagem.sheet or {}), "guilda": {**((personagem.sheet or {}).get("guilda") or {}), "rank": "B"}}
        store.update_character_sheet(personagem)
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "queda-ato-1"})
        assert r.status_code == 409, r.text
        assert r.json()["codigo"] == "rank_insuficiente" and r.json()["rankMinimo"] == "A"
    store.close()


@pytest.mark.asyncio
async def test_vespera_caiu_de_ponta_a_ponta_sem_matar_ninguem(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido abrigar a menina comigo."),
        ((), "Decido enterrar os corpos de novo, com nome e data."),
        ((), "Decido salvar os soterrados primeiro."),
        ((), "Decido contar a Ivo quem é a mãe dele."),
        ((), "Decido oferecer a Abel um lugar em Véspera reconstruída."),
        ((), "Decido devolver o peso ao fundo do Poço."),
    ]
    seiva = {"companhia-que-bebe-a-terra": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["draga_virada"]}}
    saga, respostas = await _jogar_saga(tmp_path, SID, rota, rank="A", campanhas_antes=seiva)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"nenem_abrigada", "gaviao_espantado", "nenem_revelada", "corpos_enterrados", "corpo_dispensado",
            "anunciata_revelada", "soterrados_salvos", "eco_levado_pra_fora", "ivo_revelado", "ivo_sabe_da_mae",
            "ivo_sem_elmo", "armeira_contou", "abel_acolhido", "abel_convencido", "tiago_reconhecido",
            "peso_devolvido", "peso_contido"} <= marcas
    assert not marcas & {"gaviao_morto", "corpo_desfeito", "eco_desfeito", "ivo_caido", "abel_caido", "peso_desfeito",
                         "nenem_entregue", "nenem_solta", "corpos_queimados", "fio_seguido", "abel_perseguido",
                         "cidade_evacuada", "ivo_preso", "ivo_solto", "abel_preso", "abel_desce_sozinho",
                         "peso_dividido", "peso_no_alto"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # Abel acolhido e ninguém caído: o Peso chega sem crescer, e pode ser devolvido sem luta.
    abertura = respostas[("queda-ato-6", "abertura")]["mundo"]
    peso = next(e for e in abertura["inimigos"] if e["id"] == "peso_que_cai")
    assert peso["vida"] == 148
