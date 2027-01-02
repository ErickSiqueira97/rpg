"""Cartão 441: a diária da Praga só fechava pela rede dos 10 turnos parados (QA em produção, 01/01 15:50).

Três pernas, todas no mecanismo comum das missões de roteiro (diária, gerada, contrato, saga):

1. Soft-lock: o passo "Seguir os rastros" tem o rótulo "Origem da praga encontrada". A perícia do passo saía do
   rótulo (Percepção), e o teste obrigatório (desfecho.teste_do_marco) só via os verbos da Percepção. "Sigo os
   rastros", o que a tela pede, caía sem teste quando o narrador não pedia um: nenhum dado, nenhum marco, nenhuma
   falha contada. O passo só andava no 10º turno parado (app/engine/falha_repetida.py).
2. Estado velho: no solo, o fim do turno era comparado com o mundo já resolvido pelo motor, não com o de antes do
   turno (a mesa já usava o de antes). O passo que o próprio motor andou não zerava o turnosSemMarco, e o lugar novo
   do botão do mapa fazia a presença dos NPCs achar que o herói não tinha saído do lugar.
3. Recompensa: a rede não corta XP (o passo fica "cumprido", não "pulado"). Aqui se prova o pagamento da diária
   jogada pelo caminho normal, com o número da tabela.
"""

import json
import re

import httpx
import pytest

from app import llm_fake
from app import rotina as R
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app import desfecho
from app.engine import falha_repetida
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.llm_respostas import Piece
from app.mapas import objetivo_do_marco
from app.progressao import (MULTIPLICADOR_RUNAS, MULTIPLICADOR_XP, RUNAS_POR_RANK, XP_POR_RANK, contornados,
                            recompensa_de_conclusao)
from app.story import Character, initial_world, mission_markers
from app.turno_etapas import montar_mundo
from scripts.checar_catalogo_375 import catalogo
from test_guilda_rank import FICHA_API, _conta
from tests.test_fase0_missao_farol import dados_no_maximo  # noqa: F401 (fixture: a luta não depende da sorte)

RID = "rotina-praga-vespera-e"
PRAGAS = sorted(rid for rid in R.ROTINAS if rid.startswith("rotina-praga-"))
SEM_TESTE = {"tipo": "nenhum", "intencao": "nenhum"}
ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _heroi():
    return Character("c", "u", "Lia", "Vale", "cacador", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


# --------------------------------------------------------------------------- perna 1: o objetivo da tela é o teste
@pytest.mark.parametrize("rid", PRAGAS)
def test_sigo_os_rastros_vira_o_teste_do_passo_em_toda_praga(rid):
    world = initial_world(_heroi(), R.ROTINAS[rid])
    for texto in ("Sigo os rastros.", "Seguir os rastros", "Sigo os rastros até a origem da praga."):
        intent = desfecho.teste_do_marco(world, texto, dict(SEM_TESTE))
        assert intent.get("forcado") and intent["marcoTentado"] == "origemAchada", (rid, texto, intent)
        assert intent["pericia"] == "sobrevivencia"  # o rastro é Sobrevivência, não Percepção
    # Percepção continua valendo para quem procura (o rótulo diz "encontrada").
    assert desfecho.teste_do_marco(world, "Procuro a origem da praga.", dict(SEM_TESTE))["pericia"] == "percepcao"
    # Citar o passo sem tentá-lo não rola nada.
    assert desfecho.teste_do_marco(world, "Penso na origem da praga.", dict(SEM_TESTE)) == SEM_TESTE


def test_pericia_declarada_no_roteiro_segue_sendo_a_unica():
    """A Caçada declara Sobrevivência no rastro: o verbo do objetivo não abre outra perícia."""
    rid = next(r for r in R.ROTINAS if r.startswith("rotina-caca-"))
    world = initial_world(_heroi(), R.ROTINAS[rid])
    intent = desfecho.teste_do_marco(world, "Sigo o rastro da criatura.", dict(SEM_TESTE))
    assert intent["pericia"] == "sobrevivencia" and intent["marcoTentado"] == R.MARCO_DO_RASTRO


def _em_primeira_pessoa(objetivo: str) -> str:
    """ "Seguir os rastros" → "Sigo os rastros.": o que o jogador escreve a partir do objetivo da tela."""
    verbo, _, resto = objetivo.partition(" ")
    irregulares = {"seguir": "Sigo", "perseguir": "Persigo", "descobrir": "Tento descobrir"}
    dito = irregulares.get(verbo.lower()) or (verbo[:-2] + "o" if verbo[-2:] in {"ar", "er", "ir"} else verbo)
    return f"{dito} {resto}".strip() + "."


def test_no_catalogo_inteiro_o_objetivo_da_tela_vira_o_teste_do_proprio_passo():
    """O mecanismo, não só a Praga: em todo roteiro (diária, gerada, contrato, saga, mesa), no passo da vez, fazer o que
    o objetivo da tela pede ("Sigo os rastros", "Investigo o farol") pede o teste desse passo. A travessia (Atravessar,
    Cruzar) tem a regra própria do cartão 370: aproximar-se não é atravessar."""
    falhas, conferidos = [], 0
    for _origem, _chave, script in catalogo():
        world = initial_world(_heroi(), script)
        for marco in [m for m in mission_markers(world) if m.get("tipo") == "narrativo"]:
            pericia = desfecho.pericia_do_objetivo(world, marco)
            if marco in desfecho._marcos_narrativos_abertos(world) and pericia and pericia != "atletismo":
                objetivo = objetivo_do_marco(script.id, marco["id"], "", world["progressoConclusao"], world)
                intent = desfecho.teste_do_marco(world, _em_primeira_pessoa(objetivo), dict(SEM_TESTE))
                conferidos += 1
                if intent.get("marcoTentado") != marco["id"]:
                    falhas.append(f"{script.id}:{marco['id']} ({_em_primeira_pessoa(objetivo)!r})")
            world["progressoConclusao"][marco["id"]] = True  # o passo da vez, na ordem do roteiro
    assert conferidos > 150 and falhas == []


# --------------------------------------------------------------------------- perna 2: o "antes" é o de antes do turno
def _montar(antes: dict, travado: dict, texto: str = "Fico quieto.") -> dict:
    mundo, _patch = montar_mundo(character=_heroi(), memory={"mundo": antes}, locked_world=travado, patch_narrador={},
                                 texto_jogador=texto, abertura=False, progresso={}, protegidos=())
    return mundo


def test_o_passo_que_o_motor_andou_zera_a_conta_de_turnos_parados():
    antes = initial_world(_heroi(), R.ROTINAS[RID])
    antes["turnosSemMarco"] = 5
    travado = json.loads(json.dumps(antes))
    travado["progressoConclusao"]["origemAchada"] = True  # o avanço com custo, no motor
    assert _montar(antes, travado)["turnosSemMarco"] == 0


def test_o_botao_do_mapa_nao_leva_o_npc_da_cena_de_antes():
    antes = initial_world(_heroi(), R.ROTINAS[RID])
    antes["local"] = "Balcão da Guilda"
    antes["npcs"] = [{"nome": "Quitéria Alinhavo", "presente": True}]  # sem local gravado: estava na cena de antes
    travado = json.loads(json.dumps(antes))
    travado["local"] = "Rastros da praga"  # o motor moveu o herói (botão do mapa)
    mundo = _montar(antes, travado, "Sigo para Rastros da praga para seguir os rastros.")
    quiteria = mundo["npcs"][0]
    assert quiteria["local"] == "Balcão da Guilda" and quiteria["presente"] is False


# --------------------------------------------------------------------------- perna 3: a rede não corta a recompensa
def test_o_passo_que_a_rede_andou_paga_cheio():
    """A recompensa mínima não vem da rede: o passo que ela anda fica "cumprido" (não "pulado"), não entra nos
    contornados e a conclusão paga o mesmo que pelo caminho normal."""
    world = initial_world(_heroi(), R.ROTINAS[RID])
    assert falha_repetida.destravar_parado(world, []) == "passo"
    assert world["progressoConclusao"]["origemAchada"] is True and contornados(world) == []
    pela_rede = recompensa_de_conclusao("E", "rotina", 1, 0, contornados(world), turnos=10)
    normal = recompensa_de_conclusao("E", "rotina", 1, 0, [], turnos=10)
    assert pela_rede == normal and pela_rede["fatorJogado"] == 1.0 and pela_rede["motivo"] == ""


# --------------------------------------------------------------------------- a diária jogada pela API, sem a rede
def _acao(messages) -> str:
    ultima = messages[-1].get("content") or ""
    achadas = re.findall(r"<acao_do_jogador[^>]*>(.*?)</acao_do_jogador>", ultima, re.S)
    return achadas[-1] if achadas else ultima


def _decidir(acao: str) -> tuple[dict, dict]:
    """O narrador de produção que travou a Praga: conta a chegada do botão do mapa, nunca marca passo nenhum e não pede
    teste para seguir rastro (só a luta é do motor)."""
    estado = {"beat": "A cena avança.", "quando": "depois"}
    chegada = re.search(r"\b(?:Sigo|Volto) para (.+?)(?: para [a-zà-ú].*)?\.\s*$", acao.strip())
    if chegada:
        estado["local"] = chegada.group(1)
    if re.search(r"\bataco\b", acao.lower()):
        return json.loads(llm_fake.fake_intent([{"content": acao}])), estado
    return ({"intencao": "nenhum", "teste": {"tipo": "nenhum", "atributo": "", "pericia": "", "dificuldade": "facil",
                                           "vantagem": "nenhuma"},
             "riscos": {"falha": "nenhum", "condicao_na_falha": None},
             "ganchos": {"sucesso": "a cena avança", "falha": "a cena complica"}}, estado)


@pytest.fixture
async def jogo(tmp_path, monkeypatch):
    async def stream(self, route, messages, *, expect="prose", temperature=None):
        decisao, estado = _decidir(_acao(messages))
        if expect == "json":
            if '"narrativa":{"cena"' in (messages[0].get("content") or ""):
                decisao["narrativa"] = {"cena": "A cena avança.", "sucesso": "A cena avança.", "falha": "A cena avança."}
                decisao["estado"] = estado
            yield Piece(text=json.dumps(decisao, ensure_ascii=False), model="fake")
            return
        yield Piece(text=f"<narrativa>\nA cena avança.\n</narrativa>\n<estado>\n{json.dumps(estado, ensure_ascii=False)}\n"
                         f"</estado>", model="fake")

    from app.engine import acao_testes

    redes = []
    real = falha_repetida.destravar_parado
    monkeypatch.setattr(falha_repetida, "destravar_parado", lambda w, linhas: redes.append(1) or real(w, linhas))
    monkeypatch.setattr(llm_fake.FakeGateway, "stream", stream)
    monkeypatch.setattr(acao_testes, "_roll_d20_for", lambda sheet, rng, a, b: ([15], 15, "normal"))
    monkeypatch.setattr(R, "oferta_do_dia", lambda *_a, **_k: [R.ROTINAS[RID]])
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        yield client, app, redes
    app.state.store.close()


def _botao(mundo: dict, marco: str) -> str:
    return next(n for n in mundo["mapa"]["nos"] if n["id"] == "obj-" + marco)["acao"]["texto"]


async def test_a_praga_diaria_conclui_pelo_caminho_normal_sem_a_rede(jogo, dados_no_maximo):  # noqa: F811
    client, app, redes = jogo
    store = app.state.store
    h = await _conta(client, "qa441")
    pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
    uid = store.user_by_username("qa441").id
    r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": RID})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    runas_antes = store.wallet_balance("personagem", pid, "runas", 2_000_000_000)

    async def turno(corpo):
        resp = await client.post(f"/api/sagas/{sid}/turnos", headers=h, json=corpo)
        assert resp.status_code == 200, resp.text
        return resp.json()["mundo"]

    mundo = await turno({"abertura": True})
    # 1. O rastro: ir até ele e segui-lo. O narrador não pede teste nem marca nada; o motor pede o de Sobrevivência.
    mundo = await turno({"texto": _botao(mundo, "origemAchada")})
    for _ in range(2):
        if mundo["progressoConclusao"]["origemAchada"]:
            break
        mundo = await turno({"texto": "Sigo os rastros."})
    assert mundo["progressoConclusao"]["origemAchada"] is True, "seguir os rastros seguiu sem resposta (soft-lock)"
    assert int(store.saga_memory(uid, sid)["mundo"]["turnosSemMarco"]) <= 1  # nem perto dos 10 da rede
    # 2. O ninho e o maior da praga (a luta é do motor; o chefe chega com 1 PV, o que se prova aqui é o caminho).
    mundo = await turno({"texto": _botao(mundo, "pragaVencida")})
    salvo = store.saga_memory(uid, sid)["mundo"]
    for inimigo in salvo["inimigos"]:
        if inimigo.get("final"):
            inimigo["vida"] = 1
    store.save_world(uid, sid, salvo)
    chefe = next(e for e in mundo["inimigos"] if e.get("final"))["nome"]
    for _ in range(10):
        if mundo["progressoConclusao"]["pragaVencida"]:
            break
        mundo = await turno({"texto": f"Ataco {chefe} com a espada."})
    assert mundo["progressoConclusao"]["pragaVencida"]
    # 3. O destino do ninho, pela saída da tela.
    mundo = await turno({"texto": _botao(mundo, "destinoDoNinho")})
    mundo = await turno({"texto": mundo["decisaoFinal"]["opcoes"][0]["texto"]})
    assert mundo["objetivoStatus"] == "concluida"

    # Nenhum passo andou pela rede: todos cumpridos jogando, nenhum "a história andou (turnos parados)".
    assert redes == [], "a diária só fechou pela rede dos 10 turnos parados"
    ordem = store.saga_memory(uid, sid)["mundo"]["marcosOrdem"]
    assert [(m["id"], m["estado"]) for m in ordem] == [
        ("origemAchada", "cumprido"), ("pragaVencida", "cumprido"), ("destinoDoNinho", "cumprido")]
    assert all(m.get("como") != falha_repetida.COMO_PARADO for m in ordem)
    # A recompensa é a da tabela, sem corte: metade do contrato de rank E (a diária paga a metade do rank).
    assert mundo["xpGanho"] == round(XP_POR_RANK["E"] * MULTIPLICADOR_XP["rotina"])
    ganho = store.wallet_balance("personagem", pid, "runas", 2_000_000_000) - runas_antes
    assert ganho == round(RUNAS_POR_RANK["E"] * MULTIPLICADOR_RUNAS["rotina"])
