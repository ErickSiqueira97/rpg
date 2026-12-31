"""Nota 91 (auditoria jogada de 30/12): o aviso do bestiário da missão anterior ("Guardião do Farol no bestiário:
vencida") seguia aberto na missão seguinte (Prova da Guilda). Ao abrir outra missão, o aviso some e a luta em curso
zera, para o aviso da próxima luta comparar com a luta nova."""

import re
from pathlib import Path

APP = (Path(__file__).resolve().parents[1] / "static" / "app.js").read_text(encoding="utf-8")


def _abrir_saga() -> str:
    inicio = APP.index("async function abrirSaga(")
    return APP[inicio:APP.index("\n}\n", inicio)]


def test_missao_nova_fecha_o_aviso_do_bestiario_e_zera_a_luta():
    corpo = _abrir_saga()
    bloco = re.search(r"if \(sagaId !== saga\.id\) \{(.*?)\n  \}", corpo, re.S)
    assert bloco, "abrirSaga troca de missão num bloco próprio"
    assert 'document.querySelector("#bestiario-novidade")' in bloco.group(1)
    assert "avisoBestiario.hidden = true" in bloco.group(1) and "avisoBestiario.replaceChildren()" in bloco.group(1)
    assert "combateEmCurso = false" in bloco.group(1)
    assert corpo.index("if (sagaId !== saga.id) {") < corpo.index("\n  sagaId = saga.id;")
