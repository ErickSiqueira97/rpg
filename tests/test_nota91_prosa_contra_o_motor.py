"""Nota 91, frente Narração (auditoria jogada de 30/12, Caçada do Crocodilo).

A prosa dizia que o crocodilo "tomba imóvel" e ele seguia na luta com 1 PV, e dizia "você se solta, escapando do
aperto" com o herói ainda Agarrado. A conferência da narração (app/memory.validar) agora recusa as duas.
"""

from app.memory import conferir_de_pe_e_preso, validar


def _mundo(vida_croc=1, condicoes=()):
    return {"vida": 12, "vidaMax": 21, "condicoes": list(condicoes),
            "inimigos": [{"id": "croc", "nome": "Crocodilo", "vida": vida_croc, "vidaMax": 8, "ativo": True}]}


def test_inimigo_de_pe_nao_tomba_na_prosa():
    problemas = conferir_de_pe_e_preso("Seu golpe abre o couro e o Crocodilo tomba imóvel na lama.", _mundo())
    assert problemas and problemas[0].startswith("INIMIGO DE PÉ: Crocodilo segue na luta (1 PV)")
    # Sem o nome, com um inimigo só: "a criatura" é ele.
    assert conferir_de_pe_e_preso("A criatura dá o último suspiro.", _mundo())


def test_inimigo_que_caiu_pode_tombar_e_cambalear_nao_e_queda():
    assert conferir_de_pe_e_preso("O Crocodilo tomba de vez na lama.", _mundo(vida_croc=0)) == []
    assert conferir_de_pe_e_preso("O Crocodilo cambaleia, sangrando, mas não tomba.", _mundo()) == []
    assert conferir_de_pe_e_preso("O Crocodilo recua, ferido, e volta a rondar.", _mundo()) == []


def test_derrubado_pode_tombar_na_prosa():
    mundo = _mundo(vida_croc=5)
    mundo["inimigos"][0].update(condicoes=["caido"])
    assert conferir_de_pe_e_preso("O Crocodilo tomba de lado com o golpe.", mundo) == []


def test_agarrado_nao_se_solta_sem_o_motor():
    problemas = conferir_de_pe_e_preso("Você se solta, escapando do aperto da mandíbula.", _mundo(condicoes=["agarrado"]))
    assert any(p.startswith("AGARRADO:") for p in problemas)
    assert conferir_de_pe_e_preso("Você não consegue se soltar do aperto.", _mundo(condicoes=["agarrado"])) == []
    # Sem a condição (o motor soltou), a prosa pode contar a fuga.
    assert conferir_de_pe_e_preso("Você se solta, escapando do aperto.", _mundo()) == []


def test_validar_inclui_as_duas_conferencias():
    problemas = validar("O Crocodilo tomba imóvel. Você se livra das mandíbulas.",
                        world=_mundo(condicoes=["agarrado"]), resolved={"linhas": [], "rolagem": {}})
    assert any(p.startswith("INIMIGO DE PÉ") for p in problemas) and any(p.startswith("AGARRADO") for p in problemas)
