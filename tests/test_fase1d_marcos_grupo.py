"""Fase 1d+1e, Frente A (campanha em grupo): marco de chegada e o marco do atalho.

- "Chegar à Ponte" travava: o marco só contava com um teste novo vencido no mesmo turno, e "chego à Ponte" nem
  pedia teste. Agora chegar é o evento que credita (pelo narrador ou pela própria ação).
- "Descobrir quem oferece o atalho" nunca marcava: estava ligado à Zuleica, que recusa o atalho. Quem oferece é o
  Severino: descobrir, vencer, entregar ou acusar o Severino credita.
- O marco aberto mostra na tela o que falta.
"""

from app.grupo_provas import PROVAS_1, PROVAS_2

from app.story import Character, initial_world, validate_narrator_patch
from app.story_progresso import falta_do_marco

ATTRS = {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}


def _mundo(script):
    return initial_world(Character("c1", "u1", "Lia", "Porto", "Errante", "conceito", dict(ATTRS)), script)


def test_chegar_a_ponte_credita_sem_teste_quando_o_narrador_marca():
    w = _mundo(PROVAS_2)
    _patch, updates = validate_narrator_patch(w, {"marcos": {"pontePerto": True}}, "Corro pela estrada e chego à Ponte Velha",
                                              progresso={"testes": [], "inimigoCaiu": False})
    assert updates.get("marcos", {}).get("pontePerto") is True


def test_chegar_a_ponte_credita_pela_acao_mesmo_sem_o_narrador():
    w = _mundo(PROVAS_2)
    _patch, updates = validate_narrator_patch(w, {}, "Vou até a ponte velha com a espada na mão",
                                              progresso={"testes": [], "inimigoCaiu": False})
    assert updates.get("marcos", {}).get("pontePerto") is True


def test_ir_a_outro_lugar_nao_credita_a_ponte():
    w = _mundo(PROVAS_2)
    _patch, updates = validate_narrator_patch(w, {}, "Vou até a Estrada do Relento", progresso={"testes": []})
    assert "pontePerto" not in (updates.get("marcos") or {})
    # E um marco que não é de chegada continua pedindo progresso real.
    _patch, updates = validate_narrator_patch(w, {"marcos": {"pontePerto": True}}, "Olho em volta", progresso={"testes": []})
    assert "pontePerto" not in (updates.get("marcos") or {})


def test_acusar_o_severino_credita_o_marco_do_atalho():
    w = _mundo(PROVAS_1)
    _patch, updates = validate_narrator_patch(w, {}, "Acuso Severino Atalho diante do examinador: ele vende carimbo",
                                              progresso={"testes": []})
    assert updates.get("marcos", {}).get("atalhoDescoberto") is True


def test_vencer_o_severino_credita_o_marco_do_atalho():
    w = _mundo(PROVAS_1)
    for inimigo in w["inimigos"]:
        if inimigo["id"] == "severino_atalho":
            inimigo["vida"] = 0
    _patch, updates = validate_narrator_patch(w, {}, "Guardo a espada", progresso={"testes": [], "inimigoCaiu": True})
    assert updates.get("marcos", {}).get("atalhoDescoberto") is True


def test_falar_da_zuleica_sem_o_severino_nao_marca_e_a_tela_diz_o_que_falta():
    w = _mundo(PROVAS_1)
    _patch, updates = validate_narrator_patch(w, {"marcos": {"atalhoDescoberto": True}}, "Converso com a rival",
                                              progresso={"testes": []})
    assert "atalhoDescoberto" not in (updates.get("marcos") or {})
    marco = next(m for m in w["marcosConclusao"] if m["id"] == "atalhoDescoberto")
    assert falta_do_marco(w, marco) == "descobrir, vencer ou acusar Severino Atalho"
    ponte = next(m for m in _mundo(PROVAS_2)["marcosConclusao"] if m["id"] == "pontePerto")
    assert falta_do_marco(_mundo(PROVAS_2), ponte) == "chegar lá (diga que vai até o lugar)"
