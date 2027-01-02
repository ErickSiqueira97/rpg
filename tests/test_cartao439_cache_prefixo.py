"""Cartão 439, item 1 (cache do narrador): o pacote começa pelo que não muda entre os turnos e deixa o estado do
turno no fim, para o cache de prefixo do provedor acertar; e as chamadas em streaming pedem o ``usage`` (sem ele o
painel não vê os tokens de cache)."""

import copy

import pytest

from app.missions import STARTER, format_script
from app.narrador_unico import PROMPT_UNICO, mensagens_unicas
from app.story import (Character, StoryMessage, assemble_context, estimate_tokens, format_sheet, format_world,
                       initial_world, partes_do_mundo)

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
HEROI = Character("h1", "u1", "Lia Prumo", "Véspera", "Errante", "", dict(ATTRS),
                  {"classeId": "espadachim", "racaId": "humano", "nivel": 1, "vidaMax": 12},
                  {"inventario": [], "equipados": {}})
NPCS = [{"nome": "Maíra", "papel": "guia", "disposicao": "fria", "personalidade": "calada", "objetivos": "achar o irmão",
         "conhecimentos": "sabe do farol", "relacoes": "vigia", "notas": "anda com lanterna"},
        {"nome": "Vigia Tomé", "papel": "vigia", "disposicao": "amigável", "personalidade": "falante",
         "objetivos": "manter o farol", "conhecimentos": "viu o barco", "relacoes": "Maíra", "notas": ""}]


def _dois_turnos():
    """Turno N e N+1 da mesma missão: vida, local e pistas mudam, o resumo e a memória ganham uma linha no fim,
    o histórico desliza (sai a troca mais antiga, entra a nova) e a ação é outra."""
    w1 = initial_world(HEROI, STARTER)
    w1["npcs"] = copy.deepcopy(NPCS)
    w1["local"] = "cais"
    w2 = copy.deepcopy(w1)
    w2["vida"] = int(w1.get("vida") or 12) - 3
    w2["local"] = "ponte velha"
    w2["pistas"] = [*(w1.get("pistas") or []), "pegadas no barro"]
    resumo1 = "\n".join(f"- beat {i}: algo aconteceu no cais" for i in range(1, 6))
    mem1 = "EVENTOS:\n" + "\n".join(f"- [#{i}] evento {i}" for i in range(1, 6))
    hist = [StoryMessage("player" if i % 2 == 0 else "narrator", f"mensagem {i} " + "texto " * 30) for i in range(12)]
    turno1 = dict(world=w1, summary=resumo1, memory_block=mem1, recent=hist[:10],
                  action="<acao_do_jogador>\nSigo pela ponte.\n</acao_do_jogador>")
    turno2 = dict(world=w2, summary=resumo1 + "\n- beat 6: Lia achou pegadas no barro",
                  memory_block=mem1 + "\n- [#6] Lia achou pegadas", recent=hist[:12],
                  action="<acao_do_jogador>\nProcuro pegadas.\n</acao_do_jogador>")
    return turno1, turno2


def _pacote(turno: dict) -> list[dict]:
    return assemble_context(character=HEROI, script=format_script(STARTER), max_recent=4, max_context_tokens=9000,
                            history_max_tokens=600, summary_max_tokens=450, message_max_tokens=180, **turno).messages


def _serial(msgs: list[dict]) -> str:
    return "".join(f"<{m['role']}>{m['content']}" for m in msgs)


def _prefixo_comum(a: str, b: str) -> str:
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return a[:n]


@pytest.mark.parametrize("unica", [False, True])
def test_prefixo_estavel_entre_turnos_com_estados_diferentes(unica):
    turno1, turno2 = _dois_turnos()
    montar = (lambda t: mensagens_unicas(_pacote(t), saga=True)) if unica else _pacote
    a, b = _serial(montar(turno1)), _serial(montar(turno2))
    comum = _prefixo_comum(a, b)
    mundo_fixo, _estado = partes_do_mundo(turno2["world"])
    # Tudo o que não muda entre os dois turnos está no prefixo comum, inteiro: sistema, roteiro, ficha,
    # a parte fixa do mundo (NPCs e missões) e as linhas antigas do resumo.
    for fixo in (PROMPT_UNICO if unica else _pacote(turno2)[0]["content"], format_script(STARTER),
                 format_sheet(HEROI), mundo_fixo, "- beat 5: algo aconteceu no cais"):
        assert fixo in comum
    # O que muda no turno (vida, local, pista nova, memória nova, histórico, ação) vem depois do prefixo.
    resto = b[len(comum):]
    for volatil in ("Local exato do protagonista: ponte velha", "pegadas no barro", "[#6]", "mensagem 11",
                    "Procuro pegadas."):
        assert volatil in resto and volatil not in comum
    assert b.index("\n\nCENA\n\nLocal exato") > len(comum)
    # Passa do limite mínimo de cache de prefixo dos provedores (1.024 tokens) com folga.
    assert estimate_tokens(comum) >= 3000


def test_partes_do_mundo_sao_as_mesmas_linhas_de_format_world():
    turno1, _turno2 = _dois_turnos()
    mundo = turno1["world"]
    mundo["inimigos"] = [{"nome": "Lobo", "vida": 5, "vidaMax": 5, "ativo": True, "zona": "corpo"}]
    mundo["missoes"] = [{"status": "ativa", "titulo": "O sinal", "resumo": "acender o farol"}]
    fixo, estado = partes_do_mundo(mundo)
    # Nenhuma linha some nem aparece: é só a ordem que muda no pacote do narrador.
    assert sorted((fixo + "\n" + estado).split("\n")) == sorted(format_world(mundo).split("\n"))
    assert "Vida:" in estado and "Vida:" not in fixo
    assert "Local exato" in estado and "NPCs presentes na cena" in estado
    assert "- Maíra (guia" in fixo and "Missões:" in fixo and "Época:" in fixo
