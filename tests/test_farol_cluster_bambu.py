"""Cluster do Farol (reteste do Bambu, 22/12 15:11–15:22, NO-GO de novo com o #421 no ar).

O defeito mora na fronteira motor × classificação do narrador × combate: cada item roda com o narrador classificando
a mesma ação de jeitos diferentes (social, intuição, percepção, combate, sem teste). Sem rede e sem IA: o motor puro
com o d20 travado e, onde o relato pede, a API inteira com um narrador roteirizado.

1. Marcos que não avançam: a pista sai pelo ponto citado, não pela perícia; "sem teste" num ponto pede o teste; o
   Guardião segue barrando a passagem (na tela e para o narrador).
2. Conversa que falha vira luta pela iniciativa rolada: empate ou herói na frente, a vez é do herói; o golpe do chefe
   sai na mesa como "Ataque de <chefe>", nunca "Seu ataque".
"""

import json

import httpx
import pytest

from app import desfecho
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine import rng
from app.engine.npcs import _revelar, atores
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.missions import STARTER
from app.story import Character, initial_world

ATTRS = {"forca": 13, "agilidade": 10, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 15}


def _p(pericia, atributo, dificuldade="medio"):
    return {"tipo": "pericia", "intencao": "teste", "atributo": atributo, "pericia": pericia, "dificuldade": dificuldade,
            "vantagem": "nenhuma"}


SEM_TESTE = {"tipo": "nenhum", "intencao": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio",
             "vantagem": "nenhuma"}
INVESTIGACAO = _p("investigacao", "intelecto")
PERCEPCAO = _p("percepcao", "percepcao")
INTUICAO = _p("intuicao", "percepcao")
PERSUASAO = _p("persuasao", "essencia")
OLHAR = [pytest.param(INVESTIGACAO, id="investigacao"), pytest.param(PERCEPCAO, id="percepcao"),
         pytest.param(INTUICAO, id="intuicao"), pytest.param(SEM_TESTE, id="sem-teste")]


def _heroina(classe="devoto", via="fe"):
    sheet = ensure_level_one_marks(blank_sheet(classe, ATTRS))
    sheet.update({"viaId": via, "corpo": "feminino"})
    return Character("c", "u", "Luna Bambu", "Porto", "Devoto", "", dict(ATTRS), sheet)


@pytest.fixture
def d20(monkeypatch):
    """d20(valor) ou d20([v1, v2, ...]): o d20 sai o valor (a fila, um por dado; vazia, o último). Outros dados: o
    máximo. Sem 20 nem 1 por padrão: o crítico solta pista extra e esconderia o defeito."""
    estado = {"fila": [15]}
    original = rng._Gerador.randint

    def travado(self, a, b):
        original(self, a, b)
        if (a, b) == (1, 20):
            fila = estado["fila"]
            valor = fila.pop(0) if len(fila) > 1 else fila[0]
        else:
            valor = b
        registro = rng._REGISTRO.get()
        if registro and a == 1:
            registro[-1]["valor"] = int(valor)
        return valor

    monkeypatch.setattr(rng._Gerador, "randint", travado)
    return lambda valor: estado.update(fila=list(valor) if isinstance(valor, list) else [valor])


def _agir(world, texto, intent, heroi=None, seed="s"):
    return resolve_action(character=heroi or _heroina(), world=world, action=texto, intent=dict(intent), seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def _guardiao(world):
    return next(e for e in world["inimigos"] if e.get("final"))


def _reveladas(world):
    return {p["id"] for a in atores(world) for p in a.get("pistas") or [] if p.get("revelada")}


def _no_cais():
    world = initial_world(_heroina(), STARTER)
    world["local"] = "Cais de Véspera"
    return world


def _na_galeria(revelado=True):
    """Causa descoberta (Elói revelado), o Guardião é o passo da vez, de pé e fora da luta, na galeria."""
    world = initial_world(_heroina(), STARTER)
    world["progressoConclusao"]["causaDescoberta"] = True
    if revelado:
        for ator in atores(world):
            for pista in ator.get("pistas") or []:
                pista["revelada"] = True
            _revelar(world, ator, [], "pistas")
    world["local"] = "Galeria da lanterna"
    return world


# ======================================================================== item 1: marcos que não avançam


@pytest.mark.parametrize("intent", OLHAR)
def test_investigar_o_poste_solta_o_selo_seja_qual_for_a_classificacao(d20, intent):
    """O relato do recomeço: socorro e investigação, e o Mapa seguia 0/3. Classificado como Percepção ou Intuição, o
    exame do poste caía em "observar" e soltava as pistas de outros pontos (as pegadas da escadaria, ainda no cais);
    "sem teste" não rolava nada. O ponto citado decide a pista."""
    d20(15)
    res = _agir(_no_cais(), "Investigo o símbolo riscado no poste do cais.", intent)
    assert res["rolagem"] and res["rolagem"]["resultado"] == "sucesso", res["linhas"]
    assert _reveladas(res["mundo"]) == {"selo"}, res["linhas"]


@pytest.mark.parametrize("intent", OLHAR)
def test_pegadas_so_na_escadaria_e_pela_pista_delas(d20, intent):
    d20(15)
    world = initial_world(_heroina(), STARTER)
    world["local"] = "Escadaria do farol"
    res = _agir(world, "Examino as pegadas nos degraus.", intent)
    assert _reveladas(res["mundo"]) == {"pegadas"}, res["linhas"]


def test_o_verbo_do_jogador_vence_a_pericia_de_olhar_do_narrador():
    from app.engine.npcs import metodo_principal

    assert metodo_principal("investigo o simbolo", PERCEPCAO) == "investigar"
    assert metodo_principal("observo a figura de longe", INVESTIGACAO) == "observar"
    assert metodo_principal("olho as pegadas", INVESTIGACAO) == "arredores"
    # Sem verbo de olhar no texto, segue a perícia; conversa e furtividade ficam como eram.
    assert metodo_principal("o que tem ali", PERCEPCAO) == "observar"
    assert metodo_principal("converso com o guardiao", INTUICAO) == "conversar"


def test_pergunta_e_combate_nao_viram_teste_do_ponto():
    from app.pontos import teste_do_ponto

    world = _no_cais()
    assert teste_do_ponto(world, "Investigo o poste?", dict(SEM_TESTE)) == SEM_TESTE
    # Gesto social que cita a caixa não é exame (test_ajustes_origem_admin_cd_marcos segue valendo).
    assert teste_do_ponto(world, "Mostro a caixa ao guardião e peço passagem.", dict(SEM_TESTE)) == SEM_TESTE
    _guardiao(world)["ativo"] = True
    assert teste_do_ponto(world, "Investigo o poste.", dict(SEM_TESTE)) == SEM_TESTE
    world = _no_cais()
    world["local"] = "Galeria da lanterna"  # o poste fica no cais
    assert teste_do_ponto(world, "Investigo o poste.", dict(SEM_TESTE)) == SEM_TESTE


@pytest.mark.parametrize("intent", [pytest.param(INTUICAO, id="intuicao"), pytest.param(SEM_TESTE, id="sem-teste"),
                                    pytest.param(PERCEPCAO, id="percepcao")])
def test_tentar_passar_pelo_guardiao_diz_que_a_passagem_segue_barrada(d20, intent):
    """15:12 do relato: "ele não bloqueia seu caminho" narrado e o marco parado. Agora a tela diz o que falta e o
    narrador recebe a ordem de não narrar a passagem."""
    d20(15)
    res = _agir(_na_galeria(), "Tento passar pelo Guardião.", intent)
    world = res["mundo"]
    assert not world["progressoConclusao"]["guardiaoDerrotado"]
    assert any(linha.startswith("🚧 A passagem segue barrada. Para passar, fale com Elói Varela cara a cara")
               for linha in res["linhas"]), res["linhas"]
    nota = " ".join(desfecho.linhas_narrador(world))
    assert "PASSAGEM BARRADA" in nota and "Não narre que o protagonista passa" in nota


def test_conversa_de_verdade_com_o_guardiao_nao_ganha_a_linha_de_barrado(d20):
    d20(15)
    res = _agir(_na_galeria(), "Falo com Elói Varela e peço passagem.", PERSUASAO)
    assert res["rolagem"]["contraOChefe"]
    assert not any("passagem segue barrada" in linha for linha in res["linhas"])


def test_barrado_so_com_o_guardiao_no_lugar_e_sendo_o_passo_da_vez(d20):
    d20(15)
    world = _na_galeria()
    world["local"] = "Cais de Véspera"  # o ator ronda o cais também; o que muda é a causa ainda aberta
    world["progressoConclusao"]["causaDescoberta"] = False
    res = _agir(world, "Tento passar pelo Guardião.", SEM_TESTE)
    assert not any("passagem segue barrada" in linha for linha in res["linhas"])
    assert "PASSAGEM BARRADA" not in " ".join(desfecho.linhas_narrador(res["mundo"]))


# ======================================================================== item 2: conversa que vira luta

# Classificações do narrador para a conversa cara a cara com o Elói: social direto, intuição e sem teste (o motor
# converte a abordagem pelo nome em Persuasão contra o chefe, app/engine/chefe.abordagem_ao_chefe).
CONVERSA = [pytest.param(PERSUASAO, id="persuasao"), pytest.param(INTUICAO, id="intuicao"),
            pytest.param(SEM_TESTE, id="sem-teste")]


@pytest.mark.parametrize("intent", CONVERSA)
def test_iniciativa_empatada_depois_da_conversa_da_a_vez_a_heroina(d20, intent):
    """15:13 do relato: Persuasão 11 × CD 13, iniciativa 6 = 6 ("no empate, você começa") e o Elói atacou antes."""
    d20([9, 6, 6])  # Persuasão 9 + 2 = 11 × CD 13 (pelo segredo), iniciativa da heroína (Agilidade 10: +0), iniciativa do Guardião (+0)
    res = _agir(_na_galeria(), "Falo com Elói Varela e peço passagem.", intent)
    world = res["mundo"]
    assert res["rolagem"]["contraOChefe"] and res["rolagem"]["resultado"] == "falha", res["linhas"]
    assert _guardiao(world)["ativo"] and world["iniciativa"]["ordem"][0]["heroi"]
    assert world["vida"] == world["vidaMax"], res["linhas"]
    assert not any("ataca:" in linha for linha in res["linhas"]), res["linhas"]
    assert any(linha.endswith("A próxima ação é sua.") for linha in res["linhas"]), res["linhas"]
    assert world["iniciativa"]["vez"] == "heroi"
    # A mesa não mostra golpe nenhum: só o teste e a iniciativa.
    rotulos = [g["rotulo"] for g in res["mesa"]["grupos"]]
    assert not any("Ataque" in r or "ataque" in r for r in rotulos), rotulos


@pytest.mark.parametrize("intent", CONVERSA)
def test_chefe_que_tira_mais_ataca_e_a_mesa_diz_que_o_golpe_e_dele(d20, intent):
    """15:14 do relato: o passo rotulado "Seu ataque" aplicou o dano do Elói na Luna (Vida 7 → 0). A semente do golpe
    terminava em "|chefe|ataque" e a mesa lia "ataque" como o ataque do jogador."""
    d20([9, 5, 12, 15])  # Persuasão falha; heroína 5 × Guardião 12; o golpe do Guardião acerta
    res = _agir(_na_galeria(), "Falo com Elói Varela e peço passagem.", intent)
    world = res["mundo"]
    assert not world["iniciativa"]["ordem"][0]["heroi"]
    assert world["vida"] < world["vidaMax"], res["linhas"]
    grupos = res["mesa"]["grupos"]
    assert not any(g["rotulo"].startswith(("Seu ataque", "Seu dano")) for g in grupos), [g["rotulo"] for g in grupos]
    golpe = [g for g in grupos if g["quem"] == "inimigo"]
    nome = _guardiao(world)["nome"]
    assert [g["rotulo"] for g in golpe] == [f"Ataque de {nome}", f"Dano de {nome}"], [g["rotulo"] for g in grupos]
    assert all(g["lado"] == "inimigo" for g in golpe)
    # Os PV na mesa são os da heroína depois do golpe: o dano é do chefe e cai nela.
    assert golpe[1]["pv"]["antes"] == world["vidaMax"] and golpe[1]["pv"]["depois"] == world["vida"]


def test_vez_do_inimigo_depois_de_um_teste_na_luta_e_do_inimigo_na_mesa(d20):
    """Na luta, o teste social do herói passa a vez (combate_vivo.pressao_do_inimigo, semente "|pressao"). O golpe
    que vinha depois saía na mesa como "Rolagem" do jogador."""
    d20(9)
    world = _na_galeria()
    _guardiao(world)["ativo"] = True
    res = _agir(world, "Respiro fundo e rezo em voz baixa.", _p("crencas", "intelecto"))
    nome = _guardiao(res["mundo"])["nome"]
    rotulos = [(g["rotulo"], g["quem"]) for g in res["mesa"]["grupos"]]
    assert (f"Ataque de {nome}", "inimigo") in rotulos and (f"Dano de {nome}", "inimigo") in rotulos, rotulos
    assert not any(r == "Rolagem" for r, _q in rotulos), rotulos


# --------------------------------------------------------------- ponta a ponta: o recomeço do Bambu pela API


def _acao_do_jogador(messages):
    texto = messages[-1].get("content") or ""
    return texto.rsplit("AÇÃO", 1)[-1].lower() if "AÇÃO" in texto else texto.lower()


class NarradorRoteirizado(FakeGateway):
    """Classifica cada ação pela primeira chave que casar em ``passos``: (chave, teste ou None, estado, cena)."""

    def __init__(self, passos):
        super().__init__()
        self.passos = passos

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        self.calls.append((route, messages))
        acao = _acao_do_jogador(messages)
        teste, estado, cena = next(((t, e, c) for chave, t, e, c in self.passos if chave in acao),
                                   (None, {}, "A névoa se move sobre o farol."))
        teste = {**(teste or SEM_TESTE)}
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


async def _jogo(tmp_path, passos):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado(passos)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    token = (await client.post("/api/cadastro", json={"usuario": "bambu_local", "senha": "segredo1"})).json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    ficha = {"nome": "Luna Bambu", "origem": "Aspirante a Herói", "origemId": "aspirante_a_heroi", "arquetipo": "Devoto",
             "classe": "Devoto", "corpo": "feminino", "via": "fe", "conceito": "devota da Via da Fé",
             "atributos": {"forca": 13, "agilidade": 10, "vigor": 14, "percepcao": 12, "intelecto": 8, "essencia": 15}}
    personagem = (await client.post("/api/personagens", headers=h, json=ficha)).json()
    saga = (await client.post("/api/sagas", headers=h, json={"personagemId": personagem["id"], "roteiroId": STARTER.id})).json()
    url = f"/api/sagas/{saga['id']}/turnos"

    async def agir(corpo):
        r = await client.post(url, headers=h, json=corpo if isinstance(corpo, dict) else {"texto": corpo})
        assert r.status_code == 200, r.text
        return r.json()

    return app, client, agir, personagem


@pytest.mark.parametrize("olhar", OLHAR)
@pytest.mark.asyncio
async def test_recomeco_do_bambu_socorro_e_investigacao_avancam_o_mapa(tmp_path, d20, olhar):
    d20(15)
    passos = [("socorro", _p("atletismo", "forca", "facil"), {}, "Você puxa o guarda das pedras."),
              ("poste", olhar, {}, "O símbolo no poste."), ("caixa", olhar, {}, "A marca da caixa.")]
    app, client, agir, _ = await _jogo(tmp_path, passos)
    await agir({"abertura": True})
    await agir("Desço nas pedras e socorro o guarda preso.")
    mundo = (await agir("Investigo o símbolo riscado no poste do cais."))["mundo"]
    mundo = (await agir("Examino de perto a marca na caixa de Maíra."))["mundo"]
    assert mundo["progressoConclusao"]["causaDescoberta"] is True, mundo.get("ultimaLinhas")
    assert mundo["dicaPendente"]["marco"] == "guardiaoDerrotado"
    await client.aclose()
    app.state.store.close()
