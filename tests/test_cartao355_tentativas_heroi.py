"""Cartão 355 (BLOQUEADOR): na mesa em grupo, um herói recebia o teste de outro sem rolar dado.

A chave das tentativas (`desafios`, app/engine/acao_testes.py) e a memória de repetição (`ultimaAcao`,
app/engine/acao_fontes.acao_repetida) ficavam no mundo comum da mesa, sem herói e sem rodada: a falha de A em
Percepção casava a ação de B e a do próprio A na rodada seguinte, e as duas saíam com o total velho, sem dado.
Agora, na mesa, a tentativa é do herói e da rodada; no solo nada muda.
"""
import json

import pytest

from app.engine import acao_testes
from app.engine.resolve import resolve_action
from app.grupo_comum import _devolver, _visao
from tests.test_bug05_tecnicas import _kong, _mundo

PERCEPCAO = {"tipo": "pericia", "pericia": "percepcao", "alvo": "porta do farol", "dificuldade": "dificil"}
VITAIS_INICIAIS = {"vida": 19, "vidaMax": 19, "pe": 6, "peMax": 6, "energia": 6, "inventario": [], "condicoes": []}


@pytest.fixture
def dados(monkeypatch):
    """Os d20 da sessão, na ordem; o teste lê quantos foram rolados. Fila vazia: o dado de verdade (o da mesa)."""
    fila: list[int] = []
    rolados: list[int] = []
    original = acao_testes._roll_d20_for

    def rolar(sheet, rng, vantagem, desvantagem):
        if not fila:
            dice, used, modo = original(sheet, rng, vantagem, desvantagem)
            rolados.append(used)
            return dice, used, modo
        d = fila.pop(0)
        rolados.append(d)
        return [d], d, "normal"

    monkeypatch.setattr(acao_testes, "_roll_d20_for", rolar)
    return fila, rolados


def _mesa() -> dict:
    comum = {k: v for k, v in _mundo().items() if k not in VITAIS_INICIAIS}
    comum["grupo"] = {"herois": {uid: json.loads(json.dumps(VITAIS_INICIAIS)) for uid in ("a", "b")}}
    return comum


def _agir(mesa: dict, uid: str, rodada: int, texto: str, intent: dict | None = None) -> dict:
    """O caminho da rodada da mesa (app/grupo_narracao.py): a visão do herói, o motor e o _devolver."""
    visao = _visao(mesa, mesa["grupo"]["herois"][uid])
    visao["heroiChave"] = uid
    visao["rodadaGrupo"] = rodada
    res = resolve_action(character=_kong(), world=visao, action=texto, intent=dict(intent or PERCEPCAO),
                         seed=f"g|{rodada}|{uid}", mode="missao", profile="normal", abertura=False, now=0)
    _devolver(mesa, uid, res["mundo"], "")
    return res


def _rolou(res: dict) -> bool:
    rolagem = res.get("rolagem") or {}
    return bool(rolagem.get("dados")) and not rolagem.get("repetida") and not res.get("repetida")


def test_cartao355_dois_herois_mesma_pericia_mesma_rodada_cada_um_rola_o_seu(dados):
    fila, rolados = dados
    fila.extend([4, 17])
    mesa = _mesa()
    a = _agir(mesa, "a", 1, "Examino a porta do farol")
    b = _agir(mesa, "b", 1, "Examino a porta do farol")
    assert _rolou(a) and a["rolagem"]["total"] < a["rolagem"]["cd"]
    assert _rolou(b), b["linhas"]
    assert rolados == [4, 17]
    assert b["rolagem"]["usado"] == 17 and b["rolagem"]["resultado"] == "sucesso"
    assert "Vale o resultado anterior" not in " ".join(b["linhas"])


def test_cartao355_outro_heroi_nunca_herda_a_falha_nem_com_alvo_parecido(dados):
    fila, rolados = dados
    fila.extend([4, 6])
    mesa = _mesa()
    _agir(mesa, "a", 1, "Examino a porta do farol")
    b = _agir(mesa, "b", 1, "Observo a porta do farol alto", {**PERCEPCAO, "alvo": "porta do farol alto"})
    assert _rolou(b), b["linhas"]
    assert rolados == [4, 6]


def test_cartao355_mesmo_heroi_rodada_seguinte_rola_dado_novo(dados):
    fila, rolados = dados
    fila.extend([4, 15, 16])
    mesa = _mesa()
    _agir(mesa, "a", 1, "Examino a porta do farol")
    # Mesmo texto e mesma perícia, na rodada seguinte: é uma ação nova, com dado novo.
    r2 = _agir(mesa, "a", 2, "Examino a porta do farol")
    assert _rolou(r2), r2["linhas"]
    # Com uma palavra a mais ("de novo"), idem.
    r3 = _agir(mesa, "a", 3, "Examino a porta do farol de novo")
    assert _rolou(r3), r3["linhas"]
    assert rolados == [4, 15, 16]


def test_cartao355_repeticao_na_mesma_rodada_reaproveita(dados):
    fila, rolados = dados
    fila.extend([4])
    mesa = _mesa()
    a1 = _agir(mesa, "a", 1, "Examino a porta do farol")
    # A mesma tentativa resolvida de novo na mesma rodada (outro texto, mesma perícia, mesmo alvo): vale o resultado.
    a2 = _agir(mesa, "a", 1, "Olho a porta do farol")
    assert a2["rolagem"]["repetida"] and a2["rolagem"]["total"] == a1["rolagem"]["total"]
    assert "Vale o resultado anterior" in " ".join(a2["linhas"])
    # O mesmo texto de novo, na mesma rodada: segue sem dado.
    a3 = _agir(mesa, "a", 1, "Olho a porta do farol")
    assert not _rolou(a3)
    assert rolados == [4]


def test_cartao355_mesmo_texto_na_mesma_rodada_nada_mudou(dados):
    fila, rolados = dados
    fila.extend([4])
    mesa = _mesa()
    _agir(mesa, "a", 1, "Examino a porta do farol")
    a2 = _agir(mesa, "a", 1, "Examino a porta do farol")
    assert a2.get("repetida") and not _rolou(a2)
    assert "A situação não mudou" in " ".join(a2["linhas"])
    assert rolados == [4]


def test_cartao355_solo_segue_reaproveitando_a_mesma_tentativa(dados):
    fila, rolados = dados
    fila.extend([4])
    mundo = _mundo()
    r1 = resolve_action(character=_kong(), world=mundo, action="Examino a porta do farol", intent=dict(PERCEPCAO),
                        seed="s1", mode="missao", profile="normal", abertura=False, now=0)
    r2 = resolve_action(character=_kong(), world=r1["mundo"], action="Olho a porta do farol", intent=dict(PERCEPCAO),
                        seed="s2", mode="missao", profile="normal", abertura=False, now=0)
    assert r2["rolagem"]["repetida"] and rolados == [4]
    assert list(r2["mundo"]["desafios"]) == ["porta farol|percepcao"]


def test_cartao355_o_nome_do_alvo_na_mesa_nao_mostra_heroi_nem_rodada(dados):
    fila, _ = dados
    fila.extend([4])
    mesa = _mesa()
    _agir(mesa, "a", 1, "Examino a porta do farol")
    a2 = _agir(mesa, "a", 1, "Olho a porta do farol")
    assert a2["linhas"][0].startswith("↺ porta do farol (Percepção)")
    entrada = next(iter(mesa["desafios"].values()))
    assert entrada["alvo"] == "porta farol"


def test_cartao355_inspiracao_na_mesa_acha_a_tentativa_do_heroi(dados):
    fila, _ = dados
    fila.extend([4])
    mesa = _mesa()
    a1 = _agir(mesa, "a", 1, "Examino a porta do farol")
    chave = a1["rolagem"]["desafio"]
    assert chave in mesa["desafios"]
    kong = _kong()
    kong.sheet["inspiracao"] = True
    visao = _visao(mesa, mesa["grupo"]["herois"]["a"])
    visao["heroiChave"] = "a"
    res = resolve_action(character=kong, world=visao, action="Uso minha inspiração", intent={"tipo": "nenhum"},
                         seed="g|1|a|inspiracao", mode="missao", profile="normal", abertura=False, now=0)
    assert res["rolagem"]["bonusAplicado"]
    assert res["mundo"]["desafios"][chave]["ultimaRolagem"]["total"] == res["rolagem"]["total"]


def test_cartao355_falha_social_de_um_heroi_nao_bloqueia_o_outro(dados):
    fila, rolados = dados
    fila.extend([2, 18])
    mesa = _mesa()
    social = {"tipo": "pericia", "pericia": "persuasao", "intencao": "influenciar", "alvo": "Severina",
              "dificuldade": "dificil"}
    a = _agir(mesa, "a", 1, "Convenço a Severina a abrir o arquivo", social)
    assert a["rolagem"]["resultado"] == "falha"
    b = _agir(mesa, "b", 1, "Convenço a Severina a abrir o arquivo", social)
    assert _rolou(b), b["linhas"]
    assert rolados == [2, 18]
    # Quem falhou segue esperando as 24 h.
    a2 = _agir(mesa, "a", 2, "Peço de novo à Severina que abra o arquivo", social)
    assert "aguarde 24 horas" in " ".join(a2["linhas"])


def test_cartao355_o_dado_novo_vai_para_a_mesa_antes_do_resultado(dados):
    """Cartão 323/#742: a ação que rola leva o pedido do dado (`mesa`), que a tela anima antes do resultado."""
    fila, rolados = dados
    fila.extend([4])
    mesa = _mesa()
    _agir(mesa, "a", 1, "Examino a porta do farol")
    b = _agir(mesa, "b", 1, "Examino a porta do farol")
    assert _rolou(b) and len(rolados) == 2
    assert b.get("mesa"), "sem pedido do dado, a tela mostraria o resultado sem rolar"
