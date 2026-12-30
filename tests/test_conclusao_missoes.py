"""Conclusão de missão com roteiro: marcos, rendição, missões antigas e a segunda missão."""

import json

import httpx
import pytest

from conftest import farol_sem_atores  # noqa: E402
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.missions import CATALOG, SAL, STARTER, format_script
from app.missoes_c6 import MISSOES_C6
from app.missoes_c10 import MISSOES_C10
from app.missoes_geradas import MISSOES_GERADAS
from app.missoes_topo import MISSOES_TOPO
from app.travessias import TRAVESSIAS
from app.story import (
    Character,
    apply_engine_updates,
    apply_patch,
    format_world,
    initial_world,
    markers_satisfied,
    mission_markers,
    validate_narrator_patch,
)

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}

MISSOES_C6_IDS = [m.id for m in (*MISSOES_C6, *TRAVESSIAS, *MISSOES_C10, *MISSOES_TOPO, *MISSOES_GERADAS)]  # Fases C6, C8, C10, plano de 15/12 e importador (Fase 1 do Plano Master)


def _hero(classe="cacador"):
    return Character("c", "u", "Rizzo", "Porto", classe, "", ATTRS, ensure_level_one_marks(blank_sheet(classe, ATTRS)))


# Progresso real que o motor confirmou no turno (story.progresso_do_turno).
SEM_PROGRESSO = {"testes": [], "inimigoCaiu": False}
CAIU_NO_TURNO = {"testes": [], "inimigoCaiu": True}


def _teste_vencido(pericia="persuasao", natural=20):
    # Contra o chefe, só o 20 natural convence (app/engine/chefe.py): o motor marca a rolagem "contraOChefe".
    return {"testes": [{"tipo": "teste", "resultado": "sucesso", "pericia": pericia, "usado": natural,
                        "contraOChefe": True}], "inimigoCaiu": False}


def _concluir(world, patch, texto="entrego a caixa a Maíra", progresso=None):
    clean, updates = validate_narrator_patch(world, patch, texto, progresso=progresso)
    new = apply_patch(world, clean)
    for key in ("progressoConclusao", "inimigos", "recompensaElegivel", "marcosConclusao", "marcosConclusaoRequeridos", "roteiroId"):
        if key in world:
            new[key] = world[key]
    apply_engine_updates(new, updates)
    return new, updates


def test_inimigo_caido_nao_fecha_sozinho_o_marco_narrativo_e_a_acao_no_marco_fecha():
    """Fase 2, item 15 (era test_conclusao_sem_campo_marcos_fecha_quando_o_inimigo_caiu): vencer o Guardião não
    descobre, de brinde, a causa do farol. A missão segue até o jogador ir atrás da causa; aí ela fecha."""
    world = initial_world(_hero(), farol_sem_atores())
    world["inimigos"][0]["vida"] = 0
    world["progressoConclusao"]["guardiaoDerrotado"] = True  # o motor marcou na luta
    done, updates = _concluir(world, {"objetivoStatus": "concluida", "beat": "Rizzo entregou a caixa a Maíra"},
                              progresso=CAIU_NO_TURNO)
    assert done["objetivoStatus"] == "ativa"
    assert not done["progressoConclusao"]["causaDescoberta"]
    done, updates = _concluir(done, {"objetivoStatus": "concluida", "beat": "Rizzo entregou a caixa a Maíra"},
                              texto="Descubro a causa do farol apagado e entrego a caixa a Maíra",
                              progresso=_teste_vencido("investigacao"))
    assert done["objetivoStatus"] == "concluida"
    assert done["recompensaElegivel"] is True
    assert done["progressoConclusao"]["causaDescoberta"] is True
    assert "Maíra" in done["progressoConclusao"]["escolhaFinal"]


def test_conclusao_recusada_com_o_inimigo_final_de_pe_e_fora_de_combate():
    world = initial_world(_hero(), STARTER)
    done, updates = _concluir(world, {"objetivoStatus": "concluida", "marcos": {"guardiaoDerrotado": True}})
    assert done["objetivoStatus"] == "ativa"
    assert updates["encerramentoRecusado"] == "concluida"
    assert done["inimigos"][0]["vida"] == done["inimigos"][0]["vidaMax"]


def test_rendicao_em_combate_conta_como_inimigo_vencido():
    world = initial_world(_hero(), STARTER)
    world["inimigos"][0]["ativo"] = True
    done, _updates = _concluir(world, {"marcos": {"guardiaoDerrotado": True}}, "mando o guardião se render",
                               progresso=_teste_vencido("intimidacao"))
    assert done["progressoConclusao"]["guardiaoDerrotado"] is True
    assert done["inimigos"][0]["vida"] == 0 and done["inimigos"][0]["rendido"] is True


def test_missao_antiga_sem_marcos_novos_ainda_conclui():
    world = initial_world(_hero(), farol_sem_atores())
    world.pop("marcosConclusao")
    world["marcosConclusaoRequeridos"] = ["causa_descoberta", "guardiao_derrotado", "escolha_final", "caixa_fechada"]
    world["progressoConclusao"] = {"causaDescoberta": False, "guardiaoDerrotado": True, "escolhaFinal": "", "caixaAberta": False}
    assert [item["id"] for item in mission_markers(world)] == ["causaDescoberta", "guardiaoDerrotado", "escolhaFinal"]
    done, _updates = _concluir(world, {"objetivoStatus": "concluida", "beat": "Rizzo escondeu a caixa"},
                               texto="Descubro a causa do farol e escondo a caixa",  # Fase 2, item 15: a ação cita a causa
                               progresso=_teste_vencido("investigacao"))
    assert done["objetivoStatus"] == "concluida" and markers_satisfied(done)


def test_motor_marca_inimigo_final_vencido_em_qualquer_missao():
    hero = _hero()
    world = initial_world(hero, SAL)
    world["inimigos"][0].update({"ativo": True, "vida": 1, "ca": 1})
    intent = {"intencao": "atacar", "tipo": "ataque", "atributo": "forca", "pericia": "", "dificuldade": "medio",
              "vantagem": "nenhuma", "condicao": "", "falha": "nenhum", "alvo": "", "circulo": 1, "via": "",
              "cobertura": "", "zona": "", "alcance": "", "cura": False, "usar_inspiracao": False, "forcado": False}
    for n in range(30):
        res = resolve_action(character=hero, world=json.loads(json.dumps(world)), action="ataco o contrabandista",
                             intent=intent, seed=f"s{n}", mode="missao", profile="normal", abertura=False, now=0)
        if res["mundo"]["inimigos"][0]["vida"] == 0:
            break
    assert res["mundo"]["progressoConclusao"]["suspeitoVencido"] is True


def test_ataque_com_alvo_acorda_o_unico_inimigo_mas_nao_um_npc():
    hero = _hero()
    world = initial_world(hero, SAL)
    world["pistas"] = ["sal derramado no cais"]  # Fase 2, item 16: o chefe vem depois de alguma exploração
    world["npcs"] = [{"nome": "Tico", "presente": True}]
    base = {"intencao": "atacar", "tipo": "ataque", "atributo": "forca", "pericia": "", "dificuldade": "medio",
            "vantagem": "nenhuma", "condicao": "", "falha": "nenhum", "circulo": 1, "via": "", "cobertura": "",
            "zona": "", "alcance": "", "cura": False, "usar_inspiracao": False, "forcado": False}
    npc = resolve_action(character=hero, world=json.loads(json.dumps(world)), action="ataco o Tico",
                         intent={**base, "alvo": "Tico"}, seed="a", mode="missao", profile="normal", abertura=False, now=0)
    assert npc["mundo"]["inimigos"][0]["ativo"] is False and npc["rolagem"] is None
    # Cartão 345: da Entrada do mercado, o golpe descrito não puxa o chefe dos Becos dos fundos (nem diz o nome dele).
    longe = resolve_action(character=hero, world=json.loads(json.dumps(world)), action="ataco a figura encapuzada",
                           intent={**base, "alvo": "figura encapuzada"}, seed="b", mode="missao", profile="normal", abertura=False, now=0)
    assert longe["mundo"]["inimigos"][0]["ativo"] is False and longe["rolagem"] is None
    world["local"] = "Becos dos fundos"  # no lugar dele, o golpe descrito acorda o único inimigo, como antes
    fight = resolve_action(character=hero, world=json.loads(json.dumps(world)), action="ataco a figura encapuzada",
                           intent={**base, "alvo": "figura encapuzada"}, seed="b", mode="missao", profile="normal", abertura=False, now=0)
    assert fight["mundo"]["inimigos"][0]["ativo"] is True


# ---------- Segunda missão ----------

def test_segunda_missao_no_catalogo_com_marcos_proprios():
    # As duas missões curtas de sempre; o resto do catálogo são os contratos da Guilda (Fase 2b).
    assert {k for k, v in CATALOG.items() if not v.contrato} == {"farol-de-vespera", "livro-do-sal", "cripta-de-khorval", *MISSOES_C6_IDS}
    world = initial_world(_hero(), SAL)
    assert world["roteiroId"] == "livro-do-sal"
    assert [item["id"] for item in world["marcosConclusao"]] == ["ladraoIdentificado", "suspeitoVencido", "destinoDoLivro"]
    # Identidade oculta: o jogador vê a aparência; o nome real fica no segredo da missão.
    assert world["inimigos"][0]["nome"] == "Homem de capa encerada" and world["inimigos"][0]["ativo"] is False
    assert world["segredos"]["atores"][0]["nomeReal"] == "Contrabandista de Sal"
    script = format_script(SAL)
    assert "ladraoIdentificado" in script and "destinoDoLivro" in script and "abra a caixa" not in script
    assert "Ladrão identificado" in format_world(world)


@pytest.mark.asyncio
async def test_segunda_missao_pela_api(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        missoes = (await client.get("/api/missoes")).json()["missoes"]
        assert [item["id"] for item in missoes][:2] == ["farol-de-vespera", "livro-do-sal"]  # depois, os contratos
        token = (await client.post("/api/cadastro", json={"usuario": "rizzo", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        sheet = {"nome": "Rizzo", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        character = (await client.post("/api/personagens", headers=headers, json=sheet)).json()
        saga = await client.post("/api/sagas", headers=headers, json={"personagemId": character["id"], "roteiroId": "livro-do-sal"})
        assert saga.status_code == 200
        assert saga.json()["titulo"] == "O livro-caixa do Mercado de Sal"
        opening = await client.post(f"/api/sagas/{saga.json()['id']}/turnos", headers=headers, json={"abertura": True})
        assert opening.status_code == 200
    app.state.store.close()


def test_missao_do_rizzo_guardiao_ferido_e_inativo_conclui_no_desfecho():
    """Estado real em produção: luta nas regras antigas deixou o Guardião com 1 PV e 'inativo'."""
    world = initial_world(_hero(), STARTER)
    world.pop("marcosConclusao")
    world["marcosConclusaoRequeridos"] = ["causa_descoberta", "guardiao_derrotado", "escolha_final", "caixa_fechada"]
    world["progressoConclusao"] = {"causaDescoberta": True, "guardiaoDerrotado": False, "escolhaFinal": "", "caixaAberta": False}
    world["inimigos"][0].update({"vida": 1, "ativo": False})
    # Ferido = esteve em combate: a IA o vê na luta, e o ataque dele ainda conta.
    assert "em combate" in format_world(world)
    # Regra nova: render o Guardião ferido pede um teste vencido contra ele no turno.
    done, updates = _concluir(world, {"objetivoStatus": "concluida", "beat": "Rizzo entregou a caixa a Maíra"},
                              "intimido o guardião a se render", progresso=_teste_vencido("intimidacao"))
    assert done["progressoConclusao"]["guardiaoDerrotado"] is True
    assert done["inimigos"][0]["vida"] == 0
    # Fase 2, item 10: render o Guardião não decide o destino da caixa; a missão fecha quando o jogador escolhe.
    assert done["objetivoStatus"] != "concluida"
    done, _updates = _concluir(done, {"objetivoStatus": "concluida"}, "entrego a caixa a Maíra")
    assert done["objetivoStatus"] == "concluida"
    assert done["recompensaElegivel"] is True


def test_inimigo_intacto_e_inativo_continua_barrando_o_fim():
    world = initial_world(_hero(), STARTER)
    world["progressoConclusao"]["causaDescoberta"] = True
    done, _updates = _concluir(world, {"objetivoStatus": "concluida"})
    assert done["objetivoStatus"] == "ativa"


# ---------- Superar o inimigo sem luta (5e) ----------

def test_guardiao_superado_sem_luta_ao_mostrar_a_caixa():
    world = initial_world(_hero(), farol_sem_atores())
    done, updates = _concluir(world, {"marcos": {"guardiaoDerrotado": True}}, "mostro a caixa ao guardião e peço passagem",
                              progresso=_teste_vencido("persuasao"))
    assert done["progressoConclusao"]["guardiaoDerrotado"] is True
    guardiao = done["inimigos"][0]
    assert guardiao["superado"] is True and guardiao["vida"] == guardiao["vidaMax"]  # vivo, só não bloqueia
    assert "superado sem luta" in format_world(done)


def test_guardiao_superado_nao_luta_mais():
    hero = _hero()
    world = initial_world(hero, STARTER)
    world["inimigos"][0].update({"superado": True, "ativo": False})
    intent = {"intencao": "atacar", "tipo": "ataque", "atributo": "forca", "pericia": "", "dificuldade": "medio",
              "vantagem": "nenhuma", "condicao": "", "falha": "nenhum", "alvo": "", "circulo": 1, "via": "",
              "cobertura": "", "zona": "longe", "alcance": "", "cura": False, "usar_inspiracao": False, "forcado": False}
    res = resolve_action(character=hero, world=world, action="corro para longe", intent=intent, seed="x",
                         mode="missao", profile="normal", abertura=False, now=0)
    assert not any("oportunidade" in line for line in res["linhas"])


def test_ia_nao_supera_o_guardiao_sozinha():
    world = initial_world(_hero(), STARTER)
    done, _updates = _concluir(world, {"marcos": {"guardiaoDerrotado": True}}, "examino a caixa")
    assert done["progressoConclusao"]["guardiaoDerrotado"] is False


def test_desfecho_pacifico_conclui_no_mesmo_turno():
    world = initial_world(_hero(), STARTER)
    world["progressoConclusao"]["causaDescoberta"] = True
    done, _updates = _concluir(
        world, {"objetivoStatus": "concluida", "beat": "O Guardião reconheceu o símbolo e Rizzo entregou a caixa"},
        "mostro o símbolo da caixa ao guardião e sigo para entregá-la", progresso=_teste_vencido("persuasao"),
    )
    assert done["objetivoStatus"] == "concluida" and done["recompensaElegivel"] is True
    assert done["inimigos"][0]["superado"] is True


def test_sucesso_sem_20_natural_nao_supera_o_chefe():
    """Pedido do Erick (15/12): convencer o chefe só com o 20 natural. Passar na CD com 19 não basta."""
    world = initial_world(_hero(), STARTER)
    done, _updates = _concluir(world, {"marcos": {"guardiaoDerrotado": True}}, "mostro a caixa ao guardião e peço passagem",
                               progresso=_teste_vencido("persuasao", natural=19))
    assert done["progressoConclusao"]["guardiaoDerrotado"] is False
    assert not done["inimigos"][0].get("superado")


def test_passar_escondido_nao_supera_o_chefe():
    """O chefe sempre aparece: furtividade não é cara a cara."""
    world = initial_world(_hero(), STARTER)
    done, _updates = _concluir(world, {"marcos": {"guardiaoDerrotado": True}}, "passo escondido pelo guardião",
                               progresso=_teste_vencido("furtividade"))
    assert done["progressoConclusao"]["guardiaoDerrotado"] is False


def test_contrabandista_convencido_conta_como_superado():
    world = initial_world(_hero(), SAL)
    done, _updates = _concluir(world, {"marcos": {"suspeitoVencido": True}}, "ofereço metade do livro se ele sumir do porto",
                               progresso=_teste_vencido("persuasao"))
    assert done["progressoConclusao"]["suspeitoVencido"] is True
