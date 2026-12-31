"""A missão não conclui com a escolha final pendente (playtest de produção do Farol, 21/12).

O botão do mapa manda "Sigo para Topo do farol para decidir o destino da caixa.". No desfecho o motor lia o "decidir"
da viagem como a própria decisão: a missão fechava na chegada, sem apresentar as saídas. Valia para todo roteiro.

Sem rede e sem IA: motor puro, e um ponta a ponta do Farol com o narrador roteirizado da Fase 0."""

import json

import httpx
import pytest

from app import desfecho
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.mapas import mapa_da_missao
from app.marco_acao import juntar_acoes
from app.missions import CATALOG, STARTER, mission_by_id
from app.story import Character, apply_engine_updates, apply_patch, format_world, initial_world, validate_narrator_patch
from tests.test_fase0_missao_farol import NarradorRoteirizado, dados_no_maximo  # noqa: F401

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
SEM_PROGRESSO = {"testes": [], "inimigoCaiu": False}
FRUTO = CATALOG["travessia-fruto-que-nao-apodrece"]
ATO_4 = mission_by_id("cicatriz-ato-4")
# (roteiro, marco final, uma saída dita com as palavras do jogador)
COM_ESCOLHA = [
    pytest.param(STARTER, "escolhaFinal", "Entrego a caixa a Maíra.", id="farol"),
    pytest.param(FRUTO, "destinoDosFrutos", "Enterro os frutos em Cinzário.", id="travessia-fruto"),
    pytest.param(ATO_4, "pactoComCinzario", "Prometo a Vesta que volto para ajudar Cinzário.", id="saga-ato-4"),
]


def _mundo(roteiro):
    """Tudo cumprido menos a decisão, com o chefe já superado."""
    heroi = Character("c", "u", "Rizzo", "Porto", "cacador", "", dict(ATTRS),
                      ensure_level_one_marks(blank_sheet("cacador", ATTRS)))
    world = initial_world(heroi, roteiro)
    for chave, _rotulo, tipo in roteiro.markers:
        if tipo != "final":
            world["progressoConclusao"][chave] = True
    for inimigo in world.get("inimigos") or []:
        inimigo.update({"ativo": False, "superado": True})
    if isinstance(world.get("viagem"), dict):
        world["viagem"]["chegou"] = True
    return world


def _botoes(roteiro, world):
    """O que cada botão de viagem do mapa manda como ação."""
    nos = (mapa_da_missao(roteiro.id, world) or {}).get("nos") or []
    return [n["acao"]["texto"] for n in nos if (n.get("acao") or {}).get("tipo") in {"irPara", "seguir"}]


def _botao_do_final(roteiro, world, marco):
    nos = mapa_da_missao(roteiro.id, world)["nos"]
    return next(n["acao"]["texto"] for n in nos if n["id"] == "obj-" + marco)


def _turno(world, texto, patch=None):
    limpo, updates = validate_narrator_patch(world, dict(patch or {}), texto, progresso=SEM_PROGRESSO)
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    desfecho.atualizar(novo, world, updates)
    return novo


def _todos():
    from app.rotina import ROTINAS
    from app.sagas import ATOS

    return [r for r in {**CATALOG, **ROTINAS, **ATOS}.values() if any(m[2] == "final" for m in r.markers)]


# --------------------------------------------------------------- chegar apresenta; decidir conclui


@pytest.mark.parametrize("roteiro,marco,decisao", COM_ESCOLHA)
def test_chegar_ao_local_final_apresenta_a_escolha_e_so_ela_conclui(roteiro, marco, decisao):
    world = _mundo(roteiro)
    chegou = _turno(world, _botao_do_final(roteiro, world, marco))
    assert chegou["objetivoStatus"] == "ativa" and not chegou.get("recompensaElegivel")
    assert not chegou["progressoConclusao"][marco]
    # A tela recebe as saídas declaradas e o narrador, a ordem de apresentá-las.
    declaradas = list(dict(roteiro.marcos_extras)[marco]["opcoes"])
    tela = desfecho.publico(chegou)
    assert tela["ativa"] and [o["rotulo"] for o in tela["opcoes"]] == declaradas
    texto = format_world(chegou)
    assert "DESFECHO: falta só a decisão final" in texto and all(o in texto for o in declaradas)

    decidiu = _turno(chegou, decisao)
    assert decidiu["objetivoStatus"] == "concluida" and decidiu["recompensaElegivel"] is True
    assert decidiu["progressoConclusao"][marco] == decisao  # o Diário guarda a escolha, não a viagem


@pytest.mark.parametrize("roteiro,marco,_decisao", COM_ESCOLHA)
def test_narrador_tambem_nao_conclui_na_chegada(roteiro, marco, _decisao):
    """O narrador marca o fim e encerra na chegada: o motor recusa e diz o que falta."""
    world = _mundo(roteiro)
    fim = {"objetivoStatus": "concluida", "marcos": {marco: "decidiu"}, "beat": "A história termina"}
    chegou = _turno(world, _botao_do_final(roteiro, world, marco), fim)
    assert chegou["objetivoStatus"] == "ativa" and not chegou["progressoConclusao"][marco]
    assert chegou["faltaParaEncerrar"]


def test_nenhum_botao_do_mapa_conclui_missao_em_nenhum_roteiro():
    roteiros, apertados, sozinhas = _todos(), 0, []
    for roteiro in roteiros:
        world = _mundo(roteiro)
        for texto in _botoes(roteiro, world):
            apertados += 1
            patch, updates = validate_narrator_patch(world, {}, texto, progresso=SEM_PROGRESSO)
            if patch.get("objetivoStatus") == "concluida" or updates.get("marcos"):
                sozinhas.append((roteiro.id, texto))
    assert len(roteiros) > 300 and apertados > 1000
    assert sozinhas == []


def test_opcoes_declaradas_so_existem_em_marco_final():
    """É o tipo "final" que barra a conclusão: decisão declarada num marco do meio seria contornável."""
    for roteiro in _todos():
        tipos = {chave: tipo for chave, _rotulo, tipo in roteiro.markers}
        for chave, extra in roteiro.marcos_extras:
            if extra.get("opcoes"):
                assert tipos[chave] == "final", (roteiro.id, chave)


# --------------------------------------------------------------- o que é e o que não é decisão


@pytest.mark.parametrize("texto", [
    "Sigo para Topo do farol para decidir o destino da caixa",
    "Sigo para Topo do farol para escolher o que fazer com a caixa.",
    "Subo ao topo do farol para entregar a caixa a quem a espera.",
    "Subo ao topo do farol para decidir o destino da caixa e observo a luz azul.",
    "Vou até o topo do farol, para decidir com calma.",
    "Decido subir ao topo do farol.",
    "Preciso decidir o destino da caixa.",
    "Converso com Maíra antes de escolher.",
    "Ainda não decidi o que fazer com a caixa.",
])
def test_viagem_e_intencao_nao_decidem(texto):
    novo = _turno(_mundo(STARTER), texto)
    assert novo["objetivoStatus"] == "ativa" and not novo["progressoConclusao"]["escolhaFinal"]


@pytest.mark.parametrize("texto", [
    "Subo ao topo do farol e abro a caixa.",
    "Volto ao cais e entrego a caixa a Maíra.",
    "Vou entregar a caixa a Maíra.",
    "Decido: usar a caixa para confrontar quem reacendeu o farol.",
    "Decido entregar a caixa a Maíra.",
    "Levo a caixa de volta para Maíra.",
    "Vou fugir com a caixa.",
    desfecho.TEXTO_ENCERRAR,
])
def test_dizer_a_saida_continua_decidindo(texto):
    novo = _turno(_mundo(STARTER), texto)
    assert novo["objetivoStatus"] == "concluida" and novo["progressoConclusao"]["escolhaFinal"]


def test_nome_de_lugar_nao_e_verbo_de_decisao():
    rasgo = CATALOG["contrato-cacada-do-rasgo"]  # "Rasgo" casava com o verbo rasgar
    world = _mundo(rasgo)
    assert _turno(world, "Volto para Última ponte do Rasgo.")["objetivoStatus"] == "ativa"


def test_viagem_antes_da_hora_nao_vira_decisao_guardada():
    """Fim em aberto: a decisão sem volta guardada fecharia a missão sozinha quando o chefe caísse."""
    world = _mundo(FRUTO)
    world["progressoConclusao"]["colecionadorSuperado"] = False
    _patch, updates = validate_narrator_patch(world, {}, "Sigo para o Pomar de cinzas para enterrar os frutos.",
                                              progresso=SEM_PROGRESSO)
    assert "decisaoAntecipada" not in updates and "decisaoAntesDaHora" not in updates
    _patch, updates = validate_narrator_patch(world, {}, "Enterro os frutos.", progresso=SEM_PROGRESSO)
    assert updates["decisaoAntecipada"]["marco"] == "destinoDosFrutos"


def test_na_mesa_a_viagem_de_um_nao_decide_e_a_decisao_de_outro_vale():
    world = _mundo(STARTER)
    viagem = _botao_do_final(STARTER, world, "escolhaFinal")
    assert _turno(world, juntar_acoes([viagem, "Espero perto da escada"]))["objetivoStatus"] == "ativa"
    # Sem ponto final, a viagem de um não engole a decisão do colega.
    for ida in (viagem, "Subo ao topo do farol para ver a luz"):
        assert _turno(world, juntar_acoes([ida, "Entrego a caixa a Maíra"]))["objetivoStatus"] == "concluida"


# --------------------------------------------------------------- ponta a ponta


@pytest.mark.asyncio
async def test_farol_pela_api_o_botao_do_mapa_leva_ao_topo_e_a_escolha_fecha(tmp_path, dados_no_maximo):  # noqa: F811
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "farol_escolha", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Caju Valente", "origem": "Porto", "arquetipo": "Errante", "conceito": "jovem espadachim",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=h, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": personagem["id"],
                                                                 "roteiroId": STARTER.id})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(corpo):
            r = await client.post(url, headers=h, json=corpo)
            assert r.status_code == 200, r.text
            return r.json()["mundo"]

        await agir({"abertura": True})
        await agir({"texto": "Subo a escadaria do farol e examino o símbolo riscado na porta."})
        mundo = await agir({"texto": "Baixo a arma e proponho um acordo ao Guardião: mostro o símbolo da caixa."})
        assert mundo["progressoConclusao"]["guardiaoDerrotado"] is True
        botao = next(n["acao"]["texto"] for n in mundo["mapa"]["nos"] if n["id"] == "obj-escolhaFinal")
        assert botao == "Sigo para Topo do farol para escolher o que fazer com a caixa."

        mundo = await agir({"texto": botao})
        assert mundo["local"] == "Topo do farol"
        assert mundo["objetivoStatus"] == "ativa" and not mundo.get("xpPago")
        opcoes = mundo["decisaoFinal"]["opcoes"]
        assert [o["rotulo"] for o in opcoes] == list(dict(STARTER.marcos_extras)["escolhaFinal"]["opcoes"])

        mundo = await agir({"texto": opcoes[2]["texto"]})
        assert mundo["objetivoStatus"] == "concluida" and mundo.get("xpPago") is True
        assert json.dumps(mundo["progressoConclusao"]["escolhaFinal"], ensure_ascii=False) == '"Decido: abrir a caixa."'
    app.state.store.close()


def test_como_padrao_aponta_onde_as_saidas_estao():
    """Achado jogando em 30/12: "escolha uma das saídas abaixo" sem nenhum botão embaixo. As saídas ficam no
    painel Missão, sob "O que fazer agora", acima da lista de marcos; a frase padrão aponta para lá."""
    from pathlib import Path

    # Cartão 375: o painel Missão nasce do componente único (static/missao-tela.js).
    html = (Path(__file__).resolve().parents[1] / "static" / "missao-tela.js").read_text(encoding="utf-8")
    assert f'id: id("atalhos-rotulo"), textContent: "{desfecho.TITULO_DAS_SAIDAS}" }}' in html
    assert desfecho.TITULO_DAS_SAIDAS in desfecho.COMO_PADRAO
    assert "abaixo" not in desfecho.COMO_PADRAO
    # O título vem antes da lista de marcos, onde o "Falta: … — <como>" aparece.
    assert html.index('id: id("atalhos-rotulo")') < html.index('id: id("painel-marcos")')
