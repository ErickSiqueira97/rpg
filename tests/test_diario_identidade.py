"""Diário fiel e identidade única do ator (playtest de produção do Farol, 21/12, achados 2 e 3).

2. A linha do tempo dizia "Elói Varela permite que você suba ao topo do farol junto"; na partida houve combate e ele caiu.
3. Depois de revelado, o motor ainda entregava "Guardião" e "Elói Varela" como duas pessoas.

Os mesmos comportamentos valem para O livro-caixa do Mercado de Sal (outro ator secreto com inimigo ligado) e para os
atores das sagas. Sem rede e sem IA: motor puro, e um ponta a ponta do Farol com narrador roteirizado."""

import json

import httpx
import pytest

from app import diario_guilda
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine import identidade, npcs
from app.engine.objetos import npcs_presentes
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.mapas import mapa_da_missao
from app.missions import CATALOG, SAL, STARTER, mission_by_id
from app.db import Store
from app.story import Character, apply_engine_updates, apply_patch, format_world, initial_world, validate_narrator_patch
from tests.test_fase0_missao_farol import NarradorRoteirizado, dados_no_maximo  # noqa: F401

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
MENTIRA = "Elói Varela permite que você suba ao topo do farol junto."
# (roteiro, lugar, codinome curto que o narrador usa, nome depois da revelação, marco da identidade, marco do inimigo)
FAROL = pytest.param(STARTER, "Topo do farol", "Guardião", "Elói Varela", "causaDescoberta", "guardiaoDerrotado", id="farol")
LIVRO = pytest.param(SAL, "armazém alagado do cais", "Homem de capa encerada", "Contrabandista de Sal", "ladraoIdentificado",
                     "suspeitoVencido", id="livro-do-sal")
MISSOES = [FAROL, LIVRO]


def _heroi():
    return Character("c", "u", "Playtest Farol", "Porto", "cacador", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _mundo(roteiro, lugar=""):
    world = initial_world(_heroi(), roteiro)
    world["local"] = lugar or world.get("local")
    return world


def _identificar(world):
    """As pistas do ator, uma a uma, pelo motor."""
    ator = npcs.atores(world)[0]
    linhas = []
    for pista in ator["pistas"]:
        if not ator.get("revelado"):
            npcs._liberar_pista(world, ator, pista["id"], linhas)
    assert ator["revelado"]
    return ator


def _derrubar(world):
    """Ataca o chefe até ele cair, pelo motor."""
    ataque = parse_intent(json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque"}}))
    chefe = next(e for e in world["inimigos"] if e.get("final"))
    chefe.update({"vida": 1, "ativo": True, "ca": 1})
    for n in range(60):
        res = resolve_action(character=_heroi(), world=json.loads(json.dumps(world)), action="Ataco com tudo.",
                             intent=ataque, seed=f"s{n}", mode="missao", profile="normal", abertura=False, now=0)
        novo = res["mundo"]
        if int(next(e for e in novo["inimigos"] if e.get("final"))["vida"]) <= 0 and int(novo["vida"]) > 0:
            return novo
    pytest.fail("o chefe não caiu")


def _narrar(world, patch, texto="Olho em volta.", progresso=None):
    limpo, updates = validate_narrator_patch(world, patch, texto, progresso=progresso or {"testes": [], "inimigoCaiu": False})
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    return novo


def _textos(world, tipo):
    return [e["texto"] for e in diario_guilda.entradas_do_mundo(world) if e["tipo"] == tipo]


@pytest.fixture
def store(tmp_path):
    return Store(str(tmp_path / "rpg.sqlite"))


# --------------------------------------------------------------- defeito 1: o caminho real no Diário


@pytest.mark.parametrize("roteiro,lugar,codinome,nome,identidade,derrota", MISSOES)
def test_identificar_e_vencer_em_combate_registra_pistas_e_combate(roteiro, lugar, codinome, nome, identidade, derrota):
    world = _mundo(roteiro, lugar)
    _identificar(world)
    world = _derrubar(world)
    rotulos = {m[0]: m[1] for m in roteiro.markers}
    marcos = _textos(world, "marco")
    pista = next(t for t in marcos if t.startswith(rotulos[identidade]))
    luta = next(t for t in marcos if t.startswith(rotulos[derrota]))
    assert "pelas pistas" in pista and nome in pista
    assert "em combate" in luta and nome in luta and "caiu" in luta
    assert not any(p in " ".join(marcos) for p in ("conversa", "sem luta", "permit"))


@pytest.mark.parametrize("roteiro,lugar,codinome,nome,identidade,derrota", MISSOES)
@pytest.mark.parametrize("estado,caminho", [
    ({"superado": True, "convencido": True, "ativo": False}, "na conversa"),
    ({"superado": True, "negociado": True, "ativo": False}, "negociação"),
    ({"superado": True, "ativo": False}, "sem luta"),
    ({"vida": 0, "rendido": True, "ativo": False}, "se rendeu"),
])
def test_quem_passou_sem_luta_nao_vira_combate(roteiro, lugar, codinome, nome, identidade, derrota, estado, caminho):
    world = _mundo(roteiro, lugar)
    next(e for e in world["inimigos"] if e.get("final")).update(estado)
    world["progressoConclusao"][derrota] = True
    npcs.sincronizar(world)
    texto = next(t for t in _textos(world, "marco") if t.startswith(dict((m[0], m[1]) for m in roteiro.markers)[derrota]))
    assert caminho in texto and nome in texto
    assert "em combate" not in texto and "caiu" not in texto


def test_marco_de_teste_vencido_diz_qual_teste():
    world = _mundo(CATALOG["travessia-fruto-que-nao-apodrece"])
    marco = next(m for m in CATALOG["travessia-fruto-que-nao-apodrece"].markers if m[2] == "narrativo"
                 and not npcs.marco_bloqueado(world, m[0]))
    world["progressoConclusao"][marco[0]] = True
    world["marcosOrdem"] = [{"id": marco[0], "turno": 3, "estado": "cumprido", "como": "teste de Investigação"}]
    assert any(t == f"{marco[1]} (cumprido: teste de Investigação)" for t in _textos(world, "marco"))


def test_o_motor_guarda_o_teste_que_creditou_o_marco():
    from app.story import _creditar_marcos

    world = _mundo(STARTER)
    _creditar_marcos(world, {"marcos": {"causaDescoberta": True}, "comoMarcos": {"causaDescoberta": "teste de Investigação"}})
    assert world["marcosOrdem"][0]["como"] == "teste de Investigação"


@pytest.mark.parametrize("roteiro,lugar,codinome,nome,identidade,derrota", MISSOES)
def test_pista_e_resumo_nao_guardam_passagem_que_o_motor_nao_deu(roteiro, lugar, codinome, nome, identidade, derrota):
    world = _mundo(roteiro, lugar)
    _identificar(world)
    world = _derrubar(world)
    mentira = f"{nome} permite que você siga adiante."
    novo = _narrar(world, {"pistas": [mentira, "Há óleo fresco na escada."]})
    assert mentira not in novo["pistas"] and "Há óleo fresco na escada." in novo["pistas"]
    assert "permite" not in diario_guilda.linha_do_resumo(mentira, world, novo)
    assert "em combate" in diario_guilda.linha_do_resumo(mentira, _mundo(roteiro, lugar), novo)  # vale o fato do turno
    # Com o chefe convencido de verdade, a mesma frase é fato.
    chefe = next(e for e in novo["inimigos"] if e.get("final"))
    chefe.update({"vida": 5, "superado": True, "convencido": True})
    assert mentira in _narrar(novo, {"pistas": [mentira]})["pistas"]
    assert diario_guilda.linha_do_resumo(mentira, world, novo) == mentira


@pytest.mark.parametrize("frase", [
    MENTIRA, "Elói deixa você subir.", "O Guardião abre caminho até a lâmpada.", "Varela, cansado, se rende."])
def test_as_formas_da_mentira_do_playtest_nao_passam(frase):
    world = _mundo(STARTER, "Topo do farol")
    _identificar(world)
    world = _derrubar(world)
    assert "em combate: Elói Varela caiu" in diario_guilda.linha_do_resumo(frase, _mundo(STARTER), world)


def test_frase_que_nao_afirma_passagem_continua_valendo():
    world = _mundo(STARTER)
    _identificar(world)
    for frase in ("Elói Varela não permite que ninguém suba.", "O vento permite ouvir o mar.", "Elói Varela acende a lâmpada."):
        assert diario_guilda.linha_do_resumo(frase, world, world) == frase


def test_a_decisao_registrada_e_a_do_jogador():
    world = _mundo(STARTER)
    world["progressoConclusao"].update({"causaDescoberta": True, "guardiaoDerrotado": True})
    next(e for e in world["inimigos"] if e.get("final"))["vida"] = 0
    novo = _narrar(world, {"marcos": {"escolhaFinal": "Entregou a caixa a Elói"}, "beat": "Entregou a caixa a Elói"},
                   "Escondo a caixa debaixo das tábuas.")
    assert _textos(novo, "decisao") == ["Destino da caixa decidido: Escondo a caixa debaixo das tábuas."]


def test_nenhum_roteiro_declara_o_caminho_no_rotulo_do_chefe():
    """O texto do conteúdo fica neutro: quem diz se foi luta ou conversa é o motor."""
    from app.rotina import ROTINAS
    from app.sagas import ATOS

    for roteiro in {**CATALOG, **ROTINAS, **ATOS}.values():
        for _chave, rotulo, tipo in roteiro.markers:
            if tipo == "inimigo":
                assert not any(p in rotulo.lower() for p in ("convencid", "derrotad", "mort", "rendid", "permit")), rotulo


# --------------------------------------------------------------- defeito 2: uma pessoa só


@pytest.mark.parametrize("roteiro,lugar,codinome,nome,identidade,derrota", MISSOES)
def test_revelado_vira_uma_entrada_no_mundo_no_diario_no_painel_e_no_mapa(roteiro, lugar, codinome, nome, identidade, derrota):
    world = _mundo(roteiro, lugar)
    world["npcs"] = [{"nome": codinome, "papel": "vigia", "local": lugar}, {"nome": "Maíra", "local": lugar}]
    _identificar(world)
    world = _narrar(world, {"npcs": [{"nome": nome, "papel": "vigia"}, {"nome": codinome}, {"nome": "Maíra"}]})
    assert [n["nome"] for n in world["npcs"]] == [nome, "Maíra"]
    pessoas = [t for t in _textos(world, "npc") if nome in t or codinome in t]
    assert len(pessoas) == 1 and pessoas[0].startswith(nome) and "mesma pessoa que" in pessoas[0]
    presentes = [p for p in npcs_presentes(world) if p != "Maíra"]
    assert presentes == [nome]
    painel = [n["nome"] for n in npcs.mundo_publico(world)["npcs"]]
    assert sum(nome in p or codinome in p for p in painel) == 1
    no_mapa = [n["nome"] for no in mapa_da_missao(roteiro.id, world)["nos"] for n in no.get("npcs") or []]
    assert codinome not in no_mapa and no_mapa.count(nome) <= 1


@pytest.mark.parametrize("roteiro,lugar,codinome,nome,identidade,derrota", MISSOES)
def test_contexto_do_narrador_depois_da_queda_tem_uma_pessoa_e_ela_caiu(roteiro, lugar, codinome, nome, identidade, derrota):
    world = _mundo(roteiro, lugar)
    _identificar(world)
    world = _derrubar(world)
    texto = format_world(world)
    presentes = next(linha for linha in texto.splitlines() if linha.startswith("NPCs presentes na cena"))
    assert codinome not in presentes and nome not in presentes  # quem caiu não ouve nem fala
    bloco = [linha for linha in npcs.contexto_narrador(world) if nome in linha]
    assert len(bloco) == 1 and bloco[0].startswith(f"- {nome}")
    assert "mesma pessoa" in bloco[0] and "caiu em combate" in bloco[0] and "Comportamento:" not in bloco[0]
    assert not any(linha.startswith(f"- {codinome}") for linha in texto.splitlines())


@pytest.mark.parametrize("roteiro,lugar,codinome,nome,identidade,derrota", MISSOES)
def test_o_diario_gravado_troca_o_codinome_pela_pessoa(store, roteiro, lugar, codinome, nome, identidade, derrota):
    chaves = {"character_id": "h", "saga_id": "s"}
    world = _mundo(roteiro, lugar)
    world["npcs"] = [{"nome": codinome, "papel": "vigia"}]
    diario_guilda.sincronizar(store, **chaves, world=world, turno=2)
    antes = [e["texto"] for e in diario_guilda.ler(store, **chaves, world=world) if e["tipo"] == "npc"]
    assert antes == [f"{codinome} (vigia, indiferente)"] or antes == [f"{codinome} (vigia)"]
    _identificar(world)
    previa = [e["texto"] for e in diario_guilda.previa(store, **chaves, world=world, turno=5) if e["tipo"] == "npc"]
    diario_guilda.sincronizar(store, **chaves, world=world, turno=5)
    depois = [e["texto"] for e in diario_guilda.ler(store, **chaves, world=world) if e["tipo"] == "npc"]
    assert len(depois) == 1 and depois == previa and depois[0].startswith(nome)


@pytest.mark.parametrize("roteiro,lugar,codinome,nome,identidade,derrota", MISSOES)
def test_antes_da_revelacao_nada_vaza(roteiro, lugar, codinome, nome, identidade, derrota):
    world = _mundo(roteiro, lugar)
    world["npcs"] = [{"nome": codinome, "papel": "vigia"}]
    npcs.sincronizar(world)
    assert [n["nome"] for n in world["npcs"]] == [codinome]
    publico = json.dumps(npcs.mundo_publico(world), ensure_ascii=False)
    diario = json.dumps(diario_guilda.entradas_do_mundo(world), ensure_ascii=False)
    for texto in (publico, diario, " ".join(npcs_presentes(world)), diario_guilda.linha_do_resumo("A névoa sobe.", world, world)):
        assert nome not in texto
    assert "SEGREDO" in npcs.contexto_narrador(world)[0] and "mesma pessoa" not in npcs.contexto_narrador(world)[0]


def _atos_com_ator():
    from app.sagas import ATOS

    todos = {**CATALOG, **ATOS}
    return [pytest.param(r, id=r.id) for r in todos.values() if r.atores]


@pytest.mark.parametrize("roteiro", _atos_com_ator())
def test_todo_ator_secreto_do_jogo_vira_uma_pessoa_so(roteiro):
    world = _mundo(roteiro)
    ator = npcs.atores(world)[0]
    publico, real = str(ator["nomePublico"]), str(ator.get("nomeReal") or ator["nomePublico"])
    world["npcs"] = [{"nome": publico}]
    ator["emCena"] = True
    assert publico in npcs_presentes(world)
    npcs._revelar(world, ator, [], "pistas")
    npcs.sincronizar(world)
    world = _narrar(world, {"npcs": [{"nome": publico}, {"nome": real.split(",")[0]}]})
    dele = [n["nome"] for n in world["npcs"] if identidade.ator_pelo_nome(world, n["nome"])]
    assert len(dele) == 1, dele
    assert sum(identidade.ator_pelo_nome(world, n) is not None for n in npcs_presentes(world)) == 1
    assert sum(1 for t in _textos(world, "npc") if real in t or publico in t) == 1


def test_parente_ou_patrao_citado_no_nome_nao_e_a_mesma_pessoa():
    """"Agente de Dom Entrelinha" não é Dom Entrelinha; "Tácito de outra linha do tempo" não é o Tácito da Ordem."""
    for ato, outro in (("cicatriz-ato-4", "Dom Entrelinha"), ("cicatriz-ato-3", "Tácito Rubrica")):
        world = _mundo(mission_by_id(ato))
        npcs._revelar(world, npcs.atores(world)[0], [], "pistas")
        assert identidade.ator_pelo_nome(world, outro) is None


def test_descricao_nao_toma_o_lugar_do_nome():
    world = _mundo(mission_by_id("urdume-ato-5"))
    ator = npcs.atores(world)[0]
    npcs._revelar(world, ator, [], "pistas")
    assert identidade.nome_conhecido(ator) == "Capitão Rufino Ameia"
    assert _textos(world, "npc") == [
        "capitão pago em anos para fechar os portões (mesma pessoa que Capitão Rufino Ameia)"]


def test_o_que_a_pessoa_viu_com_o_codinome_segue_com_ela():
    from app import memory

    world = _mundo(STARTER, "Topo do farol")
    codinome = npcs.atores(world)[0]["nomePublico"]
    guardado = {codinome: [{"conteudo": "Playtest Farol acendeu a lanterna.", "turno": 2}]}

    class Banco:
        def npc_knowledge(self, _saga, nome):
            return list(guardado.get(nome, []))

    assert memory._saber_da_pessoa(Banco(), "s", world, "Elói Varela") == []  # antes da revelação, nada liga os dois
    _identificar(world)
    saber = memory._saber_da_pessoa(Banco(), "s", world, "Elói Varela")
    assert [i["conteudo"] for i in saber] == ["Playtest Farol acendeu a lanterna."]


# --------------------------------------------------------------- ponta a ponta pela API


@pytest.mark.asyncio
async def test_farol_pela_api_o_diario_conta_o_combate(tmp_path, dados_no_maximo, monkeypatch):  # noqa: F811
    """O playtest: Elói identificado, luta, e o narrador escreve que ele deixou subir."""
    from tests import test_fase0_missao_farol as fase0

    ataque = {"tipo": "ataque", "atributo": "forca", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma"}
    monkeypatch.setattr(fase0, "ROTEIRO", {
        "ataco": fase0._passo(ataque, {"beat": MENTIRA, "pistas": [MENTIRA], "npcs": [{"nome": "Guardião"}, {"nome": "Elói Varela"}]}),
        "": fase0._passo(estado={"local": "Topo do farol", "npcs": [{"nome": "Guardião"}]}),
    })
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "caju_play", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Playtest Farol", "origem": "Porto", "arquetipo": "Errante", "conceito": "jovem espadachim",
                 "atributos": {n: 6 for n in ATTRS}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": STARTER.id})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        await client.post(url, headers=h, json={"abertura": True})
        store = app.state.store
        linha = store._db.execute("SELECT world_json FROM sagas WHERE id = ?", (saga["id"],)).fetchone()
        world = json.loads(linha["world_json"])
        world["local"] = "Topo do farol"
        _identificar(world)
        store._db.execute("UPDATE sagas SET world_json = ? WHERE id = ?", (json.dumps(world, ensure_ascii=False), saga["id"]))
        store._db.commit()
        for _ in range(8):
            r = (await client.post(url, headers=h, json={"texto": "Ataco o Guardião com a espada."})).json()
            if r["mundo"]["progressoConclusao"]["guardiaoDerrotado"]:
                break
        diario = r["mundo"]["diarioGuilda"]
        tudo = json.dumps([diario, r["mundo"]["pistas"], r["resumo"]], ensure_ascii=False)
        assert "permite" not in tudo
        assert any(e["tipo"] == "marco" and "em combate: Elói Varela" in e["texto"] for e in diario)
        assert sum("Elói Varela" in e["texto"] or "Guardião" in e["texto"] for e in diario if e["tipo"] == "npc") == 1
    app.state.store.close()
