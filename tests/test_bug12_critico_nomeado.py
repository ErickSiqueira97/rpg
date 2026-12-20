"""Bug 12 do playtest de 15/12 (noite): o dano do crítico nomeia a arma e mostra os dados dobrados e o modificador."""
import json

from app.engine import acao_ataque
from app.engine.resolve import resolve_action
from app.story import Character

ATTRS = {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 8, "essencia": 10}


def _critico(monkeypatch, classe="sentinela", nivel=1, d20=20):
    monkeypatch.setattr(acao_ataque, "_roll_d20_for", lambda sheet, rng, a, d: ([d20], d20, "normal"))
    heroi = Character("c", "u", "Rizzo", "Porto", "Guerreiro", "", dict(ATTRS), {"classeId": classe, "nivel": nivel})
    mundo = {"vida": 12, "vidaMax": 12, "zona": "corpo", "condicoes": [], "inventario": [], "emCombate": True,
             "equipados": {"arma": {"id": "adaga"}},
             "inimigos": [{"nome": "Rato", "vida": 60, "vidaMax": 60, "ca": 10, "zona": "corpo", "ativo": True}]}
    res = resolve_action(character=heroi, world=json.loads(json.dumps(mundo)), action="Ataco o rato com a adaga",
                         intent={"tipo": "ataque", "intencao": "atacar", "alvo": "Rato"}, seed="s",
                         mode="missao", profile="normal", abertura=False, now=0)
    return res, res.get("mesa")


def test_bug12_critico_da_adaga_e_2d4_mais_forca_com_o_nome(monkeypatch):
    res, mesa = _critico(monkeypatch)
    linha = next(linha for linha in res["linhas"] if linha.startswith("⚔️ Ataque"))
    assert "crítico" in linha and "dano Adaga: 2d4 + 3 = " in linha, linha
    conta = next(g["danoConta"] for g in mesa["grupos"] if g.get("danoConta"))
    assert conta["fonte"] == "Adaga" and conta["mod"] == 3


def test_bug12_punho_de_aura_diz_que_o_dado_e_das_artes_marciais(monkeypatch):
    res, _mesa = _critico(monkeypatch, "punho_de_aura")
    linha = next(linha for linha in res["linhas"] if linha.startswith("⚔️ Ataque"))
    assert "Artes Marciais: 2d" in linha, linha


def test_bug12_golpe_oculto_nao_conta_os_dados_extras_duas_vezes(monkeypatch):
    """Aceitação da Fase 1c: o duelo mostrou "Espada curta: 4d6 + 11 → 12". Os 3d6 do golpe oculto entravam
    nos dados da mesa e também no número fixo. Agora o fixo é o dano menos todos os dados rolados."""
    res, mesa = _critico(monkeypatch, "sombra", nivel=5, d20=15)
    grupo = next(g for g in mesa["grupos"] if g.get("danoConta"))
    conta = grupo["danoConta"]
    dados = sum(int(d["valor"]) for d in grupo["dados"])
    assert len(grupo["dados"]) == 4  # 1d4 da adaga + 3d6 do golpe oculto (nível 5: inteiro)
    assert conta["mod"] == conta["final"] - dados == 3, (conta, grupo["dados"])
