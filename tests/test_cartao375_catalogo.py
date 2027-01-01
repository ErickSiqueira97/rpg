"""Cartão 375. Casos sintéticos sem editar os roteiros ou o motor."""
from dataclasses import replace

import pytest

from app.missions import STARTER
from scripts import checar_catalogo_375 as auditor


def test_relatorio_reproduz_todas_as_fontes_sem_tratar_a_prova_como_chefe():
    registros = list(auditor.catalogo())
    assert {r[0] for r in registros} == {"Missão", "Rotina", "Saga", "Grupo", "Prova"}
    achados = auditor.auditar(registros)
    assert "Leitura interrompida" not in achados
    assert not any(origem == "Prova" for linhas in achados.values() for origem, *_ in linhas)
    assert auditor.relatorio(registros, achados) == auditor.ARQUIVO.read_text(encoding="utf-8")


@pytest.mark.parametrize("dados,familia,trecho", [
    ({"rank_minimo": "X"}, "Rank", "rank_minimo"),
    ({"markers": ()}, "Validação editorial e de roteiro", "sem marcos"),
    ({"markers": STARTER.markers[::-1]}, "Validação editorial e de roteiro", "último"),
    ({"marcos_extras": (("ausente", {}),)}, "Marcos", "ausente"),
    ({"marcos_extras": ((STARTER.markers[0][0], {"pericia": "inexistente"}),)}, "Perícias", "inexistente"),
    ({"marcos_extras": ((STARTER.markers[-1][0], {"opcoes": ["A", "a", "B"]}),)}, "Desfecho", "distintas"),
    ({"atores": ({"id": "npc", "marcoAoIdentificar": "semAlvo"},)}, "Atores", "semAlvo"),
    ({"pontos": ({"id": "porto", "pistas": ["perdida"]},)}, "Pontos", "perdida"),
    ({"final_enemy": None}, "Combate", "sem inimigo"),
])
def test_quebra_identifica_roteiro_campo_e_familia(dados, familia, trecho):
    s = replace(STARTER, **dados)
    achados = auditor.auditar([("Missão", s.id, s)])
    assert any(chave == s.id and trecho in msg for _, chave, _, msg in achados[familia])


def test_chefe_fora_das_frentes_do_ato(monkeypatch):
    """Cartão 442: ato de grupo com final_frente fora das frentes não teria herói nascendo onde está o chefe."""
    ato = auditor.ATOS_DE_GRUPO["grupo-patibulo-1"]
    monkeypatch.setitem(auditor.ATOS_DE_GRUPO, ato.script.id, replace(ato, final_frente=""))
    achados = auditor.auditar([("Grupo", ato.script.id, ato.script)])
    assert any(chave == ato.script.id and "final_frente" in msg for _, chave, _, msg in achados["Frentes"])


def test_formato_invalido_nao_oculta_proximo_roteiro():
    ruim = replace(STARTER, markers=(("incompleto",),))
    outro = replace(STARTER, id="outro", rank="X")
    erros = auditor.auditar([("Missão", ruim.id, ruim), ("Missão", outro.id, outro)])
    assert erros["Leitura interrompida"][0][1] == ruim.id
    assert erros["Rank"][0][1] == outro.id


def test_cli_separa_revisao_de_violacao(monkeypatch):
    monkeypatch.setattr("sys.argv", ["checar", "--estrito"])
    monkeypatch.setattr(auditor, "catalogo", lambda: [])
    monkeypatch.setattr(auditor, "auditar", lambda _: {"Revisão · Perícia": [("Grupo", "x", "X", "caso")]})
    auditor.main()
    monkeypatch.setattr(auditor, "auditar", lambda _: {"Rank": [("Grupo", "x", "X", "caso")]})
    with pytest.raises(SystemExit, match="violações"):
        auditor.main()
