"""Fase C4: as 5 sagas novas, do nível 5 ao 20, puxando os fios da Saga 1 (o "A.", o Nó e a Desfiadora).

Cada saga é jogada de ponta a ponta pela API (o mesmo ensaio das Sagas 2 e 3, com o narrador roteirizado) e
conferida nas regras que valem para todas: 6 atos jogáveis, níveis crescentes, rank da Guilda, chefes dentro da
faixa do nível, mapa, pintura prevista, recompensa só de história e nomes sem vocabulário do mar.
"""

import re
import unicodedata

import pytest

from app.banners import _PREVISTAS
from app.bestiario import CRIATURAS
from app.engine.equipment import CONJUNTOS, EQUIPMENT
from app.items import ITEMS, descrever
from app.mapas import mapa_da_saga, validar_mapas
from app.poderes_mundo import RECOMPENSAS_PODER
from app.sagas import SAGAS, condicao_vale, contexto_campanha
from app.validar_historias import validar_historias
from tests.test_fase1_sagas_api import _jogar_saga, dados_no_maximo  # noqa: F401

# saga -> (rank mínimo, nível do Ato 1, nível do Ato 6, conjunto de recompensa, mundo no bestiário)
NOVAS = {
    "cerco-de-urdume": ("C", 5, 8, "malha_urdume", "Urdume"),
    "coroa-de-ferrugem": ("B", 8, 11, "arnes_fio_rubro", "Gume"),
    "herdeiro-da-areia-lenta": ("A", 11, 14, "traje_vidro_soprado", "Areal das Horas"),
    "seis-eras-de-vespera": ("A", 14, 17, "relicario_eras", "Véspera"),
    "avesso-da-costura": ("S", 17, 20, "arremate_avesso", "Avesso"),
}

_MAR = ("sal", "mare", "mar", "farol", "conves", "gaivota", "porto", "cais", "onda", "naufrago", "praia", "sereia",
        "cardume", "navio", "ancora", "pirata")


def _fold(texto):
    return unicodedata.normalize("NFKD", str(texto).lower()).encode("ascii", "ignore").decode()


def test_sagas_novas_registradas_com_seis_atos_e_mapa():
    assert set(NOVAS) <= set(SAGAS)
    assert validar_historias() == []
    assert validar_mapas() == []
    for sid, (rank, nivel_1, nivel_6, _conj, _mundo) in NOVAS.items():
        saga = SAGAS[sid]
        assert saga.rank_minimo == rank
        assert [a.numero for a in saga.atos] == [1, 2, 3, 4, 5, 6]
        niveis = [a.script.recommended_level for a in saga.atos]
        assert niveis == sorted(niveis) and niveis[0] == nivel_1 and niveis[-1] == nivel_6, (sid, niveis)
        assert all(a.script.lore and a.script.kind == "saga" for a in saga.atos)
        assert all(a.script.final_enemy for a in saga.atos[1:])  # do Ato 2 ao 6, um chefe por ato
        mapa = mapa_da_saga(sid, {})
        assert mapa["id"] == f"saga-{sid}" and mapa["resumo"].startswith("1 de 6")


def test_sagas_novas_tem_pintura_prevista_na_capa_e_nos_atos():
    for sid in NOVAS:
        for chave in [sid, *(f"{sid}:{n}" for n in range(1, 7))]:
            assert chave in _PREVISTAS, chave


def test_chefes_das_sagas_novas_no_bestiario_com_o_mundo_certo():
    por_id = {c.id: c for c in CRIATURAS}
    for sid, (*_, mundo) in NOVAS.items():
        for ato in SAGAS[sid].atos[1:]:
            criatura = por_id[ato.script.final_enemy[0]]
            assert criatura.mundo == mundo, (sid, criatura.id, criatura.mundo)
            assert criatura.grupo == "sagas"


def test_recompensas_so_de_historia_e_sem_multiplicar_poder():
    for sid, (_r, _n1, _n6, conjunto, _m) in NOVAS.items():
        assert CONJUNTOS[conjunto]["soHistoria"] is True
        pecas = [p for p in EQUIPMENT.values() if p.get("conjunto") == conjunto]
        assert len(pecas) == 4
        for peca in pecas:
            # A raridade não multiplica: cada peça dá no máximo +1 em uma coisa.
            assert len(peca["efeitos"]) == 1 and all(e.get("bonus", 1) == 1 for e in peca["efeitos"]), peca["id"]
            assert ITEMS[peca["id"]]["origem"] == ["historia"]
        entregues = {descrever(n)["id"] for a in SAGAS[sid].atos for n in RECOMPENSAS_PODER.get(a.script.id, {}).get("itens", [])}
        assert {p["id"] for p in pecas} <= entregues, sid


def test_nomes_das_sagas_novas_sem_vocabulario_do_mar():
    nomes = []
    for sid, (*_, conjunto, _m) in NOVAS.items():
        saga = SAGAS[sid]
        nomes += [saga.titulo, CONJUNTOS[conjunto]["nome"]]
        nomes += [d["nome"] for _, d in saga.elenco] + [n for _, n in saga.grupos] + [a.titulo for a in saga.atos]
        nomes += [a.script.final_enemy[1] for a in saga.atos if a.script.final_enemy]
        nomes += [p["nome"] for p in EQUIPMENT.values() if p.get("conjunto") == conjunto]
    com_mar = [n for n in nomes if any(re.search(rf"\b{p}\b", _fold(n)) for p in _MAR)]
    assert com_mar == []


def test_saga_nova_pede_o_rank_da_guilda():
    from app import guilda

    for sid, (rank, *_r) in NOVAS.items():
        assert guilda.rank_minimo_de_roteiro(SAGAS[sid].atos[0].script.id) == (rank, False, 1)


def test_fio_entre_sagas_le_as_marcas_da_cicatriz():
    sheet = {"campanhas": {"cicatriz-do-multiverso": {"concluidos": [1, 2, 3, 4, 5, 6],
                                                      "marcas": ["no_destruido", "desfiadora_contida"]}}}
    campanha = contexto_campanha(sheet, "urdume-ato-1")
    assert campanha["outrasSagas"] == {"cicatriz-do-multiverso": ["no_destruido", "desfiadora_contida"]}
    assert condicao_vale({"outraSaga": ("cicatriz-do-multiverso", "no_destruido")}, campanha)
    assert not condicao_vale({"outraSaga": ("cicatriz-do-multiverso", "no_estabilizado")}, campanha)
    assert condicao_vale({"nenhuma": ({"marca": "lacada_completa"},)}, campanha)
    # A própria saga não aparece como "outra".
    assert "cerco-de-urdume" not in contexto_campanha({"campanhas": {"cerco-de-urdume": {"marcas": ["x"]}}},
                                                      "urdume-ato-1")["outrasSagas"]


# --------------------------------------------------------------------------- ponta a ponta pela API

_CICATRIZ_FEITA = {"cicatriz-do-multiverso": {"concluidos": [1, 2, 3, 4, 5, 6],
                                              "marcas": ["no_destruido", "desfiadora_contida"]}}


@pytest.mark.asyncio
async def test_cerco_de_urdume_de_ponta_a_ponta(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido proteger o aprendiz e guardar o segredo dele."),
        ((), "Decido devolver o fio de nome aos desfiados da planície."),
        ((), "Decido acolher Teodoro e deixar entrar na cidade."),
        ((), "Decido revelar o Livro dos Anos à cidade inteira."),
        ((), "Decido cortar o laço da Laçada."),
        ((), "Decido desfazer as muralhas e devolver os anos."),
    ]
    saga, respostas = await _jogar_saga(tmp_path, "cerco-de-urdume", rota, rank="C", campanhas_antes=_CICATRIZ_FEITA)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"bento_acobertado", "novelo_desenrolado", "fio_devolvido", "teodoro_acolhido", "sentinela_desligada",
            "rol_revelado", "guardia_parada", "lacada_cortada", "tear_emperrado", "muralhas_desfeitas",
            "urraca_desamarrada"} <= marcas
    assert not marcas & {"novelo_destruido", "teodoro_entregue", "lacada_completa"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # O Nó destruído na Cicatriz pesa no fim: Urraca ganha +6; sem violência, nada mais.
    abertura = respostas[("urdume-ato-6", "abertura")]["mundo"]
    urraca = next(e for e in abertura["inimigos"] if e["id"] == "urraca_enovelada")
    assert urraca["vida"] == 72 + 6


@pytest.mark.guilda
@pytest.mark.asyncio
async def test_saga_nova_trava_para_rank_abaixo_do_pedido(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "rank_baixo", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        for sid, (rank, *_r) in NOVAS.items():
            anterior = "EDCBAS"["EDCBAS".index(rank) - 1]
            personagem = store.get_character(store.user_by_username("rank_baixo").id, pid)
            personagem.sheet = {**(personagem.sheet or {}), "guilda": {**((personagem.sheet or {}).get("guilda") or {}),
                                                                      "rank": anterior}}
            store.update_character_sheet(personagem)
            r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": SAGAS[sid].atos[0].script.id})
            assert r.status_code == 409, (sid, r.text)
            assert r.json()["codigo"] == "rank_insuficiente" and r.json()["rankMinimo"] == rank
    store.close()


@pytest.mark.asyncio
async def test_coroa_de_ferrugem_de_ponta_a_ponta(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido usar o porta-estandarte para mandar um plano falso."),
        ((), "Decido poupar a cidade de Pedralva e tomar só o castelo."),
        ((), "Decido esconder a coroa e enterrar onde ninguém ache."),
        ((), "Decido fazer trégua com o Norte e abrigar os nortistas."),
        ((), "Decido guardar o segredo do pacto e falar com ela a sós."),
        ((), "Decido quebrar a coroa na bigorna."),
    ]
    urdume = {"cerco-de-urdume": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["muralhas_desfeitas", "urraca_desamarrada"]}}
    saga, respostas = await _jogar_saga(tmp_path, "coroa-de-ferrugem", rota, rank="B", campanhas_antes=urdume)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"estandarte_usado", "pedralva_poupada", "cavaleiro_esfriado", "coroa_escondida", "vulto_acalmado",
            "tregua_com_norte", "geada_convencida", "pacto_conversado", "carrasco_desarmado", "coroa_quebrada",
            "isolda_salva"} <= marcas
    assert not marcas & {"pedralva_saqueada", "coroa_com_isolda", "pacto_ajudado"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # Sem violência e com o pacto conversado, Isolda não escala.
    abertura = respostas[("ferrugem-ato-6", "abertura")]["mundo"]
    isolda = next(e for e in abertura["inimigos"] if e["id"] == "isolda_enferrujada")
    assert isolda["vida"] == 104


@pytest.mark.asyncio
async def test_herdeiro_da_areia_lenta_de_ponta_a_ponta(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido poupar Tadeu em troca do plano de Bragante."),
        ((), "Decido fugir com o herdeiro para o deserto."),
        ((), "Decido usar a profecia com regras: o menino só manda em quem pedir."),
        ((), "Decido ensinar Ciro a usar a voz com limite."),
        ((), "Decido impedir o sacrifício e salvar o menino."),
        ((), "Decido virar a ampulheta para o Areal recomeçar."),
    ]
    ferrugem = {"coroa-de-ferrugem": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["coroa_quebrada", "isolda_salva"]}}
    saga, respostas = await _jogar_saga(tmp_path, "herdeiro-da-areia-lenta", rota, rank="A", campanhas_antes=ferrugem)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"tadeu_poupado_pelo_plano", "herdeiro_no_deserto", "capitao_cegado", "profecia_com_regras",
            "escaravelho_guiado", "voz_com_limite", "comandante_rendido", "plano_impedido", "guarda_mor_parado",
            "ampulheta_virada", "ciro_salvo"} <= marcas
    assert not marcas & {"capitao_morto", "voz_mantida", "plano_ajudado"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    abertura = respostas[("areal-ato-6", "abertura")]["mundo"]
    ciro = next(e for e in abertura["inimigos"] if e["id"] == "herdeiro_mandante")
    assert ciro["vida"] == 128


@pytest.mark.asyncio
async def test_seis_eras_de_vespera_de_ponta_a_ponta(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido deixar a Clepsidra com Horácia."),
        ((), "Decido trocar o fio da pedra por uma cópia falsa para enganar Anacronte."),
        ((), "Decido levar Nina junto na Clepsidra."),
        ((), "Decido carregar o último Fio-Mestre comigo."),
        ((), "Decido recusar qualquer sacrifício e procurar outro jeito."),
        ((), "Decido devolver os Fios-Mestres às eras."),
    ]
    anteriores = {"cicatriz-do-multiverso": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["no_estabilizado"]},
                  "cerco-de-urdume": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["lacada_completa"]}}
    saga, respostas = await _jogar_saga(tmp_path, "seis-eras-de-vespera", rota, rank="A", campanhas_antes=anteriores)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"clepsidra_com_horacia", "fio_trocado", "sentinela_acalmada", "nina_junto", "coletor_enganado",
            "ultimo_fio_carregado", "mao_enganada", "sem_sacrificio", "eco_convencido", "fios_devolvidos",
            "anacronte_poupado"} <= marcas
    assert not marcas & {"fio_do_comeco_levado", "nina_entregue", "eco_destruido"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # A Laçada completa em Urdume foi um ensaio que deu certo: Anacronte chega com +6.
    abertura = respostas[("eras-ato-6", "abertura")]["mundo"]
    anacronte = next(e for e in abertura["inimigos"] if e["id"] == "anacronte")
    assert anacronte["vida"] == 160 + 6


@pytest.mark.asyncio
async def test_avesso_da_costura_de_ponta_a_ponta(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido mostrar a página de Anacronte a Tácito."),
        ((), "Decido deixar o primeiro fragmento com Entrelinha em troca da verdade."),
        ((), "Decido levar o segundo fragmento do Fuso comigo."),
        ((), "Decido quebrar o terceiro fragmento do Fuso."),
        ((), "Decido negociar um acordo com a Guilda sobre o plano do Arremate."),
        ((), "Decido recoser o Véu com folga, com o Fuso no meio."),
    ]
    anteriores = {"cicatriz-do-multiverso": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["confia_fastio"]},
                  "seis-eras-de-vespera": {"concluidos": [1, 2, 3, 4, 5, 6], "marcas": ["fios_com_anacronte"]}}
    saga, respostas = await _jogar_saga(tmp_path, "avesso-da-costura", rota, rank="S", campanhas_antes=anteriores)
    marcas = set(saga["campanha"].get("marcas") or [])
    assert {"pagina_com_tacito", "primeiro_fragmento_trocado", "segundo_fragmento_levado", "terceiro_fragmento_quebrado",
            "arremate_negociado", "veu_recosido_com_folga", "arauto_entrelinhas_desmentido",
            "arauto_esquadro_desalinhado", "arauto_fome_saciado", "costura_convencida"} <= marcas
    assert not marcas & {"veu_arrematado", "veu_descosturado", "arremate_apoiado", "costura_destruida"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # Anacronte com os Fios-Mestres reescreveu um pedaço da Costura: ela chega com +6.
    abertura = respostas[("avesso-ato-6", "abertura")]["mundo"]
    costura = next(e for e in abertura["inimigos"] if e["id"] == "costura_viva")
    assert costura["vida"] == 190 + 6
