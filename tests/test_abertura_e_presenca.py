"""Abertura da cena gravada uma única vez e NPCs presentes como fonte única da verdade.

A) A abertura é gerada e gravada uma vez por cena: repetir o pedido (refresh, reconexão, outra
   aba, uma corrida entre duas requisições) não regera nem regrava, e um turno seguinte não
   reconta a abertura.
B) O motor (diálogo sem alcance), o narrador (bloco do mundo) e a interface usam a mesma lista
   de NPCs presentes; o aviso de ausência não leva emoji.
"""

import json

import httpx
import pytest

from app.config import Settings
from app.db import AberturaJaGravada
from app.engine.npcs import mundo_publico
from app.engine.objetos import alcance_dialogo, npcs_presentes
from app.factory import create_app
from app import memory as memoria
from app.story import REGRA_PRESENTES, format_world, repete_abertura

SHEET = {
    "nome": "Lia", "origem": "Porto de Véspera", "arquetipo": "Errante", "conceito": "procura o farol",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


@pytest.fixture
async def jogo(tmp_path):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                        trial_turns_per_day=20, free_turns_per_day=20)
    app = create_app(settings)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        character = (await client.post("/api/personagens", headers=headers, json=SHEET)).json()
        saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": character["id"]})).json()
        yield client, headers, saga["id"], app
    app.state.store.close()


def _narracoes(app, user_id, saga_id):
    return [m for m in app.state.store.saga_memory(user_id, saga_id)["mensagens"] if m["role"] == "narrator"]


# --------------------------------------------------------------------------- A) abertura única


@pytest.mark.asyncio
async def test_abertura_repetida_nao_regera_nem_regrava(jogo):
    client, headers, saga_id, app = jogo
    primeira = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
    assert primeira.status_code == 200
    chamadas = len(app.state.gateway.calls)

    # Refresh / reconexão / segunda aba pedindo a abertura de novo, duas vezes.
    for _ in range(2):
        de_novo = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
        assert de_novo.status_code == 400 and de_novo.json()["codigo"] == "ja_comecou"

    assert len(app.state.gateway.calls) == chamadas  # nenhuma geração nova
    saga = (await client.get(f"/api/sagas/{saga_id}", headers=headers)).json()
    assert [m["papel"] for m in saga["mensagens"]] == ["narrator"]  # gravada uma vez


@pytest.mark.asyncio
async def test_corrida_de_duas_aberturas_grava_so_a_primeira(jogo, monkeypatch):
    """A segunda requisição leu a saga ainda vazia (corrida): no fim ela não grava nem devolve a cena."""
    client, headers, saga_id, app = jogo
    store = app.state.store
    user_id = store._db.execute("SELECT user_id FROM sagas WHERE id = ?", (saga_id,)).fetchone()[0]

    primeira = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
    assert primeira.status_code == 200
    texto_gravado = _narracoes(app, user_id, saga_id)[0]["content"]
    # Válvula 2 (parte 4): a abertura não gasta, então não há linha em daily_turns para ler o dia; ele vem do relógio.
    from app.plans import day_key
    dia = day_key(app.state.narrator.now(), app.state.settings.day_offset_hours)
    usados_antes = store.daily_turns(user_id, dia)
    assert usados_antes == 0

    original = store.saga_memory

    def memoria_lida_antes_da_gravacao(uid, sid):
        memoria = original(uid, sid)
        memoria["mensagens"] = []
        return memoria

    monkeypatch.setattr(store, "saga_memory", memoria_lida_antes_da_gravacao)
    segunda = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
    monkeypatch.setattr(store, "saga_memory", original)

    assert segunda.status_code == 400 and segunda.json()["codigo"] == "ja_comecou"
    assert "narrativa" not in segunda.json()
    narracoes = _narracoes(app, user_id, saga_id)
    assert len(narracoes) == 1 and narracoes[0]["content"] == texto_gravado
    assert store.daily_turns(user_id, dia) == usados_antes  # a tentativa duplicada volta para a cota


@pytest.mark.asyncio
async def test_save_turn_recusa_segunda_abertura_atomicamente(jogo):
    client, headers, saga_id, app = jogo
    store = app.state.store
    user_id = store._db.execute("SELECT user_id FROM sagas WHERE id = ?", (saga_id,)).fetchone()[0]
    mundo = store.saga_memory(user_id, saga_id)["mundo"]
    base = dict(user_id=user_id, saga_id=saga_id, player_text=None, world=mundo, summary="", title="t",
                route="free", model="m", estimated_prompt_tokens=1, estimated_completion_tokens=1,
                provider_prompt_tokens=None, provider_completion_tokens=None, now=1, abertura=True)
    store.save_turn(narrative="Abertura A", **base)
    with pytest.raises(AberturaJaGravada):
        store.save_turn(narrative="Abertura A, com pequenas variações", **base)
    assert [m["content"] for m in store.saga_memory(user_id, saga_id)["mensagens"]] == ["Abertura A"]


def test_turno_que_reconta_a_abertura_e_detectado():
    abertura = ("Na sede da Ordem do Limiar, em Porto de Véspera, a mestra Severina Prumo ergue os olhos do mapa. "
                "O sal da maré entra pelas janelas altas e um sino distante marca a hora. Ela pede notícias da "
                "Expedição Clepsidra, desaparecida nas Salinas do Relento há nove dias.")
    variacao = ("Na sede da Ordem do Limiar, em Porto de Véspera, a mestra Severina Prumo levanta os olhos do mapa. "
                "O sal da maré entra pelas janelas altas e um sino ao longe marca a hora. Ela pede notícias da "
                "Expedição Clepsidra, sumida nas Salinas do Relento há nove dias.")
    continuacao = ("Severina fecha o mapa com um estalo seco e empurra para você um envelope lacrado. — Leve isto ao "
                   "guarda da boca do poço — diz, sem desviar os olhos. — E traga números, não histórias.")
    assert repete_abertura(variacao, abertura)
    assert not repete_abertura(continuacao, abertura)
    assert not repete_abertura("Curta.", abertura)


@pytest.mark.asyncio
async def test_mesa_em_grupo_abre_cada_ato_uma_vez(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    sheet = {**SHEET, "origem": "Porto"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        jogadores = {}
        for nome in ("rizzo", "sasa"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**sheet, "nome": nome.title()})).json()
            jogadores[nome] = (h, ficha["id"])
        criada = await client.post("/api/grupos", headers=jogadores["rizzo"][0], json={
            "historiaId": "grupo-corvo-marinho", "personagemId": jogadores["rizzo"][1], "convidados": ["sasa"]})
        gid = criada.json()["id"]
        # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
        await client.post(f"/api/grupos/{gid}/aceitar", headers=jogadores["rizzo"][0], json={"personagemId": jogadores["rizzo"][1]})
        await client.post(f"/api/grupos/{gid}/aceitar", headers=jogadores["sasa"][0], json={"personagemId": jogadores["sasa"][1]})
        iniciada = await client.post(f"/api/grupos/{gid}/iniciar", headers=jogadores["rizzo"][0])
        assert iniciada.status_code == 200, iniciada.text

        # Chamar a abertura de novo (reconexão, corrida) não gera outro texto.
        chamadas = len(app.state.gateway.calls)
        await app.state.grupos._narrar(gid, abertura=True)
        await app.state.grupos._narrar(gid, abertura=True)
        assert len(app.state.gateway.calls) == chamadas

        mesa = (await client.get(f"/api/grupos/{gid}", headers=jogadores["sasa"][0])).json()
        assert [m["papel"] for m in mesa["mensagens"]].count("narrador") == 1
    app.state.store.close()


# --------------------------------------------------------------------------- B) NPCs presentes


def _mundo_severina(local_severina: str) -> dict:
    return {
        "lugar": "Porto de Véspera e as Salinas do Relento",
        "local": "sede da Ordem do Limiar",
        "npcs": [{"nome": "Severina Prumo", "papel": "mestra da Ordem do Limiar", "local": local_severina, "presente": True}],
    }


def test_npc_presente_na_cena_nao_recebe_aviso_de_ausencia():
    world = _mundo_severina("sede da Ordem do Limiar")
    assert npcs_presentes(world) == ["Severina Prumo"]
    assert alcance_dialogo(world, "Falo com Severina Prumo sobre a expedição") == []


def test_ausente_so_quem_nao_esta_na_lista_e_sem_emoji():
    world = _mundo_severina("Porto de Véspera")
    assert npcs_presentes(world) == []
    linhas = alcance_dialogo(world, "Falo com Severina Prumo")
    assert linhas == ["Severina Prumo não está aqui para ouvir você (ficou em Porto de Véspera)."]
    assert not any("🗣" in linha for linha in linhas)


def test_npc_com_segredo_em_cena_conta_como_presente():
    """Severina como NPC com segredo, em cena pela sede: a lista diz presente, e o motor não a declara ausente."""
    world = _mundo_severina("Porto de Véspera")
    world["segredos"] = {"atores": [{"id": "severina_segredo", "nomePublico": "Severina Prumo", "locais": ["sede"]}]}
    assert npcs_presentes(world) == ["Severina Prumo"]
    assert alcance_dialogo(world, "Falo com Severina Prumo") == []
    assert "emCena" not in world["segredos"]["atores"][0]  # a consulta não muda o mundo


def test_narrador_recebe_a_lista_de_presentes_e_a_regra():
    world = _mundo_severina("sede da Ordem do Limiar")
    world["npcs"].append({"nome": "Guarda Bento", "local": "cais leste", "presente": True})
    texto = format_world(world)
    assert "NPCs presentes na cena (lista do motor, vale sobre qualquer lembrança): Severina Prumo" in texto
    assert "só diga que um NPC está ausente se ele não estiver na lista de presentes" in REGRA_PRESENTES
    assert REGRA_PRESENTES in texto
    # O rótulo de cada NPC sai da mesma lista (Bento tinha presente=True salvo, mas está em outro local).
    assert "Severina Prumo (mestra da Ordem do Limiar, indiferente, presente)" in texto
    assert "Guarda Bento (sem papel, indiferente, fora de cena)" in texto


def test_motor_narrador_memoria_e_interface_concordam():
    world = _mundo_severina("sede da Ordem do Limiar")
    world["npcs"].append({"nome": "Guarda Bento", "local": "cais leste", "presente": True})
    presentes = npcs_presentes(world)
    assert memoria.testemunhas(json.loads(json.dumps(world))) == presentes
    publico = mundo_publico(world)
    assert [n["nome"] for n in publico["npcs"] if n["presente"]] == presentes
    memoria.sincronizar_presenca(world, "sede da Ordem do Limiar", {}, "Olho em volta")
    assert [n["nome"] for n in world["npcs"] if n["presente"]] == presentes


def test_aviso_sem_emoji_ainda_entra_na_memoria_como_dialogo_sem_alcance():
    world = _mundo_severina("Porto de Véspera")
    linha = alcance_dialogo(world, "Falo com Severina Prumo")[0]
    registro = memoria.extrair(antes=world, depois=world, resolved={"linhas": [linha]}, player_text="Falo com Severina Prumo",
                       beat="", patch={}, narracao_valida=True, turno=3, personagem="Lia")
    tipos = [e.get("tipo") for e in registro.get("eventos") or []]
    assert "dialogo_sem_alcance" in tipos
