"""Plano de melhoria de 15/12, item 1c: a saga B "Os Quatro Mestres Antes do Ocaso" (A36 + J01), do nível 8 ao 11.

Jogada de ponta a ponta pela API (o mesmo ensaio das outras sagas, com o narrador roteirizado) e conferida nas
regras de todas: 6 atos, níveis crescentes, rank B, chefes na faixa do nível e no passo da Coroa de Ferrugem (a outra
saga B), mapa, pintura prevista, criaturas no bestiário com ficha, recompensa só de história, gancho e mapeamento em
dia, nomes sem vocabulário do mar, e os fios com Os Herdeiros do Inverno Parado e O Herdeiro da Areia Lenta.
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

SID = "quatro-mestres-antes-do-ocaso"
RAIZ = Path(__file__).resolve().parents[1]
_MAR = ("sal", "mare", "mar", "farol", "conves", "gaivota", "porto", "cais", "onda", "naufrago", "praia", "sereia",
        "cardume", "navio", "ancora", "pirata", "salinas", "afogado", "coral", "faroleiro")
_LUGARES = ("Relento", "Cinzário", "Metrônomo", "Areal das Horas", "Areal das Horas", "Areal das Horas")
# No bestiário, o Relento conta como Véspera (app/bestiario.py, _MUNDOS).
_MUNDOS = ("Véspera",) + _LUGARES[1:]


def _fold(texto):
    return unicodedata.normalize("NFKD", str(texto).lower()).encode("ascii", "ignore").decode()


def test_saga_registrada_com_seis_atos_do_nivel_8_ao_11():
    saga = SAGAS[SID]
    assert validar_historias() == []
    assert saga.rank_minimo == "B" and sorted(saga.arco_origem) == ["A36", "J01"]
    assert [a.numero for a in saga.atos] == [1, 2, 3, 4, 5, 6]
    niveis = [a.script.recommended_level for a in saga.atos]
    assert niveis == sorted(niveis) and niveis[0] == 8 and niveis[-1] == 11
    assert all(a.script.lore and a.script.kind == "saga" and a.script.final_enemy for a in saga.atos)
    # Uma torre em cada mundo, e o fim no fundo do Areal das Horas.
    assert [_fold(m) in _fold(a.script.place) for a, m in zip(saga.atos, _LUGARES)] == [True] * 6
    mapa = mapa_da_saga(SID, {})
    assert mapa["id"] == f"saga-{SID}" and mapa["resumo"].startswith("1 de 6")
    assert guilda.rank_minimo_de_roteiro("mestres-ato-1") == ("B", False, 1)


def test_chefes_crescem_e_seguem_o_passo_da_outra_saga_b():
    vidas = [a.script.final_enemy[2] for a in SAGAS[SID].atos]
    cas = [a.script.final_enemy[3] for a in SAGAS[SID].atos]
    assert vidas == sorted(vidas) and cas == sorted(cas)
    ferrugem = {a.script.recommended_level: a.script.final_enemy[2] for a in SAGAS["coroa-de-ferrugem"].atos if a.script.final_enemy}
    for ato in SAGAS[SID].atos:
        nivel, vida = ato.script.recommended_level, ato.script.final_enemy[2]
        if nivel in ferrugem:
            assert abs(vida - ferrugem[nivel]) <= 10, (ato.script.id, vida, ferrugem[nivel])


def test_pintura_prevista_na_capa_e_nos_atos():
    for chave in [SID, *(f"{SID}:{n}" for n in range(1, 7))]:
        assert chave in _PREVISTAS, chave


def test_criaturas_no_bestiario_com_ficha_mundo_e_rank_b():
    por_id = {c.id: c for c in CRIATURAS}
    planejadas = {"sentinela_de_torre", "serpente_de_fuligem", "calhandra_de_corda", "penumbra_andante"}
    ids = [a.script.final_enemy[0] for a in SAGAS[SID].atos]
    assert planejadas <= set(ids)
    fichas = dados()["criaturas"]
    for cid, mundo in zip(ids, _MUNDOS):
        criatura = por_id[cid]
        assert (criatura.mundo, criatura.grupo, criatura.rank) == (mundo, "sagas", "B"), cid
        ficha = fichas[cid]
        assert ficha["lore"] and ficha["pergunta"].endswith("?") and ficha["pista"], cid
    # As vulnerabilidades e imunidades do mapeamento chegaram ao jogo.
    assert fichas["sentinela_de_torre"]["vulnerabilidades"] == ["trovao"] and fichas["sentinela_de_torre"]["imunidades"] == ["veneno"]
    assert fichas["serpente_de_fuligem"]["vulnerabilidades"] == ["frio"] and fichas["serpente_de_fuligem"]["imunidades"] == ["fogo"]
    assert fichas["penumbra_andante"]["imunidades"] == ["psiquico"]


def test_mestres_ensinam_o_golpe_deles_e_o_molho_e_so_lembranca():
    golpes = [RECOMPENSAS_PODER[f"mestres-ato-{n}"]["poderes"] for n in range(1, 5)]
    assert golpes == [["esquiva_instinto"], ["golpe_carregado"], ["mira_paciente"], ["contra_ataque"]]
    assert all(tipo_de(g[0]) == "habilidade" for g in golpes)
    # O mapeamento casa cada mestre com o golpe que ele ensina.
    mapa = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
    uni = next(u for u in mapa["universos"] if u["id"] == "uni-saga-quatro-mestres")
    assert [p["habilidade"] for p in uni["personagens"][:4]] == [g[0] for g in golpes]
    molho = descrever(RECOMPENSAS_PODER["mestres-ato-6"]["itens"][0])
    assert molho["id"] == "molho_quatro_torres"
    assert ITEMS["molho_quatro_torres"]["origem"] == ["historia"] and ITEMS["molho_quatro_torres"]["mecanica"] == {}


def test_nomes_sem_vocabulario_do_mar():
    saga = SAGAS[SID]
    nomes = [saga.titulo, ITEMS["molho_quatro_torres"]["nome"]]
    nomes += [d["nome"] for _, d in saga.elenco] + [n for _, n in saga.grupos] + [a.titulo for a in saga.atos]
    nomes += [a.script.final_enemy[1] for a in saga.atos] + [a.script.place for a in saga.atos]
    assert [n for n in nomes if any(re.search(rf"\b{p}\b", _fold(n)) for p in _MAR)] == []


def test_gancho_e_mapeamento_marcam_a_saga_como_jogavel():
    gancho = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"][SID]
    assert gancho["forma"] == "consequencia" and gancho["proximo"] == "herdeiro-da-areia-lenta"
    mapa = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
    peca = next(c for c in mapa["conteudos"] if c["id"] == SID)
    assert peca["status"] == "jogavel" and peca["registro"] == "SAGAS"
    assert all(a["status"] == "jogavel" and a["usado_em"] == [SID] for a in mapa["arcos"] if a["id"] in ("A36", "J01"))
    assert not any(c["id"] == "plan-saga-quatro-mestres" for c in mapa["conteudos"])
    assert all(c["status"] == "jogavel" for c in mapa["criaturas"] if c["universo"] == "uni-saga-quatro-mestres")


def test_fios_com_outras_sagas_usam_marcas_que_existem():
    for ato in SAGAS[SID].atos:
        for regra in ato.entrada:
            if "outraSaga" in regra["se"]:
                outra, marca = regra["se"]["outraSaga"]
                assert marca in {m["id"] for a in SAGAS[outra].atos for m in a.marcas}, (ato.numero, outra, marca)
    # Toda marca citada numa entrada nasce num ato anterior.
    vistas: set[str] = set()
    for ato in SAGAS[SID].atos:
        citadas = set(re.findall(r"'marca': '(\w+)'", str(ato.entrada)))
        assert citadas <= vistas, (ato.numero, citadas - vistas)
        vistas |= {m["id"] for m in ato.marcas}


@pytest.mark.guilda
@pytest.mark.asyncio
async def test_rank_c_nao_comeca_a_saga(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "rank_c", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        personagem = store.get_character(store.user_by_username("rank_c").id, pid)
        personagem.sheet = {**(personagem.sheet or {}), "guilda": {**((personagem.sheet or {}).get("guilda") or {}), "rank": "C"}}
        store.update_character_sheet(personagem)
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "mestres-ato-1"})
        assert r.status_code == 409, r.text
        assert r.json()["codigo"] == "rank_insuficiente" and r.json()["rankMinimo"] == "B"
    store.close()


@pytest.mark.asyncio
async def test_quatro_mestres_de_ponta_a_ponta_sem_matar_ninguem(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido levar Celina junto para avisar os outros mestres."),
        ((), "Decido perdoar Bento se ele forjar um dente verdadeiro."),
        ((), "Decido manter Joana no grupo mesmo assim."),
        ((), "Decido deixar o molho com Dulce."),
        ((), "Decido chamar os quatro mestres para a porta."),
        ((), "Decido abrir a porta e empurrar o sol com os mestres."),
    ]
    herdeiros = {"herdeiros-do-inverno-parado": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["brasa_devolvida"]}}
    saga, respostas = await _jogar_saga(tmp_path, SID, rota, rank="B", campanhas_antes=herdeiros)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"celina_junto", "sentinela_desligada", "celina_revelada", "bento_perdoado", "serpente_abafada",
            "bento_revelado", "joana_mantida", "calhandra_parada", "joana_revelada", "molho_com_dulce",
            "colosso_acalmado", "dulce_revelada", "vigilia_dos_mestres", "penumbra_afastada", "sineira_contou",
            "sol_empurrado", "sabino_poupado"} <= marcas
    assert not marcas & {"sentinela_quebrada", "serpente_desfeita", "calhandra_destruida", "colosso_desfeito",
                         "penumbra_desfeita", "sabino_caido", "ocaso_parado", "ocaso_trancado", "vigilia_sozinho",
                         "joana_presa", "aviso_espalhado", "aviso_guardado", "bento_denunciado", "bento_com_acordo"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # Ninguém caiu e ninguém desceu sozinho: Sabino chega sem escalar, e a palavra pode acabar a luta.
    abertura = respostas[("mestres-ato-6", "abertura")]["mundo"]
    sabino = next(e for e in abertura["inimigos"] if e["id"] == "sabino_ocaso")
    assert sabino["vida"] == 106
