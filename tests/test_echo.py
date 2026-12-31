"""ECHO — o mundo que aprende com você. Testes por fase (A a E) do documento de requisitos."""

import json

import httpx
import pytest

from app import echo
from app.config import Settings
from app.db import Store
from app.factory import create_app
from app.story import Character

PERSONAGEM = Character("c1", "u1", "Lia", "Porto", "sombra", "", {}, {})


def _sem_fk(s):
    # Testes unitários usam ids de saga fictícios; o caminho real (com FK) é coberto pelos testes pela API.
    s._db.execute("PRAGMA foreign_keys = OFF")
    return s


@pytest.fixture
def store(tmp_path):
    s = _sem_fk(Store(str(tmp_path / "rpg.sqlite")))
    yield s
    s.close()


def mundo(**extra):
    base = {"lugar": "Porto de Véspera", "local": "mercado", "npcs": [
        {"nome": "Mercador Ilário", "papel": "mercador", "presente": True, "local": "mercado"},
        {"nome": "Guarda Bento", "papel": "guarda da cidade", "personalidade": "honesto e leal à guarda", "presente": True, "local": "mercado"},
    ], "inimigos": []}
    base.update(extra)
    return base


def turno(store, antes, depois, *, acao, resolved=None, saga="s1", n=1, beat="", personagem=PERSONAGEM):
    registro = echo.processar_turno(store, user_id="u1", character=personagem, saga_id=saga, antes=antes, depois=depois,
                                    resolved=resolved or {"linhas": []}, player_text=acao, beat=beat,
                                    narracao_valida=True, turno=n)
    store.echo_record(saga, registro, n)
    return registro


# =========================================================================== Fase A — escolhas


def test_a1_escolha_confirmada_e_persistida(store):
    antes = mundo()
    depois = mundo(ultimoCrime={"crime": "furto", "furtividade": 6, "visto": True, "estrelas": 1})
    turno(store, antes, depois, acao="furto a bolsa do Mercador Ilário")
    [escolha] = store.echo_choices("c1")
    assert escolha["tipo"] == "furto" and escolha["estado"] == "confirmada"
    assert escolha["declarado"] == "furto a bolsa do Mercador Ilário"
    assert "foi visto" in escolha["executado"] and escolha["vitima"] == "Mercador Ilário"


def test_a2_tentativa_que_falhou_nao_vira_sucesso(store):
    resolved = {"rolagem": {"tipo": "teste", "rotulo": "Intimidação", "resultado": "falha", "total": 7, "cd": 15}}
    turno(store, mundo(), mundo(), acao="intimido o Guarda Bento para me deixar passar", resolved=resolved)
    [escolha] = store.echo_choices("c1")
    assert escolha["tipo"] == "ameaca" and escolha["resultado"] == "falha" and escolha["estado"] == "tentativa_falhou"
    assert escolha["alvo"] == "Guarda Bento"


def test_a2b_frase_comum_nao_e_escolha_e_promessa_e_so_declarada(store):
    turno(store, mundo(), mundo(), acao="olho as barracas do mercado", n=1)
    assert store.echo_choices("c1") == []
    turno(store, mundo(), mundo(), acao="prometo ao Mercador Ilário que devolvo amanhã", n=2)
    [promessa] = store.echo_choices("c1")
    assert promessa["tipo"] == "promessa" and promessa["estado"] == "declarada" and promessa["resultado"] == "declarado"


def test_a3_mesmo_evento_nao_duplica(store):
    depois = mundo(ultimoCrime={"crime": "furto", "furtividade": 6, "visto": False, "estrelas": 0})
    for _ in range(3):
        turno(store, mundo(), depois, acao="furto a bolsa do Mercador Ilário", n=4)
    assert len(store.echo_choices("c1")) == 1
    assert store.echo_choices("c1")[0]["evidencias"] == ["pista deixada no local"]


def test_a4_historico_sobrevive_a_reinicio(tmp_path):
    caminho = str(tmp_path / "rpg.sqlite")
    s = _sem_fk(Store(caminho))
    turno(s, mundo(), mundo(ultimoCrime={"crime": "roubo", "furtividade": 3, "visto": True, "estrelas": 2}), acao="assalto o Mercador Ilário")
    s.close()
    s = Store(caminho)
    assert s.echo_choices("c1")[0]["tipo"] == "roubo" and s.echo_clock("c1") == 1
    s.close()


def test_a5_escolha_importante_continua_recuperavel_depois_de_muitas_sessoes(store):
    turno(store, mundo(), mundo(), acao="prometo ao Guarda Bento que volto para ajudar", n=1)
    for n in range(2, 402):
        turno(store, mundo(), mundo(), acao=f"ajudo o Mercador Ilário a carregar a caixa {n}", n=n)
    importantes = store.echo_choices("c1", importancia_min=4, limite=5)
    assert any(e["tipo"] == "promessa" for e in importantes)
    assert store.echo_clock("c1") == 401


@pytest.mark.asyncio
async def test_a6_turno_real_grava_escolha_na_mesma_transacao(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"]})).json()
        resposta = await client.post(f"/api/sagas/{saga['id']}/turnos", headers=headers, json={"texto": "furto a bolsa de um pescador"})
        assert resposta.status_code == 200
        escolhas = app.state.store.echo_choices(personagem["id"])
        assert escolhas and escolhas[0]["tipo"] == "furto" and escolhas[0]["campanha"] == f"missao:{saga['id']}"
    app.state.store.close()


# =========================================================================== Fase B — percepção, memória e relações

FURTO_VISTO = {"crime": "furto", "furtividade": 6, "visto": True, "estrelas": 1}


def _cena_furto(**npcs_extra):
    world = mundo(ultimoCrime=FURTO_VISTO)
    world["npcs"].append({"nome": "Dona Zuleica", "papel": "vendedora", "personalidade": "gananciosa, faz chantagem",
                          "presente": True, "local": "mercado"})
    world["npcs"].append({"nome": "Tico Rival", "papel": "mercador", "relacoes": "inimigo declarado de Ilário",
                          "presente": True, "local": "mercado"})
    world["npcs"].append({"nome": "Guarda Ausente", "papel": "guarda", "presente": False, "local": "cais"})
    return world


def test_b6_b7_quem_estava_e_percebeu_lembra_quem_estava_longe_nao(store):
    turno(store, mundo(), _cena_furto(), acao="furto a bolsa do Mercador Ilário")
    assert any(m["tipo"] == "presenciado" for m in store.npc_memories("c1", "missao:s1", "Guarda Bento"))
    assert store.npc_memories("c1", "missao:s1", "Guarda Ausente") == []


def test_b8_npc_desacordado_ou_jogador_escondido_nao_geram_conhecimento(store):
    dormindo = _cena_furto()
    dormindo["npcs"][1]["estado"] = "dormindo"
    turno(store, mundo(), dormindo, acao="furto a bolsa do Mercador Ilário", n=1)
    assert store.npc_memories("c1", "missao:s1", "Guarda Bento") == []
    escondido = _cena_furto()
    escondido["furtivo"] = {"escondido": True}
    turno(store, mundo(), escondido, acao="ameaço o Mercador Ilário de longe", n=2, saga="s2")
    assert store.npc_memories("c1", "missao:s2", "Mercador Ilário") == []


def test_b11_quem_so_ouviu_fica_com_suspeita_sem_saber_quem_foi(store):
    from app.missions import SAL
    from app.story import initial_world

    world = initial_world(Character("c1", "u1", "Lia", "Porto", "sombra", "", {}, {}), SAL)
    world["local"] = "armazém alagado"
    ator = world["segredos"]["atores"][0]
    ator.update({"percebe": "ruido", "emCena": True})
    world["furtivo"] = {"escondido": True}
    assert echo.percepcao(world)["Homem de capa encerada"] == "ouviu"
    turno(store, initial_world(Character("c1", "u1", "Lia", "Porto", "sombra", "", {}, {}), SAL),
          {**world, "ultimoCrime": FURTO_VISTO}, acao="furto um saco de sal")
    memorias = store.npc_memories("c1", "missao:s1", "Homem de capa encerada")
    assert [m["tipo"] for m in memorias] == ["suspeita"] and memorias[0]["confiabilidade"] == 40
    assert "Lia" not in memorias[0]["conteudo"]  # suspeita sem identidade


def test_b13_b15_relacoes_mudam_com_justificativa_e_cada_um_reage_do_seu_jeito(store):
    registro = turno(store, mundo(), _cena_furto(), acao="furto a bolsa do Mercador Ilário")
    vitima = store.echo_relation("c1", "missao:s1", "mercador ilario")
    assert vitima["confianca"] == -3 and vitima["ressentimento"] == 2
    assert store.echo_relation("c1", "missao:s1", "guarda bento") == {"confianca": -2}
    assert store.echo_relation("c1", "missao:s1", "dona zuleica") == {"respeito": 1}
    assert store.echo_relation("c1", "missao:s1", "tico rival") == {"afinidade": 1}
    reacoes = next(iter(registro["reacoes"].values()))
    assert reacoes == {"Mercador Ilário": "denunciar", "Guarda Bento": "denunciar", "Dona Zuleica": "chantagear", "Tico Rival": "acobertar"}


def test_b14_relacao_nao_cresce_sozinha(store):
    turno(store, mundo(), mundo(), acao="ajudo o Mercador Ilário a erguer a barraca", n=1)
    antes = store.echo_relation("c1", "missao:s1", "mercador ilario")
    for n in range(2, 60):
        turno(store, mundo(), mundo(), acao="fico olhando o movimento do mercado", n=n)
    assert store.echo_relation("c1", "missao:s1", "mercador ilario") == antes == {"gratidao": 2, "afinidade": 1, "confianca": 1}


def test_b16_relacao_nao_vaza_para_outros_npcs_campanhas_ou_personagens(store):
    turno(store, mundo(), _cena_furto(), acao="furto a bolsa do Mercador Ilário")
    assert store.echo_relation("c1", "missao:s1", "guarda ausente") == {}
    assert store.echo_relation("c1", "missao:outra", "mercador ilario") == {}
    assert store.echo_relation("c2", "missao:s1", "mercador ilario") == {}


def test_b17_historico_das_relacoes_e_reprocessar_nao_soma_de_novo(store):
    for _ in range(3):
        turno(store, mundo(), _cena_furto(), acao="furto a bolsa do Mercador Ilário", n=7)
    historico = store.echo_relation_history("c1", "missao:s1", "mercador ilario")
    assert len(historico) == 1 and historico[0]["motivo"].startswith("vitima:")
    assert store.echo_relation("c1", "missao:s1", "mercador ilario")["confianca"] == -3


def test_b_tentativa_que_falhou_nao_muda_quem_so_assistiu(store):
    resolved = {"rolagem": {"tipo": "teste", "rotulo": "Intimidação", "resultado": "falha", "total": 7, "cd": 15}}
    turno(store, mundo(), mundo(), acao="intimido o Mercador Ilário", resolved=resolved)
    assert store.echo_relation("c1", "missao:s1", "mercador ilario") == {"ressentimento": 1, "respeito": -1}
    assert store.echo_relation("c1", "missao:s1", "guarda bento") == {}
    lembra = store.npc_memories("c1", "missao:s1", "Guarda Bento")
    assert lembra and "tentar ameaca e não conseguir" in lembra[0]["conteudo"]


# =========================================================================== Fase C — facções e rumores


def _furto_visto(store, n=1, saga="s1", **kw):
    return turno(store, mundo(), mundo(ultimoCrime=FURTO_VISTO, **kw), acao="furto a bolsa do Mercador Ilário", n=n, saga=saga)


def _passa_turnos(store, quantos, saga="s1", inicio=10):
    for n in range(inicio, inicio + quantos):
        turno(store, mundo(), mundo(), acao="espero no mercado", n=n, saga=saga)


def test_c18_c19_rumor_so_anda_por_rota_valida_e_nao_e_instantaneo(store):
    _furto_visto(store)
    envios = store.echo_transmissions("c1")
    rotas = {(e["de"], e["para"]) for e in envios}
    assert ("Guarda Bento", "guarda_vespera") in rotas and ("Mercador Ilário", "fiel_da_balanca") in rotas
    assert all(e["estado"] == "pendente" for e in envios)  # ainda não chegou
    assert store.holder_knowledge("c1", "Guarda de Véspera", ["pessoal"]) == []
    _passa_turnos(store, 1)
    guarda = store.holder_knowledge("c1", "Guarda de Véspera", ["pessoal"])
    assert {k["origem"] for k in guarda} == {"Guarda Bento", "Mercador Ilário"}  # cada fonte, com a origem preservada
    assert all(k["tipo"] == "recebido" for k in guarda)
    assert len(store.echo_relation_history("c1", "pessoal", "faccao:guarda_vespera")) == 1  # a opinião muda uma vez por fato
    assert store.holder_knowledge("c1", "Ordem do Limiar", ["missao:s1", "pessoal"]) == []  # sem rota, não sabe


def test_c19_crime_que_ninguem_viu_nao_chega_a_faccao_nenhuma(store):
    turno(store, mundo(), mundo(ultimoCrime={"crime": "furto", "furtividade": 18, "visto": False, "estrelas": 0}),
          acao="furto a bolsa do Mercador Ilário")
    _passa_turnos(store, 5)
    assert store.echo_transmissions("c1") == []
    assert store.holder_knowledge("c1", "Guarda de Véspera", ["pessoal"]) == []


def test_c20_c21_rumor_repassado_perde_confianca_pode_distorcer_e_nao_vira_fato(store):
    world = mundo(ultimoCrime=FURTO_VISTO)
    world["npcs"].append({"nome": "Pescador Joca", "papel": "pescador", "presente": True, "local": "mercado"})
    turno(store, mundo(), world, acao="furto a bolsa do Mercador Ilário")
    _passa_turnos(store, 6)
    povo = [e for e in store.echo_transmissions("c1") if e["para"] == "povo_de_vespera"]
    repasse = [e for e in store.echo_transmissions("c1") if e["de"] == "povo_de_vespera" and e["para"] == "guarda_vespera"]
    assert povo and repasse and repasse[0]["confiabilidade"] == povo[0]["confiabilidade"] - 20 and repasse[0]["saltos"] == 2
    for envio in store.echo_transmissions("c1"):
        assert envio["original"].startswith("Lia: Lia cometeu furto")  # o evento original não muda
    rumores = [k for k in store.holder_knowledge("c1", "Guarda de Véspera", ["pessoal"]) if k["origem"] == "povo_de_vespera"]
    assert rumores and all(k["tipo"] == "rumor" for k in rumores)
    assert store.echo_choices("c1")[0]["executado"].startswith("Lia cometeu furto")


def test_c21_distorcao_deterministica_preserva_o_original():
    conteudos = {echo._distorcer("Lia: Lia cometeu furto", "furto", "Lia", f"x{i}") for i in range(12)}
    assert ("Lia: Lia cometeu furto", False) in conteudos
    assert any(d and "roubo" in c for c, d in conteudos) and any(d and "parecido com Lia" in c for c, d in conteudos)


def test_c22_faccoes_reagem_pelos_proprios_interesses(store):
    _furto_visto(store)
    _passa_turnos(store, 1)
    guarda = store.echo_relation("c1", "pessoal", "faccao:guarda_vespera")
    assert guarda["confianca"] < 0 and guarda["rivalidade"] > 0
    # Contra um membro da Ordem, a Fiel da Balança (rival da Ordem) não se importa.
    saida = echo.entregar({"para": "fiel_da_balanca", "campanha": "missao:s9", "confiabilidade": 90, "saltos": 1,
                           "distorcida": False, "conteudo": "Lia: Lia cometeu roubo", "de": "Guarda Bento", "meio": "denuncia",
                           "escolha": "x", "tipo_escolha": "roubo", "vitima": "Tácito Rubrica", "regiao": "vespera",
                           "original": "", "id": "1"}, personagem="Lia", relogio=3, campanha="missao:s9", character_id="c1")
    assert saida["reacoes"][0]["reacao"] == "ignorar" and saida["relacoes"] == []
    guarda_saida = echo.entregar({**{"para": "guarda_vespera", "campanha": "missao:s9", "confiabilidade": 90, "saltos": 1,
                                     "distorcida": False, "conteudo": "Lia: Lia cometeu roubo", "de": "Bento", "meio": "denuncia",
                                     "escolha": "x", "tipo_escolha": "roubo", "vitima": "", "regiao": "vespera", "original": "", "id": "2"}},
                                 personagem="Lia", relogio=3, campanha="missao:s9", character_id="c1")
    assert guarda_saida["reacoes"][0]["reacao"] == "perseguir"


# =========================================================================== Fase D — consequências e escopos


def test_d23_consequencia_confirmada_sobrevive_a_reinicio(tmp_path):
    caminho = str(tmp_path / "rpg.sqlite")
    s = _sem_fk(Store(caminho))
    _furto_visto(s)
    _passa_turnos(s, 1)
    s.close()
    s = Store(caminho)
    ativas = s.echo_active_consequences("c1", "missao:outra", "porto de vespera")
    assert any(c["tipo"] == "procurado" and "Lia" in c["descricao"] for c in ativas)  # pessoal: vale em outra missão
    s.close()


def test_d24_d25_d26_consequencia_evolui_encerra_e_preserva_historico(store):
    turno(store, mundo(), mundo(ultimoCrime=FURTO_VISTO, furtivo={"escondido": False}), acao="furto a bolsa do Mercador Ilário")
    _passa_turnos(store, 1)
    historico = store.echo_consequence_history("c1", "guarda:situacao")
    assert [c["tipo"] for c in historico][-1] == "procurado"
    # Uma ajuda que chega à guarda (ajudar um guarda, que conta à Guarda) restaura a confiança e encerra a busca.
    for n in range(20, 24):
        turno(store, mundo(), mundo(), acao="ajudo o Guarda Bento a carregar o ferido", n=n)
    historico = store.echo_consequence_history("c1", "guarda:situacao")
    estados = [(c["tipo"], c["estado"]) for c in historico]
    assert ("procurado", "encerrada") in estados or ("procurado", "substituida") in estados
    assert not any(c["chave"] == "guarda:situacao" for c in store.echo_active_consequences("c1", "missao:s1"))


def test_d26_estado_atual_e_o_mais_recente_e_so_ha_um_ativo_por_chave(store):
    base = {"escopo": "pessoal", "campanha": "pessoal", "chave": "povo:humor", "tipo": "humor"}
    for descricao in ("O povo desconfia de Lia.", "O povo hostiliza Lia.", "O povo acolhe Lia."):
        store.echo_record("s1", {"escopo": {"user_id": "u1", "character_id": "c1", "campanha": "missao:s1"},
                                 "consequencias": [{**base, "descricao": descricao}]}, 1)
    ativas = [c for c in store.echo_active_consequences("c1", "missao:s1") if c["chave"] == "povo:humor"]
    assert [c["descricao"] for c in ativas] == ["O povo acolhe Lia."]
    historico = store.echo_consequence_history("c1", "povo:humor")
    assert [c["estado"] for c in historico] == ["substituida", "substituida", "ativa"]
    assert historico[2]["substitui"] == historico[1]["id"]


def test_d27_d29_consequencia_de_campanha_nao_contamina_outra(store):
    saida = echo.consequencias_de([{"faccao": "ordem_do_limiar", "reacao": "desconfiar", "identificado": True, "tipo": "roubo",
                                    "regiao": "vespera", "escolha": "x", "confiabilidade": 90, "escopo": "saga:a"}],
                                  personagem="Lia", campanha="saga:a")
    store.echo_record("s1", {"escopo": {"user_id": "u1", "character_id": "c1", "campanha": "saga:a"}, "consequencias": saida}, 1)
    assert store.echo_active_consequences("c1", "saga:a")
    assert store.echo_active_consequences("c1", "saga:b") == []


def test_d28_memoria_pessoal_nao_vaza_entre_personagens(store):
    _furto_visto(store)
    _passa_turnos(store, 1)
    assert store.echo_active_consequences("c1", "missao:s1")
    assert store.echo_active_consequences("c2", "missao:s1") == []
    assert store.npc_memories("c2", "missao:s1", "Guarda Bento") == []


def test_d30_multiverso_so_recebe_o_que_foi_autorizado(store):
    store.echo_record("s1", {"escopo": {"user_id": "u1", "character_id": "c1", "campanha": "missao:s1"},
                             "consequencias": [{"escopo": "multiverso", "campanha": "multiverso", "chave": "x", "descricao": "invasão"}]}, 1)
    assert store.echo_active_consequences("c9", "qualquer") == []  # turno não grava no Multiverso
    with pytest.raises(ValueError):
        store.echo_multiverse_add("ruptura", "O Véu rasgou sobre Véspera.", "  ", 2)
    store.echo_multiverse_add("ruptura", "O Véu rasgou sobre Véspera.", "Erick (admin)", 2)
    global_ = store.echo_active_consequences("c9", "qualquer")
    assert global_ and global_[0]["escopo"] == "multiverso" and global_[0]["autorizadoPor"] == "Erick (admin)"


@pytest.mark.asyncio
async def test_d31_dados_de_um_usuario_nao_ficam_acessiveis_a_outro(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        ficha = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        a = {"Authorization": "Bearer " + (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"], "Accept": "application/json"}
        b = {"Authorization": "Bearer " + (await client.post("/api/cadastro", json={"usuario": "rui", "senha": "segredo"})).json()["token"], "Accept": "application/json"}
        personagem = (await client.post("/api/personagens", headers=a, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=a, json={"personagemId": personagem["id"]})).json()
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=a, json={"texto": "furto a bolsa de um pescador"})
        assert (await client.get(f"/api/sagas/{saga['id']}", headers=b)).status_code == 404
        assert (await client.post(f"/api/sagas/{saga['id']}/turnos", headers=b, json={"texto": "olho"})).status_code == 404
        dados = (await client.get(f"/api/sagas/{saga['id']}", headers=a)).json()
        assert "echo" not in json.dumps(dados["mundo"]).lower()  # nada do ECHO vai ao navegador
    app.state.store.close()


# =========================================================================== Fase E — narrador, saga, segurança


from app import memory as memoria  # noqa: E402


def test_e12_npc_nao_afirma_como_fato_o_que_so_suspeita():
    narr = 'Guarda Bento aponta o dedo. "Você roubou a bolsa do Ilário!"'
    assert any(p.startswith("CONHECIMENTO") for p in memoria.validar(narr, world=mundo(), resolved={}, certezas={"Guarda Bento": {"furto": 0}}))
    assert any("não sabe disso" in p for p in memoria.validar(narr, world=mundo(), resolved={}, certezas={"Guarda Bento": {}}))
    assert memoria.validar(narr, world=mundo(), resolved={}, certezas={"Guarda Bento": {"furto": 3}}) == []
    insinua = 'Guarda Bento estreita os olhos. "Dizem por aí que alguém mexeu na bolsa do Ilário..."'
    assert memoria.validar(insinua, world=mundo(), resolved={}, certezas={"Guarda Bento": {"furto": 1}}) == []


def test_e_contexto_mostra_fato_lembranca_rumor_e_consequencia_so_de_quem_esta_na_cena(store):
    _furto_visto(store)
    _passa_turnos(store, 2)
    ctx = echo.contexto(store, character_id="c1", personagem="Lia", saga_id="s1", world=mundo())
    texto = "\n".join(linha for _t, linhas, _m in ctx["secoes"] for linha in linhas)
    assert "LEMBRA (viu)" in texto and "Guarda Bento" in texto and "procurado" in texto
    assert "Guarda de Véspera" in texto and "não sabe nada sobre Lia" in texto
    assert ctx["certezas"]["Guarda Bento"]["furto"] == 3
    longe = mundo()
    longe["npcs"] = [{"nome": "Guarda Bento", "presente": False, "local": "cais"}]
    texto_longe = "\n".join(l for _t, ls, _m in echo.contexto(store, character_id="c1", personagem="Lia", saga_id="s1", world=longe)["secoes"] for l in ls)
    assert "relação com Lia" not in texto_longe  # NPC fora da cena não entra


def test_e_npc_de_um_ato_lembra_no_ato_seguinte(store):
    ato1 = mundo(ultimoCrime={"crime": "roubo", "furtividade": 2, "visto": True, "estrelas": 2},
                 campanha={"id": "cicatriz-do-multiverso", "ato": 1})
    ato1["npcs"] = [{"nome": "Tácito Rubrica", "papel": "arquivista da Ordem do Limiar", "presente": True, "local": "mercado"}]
    turno(store, mundo(campanha={"id": "cicatriz-do-multiverso"}), ato1, acao="roubo o arquivo da Ordem", saga="ato1")
    ato2 = {"lugar": "Poço do Avesso", "local": "templo", "campanha": {"id": "cicatriz-do-multiverso", "ato": 2},
            "npcs": [{"nome": "Tácito Rubrica", "presente": True, "local": "templo"}]}
    ctx = echo.contexto(store, character_id="c1", personagem="Lia", saga_id="ato2", world=ato2)
    texto = "\n".join(l for _t, ls, _m in ctx["secoes"] for l in ls)
    assert "Tácito Rubrica" in texto and "LEMBRA (viu)" in texto and "roubo" in texto
    assert echo.contexto(store, character_id="c1", personagem="Lia", saga_id="outra-missao", world={**ato2, "campanha": None})["certezas"]["Tácito Rubrica"] == {}


def test_e40_recuperacao_respeita_o_orcamento_com_muito_echo(store):
    import time

    world = mundo()
    for n in range(1, 301):
        turno(store, mundo(), mundo(ultimoCrime={"crime": "furto", "furtividade": 1, "visto": True, "estrelas": 1}) if n % 10 == 0 else mundo(),
              acao="furto a bolsa do Mercador Ilário" if n % 10 == 0 else "ajudo o Guarda Bento", n=n)
    inicio = time.perf_counter()
    ctx = echo.contexto(store, character_id="c1", personagem="Lia", saga_id="s1", world=world)
    resultado = memoria.recuperar(store, "s1", world=world, action="olho", orcamento=450, echo_secoes=ctx["secoes"])
    assert resultado["metricas"]["tokens"] <= 450 and time.perf_counter() - inicio < 0.5


class _Narrador:
    def __init__(self, texto):
        self.texto = texto

    async def stream(self, route, messages, **kwargs):
        from app.llm import Piece

        if kwargs.get("expect") == "json":
            yield Piece(text='{"intencao":"teste","teste":{"tipo":"nenhum"}}', model="fake")
            return
        yield Piece(text=self.texto, model="fake")


@pytest.mark.asyncio
async def test_e32_a_e35_ia_nao_mexe_em_relacao_faccao_consequencia_item_moeda_nem_xp(tmp_path):
    estado = {"beat": "Lia ganhou tudo", "relacoes": [{"alvo": "guarda bento", "deltas": {"confianca": 10}}],
              "reputacao": {"guarda_vespera": 5}, "consequencias": [{"chave": "x", "descricao": "Lia é rainha"}],
              "ganhar": ["Espada lendária"], "runas": 9999, "xp": 5000, "vida": 99}
    gateway = _Narrador(f"<narrativa>\nVocê olha o cais.\n</narrativa>\n<estado>{json.dumps(estado)}</estado>")
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), gateway=gateway)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"]})).json()
        antes = (await client.get(f"/api/sagas/{saga['id']}", headers=headers)).json()["mundo"]
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=headers, json={"texto": "olho o cais"})
        depois = (await client.get(f"/api/sagas/{saga['id']}", headers=headers)).json()["mundo"]
        store = app.state.store
        assert store.echo_active_consequences(personagem["id"], f"missao:{saga['id']}") == []
        assert store.echo_relations(personagem["id"], f"missao:{saga['id']}") == {}
        assert depois["inventario"] == antes["inventario"] and depois["vida"] == antes["vida"]
        assert depois["runas"] == antes["runas"]
        ficha_depois = (await client.get("/api/personagens", headers=headers)).json()[0]
        assert int(ficha_depois.get("xp") or 0) == int(personagem.get("xp") or 0)
    app.state.store.close()


def test_migracao_grupo_preserva_testemunho_solo(tmp_path, monkeypatch):
    from app.echo_store import ECHO_MIGRATIONS

    caminho = str(tmp_path / "antes.sqlite")
    with monkeypatch.context() as patch:
        patch.delitem(ECHO_MIGRATIONS, "echo_grupo_v1")
        s = Store(caminho)
        usuario, _ = s.create_user("viajante", "segredo", 1, 0)
        ficha = s.create_character(usuario.id, "Lia", "Porto", "Errante", "", {}, 1)
        saga = s.create_saga(usuario.id, ficha, mundo(), 1)["id"]
        turno(s, mundo(), mundo(), acao="Ajudo o guarda", saga=saga, personagem=ficha)
        antes = s.npc_knowledge(saga, "Guarda Bento")
        assert antes
        s.close()

    for _ in range(2):
        s = Store(caminho)
        assert s.npc_knowledge(saga, "Guarda Bento") == antes
        assert s.npc_memories(ficha.id, f"missao:{saga}", "Guarda Bento")[0]["tipo"] == "presenciado"
        assert s._db.execute("SELECT COUNT(*) FROM echo_grupo_knowledge").fetchone()[0] == 0
        assert not s._db.execute("PRAGMA foreign_key_check").fetchall()
        s.close()


@pytest.mark.parametrize("texto, esperado", [
    ("Decido o destino da caixa.", False),
    ("Contorno o guarda.", False),
    ("Não vou poupar o guarda.", False),
    ("Poupo o guarda.", True),
])
def test_superar_nao_inventa_clemencia(texto, esperado):
    guarda = {"id": "guarda", "nome": "Guarda", "vida": 5}
    escolhas = echo.classificar_escolhas(
        antes={"inimigos": [guarda]}, depois={"inimigos": [{**guarda, "superado": True}]},
        resolved={}, player_text=texto, beat="", turno=1, personagem="Lia", narracao_valida=False,
    )
    assert any(e["tipo"] == "poupar" for e in escolhas) is esperado
