"""Plano de melhoria de 15/12, item 1c: a saga A "A Companhia que Bebe a Terra" (J02 + J15), do nível 11 ao 14.

Jogada de ponta a ponta pela API (o mesmo ensaio das outras sagas, com o narrador roteirizado) e conferida nas
regras de todas: 6 atos, níveis crescentes, rank A, chefes na faixa do nível e no passo de O Herdeiro da Areia Lenta
(a outra saga A desses níveis), mapa, pintura prevista, criaturas no bestiário com ficha, recompensa só de história,
gancho e mapeamento em dia, nomes sem vocabulário do mar, e o fio com Os Quatro Mestres Antes do Ocaso.
"""

import json
import re
import unicodedata
from pathlib import Path

import pytest

from app import guilda
from app.banners import _PREVISTAS
from app.bestiario import CRIATURAS, dados
from app.items import ITEMS, descrever
from app.mapas import mapa_da_saga
from app.poderes_mundo import RECOMPENSAS_PODER, tipo_de
from app.sagas import SAGAS
from app.validar_historias import validar_historias
from tests.test_fase1_sagas_api import _jogar_saga, dados_no_maximo  # noqa: F401

SID = "companhia-que-bebe-a-terra"
RAIZ = Path(__file__).resolve().parents[1]
_MAR = ("sal", "mare", "mar", "farol", "conves", "gaivota", "porto", "cais", "onda", "naufrago", "praia", "sereia",
        "cardume", "navio", "ancora", "pirata", "salinas", "afogado", "coral", "faroleiro")


def _fold(texto):
    return unicodedata.normalize("NFKD", str(texto).lower()).encode("ascii", "ignore").decode()


def test_saga_registrada_com_seis_atos_do_nivel_11_ao_14_no_cinzario():
    saga = SAGAS[SID]
    assert validar_historias() == []
    assert saga.rank_minimo == "A" and sorted(saga.arco_origem) == ["J02", "J15"]
    assert [a.numero for a in saga.atos] == [1, 2, 3, 4, 5, 6]
    niveis = [a.script.recommended_level for a in saga.atos]
    assert niveis == sorted(niveis) and niveis[0] == 11 and niveis[-1] == 14
    assert all(a.script.lore and a.script.kind == "saga" and a.script.final_enemy for a in saga.atos)
    assert all("cinzario" in _fold(a.script.place) for a in saga.atos)
    mapa = mapa_da_saga(SID, {})
    assert mapa["id"] == f"saga-{SID}" and mapa["resumo"].startswith("1 de 6")
    assert guilda.rank_minimo_de_roteiro("seiva-ato-1") == ("A", False, 1)


def test_chefes_crescem_e_seguem_o_passo_da_outra_saga_a():
    vidas = [a.script.final_enemy[2] for a in SAGAS[SID].atos]
    cas = [a.script.final_enemy[3] for a in SAGAS[SID].atos]
    assert vidas == sorted(vidas) and cas == sorted(cas)
    areal = {a.script.recommended_level: a.script.final_enemy[2]
             for a in SAGAS["herdeiro-da-areia-lenta"].atos if a.script.final_enemy}
    for ato in SAGAS[SID].atos:
        nivel, vida = ato.script.recommended_level, ato.script.final_enemy[2]
        if nivel in areal:
            assert abs(vida - areal[nivel]) <= 10, (ato.script.id, vida, areal[nivel])


def test_pintura_prevista_na_capa_e_nos_atos():
    for chave in [SID, *(f"{SID}:{n}" for n in range(1, 7))]:
        assert chave in _PREVISTAS, chave


def test_criaturas_no_bestiario_no_cinzario_com_ficha_e_rank_a():
    por_id = {c.id: c for c in CRIATURAS}
    planejadas = {"bomba_de_seiva", "mineiro_cinzento", "cao_de_fornalha", "draga_mae"}
    ids = {a.script.final_enemy[0] for a in SAGAS[SID].atos}
    assert planejadas <= ids
    fichas = dados()["criaturas"]
    for cid in ids:
        criatura = por_id[cid]
        assert (criatura.mundo, criatura.grupo, criatura.rank) == ("Cinzário", "sagas", "A"), cid
        ficha = fichas[cid]
        assert ficha["lore"] and ficha["pergunta"].endswith("?") and ficha["pista"], cid
    assert fichas["bomba_de_seiva"]["vulnerabilidades"] == ["eletrico"] and fichas["bomba_de_seiva"]["imunidades"] == ["veneno"]
    assert fichas["mineiro_cinzento"]["vulnerabilidades"] == ["radiante"]
    assert fichas["cao_de_fornalha"]["imunidades"] == ["fogo"] and fichas["draga_mae"]["vulnerabilidades"] == ["trovao"]


def test_recompensas_ja_existem_no_motor_e_a_medalha_e_so_lembranca():
    golpes = [RECOMPENSAS_PODER[f"seiva-ato-{n}"]["poderes"] for n in (1, 2)]
    assert golpes == [["golpe_carregado"], ["fuga"]] and all(tipo_de(g[0]) == "habilidade" for g in golpes)
    medalha = descrever(RECOMPENSAS_PODER["seiva-ato-6"]["itens"][0])
    assert medalha["id"] == "medalha_memoria_alheia"
    assert ITEMS["medalha_memoria_alheia"]["origem"] == ["historia"] and ITEMS["medalha_memoria_alheia"]["mecanica"] == {}


def test_nomes_sem_vocabulario_do_mar():
    saga = SAGAS[SID]
    nomes = [saga.titulo, ITEMS["medalha_memoria_alheia"]["nome"]]
    nomes += [d["nome"] for _, d in saga.elenco] + [n for _, n in saga.grupos] + [a.titulo for a in saga.atos]
    nomes += [a.script.final_enemy[1] for a in saga.atos] + [a.script.place for a in saga.atos]
    assert [n for n in nomes if any(re.search(rf"\b{p}\b", _fold(n)) for p in _MAR)] == []


def test_gancho_e_mapeamento_marcam_a_saga_como_jogavel():
    gancho = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"][SID]
    assert gancho["forma"] == "criatura_foge" and gancho["proximo"] == "grupo-serpe-debaixo-da-prata"
    mapa = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
    peca = next(c for c in mapa["conteudos"] if c["id"] == SID)
    assert peca["status"] == "jogavel" and peca["registro"] == "SAGAS"
    assert all(a["status"] == "jogavel" and a["usado_em"] == [SID] for a in mapa["arcos"] if a["id"] in ("J02", "J15"))
    assert not any(c["id"] == "plan-saga-companhia-da-seiva" for c in mapa["conteudos"])
    assert all(c["status"] == "jogavel" for c in mapa["criaturas"] if c["universo"] == "uni-saga-companhia-da-seiva")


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
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "seiva-ato-1"})
        assert r.status_code == 409, r.text
        assert r.json()["codigo"] == "rank_insuficiente" and r.json()["rankMinimo"] == "A"
    store.close()


@pytest.mark.asyncio
async def test_companhia_de_ponta_a_ponta_sem_matar_ninguem(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido desligar a bomba devagar, para a terra em volta não afundar."),
        ((), "Decido tirar os mineiros vivos da vila agora."),
        ((), "Decido soltar o vagão do meio e deixar o resto seguir."),
        ((), "Decido entregar Dutra à justiça dos mineiros."),
        ((), "Decido despertar todos os Segundos."),
        ((), "Decido virar a Draga ao contrário para devolver a seiva à terra."),
    ]
    mestres = {"quatro-mestres-antes-do-ocaso": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["bento_com_acordo"]}}
    saga, respostas = await _jogar_saga(tmp_path, SID, rota, rank="A", campanhas_antes=mestres)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"bomba_desligada", "bomba_contida", "eloi_revelado", "mineiros_tirados", "mineiro_mandado_pra_casa",
            "marta_revelada", "vagao_solto", "cao_jogado_do_trem", "maquinista_contou", "dutra_entregue",
            "dutra_desarmado", "tonho_contou", "segundos_despertos", "segundo_devolvido_ao_sono",
            "enfermeira_contou", "draga_virada", "draga_desacelerada"} <= marcas
    assert not marcas & {"bomba_destruida", "mineiro_desfeito", "cao_morto", "dutra_caido", "segundo_morto",
                         "draga_arrebentada", "bomba_explodida", "seiva_roubada", "mina_queimada", "vila_deixada",
                         "trem_descarrilado", "trem_seguido", "dutra_perdoado", "dutra_expulso", "tanques_desligados",
                         "segundos_dormindo", "draga_devagar", "draga_parada"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # Ninguém dormindo nos tanques, ninguém morto: a Draga chega sem escalar.
    abertura = respostas[("seiva-ato-6", "abertura")]["mundo"]
    draga = next(e for e in abertura["inimigos"] if e["id"] == "draga_mae")
    assert draga["vida"] == 128
