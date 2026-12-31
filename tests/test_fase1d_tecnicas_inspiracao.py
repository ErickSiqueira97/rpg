"""Fase 1d, Frente A (motor): Folhear o Amanhã sem dano e a Inspiração mostrando "2 → 7 (+5)"."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from test_bug05_tecnicas import ATTRS, _mundo, _turno  # noqa: E402

from app.engine.acao_testes import _maybe_bonus_die  # noqa: E402
from app.techniques import TECNICAS, carta  # noqa: E402


def test_folhear_o_amanha_nao_tem_dado_de_dano_no_cartao_nem_na_rolagem():
    """O cartão "2d8+4" não se reproduz: a carta não tem dados e a rolagem é de utilidade, sem dano."""
    sheet = {"classeId": "punho_de_aura", "nivel": 5, "reserva": "plena", "viaId": "aura"}
    regra = carta(TECNICAS["magia_adivinhacao"], sheet, ATTRS, "")["regra"]
    assert regra["dados"] is None and regra["media"] is None and regra["dano"] == ""
    res = _turno("Uso Folhear o Amanhã", {"tipo": "salvaguarda", "atributo": "percepcao"})
    rolagem = res["rolagem"]
    assert rolagem["efeito"] == "utilidade" and not rolagem.get("dano") and not rolagem.get("danoDados")


def _ultimo_teste_que_falhou(usado=2):
    return {"tipo": "teste", "rotulo": "Atletismo", "dados": [usado], "usado": usado, "natural": usado, "mod": 3,
            "total": usado + 3, "cd": 12, "resultado": "falha"}


def test_rerrolar_com_inspiracao_guarda_o_dado_novo_e_mostra_a_diferenca():
    mundo = _mundo(ultimaRolagem=_ultimo_teste_que_falhou(2))
    sheet = {"inspiracao": True}
    res = _maybe_bonus_die(json.loads(json.dumps(mundo)), sheet, "Uso minha inspiração.", "seed-insp")
    rolagem = res["rolagem"]
    novo = rolagem["usado"]
    assert rolagem["dados"] == [novo] and rolagem["total"] == novo + 3
    assert rolagem["inspiracao"] == {"antes": 2, "depois": novo}
    assert f"d20 2 → {novo} ({novo - 2:+d})" in res["linhas"][0]
    assert sheet["inspiracao"] is False


def test_inspiracao_no_ataque_aparece_nos_atalhos_do_duelo_e_da_missao():
    duelo = Path("static/duelo-tela.js").read_text(encoding="utf-8")
    missao = Path("static/missao-tela.js").read_text(encoding="utf-8")  # cartão 375: as opções da missão, solo e mesa
    assert "Atacar com Inspiração" in duelo and "usando minha inspiração" in duelo
    assert "Atacar com Inspiração" in missao


def test_furia_soma_o_dano_itemizado_e_e_de_cada_heroi_na_campanha():
    from types import SimpleNamespace

    from app.engine.acao_ataque import dano_da_furia
    from app.grupo_comum import VITAIS

    furioso = {"classeId": "furioso", "nivel": 3}
    corpo = SimpleNamespace(ranged=False, ability="forca")
    assert dano_da_furia({"furiaAtiva": True}, furioso, corpo) == 2
    assert dano_da_furia({"furiaAtiva": True}, {**furioso, "nivel": 9}, corpo) == 3
    assert dano_da_furia({}, furioso, corpo) == 0
    assert dano_da_furia({"furiaAtiva": True}, furioso, SimpleNamespace(ranged=True, ability="agilidade")) == 0
    # Na campanha a Fúria é do herói, não da mesa inteira.
    assert "furiaAtiva" in VITAIS


def test_resistencia_aparece_na_conta_do_golpe_do_inimigo():
    texto = Path("app/engine/acao_inimigos.py").read_text(encoding="utf-8")
    assert '" (resistência)"' in texto and "{raw} → " in texto


def test_fora_de_combate_sem_tecnica_nem_alvo_pergunta_em_quem():
    res = _turno("Conjuro uma técnica", {"tipo": "tecnica", "intencao": "tecnica"})
    texto = "\n".join(res["linhas"])
    assert "Em quem" in texto and res["mundo"]["pe"] == 6
