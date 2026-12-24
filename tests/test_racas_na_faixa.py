"""Plano de 15/12, item 7: Rochoso no A e no S e Oni no E na faixa de 35 a 65% contra o humano.

A Robustez do rochoso (+1 PV por nível) passa a valer só até o nível 10, e a ficha gravada antes perde, uma vez
só, o PV a mais dos níveis 11 em diante. O teste de raça de scripts/balanceamento.py passa a ter 640 lutas por
célula (antes 160), para a semente não empurrar uma raça do meio da faixa para fora dela."""

import importlib.util
import json
from pathlib import Path

from app.db import Store
from app.engine.duel import make_profile
from app.engine.math import XP_BY_LEVEL
from app.engine.sheet import (
    ROBUSTEZ_ROCHOSO_ATE,
    ajustar_robustez,
    apply_sheet_traits,
    blank_sheet,
    grant_xp,
    hp_per_level,
    rolar_vida_pendente,
)

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("balanceamento", RAIZ / "scripts" / "balanceamento.py")
bal = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bal)
ATTRS = {"forca": 16, "agilidade": 14, "vigor": 14, "percepcao": 12, "intelecto": 12, "essencia": 10}


def test_robustez_vale_ate_o_nivel_10():
    assert ROBUSTEZ_ROCHOSO_ATE == 10
    humano = [hp_per_level("espadachim", 14, "humano", n) for n in range(2, 21)]
    rochoso = [hp_per_level("espadachim", 14, "rochoso", n) for n in range(2, 21)]
    assert [r - h for r, h in zip(rochoso, humano)] == [1] * 9 + [0] * 10
    for nivel, extra in ((1, 1), (10, 10), (13, 10), (20, 10)):
        h = blank_sheet("espadachim", ATTRS, level=nivel)["vidaMax"]
        r = blank_sheet("espadachim", ATTRS, level=nivel, race_id="rochoso")["vidaMax"]
        assert r - h == extra, nivel


def test_subir_de_nivel_e_refazer_a_ficha_dao_o_mesmo_pv():
    ficha = blank_sheet("espadachim", ATTRS, level=1, race_id="rochoso")
    subiu = grant_xp(ficha, XP_BY_LEVEL[14], ATTRS["vigor"])
    assert subiu["nivel"] == 15
    # 23/12: o PV dos níveis novos espera o jogador rolar o dado de vida; refazer a ficha não inventa esse PV.
    assert subiu["vidaPendente"] == list(range(2, 16))
    assert apply_sheet_traits({**subiu}, ATTRS)["vidaMax"] == subiu["vidaMax"] == ficha["vidaMax"]
    rolou, ganhos = subiu, []
    while rolou.get("vidaPendente"):
        rolou, rolagem = rolar_vida_pendente(rolou, ATTRS["vigor"], "heroi-rochoso")
        ganhos.append(rolagem)
    assert [g["nivel"] for g in ganhos] == list(range(2, 16))
    # A Robustez segue valendo só até o 10, agora somada à face rolada.
    assert [g["robustez"] for g in ganhos] == [1] * 9 + [0] * 5
    assert all(g["ganho"] == max(1, g["face"] + g["vigor"] + g["robustez"]) for g in ganhos)
    refeita = apply_sheet_traits({**rolou}, ATTRS)
    assert rolou["vidaMax"] == refeita["vidaMax"] == ficha["vidaMax"] + sum(g["ganho"] for g in ganhos)
    # Sem rolagem (herói pronto, arena nivelada), a conta segue a média fixa de antes.
    assert make_profile("espadachim", ATTRS, 15, race_id="rochoso")["vidaMax"] == blank_sheet(
        "espadachim", ATTRS, level=15, race_id="rochoso")["vidaMax"]


def test_ficha_antiga_perde_o_pv_a_mais_uma_vez_so():
    antiga = {"classeId": "espadachim", "racaId": "rochoso", "nivel": 13, "vidaMax": 121}
    assert ajustar_robustez(antiga) and antiga["vidaMax"] == 118 and antiga["robustezAte10"]
    assert not ajustar_robustez(antiga) and antiga["vidaMax"] == 118
    baixa = {"racaId": "rochoso", "nivel": 7, "vidaMax": 60}
    assert ajustar_robustez(baixa) and baixa["vidaMax"] == 60 and baixa["robustezAte10"]
    assert not ajustar_robustez({"racaId": "humano", "nivel": 13, "vidaMax": 108})
    assert not ajustar_robustez(blank_sheet("espadachim", ATTRS, level=13, race_id="rochoso"))


def test_o_banco_ajusta_as_fichas_antigas_ao_abrir(tmp_path):
    caminho = str(tmp_path / "rpg.sqlite")
    store = Store(caminho)
    user, _token = store.create_user("rocha_antiga", "segredo", 0, 7)
    nova = blank_sheet("espadachim", ATTRS, level=13, race_id="rochoso")
    antiga = {k: v for k, v in nova.items() if k != "robustezAte10"} | {"vidaMax": nova["vidaMax"] + 3}
    c_antiga = store.create_character(user.id, "Antiga", "Vale", "Errante", "x", ATTRS, 0, sheet=antiga)
    c_nova = store.create_character(user.id, "Nova", "Vale", "Errante", "x", ATTRS, 0, sheet=nova)
    store.close()
    store = Store(caminho)
    assert store.get_character(user.id, c_antiga.id).sheet["vidaMax"] == nova["vidaMax"]
    assert store.get_character(user.id, c_nova.id).sheet["vidaMax"] == nova["vidaMax"]
    store.close()
    store = Store(caminho)  # abrir de novo não tira mais nada
    assert store.get_character(user.id, c_antiga.id).sheet["vidaMax"] == nova["vidaMax"]
    store.close()


def test_as_tres_racas_entram_na_faixa():
    lutas = bal.LUTAS * 16
    lo, hi = bal.LIMITES["raca"]
    for raca, rank in (("rochoso", "A"), ("rochoso", "S"), ("oni", "E")):
        nivel = bal.NIVEIS[rank]
        d = bal.duelo(bal._perfil("espadachim", nivel, raca), bal._perfil("espadachim", nivel, nome="b"), lutas,
                      f"bal|{rank}|raca|{raca}")
        assert lo <= round(100 * d["vitorias"] / lutas) <= hi, (raca, rank)


def test_a_base_gravada_nao_tem_raca_fora_da_faixa():
    base = json.loads((RAIZ / "docs" / "balanceamento.json").read_text(encoding="utf-8"))
    lo, hi = bal.LIMITES["raca"]
    fora = {k: v for k, v in base.items() if k.startswith("raca|") and not lo <= v <= hi}
    assert fora == {}
