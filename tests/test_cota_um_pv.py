"""Item 3 (ajustes de cota do narrador): herói que volta com 1 PV está consciente, sofre dano normal e,
ao cair de novo, os testes contra a morte recomeçam; a Derrota aparece pela interface."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_bugs_v97 import _caido, _hero  # noqa: E402

from app.engine.resolve import apply_death_roll, normalizar_vida, parse_intent, resolve_action  # noqa: E402

PERIGO = {"tipo": "salvaguarda", "intencao": "pular", "atributo": "agilidade", "dificuldade": "quase_impossivel",
          "falha": "dano_grave", "condicao": "", "vantagem": "nenhuma", "alvo": "fosso"}


def _agir(world, acao, intent, seed):
    return resolve_action(character=_hero(), world=world, action=acao, intent=dict(intent), seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def _de_pe_com_1_pv(**extra):
    world = {"vida": 1, "vidaMax": 12, "condicoes": [], "inventario": [], "objetivoStatus": "ativa",
             "morte": {"sucessos": 0, "falhas": 0, "estavel": False}, "inimigos": []}
    world.update(extra)
    return world


def _falha(world, acao="pulo o fosso largo"):
    for n in range(60):
        res = _agir(world, acao, PERIGO, f"um-pv-{n}")
        if (res.get("rolagem") or {}).get("resultado") == "falha":
            return res
    raise AssertionError("nenhuma semente falhou")


def test_voltar_com_3_sucessos_fica_consciente_com_1_pv():
    world = _caido(inimigos=[], morte={"sucessos": 2, "falhas": 1, "estavel": False})
    apply_death_roll(world, 15, "missao", "normal")
    assert world["morte"]["estavel"] is True
    res = _agir(world, "me levanto devagar", {"tipo": "nenhum", "intencao": "nenhum"}, "levanta")
    mundo = res["mundo"]
    assert mundo["vida"] == 1
    assert "inconsciente" not in mundo.get("condicoes", []) and "caido" not in mundo.get("condicoes", [])


def test_1_pv_sofre_dano_de_perigo_e_cai_de_novo_com_testes_zerados():
    res = _falha(_de_pe_com_1_pv())
    mundo = res["mundo"]
    assert mundo["vida"] == 0, res["linhas"]
    assert mundo["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
    assert "inconsciente" in mundo["condicoes"] and "caido" in mundo["condicoes"]
    assert not any("fica com 1 PV" in linha for linha in res["linhas"])
    # Caiu de novo: a próxima ação é teste contra a morte, e 3 falhas dão a Derrota da missão.
    for rolagem in (5, 5, 5):
        apply_death_roll(mundo, rolagem, "missao", "normal")
    assert mundo.get("derrota") is True and mundo["objetivoStatus"] == "falhou"


def test_com_folga_o_perigo_sem_aviso_ainda_para_em_1_pv():
    res = _falha(_de_pe_com_1_pv(vida=3))
    assert res["mundo"]["vida"] == 1
    assert any("fica com 1 PV" in linha for linha in res["linhas"])


def test_arbitro_nao_poe_inconsciente_em_heroi_de_pe():
    bruto = '{"teste":{"tipo":"salvaguarda","atributo":"vigor"},"riscos":{"falha":"dano_leve","condicao_na_falha":"inconsciente"}}'
    assert parse_intent(bruto)["condicao"] == ""
    assert parse_intent(bruto.replace("inconsciente", "envenenado"))["condicao"] == "envenenado"


def test_inconsciente_que_sobrou_some_com_pv():
    world = _de_pe_com_1_pv(condicoes=["inconsciente", "envenenado"],
                            condicaoRodadas={"inconsciente": 2, "envenenado": 1})
    normalizar_vida(world)
    assert world["condicoes"] == ["envenenado"]
    assert world["condicaoRodadas"] == {"envenenado": 1}


def test_tela_de_derrota_aparece_quando_o_servidor_diz_que_acabou():
    js = (Path(__file__).resolve().parent.parent / "static" / "app.js").read_text(encoding="utf-8")
    assert 'data.codigo === "derrotado" || data.codigo === "missao_encerrada"' in js
    assert "async function mostrarFimDoServidor()" in js
    corpo = js.split("async function mostrarFimDoServidor()", 1)[1].split("\n}\n", 1)[0]
    assert "preencherPainel(" in corpo  # preencherPainel -> atualizarCena -> componente (fimDaMissao) mostra Recomeçar / Voltar
    assert 'id: id("fim-recomecar")' in (Path(__file__).resolve().parent.parent / "static" / "missao-tela.js").read_text(encoding="utf-8")
