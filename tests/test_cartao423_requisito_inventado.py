"""Cartão 423 (Bambu, 31/12, Ato 4 da Cicatriz): o narrador pediu nível 5 de uma heroína que acabara de chegar ao nível 5.

A exigência aparecia e sumia, e o ato concluiu na mesma sessão: não havia trava no jogo. Nível e rank só travam antes de
entrar (app/guilda.acesso, a Torre); dentro da missão nenhum roteiro pede um nem outro. A frase que condiciona a cena a
nível ou rank sai da prosa, do <estado> e do histórico, como o bastidor (app/prosa_limpa.requisito_inventado), e a regra
entra no prompt do narrador.
"""

import re

import pytest

from app.prosa_limpa import REQUISITO_INVENTADO, _fold, estado_sem_prompt, limpar_prosa, requisito_inventado
from app.prosa_limpa import sem_jargao_do_motor, sem_requisito_inventado
from app.story import SYSTEM_PROMPT, parse_narration

CENA = "As pontes de sal rangem sob os seus pés. Vesta ergue a última brasa e espera a sua resposta."


@pytest.mark.parametrize("exigencia", [
    "O Cobrador de Horas avisa que a fronteira só se abre para quem chegou ao nível 5.",
    "A passagem exige nível 5, e você ainda não está pronta.",
    "Você precisa alcançar o nível 5 antes de atravessar a ponte.",
    "Somente heróis de nível 6 ou mais podem entrar em Cinzário.",
    "Os guardas só deixam passar caçadores de rank C.",
    "A Guilda pede rank C para este trecho da travessia.",
    "Seu nível ainda é insuficiente para enfrentar o Cobrador.",
    "Falta chegar ao nível 5 para seguir viagem.",
    "Você está abaixo do nível que a ponte aceita.",
    "Nível 5 para passar, diz a placa de ferro.",
])
def test_exigencia_de_nivel_ou_rank_sai_e_a_cena_fica(exigencia):
    assert requisito_inventado(exigencia)
    assert sem_requisito_inventado(f"{exigencia} {CENA}") == CENA
    assert limpar_prosa(f"{CENA}\n\n{exigencia}", {}) == CENA


@pytest.mark.parametrize("prosa", [
    "Brígida Tenaz, caçadora de rank B, aponta o arco para a soleira.",
    "O nível da água sobe até os joelhos e o cais range.",
    "Você sente o corpo mais firme: a última luta te levou ao nível 5.",
    "A Guilda do Arremate mandou uma caçadora experiente com você.",
    "Vesta precisa de ajuda para reacender o fogo de Cinzário.",
    "O relógio no peito do Cobrador marca cinco horas.",
])
def test_prosa_comum_fica(prosa):
    assert not requisito_inventado(prosa)
    assert limpar_prosa(prosa, {}) == prosa


@pytest.mark.parametrize("linha_do_motor", [
    "Para C falta: chegar ao nível 5.",  # a Guilda (app/guilda.faltas)
    "Você já sabe, falta fôlego: destrava no nível 5.",  # a Árvore
    "A Torre recebe heróis a partir do nível 3 (Brisa está no 2).",
])
def test_linha_do_motor_nao_passa_pelo_filtro(linha_do_motor):
    """O filtro é da fala do narrador: as linhas do motor chegam por outro caminho e o histórico as mostra inteiras."""
    assert sem_jargao_do_motor(linha_do_motor) == linha_do_motor


def test_na_prova_o_rank_e_a_cena():
    fala = "A examinadora explica que os contratos do porto exigem rank D."
    assert limpar_prosa(f"{CENA} {fala}", {"prova": {"cd": 12}}) == f"{CENA} {fala}"
    assert limpar_prosa(f"{CENA} {fala}", {}) == CENA


def test_exigencia_nao_vira_objetivo_nem_pista_guardada():
    estado = estado_sem_prompt({"objetivo": "Chegar ao nível 5 para atravessar a fronteira de Metrônomo",
                                "pistas": ["A ponte só aceita quem tem rank C.", "Vesta guarda as últimas brasas."],
                                "beat": "Você chega à fronteira de Metrônomo."})
    assert estado["objetivo"] == ""
    assert estado["pistas"] == ["Vesta guarda as últimas brasas."]
    assert estado["beat"] == "Você chega à fronteira de Metrônomo."


def test_narracao_inteira_de_exigencia_reprova_e_pede_outra():
    bruto = ("<narrativa>O Cobrador exige nível 5 para deixar você voltar.</narrativa>"
             '<estado>{"beat":"O Cobrador bloqueia a fronteira."}</estado>')
    assert parse_narration(bruto).narrative == ""  # vazia: _usable_prose reprova e entra a nova tentativa ou a reserva


def test_regra_no_prompt_do_narrador():
    regra = next(linha for linha in SYSTEM_PROMPT.splitlines() if "Nível e rank não travam" in linha)
    assert "dentro da missão" in regra and "requisito" in regra
    # o eco da própria regra na prosa também sai (não condiciona, mas fala de nível e rank como trava)
    assert re.search(r"\bnivel\b", _fold(regra))


def test_catalogo_nao_pede_nivel_nem_rank_dentro_da_missao():
    """Varredura: nenhum roteiro (missão, contrato, rotina, ato de saga, campanha em grupo, Torre) põe nível ou rank
    como exigência na abertura, no objetivo, nos beats ou nos marcos, onde o narrador leria e repetiria."""
    from app.grupo_historias import HISTORIAS
    from app.missions import CATALOG
    from app.rotina import ROTINAS
    from app.sagas import SAGAS

    roteiros = [*CATALOG.values(), *ROTINAS.values(), *(a.script for s in SAGAS.values() for a in s.atos if a.script),
                *(a.script for c in HISTORIAS.values() for a in c.atos)]
    assert len(roteiros) > 50
    achados = []
    for script in roteiros:
        textos = [script.objective, getattr(script, "abertura", "") or "", *(script.beats or ()),
                  *(str(m[1]) for m in (script.markers or ()))]
        achados += [f"{script.id}: {t[:80]}" for t in textos if t and REQUISITO_INVENTADO.search(_fold(t))]
    assert achados == []
