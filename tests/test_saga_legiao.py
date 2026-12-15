"""Plano de melhoria de 15/12, item 1c: a saga S "A Legião que Ninguém Conta", do nível 17 ao 20, no Metrônomo.

Saga nova, de duas obras que rendem arco (sem arco no mapeamento). Jogada de ponta a ponta pela API, com o narrador
roteirizado, e conferida nas regras de todas: 6 atos, níveis crescentes, rank S, chefes na faixa do nível e no passo
de O Avesso da Costura (a outra saga S), mapa, pintura prevista, criaturas no bestiário com ficha, recompensa só de
história, gancho e mapeamento em dia, nomes sem vocabulário do mar e sem nome de obra, e o fio com A Colmeia de Bronze.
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

SID = "legiao-que-ninguem-conta"
RAIZ = Path(__file__).resolve().parents[1]
MAPA = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
_MAR = ("sal", "mare", "mar", "farol", "conves", "gaivota", "porto", "cais", "onda", "naufrago", "praia", "sereia",
        "cardume", "navio", "ancora", "pirata", "salinas", "afogado", "coral", "faroleiro")


def _fold(texto):
    return unicodedata.normalize("NFKD", str(texto).lower()).encode("ascii", "ignore").decode()


def test_saga_registrada_com_seis_atos_do_nivel_17_ao_20_no_metronomo():
    saga = SAGAS[SID]
    assert validar_historias() == []
    assert saga.rank_minimo == "S" and saga.arco_origem == ()
    assert [a.numero for a in saga.atos] == [1, 2, 3, 4, 5, 6]
    niveis = [a.script.recommended_level for a in saga.atos]
    assert niveis == sorted(niveis) and niveis[0] == 17 and niveis[-1] == 20
    assert all(a.script.lore and a.script.kind == "saga" and a.script.final_enemy for a in saga.atos)
    assert all("metronomo" in _fold(a.script.place) for a in saga.atos)
    mapa = mapa_da_saga(SID, {})
    assert mapa["id"] == f"saga-{SID}" and mapa["resumo"].startswith("1 de 6")
    assert guilda.rank_minimo_de_roteiro("legiao-ato-1") == ("S", False, 1)


def test_chefes_crescem_e_seguem_o_passo_da_outra_saga_s():
    vidas = [a.script.final_enemy[2] for a in SAGAS[SID].atos]
    cas = [a.script.final_enemy[3] for a in SAGAS[SID].atos]
    assert vidas == sorted(vidas) and cas == sorted(cas)
    avesso = {a.script.recommended_level: a.script.final_enemy[2] for a in SAGAS["avesso-da-costura"].atos if a.script.final_enemy}
    for ato in SAGAS[SID].atos:
        nivel, vida = ato.script.recommended_level, ato.script.final_enemy[2]
        if nivel in avesso:
            assert abs(vida - avesso[nivel]) <= 10, (ato.script.id, vida, avesso[nivel])


def test_pintura_prevista_na_capa_e_nos_atos():
    for chave in [SID, *(f"{SID}:{n}" for n in range(1, 7))]:
        assert chave in _PREVISTAS, chave


def test_criaturas_no_bestiario_no_metronomo_com_ficha_e_rank_s():
    por_id = {c.id: c for c in CRIATURAS}
    fichas = dados()["criaturas"]
    for ato in SAGAS[SID].atos:
        cid = ato.script.final_enemy[0]
        assert (por_id[cid].mundo, por_id[cid].grupo, por_id[cid].rank) == ("Metrônomo", "sagas", "S"), cid
        ficha = fichas[cid]
        assert ficha["lore"] and ficha["pergunta"].endswith("?") and ficha["pista"], cid
        assert len(ficha["vulnerabilidades"]) <= 1 and len(ficha["imunidades"]) <= 1, cid


def test_recompensa_ja_existe_no_motor_e_a_plaqueta_e_so_lembranca():
    assert RECOMPENSAS_PODER["legiao-ato-1"]["poderes"] == ["ler_adversario"] and tipo_de("ler_adversario") == "habilidade"
    assert RECOMPENSAS_PODER["legiao-ato-3"]["poderes"] == ["fuga"] and tipo_de("fuga") == "habilidade"
    vidro = descrever(RECOMPENSAS_PODER["legiao-ato-6"]["itens"][0])
    assert vidro["id"] == "plaqueta_sem_nome"
    assert ITEMS["plaqueta_sem_nome"]["origem"] == ["historia"] and ITEMS["plaqueta_sem_nome"]["mecanica"] == {}


def test_nomes_sem_vocabulario_do_mar_e_sem_nome_de_obra():
    saga = SAGAS[SID]
    nomes = [saga.titulo, ITEMS["plaqueta_sem_nome"]["nome"]]
    nomes += [d["nome"] for _, d in saga.elenco] + [n for _, n in saga.grupos] + [a.titulo for a in saga.atos]
    nomes += [a.script.final_enemy[1] for a in saga.atos] + [a.script.place for a in saga.atos]
    assert [n for n in nomes if any(re.search(rf"\b{p}\b", _fold(n)) for p in _MAR)] == []
    peca = next(c for c in MAPA["conteudos"] if c["id"] == SID)
    texto = _fold(json.dumps([saga.lore, saga.premissa, [a.script.beats for a in saga.atos], nomes], ensure_ascii=False))
    for obra in peca["obras_par"]:
        assert all(_fold(p) not in texto for p in obra.split() if len(p) > 5), obra
    fonte = (RAIZ / "app" / "saga_legiao.py").read_text(encoding="utf-8")
    assert not any(obra in fonte for obra in peca["obras_par"])


def test_gancho_e_mapeamento_marcam_a_saga_como_jogavel_com_as_obras():
    gancho = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"][SID]
    assert gancho["forma"] == "bestiario" and gancho["proximo"] == "grupo-rachadura-na-bigorna"
    peca = next(c for c in MAPA["conteudos"] if c["id"] == SID)
    assert peca["status"] == "jogavel" and peca["registro"] == "SAGAS" and peca["arcos"] == []
    titulos = {o["titulo"]: o for o in MAPA["obras"]}
    assert all(titulos[o]["triagem"] == "rende_arco" and SID in titulos[o]["nota"] for o in peca["obras_par"])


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
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "legiao-ato-1"})
        assert r.status_code == 409, r.text
        assert r.json()["codigo"] == "rank_insuficiente" and r.json()["rankMinimo"] == "S"
    store.close()


@pytest.mark.asyncio
async def test_legiao_de_ponta_a_ponta_sem_matar_ninguem(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido registrar os nomes dos mortos um por um."),
        ((), "Decido guardar a lista escondida até a hora certa."),
        ((), "Decido tirar o engenheiro da fundição agora."),
        ((), "Decido libertar as vozes das caixas."),
        ((), "Decido destruir o canhão do Andarilho."),
        ((), "Decido devolver a hora aos Sem-Hora e abrir os registros."),
    ]
    colmeia = {"colmeia-de-bronze": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["mecanismo_destruido"]}}
    saga, respostas = await _jogar_saga(tmp_path, SID, rota, rank="S", campanhas_antes=colmeia)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"nomes_registrados", "aranha_travada", "nico_revelado", "lista_guardada", "cacador_preso", "vera_revelada",
            "engenheiro_resgatado", "vigia_enganado", "engenheiro_contou", "vozes_libertadas", "pastor_ouvido",
            "caixa_contou", "canhao_destruido", "andarilho_parado", "sargento_contou", "hora_devolvida",
            "coronel_desarmado"} <= marcas
    assert not marcas & {"aranha_destruida", "cacador_destruido", "vigia_destruido", "pastor_destruido",
                         "andarilho_destruido", "coronel_caido", "ordem_obedecida", "plaquetas_para_a_capital",
                         "lista_entregue", "lista_publicada", "engenheiro_entregue", "engenheiro_sabota",
                         "pastor_desligado", "tregua_com_a_legiao", "andarilho_tomado", "canhao_contra_a_fundicao",
                         "republica_cai", "coronel_julgado"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # Lista guardada, ninguém destruído: o Coronel chega sem crescer, e a prova inteira pode acabar a luta.
    abertura = respostas[("legiao-ato-6", "abertura")]["mundo"]
    coronel = next(e for e in abertura["inimigos"] if e["id"] == "coronel_bras_compasso")
    assert coronel["vida"] == 188
