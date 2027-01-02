"""Torre Infinita (cartão 392): o narrador das missões narra o turno que o motor da Torre já resolveu.

O motor (``torre_motor.agir``) segue sendo o juiz e grava o turno antes; aqui só sai a prosa. Mesmo narrador, mesmo
prompt e mesmo resultado travado das missões e da mesa (``Narrator._gather``, ``story.SYSTEM_PROMPT``,
``format_locked``), mesma limpeza e moderação da saída. O narrador não mexe no mundo da Torre (o patch é ignorado).

Cobrança: o turno narrado paga 1 turno do contador único (``limite_ia``). No teto, vaga cheia, prazo estourado ou
provedor fora, a Torre não trava: sai a narração de reserva do solo (``memory.narrativa_de_reserva``), sem cobrar.
"""

from __future__ import annotations

import time

from app.gate import GateFull, GateTimeout
from app.llm import NarratorUnavailable, log_narrator_failure

TORRE_NOTA = """
TORRE INFINITA
- Não há roteiro de missão: é um andar da Torre, o herói contra o guardião (e os reforços dele). Se vier ANDAR, o
  andar tem uma prova antes ou junto da luta (passar escondido, achar a porta, quebrar o selo): narre a etapa que ele
  diz, sem pôr o guardião na cena antes da hora.
- Narre só a ação do jogador com o RESULTADO_TRAVADO e a resposta do guardião. O resultado não muda.
- Ninguém foge e ninguém descansa no meio da luta. Não feche o andar antes de o resultado dizer que ele acabou.
- Prosa de 1 a 3 parágrafos curtos. Termine com a luta aberta para a próxima ação.
"""


def _reserva(res: dict, antes: dict, texto: str) -> str:
    from app.memory import narrativa_de_reserva

    return narrativa_de_reserva(res, antes, texto).strip()


def _mensagens(ficha, texto: str, res: dict, antes: dict, andar: int, anterior: str, nota: str = "") -> list[dict]:
    from app.engine.resolve import format_locked
    from app.story import SYSTEM_PROMPT, format_sheet, format_world

    return [
        {"role": "system", "content": SYSTEM_PROMPT + TORRE_NOTA},
        {"role": "user", "content": (f"TORRE INFINITA · {andar}º andar{nota}\n\n{format_sheet(ficha)}\n\n{format_world(antes)}"
                                     f"\n\nÚltima cena:\n{anterior or '(início do andar)'}"
                                     f"\n\n<acao_do_jogador>\n{texto}\n</acao_do_jogador>\n{format_locked(res)}")},
    ]


async def _prosa(narrator, settings, rota: str, mensagens: list[dict], mundo: dict, antes: dict | None = None,
                 heroi: str = "") -> str:
    from app.moderation import fade_to_black
    from app.narrator import teto_narracao
    from app.prosa_limpa import limpar_prosa
    from app.story import moralizes, nomes_da_cena, parse_narration, separar_nomes_colados, strip_moralizing

    prazo = time.monotonic() + max(1.0, float(settings.narrador_orcamento_segundos))
    async with narrator.gate:
        bruto, *_ = await narrator._gather(rota, mensagens, expect="prose", prazo=prazo,
                                           max_tokens=teto_narracao(settings))
    # Cartão 430: a Torre passava só por limpar_prosa. O nome do guardião ou do herói grudado ("oGuardiãoavança") e a
    # frase colada ("recua.Ele") seguiam na tela; o solo, a mesa e o duelo já passam por separar_nomes_colados.
    texto = separar_nomes_colados(limpar_prosa(parse_narration(bruto).narrative.strip(), mundo),
                                  nomes_da_cena(antes or {}, mundo, extras=(heroi,)))
    if moralizes(texto):
        texto = strip_moralizing(texto)
    texto = fade_to_black(texto)
    if texto and await narrator.moderator.check(texto, "output") is not None:
        return ""
    return texto


async def narrar(narrator, store, settings, user, ficha, *, texto: str, res: dict, antes: dict, andar: int,
                 anterior: str, now: int, nota: str = "") -> str:
    """A prosa do turno da Torre. Nunca falha: sem narrador, devolve a reserva do motor."""
    from app.limite_ia import limite_unico
    from app.plans import day_key, effective_plan, llm_route

    if narrator is None:
        return _reserva(res, antes, texto)
    mundo = res["mundo"] if isinstance(res.get("mundo"), dict) else antes
    dia = day_key(now, settings.day_offset_hours)
    permitido, _usados = store.consume_turn(user.id, dia, limite_unico(store, settings, user, now))
    if not permitido:
        return _reserva(res, antes, texto)
    rota = llm_route(effective_plan(user.plan, user.trial_ends_at, now, user.pro_ate))
    narrada = ""
    try:
        narrada = await _prosa(narrator, settings, rota, _mensagens(ficha, texto, res, antes, andar, anterior, nota), mundo,
                              antes=antes, heroi=getattr(ficha, "name", ""))
    except NarratorUnavailable as exc:
        log_narrator_failure(exc, settings.secrets)
    except (GateFull, GateTimeout):
        pass
    if not narrada:
        store.refund_turn(user.id, dia)  # reserva não cobra (válvula 2)
        return _reserva(res, antes, texto)
    return narrada
