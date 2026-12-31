"""Cartão 312 (Quati, A Cicatriz do Multiverso): falhar move a história. Abordagens diferentes no mesmo marco, todas
falhando: na terceira falha seguida no ponto, a história anda com custo, e o custo cresce na missão. Motor puro."""

import json

import pytest

from app.catalog import ensure_level_one_marks
from app.engine.npcs import atores
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.missions import mission_by_id
from app.story import Character, initial_world

ATTRS = {"forca": 8, "agilidade": 10, "vigor": 14, "percepcao": 8, "intelecto": 8, "essencia": 10}
ATO_1 = mission_by_id("cicatriz-ato-1")
# Cada tentativa com outra perícia e outro alvo: o desafio repetido (mesmo alvo e perícia) nunca dispara.
ABORDAGENS = (
    ("examino os diários de Horácia procurando a data errada", "investigacao", "diarios de horacia"),
    ("comparo a caligrafia das entradas", "percepcao", "caligrafia"),
    ("procuro nos arquivos da Ordem outra cópia", "historia", "arquivos da ordem"),
    ("pergunto a Tácito o que ele acha das datas", "intuicao", "tacito"),
    ("conto as páginas e procuro folhas arrancadas", "investigacao", "paginas arrancadas"),
    ("sinto o cheiro de sal no papel", "sobrevivencia", "cheiro de sal"),
    ("leio as entrelinhas com a lupa", "arcanismo", "entrelinhas"),
    ("peço a Severina outra pista", "intuicao", "severina"),
    ("procuro marcas de água no papel", "percepcao", "marcas de agua"),
)


def _heroi():
    return Character("c", "u", "Quati", "Vale", "grimorista", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("grimorista", ATTRS)))


def _mundo():
    world = initial_world(_heroi(), ATO_1)
    world["local"] = "sede da Ordem do Limiar"
    return world


def _intent(pericia, alvo):
    return parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": pericia,
                                    "dificuldade": "medio", "alvo": alvo}, "riscos": {"falha": "nenhum"}}))


def _rolar(world, acao, pericia, alvo, prefixo, *, quer):
    """A primeira semente cujo d20 dá o resultado pedido (o motor pode transformar a falha depois)."""
    for n in range(400):
        res = resolve_action(character=_heroi(), world=json.loads(json.dumps(world)), action=acao,
                             intent=_intent(pericia, alvo), seed=f"{prefixo}{n}", mode="saga", profile="normal",
                             abertura=False, now=0)
        rolagem = res.get("rolagem") or {}
        if rolagem.get("dados") and (rolagem.get("total", 0) >= rolagem.get("cd", 99)) == (quer == "sucesso"):
            return res
    pytest.fail(f"nenhuma semente deu {quer} em {acao!r}")


def _falhar_em_sequencia(world, n):
    resultados = []
    for i, (acao, pericia, alvo) in enumerate(ABORDAGENS[:n]):
        res = _rolar(world, acao, pericia, alvo, f"f{i}-", quer="falha")
        resultados.append(res)
        world = res["mundo"]
    return resultados


def test_tres_falhas_com_abordagens_diferentes_movem_o_marco():
    """O relato: falha atrás de falha e o marco parado. Agora a terceira falha passa com custo e o marco anda."""
    primeira, segunda, terceira = _falhar_em_sequencia(_mundo(), 3)
    for res in (primeira, segunda):
        assert res["rolagem"]["resultado"] == "falha"
        assert not res["mundo"]["progressoConclusao"]["registrosExaminados"]
    assert terceira["rolagem"]["resultado"] == "sucesso" and terceira["rolagem"]["comCusto"]
    assert terceira["mundo"]["progressoConclusao"]["registrosExaminados"] is True
    assert any("a história anda" in linha for linha in terceira["linhas"])
    # O primeiro avanço custa tempo e barulho, não PV; a falha nos dados não rende Inspiração.
    assert terceira["rolagem"]["custoPv"] == 0
    assert terceira["mundo"]["vida"] == segunda["mundo"]["vida"]


def test_o_custo_cresce_a_cada_avanco_na_missao_e_nunca_derruba():
    resultados = _falhar_em_sequencia(_mundo(), 9)
    avancos = [r for r in resultados if r["rolagem"].get("comCusto")]
    assert len(avancos) == 3  # a cada 3 falhas seguidas no ponto, a história anda
    assert [r["rolagem"]["custoPv"] for r in avancos] == [0, 1, 2]
    assert all(int(r["mundo"]["vida"]) >= 1 for r in resultados)


def test_marco_de_identidade_anda_por_uma_pista_com_custo():
    """No marco ligado a um NPC (Lucrécio), o avanço é a próxima pista dele; o marco vem quando as pistas fecham."""
    world = _mundo()
    world["progressoConclusao"]["registrosExaminados"] = True
    terceira = _falhar_em_sequencia(world, 3)[-1]
    lucrecio = next(a for a in atores(terceira["mundo"]) if a["id"] == "lucrecio")
    assert any(p.get("revelada") for p in lucrecio["pistas"])
    assert any(linha.startswith("🔎 Pista:") for linha in terceira["linhas"])
    assert not terceira["mundo"]["progressoConclusao"]["relatosConfrontados"]  # pista não é identidade


def test_o_sucesso_segue_igual():
    res = _rolar(_mundo(), "leio as entrelinhas do registro com a lupa da Ordem", "investigacao", "registro",
                 "s", quer="sucesso")
    assert res["rolagem"]["resultado"] == "sucesso"
    assert not res["rolagem"].get("comCusto") and "custoPv" not in res["rolagem"]
    assert "avancosComCusto" not in res["mundo"]
    assert not any("a história anda" in linha for linha in res["linhas"])


def test_duas_falhas_so_apontam_o_rumo():
    """O cartão 294 continua: a segunda falha aponta a saída, sem mover o marco."""
    _primeira, segunda = _falhar_em_sequencia(_mundo(), 2)
    from app.pontos import texto_do_rumo

    assert texto_do_rumo(segunda["mundo"]) in segunda["linhas"]
    assert not segunda["mundo"]["progressoConclusao"]["registrosExaminados"]


def test_avanco_com_custo_na_acao_do_objetivo_so_libera_a_pista():
    """Sobreposição com o #734 (cartão 321): a ação que cita o objetivo inteiro da tela, vencida, fecha o marco do ator.
    O avanço com custo é a falha nos dados: libera a próxima pista do NPC, e o marco vem quando as pistas fecham."""
    from app.engine import npcs
    from tests.test_objetivo_da_baixa import _trilha

    world = _trilha()
    texto = "Ler as marcas na neve depois da garganta"
    folded = npcs._fold(texto)
    intent = {"tipo": "pericia", "pericia": "sobrevivencia"}
    contexto = npcs.contexto_do_teste(world, intent, folded)
    # A rolagem como app/engine/acao_testes.py:_avancar_com_custo a deixa: d20 baixo, passada com custo.
    roll = {"tipo": "teste", "pericia": "sobrevivencia", "usado": 4, "margem": -8, "resultado": "sucesso",
            "comCusto": True}
    npcs.depois_da_acao(world, intent=intent, folded=folded, roll=roll, contexto=contexto, tipo_acao="pericia",
                        seed="c312")
    ator = npcs.atores(world)[0]
    assert any(p.get("revelada") for p in ator["pistas"])  # a história anda: a pista sai
    assert world["progressoConclusao"]["marcasNoChao"] is False and ator["revelado"] is False
