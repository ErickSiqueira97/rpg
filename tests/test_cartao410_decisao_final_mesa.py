"""Cartão 410 (QA): na mesa em grupo, a decisão final abria sem as saídas da história.

O desfecho (app/desfecho.py) lê as saídas do roteiro da missão; o roteiro vinha só do catálogo
(app/missions.mission_by_id), que não conhece as noites das campanhas de mesa. Na mesa, os chips da decisão final
saíam do rótulo do marco ("Destruir a escadaria", "Entregar o Juiz-Mor a quem me contratou") ou eram um só
("Tomar a decisão final e encerrar a missão", no Krampus e na primeira noite das Lentes), e o narrador recebia as
mesmas saídas erradas. Agora o desfecho acha o roteiro da noite e toda noite de mesa tem as saídas dela.
"""

from __future__ import annotations

import pytest

from app import desfecho
from app.engine.npcs import mundo_publico
from app.grupo_comum import _visao
from app.grupo_historias import HISTORIAS, roteiro_do_ato
from app.narrator import new_saga_world
from app.story import mission_markers

ATOS = [(c.id, i, ato.script) for c in HISTORIAS.values() for i, ato in enumerate(c.atos)]
GENERICA = "Tomar a decisão final e encerrar a missão"


class _Ficha:
    id = "c410"
    name = "Teste"
    concept = ""
    sheet = {"nivel": 3, "vida": 24, "vidaMax": 24}


def _mundo_no_desfecho(script) -> dict:
    """A noite com tudo cumprido menos a decisão final, fora de combate (o desfecho aberto)."""
    mundo = new_saga_world(_Ficha(), script)
    mundo["progressoConclusao"] = {m["id"]: True for m in mission_markers(mundo) if m.get("tipo") != "final"}
    mundo["inimigos"] = []
    return mundo


def _marco_final(mundo: dict) -> dict:
    return next(m for m in mission_markers(mundo) if m.get("tipo") == "final")


@pytest.mark.parametrize(("campanha", "indice", "script"), ATOS, ids=[s.id for _c, _i, s in ATOS])
def test_toda_noite_de_mesa_abre_a_decisao_com_as_saidas_da_historia(campanha, indice, script):
    mundo = _mundo_no_desfecho(script)
    publico = desfecho.publico(mundo)
    assert publico and publico["ativa"], f"{campanha} noite {indice + 1}: o desfecho não abriu"
    rotulos = [o["rotulo"] for o in publico["opcoes"]]
    assert len(rotulos) >= 3, f"{script.id}: só {rotulos}"
    assert GENERICA not in rotulos
    marco = _marco_final(mundo)
    # As saídas vêm da história: declaradas na noite, da tabela dos contratos ou do passo da decisão no roteiro;
    # nunca as derivadas do rótulo ("Guardar a escadaria comigo").
    declaradas = desfecho.extras_do_marco(mundo, marco["id"]).get("opcoes")
    da_historia = (list(declaradas or []) or list(desfecho.OPCOES_POR_ROTULO.get(str(marco.get("rotulo")), ()))
                   or desfecho.opcoes_do_roteiro(mundo))
    assert rotulos == [str(o) for o in da_historia][:4], f"{script.id}: {rotulos}"
    # Cada chip decide no desfecho (o verbo "Decido" sempre decide).
    assert all(desfecho.decisao_no_desfecho(mundo, o["texto"]) for o in publico["opcoes"])


def test_o_desfecho_acha_o_roteiro_da_noite_da_mesa():
    assert roteiro_do_ato("grupo-krampus") is not None
    assert roteiro_do_ato("grupo-horas-2").id == "grupo-horas-2"
    assert roteiro_do_ato("nao-existe") is None and roteiro_do_ato("") is None
    assert desfecho._roteiro({"roteiroId": "grupo-krampus"}) is roteiro_do_ato("grupo-krampus")


def test_krampus_oferece_as_tres_saidas_do_roteiro_e_o_narrador_recebe_as_mesmas():
    mundo = _mundo_no_desfecho(roteiro_do_ato("grupo-krampus"))
    rotulos = [o["rotulo"] for o in desfecho.publico(mundo)["opcoes"]]
    assert rotulos == ["Mandá-lo de volta para a serra com o sino tocado", "Acorrentá-lo com a própria corrente",
                       "Deixá-lo voltar todo inverno para cobrar o que a vila fizer"]
    narrador = "\n".join(desfecho.linhas_narrador(mundo))
    assert "acorrentá-lo com a própria corrente" in narrador.lower()
    assert GENERICA.lower() not in narrador.lower()


def test_a_tela_de_cada_heroi_na_mesa_recebe_as_saidas():
    """O caminho da sala (app/grupo_mesa.py, _meu_mundo): a visão do herói passa por mundo_publico."""
    mundo = _mundo_no_desfecho(roteiro_do_ato("grupo-horas-2"))
    mundo["grupo"] = {"herois": {"u1": {"vida": 20, "vidaMax": 24}, "u2": {"vida": 18, "vidaMax": 24}}, "ordem": ["u1", "u2"]}
    for uid in ("u1", "u2"):
        tela = mundo_publico(_visao(mundo, mundo["grupo"]["herois"][uid]))
        assert tela["decisaoFinal"]["ativa"] is True
        assert [o["rotulo"] for o in tela["decisaoFinal"]["opcoes"]] == [
            "Fechar a escadaria para sempre com os guardiões livres", "Deixar a escadaria aberta entre o Avesso e Véspera",
            "Deixar um de nós como décimo terceiro guardião"]


def test_encerrar_a_missao_agora_na_mesa_e_uma_decisao():
    """Na mesa, o "Encerrar a missão agora" escreve TEXTO_ENCERRAR no campo (static/grupo.js): a frase decide."""
    mundo = _mundo_no_desfecho(roteiro_do_ato("grupo-krampus"))
    assert desfecho.decisao_no_desfecho(mundo, desfecho.TEXTO_ENCERRAR)


def test_missao_do_catalogo_segue_pelo_catalogo():
    """O catálogo continua valendo primeiro: um contrato mantém as saídas declaradas dele."""
    from app.missions import mission_by_id

    roteiro = mission_by_id("contrato-ninho-raso")
    assert roteiro is not None
    assert desfecho._roteiro({"roteiroId": "contrato-ninho-raso"}) is roteiro
