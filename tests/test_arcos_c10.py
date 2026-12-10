"""Fase C10: arcos restantes das Referências, um por PR. Cada missão nova passa pelas mesmas conferências das
missões solo da Fase C6 (rank, mapa, pintura, bestiário e ensaio de ponta a ponta pela API)."""

import pytest

from app.grupo_historias import HISTORIAS
from app.missions import CATALOG
from app.missoes_c10 import MISSOES_C10
from tests import test_grupo_c5 as c5
from tests import test_referencias_fase2 as fase2
from tests.test_fase1_sagas_api import dados_no_maximo  # noqa: F401

# missão -> (rank, nível, decisão final do jogador, mundo no bestiário)
SOLO_C10 = {
    "missao-estalagem-nomes-riscados": (
        "C", 7, "Decido queimar o livro de hóspedes e devolver todos os nomes.", "Cinzário"),
    "missao-correio-que-entrega-ontem": (
        "A", 13, "Decido lacrar a caixa velha para sempre e deixar as cartas com o Mastim.", "Metrônomo"),
    "missao-exame-dos-cartografos": (
        "D", 4, "Decido entregar a examinadora à Casa dos Cartógrafos com o caderno vermelho.", "Aquarela"),
    "missao-torneio-da-taca-rachada": (
        "B", 10, "Decido quebrar a taça rachada e libertar os ecos presos.", "o Rasgo"),
    "missao-muralha-de-brumal": (
        "S", 17, "Decido abrir os portões da cidade murada e deixar os exilados voltarem.", "Avesso"),
}
# Vocabulário de mar no título (no máximo 1 em 5 nomes) e títulos já usados nas fases anteriores.
MAR = ("mar", "mare", "porto", "navio", "sal", "onda", "barco")


def test_missoes_registradas_no_rank_certo_com_mapa_e_pintura(monkeypatch):
    assert {m.id for m in MISSOES_C10} == set(SOLO_C10)
    monkeypatch.setattr(fase2, "MISSOES_C6", MISSOES_C10)
    monkeypatch.setattr(fase2, "SOLO_C6", SOLO_C10)
    fase2.test_missoes_solo_registradas_no_rank_certo_com_mapa_e_pintura()


def test_titulos_novos_sem_repetir_e_sem_mar():
    todos = [s.title for s in CATALOG.values()] + [h.title for h in HISTORIAS.values()]
    assert len(todos) == len(set(todos))
    for m in MISSOES_C10:
        assert not any(p in c5._fold(m.title).split() for p in MAR), m.title


def test_nome_de_obra_nao_aparece_no_jogo():
    proibidos = ("caderno da morte", "shinigami", "kira", "chihiro", "yubaba", "death note", "steins", "geralt", "micro-ondas", "laboratorio", "hunter", "licenca de cacador", "mob psycho", "graal", "servo", "yusuke", "torneio das trevas", "titas", "evangelion", "equipamento de manobra")
    for m in MISSOES_C10:
        texto = c5._fold(" ".join((m.title, m.place, m.objective, *m.beats, m.abertura, str(m.atores))))
        assert not any(p in texto for p in proibidos), m.id


@pytest.mark.asyncio
@pytest.mark.parametrize("mid", list(SOLO_C10))
async def test_missao_de_ponta_a_ponta(tmp_path, dados_no_maximo, mid, monkeypatch):  # noqa: F811
    monkeypatch.setattr(fase2, "SOLO_C6", SOLO_C10)
    await fase2.test_missao_solo_de_ponta_a_ponta(tmp_path, dados_no_maximo, mid)
