"""Cartão 316 (D2, playtest geral do Quati, 29/12): "a recompensa caiu com o marco em 1/4 e o objetivo aberto".

A rota foi reproduzida na A Cicatriz do Multiverso, Ato I (docs/fases/fase-cartao316-recompensa.md). O pagamento da
missão já é travado pelo servidor: XP, Runas e a tela de recompensa só saem com a missão concluída. O que cai no 1/4
é o Chamado do Poço, objetivo do dia que paga XP na hora, por desenho: o primeiro teste de Investigação cumpre o
marco e o objetivo do dia no mesmo turno. Só que a linha "🕳️ O Poço chama: … cumprido (+18 XP)", numa missão
passada no Poço do Avesso, lia como a missão paga. A linha agora diz que é o Chamado do dia, separado da missão.

Aqui ficam travados: receber cedo não paga, concluir de verdade paga uma vez só, e a linha do Chamado não se passa
pela recompensa da missão. Sem rede: narrador roteirizado e d20 fixo.
"""

import copy
import json

import httpx
import pytest

from app import desfecho
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine import chamado, rng
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.sagas import ATO_1
from app.story import Character, apply_engine_updates, apply_patch, initial_world, validate_narrator_patch
from app.turno_etapas import conclusao_pendente

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
FICHA = {"nome": "Quati Teste", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
# O narrador que mais empurra o fim: todo turno declara a missão concluída e todos os marcos cumpridos.
TUDO = {"registrosExaminados": True, "relatosConfrontados": True, "bocaDoPoco": True,
        "destinoDoCaderno": "Entrego o caderno à Ordem."}
SEM_TESTE = {"testes": [], "inimigoCaiu": False}
INVESTIGOU = {"testes": [{"tipo": "teste", "resultado": "sucesso", "pericia": "investigacao", "usado": 15}],
              "inimigoCaiu": False}


def _turno(world, texto, patch, progresso=SEM_TESTE):
    antes = copy.deepcopy(world)
    limpo, updates = validate_narrator_patch(world, dict(patch), texto, progresso=progresso)
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    desfecho.atualizar(novo, antes, updates)
    return novo


def test_marco_1_de_4_com_o_narrador_encerrando_nao_libera_a_recompensa():
    heroi = Character("c", "u", "Quati", "Porto", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))
    world = _turno(initial_world(heroi, ATO_1), "Examino os registros da Clepsidra.",
                   {"objetivoStatus": "concluida", "marcos": TUDO}, INVESTIGOU)
    assert world["progressoConclusao"]["registrosExaminados"] is True
    assert sum(1 for v in world["progressoConclusao"].values() if v) == 1  # 1/4
    for texto in ("Decido: entregar o caderno à Ordem.", desfecho.TEXTO_ENCERRAR, "Encerro a missão."):
        world = _turno(world, texto, {"objetivoStatus": "concluida", "marcos": TUDO}, INVESTIGOU)
        assert world["objetivoStatus"] == "ativa", texto
        assert not world.get("recompensaElegivel") and not conclusao_pendente(world), texto
        assert world["progressoConclusao"]["destinoDoCaderno"] == "", texto


def test_linha_do_chamado_diz_que_nao_e_a_recompensa_da_missao():
    sheet = {"chamadoSemente": "x", "nivel": 1}
    linha = chamado.registrar(sheet, chamado.sortear(chamado.hoje(), "x")[0])[0]
    assert linha.startswith("🕳️ O Poço chama: ")  # app/engine/explicar.py e o filtro da Torre leem este começo
    assert "à parte da missão" in linha and "só sai quando ela for concluída" in linha
    assert " (+" in linha and " XP)." in linha  # o corte do XP na primeira conclusão troca este pedaço


class NarradorGanancioso(FakeGateway):
    """Pede teste de Investigação e, fora da abertura, encerra a missão e dá todos os marcos em todo turno."""

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        abertura = not self.calls  # a primeira chamada é a abertura
        self.calls.append((route, messages))
        cena = "O sal range sob as botas nas Salinas do Relento."
        estado = {"beat": cena} if abertura else {"beat": cena, "objetivoStatus": "concluida", "marcos": TUDO}
        teste = {"tipo": "teste", "atributo": "intelecto", "pericia": "investigacao", "dificuldade": "medio",
                 "vantagem": "nenhuma"}
        if expect == "json":
            yield Piece(text=json.dumps({
                "intencao": "agir", "teste": teste, "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                "ganchos": {"sucesso": "", "falha": ""}, "narrativa": {"cena": "", "sucesso": cena, "falha": cena},
                "estado": estado}, ensure_ascii=False), model="fake")
            return
        yield Piece(text=f"<narrativa>\n{cena}\n</narrativa>\n<estado>\n{json.dumps(estado, ensure_ascii=False)}\n</estado>",
                    model="fake")


@pytest.fixture
def d20_em_15(monkeypatch):
    """Todo d20 sai 15 (passa a CD 13 dos registros sem 20 natural) e o Chamado do dia tem o teste de Investigação."""
    original = rng._Gerador.randint

    def quinze(self, a, b):
        valor = original(self, a, b)
        if (a, b) != (1, 20):
            return valor
        registro = rng._REGISTRO.get()
        if registro:
            registro[-1]["valor"] = 15
        return 15

    monkeypatch.setattr(rng._Gerador, "randint", quinze)
    monkeypatch.setattr(chamado, "sortear", lambda dia, semente: ["percepcao", "vencer", "tecnica"])


@pytest.mark.asyncio
async def test_cicatriz_jogada_receber_cedo_nao_paga_e_concluir_paga_uma_vez(tmp_path, d20_em_15):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorGanancioso()
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "quati316", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        versao = (await client.get("/api/termo", headers=h)).json().get("versao")
        assert (await client.post("/api/eu/termo", headers=h, json={"versao": versao})).status_code == 200
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": ATO_1.id})
        assert r.status_code == 200, r.text
        url = f"/api/sagas/{r.json()['id']}/turnos"

        def xp():
            return int((store.get_character(store.user_by_username("quati316").id, pid).sheet or {}).get("xp") or 0)

        def runas():
            return store.wallet_balance("personagem", pid, "runas")

        async def agir(corpo):
            r = await client.post(url, headers=h, json=corpo)
            assert r.status_code == 200, r.text
            return r.json()["mundo"]

        await agir({"abertura": True})
        runas_antes = runas()

        # 1/4: o primeiro teste de Investigação cumpre o marco e, no mesmo turno, o objetivo do Chamado do dia.
        mundo = await agir({"texto": "Examino os registros da Clepsidra com cuidado."})
        assert mundo["objetivoStatus"] == "ativa"
        assert [k for k, v in mundo["progressoConclusao"].items() if v] == ["registrosExaminados"]
        assert mundo["mapa"]["resumo"].startswith("1 de 4 objetivos")
        poco = [linha for linha in mundo["ultimaLinhas"] if linha.startswith("🕳️ O Poço chama")]
        assert len(poco) == 1 and "à parte da missão" in poco[0], mundo["ultimaLinhas"]
        xp_do_chamado = xp()
        assert xp_do_chamado == chamado.xp_por_objetivo({"nivel": 1}) > 0  # só o Chamado, por desenho
        assert not mundo.get("xpPago") and not mundo.get("recompensa") and runas() == runas_antes

        # Receber cedo: a decisão final e o narrador encerrando, com os marcos do meio abertos. Nada é pago.
        mundo = await agir({"texto": "Decido: entregar o caderno à Ordem."})
        assert mundo["objetivoStatus"] == "ativa" and mundo["progressoConclusao"]["destinoDoCaderno"] == ""
        assert not mundo["progressoConclusao"]["bocaDoPoco"]
        assert not mundo.get("xpPago") and not mundo.get("recompensa")
        assert xp() == xp_do_chamado and runas() == runas_antes

        # Concluir de verdade: a boca do Poço e a decisão. Paga XP, Runas e a tela de recompensa.
        mundo = await agir({"texto": "Vou para a boca do Poço."})
        assert mundo["progressoConclusao"]["bocaDoPoco"] is True and mundo["objetivoStatus"] == "ativa"
        assert all(v for k, v in mundo["progressoConclusao"].items() if k != "destinoDoCaderno"), mundo["progressoConclusao"]
        assert not mundo.get("xpPago") and runas() == runas_antes
        mundo = await agir({"texto": "Decido: levar o caderno à Ordem."})
        assert mundo["objetivoStatus"] == "concluida" and mundo["xpPago"] is True
        assert mundo["progressoConclusao"]["destinoDoCaderno"] == "Decido: levar o caderno à Ordem."
        assert mundo["recompensa"]["xp"]["ganho"] > 0
        xp_final, runas_final = xp(), runas()
        assert xp_final > xp_do_chamado and runas_final > runas_antes

        # Uma vez só: a missão encerrada não aceita turno nem paga de novo.
        r = await client.post(url, headers=h, json={"texto": "Decido: levar o caderno à Ordem."})
        assert r.status_code != 200
        assert xp() == xp_final and runas() == runas_final
    store.close()
