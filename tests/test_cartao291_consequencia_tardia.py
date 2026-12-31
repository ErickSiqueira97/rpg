"""Cartão 291: a consequência tardia nomeada. O efeito que chegou agora diz qual escolha antiga o causou, e a
nomeação vem do dado do ECHO (origem_escolha → echo_choices), nunca do narrador."""

import httpx
import pytest

from app import diario_guilda, echo_fio, escolhas
from app.config import Settings
from app.db import Store
from app.factory import create_app
from tests.test_echo import FURTO_VISTO, _sem_fk, mundo, turno


@pytest.fixture
def store(tmp_path):
    s = _sem_fk(Store(str(tmp_path / "rpg.sqlite")))
    yield s
    s.close()


def _saga(store, saga_id: str, titulo: str) -> None:
    store._db.execute(
        "INSERT INTO sagas (id, user_id, character_id, title, world_json, summary, created_at, updated_at) "
        "VALUES (?, 'u1', 'c1', ?, '{}', '', 0, 0)", (saga_id, titulo))
    store._db.commit()


def _furto_e_depois(store, *, saga_do_furto="s1", saga_de_agora="s2"):
    turno(store, mundo(), mundo(ultimoCrime=FURTO_VISTO), acao="furto a bolsa do Mercador Ilário", n=1, saga=saga_do_furto)
    return turno(store, mundo(), mundo(), acao="espero no cais", n=2, saga=saga_de_agora)


def test_ato_diz_a_escolha_no_passado_e_tentativa_fica_tentativa():
    assert echo_fio.ato({"tipo": "poupar", "alvo": "Capanga Rui", "estado": "confirmada"}) == "poupou Capanga Rui"
    assert echo_fio.ato({"tipo": "furto", "vitima": "Ilário", "alvo": "Ilário"}) == "furtou Ilário"
    assert echo_fio.ato({"tipo": "ameaca", "alvo": "Bento", "estado": "tentativa_falhou"}) == "tentou ameaçar Bento"
    assert echo_fio.ato({"tipo": "furto", "alvo": ""}) == "cometeu um furto"
    assert echo_fio.ato({"tipo": "desconhecido"}) == "fez uma escolha"


def test_consequencia_de_outra_missao_nomeia_a_escolha_e_a_missao(store):
    _saga(store, "s1", "O Sal de Véspera")
    registro = _furto_e_depois(store)
    world: dict = {}
    novas = echo_fio.anotar(store, world, user_id="u1", character_id="c1", saga_id="s2",
                            consequencias=registro["consequencias"])
    assert ("Porque você furtou Mercador Ilário em «O Sal de Véspera», "
            "a Guarda de Véspera pôs você na lista de procurados.") in novas
    assert len(novas) == len(set(novas)) == len(echo_fio.linhas(world))  # duas fontes do mesmo fato: uma linha
    # Reprocessar o mesmo turno não repete a linha.
    assert echo_fio.anotar(store, world, user_id="u1", character_id="c1", saga_id="s2",
                           consequencias=registro["consequencias"]) == []


def test_mesma_missao_e_missao_apagada_nao_ganham_nome(store):
    registro = _furto_e_depois(store, saga_de_agora="s1")
    world: dict = {}
    novas = echo_fio.anotar(store, world, user_id="u1", character_id="c1", saga_id="s1", consequencias=registro["consequencias"])
    assert novas and all("«" not in linha for linha in novas)
    assert all(linha.startswith("Porque você furtou Mercador Ilário, ") for linha in novas)


def test_mesmo_ato_no_mesmo_turno_de_duas_missoes_nao_chuta_a_missao(store):
    _saga(store, "s1", "O Sal de Véspera")
    _saga(store, "s3", "A Feira do Cais")
    turno(store, mundo(), mundo(ultimoCrime=FURTO_VISTO), acao="furto a bolsa do Mercador Ilário", n=1, saga="s3")
    # O mesmo furto no turno 1 de s1: a denúncia de s3 chega agora, e as duas escolhas têm o mesmo dedup.
    registro = turno(store, mundo(), mundo(ultimoCrime=FURTO_VISTO), acao="furto a bolsa do Mercador Ilário", n=1, saga="s1")
    assert len(store.echo_choices_by_dedup("c1", registro["consequencias"][0]["origem_escolha"])) == 2
    novas = echo_fio.anotar(store, {}, user_id="u1", character_id="c1", saga_id="s2", consequencias=registro["consequencias"])
    assert novas and all("«" not in linha for linha in novas)


def test_sem_escolha_de_origem_nao_ha_linha(store):
    sem_origem = [{"chave": "guarda:situacao", "estado": "encerrada", "descricao": "A Guarda deixou de procurar.",
                   "origem_reacao": "guarda_vespera:confianca_restaurada"},
                  {"chave": "x", "estado": "ativa", "descricao": "Algo mudou.", "origem_escolha": "t9|furto|nao-existe"}]
    world: dict = {}
    assert echo_fio.anotar(store, world, user_id="u1", character_id="c1", saga_id="s2", consequencias=sem_origem) == []
    assert "ecosTardios" not in world


def test_fechamento_e_diario_mostram_o_fio(store):
    _saga(store, "s1", "O Sal de Véspera")
    registro = _furto_e_depois(store)
    world: dict = {}
    novas = echo_fio.anotar(store, world, user_id="u1", character_id="c1", saga_id="s2", consequencias=registro["consequencias"])
    assert escolhas.eco(world) == novas  # tela de recompensas e ganhos da conclusão
    decisoes = [e["texto"] for e in diario_guilda.entradas_do_mundo(world) if e["tipo"] == "decisao"]
    assert decisoes == novas


def test_escolha_consequente_vem_antes_do_eco_tardio():
    world = {"escolhasFeitas": [{"tipo": "consequente", "eco": "protegeu Tico, Odete fechou a loja."}],
             "ecosTardios": [{"texto": "Porque você poupou Rui, a Guarda de Véspera reconhece o seu nome."}]}
    assert escolhas.eco(world) == ["Porque você protegeu Tico, Odete fechou a loja.",
                                   "Porque você poupou Rui, a Guarda de Véspera reconhece o seu nome."]


def test_a_ia_nao_escreve_o_fio():
    from app.narrator import PROTECTED_WORLD

    assert "ecosTardios" in PROTECTED_WORLD


@pytest.mark.asyncio
async def test_turno_real_anota_o_fio_no_mundo_e_no_diario(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
        antiga = (await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"]})).json()
        store = app.state.store
        # A escolha antiga, gravada pelo ECHO na missão anterior: o furto visto pelo Guarda Bento, com a denúncia a caminho.
        from app.story import Character

        user_id = store._db.execute("SELECT user_id FROM sagas WHERE id = ?", (antiga["id"],)).fetchone()["user_id"]
        lia = Character(personagem["id"], user_id, "Lia", "Porto", "sombra", "", {}, {})
        turno(store, mundo(), mundo(ultimoCrime=FURTO_VISTO), acao="furto a bolsa do Mercador Ilário", n=1,
              saga=antiga["id"], personagem=lia)
        registro_antigo = store.echo_transmissions(personagem["id"])
        assert registro_antigo  # a denúncia ainda não chegou
        nova = (await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"]})).json()
        resposta = await client.post(f"/api/sagas/{nova['id']}/turnos", headers=headers, json={"texto": "olho o movimento do cais"})
        assert resposta.status_code == 200
        mundo_novo = (await client.get(f"/api/sagas/{nova['id']}", headers=headers)).json()["mundo"]
        esperada = (f"Porque você furtou Mercador Ilário em «{antiga['titulo']}», "
                    "a Guarda de Véspera pôs você na lista de procurados.")
        assert esperada in echo_fio.linhas(mundo_novo)
        assert esperada in [e["texto"] for e in mundo_novo.get("diarioGuilda") or []]
        gravado = diario_guilda.ler(store, character_id=personagem["id"], saga_id=nova["id"], world=mundo_novo)
        assert esperada in [e["texto"] for e in gravado]
    app.state.store.close()


# --------------------------------------------------------------------------- mesa em grupo
from tests.test_grande_contencao import _comecar, gravar, mesa, rodada  # noqa: E402,F401
from tests.test_grande_contencao import mundo as mundo_da_mesa  # noqa: E402


def test_na_mesa_a_linha_diz_o_nome_do_heroi():
    escolha = {"tipo": "furto", "vitima": "Ilário", "estado": "confirmada"}
    consequencia = {"origem_reacao": "guarda_vespera:perseguir"}
    assert (echo_fio.linha(escolha, consequencia, quem="Rizzo")
            == "Porque Rizzo furtou Ilário, a Guarda de Véspera pôs Rizzo na lista de procurados.")


@pytest.mark.asyncio
async def test_mesa_registra_a_consequencia_tardia_de_cada_heroi(mesa):  # noqa: F811
    client, p, app = mesa
    gid, _ = await _comecar(client, p)
    w, _, _ = mundo_da_mesa(app, gid)
    w["grupo"]["herois"][p["teemo"]["uid"]]["local"] = "cais"
    w["npcs"] = [{"nome": "Pescadora", "local": "cais"}, {"nome": "Lia", "local": "salinas"}]
    gravar(app, gid, w)
    await rodada(client, p, gid, texto="Ajudo a segurar a frente")
    await rodada(client, p, gid)
    fim = await rodada(client, p, gid)
    sistema = [m["texto"] for m in fim["mensagens"] if m["papel"] == "sistema"]
    for nome in ("Rizzo", "Teemo"):
        linha = f"Porque {nome} ajudou alguém, o povo de Véspera acolhe {nome} com gratidão."
        assert sistema.count(linha) == 1
    assert not any(t.startswith("Porque Sasa") for t in sistema)  # ninguém viu a ajuda de Sasa
