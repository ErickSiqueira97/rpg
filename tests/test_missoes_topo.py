"""Plano de 15/12, item 1: as 6 missões solo do rank A e as 3 do rank S. Cada uma passa pelas mesmas conferências
das missões solo das fases anteriores (rank, mapa, pintura prevista, bestiário e jornada de ponta a ponta pela API)
e segue o balanceamento das missões A e S que já existiam."""

import pytest

from app.grupo_historias import HISTORIAS
from app.missions import CATALOG
from app.missoes_topo import MISSOES_TOPO
from tests import test_grupo_c5 as c5
from tests import test_referencias_fase2 as fase2
from tests.test_fase1_sagas_api import dados_no_maximo  # noqa: F401

# missão -> (rank, nível, decisão final do jogador, mundo no bestiário)
SOLO_TOPO = {
    "missao-casa-das-criancas-de-ferro": (
        "A", 11, "Decido fechar a Casa do Fole e levar todas as crianças para Pedralva.", "Gume"),
    "missao-menina-que-segura-a-tempestade": (
        "A", 12, "Decido convencer o mestre-vidreiro a parar de cavar as dunas velhas.", "Areal das Horas"),
    "missao-homem-que-desfia-os-anos": (
        "A", 13, "Decido entregar o Desfiador à Casa do Fuso, na cela ao lado de Leonor.", "Urdume"),
    "missao-casa-que-anda-sobre-a-tinta": (
        "A", 14, "Decido quebrar o pacto e soltar o Coração de Pigmento na Aquarela.", "Aquarela"),
    "missao-palavra-que-o-comendador-levou": (
        "A", 15, "Decido entregar o testamento e o Solar dos Sinos ao filho do Relento.", "Véspera"),
    "missao-tres-que-cavam-a-cinza": (
        "A", 16, "Decido deixar a Seiva com o Jardineiro e voltar de mãos vazias.", "Cinzário"),
    "missao-camaras-do-relogio-que-testa": (
        "S", 18, "Decido deixar a Voz funcionando com os engenheiros livres e uma trava nova.", "Metrônomo"),
    "missao-escada-que-fura-o-teto-do-rasgo": (
        "S", 19, "Decido furar o teto e deixar o céu entrar na vila dos Cavadores.", "o Rasgo"),
    "missao-pedido-que-vira-vidro": (
        "S", 20, "Decido fazer um último pedido para que nenhuma criança vire vidro de novo.", "Areal das Horas"),
}
MAR = ("mar", "mare", "porto", "navio", "sal", "onda", "barco")
ANTIGAS = ("missao-correio-que-entrega-ontem", "missao-muralha-de-brumal")


def test_missoes_registradas_no_rank_certo_com_mapa_e_pintura(monkeypatch):
    assert {m.id for m in MISSOES_TOPO} == set(SOLO_TOPO)
    monkeypatch.setattr(fase2, "MISSOES_C6", MISSOES_TOPO)
    monkeypatch.setattr(fase2, "SOLO_C6", SOLO_TOPO)
    fase2.test_missoes_solo_registradas_no_rank_certo_com_mapa_e_pintura()


def test_fecha_o_alvo_de_missoes_solo_no_topo():
    """Alvo do mapeamento: 7 missões solo no rank A e 4 no rank S (sem contar contratos)."""
    solo = [m for m in CATALOG.values() if not m.contrato]
    assert sum(m.rank_minimo == "A" for m in solo) == 7
    assert sum(m.rank_minimo == "S" for m in solo) == 4


def test_balanceamento_segue_as_missoes_que_ja_existiam():
    """Vida, CA, ataque, dano médio e CD das pistas nunca caem quando o nível sobe, contando as missões A e S antigas."""
    def numeros(m):
        st = dict(m.final_enemy_stats)
        dano = st["qtdDados"] * (st["dado"] + 1) / 2 + st["danoMod"]
        cds = [p["cd"] for p in m.atores[0]["pistas"]]
        return (m.final_enemy[2], m.final_enemy[3], st["ataque"], dano, min(cds), max(cds))

    todas = sorted([*MISSOES_TOPO, *(CATALOG[a] for a in ANTIGAS)], key=lambda m: m.recommended_level)
    for antes, depois in zip(todas, todas[1:]):
        for a, b in zip(numeros(antes), numeros(depois)):
            assert b >= a, (antes.id, depois.id, numeros(antes), numeros(depois))
    for m in MISSOES_TOPO:
        assert len(m.beats) == 5 and len(m.atores) == 1 and len(m.atores[0]["pistas"]) == 4, m.id
        assert [k for _c, _r, k in m.markers] == ["narrativo", "inimigo", "final"], m.id


def test_titulos_novos_sem_repetir_e_sem_mar():
    todos = [s.title for s in CATALOG.values()] + [h.title for h in HISTORIAS.values()]
    assert len(todos) == len(set(todos))
    for m in MISSOES_TOPO:
        assert not any(p in c5._fold(m.title).split() for p in MAR), m.title


def test_nome_de_obra_nao_aparece_no_jogo():
    proibidos = (
        "neverland", "pinoquio", "grilo", "baleia", "mononoke", "princesa", "encanto", "madrigal", "howl",
        "calcifer", "kane", "rosebud", "guy fawkes", "parlamento", "hal", "nave", "portal", "bolo", "gurren",
        "lagann", "kamina", "simon", "torre de deus", "madoka", "kyubey", "bruxa", "monstros s.a", "tenma", "johan",
        "lecter", "clarice", "elixir", "ilha", "joia da alma", "garota magica",
    )
    for m in MISSOES_TOPO:
        texto = c5._fold(" ".join((m.title, m.place, m.objective, *m.beats, m.abertura, str(m.atores))))
        palavras = set(texto.split())
        assert not any((p in palavras) if " " not in p else (p in texto) for p in proibidos), m.id


@pytest.mark.asyncio
@pytest.mark.parametrize("mid", list(SOLO_TOPO))
async def test_missao_de_ponta_a_ponta(tmp_path, dados_no_maximo, mid, monkeypatch):  # noqa: F811
    monkeypatch.setattr(fase2, "SOLO_C6", SOLO_TOPO)
    await fase2.test_missao_solo_de_ponta_a_ponta(tmp_path, dados_no_maximo, mid)
