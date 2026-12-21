"""Re-ranqueamento de 20/12 (docs/fases/fase-re-ranqueamento.md): o rank da saga é exibição; a trava é outra coisa.

Os valores fixos são o retrato do código antes da mudança (trava, nível e rank de cada ato) e a tabela aprovada.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app import aventuras, guilda
from app.mesa_missoes import embrulhar
from app.missions import CATALOG, mission_by_id
from app.progressao import abaixo_do_nivel, rank_do_roteiro, recompensa_de_conclusao
from app.rotas_sagas import _com_rank_da_saga
from app.sagas import SAGAS, publica

# saga: (id do Ato 1, trava de entrada de sempre, rank novo da saga)
TABELA = {
    "cicatriz-do-multiverso": ("cicatriz-ato-1", None, "C"),
    "colmeia-de-bronze": ("colmeia-ato-1", "E", "C"),
    "cidade-sem-retrato": ("retrato-ato-1", "E", "C"),
    "fendas-do-chamado": ("fendas-ato-1", "D", "C"),
    "cerco-de-urdume": ("urdume-ato-1", "C", "B"),
    "herdeiros-do-inverno-parado": ("herdeiros-ato-1", "C", "B"),
    "coroa-de-ferrugem": ("ferrugem-ato-1", "B", "A"),
    "quatro-mestres-antes-do-ocaso": ("mestres-ato-1", "B", "A"),
    "seis-eras-de-vespera": ("eras-ato-1", "A", "S"),
}
# As 7 sagas que não mudam: rank exibido e trava na mesma letra, como antes.
SEM_MUDANCA = {
    "herdeiro-da-areia-lenta": "A", "companhia-que-bebe-a-terra": "A", "dia-em-que-vespera-caiu": "A",
    "avesso-da-costura": "S", "pacto-das-lanternas-acesas": "S", "legiao-que-ninguem-conta": "S",
    "descida-das-sete-cobrancas": "S",
}
# (número do ato, nível sugerido, rank do ato)
INICIAL = [(1, 1, "E"), (2, 2, "E"), (3, 3, "D"), (4, 4, "D"), (5, 4, "D"), (6, 5, "C")]
MEIO = [(1, 5, "C"), (2, 6, "C"), (3, 6, "C"), (4, 7, "C"), (5, 7, "C"), (6, 8, "B")]
ALTO = [(1, 8, "B"), (2, 9, "B"), (3, 9, "B"), (4, 10, "B"), (5, 10, "B"), (6, 11, "A")]
ATOS_ANTES = {
    "cicatriz-do-multiverso": INICIAL,
    "colmeia-de-bronze": INICIAL,
    "cidade-sem-retrato": INICIAL,
    "fendas-do-chamado": [(1, 3, "D"), (2, 4, "D"), (3, 4, "D"), (4, 5, "C"), (5, 5, "C"), (6, 6, "C")],
    "cerco-de-urdume": MEIO,
    "herdeiros-do-inverno-parado": MEIO,
    "coroa-de-ferrugem": ALTO,
    "quatro-mestres-antes-do-ocaso": ALTO,
    "seis-eras-de-vespera": [(1, 14, "A"), (2, 15, "A"), (3, 15, "A"), (4, 16, "A"), (5, 16, "A"), (6, 17, "S")],
}
CRIPTA = "cripta-de-khorval"


def _heroi(rank: str | None) -> SimpleNamespace:
    atributos = {"forca": 10, "agilidade": 10, "vigor": 10, "intelecto": 10, "presenca": 10, "vontade": 10}
    return SimpleNamespace(sheet={"nivel": 1, "guilda": {"rank": rank, "criadoNaGuilda": True}}, attributes=atributos)


def test_as_tabelas_cobrem_todas_as_sagas():
    assert set(TABELA) | set(SEM_MUDANCA) == set(SAGAS) and set(ATOS_ANTES) == set(TABELA)


# --------------------------------------------------------------------------- a. rank novo exposto


@pytest.mark.parametrize("saga_id", TABELA)
def test_o_rank_novo_aparece_no_cartao_e_no_catalogo(saga_id):
    _ato, trava, novo = TABELA[saga_id]
    saga = SAGAS[saga_id]
    assert guilda.rank_da_saga(saga) == novo
    cartao = _com_rank_da_saga(publica(saga, None), saga, None)
    assert (cartao["rank"], cartao["rankMinimo"]) == (novo, trava)
    assert [a["rank"] for a in cartao["atos"]] == [rank for _n, _nivel, rank in ATOS_ANTES[saga_id]]
    assert [a["rankMinimo"] for a in cartao["atos"]] == [trava, None, None, None, None, None]
    item = next(i for i in aventuras.itens() if i["id"] == saga_id)
    assert item["rank"] == novo


@pytest.mark.parametrize("saga_id", SEM_MUDANCA)
def test_as_outras_sagas_seguem_com_o_rank_do_ato_1(saga_id):
    saga = SAGAS[saga_id]
    assert saga.rank is None
    assert guilda.rank_da_saga(saga) == guilda.rank_de_roteiro(saga.atos[0].script) == SEM_MUDANCA[saga_id]
    assert saga.rank_minimo == SEM_MUDANCA[saga_id]


def test_saga_sem_rank_e_sem_roteiro_vale_e():
    assert guilda.rank_da_saga(SimpleNamespace(rank=None, atos=())) == "E"


# --------------------------------------------------------------------------- b. travas de sempre


@pytest.mark.parametrize("saga_id", TABELA)
def test_a_trava_de_entrada_nao_mudou(saga_id):
    ato_1, trava, _novo = TABELA[saga_id]
    assert guilda.rank_minimo_de_roteiro(ato_1) == (trava, False, 1)
    assert SAGAS[saga_id].rank_minimo == trava


@pytest.mark.parametrize("saga_id", TABELA)
def test_o_heroi_no_rank_da_trava_entra_mesmo_abaixo_do_rank_da_saga(saga_id):
    _ato, trava, _novo = TABELA[saga_id]
    saga = SAGAS[saga_id]
    cartao = _com_rank_da_saga(publica(saga, None), saga, _heroi(trava))
    assert cartao["liberada"] is True and all(a["liberada"] for a in cartao["atos"])


# --------------------------------------------------------------------------- c. prêmio por ato


@pytest.mark.parametrize("saga_id", TABELA)
def test_nivel_e_rank_de_cada_ato_continuam_os_mesmos(saga_id):
    atos = SAGAS[saga_id].atos
    assert [(a.numero, a.script.recommended_level, guilda.rank_de_roteiro(a.script)) for a in atos] == ATOS_ANTES[saga_id]
    assert all(a.script.rank is None for a in atos)


# --------------------------------------------------------------------------- d. Cripta


def test_a_cripta_e_rank_d_com_a_trava_de_sempre():
    cripta = mission_by_id(CRIPTA)
    assert guilda.rank_de_roteiro(cripta) == rank_do_roteiro(cripta) == "D"
    assert guilda.rank_minimo_de_roteiro(CRIPTA) == ("D", False, 1)
    assert cripta.recommended_level == 2
    assert next(i for i in aventuras.itens() if i["id"] == CRIPTA)["rank"] == "D"
    assert embrulhar(CRIPTA).rank_minimo == "D"


def test_a_cripta_paga_na_faixa_d():
    rank = rank_do_roteiro(mission_by_id(CRIPTA))
    for nivel in (1, 4):
        premio = recompensa_de_conclusao(rank, "missao", nivel)
        assert (premio["rank"], premio["xp"], premio["runas"]) == ("D", 480, 80)
    assert not abaixo_do_nivel(rank, 4) and abaixo_do_nivel(rank, 5)


def test_a_cripta_concluida_antes_da_guilda_conta_como_feito_d():
    aventura = {"roteiroId": CRIPTA, "mundo": {"roteiroId": CRIPTA, "objetivoStatus": "concluida"}}
    assert [(f["tipo"], f["rank"]) for f in guilda.feitos_antigos({}, [aventura])] == [("missao", "D")]


def test_so_a_cripta_declara_rank_e_contrato_segue_pela_trava():
    assert [mid for mid, m in CATALOG.items() if m.rank is not None] == [CRIPTA]
    for script in CATALOG.values():
        if script.contrato:
            assert guilda.rank_de_roteiro(script) == script.rank_minimo
