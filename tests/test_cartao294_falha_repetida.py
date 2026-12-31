"""Cartão 294: falhar de novo no mesmo ponto não drena PV e abre a saída (Horto Borrado, 27/12). Motor puro.

Cartão 312 (desenho do Erick, falhar move a história): a terceira falha seguida no ponto passa com custo, e o
primeiro avanço custa tempo e barulho, sem PV. A terceira tentativa do relato vira esse avanço: o PV segue cobrado
uma vez só, e a saída (Rumo) sai na segunda, porque na terceira a história já andou."""

import json

import pytest

from app.catalog import ensure_level_one_marks
from app.contratos import HORTO
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character, initial_world

# Herói fraco em Força e Sabedoria: as falhas do relato saem fáceis de achar.
ATTRS = {"forca": 8, "agilidade": 10, "vigor": 14, "percepcao": 8, "intelecto": 10, "essencia": 10}

# A sequência do relato: Intuição no cano, depois Atletismo duas vezes, cada uma com outro alvo (o árbitro renomeia).
SEQUENCIA = (
    ("olho o cano rachado e tento sentir de onde vem a tinta", "intuicao", "medio", "cano rachado", "nenhum"),
    ("escalo o muro baixo para alcançar o cano", "atletismo", "dificil", "muro baixo", "dano_leve"),
    ("forço a tampa enferrujada com o ombro", "atletismo", "medio", "tampa enferrujada", "dano_leve"),
)


def _heroi():
    return Character("c", "u", "Lia", "Vale", "grimorista", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("grimorista", ATTRS)))


def _intent(pericia, dificuldade, alvo, falha):
    return parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": pericia,
                                    "dificuldade": dificuldade, "alvo": alvo}, "riscos": {"falha": falha}}))


def _falhar(world, acao, intent, prefixo):
    for n in range(400):
        res = resolve_action(character=_heroi(), world=json.loads(json.dumps(world)), action=acao, intent=intent,
                             seed=f"{prefixo}{n}", mode="missao", profile="normal", abertura=False, now=0)
        rolagem = res.get("rolagem") or {}
        # A falha nos dados; a partir da 3ª seguida no ponto o motor a passa com custo (cartão 312).
        if rolagem.get("dados") and (rolagem.get("resultado") == "falha" or rolagem.get("comCusto")):
            return res
    pytest.fail(f"nenhuma semente falhou em {acao!r}")


def _jogar_sequencia(world):
    resultados = []
    for i, (acao, pericia, dificuldade, alvo, falha) in enumerate(SEQUENCIA):
        res = _falhar(world, acao, _intent(pericia, dificuldade, alvo, falha), f"p{i}-")
        resultados.append(res)
        world = res["mundo"]
    return resultados


def test_tres_falhas_seguidas_no_mesmo_ponto_cobram_pv_uma_vez_so():
    world = initial_world(_heroi(), HORTO)
    vida0 = int(world["vida"])
    _intuicao, atletismo1, atletismo2 = _jogar_sequencia(world)
    # A primeira falha arriscada cobra; a seguinte, no mesmo ponto e sem progresso, não.
    assert int(atletismo1["mundo"]["vida"]) < vida0
    assert int(atletismo2["mundo"]["vida"]) == int(atletismo1["mundo"]["vida"])
    assert any("sem perder PV" in linha for linha in atletismo2["linhas"])
    assert atletismo2["rolagem"].get("comCusto")  # cartão 312: a terceira falha seguida move a história


def test_a_segunda_falha_seguida_abre_a_saida_pelo_servidor():
    world = initial_world(_heroi(), HORTO)
    intuicao, atletismo1, atletismo2 = _jogar_sequencia(world)
    from app.pontos import texto_do_rumo

    assert texto_do_rumo(intuicao["mundo"]) not in intuicao["linhas"]
    assert texto_do_rumo(atletismo1["mundo"]) in atletismo1["linhas"]  # a pista ou a pessoa pendente
    assert not any(linha.startswith("Rumo:") for res in (intuicao, atletismo1) for linha in res["linhas"])  # Nota 91
    assert atletismo1["mundo"].get("opcoesRepeticao")  # botões de outro caminho na tela
    # Cartão 312: na terceira a história anda com custo, em vez de apontar a saída de novo.
    assert atletismo2["rolagem"].get("comCusto")
    assert any(linha.startswith("↷ Depois de 3 falhas") for linha in atletismo2["linhas"])


def test_progresso_zera_a_conta_e_a_falha_volta_a_cobrar():
    world = initial_world(_heroi(), HORTO)
    _i, atletismo1, _a2 = _jogar_sequencia(world)
    mundo = atletismo1["mundo"]
    mundo["local"] = "riacho de cor fora do horto"  # mudou de cena: outro ponto
    vida = int(mundo["vida"])
    acao, pericia, dificuldade, alvo, falha = SEQUENCIA[1]
    res = _falhar(mundo, "escalo a ribanceira escorregadia", _intent(pericia, dificuldade, "ribanceira", falha), "r")
    assert int(res["mundo"]["vida"]) < vida
    from app.pontos import texto_do_rumo

    assert texto_do_rumo(res["mundo"]) not in res["linhas"]


def test_sucesso_zera_a_conta():
    from app.engine import falha_repetida

    world = {"local": "horto", "progressoConclusao": {}}
    falha_repetida.registrar(world, sucesso=False, cobrou=True)
    falha_repetida.registrar(world, sucesso=True, cobrou=False)
    assert falha_repetida.falhas(world) == 0
    assert not falha_repetida.ja_cobrou(world)
