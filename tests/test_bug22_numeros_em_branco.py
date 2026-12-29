"""Bug 22 do playtest de 15/12 (noite): narração do duelo com números em branco ("total de ,", "d +  = ")."""
from app.story import parse_narration, sem_lacunas


def test_bug22_frases_com_lacuna_saem_e_o_resto_fica():
    texto = ("Rizzo avança com a lâmina erguida. A rolagem é um total de , e o golpe entra. O dano é de d +  = . "
             "Kong recua, ofegante, com uma vida máxima de PV. A poeira sobe no pátio.")
    limpo = sem_lacunas(texto)
    assert limpo == "Rizzo avança com a lâmina erguida. A poeira sobe no pátio."


def test_bug22_prosa_normal_nao_muda():
    texto = "A lâmina corta o ar. Kong é rápido, mas não o bastante. O golpe de Rizzo foi de mestre!"
    assert sem_lacunas(texto) == texto


def test_bug22_frase_da_cd_fica_para_o_conserto_proprio():
    assert "CD" in sem_lacunas("Você tenta. O CD para esse teste é . A porta range.")


def test_bug22_parse_narration_limpa():
    bruto = "<narrativa>\nO golpe entra. O dano é de d +  = . Kong cambaleia.\n</narrativa>\n<estado>{}</estado>"
    assert parse_narration(bruto).narrative == "O golpe entra. Kong cambaleia."


def test_bug22_virgula_e_pergunta_comuns_nao_sao_lacuna():
    texto = "Kong é, sem dúvida, forte. Sabe quem foi? Ele sabe o que é. O dano está feito, e a vida segue."
    assert sem_lacunas(texto) == texto


def test_bug22_tecnica_de_ataque_mostra_dado_mais_modificador(monkeypatch):
    import re

    from app.engine import acao_tecnicas
    from tests.test_bug05_tecnicas import _mundo, _turno

    monkeypatch.setattr(acao_tecnicas, "roll_d20", lambda rng, a, d: ([15], 15, "normal"))
    rato = {"nome": "Rato", "vida": 60, "vidaMax": 60, "ca": 10, "zona": "corpo", "ativo": True}
    res = _turno("Uso Impacto Concentrado contra o Rato", {"tipo": "tecnica", "intencao": "tecnica", "alvo": "Rato"},
                 _mundo(inimigos=[rato], emCombate=True))
    linha = next((linha for linha in res["linhas"] if linha.startswith("✨ Técnica")), "")
    assert re.search(r"dano \d+d6 [+-] \d+ = \d+ ", linha), res["linhas"]
    contas = [g["danoConta"] for g in (res.get("mesa") or {}).get("grupos") or [] if (g.get("danoConta") or {}).get("fonte")]
    assert contas and contas[0]["fonte"].startswith("Impacto Concentrado") and contas[0]["mod"] != 0


def test_cartao290_mesa_barra_sem_numero_sai():
    """Mesa do Quati (28/12): o narrador deixa a moldura do número ("com / de vida") e a mesa não reescreve."""
    bruto = ("<narrativa>\nO golpe acerta Bambu, deixando-o com / de vida. Quati tem vida / e está equipado. "
             "A vida reduzida para /. A poeira assenta na arena.\n</narrativa>\n<estado>{}</estado>")
    assert parse_narration(bruto).narrative == "A poeira assenta na arena."


def test_cartao290_barra_com_numero_e_e_ou_ficam():
    texto = "Bambu fica com 8/12 de vida. Escolha lutar e/ou fugir. A porta range."
    assert sem_lacunas(texto) == texto
