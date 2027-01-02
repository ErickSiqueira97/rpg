from dataclasses import replace

import pytest

from scripts import checar_catalogo_375 as auditor


@pytest.mark.parametrize("defeito", ["duplicada", "sem nome", "inimigo isolado", "cena vazia"])
def test_frente_e_cena_do_ato(monkeypatch, defeito):
    ato = next(a for a in auditor.ATOS_DE_GRUPO.values() if a.inimigos_frente)
    assert not list(auditor.frentes(ato.script))
    assert not any("cena 1 vazia" in msg for _, msg in auditor.verificar(ato.script))
    ruim = {
        "duplicada": replace(ato, frentes=ato.frentes + ato.frentes[:1]),
        "sem nome": replace(ato, frentes=ato.frentes + (("nova", " "),)),
        "inimigo isolado": replace(ato, inimigos_frente=({"id": "vigia", "frente": "ausente"},)),
        "cena vazia": replace(ato, script=replace(ato.script, beats=(" ",))),
    }[defeito]
    monkeypatch.setitem(auditor.ATOS_DE_GRUPO, ato.script.id, ruim)
    falhas = list(auditor.verificar(ruim.script))
    assert any(f == "Frentes" or "cena 1 vazia" in msg for f, msg in falhas)
