"""Cartão 314 (playtest do Quati, D4): a perícia rolada nasce da abordagem que o jogador declarou.

Mesmo obstáculo (o portão da muralha), quatro abordagens de natureza diferente. A régua do cartão 280 só conhecia
busca e conversa: "escalo o muro" com Investigação do árbitro rolava Investigação, "examino as dobradiças" com
Atletismo rolava Atletismo, e "me esgueiro" nem era furtividade. Agora cada abordagem rola a sua perícia, com o
motivo registrado em `corrigido`; dentro da mesma família (Atletismo × Acrobacia) e fora das abordagens, vale o árbitro.
"""

import json

import httpx
import pytest

from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine.acao_comum import _fold
from app.engine.acao_fontes import _sanity_intent
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.missions import CATALOG
from app.story import Character, initial_world

ATTRS = {"forca": 12, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 10, "essencia": 10}

# O mesmo portão, abordado de quatro jeitos (e sinônimos de cada um, que têm de converter igual).
ABORDAGENS = {
    "investigacao": ["examino com cuidado as dobradiças do portão procurando um ponto fraco",
                     "inspeciono a tranca do portão"],
    "atletismo": ["escalo o muro ao lado do portão", "forço o portão com o ombro", "arrombo o portão",
                  "trepo pela hera até o alto do portão"],
    "persuasao": ["convenço o guarda a abrir o portão", "negocio com o guarda a passagem pelo portão"],
    "furtividade": ["me esgueiro pelas sombras até o portão", "passo pelo portão sem ser visto"],
}
ROTULO = {"investigacao": "Investigação", "atletismo": "Atletismo", "persuasao": "Persuasão",
          "furtividade": "Furtividade"}
# Árbitro que acerta a família: vale a escolha dele (as duas servem à abordagem).
MESMA_FAMILIA = {"investigacao": {"percepcao"}, "atletismo": {"acrobacia"}, "persuasao": {"intimidacao"}}
ARBITROS = ["Investigação", "Atletismo", "Persuasão", "Furtividade", "Percepção", "Acrobacia", "Intimidação"]
CASOS = [(p, t) for p, textos in ABORDAGENS.items() for t in textos]


def _teste(tipo, **campos):
    return {"intencao": "agir", "teste": {"tipo": tipo, "dificuldade": "medio", **campos}}


def _heroi():
    sheet = ensure_level_one_marks(blank_sheet("espadachim", ATTRS))
    return Character("c", "u", "Brisa", "Vale", "espadachim", "", dict(ATTRS), sheet)


def _checar(texto, arbitro):
    return _sanity_intent(parse_intent(json.dumps(arbitro)), _fold(texto), _heroi().sheet)


@pytest.mark.parametrize("arbitro", ARBITROS)
@pytest.mark.parametrize("pericia, texto", CASOS)
def test_a_abordagem_declarada_escolhe_a_pericia(pericia, texto, arbitro):
    checado = _checar(texto, _teste("pericia", pericia=arbitro))
    escolhida = parse_intent(json.dumps(_teste("pericia", pericia=arbitro)))["pericia"]
    esperadas = {pericia, *({escolhida} & MESMA_FAMILIA.get(pericia, set()))}
    assert checado["tipo"] == "pericia" and checado["pericia"] in esperadas, checado
    if checado["pericia"] != escolhida:
        assert checado.get("corrigido"), "troca sem motivo registrado"


def test_abordagens_de_natureza_diferente_dao_pericias_distintas():
    """O mesmo árbitro (Investigação para tudo) não achata as quatro abordagens numa perícia só."""
    rolam = {p: {_checar(t, _teste("pericia", pericia="Investigação"))["pericia"] for t in textos}
             for p, textos in ABORDAGENS.items()}
    assert rolam == {p: {p} for p in ABORDAGENS}


@pytest.mark.parametrize("pericia, texto", CASOS)
@pytest.mark.parametrize("arbitro", [_teste("atributo", atributo="vigor"), _teste("salvaguarda", atributo="forca"),
                                     _teste("pericia", pericia="")])
def test_teste_sem_pericia_vira_a_da_abordagem(pericia, texto, arbitro):
    assert _checar(texto, arbitro)["pericia"] == pericia


@pytest.mark.parametrize("texto, arbitro, fica", [
    ("seguro o fôlego e mergulho na cisterna", _teste("salvaguarda", atributo="vigor"), ("salvaguarda", "")),
    ("procuro rastros na trilha lamacenta", _teste("pericia", pericia="Sobrevivência"), ("pericia", "sobrevivencia")),
    ("escalo o paredão de pedra", _teste("pericia", pericia="Acrobacia"), ("pericia", "acrobacia")),
    ("salto o vão do telhado", _teste("pericia", pericia="Atletismo"), ("pericia", "atletismo")),
    ("rezo diante do portão", _teste("pericia", pericia="Crenças"), ("pericia", "crencas")),
])
def test_sem_abordagem_de_outra_familia_vale_o_arbitro(texto, arbitro, fica):
    checado = _checar(texto, arbitro)
    assert (checado["tipo"], checado.get("pericia") or "") == fica, checado


def test_deslocar_sem_perigo_segue_sem_teste():
    """Regra do 213: se deslocar sem perigo não pede teste, mesmo com perícia torta do árbitro."""
    assert _checar("me afasto do portão devagar", _teste("pericia", pericia="Investigação"))["tipo"] == "nenhum"


@pytest.mark.parametrize("texto, pericia", [
    ("subo no caixote para ver o cais", "atletismo"),
    ("subo a escada", "atletismo"),
    ("fujo pela janela", "acrobacia"),
    ("atravesso a galeria em silêncio, nas sombras", "furtividade"),
    ("me afasto do portão devagar", "atletismo"),
])
def test_corpo_e_furtiva_do_arbitro_ficam_sem_outra_abordagem(texto, pericia):
    """O vocabulário do corpo e da furtividade não é fechado: sem outra abordagem dita, Atletismo, Acrobacia ou
    Furtividade do árbitro rolam como antes do 314 (contratos de test_narrador_testes, test_ajustes_origem_admin_cd_marcos,
    test_habilidades_poderes e test_contratos_contrapeso)."""
    checado = _checar(texto, _teste("pericia", pericia=pericia))
    assert (checado["tipo"], checado.get("pericia")) == ("pericia", pericia), checado


def test_esforco_de_forca_nao_e_conversa():
    """"Forço" é verbo de corpo; "força" (o substantivo) não declara abordagem nenhuma."""
    checado = _checar("peço ao guarda, com toda a força da voz, que abra", _teste("pericia", pericia="Persuasão"))
    assert checado["pericia"] == "persuasao"


@pytest.mark.parametrize("texto, ataque", [
    ("salto e golpeio o Goblin", True), ("me esgueiro e apunhalo o Goblin", True),
    ("empurro o Goblin e corto", True), ("examino o Goblin e ataco", False), ("salto e nao ataco o Goblin", False),
])
def test_abordagem_do_corpo_nao_desfaz_o_golpe_do_315(texto, ataque):
    """Cartão 315 junto: saltar ou se esgueirar até o golpe ainda é ataque; observar ou negar o golpe, não."""
    from app.engine.intencao import ataque_declarado

    mundo = {"inimigos": [{"nome": "Goblin", "vida": 5, "vidaMax": 5}]}
    novo = ataque_declarado(mundo, _teste("pericia", pericia="atletismo"), _fold(texto))
    assert (novo.get("corrigido") == "ataque_declarado") is ataque


# --------------------------------------------------------------------------- o motor rola a perícia da abordagem
def _turno(acao, arbitro):
    heroi = _heroi()
    world = initial_world(heroi, CATALOG["farol-de-vespera"])
    return resolve_action(character=heroi, world=world, action=acao, intent=parse_intent(json.dumps(arbitro)),
                          seed="c314", mode="missao", profile="normal", abertura=False, now=0)


@pytest.mark.parametrize("pericia, texto", CASOS)
def test_o_motor_rola_a_pericia_da_abordagem(pericia, texto):
    for arbitro in ("Investigação", "Atletismo", "Persuasão"):
        rolagem = _turno(texto, _teste("pericia", pericia=arbitro))["rolagem"] or {}
        assert rolagem.get("rotulo") == ROTULO[pericia], (arbitro, rolagem)


# --------------------------------------------------------------------------- prova jogada pela chamada única
class _ArbitroDeUmaNota(FakeGateway):
    """A IA de verdade num dia ruim: pede Investigação para qualquer coisa que o jogador faça no portão."""

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        self.calls.append((route, messages))
        if expect == "json":
            yield Piece(text=json.dumps({
                "intencao": "agir", "teste": {"tipo": "pericia", "pericia": "Investigação", "atributo": "",
                                              "dificuldade": "medio"},
                "riscos": {"falha": "nenhum"},
                "narrativa": {"cena": "O portão da muralha.", "sucesso": "Você passa.", "falha": "O portão resiste."},
                "estado": {"beat": "Brisa tenta o portão."}}, ensure_ascii=False), model="fake")
            return
        yield Piece(text='<narrativa>\nO portão espera.\n</narrativa>\n<estado>\n{"beat":"O portão."}\n</estado>',
                    model="fake")


@pytest.mark.asyncio
async def test_prova_jogada_mesmo_portao_quatro_abordagens(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = _ArbitroDeUmaNota()
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    try:
        token = (await client.post("/api/cadastro", json={"usuario": "quati_c314", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Brisa Tecelã", "origem": "Vale", "arquetipo": "Errante", "conceito": "aprendiz",
                 "atributos": {n: 6 for n in ATTRS}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h,
                                  json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        await client.post(url, headers=h, json={"abertura": True})
        for pericia in ("investigacao", "atletismo", "persuasao", "furtividade"):
            texto = ABORDAGENS[pericia][0]
            r = await client.post(url, headers=h, json={"texto": texto[0].upper() + texto[1:] + "."})
            assert r.status_code == 200, r.text
            narrativa = r.json().get("narrativa") or ""
            outras = [ROTULO[p] for p in ROTULO if p != pericia]
            assert ROTULO[pericia] in narrativa and not any(f"Teste de {o}" in narrativa for o in outras), (texto, narrativa)
    finally:
        await client.aclose()
        app.state.store.close()
