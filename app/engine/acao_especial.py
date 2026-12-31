"""Ação especial do inimigo (SRD 5.2.1, Etapa 3, aprovada pelo Erick em 16/12): sopro, olhar, grito, mordida
venenosa. O motor decide, o narrador conta.

A ficha da criatura traz no máximo uma `especial`:
  {"nome", "salvaguarda" (atributo do herói), "cd" (até 17), "dano" [qtd, lados]?, "danoMod"?, "tipoDano"?,
   "condicao"?, "rodadas"? (até 3), "recarga"? (rodadas até voltar; padrão 3)}

Na vez do inimigo, se a ação está pronta, ele a usa no lugar do ataque: o herói rola a salvaguarda; falhou, leva o
dano todo e a condição; passou, metade do dano e nada de condição. Depois ela volta a cada `recarga` rodadas. Não
vale no ataque de oportunidade.
"""

from __future__ import annotations

from app.frases import plural
from app.engine import condicoes as cond
from app.engine.math import ATTR_NAMES
from app.engine.rng import anotar, roll_d20, roll_die, roller

RECARGA_PADRAO = 3
CD_MAX = 17
RODADAS_MAX = 3
CAMPO_ESPERA = "especialEspera"
CAMPO_AVISO = "especialArmado"  # golpe telegrafado (especial com "aviso") já anunciado


def _pronta(inimigo: dict) -> bool:
    """Desconta uma vez de espera; devolve se a ação está pronta nesta vez."""
    espera = int(inimigo.get(CAMPO_ESPERA) or 0)
    if espera > 0:
        inimigo[CAMPO_ESPERA] = espera - 1
        return False
    return True


def _impedido(world: dict, inimigo: dict) -> bool:
    """Herói caído, inimigo sem ação (atordoado...), provocado por outro herói ou enfeitiçado: segue o ataque
    normal, que já trata cada caso."""
    chave = str(world.get("heroiChave") or "heroi")
    sem_acao = any(cond.CONDICOES.get(cid, {}).get("perdeAcao") for cid in cond.ativas(inimigo))
    provocado = cond.tem(inimigo, "provocado")
    # Silenciado (Zona Muda, Lote M3): sem som, nada de sopro, grito ou feitiço; segue o ataque normal.
    calado = any(cond.CONDICOES.get(cid, {}).get("semEspecial") for cid in cond.ativas(inimigo))
    return int(world.get("vida") or 0) <= 0 or sem_acao or provocado or calado or cond.nao_ataca(inimigo, chave)


def separar(character, world: dict, sheet: dict, alvos: list[dict], seed: str, mode: str, profile: str,
            *, oportunidade: bool = False) -> tuple[list[dict], list[str]]:
    """(inimigos que ainda atacam normalmente, linhas de quem usou a ação especial)."""
    from app.engine import magias_m4

    # Passo Piscante (Lote M4): você sumiu nesta rodada; a ação especial espera e o ataque normal acha o vazio.
    if oportunidade or magias_m4.piscou(world, f"{seed}|m4"):
        return alvos, []
    atacam, linhas = [], []
    for i, inimigo in enumerate(alvos):
        especial = inimigo.get("especial")
        if not isinstance(especial, dict) or _impedido(world, inimigo) or not _pronta(inimigo):
            atacam.append(inimigo)
            continue
        if especial.get("aviso") and not inimigo.get(CAMPO_AVISO):
            # Golpe telegrafado: nesta vez ele só arma (não ataca); solta na próxima. Defesa agora dá vantagem.
            inimigo[CAMPO_AVISO] = True
            linhas.append(f"⚠️ {inimigo.get('nome') or 'O inimigo'} {especial['aviso']}: na próxima vez dele vem "
                          f"{especial.get('nome') or 'a ação especial'}. Fazer Defesa agora dá vantagem na resistência.")
            continue
        inimigo[CAMPO_AVISO] = False
        inimigo[CAMPO_ESPERA] = max(1, int(especial.get("recarga") or RECARGA_PADRAO))
        linhas.extend(usar(character, world, sheet, inimigo, especial, f"{seed}|especial|{i}", mode, profile))
    return atacam, linhas


def usar(character, world: dict, sheet: dict, inimigo: dict, especial: dict, seed: str, mode: str,
         profile: str) -> list[str]:
    from app.engine import magias_m4

    engolida = magias_m4.engolir(character, world, sheet, inimigo, especial, seed + "|engolir")  # Lote M4
    if engolida and engolida[-1].endswith("não sai."):
        return engolida
    return [*(engolida or []), *_resolver(character, world, sheet, inimigo, especial, seed, mode, profile)]


def _resolver(character, world: dict, sheet: dict, inimigo: dict, especial: dict, seed: str, mode: str,
              profile: str) -> list[str]:
    from app.engine import antimagia, magias_m4
    from app.engine.acao_comum import _save_bonus
    from app.engine.acao_vida import _apply_damage, _character_resistances, teto_do_golpe
    from app.engine.combat import apply_resistance

    nome = str(inimigo.get("nome") or "O inimigo")
    atributo = str(especial.get("salvaguarda") or "agilidade")
    cd = min(CD_MAX, int(especial.get("cd") or 13))
    anotar(seed, nome=nome)
    bonus, vant, desv = _save_bonus(character, sheet, world, atributo)
    vant = vant or bool(especial.get("aviso") and world.get("defesa"))  # respondeu ao golpe armado com Defesa
    _d, usado, _m = roll_d20(roller(seed), vant, desv)
    total = usado + bonus
    passou = total >= cd
    linha = (f"💥 {nome} usa {especial.get('nome') or 'a ação especial'}: resistência de {ATTR_NAMES.get(atributo, atributo)} "
             f"{usado} + {bonus} = {total} vs CD {cd} — {'você resiste' if passou else 'falha'}")
    partes = []
    devolve = 0
    if especial.get("dano"):
        qtd, lados = (int(v) for v in especial["dano"])
        rng = roller(seed + "|dano")
        bruto = max(1, sum(roll_die(rng, lados) for _ in range(qtd)) + int(especial.get("danoMod") or 0))
        tipo = str(especial.get("tipoDano") or inimigo.get("tipoDano") or "contundente")
        dano = apply_resistance(bruto // 2 if passou else bruto, tipo, _character_resistances(sheet, world))
        dano, _cortou = teto_do_golpe(world, dano)  # anti-one-shot da mesa que o declara (o Krampus)
        vida_antes = int(world.get("vida") or 0)
        _apply_damage(world, dano, mode=mode, profile=profile, crit=False, sheet=sheet)
        # Fase 2, Prompt 1: se a Inspiração rerrolar e passar, volta a diferença para a metade (só o que saiu da vida).
        devolve = min(dano - apply_resistance(bruto // 2, tipo, _character_resistances(sheet, world)),
                      vida_antes - int(world.get("vida") or 0))
        partes.append(f"{dano} {tipo}")
    barrada = magias_m4.condicao_barrada(world, inimigo, str(especial.get("condicao") or ""))  # Círculo de Cinza
    if especial.get("condicao") and not passou and not barrada:
        rodadas = max(1, min(RODADAS_MAX, int(especial.get("rodadas") or 1)))
        # A condição de quem usa técnicas é mágica (o Desfazer o Nó, Lote M4, tira).
        if cond.aplicar(world, str(especial["condicao"]), rodadas, cd=cd, salvar=atributo,
                        magica=antimagia.usa_tecnicas(inimigo)):
            partes.append(f"{cond.nome(str(especial['condicao']))} ({plural(rodadas, 'rodada', 'rodadas')})")
    if not passou:
        from app.engine.oferta_inspiracao import guardar_salvaguarda

        guardar_salvaguarda(world, sheet, {"rotulo": f"Resistência de {ATTR_NAMES.get(atributo, atributo)}", "usado": usado,
                                           "bonus": bonus, "cd": cd, "devolve": max(0, devolve),
                                           "condicao": str(especial.get("condicao") or "")})
    fim = f" · {', '.join(partes)}" if partes else ""
    return [f"{linha}{fim}. Vida {world.get('vida')}/{world.get('vidaMax')}."]
