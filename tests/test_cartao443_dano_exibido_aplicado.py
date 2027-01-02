"""Cartão 443 (QA em produção, 01/01 16:05): o dano que a arma causa no combate não batia com o dano indicado.

A conta é uma só (app/engine/combat.dano_da_arma e parcelas_do_dano). Aqui cada tela que mostra o dano da arma (o
espaço da arma no Inventário e a comparação ao equipar) é posta contra o golpe de verdade: o das missões
(acao_ataque._dano_do_golpe) e o do duelo do Treino e da Arena (duel._strike). Os dados rolam sempre no máximo (e o
d20 no 10, para não virar crítico): o dano aplicado tem de ser exatamente qtd × lados + fixo do que a tela diz.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.engine import acao_ataque
from app.engine.duel import _strike, profile_from_character
from app.engine.equipment import comparar, equipment_details
from app.inventory import painel
from app.items import detalhar

ATTRS = {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 10, "essencia": 10}

# Armas de tiers diferentes: a espada longa no T1.1 (nunca evoluída), o Montante no T3.2 (+4 de dano e +3 de ataque
# da evolução) e o Martelo de Khorval, raro, com +1 de dano do item, no T2.1. A Lâmina do Primeiro Rasgo escala com o
# nível (d8, d10 no 5, d12 no 11).
CASOS = [
    ("espada_longa", "uma espada longa", None),
    ("montante", "um montante", {"grau": 3, "nivel": 2}),
    ("martelo_khorval", "o Martelo de Khorval", {"grau": 2, "nivel": 1}),
    ("lamina_primeiro_rasgo", "a Lâmina do Primeiro Rasgo", None),
]


def _ficha(arma_id: str, evolucao: dict | None, nivel: int = 11) -> dict:
    sheet = {"classeId": "espadachim", "nivel": nivel, "racaId": "humano"}
    if evolucao:
        sheet["evolucaoArmas"] = {arma_id: dict(evolucao)}
    return sheet


def _mundo(arma_id: str, nome: str) -> dict:
    return {"equipados": {"arma": {"id": arma_id, "nome": nome}}, "inventario": [], "zona": "corpo"}


def _exibido(arma_id: str, nome: str, evolucao: dict | None) -> dict:
    """O que o espaço da arma no Inventário mostra (o pacote que a tela recebe)."""
    sheet, mundo = _ficha(arma_id, evolucao), _mundo(arma_id, nome)
    equipamento = equipment_details(mundo, "espadachim", dict(ATTRS), sheet)
    espaco = next(e for e in painel(mundo, equipamento, ("espadachim", dict(ATTRS)))["espacos"] if e["slot"] == "arma")
    linha = next(a["valor"] for a in espaco["item"]["atributos"] if a["rotulo"] == "Dano")
    return {**espaco["item"]["danoNoGolpe"], "linha": linha}


def _dano_no_motor_das_missoes(arma_id: str, nome: str, evolucao: dict | None, monkeypatch) -> tuple[int, list[int]]:
    """Um acerto comum (sem crítico) do motor das missões, com todo dado no máximo: (dano, lados de cada dado)."""
    lados: list[int] = []

    def no_maximo(_rng, faces):
        lados.append(int(faces))
        return int(faces)

    monkeypatch.setattr(acao_ataque, "roll_die", no_maximo)
    sheet, mundo = _ficha(arma_id, evolucao), _mundo(arma_id, nome)
    heroi = SimpleNamespace(attributes=dict(ATTRS), sheet=sheet, name="Teste")
    a = SimpleNamespace(level=int(sheet["nivel"]), class_id="espadachim")
    acao_ataque._perfil_do_ataque(heroi, mundo, sheet, a)
    a.advantage, a.aimed, a.breath_blow, a.notes, a.flat = False, False, False, [], 0
    alvo = {"nome": "Boneco", "vida": 999, "vidaMax": 999, "ca": 1}
    g = SimpleNamespace(rng=None, swing=0, target=alvo, notes=[], crit=False, used=10, total=10, target_ac=1,
                        seed="c443|ataque")
    acao_ataque._dano_do_golpe(heroi, mundo, sheet, a, g)
    return 999 - alvo["vida"], lados


class _Rng:
    """d20 no 10 (acerta a defesa 1 sem crítico); todo dado de dano no máximo."""

    def randint(self, a: int, b: int) -> int:
        return 10 if b == 20 else b


def _dano_no_duelo(arma_id: str, nome: str, evolucao: dict | None) -> tuple[int, dict]:
    heroi = SimpleNamespace(sheet=_ficha(arma_id, evolucao), attributes=dict(ATTRS), name="Teste",
                            satchel={"equipados": {"arma": {"id": arma_id, "nome": nome}}})
    perfil = profile_from_character(heroi, 11)
    alvo = {"nome": "Boneco", "ca": 1, "vida": 999, "vidaMax": 999}
    dano, _linha = _strike(_Rng(), perfil, alvo, False, com_furia=False)
    return dano, perfil


@pytest.mark.parametrize("arma_id,nome,evolucao", CASOS)
def test_cartao443_inventario_mostra_o_dano_que_o_motor_das_missoes_aplica(arma_id, nome, evolucao, monkeypatch):
    exibido = _exibido(arma_id, nome, evolucao)
    aplicado, lados = _dano_no_motor_das_missoes(arma_id, nome, evolucao, monkeypatch)
    # Os dados que o motor rolou são os que a tela anuncia (o Montante rola 2d6, a Lâmina d12 no nível 11)...
    assert lados == [exibido["lados"]] * exibido["qtd"]
    # ...e o dano aplicado é dados + o fixo anunciado (atributo, marco, item e evolução), sem parcela escondida.
    assert aplicado == exibido["qtd"] * exibido["lados"] + exibido["fixo"]
    assert exibido["linha"].startswith(f"{exibido['qtd']}d{exibido['lados']} + {exibido['fixo']}")


@pytest.mark.parametrize("arma_id,nome,evolucao", CASOS)
def test_cartao443_duelo_aplica_o_mesmo_dano_que_o_inventario_mostra(arma_id, nome, evolucao):
    exibido = _exibido(arma_id, nome, evolucao)
    aplicado, perfil = _dano_no_duelo(arma_id, nome, evolucao)
    assert aplicado == exibido["qtd"] * exibido["lados"] + exibido["fixo"]
    assert int(perfil.get("qtdDados") or 1) == exibido["qtd"]


def test_cartao443_montante_evoluido_no_duelo_rolava_um_dado_e_sem_evolucao():
    """O caso concreto: Montante no T3.2, espadachim 11, Força 16. A tela diz 2d6 + 9 (Força +3, marco +2, evolução
    +4); o duelo rolava 1d6 + 5 e não somava o +3 de ataque da evolução."""
    exibido = _exibido("montante", "um montante", {"grau": 3, "nivel": 2})
    assert exibido["texto"] == "2d6 + 9 cortante"
    assert "evolução +4" in exibido["detalhe"]
    aplicado, perfil = _dano_no_duelo("montante", "um montante", {"grau": 3, "nivel": 2})
    assert aplicado == 12 + 9
    assert "evolução +3" in perfil["ataqueOrigem"]
    _dano_t1, perfil_t1 = _dano_no_duelo("montante", "um montante", None)
    assert perfil["ataque"] == perfil_t1["ataque"] + 3


def test_cartao443_a_tier_muda_o_exibido_e_o_aplicado_juntos(monkeypatch):
    t1 = _exibido("montante", "um montante", None)
    t3 = _exibido("montante", "um montante", {"grau": 3, "nivel": 2})
    assert t3["fixo"] - t1["fixo"] == 4
    aplicado_t1, _ = _dano_no_motor_das_missoes("montante", "um montante", None, monkeypatch)
    aplicado_t3, _ = _dano_no_motor_das_missoes("montante", "um montante", {"grau": 3, "nivel": 2}, monkeypatch)
    assert aplicado_t3 - aplicado_t1 == 4


def test_cartao443_comparar_ao_equipar_usa_os_dados_do_golpe():
    """A comparação mostrava "d6" para o Montante (2d6) e dizia que ele batia menos que a espada longa (d10 sem
    escudo). Agora mostra a conta do golpe e a seta certa."""
    sheet = _ficha("espada_longa", None)
    mundo = _mundo("espada_longa", "uma espada longa")
    linha = next(li for li in comparar(mundo, {"id": "montante", "nome": "um montante", "slot": "arma", "dado": 6,
                                                "qtdDados": 2}, dict(ATTRS), sheet)["linhas"] if li["rotulo"] == "Dano")
    assert linha["antes"] == "1d10 + 5 cortante"
    assert linha["depois"] == "2d6 + 5 cortante"
    assert linha["delta"] == 1


def test_cartao443_cartao_da_arma_que_escala_diz_o_dado_do_nivel():
    texto = next(a["valor"] for a in detalhar("a Lâmina do Primeiro Rasgo")["atributos"] if a["rotulo"] == "Dano")
    assert "d10 a partir do nível 5" in texto and "d12 a partir do 11" in texto
