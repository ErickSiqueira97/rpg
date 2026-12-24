"""Tutorial da primeira missão (ajustes gerais, item 3).

Dicas curtas que aparecem na hora em que o assunto acontece na primeira missão da conta: o dado e a CD,
a vida (PV), técnicas e a Via, a Poção de Cura, os testes contra a morte e como sair da missão.
Cada dica aparece uma vez; "Pular as dicas" desliga todas. Quem já jogou uma missão antes (já tem
personagem rodado) não vê o tutorial: ele só vale para a primeira missão da conta.
"""

from __future__ import annotations

# (id, título, texto, quando aparece). A ordem é a de prioridade quando duas valem ao mesmo tempo.
DICAS: tuple[dict, ...] = (
    {"id": "morte", "titulo": "Caído a 0 PV",
     "texto": "Cada ação agora é um teste contra a morte: no d20, 10 ou mais é sucesso. Com 3 sucessos você se "
              "levanta com 1 PV; com 3 falhas é derrota, sem recompensa. Com inimigo de pé, ele segue atacando "
              "você no chão, e cada golpe conta falha. Se preferir, Abandonar missão "
              "devolve o herói à cidade com a vida cheia.",
     "quando": "vida chega a 0"},
    {"id": "pocao", "titulo": "Poção de Cura",
     "texto": "Sua vida está na metade. Abra o Inventário e toque em Usar na Poção de Cura para recuperar PV. "
              "Beba antes de cair: a 0 PV o herói não consegue beber.",
     "quando": "vida na metade ou menos"},
    {"id": "dado", "titulo": "O dado e a CD",
     "texto": "Quando a ação é arriscada, o jogo rola um d20 e soma o seu bônus. Se o total alcança a CD "
              "(a dificuldade: 10 fácil, 13 média, 15 difícil), você consegue. O dado vale como caiu: ninguém muda o número.",
     "quando": "primeiro teste com dado"},
    {"id": "pv", "titulo": "PV é a sua vida",
     "texto": "Golpes e perigos tiram PV. A 0 PV você cai. Fora da missão, na cidade, a vida volta cheia.",
     "quando": "primeira vez que perde vida"},
    {"id": "tecnica", "titulo": "Técnicas e a sua Via",
     "texto": "Técnicas gastam PE, a energia da sua Via. Toque em Técnica nas sugestões ou escreva o nome dela "
              "na ação. Na luta você também pode fugir ou negociar: são testes com CD.",
     "quando": "primeira luta"},
    {"id": "sair", "titulo": "Sair e voltar",
     "texto": "Início só pausa: a missão fica salva e você continua depois. Abandonar missão encerra sem "
              "recompensa e devolve o herói à cidade com a vida cheia.",
     "quando": "depois do primeiro turno"},
)
IDS = tuple(d["id"] for d in DICAS)


def estado(prefs: dict, primeira_missao: bool) -> dict:
    """O que a tela precisa: se o tutorial está ligado nesta missão, as dicas e as já vistas."""
    vistas = [i for i in (prefs.get("dicasVistas") or []) if i in IDS]
    ativo = bool(primeira_missao) and not prefs.get("dicasPuladas") and len(vistas) < len(IDS)
    return {"ativo": ativo, "vistas": vistas, "dicas": [dict(d) for d in DICAS] if ativo else []}


def marcar_vista(prefs: dict, dica: str) -> list[str]:
    vistas = [i for i in (prefs.get("dicasVistas") or []) if i in IDS]
    if dica in IDS and dica not in vistas:
        vistas.append(dica)
    return vistas
