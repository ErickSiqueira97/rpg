"""Cartão 330 (playtest do Quati, 29/12): o nome do obstáculo chegava cortado ("Bosque Raposas", sem o "das") e
ações diferentes recebiam a resposta pronta de outra ("✔ pela: já resolvido", "mesma abordagem")."""

import json

from app.engine.acao_testes import _challenge_target
from app.story import _challenge_lines
from tests.test_narrador_testes import _falha, _fraco, _intent, _play, _world


def _sucesso(action, intent, world=None):
    for n in range(200):
        res = _play(action, intent, world=json.loads(json.dumps(world or _world())), seed=f"ok{n}")
        if (res["rolagem"] or {}).get("resultado") == "sucesso":
            return res
    raise AssertionError("nenhuma semente passou")


def test_o_jogador_le_o_nome_inteiro_do_obstaculo():
    primeiro = _sucesso("escalo o barranco do Bosque das Raposas", _intent(dificuldade="facil", alvo="Bosque das Raposas"))
    depois = _play("escalo o barranco do Bosque das Raposas", _intent(alvo="Bosque das Raposas"), world=primeiro["mundo"], seed="d")
    linha = next(linha for linha in depois["linhas"] if "já resolvido" in linha)
    assert linha.startswith("✔ Bosque das Raposas (Atletismo): já resolvido"), linha
    # O narrador também recebe o nome inteiro (e não o repete torto na prosa).
    assert _challenge_lines(depois["mundo"])[0].startswith("Bosque das Raposas (Atletismo")


def test_falha_repetida_mostra_o_nome_inteiro():
    hero = _fraco()
    primeira = _falha("escalo o paredão do Farol Apagado", _intent(dificuldade="dificil", alvo="Farol Apagado"), hero=hero)
    de_novo = _play("tento escalar o paredão do Farol Apagado mais uma vez", _intent(dificuldade="dificil", alvo="Farol Apagado"), world=primeira["mundo"], seed="x", hero=hero)
    assert de_novo["rolagem"]["repetida"] is True
    assert de_novo["linhas"][0].startswith("↺ Farol Apagado (Atletismo)"), de_novo["linhas"][0]


def test_sem_alvo_acoes_diferentes_nao_viram_o_mesmo_desafio():
    assert _challenge_target({}, "Escalo pela escada molhada do farol") != _challenge_target({}, "Salto pela ponte de corda podre")
    primeiro = _sucesso("Escalo pela escada molhada do farol", _intent(dificuldade="facil", alvo=""))
    outro = _play("Salto pela ponte de corda podre", _intent(dificuldade="facil", alvo=""), world=primeiro["mundo"], seed="p")
    assert not any("já resolvido" in linha for linha in outro["linhas"]), outro["linhas"]
    assert outro["rolagem"]["dados"]  # rolou o teste da ação nova
    # Sem alvo do árbitro, a linha nomeia o teste, não a chave cortada ("✔ escada molhada farol").
    de_novo = _play("Escalo pela escada molhada do farol", _intent(alvo=""), world=primeiro["mundo"], seed="q")
    assert any(linha.startswith("✔ Atletismo: já resolvido") for linha in de_novo["linhas"]), de_novo["linhas"]


def test_uma_palavra_em_comum_nao_e_o_mesmo_obstaculo():
    hero = _fraco()
    primeira = _falha("escalo a escada molhada do farol", _intent(dificuldade="dificil", alvo="escada do farol"), hero=hero)
    outra = _play("escalo a parede lisa do farol", _intent(dificuldade="dificil", alvo="parede do farol"), world=primeira["mundo"], seed="w", hero=hero)
    assert not outra["rolagem"].get("repetida")
    assert not any("mesma abordagem" in linha for linha in outra["linhas"])
