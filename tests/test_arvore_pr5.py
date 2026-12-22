"""Árvore A1 PR5: círculos por tiers explícitos + área +1 PE sem fogo amigo.

Decisões da Missão 7 do Astra aprovadas pelo Erick (21/12): Decisão 1 (tiers de elegibilidade
explícitos por reserva; elegibilidade e execução leem a mesma tabela) e Decisão 6 (área ofensiva
+1 PE, sem fogo amigo). A régua do PR: paridade total de acesso — o tier reproduz a escada que já
valia (PLENA_CIRCLE/MEIA_CIRCLE + ramos marcial/nenhuma) — e a sobretaxa muda só o preço da área
ofensiva.
"""

from app.engine.resolve import resolve_action
from app.engine.sheet import circle_max
from app.story import Character
from app.techniques import (
    TECNICAS,
    area_ofensiva,
    circulo_cobrado,
    circulo_maximo,
    custo_da_tecnica,
    custo_do_catalogo,
    nivel_do_tier,
    tier_da_ficha,
)
from conftest import em_combate

ATTRS = {"forca": 14, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 16, "essencia": 14}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}


def ficha(reserva="plena", nivel=5, via="grimorio", **extra):
    base = {"classeId": "grimorista", "nivel": nivel, "reserva": reserva, "viaId": via, "peMax": 30}
    base.update(extra)
    return base


# ---------------------------------------------------------------- tiers: a escada explícita


def test_tier_reproduz_a_escada_que_ja_valia_nas_tres_reservas_de_pe():
    """Paridade: o tier novo devolve, nível a nível, o mesmo teto que circle_max dava."""
    for reserva in ("plena", "pacto", "meia"):
        for nivel in range(1, 21):
            esperado = max(1, circle_max(reserva, nivel))
            assert tier_da_ficha({"reserva": reserva, "nivel": nivel, "viaId": "grimorio"}) == esperado
            assert circulo_maximo({"reserva": reserva, "nivel": nivel, "viaId": "grimorio"}) == esperado


def test_tier_os_niveis_da_escada_aprovada():
    """A tabela da calibração: plena/pacto 3/5/7/9; meia 5/9/13/17; C1 desde o nível 1."""
    for reserva in ("plena", "pacto"):
        assert [nivel_do_tier(reserva, c) for c in (1, 2, 3, 4, 5)] == [1, 3, 5, 7, 9]
    assert [nivel_do_tier("meia", c) for c in (1, 2, 3, 4, 5)] == [1, 5, 9, 13, 17]


def test_tier_marcial_para_no_primeiro_circulo_para_sempre():
    for nivel in (1, 8, 20):
        assert tier_da_ficha({"reserva": "marcial", "nivel": nivel, "viaId": "aura"}) == 1
    assert nivel_do_tier("marcial", 2) is None


def test_tier_sem_reserva_com_via_e_sem_via():
    """A08: sem reserva com Via alcança o 1º círculo; sem Via, a ficha não usa técnicas (tier 0)."""
    assert tier_da_ficha({"reserva": "nenhuma", "nivel": 20, "viaId": "aura"}) == 1
    assert tier_da_ficha({"reserva": "nenhuma", "nivel": 20}) == 0
    assert nivel_do_tier("nenhuma", 2) is None


def test_cobranca_le_o_mesmo_tier_da_elegibilidade():
    """A divergência corrigida: ficha sem reserva era cobrada como teto 5; agora cobra o tier (1)."""
    sem_reserva = {"reserva": "nenhuma", "nivel": 20, "viaId": "aura"}
    assert circulo_cobrado(4, sem_reserva) == 1
    assert circulo_cobrado(5, {"reserva": "marcial", "nivel": 20, "viaId": "aura"}) == 1
    assert circulo_cobrado(5, ficha(nivel=3)) == 2  # plena nv 3: tier C2
    assert circulo_cobrado(4, ficha(reserva="meia", nivel=9)) == 3  # meia nv 9: tier C3


# ---------------------------------------------------------------- área: +1 PE, sem fogo amigo


def test_area_ofensiva_e_so_a_area_com_dano():
    assert area_ofensiva(TECNICAS["magia_area_fogo"]) is True  # Chuva de Brasa, C2 com dano
    assert area_ofensiva(TECNICAS["magia_cancao_ninar"]) is False  # área de condição, sem dano
    assert area_ofensiva(TECNICAS["grimorio_relampago"]) is False  # ataque, não área


def test_custo_da_area_ofensiva_sobe_um_pe_na_tabela_padrao():
    assert custo_da_tecnica(TECNICAS["magia_area_fogo"], ficha(nivel=5)) == 4  # C2: 3 + 1
    assert custo_da_tecnica(TECNICAS["folego_selo_tempestade"], ficha(nivel=5)) == 6  # C3: 5 + 1
    assert custo_da_tecnica(TECNICAS["aura_onda_choque"], ficha(nivel=3)) == 3  # C1: 2 + 1


def test_custo_sem_sobretaxa_area_sem_dano_truque_e_marcial():
    assert custo_da_tecnica(TECNICAS["magia_cancao_ninar"], ficha(nivel=5)) == 3  # condição: fora
    assert custo_da_tecnica(TECNICAS["folego_lamina_vento"], ficha(nivel=5)) == 0  # truque: grátis
    marcial = {"reserva": "marcial", "nivel": 8, "viaId": "aura"}
    assert custo_da_tecnica(TECNICAS["aura_onda_choque"], marcial) == 1  # Decisão 1: marcial é 1 PE


def test_catalogo_nomeia_o_motivo_do_preco():
    nota = custo_do_catalogo(TECNICAS["magia_area_fogo"], ficha(nivel=5))
    assert nota == {"custoBase": 3, "custoNota": "você paga 4 PE (área: +1 PE)"}
    marcial = custo_do_catalogo(TECNICAS["aura_onda_sismica"], {"reserva": "marcial", "nivel": 8, "viaId": "aura"})
    assert marcial["custoNota"] == "você paga 1 PE (reserva marcial)"  # o motivo antigo não muda


def mundo(**extra):
    base = {"vida": 20, "vidaMax": 20, "pe": 14, "peMax": 14, "energia": 14, "zona": "corpo", "inimigos": [
        {"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 12, "ativo": True, "zona": "corpo",
         "ataque": 4, "dado": 6, "danoMod": 2, "salvaguarda": -20},
        {"id": "b", "nome": "Bandido", "vida": 30, "vidaMax": 30, "ca": 10, "ativo": True}],
        "aliados": [{"nome": "Sombra Aliada", "vida": 20, "vidaMax": 20, "rodadas": 3,
                     "ataque": 4, "dado": 6, "danoMod": 0}]}
    base.update(extra)
    return base


def test_area_no_motor_cobra_a_sobretaxa_e_nunca_acerta_aliado():
    """Sem fogo amigo: a área fere os inimigos, cobra 3+1 PE e não toca aliado nem o herói."""
    sheet = {"classeId": "grimorista", "nivel": 3, "reserva": "plena", "viaId": "grimorio", "peMax": 14,
             "salvaguardas": ["intelecto", "percepcao"], "tecnicasConcedidas": ["magia_area_fogo"],
             "deck": ["magia_area_fogo"]}
    heroi = Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), sheet)
    res = resolve_action(character=heroi, world=em_combate(mundo()), action="lanço Chuva de Brasa",
                         intent=TECNICA, seed="pr5", mode="missao", profile="normal", abertura=False, now=0)
    assert res["mundo"]["pe"] == 14 - 4  # a sobretaxa chegou à cobrança do motor
    assert res["mundo"]["inimigos"][0]["vida"] < 60 and res["mundo"]["inimigos"][1]["vida"] < 30
    assert res["mundo"]["aliados"][0]["vida"] == 20  # aliado intacto: a área não o alcança


# ---------------------------------------------------------------- tela: o tier no estado da Árvore


def test_estado_da_arvore_traz_o_tier_do_heroi_e_o_circulo_de_cada_no():
    from app.arvore_tela import estado_arvore

    estado = estado_arvore(ficha(nivel=5), ATTRS, 0)
    assert estado["tier"] == {"circulo": 3, "nome": "IV — Assinatura",
                              "proximoCirculo": 4, "proximoNivel": 7}
    no = next(n for n in estado["nos"] if n["id"] == "folego_selo_tempestade")
    assert no["circulo"] == no["camada"] == 3
