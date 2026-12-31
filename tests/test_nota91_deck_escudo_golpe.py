"""Nota 91 · Motor (cartão 364): deck único da missão e do duelo, Escudo de Tinta que evita o acerto e a carta do
Golpe de Energia.

1. A missão conjura pelo nome o deck mais a Árvore (`citaveis`); o duelo e o Treino liam só o deck preparado, e a
   habilidade da criação (o Brado de Ferro do kit) não aparecia em nenhum dos dois. Agora os dois leem `deck_unico`.
2. O Escudo de Tinta concedido na criação ou aceso na Árvore ficava fora do deck preparado e nunca disparava; e,
   com outra reação antes dele que não bastava, o motor desistia. Agora dispara a primeira reação que evita o acerto.
3. O Golpe de Energia é grátis e mira com o atributo mental mais alto: abaixo do acerto da arma, a carta explica."""
import json

from app.arvore import arvore_nova
from app.arvore_tela import _no_publico
from app.engine.acao_inimigos import _react_on_hit
from app.engine.resolve import resolve_action
from app.pvp import _tecnicas_do_duelo
from app.story import Character
from app.techniques import TECNICAS, citaveis, deck, deck_unico, nota_de_acerto
from app.treino_patio import TreinoErro, jogada_da_carta
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 12, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 16, "essencia": 14}


def _grimorista(**extra):
    sheet = {"classeId": "grimorista", "nivel": 3, "reserva": "plena", "viaId": "grimorio", "peMax": 14,
             "salvaguardas": ["intelecto", "percepcao"], "deck": ["grimorio_centelha"],
             "tecnicasConcedidas": ["grimorio_centelha", "magia_barreira"], "habilidades": ["provocar", "ler_adversario"],
             "arvore": arvore_nova()}
    sheet.update(extra)
    return sheet


# ------------------------------------------------------------------ 1. deck único
def test_duelo_usa_o_deck_da_missao_com_a_habilidade_da_criacao():
    sheet = _grimorista()
    assert "magia_barreira" not in deck(sheet) and "magia_barreira" in citaveis(sheet)  # dada na criação, fora do deck
    duelo = _tecnicas_do_duelo(sheet)
    tecnicas = [t["id"] for t in duelo if not t.get("habilidade")]
    assert tecnicas == citaveis(sheet)  # o mesmo conjunto que a missão conjura pelo nome
    brado = next(t for t in duelo if t["id"] == "provocar")
    assert brado["nome"] == "Brado de Ferro" and brado["indisponivel"] and brado["nota"] == "só na campanha em grupo"
    olho = next(t for t in duelo if t["id"] == "ler_adversario")
    assert olho["habilidade"] and not olho.get("indisponivel") and olho["texto"] == "Uso Olho de Mestre."
    assert [c["id"] for c in deck_unico(sheet)] == [t["id"] for t in duelo]


def test_deck_unico_deixa_de_fora_habilidade_automatica_e_reacao():
    sheet = _grimorista(habilidades=["combo", "contra_ataque", "provocar"])
    ids = [c["id"] for c in deck_unico(sheet) if c["tipo"] == "habilidade"]
    assert ids == ["provocar"]
    assert not next(c for c in deck_unico(sheet, campanha=True) if c["id"] == "provocar").get("indisponivel")


def test_treino_joga_a_habilidade_do_deck_e_recusa_a_de_campanha():
    heroi = {"sheet": _grimorista(habilidades=["provocar", "ler_adversario", "golpe_no_folego"])}
    texto, _intent = jogada_da_carta("habilidade", "ler_adversario", heroi, "Garran")
    assert texto == "Uso Olho de Mestre."
    texto, intent = jogada_da_carta("habilidade", "golpe_no_folego", heroi, "Garran")
    assert texto == "Ataco Garran com golpe no fôlego." and intent["tipo"] == "ataque"
    try:
        jogada_da_carta("habilidade", "provocar", heroi, "Garran")
    except TreinoErro as erro:
        assert "campanha" in erro.message
    else:
        raise AssertionError("Brado de Ferro não vale no Treino")


# ------------------------------------------------------------------ 2. Escudo de Tinta
def test_escudo_de_tinta_fora_do_deck_preparado_dispara_e_evita_o_acerto():
    sheet = _grimorista()
    world = {"pe": 10, "peMax": 10, "energia": 10, "zona": "corpo"}
    linhas, ainda_acerta = _react_on_hit(world, sheet, total=15, player_ac=12)
    assert not ainda_acerta and "Escudo de Tinta (+5 de defesa, -2 PE): o golpe não entra." in linhas[0]


def test_escudo_de_tinta_nao_dispara_quando_nao_evita():
    world = {"pe": 10, "peMax": 10, "energia": 10, "zona": "corpo"}
    linhas, ainda_acerta = _react_on_hit(world, _grimorista(), total=17, player_ac=12)
    assert ainda_acerta and linhas == [] and int(world["pe"]) == 10


def test_reacao_que_nao_basta_nao_tapa_o_escudo_de_tinta():
    """O Escudo Apara-Flechas (+2, de longe) vem antes na lista; contra um golpe que passa por 3, só o Escudo evita."""
    sheet = _grimorista(reacoes=["apara_flechas"])
    world = {"pe": 10, "peMax": 10, "energia": 10, "zona": "distancia"}
    linhas, ainda_acerta = _react_on_hit(world, sheet, total=15, player_ac=12)
    assert not ainda_acerta and "Escudo de Tinta" in linhas[0]
    linhas, ainda_acerta = _react_on_hit({"pe": 10, "peMax": 10, "energia": 10, "zona": "distancia"}, sheet, total=13,
                                         player_ac=12)
    assert not ainda_acerta and "Escudo Apara-Flechas" in linhas[0]  # o que basta e vem primeiro, sem PE


def test_escudo_de_tinta_dado_na_criacao_dispara_no_turno_do_inimigo():
    heroi = Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), _grimorista())
    world = em_combate({"vida": 30, "vidaMax": 30, "pe": 10, "peMax": 10, "energia": 10, "zona": "corpo",
                        "condicoes": [], "inventario": [],
                        "inimigos": [{"id": "lobo", "nome": "Lobo", "vida": 80, "vidaMax": 80, "ca": 12, "ataque": 8,
                                      "dado": 6, "danoMod": 2, "zona": "corpo", "ativo": True, "salvaguarda": -20}]})
    for n in range(300):
        res = resolve_action(character=heroi, world=json.loads(json.dumps(world)), action="Observo o lobo",
                             intent={"tipo": "nenhum", "intencao": "nenhum"}, seed=f"n91-escudo-{n}", mode="missao",
                             profile="normal", abertura=False, now=1000)
        if "Escudo de Tinta" in "\n".join(res["linhas"]):
            assert "o golpe não entra" in "\n".join(res["linhas"])
            return
    raise AssertionError("o Escudo de Tinta nunca disparou")


# ------------------------------------------------------------------ 3. Golpe de Energia
def _sentinela(**attrs):
    return {"classeId": "sentinela", "nivel": 1, "reserva": "meia"}, {**ATTRS, "forca": 16, "percepcao": 10,
                                                                      "intelecto": 10, "essencia": 10, **attrs}


def test_golpe_de_energia_abaixo_da_arma_explica_na_carta():
    sheet, attrs = _sentinela()
    nota = nota_de_acerto(TECNICAS["energia_golpe"], sheet, attrs)
    assert nota == ("Acerto +2 (Percepção), abaixo do da sua arma (+5, Força): Golpe de Energia não gasta PE, "
                    "mas mira com Percepção, não com o atributo da arma.")
    no = {"id": "energia_golpe", "tronco": "", "troncoNome": "Energia (sem Via)", "galho": "ataque", "galhoNome": "Golpe",
          "camada": 0, "camadaNome": "I — Entrada", "preRequisito": None, "portao": None, "custo": 1}
    assert _no_publico(no, TECNICAS["energia_golpe"], sheet, attrs, {}, None)["efeito"].endswith(nota)


def test_golpe_de_energia_com_acerto_igual_ou_maior_nao_tem_nota():
    sheet, attrs = _sentinela(essencia=16)
    assert nota_de_acerto(TECNICAS["energia_golpe"], sheet, attrs) == ""
    assert nota_de_acerto(TECNICAS["energia_explosao"], *_sentinela()) == ""  # custa PE: é outra escolha
