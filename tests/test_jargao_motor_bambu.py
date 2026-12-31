"""Jargão do motor fora do que o jogador lê (Plano de Correção do Bambu, item 16 do consolidado; reteste de 24/12).

Evidência jogada: "Resultado do motor" e "rank concedido pelo motor" na Prova da Guilda (bateria de 23/12), "o motor
decide se há teste" (Elos, Sinos e mobile, 22/12), o tutorial do dado com "o número é sempre do servidor", "falta:
vencer um teste ligado a isso" no objetivo, a reação "(previsto)" e jargão de sistema no meio da narração.

As frases do motor que o jogador viu nascem em dois lugares: o narrador repete o vocabulário do roteiro e do prompt
("O rank vem do motor"), e algumas linhas e dicas do próprio servidor citam o motor ou o servidor. Os testes cobrem
os dois: a prosa sai do servidor sem a frase de bastidor, e as linhas/dicas nascem limpas.
"""

from __future__ import annotations

import re
from types import SimpleNamespace

import pytest

from app import tutorial
from app.engine import acao_comum, acao_inimigos, reacoes
from app.engine.prova import PROVA
from app.missions import CATALOG
from app.prosa_limpa import limpar_prosa, sem_jargao_do_motor
from app.sagas import ATOS
from app.story import SYSTEM_PROMPT, NarrativeExtractor, parse_narration
from app.story_progresso import falta_do_marco
from app.turno_etapas import texto_da_cena

# O que o jogador nunca lê: a máquina por trás da cena.
JARGAO = re.compile(r"\b(?:motor|motores|servidor|servidores)\b|RESULTADO_TRAVADO", re.IGNORECASE)


# ----------------------------------------------------------------------------- a prosa do narrador

@pytest.mark.parametrize("prosa", [
    # Prova da Guilda, bateria de 23/12 ("Resultado do motor" na tela).
    "Quitéria ergue a folha da Balança. Resultado do motor: Rank E. Ela sorri e carimba o seu nome.",
    # Consolidado, item 16 ("rank concedido pelo motor").
    "A Balança estala. O rank concedido pelo motor é o E, e Quitéria o anota no livro.",
    # Elos e Sinos, 22/12 ("o motor decide se há teste").
    "Odete cruza os braços. Se você insistir, o motor decide se há teste. O sino da praça bate três vezes.",
    # Tutorial e narração: "servidor" no lugar do dado.
    "O dado rola sobre a mesa. O servidor confirma o sucesso. A corda aguenta o seu peso.",
])
def test_prosa_sai_sem_a_frase_de_bastidor(prosa):
    limpa = limpar_prosa(prosa)
    assert not JARGAO.search(limpa), limpa
    # A ficção em volta fica: só a frase da máquina sai.
    assert limpa.split(".")[0] == prosa.split(".")[0]
    assert limpa.endswith(".")


def test_prosa_sem_jargao_fica_intacta():
    prosa = "A Balança de Aferição pesa as três provas.\n\nQuitéria anota o seu nome: Rank E."
    assert sem_jargao_do_motor(prosa) == prosa
    assert limpar_prosa(prosa) == prosa


def test_paragrafo_so_de_bastidor_some_sem_deixar_buraco():
    prosa = "Você sobe a escada do farol.\n\nO motor rola o teste de Atletismo.\n\nO vento bate na lanterna."
    assert sem_jargao_do_motor(prosa) == "Você sobe a escada do farol.\n\nO vento bate na lanterna."


def test_texto_da_cena_troca_o_que_ja_foi_mostrado():
    """A prosa já foi transmitida ao vivo: a limpeza tem de pedir a troca do texto na tela (evento "troca")."""
    prosa = "Quitéria ergue a folha. Resultado do motor: Rank E. Ela carimba o seu nome."
    texto, mudou = texto_da_cena(prosa, "Nina", "bambu1", {}, {})
    assert mudou
    assert not JARGAO.search(texto)
    assert "Ela carimba o seu nome." in texto


def test_ao_vivo_a_frase_do_motor_nao_chega_a_tela():
    """Ao vivo, a transmissão para antes da palavra; o texto inteiro, limpo, chega pela troca."""
    extrator = NarrativeExtractor()
    bruto = "<narrativa>Quitéria ergue a folha. Resultado do motor: Rank E. Ela carimba o seu nome.</narrativa>"
    transmitido = "".join(extrator.push(pedaco) for pedaco in re.findall(r".{1,7}", bruto, flags=re.S))
    assert not JARGAO.search(transmitido), transmitido
    assert "Quitéria ergue a folha." in transmitido
    # O parse ainda recebe a prosa inteira (a reprova não é dele: a frase sai na limpeza, não a cena toda).
    assert "Ela carimba" in parse_narration(bruto).narrative


def test_narrador_e_avisado_de_nunca_citar_a_maquina():
    regra = next(linha for linha in SYSTEM_PROMPT.splitlines() if "nunca escreva" in linha.lower())
    assert "motor" in regra and "servidor" in regra


# ----------------------------------------------------------------------------- o roteiro que o narrador parafraseia

def test_roteiro_da_prova_nao_ensina_a_palavra_motor_ao_narrador():
    """ "Resultado do motor" e "rank concedido pelo motor" eram a paráfrase da última cena da Prova."""
    textos = [PROVA.objective, PROVA.abertura, *PROVA.beats]
    assert not [t for t in textos if JARGAO.search(t)]


def test_campos_de_tela_das_missoes_sem_jargao():
    """Título, lugar, objetivo e rótulos de marco vão para o cartão, o objetivo e o Diário do jogador."""
    ruins = []
    for script in [*CATALOG.values(), *ATOS.values()]:
        for campo in (script.title, script.place, script.objective, *(m[1] for m in script.markers)):
            if JARGAO.search(str(campo or "")):
                ruins.append(f"{script.id}: {campo}")
    assert not ruins, ruins[:10]


# ----------------------------------------------------------------------------- linhas e dicas do servidor

def test_tutorial_sem_motor_nem_servidor():
    ruins = [d["id"] for d in tutorial.DICAS if JARGAO.search(d["titulo"] + " " + d["texto"])]
    assert not ruins, ruins


def test_falha_no_dominio_sem_servidor():
    heroi = SimpleNamespace(attributes={"percepcao": 1})
    for n in range(200):
        _, linhas, _ = acao_comum._roll_dominion(heroi, {}, {}, f"semente-{n}", "suprema", "missao")
        if any(linha.startswith("Falha no Domínio") for linha in linhas):
            break
    else:
        pytest.fail("nenhuma semente falhou o Domínio")
    assert not [linha for linha in linhas if JARGAO.search(linha)], linhas


def test_reacao_que_faz_o_golpe_errar_nao_diz_previsto(monkeypatch):
    """Sinos, 22/12: "Marca de Linhagem (previsto)" na linha da reação."""
    reacao = {"nome": "Marca de Linhagem", "efeito": {"tipo": "erra"}}
    # Nota 91 (cartão 364): o acerto escolhe entre as reações disponíveis a que evita o golpe (`disponiveis`).
    monkeypatch.setattr(reacoes, "disponiveis", lambda *a, **k: [("marca", reacao)])
    monkeypatch.setattr(reacoes, "pagar", lambda *a, **k: 2)
    monkeypatch.setattr(acao_inimigos, "_sync_pe", lambda *a, **k: None)
    linhas, acerta = acao_inimigos._react_on_hit({"pe": 5}, {}, total=15, player_ac=12)
    assert not acerta
    assert "previsto" not in linhas[0]
    assert linhas[0] == "↺ Reação: Marca de Linhagem (antevê o golpe, -2 PE): o golpe não entra."


def test_falta_do_marco_narrativo_em_lingua_de_jogo():
    """Elos e Sinos, 22/12: "falta: vencer um teste ligado a isso" no objetivo."""
    falta = falta_do_marco({}, {"id": "sinoTocado", "rotulo": "O sino da praça", "tipo": "narrativo"}, {})
    assert falta and "ligado a isso" not in falta
    assert not JARGAO.search(falta)
