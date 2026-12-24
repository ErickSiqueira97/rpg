"""Mesa de dados: o pedido traz a conta de cada passo como o motor fechou (só para mostrar).

Ataque inimigo com d20 usado, modificador, total, CA e resultado; dano com PV antes e depois;
iniciativa com d20 + modificador = total; e o campo "acao" que junta o ataque e o dano do mesmo golpe.
"""

import re
from pathlib import Path

from test_combate_habilidades import _skill_intent, _world
from test_iniciativa import _turno

ATAQUE = _skill_intent(intencao="ataque", tipo="ataque", dificuldade="medio")


def _combates(n=40):
    for i in range(n):
        yield _turno(_world("Goblin", "Lobo"), acao="Ataco o goblin.", seed=f"p{i}", intent=ATAQUE)


def test_ataque_inimigo_traz_a_conta_do_motor():
    vistos = set()
    for res in _combates():
        grupos = res["mesa"]["grupos"]
        for g in grupos:
            a = g.get("ataque")
            if not a:
                continue
            assert g["quem"] == "inimigo" and g["dados"][0]["tipo"] == "d20"
            assert a["usado"] in [d["valor"] for d in g["dados"]]
            assert a["total"] == a["usado"] + a["mod"]
            assert a["resultado"] in {"acerto", "erro", "critico"}
            if a["usado"] == 20:
                assert a["resultado"] == "critico"
            vistos.add(a["resultado"])
            # A linha do motor tem os mesmos números.
            linha = next(x for x in res["linhas"] if f"{a['usado']} + {a['mod']} = {a['total']} vs defesa {a['ca']}" in x)
            assert ("erro" in linha) == (a["resultado"] == "erro")
    assert {"acerto", "erro"} <= vistos


def test_dano_inimigo_traz_pv_antes_e_depois_e_junta_com_o_ataque():
    achou = False
    for res in _combates():
        grupos = res["mesa"]["grupos"]
        for i, g in enumerate(grupos):
            if g["quem"] != "inimigo" or "pv" not in g:
                continue
            achou = True
            ataque = grupos[i - 1]
            assert ataque.get("ataque") and ataque["acao"] == g["acao"]
            d = g["danoConta"]
            assert d["final"] == g["pv"]["antes"] - g["pv"]["depois"] or g["pv"]["depois"] <= 1
            assert d["bruto"] == sum(x["valor"] for x in g["dados"]) + d["mod"] or d["bruto"] == 1
    assert achou


def test_iniciativa_traz_d20_mais_modificador_igual_ao_total_da_ordem():
    res = _turno(_world("Goblin", "Lobo"))
    ordem = res["mundo"]["iniciativa"]["ordem"]
    grupos = [g for g in res["mesa"]["grupos"] if g["quem"] == "iniciativa"]
    assert len(grupos) == 3
    totais = sorted(g["iniciativaConta"]["total"] for g in grupos)
    assert totais == sorted(item["valor"] for item in ordem)
    for g in grupos:
        c = g["iniciativaConta"]
        assert c["total"] == g["dados"][0]["valor"] + c["mod"]
    assert grupos[0]["iniciativaConta"]["atributo"] == "Agilidade"
    # Cada dado de iniciativa é uma ação própria (nunca rola junto com outro).
    assert len({g["acao"] for g in grupos}) == 3


def test_colecao_importa_a_mesa_com_a_mesma_versao_do_jogo():
    colecao = Path("static/mesa/colecao.js").read_text(encoding="utf-8")
    app = Path("static/app.js").read_text(encoding="utf-8")
    v_colecao = re.search(r'from "\./mesa-jogo\.js\?v=(\d+)"', colecao)
    v_app = re.search(r'import\("/static/mesa/mesa-jogo\.js\?v=(\d+)"\)', app)
    assert v_colecao and v_app and v_colecao.group(1) == v_app.group(1)


def test_cores_do_ataque_inimigo_sao_do_ponto_de_vista_de_quem_joga():
    css = Path("static/mesa/mesa.css").read_text(encoding="utf-8")
    gravura = Path("static/gravura.css").read_text(encoding="utf-8")
    # Acerto do inimigo em vermelho, erro dele em verde tracejado (destaque, faixa e selo do cartão).
    assert re.search(r'\.mesa-destaque\[data-lado="inimigo"\]\[data-tom="sucesso"\] \{ --tom: var\(--fixo-rosa\)', css)
    assert re.search(r'\.mesa-destaque\[data-lado="inimigo"\]\[data-tom="falha"\] \{ --tom: var\(--fixo-verde-claro\); border-style: dashed', css)
    assert '.mesa-placar-selo[data-tom="sucesso"][data-lado="inimigo"] { color: var(--fixo-rubro)' in gravura
    assert '.mesa-placar-selo[data-tom="falha"][data-lado="inimigo"] { color: var(--fixo-verde-mata); border-style: dashed' in gravura


def test_loja_diz_a_verdade_sobre_a_duracao_do_lance_arcano():
    from app.items import ITEMS

    arcano = next(item for item in ITEMS.values() if item.get("nome") == "Lance Arcano")
    assert "mesma duração" not in arcano["descricao"]
    assert "mais longo que o Lance comum" in arcano["descricao"]
