"""Fase 2, Frente B (arco de sessão): itens 15 a 18, um teste (ou mais) por item."""

import json
import re

import httpx
import pytest

from conftest import farol_sem_atores  # noqa: E402
from app.config import Settings
from app.escolhas import ESCOLHAS, aberta, eco, reconhecer, registrar
from app.factory import create_app
from app.missions import CATALOG, STARTER
from app.story import Character, apply_engine_updates, initial_world, validate_narrator_patch
from tests.test_fase1_sagas_api import NarradorRoteirizado

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _heroi():
    return Character("c1", "u1", "Rizzo", "Véspera", "Errante", "", dict(ATTRS),
                     {"classeId": "espadachim", "racaId": "humano", "nivel": 1, "vidaMax": 12}, {"inventario": [], "equipados": {}})


VENCEU = {"testes": [{"tipo": "teste", "resultado": "sucesso", "pericia": "investigacao", "usado": 15}], "inimigoCaiu": False}


# ---------------------------------------------------------------- item 15: marco só pela ação no lugar dele
def test_item15_teste_vencido_sem_relacao_nao_credita_o_marco_proposto():
    world = initial_world(_heroi(), farol_sem_atores())
    _p, updates = validate_narrator_patch(world, {"marcos": {"causaDescoberta": True}}, "Pago uma bebida ao taverneiro.",
                                          progresso=VENCEU)
    assert not (updates.get("marcos") or {}).get("causaDescoberta")


def test_item15_acao_que_cita_o_marco_credita():
    world = initial_world(_heroi(), farol_sem_atores())
    _p, updates = validate_narrator_patch(world, {"marcos": {"causaDescoberta": True}},
                                          "Investigo a causa do farol aceso.", progresso=VENCEU)
    assert updates["marcos"]["causaDescoberta"] is True


def test_item15_inimigo_caido_nao_credita_passo_narrativo_de_brinde():
    world = initial_world(_heroi(), farol_sem_atores())
    world["inimigos"][0]["vida"] = 0
    world["progressoConclusao"]["guardiaoDerrotado"] = True
    _p, updates = validate_narrator_patch(world, {"objetivoStatus": "concluida"}, "Respiro fundo.",
                                          progresso={"testes": [], "inimigoCaiu": True})
    assert not (updates.get("marcos") or {}).get("causaDescoberta")


# ---------------------------------------------------------------- item 16: clímax depois de explorar
def _ataca_o_guardiao(world, seed="g"):
    from app.engine.resolve import resolve_action

    intent = {"tipo": "ataque", "intencao": "atacar", "alvo": "Guardião"}
    return resolve_action(character=_heroi(), world=world, action="Ataco o Guardião do Farol.", intent=intent,
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def test_item16_atalho_direto_ao_chefe_avisa_o_custo_sem_gastar_nada():
    world = initial_world(_heroi(), STARTER)
    vida = world["vida"]
    res = _ataca_o_guardiao(world)
    texto = "\n".join(res["linhas"])
    assert "Atalho direto" in texto and "Nada foi gasto" in texto and res.get("semRodada")
    assert res["mundo"]["vida"] == vida and not res["mundo"]["inimigos"][0].get("ativo")


def test_item16_repetir_aceita_o_custo_a_vista_e_a_luta_comeca():
    world = initial_world(_heroi(), STARTER)
    res = _ataca_o_guardiao(world)
    res = _ataca_o_guardiao(res["mundo"], seed="g2")
    texto = "\n".join(res["linhas"])
    custo = max(1, world["vidaMax"] // 5)
    assert f"−{custo} PV no caminho" in texto and "inicia o combate" in texto
    assert res["mundo"]["inimigos"][0]["ativo"]
    assert any(e.get("tipo") == "atalho" for e in res["mundo"]["escolhasFeitas"])  # registrado


def test_item16_com_pista_ou_escolha_o_chefe_vem_sem_custo():
    world = initial_world(_heroi(), STARTER)
    world["pistas"] = ["O símbolo do poste aponta a escada de serviço do farol."]
    res = _ataca_o_guardiao(world)
    assert "Atalho" not in "\n".join(res["linhas"]) and res["mundo"]["inimigos"][0]["ativo"]


def test_item16_narrador_nao_traz_o_chefe_antes_de_explorar():
    world = initial_world(_heroi(), farol_sem_atores())
    apply_engine_updates(world, {"ativar": ["Guardião do Farol de Véspera"]})
    assert not world["inimigos"][0].get("ativo")
    world["pistas"] = ["pegadas no farol"]
    apply_engine_updates(world, {"ativar": ["Guardião do Farol de Véspera"]})
    assert world["inimigos"][0]["ativo"]


# ---------------------------------------------------------------- item 17: escolha consequente em toda missão solo
def test_item17_toda_missao_solo_do_catalogo_tem_escolha_consequente():
    solo = {k for k, s in CATALOG.items() if s.kind == "missao"}
    assert solo <= set(ESCOLHAS), sorted(solo - set(ESCOLHAS))
    for rid, escolha in ESCOLHAS.items():
        assert escolha["pergunta"].endswith("?"), rid
        assert len(escolha["opcoes"]) >= 2, rid
        for o in escolha["opcoes"]:
            assert o["diario"] and o["eco"] and o["efeito"], (rid, o["id"])
            assert set(o["efeito"]) <= {"pista", "chefe", "vida", "runas", "pistaDoAtor", "reduzirVidaMax"}, (rid, o["id"])
            if "reduzirVidaMax" in o["efeito"]:
                assert o["efeito"]["reduzirVidaMax"] is True and float(o["efeito"]["chefe"]) > 0
            if "pistaDoAtor" in o["efeito"]:  # a pista citada existe no ator da própria missão (Contrapeso)
                ator_id, pista_id = o["efeito"]["pistaDoAtor"]
                ator = next(a for a in CATALOG[rid].atores if a["id"] == ator_id)
                assert any(p["id"] == pista_id for p in ator["pistas"]), (rid, o["id"])
            assert int(o["efeito"].get("runas") or 0) <= 15 and float(o["efeito"].get("chefe") or 0) <= 0.25
            assert reconhecer(escolha, o["texto"]) is o, (rid, o["id"])  # o chip escolhe a própria opção


def test_item17_escolha_registrada_vai_ao_diario_aplica_o_efeito_e_ecoa_nas_recompensas():
    world = initial_world(_heroi(), STARTER)
    assert registrar(world, "", abertura=True)[0].startswith("⚖️ Escolha:")
    linhas = registrar(world, "Deixo o guarda para os colegas e sigo o símbolo do poste.")
    assert linhas[0].startswith("⚖️ Escolha feita")
    assert "O símbolo do poste aponta a escada de serviço do farol." in world["pistas"]
    guardiao = world["inimigos"][0]
    assert guardiao["vida"] < guardiao["vidaMax"]
    assert any(e["tipo"] == "escolha" for e in world["eventos"])  # Diário
    assert eco(world) == ["Porque você seguiu o símbolo a tempo, achou a escada de serviço e pegou o Guardião desprevenido."]
    assert aberta(world) is None


def test_item17_texto_ambiguo_nao_escolhe_por_ninguem():
    escolha = ESCOLHAS["farol-de-vespera"]
    assert reconhecer(escolha, "Penso se socorro o guarda ou se sigo o símbolo do poste") is None


def test_item17_runas_da_escolha_entram_so_quando_a_missao_paga():
    from app.turno_etapas import _premio_da_conclusao

    src = open("app/turno_etapas.py", encoding="utf-8").read()
    assert 'extra and int(premio.get("runas") or 0) > 0' in src and _premio_da_conclusao


# ---------------------------------------------------------------- item 18: primeira escolha em até 3 turnos (jogado)
@pytest.mark.asyncio
async def test_item18_primeira_escolha_consequente_em_ate_tres_turnos(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    narrador = NarradorRoteirizado()
    narrador.roteiro = {}
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "fase2b", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ATTRS}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": STARTER.id})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        abertura = (await client.post(url, headers=h, json={"abertura": True})).json()
        assert abertura["mundo"]["escolhaAberta"]["opcoes"][0]["rotulo"] == "Socorrer o guarda"
        assert any("⚖️ Escolha:" in linha for linha in abertura["mundo"].get("ultimaLinhas") or [])
        um = (await client.post(url, headers=h, json={"texto": "Olho a névoa do cais."})).json()
        assert um["mundo"]["escolhaAberta"]
        dois = (await client.post(url, headers=h, json={"texto": "Desço nas pedras e socorro o guarda preso."})).json()
        feitas = [e for e in dois["mundo"]["escolhasFeitas"] if e["tipo"] == "consequente"]
        assert feitas and feitas[0]["id"] == "socorrer" and feitas[0]["turno"] <= 3
        assert dois["mundo"]["escolhaAberta"] is None
        assert re.search(r"socorr", json.dumps(dois["mundo"]["escolhasFeitas"], ensure_ascii=False))
