"""Cartão 154: marcos que viram no mesmo turno ficam em ``marcosOrdem`` na ordem do roteiro.

``registrar_ordem`` é chamada várias vezes no mesmo turno (escolhas, npcs, fuga, mesa, fluxo do turno); cada
chamada anexava na ordem da chamada. No playtest da Escolta o destino da carga saiu antes da emboscada.
"""
from app.desfecho import foi_pulado
from app.story_progresso import registrar_ordem

MARCOS = [{"id": "pistaCais", "rotulo": "Pista do cais", "tipo": "narrativo"},
          {"id": "pistaFarol", "rotulo": "Pista do farol", "tipo": "narrativo"},
          {"id": "emboscada", "rotulo": "Emboscada vencida", "tipo": "inimigo"},
          {"id": "destino", "rotulo": "Destino da carga", "tipo": "final"}]


def _mundo(marcos=MARCOS, turno=4, **progresso):
    return {"marcosConclusao": [dict(m) for m in marcos],
            "progressoConclusao": {m["id"]: False for m in marcos} | progresso, "turnoAtual": turno}


def _creditar(mundo, *ids):
    antes = dict(mundo["progressoConclusao"])
    for i in ids:
        mundo["progressoConclusao"][i] = True
    return registrar_ordem(mundo, antes)


def _ids(mundo):
    return [(m["id"], m["estado"], m["turno"]) for m in mundo["marcosOrdem"]]


def test_destino_creditado_antes_da_emboscada_no_mesmo_turno_sai_na_ordem_do_roteiro():
    mundo = _mundo(pistaCais=True, pistaFarol=True)
    mundo["marcosOrdem"] = [{"id": "pistaCais", "turno": 1, "estado": "cumprido"},
                            {"id": "pistaFarol", "turno": 2, "estado": "cumprido"}]
    _creditar(mundo, "destino")
    _creditar(mundo, "emboscada")
    assert _ids(mundo) == [("pistaCais", "cumprido", 1), ("pistaFarol", "cumprido", 2),
                           ("emboscada", "cumprido", 4), ("destino", "cumprido", 4)]


def test_dois_narrativos_do_mesmo_turno_em_chamadas_separadas_na_ordem_inversa():
    mundo = _mundo()
    _creditar(mundo, "pistaFarol")
    _creditar(mundo, "pistaCais")
    assert [m["id"] for m in mundo["marcosOrdem"]] == ["pistaCais", "pistaFarol"]


def test_turnos_diferentes_nao_se_reordenam():
    mundo = _mundo(turno=3)
    _creditar(mundo, "pistaFarol")
    mundo["turnoAtual"] = 5
    _creditar(mundo, "pistaCais")
    assert _ids(mundo) == [("pistaFarol", "cumprido", 3), ("pistaCais", "cumprido", 5)]


def test_pulados_do_turno_entram_antes_do_final_que_os_ultrapassou_mesmo_creditado_primeiro():
    mundo = _mundo(pistaCais=True)
    mundo["marcosOrdem"] = [{"id": "pistaCais", "turno": 1, "estado": "cumprido"}]
    assert _creditar(mundo, "destino") == ["pistaFarol"]
    _creditar(mundo, "emboscada")
    assert foi_pulado(mundo["progressoConclusao"]["pistaFarol"])
    assert _ids(mundo) == [("pistaCais", "cumprido", 1), ("pistaFarol", "pulado", 4),
                           ("emboscada", "cumprido", 4), ("destino", "cumprido", 4)]


def test_narrativo_cumprido_antes_do_chefe_no_mesmo_turno_fica_antes_do_pulado():
    mundo = _mundo()
    _creditar(mundo, "pistaCais")
    _creditar(mundo, "emboscada")
    assert _ids(mundo) == [("pistaCais", "cumprido", 4), ("pistaFarol", "pulado", 4), ("emboscada", "cumprido", 4)]


def test_pulado_que_no_roteiro_vem_depois_do_chefe_ainda_entra_antes_dele():
    marcos = [{"id": "emboscada", "rotulo": "Emboscada vencida", "tipo": "inimigo"},
              {"id": "pistaTarde", "rotulo": "Pista tardia", "tipo": "narrativo"}]
    mundo = _mundo(marcos)
    assert _creditar(mundo, "emboscada") == ["pistaTarde"]
    assert _ids(mundo) == [("pistaTarde", "pulado", 4), ("emboscada", "cumprido", 4)]


def test_mundo_gravado_antigo_sem_marcos_ordem_entra_na_ordem_do_roteiro():
    mundo = _mundo(pistaCais=True, pistaFarol=True, emboscada=True)
    registrar_ordem(mundo, dict(mundo["progressoConclusao"]))
    assert [m["id"] for m in mundo["marcosOrdem"]] == ["pistaCais", "pistaFarol", "emboscada"]


def test_campo_como_e_estado_sobrevivem_a_reordenacao():
    mundo = _mundo()
    _creditar(mundo, "pistaFarol")
    mundo["marcosOrdem"][0]["como"] = "teste de Percepção"
    _creditar(mundo, "pistaCais")
    assert mundo["marcosOrdem"][1] == {"id": "pistaFarol", "turno": 4, "estado": "cumprido", "como": "teste de Percepção"}
