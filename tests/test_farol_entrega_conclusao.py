"""Farol: a missão concluía sem a entrega da caixa acontecer (reteste do Bambu, 23/12).

O motor disse "Ninguém com esse nome está aqui para receber a caixa de Maíra: ela segue com você" e, no mesmo turno, a
escolha final foi creditada: a missão concluiu e pagou. Três causas, todas no motor (docs/fases/fase-farol-custodia-entrega.md):

1. Quem recebe era conferido só pelo nome que a tela mostra ("Elói Varela"): "ao faroleiro" e "ao Guardião" falhavam.
2. O chip do desfecho "Entregar a caixa a quem a espera" lia "quem" como nome de pessoa e nunca entregava.
3. A decisão final contava as palavras ("decido", "entrego a caixa"), não o resultado da entrega.

Sem rede e sem IA: o motor puro (resolve_action) e, por cima do mundo que ele devolve, a validação do patch do
narrador (validate_narrator_patch), que é quem marca o fim e libera a recompensa.
"""

import pytest

from app.desfecho import opcoes, texto_da_opcao
from app.story import validate_narrator_patch
from tests.test_farol_cluster_bambu import SEM_TESTE, _agir, _caixa, _guardiao, _na_galeria, d20  # noqa: F401

CHIP_ENTREGA = texto_da_opcao("Entregar a caixa a quem a espera")


def _no_fim(desfecho="convencido", local="Galeria da lanterna"):
    """Causa descoberta e Guardião superado: só falta o destino da caixa (o ponto do relato)."""
    world = _na_galeria()
    guardiao = _guardiao(world)
    if desfecho == "convencido":
        guardiao.update({"superado": True, "convencido": True})
    elif desfecho == "rendido":
        guardiao.update({"superado": True, "rendido": True})
    else:  # caiu em combate: 0 PV, sem rendição
        guardiao.update({"vida": 0})
    world["progressoConclusao"]["guardiaoDerrotado"] = True
    world["local"] = local
    return world


def _turno_completo(world, texto, patch_narrador=None):
    """Motor primeiro, narrador depois: a mesma ordem de app/turno_etapas.montar_mundo."""
    res = _agir(world, texto, SEM_TESTE)
    patch = patch_narrador if patch_narrador is not None else {
        "marcos": {"escolhaFinal": True}, "objetivoStatus": "concluida"}
    limpo, updates = validate_narrator_patch(res["mundo"], dict(patch), texto, progresso={"testes": [], "inimigoCaiu": False})
    return res, limpo, updates


def test_o_chip_de_entrega_existe_no_desfecho_do_farol():
    assert "Entregar a caixa a quem a espera" in opcoes(_no_fim())
    assert CHIP_ENTREGA == "Decido: entregar a caixa a quem a espera."


# ------------------------------------------------------------------ (a) a entrega funciona no caminho pretendido


@pytest.mark.parametrize("desfecho", ["convencido", "rendido"])
@pytest.mark.parametrize("texto", [CHIP_ENTREGA, "Entrego a caixa ao faroleiro.", "Entrego a caixa ao Guardião.",
                                   "Entrego a caixa ao Elói.", "Entrego a caixa a quem a espera, sem abrir."])
def test_entrega_ao_eloi_superado_por_qualquer_nome_dele(d20, texto, desfecho):
    d20(15)
    res = _agir(_no_fim(desfecho), texto, SEM_TESTE)
    caixa = _caixa(res["mundo"])
    assert caixa["portador"].startswith("Elói Varela"), res["linhas"]
    assert not any("Ninguém" in linha for linha in res["linhas"]), res["linhas"]
    assert any(linha.startswith("📦 Você entrega a caixa de Maíra") for linha in res["linhas"]), res["linhas"]


@pytest.mark.parametrize("texto", [CHIP_ENTREGA, "Entrego a caixa ao faroleiro."])
def test_entrega_feita_conclui_a_missao(d20, texto):
    d20(15)
    res, limpo, updates = _turno_completo(_no_fim(), texto)
    assert _caixa(res["mundo"])["portador"].startswith("Elói Varela"), res["linhas"]
    assert (updates.get("marcos") or {}).get("escolhaFinal"), updates
    assert limpo.get("objetivoStatus") == "concluida", (limpo, updates)


def test_entrega_feita_conclui_mesmo_sem_o_narrador_marcar(d20):
    d20(15)
    _res, limpo, updates = _turno_completo(_no_fim(), CHIP_ENTREGA, patch_narrador={})
    assert (updates.get("marcos") or {}).get("escolhaFinal") and limpo.get("objetivoStatus") == "concluida", updates


def test_antes_da_revelacao_o_nome_real_nao_vaza(d20):
    """Sem a revelação, "faroleiro" (do nome real) não identifica o Guardião: o segredo não sai pela entrega."""
    d20(15)
    world = _na_galeria(revelado=False)
    _guardiao(world).update({"superado": True, "convencido": True})
    world["progressoConclusao"]["guardiaoDerrotado"] = True
    res = _agir(world, "Entrego a caixa ao faroleiro.", SEM_TESTE)
    assert _caixa(res["mundo"])["portador"] == "protagonista", res["linhas"]
    res = _agir(world, "Entrego a caixa ao Guardião.", SEM_TESTE)
    assert _caixa(res["mundo"])["portador"].startswith("Guardião"), res["linhas"]


# ------------------------------------------------------------------ (b) entrega impossível não conclui nem paga


@pytest.mark.parametrize("texto", [CHIP_ENTREGA, "Entrego a caixa ao Elói.", "Entrego a caixa ao faroleiro."])
def test_eloi_caido_em_combate_nao_recebe_e_a_missao_nao_conclui(d20, texto):
    """Ninguém de pé para receber: a caixa segue com a heroína, e nem o narrador nem o motor fecham a missão."""
    d20(15)
    res, limpo, updates = _turno_completo(_no_fim("combate"), texto)
    assert _caixa(res["mundo"])["portador"] == "protagonista", res["linhas"]
    assert any(linha.startswith("📦") and "segue com você" in linha for linha in res["linhas"]), res["linhas"]
    assert not (updates.get("marcos") or {}).get("escolhaFinal"), updates
    assert not updates.get("decisaoFinalDoMotor"), updates
    assert limpo.get("objetivoStatus") != "concluida", limpo
    assert not res["mundo"]["progressoConclusao"].get("escolhaFinal")


def test_entrega_a_quem_nao_esta_nao_conclui(d20):
    """Maíra ficou no cais e não está no painel: entregar a ela na galeria não acontece e não decide o fim."""
    d20(15)
    res, limpo, updates = _turno_completo(_no_fim(), "Entrego a caixa à Maíra.")
    assert _caixa(res["mundo"])["portador"] == "protagonista", res["linhas"]
    assert not (updates.get("marcos") or {}).get("escolhaFinal") and limpo.get("objetivoStatus") != "concluida", updates


def test_entrega_recusada_tambem_nao_fica_guardada_como_decisao_antecipada(d20):
    """Antes da hora (Guardião de pé), a entrega recusada não vira decisão guardada que fecharia a missão depois."""
    d20(15)
    world = _na_galeria()
    res = _agir(world, "Entrego a caixa à Maíra, de uma vez por todas.", SEM_TESTE)
    _limpo, updates = validate_narrator_patch(res["mundo"], {}, "Entrego a caixa à Maíra, de uma vez por todas.",
                                              progresso={"testes": [], "inimigoCaiu": False})
    assert "decisaoAntecipada" not in updates, updates


@pytest.mark.parametrize("texto", ["Decido: esconder a caixa.", "Decido: abrir a caixa."])
def test_as_outras_escolhas_finais_seguem_concluindo(d20, texto):
    """Esconder e abrir não são entrega: a correção não trava os outros destinos da caixa."""
    d20(15)
    _res, limpo, updates = _turno_completo(_no_fim("combate"), texto)
    assert (updates.get("marcos") or {}).get("escolhaFinal") and limpo.get("objetivoStatus") == "concluida", updates
