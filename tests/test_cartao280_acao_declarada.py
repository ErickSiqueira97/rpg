"""Cartão 280 (trio QA, 27/12): a ação livre de investigar virava teste de Vigor.

"Investigo a estante procurando um compartimento falso" rolava Vigor. Três falhas encadeadas:

1. O prompt da chamada única não lista os ids das perícias, e a IA escreve "Investigação" ou "investigar". O
   `parse_intent` só aceitava a grafia exata e zerava o campo.
2. Teste sem perícia nem atributo cai no padrão de `acao_testes._check`: Vigor.
3. A ação declarada só valia contra ataque (cartão 213); atributo ou salvaguarda de Vigor do árbitro passava direto.

Ação declarada é ação executada. A bateria sorteia cenas do catálogo (semente fixa) e cruza sete famílias de ação
(observar, falar, investigar, afastar, negociar, fugir e um item criativo) com saídas tortas do árbitro: cada frase
resolve o que declara, nenhuma vira outra.
"""

import json
import random

import httpx
import pytest

from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine.acao_comum import _fold
from app.engine.acao_fontes import _sanity_intent
from app.engine.intencao import ler_atributo, ler_pericia
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.missions import CATALOG
from app.story import Character, initial_world

ATTRS = {"forca": 12, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 10, "essencia": 10}

INVESTIGAR = [
    "investigo a estante procurando um compartimento falso",
    "examino as pegadas no chão",
    "procuro por armadilhas na porta",
    "vasculho a mesa do capitão atrás de cartas",
    "inspeciono o cadeado",
    "leio as inscrições na parede",
]


def _teste(tipo, intencao="agir", **campos):
    return {"intencao": intencao, "teste": {"tipo": tipo, "dificuldade": "medio", **campos}}


# O que um árbitro torto devolve: o relato do QA (Vigor), as grafias que se perdiam na leitura e perícias de outra
# família. "nenhum" (o árbitro achou que não precisa de teste) também entra: a ação pode só ser narrada.
ARBITROS = {
    "ataque de forca": _teste("ataque", "atacar", atributo="forca"),
    "atributo vigor": _teste("atributo", atributo="vigor"),
    "salvaguarda de constituicao": _teste("salvaguarda", atributo="Constituição"),
    "pericia vazia": _teste("pericia", pericia=""),
    "atributo sem nome": _teste("atributo", atributo=""),
    "Investigação com acento": _teste("pericia", pericia="Investigação"),
    "Percepção com acento": _teste("pericia", pericia="Percepção"),
    "Persuasão com acento": _teste("pericia", pericia="Persuasão"),
    "pericia em verbo": _teste("pericia", pericia="investigar"),
    "nenhum": _teste("nenhum"),
}

BUSCA = {"Investigação", "Percepção"}
SEM_PERICIA_DE_BUSCA = {"ataque de forca", "atributo vigor", "salvaguarda de constituicao", "pericia vazia",
                        "atributo sem nome", "Persuasão com acento"}


def _heroi():
    sheet = ensure_level_one_marks(blank_sheet("espadachim", ATTRS))
    return Character("c", "u", "Brisa", "Vale", "espadachim", "", dict(ATTRS), sheet)


def _na_luta(world):
    world["inimigos"] = [{"id": "saq", "nome": "Saqueador Cinzento", "vida": 11, "vidaMax": 11, "ca": 12,
                          "zona": "perto", "ativo": True, "local": world.get("local")}]
    world["zona"] = "perto"


def _turno(cena, acao, arbitro, luta=False):
    heroi = _heroi()
    world = initial_world(heroi, CATALOG[cena])
    if luta:
        _na_luta(world)
    return resolve_action(character=heroi, world=world, action=acao, intent=parse_intent(json.dumps(arbitro)),
                          seed="c280-" + cena, mode="missao", profile="normal", abertura=False, now=0)


# --------------------------------------------------------------------------- a leitura do que o árbitro escreveu
@pytest.mark.parametrize("escrito, pericia", [
    ("investigacao", "investigacao"), ("Investigação", "investigacao"), ("INVESTIGAÇÃO", "investigacao"),
    ("investigar", "investigacao"), ("Percepção", "percepcao"), ("Furtividade", "furtividade"),
    ("Adestrar Animais", "adestrar_animais"), ("adestrar-animais", "adestrar_animais"), ("Prestidigitação", "prestidigitacao"),
    ("Sobrevivência", "sobrevivencia"), ("Atletismo", "atletismo"), ("", ""), (None, ""), ("dança", ""),
])
def test_pericia_escrita_como_se_fala_vira_o_id(escrito, pericia):
    assert ler_pericia(escrito) == pericia


@pytest.mark.parametrize("escrito, atributo", [
    ("vigor", "vigor"), ("Intelecto", "intelecto"), ("Força", "forca"), ("Constituição", "vigor"),
    ("Destreza", "agilidade"), ("Sabedoria", "percepcao"), ("Carisma", "essencia"), ("", ""), ("sorte", ""),
])
def test_atributo_escrito_como_se_fala_vira_o_id(escrito, atributo):
    assert ler_atributo(escrito) == atributo


def test_parse_intent_guarda_a_pericia_acentuada():
    lido = parse_intent(json.dumps(_teste("pericia", pericia="Investigação")))
    assert (lido["tipo"], lido["pericia"], lido["atributo"]) == ("pericia", "investigacao", "intelecto")


# --------------------------------------------------------------------------- o relato: investigar não rola Vigor
@pytest.mark.parametrize("arbitro", sorted(SEM_PERICIA_DE_BUSCA | {"Investigação com acento", "pericia em verbo"}))
@pytest.mark.parametrize("acao", INVESTIGAR)
def test_investigar_rola_investigacao_seja_qual_for_o_arbitro(acao, arbitro):
    res = _turno("farol-de-vespera", acao, ARBITROS[arbitro])
    rolagem = res["rolagem"] or {}
    assert rolagem.get("tipo") == "teste" and rolagem.get("rotulo") == "Investigação", (arbitro, res["linhas"])
    assert not any("Vigor" in str(linha) for linha in res["linhas"]), res["linhas"]


# --------------------------------------------------------------------------- a bateria de cenas
CENAS = random.Random(280).sample(sorted(CATALOG), 6)

FAMILIAS = {
    "observar": ["observo o salão em silêncio", "fico atento aos barulhos do corredor"],
    "falar": ["falo com o guarda sobre a estrada", "pergunto à taverneira quem passou por aqui"],
    "investigar": INVESTIGAR[:3],
    "afastar": ["me afasto da porta devagar", "recuo dois passos"],
    "negociar": ["proponho uma trégua ao saqueador", "negocio com o saqueador: ele baixa a arma e eu deixo ele ir"],
    "fugir": ["fujo pela porta dos fundos", "dou no pé antes que o saqueador me alcance"],
    "item criativo": ["passo a lupa sobre o mapa procurando marcas de agulha",
                      "jogo farinha no chão e observo onde as pegadas aparecem"],
}
NA_LUTA = {"negociar", "fugir"}
# A perícia da família quando o árbitro não deu nenhuma de busca (com ela, vale a dele: as duas leem a cena).
ESPERADA = {"observar": "Percepção", "investigar": "Investigação"}
ESPERADA_DO_ITEM = {"passo a lupa": "Investigação", "jogo farinha": "Percepção"}


def _confere(familia, acao, arbitro, res):
    rolagem = res.get("rolagem") or {}
    rotulo = rolagem.get("rotulo")
    linhas = " ".join(str(linha) for linha in res["linhas"])
    assert rolagem.get("tipo") != "ataque" and "⚔️" not in linhas
    assert "Vigor" not in linhas and rotulo != "Vigor"
    if familia == "afastar":
        assert rolagem == {}, "deslocar sem perigo não pede teste"
    elif familia == "falar":
        assert rotulo in {None, "Persuasão"}
    elif familia == "negociar":
        assert "Negociação" in linhas and rotulo in {"Persuasão", "Intimidação"}
    elif familia == "fugir":
        assert "Fuga" in linhas and rotulo in {"Atletismo", "Acrobacia"}
    elif arbitro == "nenhum":
        assert rotulo in BUSCA | {None}
    elif arbitro in SEM_PERICIA_DE_BUSCA:
        esperada = ESPERADA.get(familia) or next(v for k, v in ESPERADA_DO_ITEM.items() if acao.startswith(k))
        assert rotulo == esperada
    else:
        assert rotulo in BUSCA


@pytest.mark.parametrize("cena", CENAS)
@pytest.mark.parametrize("familia", sorted(FAMILIAS))
def test_bateria_cada_frase_executa_a_acao_declarada(cena, familia):
    for acao in FAMILIAS[familia]:
        for nome, arbitro in ARBITROS.items():
            res = _turno(cena, acao, arbitro, luta=familia in NA_LUTA)
            try:
                _confere(familia, acao, nome, res)
            except AssertionError as erro:
                raise AssertionError(f"{cena} | {acao!r} | árbitro {nome}: {res.get('rolagem')} {res['linhas']}") from erro


# --------------------------------------------------------------------------- o árbitro que acerta continua valendo
@pytest.mark.parametrize("acao, escrito, pericia", [
    ("procuro rastros na trilha lamacenta", "Sobrevivência", "sobrevivencia"),
    ("examino o ferimento do guarda", "Medicina", "medicina"),
    ("convenço o guarda a me deixar examinar a carroça", "Persuasão", "persuasao"),
    ("observo o guarda para ver se ele mente", "Intuição", "intuicao"),
    ("salto o vão do telhado", "Atletismo", "atletismo"),
    ("entro furtivamente no armazém", "Furtividade", "furtividade"),
])
def test_pericia_do_arbitro_que_serve_a_acao_fica(acao, escrito, pericia):
    checado = _sanity_intent(parse_intent(json.dumps(_teste("pericia", pericia=escrito))), _fold(acao), _heroi().sheet)
    assert checado["tipo"] == "pericia" and checado["pericia"] == pericia, checado


@pytest.mark.parametrize("acao, atributo", [
    ("pressiono o tijolo solto da parede", "forca"),
    ("confronto as duas cartas sobre a mesa", "intelecto"),
    ("aponto a lanterna para o fundo do poço", "agilidade"),
])
def test_palavra_ambigua_nao_vira_conversa(acao, atributo):
    """"Pressionar", "confrontar" e "apontar" também são gestos: sem conversa clara no texto, vale o árbitro."""
    checado = _sanity_intent(parse_intent(json.dumps(_teste("atributo", atributo=atributo))), _fold(acao),
                             _heroi().sheet)
    assert (checado["tipo"], checado["atributo"], checado.get("pericia")) == ("atributo", atributo, ""), checado


@pytest.mark.parametrize("acao, pericia", [
    ("pressiono o guarda por respostas sobre a noite do roubo", "intimidacao"),
    ("ameaço o contrabandista para ele abrir o jogo", "intimidacao"),
    ("tento convencer a guarda a abrir o portão lateral", "persuasao"),
    ("minto para o porteiro dizendo que sou da Guilda", "enganacao"),
])
def test_conversa_clara_vence_o_vigor_do_arbitro(acao, pericia):
    checado = _sanity_intent(parse_intent(json.dumps(_teste("atributo", atributo="vigor"))), _fold(acao),
                             _heroi().sheet)
    assert checado["tipo"] == "pericia" and checado["pericia"] == pericia, checado


def test_salvaguarda_de_vigor_sem_acao_declarada_fica():
    """Fora das famílias declaradas, o teste do árbitro vale: segurar o fôlego na água é Vigor mesmo."""
    checado = _sanity_intent(parse_intent(json.dumps(_teste("salvaguarda", atributo="vigor"))),
                             _fold("seguro o fôlego e mergulho na cisterna"), _heroi().sheet)
    assert (checado["tipo"], checado["atributo"]) == ("salvaguarda", "vigor")


# --------------------------------------------------------------------------- de ponta a ponta, pela chamada única
class _IaQueEscreveComoFala(FakeGateway):
    """Chamada única como a IA de verdade responde: perícia escrita "Investigação", ou salvaguarda de Vigor."""

    def __init__(self):
        super().__init__()
        self.teste = None

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        self.calls.append((route, messages))
        if expect == "json":
            teste = self.teste or {"tipo": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio"}
            yield Piece(text=json.dumps({"intencao": "investigar", "teste": teste, "riscos": {"falha": "nenhum"},
                                         "narrativa": {"cena": "A sala espera.", "sucesso": "Você acha o fundo falso.",
                                                       "falha": "Nada se mexe."},
                                         "estado": {"beat": "Brisa procurou na estante."}}, ensure_ascii=False),
                        model="fake")
            return
        yield Piece(text='<narrativa>\nA sala espera.\n</narrativa>\n<estado>\n{"beat":"A sala espera."}\n</estado>',
                    model="fake")


@pytest.mark.asyncio
@pytest.mark.parametrize("teste", [
    {"tipo": "pericia", "pericia": "Investigação", "atributo": "", "dificuldade": "medio"},
    {"tipo": "salvaguarda", "pericia": "", "atributo": "vigor", "dificuldade": "medio"},
])
async def test_pela_api_investigar_rola_investigacao(tmp_path, teste):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    ia = _IaQueEscreveComoFala()
    app.state.narrator.gateway = app.state.gateway = ia
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    try:
        token = (await client.post("/api/cadastro", json={"usuario": "trio_c280", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Brisa Tecelã", "origem": "Vale", "arquetipo": "Errante", "conceito": "aprendiz",
                 "atributos": {n: 6 for n in ATTRS}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h,
                                  json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        await client.post(url, headers=h, json={"abertura": True})
        ia.teste = teste
        r = await client.post(url, headers=h, json={"texto": "Investigo a estante procurando um compartimento falso."})
        assert r.status_code == 200, r.text
        corpo = r.json()
        narrativa = corpo.get("narrativa") or ""
        assert "Investigação" in narrativa, narrativa
        assert "Vigor" not in narrativa, narrativa
    finally:
        await client.aclose()
        app.state.store.close()
