"""Relato do Rizzo (23/12, missão do Krampus): "Falar com Gerlo Cardo, o lenhador-guia" virou sugestão sem a narração
nunca ter citado o Gerlo. Sugestão só cita quem o jogador já leu (app/engine/apresentacao.py), em qualquer missão."""

import json

import httpx
import pytest

from app import llm_fake
from app.config import Settings
from app.engine import npcs
from app.engine.acao_fontes import opcoes_de_repeticao
from app.engine.apresentacao import citado, recuperar, registrar
from app.engine.npcs import mundo_publico
from app.factory import create_app
from app.llm_respostas import Piece
from app.mapas import PONTO_NEUTRO
from app.missions import SAL, mission_by_id
from app.pontos import atualizar as atualizar_pontos
from app.pontos import texto_do_rumo
from app.story import initial_world
from tests import test_bug01_campanha_conclui as base
from tests.test_abertura_e_presenca import SHEET
from tests.test_ajustes_origem_admin_cd_marcos import _hero
from tests.test_bug01_campanha_conclui import mesa2  # noqa: F401

KRAMPUS = "longa-geada-de-vau-das-candeias"
GERLO = "Gerlo Cardo, o lenhador-guia"
SEM_GERLO = "A bruma desce da serra e engole a orla do bosque. Um lenhador passou por aqui faz pouco."
COM_GERLO = "Gerlo ergue o lampião e acena para você."


def _sugeriveis(publico: dict) -> list[str]:
    """O mesmo filtro da tela (static/app.js e static/grupo-ferramentas.js)."""
    return [n["nome"] for n in publico.get("npcs") or [] if n.get("presente") is not False and n.get("apresentado") is not False]


def _mundo(roteiro=KRAMPUS, local="Campo de neve funda"):
    world = initial_world(_hero(), mission_by_id(roteiro))
    world["local"] = local
    return world


# --------------------------------------------------------------------------- as duas portas de entrada


def test_ator_do_cadastro_no_lugar_so_vira_sugestao_depois_de_apresentado():
    world = _mundo()
    registrar(world, SEM_GERLO)
    assert GERLO not in _sugeriveis(mundo_publico(world))
    registrar(world, COM_GERLO)
    assert GERLO in _sugeriveis(mundo_publico(world))
    registrar(world, "A neve volta a cair.")  # quem foi apresentado não deixa de ser
    assert GERLO in _sugeriveis(mundo_publico(world))


def test_npc_que_o_narrador_so_listou_no_estado_nao_vira_sugestao():
    world = _mundo(local="Orla do bosque na bruma")  # o lugar do relato: fora dos locais do Gerlo no cadastro
    world["npcs"] = [{"nome": GERLO, "presente": True}]
    registrar(world, SEM_GERLO)
    assert _sugeriveis(mundo_publico(world)) == []
    registrar(world, COM_GERLO)
    assert _sugeriveis(mundo_publico(world)) == [GERLO]


def test_vale_para_outra_missao_com_npc_sem_nome_proprio():
    world = initial_world(_hero(), SAL)
    world["local"] = "Armazém de sal"
    registrar(world, "Um homem empilha sacas no fundo do armazém.")
    assert "Homem de capa encerada" not in _sugeriveis(mundo_publico(world))
    registrar(world, "Um homem de capa encerada observa você.")
    assert "Homem de capa encerada" in _sugeriveis(mundo_publico(world))


# --------------------------------------------------------------------------- as outras sugestões


def test_pedir_ajuda_e_rumo_tambem_esperam_a_apresentacao():
    world = _mundo()
    assert not any("Gerlo" in o["rotulo"] for o in opcoes_de_repeticao(world, {}))
    assert "Gerlo" not in texto_do_rumo(world)
    registrar(world, COM_GERLO)
    assert opcoes_de_repeticao(world, {})[0]["rotulo"] == f"Pedir ajuda a {GERLO}"
    assert "Gerlo" in texto_do_rumo(world)


# --------------------------------------------------------------------------- o mapa da missão


def _mapa(publico: dict) -> tuple[list[str], list[str]]:
    """(quem o mapa lista nos pontos, os títulos dos pontos de interesse)."""
    nos = publico["mapa"]["nos"]
    return [p["nome"] for n in nos for p in n["npcs"]], [n["titulo"] for n in nos if n["tipo"] == "ponto"]


def test_mapa_so_lista_quem_a_narracao_apresentou():
    world = _mundo(local="Orla do bosque na bruma")
    world["npcs"] = [{"nome": GERLO, "papel": "lenhador", "presente": True}]
    registrar(world, SEM_GERLO)
    assert _mapa(mundo_publico(world))[0] == []
    assert "Gerlo" not in json.dumps(mundo_publico(world)["mapa"], ensure_ascii=False)
    registrar(world, COM_GERLO)
    assert _mapa(mundo_publico(world))[0] == [GERLO]


def test_ponto_de_interesse_no_mapa_fica_sem_o_nome_ate_a_apresentacao():
    world = _mundo()
    atualizar_pontos(world, _mundo(local="Casa das candeias"), "Sigo em frente.")
    registrar(world, SEM_GERLO)
    titulos = _mapa(mundo_publico(world))[1]
    assert titulos and set(titulos) == {PONTO_NEUTRO}  # o ponto segue no mapa; só o nome espera
    registrar(world, COM_GERLO)
    depois = _mapa(mundo_publico(world))[1]
    assert len(depois) == len(titulos) and all(t.startswith("Gerlo Cardo: ") for t in depois)


def test_ponto_declarado_com_pessoa_fora_do_cadastro_e_ponto_de_lugar():
    """A Dalva não é ator nem está na lista de NPCs: só existe no rótulo do ponto."""
    world = initial_world(_hero(), mission_by_id("contrato-horto-borrado"))
    world["pontos"] = {"dalva": "visto", "canteiros": "visto"}
    registrar(world, "Os canteiros estão roídos em faixa.")
    assert sorted(_mapa(mundo_publico(world))[1]) == [PONTO_NEUTRO, "Os canteiros roídos em faixa"]
    registrar(world, "Dalva limpa as mãos no avental.")
    assert "Dalva Gamboge: uma conversa" in _mapa(mundo_publico(world))[1]


# --------------------------------------------------------------------------- nomes


@pytest.mark.parametrize(("nome", "texto", "esperado"), [
    (GERLO, "O lenhador-guia espera na porta.", False),  # o jogador ainda não leu este nome
    (GERLO, "— Vamos — diz Gerlo.", True),
    ("Íris Vernis", "Sépia Vernis vira o rosto.", False),  # o sobrenome é das duas
    ("Tenente Vera Liga, do tubo de voz", "O tenente liga o motor.", False),
    ("Tenente Vera Liga, do tubo de voz", "Vera liga o motor.", True),
    ("escrivão da Guilda de pena atrás da orelha", "O escrivão ergue os olhos.", True),
    ("Homem de luvas cinza", "Um homem passa. As luvas estão no chão.", False),
    ("Maíra", "Maira acena.", True),
])
def test_citado(nome, texto, esperado):
    assert citado(nome, texto) is esperado


def test_revelacao_nao_apaga_a_apresentacao():
    world = _mundo("farol-de-vespera", "Topo do farol")
    ator = npcs.atores(world)[0]
    world["npcs"] = [{"nome": ator["nomePublico"], "presente": True}]
    registrar(world, "O Guardião do Farol barra a escada.")
    npcs._revelar(world, ator, [], "pistas")
    npcs.sincronizar(world)
    assert world["npcs"][0]["nome"] == "Elói Varela"
    assert mundo_publico(world)["npcs"][0]["apresentado"] is True


def test_missao_salva_antes_do_registro_rele_o_que_ja_foi_narrado():
    world = _mundo()
    recuperar(world, [SEM_GERLO, COM_GERLO])
    assert GERLO in _sugeriveis(mundo_publico(world))
    assert "apresentados" not in mundo_publico(world)


# --------------------------------------------------------------------------- o turno inteiro, pela API


@pytest.mark.asyncio
async def test_turno_solo_do_relato(tmp_path, monkeypatch):
    prosa = {"texto": SEM_GERLO}
    lista = [{"nome": GERLO, "papel": "lenhador"}]
    unica = llm_fake.fake_unica

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        """A abertura vem em prosa com <estado>; os turnos, na chamada única (a decisão e a cena no mesmo JSON)."""
        if expect == "json":
            resposta = json.loads(unica(messages))
            resposta["narrativa"]["cena"] = prosa["texto"]
            resposta["estado"]["npcs"] = lista
            yield Piece(text=json.dumps(resposta), model="fake")
            return
        estado = json.dumps({"beat": "A cena avança.", "npcs": lista})
        yield Piece(text=f"<narrativa>\n{prosa['texto']}\n</narrativa>\n<estado>\n{estado}\n</estado>", model="fake")

    monkeypatch.setattr(llm_fake.FakeGateway, "stream", stream)
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "rizzo", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        heroi = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": "Zolo"})).json()
        criada = await client.post("/api/sagas", headers=h, json={"personagemId": heroi["id"], "roteiroId": KRAMPUS})
        assert criada.status_code < 300, criada.text
        url = f"/api/sagas/{criada.json()['id']}"

        async def turno(corpo):
            r = await client.post(f"{url}/turnos", headers=h, json=corpo)
            assert r.status_code == 200, r.text
            return r.json()["mundo"]

        mundo = await turno({"abertura": True})
        assert [n["nome"] for n in mundo["npcs"]] == [GERLO]  # o motor tem o NPC...
        assert _sugeriveis(mundo) == [] == _mapa(mundo)[0]  # ...mas o jogador nunca leu sobre ele
        assert _sugeriveis((await client.get(url, headers=h)).json()["mundo"]) == []
        prosa["texto"] = "A neve volta a cair sobre a trilha."
        assert _sugeriveis(await turno({"texto": "Espero o vento baixar."})) == []
        prosa["texto"] = COM_GERLO
        mundo = await turno({"texto": "Olho em volta com calma."})
        assert _sugeriveis(mundo) == [GERLO] == _mapa(mundo)[0]

        # Missão salva antes do registro: a recarga relê o histórico.
        store = app.state.store
        salvo = json.loads(store._db.execute("SELECT world_json FROM sagas").fetchone()["world_json"])
        salvo.pop("apresentados")
        store._db.execute("UPDATE sagas SET world_json = ?", (json.dumps(salvo),))
        assert _sugeriveis((await client.get(url, headers=h)).json()["mundo"]) == [GERLO]
    app.state.store.close()


@pytest.mark.asyncio
async def test_rodada_da_mesa_em_grupo(mesa2, monkeypatch):  # noqa: F811
    client, p, _app = mesa2
    prosa = {"texto": "O mar bate no casco."}
    estado = json.dumps({"beat": "A praia.", "npcs": [{"nome": "Dona Ilda", "papel": "catadora"}]})
    monkeypatch.setattr(base, "_narracao", lambda blob: f"<narrativa>\n{prosa['texto']}\n</narrativa>\n<estado>\n{estado}\n</estado>")
    gid = (await client.post("/api/grupos", headers=p["rizzo"]["h"], json={
        "historiaId": "grupo-corvo-marinho", "personagemId": p["rizzo"]["c"], "convidados": ["sasa"]})).json()["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p["rizzo"]["h"], json={"personagemId": p["rizzo"]["c"]})
    await client.post(f"/api/grupos/{gid}/aceitar", headers=p["sasa"]["h"], json={"personagemId": p["sasa"]["c"]})
    await client.post(f"/api/grupos/{gid}/iniciar", headers=p["rizzo"]["h"])
    prosa["texto"] = "A maré recua devagar."
    d = await base._rodada(client, p, gid, "Olho em volta", "Olho em volta")
    assert "Dona Ilda" in [n["nome"] for n in d["meuMundo"]["npcs"]] and "Dona Ilda" not in _sugeriveis(d["meuMundo"])
    assert _mapa(d["meuMundo"])[0] == []
    prosa["texto"] = "Dona Ilda acena da areia."
    d = await base._rodada(client, p, gid, "Escuto o vento", "Escuto o vento")
    assert "Dona Ilda" in _sugeriveis(d["meuMundo"]) and _mapa(d["meuMundo"])[0] == ["Dona Ilda"]


# --------------------------------------------------------------------------- cartão 159: a escolha consequente (Ideias)
# Sol, auditoria 141: no livro-caixa, as Ideias já ofereciam "Proteger Tico / Contar a Odete" antes de a narração
# apresentar Tico e Odete. A escolha só vira chip depois que o jogador LEU quem ela nomeia. A linha "⚖️ Escolha:" do
# motor é cena (entra no topo do texto do turno e apresenta Tico e Odete), então ela sai na abertura, como sempre
# saiu (item 18), e é a leitura dela que libera os chips. O texto livre do jogador segue reconhecido.

CENA_DO_TICO = "Tico, o aprendiz, puxa sua manga: não conte à mestra Odete que ele deixou o cofre aberto."


def _rotulos(world):
    aberta = mundo_publico(world).get("escolhaAberta")
    return [o["rotulo"] for o in aberta["opcoes"]] if aberta else []


def test_escolha_do_livro_caixa_so_vira_ideia_depois_que_a_cena_apresenta_tico_e_odete():
    from app import escolhas

    world = _mundo(SAL.id, local="Sala da Guilda do Sal")
    # Antes de qualquer texto (a tela da missão, antes da abertura): nenhum chip nomeia Tico nem Odete.
    assert _rotulos(world) == []
    assert "Tico" in escolhas.linha_para_o_narrador(world)  # o narrador recebe a escolha para montar a cena
    # Só a Odete apresentada ainda não basta: o chip nomeia os dois.
    registrar(world, "Na sala da Guilda do Sal, a mestra Odete Varra conta o roubo do livro-caixa.")
    assert _rotulos(world) == []
    # A abertura: o motor oferece a linha, e ela própria apresenta quem nomeia ("Tico, o aprendiz", "mestra Odete").
    linha = escolhas.registrar(world, "", abertura=True)
    assert linha[0].startswith("⚖️ Escolha: Tico, o aprendiz") and world["escolhaOferecida"] == 0
    # Até o jogador ler o turno, o chip segue fora; lida a linha, as Ideias podem nomear.
    assert _rotulos(world) == []
    registrar(world, *linha)
    assert _rotulos(world) == ["Proteger Tico", "Contar a Odete"]


def test_escolha_do_livro_caixa_a_linha_da_abertura_apresenta_mesmo_sem_narrador_que_cite_tico():
    """Correção do #572: a linha esperava a narração citar Tico, e a narração curta/de reserva nunca citava — a escolha
    nunca abria (IndexError no A03, escolhaAberta None na investigação do zero). A linha é a apresentação."""
    from app import escolhas

    world = _mundo(SAL.id, local="Sala da Guilda do Sal")
    linhas = escolhas.registrar(world, "", abertura=True)
    assert _rotulos(world) == []
    registrar(world, "\n".join([*linhas, "", "Observa."]))  # o texto do turno: linhas do motor no topo + prosa curta
    assert _rotulos(world) == ["Proteger Tico", "Contar a Odete"]


def test_escolha_escrita_a_mao_vale_antes_da_cena():
    from app import escolhas

    world = _mundo(SAL.id, local="Sala da Guilda do Sal")
    escolhas.registrar(world, "", abertura=True)
    linhas = escolhas.registrar(world, "Prometo a Tico que não conto nada à mestra Odete.")
    assert linhas[0] == "⚖️ Escolha feita: Guardou o segredo de Tico."


def _texto(escolha):
    return " ".join([escolha["pergunta"], *[t for o in escolha["opcoes"] for t in (o["rotulo"], o["texto"])]])


def _nomes_proprios(texto):
    """Palavras com maiúscula fora do começo da frase: o que pode ser uma pessoa."""
    import re

    return {p for frase in re.split(r"(?<=[.!?])\s+", texto) for p in re.findall(r"[\wÀ-ú'-]+", frase)[1:] if p[:1].isupper()}


# Maiúsculas que são lugar, bando ou coisa, não gente: podem aparecer na escolha antes da cena.
NAO_SAO_GENTE = {"Viaduto", "Engrenagens", "Caçada", "Docas", "Metrônomo", "Pedrasul", "Véspera", "Capitã", "Mãe",
                 "Estrada", "Velha", "Salteadores", "Bando", "Ponteiros", "Soltos", "Aquarela", "Borradores", "Ladeira",
                 "Cinzário", "Rescaldo", "Saqueadores", "Avesso", "Corda", "Torta", "Voz", "Desfiador", "Mascarado"}


def _na_vez_da_escolha(roteiro):
    from app import escolhas
    from app.story_progresso import mission_markers

    world = initial_world(_hero(), mission_by_id(roteiro))
    marco = (escolhas.da_missao(world) or {}).get("marco")
    for m in mission_markers(world):
        if m["id"] == marco:
            break
        if marco:
            world["progressoConclusao"][m["id"]] = True
    return world


def test_nenhuma_escolha_nomeia_alguem_na_tela_antes_da_cena_e_todas_voltam_depois():
    """A varredura do cartão 159: toda escolha consequente que nomeia alguém (declarado em ``pessoas`` ou NPC
    cadastrado) fica fora da tela até a narração apresentar a cena, e volta inteira depois dela."""
    from app import escolhas
    from app.engine.apresentacao import cita_desconhecido
    from app.escolhas_dados import ESCOLHAS

    nomeiam = 0
    for roteiro, escolha in ESCOLHAS.items():
        texto = _texto(escolha)
        pedacos = [escolha["pergunta"], *[t for o in escolha["opcoes"] for t in (o["rotulo"], o["texto"])]]
        sobra = set().union(*map(_nomes_proprios, pedacos)) - NAO_SAO_GENTE - {
            p for nome in escolha.get("pessoas") or () for p in nome.split()}
        world = _na_vez_da_escolha(roteiro)
        assert escolhas.disponivel(world), roteiro
        # Maiúscula nova que não é lugar precisa ser declarada em ``pessoas`` ou ser um NPC cadastrado da missão.
        assert not sobra or cita_desconhecido(world, " ".join(sobra)), (roteiro, sobra)
        if not (escolha.get("pessoas") or cita_desconhecido(world, texto)):
            assert escolhas.aberta(world), roteiro  # sem ninguém nomeado, a escolha segue na tela desde o começo
            continue
        nomeiam += 1
        assert mundo_publico(world).get("escolhaAberta") is None, roteiro
        linha = escolhas.registrar(world, "", abertura=not escolha.get("marco"))
        assert linha and linha[0].startswith("⚖️ Escolha: "), roteiro  # a linha do motor sai: ela é cena
        assert mundo_publico(world).get("escolhaAberta") is None, roteiro  # o chip espera o jogador ler
        # A linha só apresenta quem a pergunta nomeia: o chip não pode ficar livre por um nome que só ele diz.
        registrar(world, *linha)
        if escolhas.aberta(world):
            assert not cita_desconhecido(world, texto), roteiro
        registrar(world, texto)  # a narração monta a cena da escolha
        assert escolhas.aberta(world), roteiro
    assert nomeiam >= 19
