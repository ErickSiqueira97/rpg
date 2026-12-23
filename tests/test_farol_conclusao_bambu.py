"""O Farol conclui (relato do Bambu, 22/12, conta nova em produção).

Dois defeitos do MOTOR, que valem para todo roteiro:

1. Falar com o chefe só o superava se o narrador classificasse a ação como teste social. Com "sem teste" ou Intuição
   (o caso do Bambu), o motor nunca testava contra o chefe: "Falta: passar pelo Guardião" para sempre.
2. A escolha final marcada pelo narrador junto com a frase do jogador entrava no progresso, mas a missão não fechava:
   3/3 cumpridos e "ativa", sem XP, sem Diário final e sem o portão abrir.

Sem rede e sem IA: o motor puro e um ponta a ponta pela API com um narrador que nunca pede teste social."""

import json

import httpx
import pytest

from app import desfecho
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine import rng
from app.engine.chefe import abordagem_ao_chefe
from app.engine.npcs import _revelar, atores
from app.engine.prova import PROVA_ID
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.missions import CATALOG, STARTER, mission_by_id
from app.story import Character, apply_engine_updates, apply_patch, initial_world, validate_narrator_patch

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
SEM_PROGRESSO = {"testes": [], "inimigoCaiu": False}
SEM_TESTE = {"tipo": "nenhum", "intencao": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio"}
INTUICAO = {"tipo": "pericia", "intencao": "teste", "atributo": "percepcao", "pericia": "intuicao", "dificuldade": "medio"}
FRUTO = CATALOG["travessia-fruto-que-nao-apodrece"]
ATO_4 = mission_by_id("cicatriz-ato-4")
COM_ESCOLHA = [
    pytest.param(STARTER, "escolhaFinal", "Entrego a caixa a Maíra.", id="farol"),
    pytest.param(FRUTO, "destinoDosFrutos", "Enterro os frutos em Cinzário.", id="travessia-fruto"),
    pytest.param(ATO_4, "pactoComCinzario", "Prometo a Vesta que volto para ajudar Cinzário.", id="saga-ato-4"),
]


def _heroi():
    return Character("c", "u", "Luna Bambu", "Porto", "cacador", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _mundo(roteiro, *, chefe_vencido=True):
    """Tudo cumprido menos a decisão (e, se pedido, menos o chefe)."""
    world = initial_world(_heroi(), roteiro)
    for chave, _rotulo, tipo in roteiro.markers:
        if tipo == "narrativo" or (tipo == "inimigo" and chefe_vencido) or tipo == "fuga":
            world["progressoConclusao"][chave] = True
    if chefe_vencido:
        for inimigo in world.get("inimigos") or []:
            inimigo.update({"ativo": False, "superado": True})
    if isinstance(world.get("viagem"), dict):
        world["viagem"]["chegou"] = True
    return world


def _farol_no_guardiao():
    """O ponto do relato: causa descoberta (Elói Varela revelado), o Guardião é o passo da vez, de pé e fora da luta."""
    world = _mundo(STARTER, chefe_vencido=False)
    for ator in atores(world):
        if ator.get("marcoAoIdentificar") == "causaDescoberta":
            for pista in ator.get("pistas") or []:
                pista["revelada"] = True
            _revelar(world, ator, [], "pistas")  # como no jogo: o chefe passa a atender pelo nome real
    world["local"] = "Galeria da lanterna"
    assert _final(world)["nome"].startswith("Elói Varela")
    return world


def _final(world):
    return next(e for e in world["inimigos"] if e.get("final"))


def _turno(world, texto, patch=None, progresso=SEM_PROGRESSO):
    limpo, updates = validate_narrator_patch(world, dict(patch or {}), texto, progresso=progresso)
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    desfecho.atualizar(novo, world, updates)
    return novo


# --------------------------------------------------------------- defeito 2: a escolha marcada pelo narrador fecha


@pytest.mark.parametrize("roteiro,marco,decisao", COM_ESCOLHA)
def test_escolha_final_marcada_pelo_narrador_conclui(roteiro, marco, decisao):
    """O narrador faz o que o prompt pede (marca o marco final) e o jogador disse a decisão: a missão fecha."""
    novo = _turno(_mundo(roteiro), decisao, {"marcos": {marco: "decidiu"}, "beat": "A decisão está tomada"})
    assert novo["progressoConclusao"][marco] == decisao  # a frase do jogador, não a da IA
    assert novo["objetivoStatus"] == "concluida" and novo["recompensaElegivel"] is True


def test_narrador_marcando_a_escolha_sem_a_decisao_dita_nao_conclui():
    novo = _turno(_mundo(STARTER), "Olho a caixa nas minhas mãos.", {"marcos": {"escolhaFinal": "entregou"}})
    assert novo["objetivoStatus"] == "ativa" and not novo["progressoConclusao"]["escolhaFinal"]


def test_escolha_marcada_pelo_narrador_antes_do_chefe_nao_vale():
    """Com o Guardião de pé, nem a marca do narrador nem a frase do jogador decidem o destino da caixa."""
    novo = _turno(_farol_no_guardiao(), "Entrego a caixa a Elói Varela.", {"marcos": {"escolhaFinal": "entregou"}})
    assert novo["objetivoStatus"] == "ativa" and not novo["progressoConclusao"]["escolhaFinal"]


def test_mundo_ja_preso_em_tres_de_tres_fecha_no_proximo_turno():
    """Saves gravados antes do conserto: tudo cumprido e "ativa". O turno seguinte fecha e paga."""
    world = _mundo(STARTER)
    world["progressoConclusao"]["escolhaFinal"] = "Entrego a caixa a Elói Varela."
    assert world["objetivoStatus"] == "ativa"
    novo = _turno(world, "Olho a luz azul.")
    assert novo["objetivoStatus"] == "concluida" and novo["recompensaElegivel"] is True
    assert novo["progressoConclusao"]["escolhaFinal"] == "Entrego a caixa a Elói Varela."


def test_missao_com_algo_pendente_nao_fecha_pela_recuperacao():
    world = _mundo(STARTER)
    assert _turno(world, "Olho a luz azul.")["objetivoStatus"] == "ativa"


# --------------------------------------------------------------- defeito 1: falar com o chefe é a tentativa


@pytest.mark.parametrize("intent", [SEM_TESTE, INTUICAO], ids=["sem-teste", "intuicao"])
@pytest.mark.parametrize("texto", [
    "Falo com Elói Varela e peço que me deixe passar.",
    "Converso com o Guardião sobre a luz azul.",
    "Chamo Elói Varela pelo nome e peço passagem.",
    "Tento convencer o Guardião a me deixar subir.",
])
def test_abordagem_ao_chefe_vira_o_teste_social(intent, texto):
    novo = abordagem_ao_chefe(_farol_no_guardiao(), texto, dict(intent))
    assert novo["tipo"] == "pericia" and novo["pericia"] == "persuasao"
    assert novo["corrigido"] == "conversa_com_o_chefe"


def test_mentir_e_ameacar_o_chefe_escolhem_a_pericia():
    world = _farol_no_guardiao()
    assert abordagem_ao_chefe(world, "Falo com o Guardião e minto que sou da Guilda.", dict(SEM_TESTE))["pericia"] == "enganacao"
    assert abordagem_ao_chefe(world, "Falo com o Guardião e ameaço chamar a guarda.", dict(SEM_TESTE))["pericia"] == "intimidacao"


@pytest.mark.parametrize("texto", [
    "Falo com Elói Varela: por que acendeu a luz?",       # pergunta
    "Examino o Guardião de longe.",                       # exame
    "Converso com Maíra sobre o Guardião.",               # outra pessoa da cena
    "Tento passar pelo Guardião sem ser visto, me escondendo na névoa.",  # esconderijo
    "Sigo para Galeria da lanterna para passar pelo Guardião.",           # o botão de viagem
])
def test_o_que_nao_e_conversa_com_o_chefe_fica_como_esta(texto):
    world = _farol_no_guardiao()
    world["npcs"] = [{"nome": "Maíra", "papel": "dona da caixa", "chegou": True}]
    assert abordagem_ao_chefe(world, texto, dict(SEM_TESTE)) == SEM_TESTE


def test_abordagem_so_quando_o_chefe_e_o_passo_da_vez():
    """Com a investigação ainda aberta, conversar com o Guardião segue com o narrador (não puxa a luta cedo)."""
    world = _mundo(STARTER, chefe_vencido=False)
    world["progressoConclusao"]["causaDescoberta"] = False
    assert abordagem_ao_chefe(world, "Falo com o Guardião e peço passagem.", dict(SEM_TESTE)) == SEM_TESTE


def test_abordagem_nao_mexe_em_teste_social_nem_na_luta():
    world = _farol_no_guardiao()
    social = {**SEM_TESTE, "tipo": "pericia", "pericia": "persuasao", "atributo": "essencia"}
    assert abordagem_ao_chefe(world, "Falo com Elói Varela.", dict(social)) == social
    for inimigo in world["inimigos"]:
        inimigo["ativo"] = True
    assert abordagem_ao_chefe(world, "Falo com Elói Varela.", dict(SEM_TESTE)) == SEM_TESTE


def test_dica_do_guardiao_diz_como_passar():
    dica = desfecho.dica_do_marco(_farol_no_guardiao())
    assert dica.startswith("Falta: passar pelo Guardião, em Galeria da lanterna.")
    assert "Fale com Elói Varela cara a cara" in dica and "luta" in dica
    world = _farol_no_guardiao()
    for ator in atores(world):
        ator["revelado"] = False
    assert "Guardião" in desfecho.dica_do_marco(world) and "20 natural" in desfecho.dica_do_marco(world)  # sem o segredo, a regra de sempre


# --------------------------------------------------------------- ponta a ponta: o roteiro do Bambu pela API


def _acao_do_jogador(messages):
    texto = messages[-1].get("content") or ""
    return texto.rsplit("AÇÃO", 1)[-1].lower() if "AÇÃO" in texto else texto.lower()


# Um narrador que NUNCA pede teste social (o pior caso do relato) e marca a escolha final como o prompt manda.
PASSOS = [
    ("socorro o guarda", {"tipo": "pericia", "atributo": "forca", "pericia": "atletismo", "dificuldade": "facil"}, {}),
    ("entrego a caixa", None, {"marcos": {"escolhaFinal": "entregou a caixa a Elói"}}),
    ("examino o símbolo", {"tipo": "pericia", "atributo": "intelecto", "pericia": "investigacao", "dificuldade": "medio"}, {}),
    ("pegadas", {"tipo": "pericia", "atributo": "percepcao", "pericia": "percepcao", "dificuldade": "medio"}, {}),
    ("tento passar pelo guardião", {"tipo": "pericia", "atributo": "percepcao", "pericia": "intuicao", "dificuldade": "medio"}, {}),
]


class NarradorDoBambu(FakeGateway):
    async def stream(self, route, messages, *, expect="prose", temperature=None):
        self.calls.append((route, messages))
        acao = _acao_do_jogador(messages)
        teste, estado = next(((t, e) for chave, t, e in PASSOS if chave in acao), (None, {}))
        teste = {**(teste or {"tipo": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio"}), "vantagem": "nenhuma"}
        cena = "A névoa se move sobre o farol."
        if expect == "json":
            com = teste["tipo"] != "nenhum"
            yield Piece(text=json.dumps({
                "intencao": "agir", "teste": teste, "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                "ganchos": {"sucesso": "", "falha": ""},
                "narrativa": {"cena": "" if com else cena, "sucesso": cena if com else "", "falha": cena if com else ""},
                "estado": {"beat": cena, **estado}}, ensure_ascii=False), model="fake")
            return
        yield Piece(text=f"<narrativa>\n{cena}\n</narrativa>\n<estado>\n{json.dumps({'beat': cena, **estado}, ensure_ascii=False)}\n</estado>",
                    model="fake")


@pytest.fixture
def d20_em_15(monkeypatch):
    """Todo d20 sai 15: passa as CDs do Farol (10 a 13) sem o 20 natural que convence o chefe sozinho."""
    original = rng._Gerador.randint

    def quinze(self, a, b):
        valor = original(self, a, b)
        if (a, b) != (1, 20):
            return valor
        registro = rng._REGISTRO.get()
        if registro:
            registro[-1]["valor"] = 15
        return 15

    monkeypatch.setattr(rng._Gerador, "randint", quinze)


@pytest.mark.guilda  # o portão do jogador novo ligado, como em produção
@pytest.mark.asyncio
async def test_roteiro_do_bambu_conclui_paga_grava_o_diario_e_abre_a_prova(tmp_path, d20_em_15):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorDoBambu()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "bambu_local", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Luna Bambu", "origem": "Porto", "arquetipo": "Errante", "conceito": "devota da Via da Fé",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        quadro = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]
        assert [m["id"] for m in quadro if m.get("liberada")] == [STARTER.id]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": STARTER.id})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(corpo):
            r = await client.post(url, headers=h, json=corpo)
            assert r.status_code == 200, r.text
            return r.json()["mundo"]

        def seguir(mundo):
            return next(n["acao"]["texto"] for n in mundo["mapa"]["nos"] if (n.get("acao") or {}).get("tipo") == "seguir")

        mundo = await agir({"abertura": True})
        mundo = await agir({"texto": "Desço nas pedras e socorro o guarda preso."})
        mundo = await agir({"texto": "Examino o símbolo riscado no poste."})
        mundo = await agir({"texto": seguir(mundo)})
        mundo = await agir({"texto": "Olho as pegadas nos degraus."})
        assert mundo["progressoConclusao"]["causaDescoberta"] is True
        assert mundo["dicaPendente"]["marco"] == "guardiaoDerrotado"
        assert "Fale com Elói Varela cara a cara" in mundo["dicaPendente"]["texto"]
        mundo = await agir({"texto": seguir(mundo)})
        assert mundo["local"] == "Galeria da lanterna" and not mundo["progressoConclusao"]["guardiaoDerrotado"]
        mundo = await agir({"texto": "Tento passar pelo Guardião."})  # Intuição: ler o Guardião não o supera
        assert not mundo["progressoConclusao"]["guardiaoDerrotado"]

        # O relato: falar com Elói sem o narrador pedir teste. Agora é a tentativa de convencê-lo (CD 13 pelo segredo).
        mundo = await agir({"texto": "Falo com Elói Varela e peço que me deixe passar."})
        assert mundo["progressoConclusao"]["guardiaoDerrotado"] is True
        assert "Persuasão" in " ".join(mundo["ultimaLinhas"])

        mundo = await agir({"texto": "Entrego a caixa a Elói Varela."})
        assert mundo["objetivoStatus"] == "concluida" and mundo["xpPago"] is True
        assert mundo["progressoConclusao"]["escolhaFinal"] == "Entrego a caixa a Elói Varela."
        assert any("Runas" in str(linha) for linha in mundo.get("ganhosDaConclusao") or [])

        # Diário final: a decisão gravada no Diário da Guilda do herói.
        store = app.state.store
        heroi = store.get_character(store.user_by_username("bambu_local").id, pid)
        from app import diario_guilda

        diario = [e["texto"] for e in diario_guilda.ler(store, character_id=pid, saga_id=saga["id"], world=mundo)]
        assert any(t.startswith("Destino da caixa decidido: Entrego a caixa") for t in diario), diario

        # O portão abre: a Prova da Guilda é a sugerida e a única liberada.
        assert STARTER.id in json.dumps(heroi.sheet.get("guilda") or {}, ensure_ascii=False)
        quadro = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]
        assert quadro[0]["id"] == PROVA_ID and quadro[0]["sugerida"] is True
        assert [m["id"] for m in quadro if m.get("liberada")] == [PROVA_ID]
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": PROVA_ID})
        assert r.status_code == 200, r.text
    app.state.store.close()
