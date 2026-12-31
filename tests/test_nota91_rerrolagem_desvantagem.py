"""Nota 91 · Motor (cartão 364): a Inspiração Heroica rerrola com a desvantagem (ou a vantagem) da rolagem original.

Antes: a resistência, o teste ou o golpe rolados com desvantagem (Agarrado, Molhado, escuro...) viravam um d20 só
na rerrolagem, como se a desvantagem tivesse sumido. Agora o d20 que valeu é rerrolado e o outro continua na mesa:
com desvantagem vale o menor do par, com vantagem o maior (SRD 5.2; a mesma conta da Sorte do Pequenino)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.engine.acao_testes import _maybe_bonus_die  # noqa: E402
from app.engine.oferta_inspiracao import rerrolar_salvaguarda  # noqa: E402
from app.engine.rng import rerrolar_d20, roller  # noqa: E402

SEMENTES = [f"n91-{i}" for i in range(80)]


def test_rerrolar_d20_troca_o_dado_que_valeu_e_mantem_o_menor_na_desvantagem():
    vistos = set()
    for seed in SEMENTES:
        dados, usado, novo = rerrolar_d20(roller(seed), [3, 12], 3, "desvantagem")
        assert sorted(dados) == sorted([novo, 12]) and usado == min(novo, 12)
        vistos.add(novo > 12)
    assert vistos == {True, False}  # houve d20 novo acima e abaixo do 12: o 12 limitou de verdade


def test_rerrolar_d20_na_vantagem_fica_o_maior_e_sem_modo_e_um_d20_so():
    for seed in SEMENTES:
        dados, usado, novo = rerrolar_d20(roller(seed), [9, 4], 9, "vantagem")
        assert sorted(dados) == sorted([novo, 4]) and usado == max(novo, 4)
        dados, usado, novo = rerrolar_d20(roller(seed), [7], 7, "normal")
        assert dados == [novo] and usado == novo


def _salva():
    return {"rotulo": "Resistência de Força", "usado": 4, "dados": [4, 11], "modo": "desvantagem", "bonus": 2, "cd": 12,
            "devolve": 0, "condicao": ""}


def test_resistencia_rerrolada_com_desvantagem_nao_passa_do_outro_d20():
    """O Bote que Prende pede Força com o herói Agarrado: rolou 4 e 11, valeu o 4. Rerrolar não pode dar 18."""
    for seed in SEMENTES:
        res = rerrolar_salvaguarda({"vida": 20, "vidaMax": 20, "condicoes": []}, {"inspiracao": True}, _salva(), seed)
        roll = res["rolagem"]
        assert roll["usado"] <= 11 and roll["modo"] == "desvantagem" and 11 in roll["dados"]
        assert roll["total"] == roll["usado"] + 2 and roll["inspiracao"] == {"antes": 4, "depois": roll["usado"]}
        assert "desvantagem: vale o menor" in res["linhas"][0]


def _teste_falho():
    return {"tipo": "teste", "rotulo": "Furtividade", "dados": [2, 16], "modo": "desvantagem", "usado": 2, "mod": 3,
            "total": 5, "cd": 14, "resultado": "falha", "margem": -9}


def test_teste_rerrolado_com_desvantagem_guarda_o_par_e_vale_o_menor():
    for seed in SEMENTES:
        mundo = {"vida": 20, "vidaMax": 20, "condicoes": [], "ultimaRolagem": _teste_falho()}
        res = _maybe_bonus_die(json.loads(json.dumps(mundo)), {"inspiracao": True}, "uso minha inspiração", seed)
        roll = res["rolagem"]
        assert roll["usado"] <= 16 and 16 in roll["dados"] and len(roll["dados"]) == 2
        assert roll["total"] == roll["usado"] + 3


def test_sem_desvantagem_a_rerrolagem_segue_igual():
    """Rolagem normal: a linha e o d20 continuam os de antes ("d20 2 → 7 (+5)")."""
    ultima = {**_teste_falho(), "dados": [2], "modo": "normal"}
    res = _maybe_bonus_die({"vida": 20, "vidaMax": 20, "condicoes": [], "ultimaRolagem": ultima}, {"inspiracao": True},
                           "uso minha inspiração", "igual")
    novo = res["rolagem"]["usado"]
    assert res["rolagem"]["dados"] == [novo]
    assert res["linhas"][0].startswith(f"✨ Inspiração Heroica: d20 2 → {novo} ({novo - 2:+d}) → {novo + 3} vs CD 14")


def test_golpe_rerrolado_com_desvantagem_vai_a_mesa_com_o_par():
    from test_bug05_tecnicas import _kong, _mundo

    from app.engine.acao_ataque import rerrolar_ataque

    lobo = {"id": "lobo", "nome": "Lobo Cinzento", "vida": 40, "vidaMax": 40, "ca": 30, "ataque": 4, "dado": 6,
            "danoMod": 2, "zona": "corpo", "ativo": True}
    ultima = {"tipo": "ataque", "resultado": "falha", "dados": [5, 13], "modo": "desvantagem", "usado": 5, "mod": 4,
              "golpe": 0, "alvoChave": "lobo"}
    for seed in SEMENTES:
        heroi = _kong()
        heroi.sheet["inspiracao"] = True
        mundo = _mundo(inimigos=[dict(lobo)], ultimaRolagem=dict(ultima))
        res = rerrolar_ataque(heroi, mundo, heroi.sheet, dict(ultima), seed)
        roll = res["rolagem"]
        assert roll["usado"] <= 13 and roll["modo"] == "desvantagem" and 13 in roll["dados"]
        assert roll["total"] == roll["usado"] + 4
