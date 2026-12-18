"""Fase 1d, item 5: o rótulo do teste diz a perícia e o atributo ("Intuição (Percepção): +1"), e toda vantagem ou
desvantagem diz de onde veio."""

from types import SimpleNamespace

from app.engine.acao_comum import _lados_da_raca, _lados_do_traco_e_do_fardo, _merge_advantage
from app.engine.dados import resumo_mecanico


def test_mesa_mostra_pericia_e_atributo():
    rolagem = {"dados": [12], "usado": 12, "mod": 3, "total": 15, "cd": 13, "resultado": "sucesso", "tipo": "teste",
               "pericia": "intuicao", "atributo": "percepcao", "modAtributo": 1, "prof": 2}
    mods = resumo_mecanico(rolagem)["modificadores"]
    assert mods[0] == {"rotulo": "Intuição (Percepção)", "valor": 1}
    rolagem.update(pericia="percepcao")
    assert resumo_mecanico(rolagem)["modificadores"][0]["rotulo"] == "Percepção"  # sem "Percepção (Percepção)"


def test_vantagem_da_cena_e_a_que_se_anula_tem_fonte():
    notas: list[str] = []
    assert _merge_advantage("vantagem", False, False, notas) == (True, False)
    assert notas == ["vantagem: a cena favorece"]
    notas = []
    assert _merge_advantage("vantagem", False, True, notas) == (False, False)
    assert notas[-1] == "vantagem e desvantagem se anulam"


def test_raca_e_traco_declaram_a_vantagem():
    b = SimpleNamespace(advantage=False, disadvantage=False, notes=[], level=1, trait_id="olhos_raros", flat=0)
    _lados_do_traco_e_do_fardo({}, b, skill="percepcao")
    assert b.advantage and b.notes == ["vantagem: traço Olhos Raros"]
    b = SimpleNamespace(advantage=False, disadvantage=False, notes=[], level=1, trait_id="", flat=0)
    _lados_da_raca({"racaId": "miudo"}, {}, b, kind="salvaguarda", ability="intelecto", skill="")
    assert b.advantage and b.notes == ["vantagem: raça Miúdo"]
