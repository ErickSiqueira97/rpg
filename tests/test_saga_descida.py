"""Plano de 15/12 (segunda rodada), item 3: a saga S "A Descida das Sete Cobranças", do nível 17 ao 20, no Avesso.

Feita dos arcos A26 e L00 do mapeamento, que estavam sem uso (A26) e só com um item (L00, a Bússola que Mente).
Jogada de ponta a ponta pela API, com o narrador roteirizado, e conferida nas regras das outras sagas: 6 atos,
níveis crescentes, rank S, chefes no passo de A Legião que Ninguém Conta, mapa, pintura prevista, criaturas no
bestiário com ficha, recompensa só de história, gancho e mapeamento em dia, nomes sem vocabulário do mar e sem nome
de obra, e o fio com O Avesso da Costura.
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

SID = "descida-das-sete-cobrancas"
RAIZ = Path(__file__).resolve().parents[1]
MAPA = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
_MAR = ("sal", "mare", "mar", "farol", "conves", "gaivota", "porto", "cais", "onda", "naufrago", "praia", "sereia",
        "cardume", "navio", "ancora", "pirata", "salinas", "afogado", "coral", "faroleiro")
# Palavras que entregariam as obras de origem (o disfarce do mapeamento).
_OBRA = ("apito", "abismo", "anel", "hobbit", "sociedade", "orfanato", "mordor", "condado")


def _fold(texto):
    return unicodedata.normalize("NFKD", str(texto).lower()).encode("ascii", "ignore").decode()


def test_saga_registrada_com_seis_atos_do_nivel_17_ao_20_no_avesso():
    saga = SAGAS[SID]
    assert validar_historias() == []
    assert saga.rank_minimo == "S" and saga.arco_origem == ("A26", "L00")
    assert [a.numero for a in saga.atos] == [1, 2, 3, 4, 5, 6]
    niveis = [a.script.recommended_level for a in saga.atos]
    assert niveis == sorted(niveis) and niveis[0] == 17 and niveis[-1] == 20
    assert all(a.script.lore and a.script.kind == "saga" and a.script.final_enemy for a in saga.atos)
    assert all("poco do avesso" in _fold(a.script.place) for a in saga.atos)
    mapa = mapa_da_saga(SID, {})
    assert mapa["id"] == f"saga-{SID}" and mapa["resumo"].startswith("1 de 6")
    assert guilda.rank_minimo_de_roteiro("descida-ato-1") == ("S", False, 1)


def test_chefes_crescem_no_passo_da_legiao():
    vidas = [a.script.final_enemy[2] for a in SAGAS[SID].atos]
    cas = [a.script.final_enemy[3] for a in SAGAS[SID].atos]
    assert vidas == sorted(vidas) and cas == sorted(cas)
    legiao = [a.script.final_enemy[2:] for a in SAGAS["legiao-que-ninguem-conta"].atos]
    for (vida, ca), (vl, cl) in zip(zip(vidas, cas), legiao):
        assert abs(vida - vl) <= 10 and abs(ca - cl) <= 1


def test_pintura_prevista_na_capa_e_nos_atos():
    for chave in [SID, *(f"{SID}:{n}" for n in range(1, 7))]:
        assert chave in _PREVISTAS, chave


def test_criaturas_no_bestiario_no_avesso_com_ficha_e_rank_s():
    por_id = {c.id: c for c in CRIATURAS}
    fichas = dados()["criaturas"]
    for ato in SAGAS[SID].atos:
        cid = ato.script.final_enemy[0]
        assert (por_id[cid].mundo, por_id[cid].grupo, por_id[cid].rank) == ("Avesso", "sagas", "S"), cid
        ficha = fichas[cid]
        assert ficha["lore"] and ficha["pergunta"].endswith("?") and ficha["pista"], cid
        assert len(ficha["vulnerabilidades"]) <= 1 and len(ficha["imunidades"]) <= 1, cid


def test_recompensa_ja_existe_no_motor_e_a_agulha_e_so_lembranca():
    assert RECOMPENSAS_PODER["descida-ato-1"]["poderes"] == ["segundo_folego"] and tipo_de("segundo_folego") == "habilidade"
    assert RECOMPENSAS_PODER["descida-ato-3"]["poderes"] == ["faro"] and tipo_de("faro") == "habilidade"
    agulha = descrever(RECOMPENSAS_PODER["descida-ato-6"]["itens"][0])
    assert agulha["id"] == "agulha_do_fundo"
    assert ITEMS["agulha_do_fundo"]["origem"] == ["historia"] and ITEMS["agulha_do_fundo"]["mecanica"] == {}


def test_nomes_sem_vocabulario_do_mar_e_sem_nome_de_obra():
    saga = SAGAS[SID]
    nomes = [saga.titulo, ITEMS["agulha_do_fundo"]["nome"]]
    nomes += [d["nome"] for _, d in saga.elenco] + [n for _, n in saga.grupos] + [a.titulo for a in saga.atos]
    nomes += [a.script.final_enemy[1] for a in saga.atos] + [a.script.place for a in saga.atos]
    assert [n for n in nomes if any(re.search(rf"\b{p}\b", _fold(n)) for p in _MAR)] == []
    texto = _fold(json.dumps([saga.lore, saga.premissa, [a.script.beats for a in saga.atos], nomes], ensure_ascii=False))
    assert [p for p in _OBRA if re.search(rf"\b{p}\b", texto)] == []
    arcos = {a["id"]: a for a in MAPA["arcos"]}
    fonte = (RAIZ / "app" / "saga_descida.py").read_text(encoding="utf-8")
    for aid in saga.arco_origem:
        assert arcos[aid]["obra_interna"] not in fonte and arcos[aid]["arco_interno"] not in fonte, aid


def test_gancho_e_mapeamento_marcam_a_saga_e_os_dois_arcos_como_jogaveis():
    gancho = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"][SID]
    assert gancho["forma"] == "objeto" and gancho["pergunta"].endswith("?")
    peca = next(c for c in MAPA["conteudos"] if c["id"] == SID)
    assert (peca["status"], peca["registro"], peca["rank"], peca["niveis"]) == ("jogavel", "SAGAS", "S", [17, 20])
    assert not any(c["id"] == "plan-saga-descida-das-cobrancas" for c in MAPA["conteudos"])
    for arco in MAPA["arcos"]:
        if arco["id"] in ("A26", "L00"):
            assert arco["status"] == "jogavel" and arco["usado_em"] == [SID], arco["id"]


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


@pytest.mark.parametrize("decisao, esperada", [
    ("Decido cortar a corda da borda.", "corda_cortada"),
    ("Decido levar a corda para baixo.", "corda_levada"),
    ("Decido amarrar a corda e deixar o caminho de volta.", "corda_amarrada"),
    ("Decido dar a Bússola a Rosa.", "bussola_com_rosa"),
    ("Decido seguir a Bússola até o fundo.", "bussola_seguida"),
    ("Decido pagar a cobrança com uma lembrança minha.", "cobranca_paga"),
    ("Decido fazer Ilídia pagar no meu lugar.", "ilidia_pagou"),
    ("Decido destruir a Bússola no fundo.", "bussola_destruida"),
    ("Decido subir com a Bússola e pagar todas as cobranças.", "bussola_subiu"),
])
def test_cada_decisao_cai_na_marca_certa(decisao, esperada):
    marcas = [m for a in SAGAS[SID].atos for m in a.marcas]
    grupo = next(m["grupoExclusivo"] for m in marcas if m["id"] == esperada)
    texto = _fold(decisao)
    primeira = next(m["id"] for m in marcas if m.get("grupoExclusivo") == grupo and re.search(m["texto"], texto))
    assert primeira == esperada


@pytest.mark.asyncio
async def test_descida_de_ponta_a_ponta_selando_o_fundo(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido amarrar a corda e deixar o caminho de volta."),
        ((), "Decido soltar os fôlegos presos."),
        ((), "Decido pagar a cobrança de Paulino com algo meu."),
        ((), "Decido quebrar a agulha da Bússola."),
        ((), "Decido pagar a cobrança com uma lembrança minha."),
        ((), "Decido devolver a Bússola à Boca e selar o fundo."),
    ]
    avesso = {"avesso-da-costura": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["veu_arrematado"]}}
    saga, respostas = await _jogar_saga(tmp_path, SID, rota, rank="S", campanhas_antes=avesso)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"corda_amarrada", "larva_atraida", "doroteia_revelada", "folegos_soltos", "coletor_enganado", "gil_revelado",
            "paulino_pago", "eco_guiado", "paulino_revelado", "agulha_quebrada", "raiz_acalmada", "rosa_revelada",
            "cobranca_paga", "cobrador_enganado", "ilidia_revelada", "fundo_selado", "boca_acalmada"} <= marcas
    assert not marcas & {"corda_cortada", "corda_levada", "larva_morta", "folegos_guardados", "folegos_deixados",
                         "coletor_morto", "paulino_levado", "paulino_deixado", "eco_destruido", "bussola_com_rosa",
                         "bussola_seguida", "raiz_morta", "ilidia_pagou", "cobranca_recusada", "cobrador_destruido",
                         "bussola_destruida", "bussola_subiu", "boca_ferida"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # Ninguém destruído e a cobrança paga: a Boca chega sem crescer, e Ilídia está lá para selar o fundo.
    abertura = respostas[("descida-ato-6", "abertura")]["mundo"]
    boca = next(e for e in abertura["inimigos"] if e["id"] == "boca_do_fundo")
    assert boca["vida"] == 188
    # O Véu arrematado em O Avesso da Costura chega ao Ato 5 como pista.
    assert "Véu arrematado" in json.dumps(respostas[("descida-ato-5", "abertura")], ensure_ascii=False)


@pytest.mark.asyncio
async def test_descida_recusando_a_cobranca_faz_a_boca_crescer(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido cortar a corda da borda."),
        ((), "Decido guardar os fôlegos num frasco."),
        ((), "Decido levar Paulino junto para o fundo."),
        ((), "Decido seguir a Bússola até o fundo."),
        ((), "Decido recusar a cobrança e descer assim mesmo."),
        ((), "Decido subir com a Bússola e pagar todas as cobranças da volta."),
    ]
    saga, respostas = await _jogar_saga(tmp_path, SID, rota, rank="S")
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"corda_cortada", "folegos_guardados", "paulino_levado", "bussola_seguida", "cobranca_recusada",
            "bussola_subiu"} <= marcas
    abertura = respostas[("descida-ato-6", "abertura")]["mundo"]
    boca = next(e for e in abertura["inimigos"] if e["id"] == "boca_do_fundo")
    assert boca["vida"] > 188


@pytest.mark.guilda
@pytest.mark.asyncio
async def test_rank_a_nao_comeca_a_saga(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "rank_a", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        personagem = store.get_character(store.user_by_username("rank_a").id, pid)
        personagem.sheet = {**(personagem.sheet or {}), "guilda": {**((personagem.sheet or {}).get("guilda") or {}), "rank": "A"}}
        store.update_character_sheet(personagem)
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "descida-ato-1"})
        assert r.status_code == 409, r.text
        assert r.json()["codigo"] == "rank_insuficiente" and r.json()["rankMinimo"] == "S"
    store.close()
