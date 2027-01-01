"""Cartão 398 (QA 31/12): marco/objetivo travado em 0/1 e recompensa não paga.

Desde o cartão 365, vencer o Guardião na luta revela quem ele é, mas deixa "Investigar o farol" pulado. E desde a
Fase 2 (item 3) todo passo narrativo aberto fica pulado quando o chefe cai antes dele. O pulado era para sempre: o
herói voltava, investigava, achava as pistas, e o mapa seguia em 0/1, o Diário dizia "(pulado)" e a conclusão
cortava 25% da XP por "passos pulados". Agora o passo pulado se cumpre jogando enquanto a missão está aberta:
o de identidade pelas pistas do motor, o narrativo comum pela regra de sempre (teste vencido). Quem nunca volta
ao passo continua com ele pulado e com o corte (régua do Erick, 15/12)."""

import json

import httpx
import pytest

from conftest import farol_sem_atores  # noqa: E402
from app import desfecho
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.diario_guilda import entradas_do_mundo
from app.engine import npcs
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.missions import STARTER
from app.progressao import contornados
from app.story import (
    Character,
    apply_engine_updates,
    apply_patch,
    initial_world,
    progresso_do_turno,
    validate_narrator_patch,
)
from app.story_progresso import registrar_ordem
from test_fase0_missao_farol import ROTEIRO, NarradorRoteirizado, _passo, dados_no_maximo  # noqa: F401

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _heroi():
    return Character("c", "u", "Rizzo", "Porto", "cacador", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _guardiao(world: dict) -> dict:
    return next(e for e in world["inimigos"] if e.get("final"))


def _guardiao_cai(world: dict) -> None:
    """O Guardião cai na luta: o marco dele vale e o que ficou para trás vira pulado (como no turno do motor)."""
    antes = dict(world["progressoConclusao"])
    _guardiao(world)["vida"] = 0
    world["progressoConclusao"]["guardiaoDerrotado"] = True
    registrar_ordem(world, antes)
    npcs.sincronizar(world)


def _estado_na_ordem(world: dict, chave: str) -> str:
    return next(item["estado"] for item in world["marcosOrdem"] if item["id"] == chave)


# --------------------------------------------------------------------------- identidade: pelas pistas
def test_pistas_juntadas_depois_da_queda_cumprem_o_passo_pulado():
    world = initial_world(_heroi(), STARTER)
    _guardiao_cai(world)
    assert desfecho.foi_pulado(world["progressoConclusao"]["causaDescoberta"]), "a queda sozinha não descobre nada"
    ator = next(a for a in npcs.atores(world) if a["id"] == "guardiao")
    linhas: list[str] = []
    for pista in ator["pistas"]:
        npcs._liberar_pista(world, ator, pista["id"], linhas)
    assert world["progressoConclusao"]["causaDescoberta"] is True
    assert _estado_na_ordem(world, "causaDescoberta") == "cumprido"
    assert contornados(world) == [], "o passo jogado não corta XP"
    textos = [e["texto"] for e in entradas_do_mundo(world) if e["tipo"] == "marco"]
    assert not any(t.endswith("(pulado)") for t in textos), textos
    assert any(linha.startswith("🧩") for linha in linhas)


def test_uma_pista_so_nao_fecha_a_identidade_pulada():
    world = initial_world(_heroi(), STARTER)
    _guardiao_cai(world)
    ator = next(a for a in npcs.atores(world) if a["id"] == "guardiao")
    precisa = int(ator["pistasParaIdentificar"])
    pistas = sorted(ator["pistas"], key=lambda p: int(p.get("peso") or 1))
    if int(pistas[0].get("peso") or 1) >= precisa:
        pytest.skip("uma pista só já fecha a identidade deste roteiro")
    npcs._liberar_pista(world, ator, pistas[0]["id"], [])
    assert desfecho.foi_pulado(world["progressoConclusao"]["causaDescoberta"])


def test_o_narrador_nao_fecha_a_identidade_pulada_sem_as_pistas():
    world = initial_world(_heroi(), STARTER)
    _guardiao_cai(world)
    progresso = {"testes": [{"resultado": "sucesso", "pericia": "investigacao"}], "inimigoCaiu": False}
    _clean, updates = validate_narrator_patch(world, {"marcos": {"causaDescoberta": True}},
                                              "examino o símbolo riscado na porta", progresso=progresso)
    assert "causaDescoberta" not in (updates.get("marcos") or {})


def test_missao_concluida_nao_reabre_o_pulado():
    world = initial_world(_heroi(), STARTER)
    _guardiao_cai(world)
    world["objetivoStatus"] = "concluida"
    ator = next(a for a in npcs.atores(world) if a["id"] == "guardiao")
    for pista in ator["pistas"]:
        npcs._liberar_pista(world, ator, pista["id"], [])
    assert desfecho.foi_pulado(world["progressoConclusao"]["causaDescoberta"]), "o que foi pago não muda depois"


# --------------------------------------------------------------------------- passo narrativo comum: teste vencido
def _agir(world, action, intent, seed):
    return resolve_action(character=_heroi(), world=json.loads(json.dumps(world)), action=action, intent=intent,
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def _turno(world, action, intent, patch, seed):
    res = _agir(world, action, intent, seed)
    progresso = progresso_do_turno(res, world)
    locked = res["mundo"]
    clean, updates = validate_narrator_patch(locked, patch, action, progresso=progresso)
    novo = apply_patch(locked, clean)
    for chave in ("progressoConclusao", "inimigos", "recompensaElegivel", "marcosConclusao", "roteiroId", "marcosOrdem"):
        if chave in locked:
            novo[chave] = locked[chave]
    apply_engine_updates(novo, updates)
    return novo, res


def test_teste_vencido_cumpre_o_passo_narrativo_pulado_pela_queda_do_chefe():
    world = initial_world(_heroi(), farol_sem_atores())
    _guardiao_cai(world)
    assert desfecho.foi_pulado(world["progressoConclusao"]["causaDescoberta"])
    intent = parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": "investigacao",
                                                                      "dificuldade": "facil", "alvo": "registros"}}))
    for n in range(40):
        novo, res = _turno(world, "investigo os registros do faroleiro", intent,
                           {"marcos": {"causaDescoberta": True}}, f"inv{n}")
        if res["rolagem"]["resultado"] == "sucesso":
            assert novo["progressoConclusao"]["causaDescoberta"] is True
            assert _estado_na_ordem(novo, "causaDescoberta") == "cumprido"
            assert contornados(novo) == []
            return
        assert desfecho.foi_pulado(novo["progressoConclusao"]["causaDescoberta"]), "falha não cumpre"
    pytest.fail("nenhum sucesso em 40 rolagens")


def test_acao_trivial_nao_cumpre_o_passo_pulado():
    world = initial_world(_heroi(), farol_sem_atores())
    _guardiao_cai(world)
    nenhum = parse_intent(json.dumps({"intencao": "nenhum", "teste": {"tipo": "nenhum"}}))
    novo, _res = _turno(world, "olho o símbolo da caixa", nenhum, {"marcos": {"causaDescoberta": True}}, "t0")
    assert desfecho.foi_pulado(novo["progressoConclusao"]["causaDescoberta"])


# --------------------------------------------------------------------------- ponta a ponta: mapa e recompensa
@pytest.mark.asyncio
@pytest.mark.usefixtures("dados_no_maximo")
async def test_farol_pela_luta_e_depois_investigando_paga_cheio_e_fecha_o_mapa(tmp_path, monkeypatch):
    roteiro = dict(ROTEIRO)
    roteiro["ataco o guardi"] = _passo({"tipo": "ataque", "atributo": "forca", "pericia": "", "dificuldade": "medio",
                                        "vantagem": "nenhuma"}, {"local": "Galeria da lanterna"})
    monkeypatch.setattr("test_fase0_missao_farol.ROTEIRO", roteiro)
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "qa_398", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Caju Valente", "origem": "Porto", "arquetipo": "Errante", "conceito": "jovem espadachim",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=h, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": personagem["id"],
                                                                 "roteiroId": "farol-de-vespera"})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(texto):
            r = await client.post(url, headers=h, json={"texto": texto})
            assert r.status_code == 200, r.text
            return r.json()["mundo"]

        await client.post(url, headers=h, json={"abertura": True})
        await agir("Falo com Maíra: o que há na caixa?")
        await agir("Subo a escadaria do farol até a galeria da lanterna.")
        for _ in range(12):
            mundo = await agir("Ataco o Guardião com a espada.")
            if int(_guardiao(mundo).get("vida") or 0) <= 0:
                break
        assert desfecho.foi_pulado(mundo["progressoConclusao"]["causaDescoberta"]), "o defeito começa aqui (cartão 365)"

        mundo = await agir("Volto à escadaria e examino o símbolo riscado na porta.")
        assert mundo["progressoConclusao"]["causaDescoberta"] is True
        no = next(n for n in mundo["mapa"]["nos"] if n["id"] == "obj-causaDescoberta")
        assert no["estado"] == "concluido" and no["progresso"] == {"atual": 1, "total": 1}

        await agir("Subo ao topo do farol.")
        mundo = await agir("Decido: deixo a caixa lacrada sob a guarda do Guardião, aqui no farol.")
        assert mundo["objetivoStatus"] == "concluida" and mundo.get("xpPago") is True
        objetivos = [n for n in mundo["mapa"]["nos"] if n["tipo"] == "objetivo"]
        assert all(n["progresso"] == {"atual": 1, "total": 1} for n in objetivos), objetivos
        xp = mundo["recompensa"]["xp"]
        assert "pulados" not in (xp.get("motivo") or ""), xp
        assert xp["parcelas"][0]["xp"] == xp["cartao"], "a missão paga o valor cheio do cartão"
    app.state.store.close()
