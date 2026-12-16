"""Multiverso Memory Engine 2.0: testes A–H do documento de requisitos e regressões da memória."""

import json
import time

import httpx
import pytest

from app import memory as memoria
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.db import Store
from app.engine import objetos
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.story import Character, assemble_context, initial_world, update_summary

ATTRS = {"forca": 10, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 12, "essencia": 10}


def heroi():
    return Character("c", "u", "Lia", "Porto", "sombra", "", dict(ATTRS), ensure_level_one_marks(blank_sheet("sombra", ATTRS)))


def furtividade():
    return parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": "furtividade"}}))


NADA = parse_intent("{}")


def turno(world, acao, intent=NADA, seed="s"):
    return resolve_action(character=heroi(), world=world, action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def torre():
    world = initial_world(heroi())
    world["local"] = "entrada da torre"
    world["objetos"] = [{"id": "caixa", "nome": "caixa", "termos": ["caixote"], "local": "entrada da torre",
                         "portador": "", "volumoso": True}]
    world["npcs"] = [{"nome": "Guarda Bento", "papel": "guarda", "presente": True, "local": "entrada da torre"}]
    return world


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "rpg.sqlite"))
    yield s
    s.close()


def saga(store, world=None):
    user, _ = store.create_user("lia", "segredo", 1, 7)
    character = store.create_character(user.id, "Lia", "Porto", "sombra", "", dict(ATTRS), 1, {"classeId": "sombra"})
    return store.create_saga(user.id, character, world or torre(), 1)["id"]


def registrar(store, saga_id, antes, depois, resolved, acao, turno_n, beat=""):
    registro = memoria.extrair(antes=antes, depois=depois, resolved=resolved, player_text=acao, beat=beat, patch={},
                               narracao_valida=True, turno=turno_n, personagem="Lia")
    return store.memory_record(saga_id, registro, turno_n)


# --------------------------------------------------------------------------- TESTE A — caixa abandonada


def test_a_caixa_abandonada_fica_no_mundo_e_nao_pesa():
    world = torre()
    pega = turno(world, "pego a caixa")
    mundo = pega["mundo"]
    assert objetos.carregados(mundo)[0]["id"] == "caixa"
    com_caixa = turno(json.loads(json.dumps(mundo)), "me esgueiro em silêncio", furtividade())
    assert com_caixa["rolagem"]["modo"] == "desvantagem" and "carregando caixa" in com_caixa["linhas"][0]

    larga = turno(mundo, "deixo a caixa no chão")
    mundo = larga["mundo"]
    assert objetos.carregados(mundo) == []
    assert mundo["objetos"][0]["local"] == "entrada da torre"
    mundo["local"] = "andar superior da torre"  # sobe a escada
    sem_caixa = turno(json.loads(json.dumps(mundo)), "me esgueiro em silêncio", furtividade())
    assert sem_caixa["rolagem"]["modo"] == "normal"
    assert not any("carregando" in linha for linha in sem_caixa["linhas"])
    # Não dá para pegar o que ficou lá embaixo.
    tenta = turno(json.loads(json.dumps(mundo)), "pego a caixa")
    assert "não está ao seu alcance" in tenta["linhas"][0] and objetos.carregados(tenta["mundo"]) == []
    mundo["local"] = "entrada da torre"  # volta
    assert turno(mundo, "pego a caixa")["mundo"]["objetos"][0]["portador"] == "protagonista"


def test_a_narrador_que_poe_a_caixa_na_mao_e_barrado():
    world = torre()
    world["local"] = "andar superior da torre"
    problemas = memoria.validar("Você ainda carrega a caixa enquanto sobe.", world=world, resolved={})
    assert problemas and problemas[0].startswith("INVENTÁRIO")


# --------------------------------------------------------------------------- TESTE B — NPC fora da área


def test_b_npc_fica_no_andar_de_baixo_e_nao_conversa():
    world = torre()
    antes = "entrada da torre"
    world["local"] = "andar superior da torre"  # o jogador subiu
    # O narrador listou o guarda de novo, sem dizer que ele acompanhou: ele fica onde estava.
    memoria.sincronizar_presenca(world, antes, {"npcs": [{"nome": "Guarda Bento"}]}, "subo a escada")
    guarda = world["npcs"][0]
    assert guarda["local"] == "entrada da torre" and guarda["presente"] is False
    assert memoria.testemunhas(world) == []
    fala = turno(world, "falo com o Guarda Bento sobre a caixa")
    assert any("não está aqui para ouvir" in linha for linha in fala["linhas"])
    problemas = memoria.validar("Guarda Bento responde lá de baixo que viu tudo.", world=world, resolved={})
    assert any(p.startswith("PERCEPÇÃO") for p in problemas)


def test_b_npc_lembra_o_que_viu_mas_nao_o_que_aconteceu_longe(store):
    saga_id = saga(store)
    antes = torre()
    depois = turno(antes, "pego a caixa")
    registrar(store, saga_id, antes, depois["mundo"], depois, "pego a caixa", 1)
    sabe = store.npc_knowledge(saga_id, "Guarda Bento")
    assert any("pega caixa" in s["conteudo"] for s in sabe)
    # Lá em cima, sem o guarda: ele não fica sabendo.
    cima = json.loads(json.dumps(depois["mundo"]))
    cima["local"] = "andar superior da torre"
    memoria.sincronizar_presenca(cima, "entrada da torre", {}, "subo a escada")
    larga = turno(cima, "deixo a caixa atrás do baú")
    registrar(store, saga_id, cima, larga["mundo"], larga, "deixo a caixa atrás do baú", 2)
    assert not any("deixa caixa" in s["conteudo"] for s in store.npc_knowledge(saga_id, "Guarda Bento"))
    assert len(store.npc_knowledge(saga_id, "Guarda Bento")) == len(sabe)  # memórias anteriores intactas


def test_b_furtividade_longe_do_npc_nao_alerta_ninguem():
    from app.missions import SAL

    world = initial_world(heroi(), SAL)
    world["local"] = "andar de cima do armazém"
    world["segredos"]["atores"][0]["locais"] = ["porão do armazém"]
    res = turno(world, "me esgueiro pelos fundos", furtividade())
    ator = res["mundo"]["segredos"]["atores"][0]
    assert ator["suspeita"] == 0 and ator["estado"] == "normal"


# --------------------------------------------------------------------------- TESTE C — memória longa


def test_c_acontecimento_antigo_sobrevive_a_centenas_de_turnos(store):
    saga_id = saga(store)
    world = torre()
    resumo = ""
    promessa = "Lia prometeu a Bento devolver a caixa ao farol"
    verbos = ["examina", "atravessa", "contorna", "vigia", "percorre", "ilumina", "mede"]
    lugares = ["galeria", "despensa", "capela", "arsenal", "biblioteca", "cozinha", "sacada", "cripta", "oficina", "torreão", "pátio"]
    for n in range(1, 401):
        beat = promessa if n == 3 else f"Lia {verbos[n % 7]} {lugares[n % 11]} ({n})"
        resumo = update_summary(resumo, beat, 120)
        registrar(store, saga_id, world, world, {"linhas": []}, f"ando pelo corredor {n}", n, beat=beat)
    assert promessa not in resumo  # o resumo compactado perdeu a promessa…
    recuperado = memoria.recuperar(store, saga_id, world=world, action="sigo em frente", orcamento=450)
    assert "prometeu a Bento" in recuperado["texto"]  # …a memória não
    assert store.memory_event_count(saga_id) >= 800  # ação + beat por turno, sem duplicar
    assert recuperado["metricas"]["tokens"] <= 450


# --------------------------------------------------------------------------- TESTE D — conhecimento individual


def test_d_guarda_a_ve_guarda_b_so_sabe_se_contarem(store):
    world = torre()
    world["npcs"].append({"nome": "Guarda Caio", "papel": "guarda", "presente": False, "local": "pátio"})
    saga_id = saga(store, world)
    invasao = json.loads(json.dumps(world))
    res = {"linhas": ["⚠️ Uma janela estoura: alguém invade a torre pela entrada."]}
    registrar(store, saga_id, world, invasao, res, "", 1)
    assert any("invade" in s["conteudo"] for s in store.npc_knowledge(saga_id, "Guarda Bento"))
    assert store.npc_knowledge(saga_id, "Guarda Caio") == []
    # Caio chega à entrada e Bento conta (transmissão explícita, validada).
    invasao["npcs"][1].update({"local": "entrada da torre", "presente": True})
    novos = memoria.transmissoes(store, saga_id, invasao, {"transmissoes": [{"de": "Guarda Bento", "para": "Guarda Caio", "sobre": "invasão pela janela"}]}, 2)
    store.memory_record(saga_id, {"conhecimentos": novos}, 2)
    caio = store.npc_knowledge(saga_id, "Guarda Caio")
    assert len(caio) == 1 and caio[0]["tipo"] == "recebido" and caio[0]["origem"] == "Guarda Bento"
    # Quem não sabe não pode contar.
    assert memoria.transmissoes(store, saga_id, invasao, {"transmissoes": [{"de": "Guarda Caio", "para": "Guarda Bento", "sobre": "tesouro escondido"}]}, 3) == []


def test_d_narrador_nao_faz_npc_saber_do_que_nao_viu():
    world = torre()
    world["objetos"][0].update({"local": "andar superior da torre"})
    conhecimento = {"Guarda Bento": []}
    narr = 'Guarda Bento cruza os braços. "E aquela caixa que você escondeu lá em cima?"'
    problemas = memoria.validar(narr, world=world, resolved={}, conhecimento=conhecimento)
    assert any(p.startswith("CONHECIMENTO") for p in problemas)


# --------------------------------------------------------------------------- TESTE E — contradição narrativa


class _Narrador:
    def __init__(self, respostas, intent='{"intencao":"teste","teste":{"tipo":"nenhum"}}'):
        self.respostas = list(respostas)
        self.intent = intent
        self.calls = []

    async def stream(self, route, messages, **kwargs):
        from app.llm import Piece

        self.calls.append(messages)
        if kwargs.get("expect") == "json":
            yield Piece(text=self.intent, model="fake")
            return
        texto = self.respostas.pop(0) if len(self.respostas) > 1 else self.respostas[0]
        yield Piece(text=texto, model="fake")


def _cena(texto, beat="Lia segue"):
    return f"<narrativa>\n{texto}\n</narrativa>\n<estado>{json.dumps({'beat': beat, 'objetivoStatus': 'concluida'})}</estado>"


async def _jogar(tmp_path, gateway, acao="olho em volta"):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), gateway=gateway)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ATTRS}}
        character = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
        saga_id = (await client.post("/api/sagas", headers=headers, json={"personagemId": character["id"], "roteiroId": "farol-de-vespera"})).json()["id"]
        user_id = app.state.store.user_by_token(token).id
        memory = app.state.store.saga_memory(user_id, saga_id)
        memory["mundo"]["objetos"] = [{"id": "caixa", "nome": "caixa", "local": "farol", "portador": "", "volumoso": True}]
        app.state.store.save_world(user_id, saga_id, memory["mundo"])
        resposta = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"texto": acao})
        salvo = (await client.get(f"/api/sagas/{saga_id}", headers=headers)).json()
        diag = app.state.store.memory_diagnostics(saga_id)
    app.state.store.close()
    return resposta, salvo, diag


@pytest.mark.asyncio
async def test_e_contradicao_insistente_vira_cena_segura_e_nada_invalido_e_gravado(tmp_path):
    ruim = _cena("Você ainda carrega a caixa. O dado deu 20 e a missão está concluída!")
    gateway = _Narrador([ruim, ruim])
    resposta, salvo, diag = await _jogar(tmp_path, gateway)
    assert resposta.status_code == 200
    final = salvo["mensagens"][-1]["texto"]
    assert "carrega a caixa" not in final and "concluída" not in final
    assert salvo["mundo"]["objetivoStatus"] == "ativa"  # a narração inválida não mudou o mundo
    assert salvo["mundo"]["objetos"][0]["portador"] == ""
    assert any("reescreva" in str(m[-1].get("content")).lower() for m in gateway.calls)
    validacoes = [d for d in diag if d["tipo"] == "validacao"]
    assert validacoes and validacoes[0]["dados"]["reescrita"] is False
    assert any(p.startswith("INVENTÁRIO") for p in validacoes[0]["dados"]["problemas"])


@pytest.mark.asyncio
async def test_e_reescrita_valida_e_aceita(tmp_path):
    ruim = _cena("Você ainda carrega a caixa pelo cais.")
    boa = "<narrativa>\nVocê olha o cais coberto de névoa.\n</narrativa>\n<estado>{\"beat\":\"Lia observa o cais\"}</estado>"
    resposta, salvo, diag = await _jogar(tmp_path, _Narrador([ruim, boa]))
    assert "névoa" in salvo["mensagens"][-1]["texto"]
    assert [d for d in diag if d["tipo"] == "validacao"][0]["dados"]["reescrita"] is True


def test_e_encerramento_legitimo_nao_e_barrado():
    """Regressão: no último turno a prosa diz 'missão concluída' antes do motor aplicar o encerramento."""
    from app.missions import STARTER

    world = initial_world(heroi(), STARTER)
    world["progressoConclusao"].update({"causaDescoberta": True, "guardiaoDerrotado": True})
    world["inimigos"][0]["vida"] = 0
    patch = {"objetivoStatus": "concluida", "marcos": {"escolhaFinal": "entregou a caixa a Maíra"}}
    assert memoria.conclusao_aceita(world, patch, "entrego a caixa a Maíra")
    texto = "Maíra recebe a caixa. A missão está concluída."
    assert memoria.validar(texto, world=world, resolved={}, missao_encerra=True) == []
    # Sem os marcos, a mesma frase é contradição.
    cedo = initial_world(heroi(), STARTER)
    assert not memoria.conclusao_aceita(cedo, patch, "entrego a caixa a Maíra")
    assert memoria.validar(texto, world=cedo, resolved={}) != []


def test_e_narrador_que_muda_o_dado_e_detectado():
    problemas = memoria.validar("Você tirou 19 no dado e escapa.", world=torre(), resolved={"rolagem": {"usado": 4, "total": 7, "dados": [4]}})
    assert any(p.startswith("MECÂNICA") for p in problemas)


def test_e_narrador_que_pega_objeto_ausente_e_detectado():
    world = torre()
    world["local"] = "telhado"
    assert any(p.startswith("OBJETOS") for p in memoria.validar("Você pega a caixa do chão.", world=world, resolved={}))


# --------------------------------------------------------------------------- TESTE F — reinicialização


def test_f_memoria_sobrevive_a_reinicio_sem_duplicar(tmp_path):
    caminho = str(tmp_path / "rpg.sqlite")
    store = Store(caminho)
    saga_id = saga(store)
    antes = torre()
    depois = turno(antes, "pego a caixa")
    registrar(store, saga_id, antes, depois["mundo"], depois, "pego a caixa", 1)
    eventos = store.memory_event_count(saga_id)
    store.close()
    for _ in range(2):  # reiniciar duas vezes e reprocessar o mesmo turno não duplica
        store = Store(caminho)
        registrar(store, saga_id, antes, depois["mundo"], depois, "pego a caixa", 1)
        assert store.memory_event_count(saga_id) == eventos
        assert store.npc_knowledge(saga_id, "Guarda Bento")
        posicao = store.memory_facts(saga_id, entidade="objeto:caixa")[0]["conteudo"]
        assert posicao == "caixa: com o protagonista"
        store.close()


# --------------------------------------------------------------------------- TESTE G — conflito de memória


def test_g_porta_aberta_substitui_fechada_sem_apagar_historico(store):
    saga_id = saga(store)
    store.memory_record(saga_id, {"fatos": [{"entidade": "porta:norte", "chave": "estado", "conteudo": "fechada", "origem": "motor"}]}, 1)
    store.memory_record(saga_id, {"fatos": [{"entidade": "porta:norte", "chave": "estado", "conteudo": "aberta", "origem": "motor"}]}, 2)
    ativos = store.memory_facts(saga_id, entidade="porta:norte")
    assert [f["conteudo"] for f in ativos] == ["aberta"]  # um só estado atual
    historico = store.memory_facts(saga_id, estado="todos", entidade="porta:norte")
    assert [(f["conteudo"], f["estado"]) for f in historico] == [("fechada", "substituido"), ("aberta", "ativo")]
    assert historico[1]["substitui"] == historico[0]["id"]


def test_g_estado_do_motor_vence_a_lembranca(store):
    saga_id = saga(store)
    world = torre()
    store.memory_record(saga_id, {"fatos": memoria.fatos_do_mundo(world, 0)}, 1)
    world["objetos"][0]["portador"] = "protagonista"
    texto = memoria.recuperar(store, saga_id, world=world, action="olho")["texto"]
    assert "caixa: com o protagonista" in texto and "caixa: em entrada" not in texto


# --------------------------------------------------------------------------- TESTE H — campanhas longas e tokens


@pytest.mark.parametrize("turnos", [10, 300])
def test_h_custo_de_recuperacao_nao_cresce_com_a_campanha(store, turnos):
    saga_id = saga(store)
    world = torre()
    for n in range(1, turnos + 1):
        registrar(store, saga_id, world, world, {"linhas": [f"🎲 Percepção: {n}"]}, f"olho o corredor {n}", n,
                  beat=f"Lia descobre a passagem {n}" if n % 50 == 0 else f"Lia anda {n}")
    inicio = time.perf_counter()
    resultado = memoria.recuperar(store, saga_id, world=world, action="procuro a passagem", orcamento=450)
    duracao = time.perf_counter() - inicio
    assert resultado["metricas"]["tokens"] <= 450
    assert duracao < 0.5
    pacote = assemble_context(character=heroi(), world=world, summary="", recent=[], action="x", max_recent=8,
                              max_context_tokens=2800, summary_max_tokens=450, message_max_tokens=180,
                              memory_block=resultado["texto"])
    assert pacote.estimated_tokens <= 2800


# --------------------------------------------------------------------------- migração e isolamento


def test_campanha_antiga_e_semeada_como_nao_verificada(store):
    world = torre()
    world["eventos"] = [{"tipo": "objetivo", "titulo": "Objetivo atualizado", "descricao": "Lia aceitou ajudar Maíra"}]
    saga_id = saga(store, world)
    memoria.semear_campanha_antiga(store, saga_id, world, "- Lia chegou ao cais\n- Lia prometeu ajudar Maíra")
    memoria.semear_campanha_antiga(store, saga_id, world, "- Lia chegou ao cais")  # idempotente
    eventos = store.memory_events(saga_id, limite=20)
    assert {e["confirmacao"] for e in eventos} == {"nao_verificado"}
    assert any(e["importancia"] == 5 for e in eventos if "prometeu" in e["descricao"])
    assert store.npc_knowledge(saga_id, "Guarda Bento") == []  # nada de conhecimento inventado


def test_memorias_nao_vazam_entre_campanhas(store):
    a = saga(store)
    user, _ = store.create_user("outro", "segredo", 1, 7)
    character = store.create_character(user.id, "Rui", "Porto", "sombra", "", dict(ATTRS), 1, {"classeId": "sombra"})
    b = store.create_saga(user.id, character, torre(), 1)["id"]
    store.memory_record(a, {"eventos": [{"tipo": "x", "descricao": "segredo da campanha A", "origem": "motor",
                                          "confirmacao": "confirmado", "importancia": 5, "dedup": "a1"}]}, 1)
    assert memoria.recuperar(store, b, world=torre(), action="segredo")["texto"].count("campanha A") == 0


def test_migracao_versionada_e_idempotente(tmp_path):
    caminho = str(tmp_path / "rpg.sqlite")
    for _ in range(3):
        store = Store(caminho)
        linhas = store._db.execute("SELECT id FROM schema_migrations").fetchall()
        assert {"feedback_v1", "memory_engine_2_v1", "echo_a_v1"} <= {r[0] for r in linhas}
        store.close()
