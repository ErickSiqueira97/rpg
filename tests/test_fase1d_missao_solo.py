"""Fase 1d, item 6 (missão solo): marco no evento, uma linha só de XP, o mapa segue o local narrado e o NPC presente
entra no painel."""

import json
import sys
from pathlib import Path

from app.engine.apresentacao import registrar
from app.engine.npcs import mundo_publico
from app.engine.resolve import parse_intent
from app.missions import SAL
from app.story import _local_do_evento, initial_world
from app.turno_etapas import uma_linha_de_xp

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_origem_admin_cd_marcos import _hero, _turno  # noqa: E402
from conftest import farol_sem_atores  # noqa: E402


def test_marco_atualiza_no_evento_e_nao_so_no_fim():
    heroi = _hero()
    mundo = initial_world(heroi, farol_sem_atores())
    intent = parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": "investigacao",
                                                                      "dificuldade": "facil", "alvo": "lente"}}))
    mundo, res = _turno(mundo, "Investigo a lente do farol para descobrir a causa da luz azul.", intent,
                        {"pistas": ["A lente foi trocada por um cristal azul."]}, seed="c00", hero=heroi)
    assert res["rolagem"]["resultado"] == "sucesso"
    assert mundo["progressoConclusao"]["causaDescoberta"] is True  # 1/3 já neste turno


def test_uma_linha_so_de_xp_itemizada_uma_vez():
    mundo = {"xpGuardiao": 12, "eventos": [
        {"titulo": "antes", "descricao": "antes"},
        {"titulo": "+30 XP (missão de rank E)", "descricao": ""},
        {"titulo": '🕳️ O Poço chama: "Conclua uma missão" cumprido (+10 XP). 2/3 hoje.', "descricao": ""}]}
    uma_linha_de_xp(mundo, 1)
    titulos = [e["titulo"] for e in mundo["eventos"]]
    assert titulos[1] == "+40 XP: missão de rank E +30 · Chamado do Poço +10 (o guardião deu +12 na luta)"
    assert "XP" not in titulos[2]  # o número do Poço não se repete
    assert sum("XP" in t for t in titulos) == 1


def test_mapa_segue_o_local_narrado_quando_o_motor_confirma_o_evento():
    mundo = initial_world(_hero(), SAL)
    com_evento = {"testes": [{"tipo": "teste", "resultado": "sucesso"}], "inimigoCaiu": False}
    assert _local_do_evento(mundo, "Becos dos fundos", com_evento)
    assert not _local_do_evento(mundo, "Becos dos fundos", {"testes": [], "inimigoCaiu": False})
    assert not _local_do_evento(mundo, "Taverna inventada", com_evento)


def test_npc_presente_entra_no_painel():
    mundo = initial_world(_hero(), SAL)
    mundo["local"] = "Armazém de sal"
    registrar(mundo, "Um homem de capa encerada observa as sacas.")
    nomes = [n["nome"] for n in mundo_publico(mundo).get("npcs") or []]
    assert "Homem de capa encerada" in nomes
    assert "contrabandista" not in json.dumps(mundo_publico(mundo).get("npcs"), ensure_ascii=False).lower()
