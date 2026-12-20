"""Achado épico: a chance de um item Épico cair na conclusão (SRD 5.2.1, Etapa 1, Parte 3; decisão do Erick).

Os épicos (app/engine/itens_srd_epicos.py) não vão para a loja. Cada conclusão elegível sorteia uma chance; a ideia
é ser difícil, mas não impossível, e dar motivo para jogar depois de subir de nível.

- Só conta conclusão de rank B ou acima. Rotina paga 1%, contrato 2%, ato de saga 4%, ato de campanha de grupo
  4% para cada herói; o último ato de uma saga e o fim de uma campanha, 15%. Rank A e S somam metade.
- Repetição conta (o teto diário de turnos e o limite de rotinas pagas seguram o farm).
- Garantia de azar: depois de GARANTIA conclusões elegíveis sem achado, a próxima garante, e o contador zera.
- A semente é a da conclusão: recarregar não muda o resultado.
- O item vem dos épicos que o herói ainda não achou nem tem; consumível pode repetir. Os amaldiçoados também caem.
  Quem já tem todos recebe RUNAS_SEM_EPICO Runas.

Parte 4 (decisão do Erick): quando o achado cai numa conclusão de rank A, 1 em 4 vira Lendário; no rank S, 1 em 3.
A peça lendária segue as mesmas regras (uma que o herói ainda não achou nem tem); sem lendário a dar, fica o épico.

Fase 1e (18/12, plano da Sasa): o achado ficou mais raro e o lendário virou prêmio de fim.
- Chance pela metade: rotina 0,5%, contrato 1%, ato de saga e de campanha 2%, fim de saga ou campanha 8%; rank A e S
  1,5 vez (o fim, 12%).
- Lendário só no fim de saga ou campanha de rank A (1 em 10 achados) ou em qualquer achado de rank S (1 em 6). O achado
  comum de rank A é sempre épico.
- Os freios do XP (app/progressao.py) valem no sorteio: repetir o roteiro dá metade da chance e, da terceira vez em
  diante, 10%; herói acima da faixa do rank, 25%; o bônus de fim só na primeira conclusão do roteiro. Toda conclusão
  elegível conta para a garantia, que passou de 40 para 80.

O motor sorteia; o narrador só conta o achado (a linha vai para o registro da missão).
"""

from __future__ import annotations

from app.engine.rng import roll_die, roller

CHANCE = {"rotina": 0.5, "missao": 1.0, "saga": 2.0, "grupo": 2.0}
CHANCE_FIM = 8.0
RANKS_ELEGIVEIS = ("B", "A", "S")
RANKS_ALTOS = ("A", "S")
FATOR_RANK_ALTO = 1.5
GARANTIA = 80
RUNAS_SEM_EPICO = 1000
CAMPO = "achadoEpico"
MAX_ACHADOS = 100
# Rank -> 1 em N achados vira lendário (Fase 1e: no rank A, só no fim de saga ou campanha).
UM_EM_LENDARIO = {"A": 10, "S": 6}
LENDARIO_SO_NO_FIM = ("A",)


def _do_srd(raridade: str) -> dict[str, dict]:
    from app.items import ITEMS

    return {pid: item for pid, item in ITEMS.items()
            if item.get("raridade") == raridade and str(item.get("origem_srd") or "").startswith("magic-items:")}


def epicos() -> dict[str, dict]:
    """Todos os épicos que podem cair, por id (equipamento, consumível e livro)."""
    return _do_srd("epico")


def lendarios() -> dict[str, dict]:
    """Os lendários do SRD (Parte 4), que caem no achado de rank A e S."""
    return _do_srd("lendario")


def chance(tipo: str, rank: str | None, *, ultimo: bool = False, vezes_antes: int = 0,
           nivel: int | None = None) -> float:
    """Chance em % de uma conclusão (0 se não é elegível), com os freios do XP (Fase 1e): repetição, herói acima da
    faixa e o bônus de fim só na primeira conclusão do roteiro."""
    from app.progressao import ABAIXO_DO_NIVEL, abaixo_do_nivel, fator_repeticao

    if rank not in RANKS_ELEGIVEIS or tipo not in CHANCE:
        return 0.0
    fim = ultimo and int(vezes_antes or 0) == 0
    base = CHANCE_FIM if fim else CHANCE[tipo]
    base = base * FATOR_RANK_ALTO if rank in RANKS_ALTOS else base
    base *= fator_repeticao(vezes_antes)
    if nivel is not None and abaixo_do_nivel(rank, nivel):
        base *= ABAIXO_DO_NIVEL
    return round(base, 4)


def ultimo_ato_da_saga(roteiro_id: str) -> bool:
    from app.sagas import saga_do_ato

    achado = saga_do_ato(roteiro_id)
    return bool(achado) and achado[1].numero == max(a.numero for a in achado[0].atos)


def chance_do_roteiro(roteiro_id: str, rank: str | None, tipo: str) -> float:
    """A chance que o cartão da missão mostra: ato de saga pelo tipo saga (e o último ato pelo fim)."""
    from app.sagas import saga_do_ato

    if saga_do_ato(roteiro_id):
        return chance("saga", rank, ultimo=ultimo_ato_da_saga(roteiro_id))
    return chance(tipo, rank)


def estado(sheet: dict | None) -> dict:
    bruto = (sheet or {}).get(CAMPO)
    bruto = bruto if isinstance(bruto, dict) else {}
    sem = max(0, int(bruto.get("semAchar") or 0))
    return {"semAchar": sem, "achados": [str(x) for x in bruto.get("achados") or []][-MAX_ACHADOS:],
            "faltam": max(1, GARANTIA + 1 - sem)}


def publico(sheet: dict | None) -> dict:
    """O que a ficha mostra: quantas conclusões elegíveis faltam, no máximo, para a garantia (e o texto pronto)."""
    atual = estado(sheet)
    texto = ("Achado épico garantido na próxima conclusão de rank B ou acima." if atual["faltam"] <= 1
             else f"Achado épico garantido em até {atual['faltam']} conclusões de rank B ou acima.")
    return {"faltam": atual["faltam"], "garantia": GARANTIA, "achados": len(atual["achados"]), "texto": texto}


def texto_da_chance(pct: float, rank: str | None, *, ultimo: bool = False) -> str:
    """O texto do cartão: "chance de achado épico 1,5% (1 em 6 vira lendário)". No rank A, o lendário só aparece no
    fim de saga ou campanha."""
    n = UM_EM_LENDARIO.get(str(rank or "")) if pode_ser_lendario(rank, ultimo) else None
    return f"chance de achado épico {por_cento(pct)}" + (f" (1 em {n} vira lendário)" if n else "")


def pode_ser_lendario(rank: str | None, ultimo: bool) -> bool:
    """Lendário só no fim de saga ou campanha de rank A, ou em qualquer achado de rank S (Fase 1e)."""
    r = str(rank or "")
    return r in UM_EM_LENDARIO and (ultimo or r not in LENDARIO_SO_NO_FIM)


def raridade(pid: str) -> str:
    """"epico" ou "lendario" (para a simulação e a tela)."""
    return "lendario" if pid in lendarios() else "epico"


def por_cento(pct: float) -> str:
    """2.0 -> "2%", 1.5 -> "1,5%", 0.125 -> "0,13%"."""
    return f"{round(pct, 2):g}".replace(".", ",") + "%"


def _escolher(semente: str, achados: list[str], ja_tem: set[str], todos: dict[str, dict]) -> str | None:
    fora = set(ja_tem) | {pid for pid in achados if not todos.get(pid, {}).get("empilhavel")}
    opcoes = sorted(pid for pid in todos if pid not in fora)
    if not opcoes:
        return None
    return opcoes[roll_die(roller(semente + "|item"), len(opcoes)) - 1]


def _lendario(semente: str, rank: str | None, ultimo: bool) -> bool:
    n = UM_EM_LENDARIO.get(str(rank or ""))
    return pode_ser_lendario(rank, ultimo) and roll_die(roller(semente + "|lendario"), int(n or 1)) == 1


def _peca_do_achado(semente: str, achados: list[str], ja_tem: set[str], rank: str | None,
                    ultimo: bool = False) -> tuple[str | None, dict]:
    """(id, catálogo de onde veio): lendário no fim de rank A ou no rank S quando o sorteio manda e ainda há um a
    dar; senão épico."""
    if _lendario(semente, rank, ultimo):
        pid = _escolher(semente, achados, ja_tem, lendarios())
        if pid:
            return pid, lendarios()
    return _escolher(semente, achados, ja_tem, epicos()), epicos()


def sortear(sheet: dict, semente: str, pct: float, ja_tem: set[str] | None = None,
            rank: str | None = None, *, ultimo: bool = False, nivel: int | None = None) -> tuple[dict, dict | None]:
    """Sorteia o achado de uma conclusão. Devolve (ficha atualizada, achado ou None).
    Achado: {"id", "nome", "linha"} para um item, ou {"runas", "linha"} para quem já tem todos.
    ultimo: fim de saga ou campanha (na primeira conclusão), que abre o lendário no rank A. nivel: só documenta."""
    del nivel  # o freio de nível já veio em pct (chance); fica na assinatura para a simulação e os chamadores
    if pct <= 0:
        return sheet, None
    atual = estado(sheet)
    garantido = atual["semAchar"] >= GARANTIA
    caiu = garantido or roll_die(roller(semente + "|chance"), 1000) <= int(round(pct * 10))
    if not caiu:
        return {**sheet, CAMPO: {"semAchar": atual["semAchar"] + 1, "achados": atual["achados"]}}, None
    pid, catalogo = _peca_do_achado(semente, atual["achados"], set(ja_tem or ()), rank, ultimo)
    if pid is None:
        linha = f"Achado épico: nada que você ainda não tenha. A Guilda paga {RUNAS_SEM_EPICO} Runas pelo achado."
        return {**sheet, CAMPO: {"semAchar": 0, "achados": atual["achados"]}}, {"runas": RUNAS_SEM_EPICO, "linha": linha}
    nome = catalogo[pid]["nome"]
    sorte = " (a sorte virou depois de muito tempo)" if garantido else ""
    tipo = "lendário" if catalogo[pid]["raridade"] == "lendario" else "épico"
    achado = {"id": pid, "nome": nome, "linha": f"Achado {tipo}{sorte}: {nome}."}
    return {**sheet, CAMPO: {"semAchar": 0, "achados": [*atual["achados"], pid][-MAX_ACHADOS:]}}, achado


def ids_que_tem(world: dict | None) -> set[str]:
    """Ids dos itens na mochila da missão e equipados."""
    from app.items import descrever

    world = world or {}
    ids = {descrever(nome)["id"] for nome in world.get("inventario") or []}
    ids |= {str(v.get("id")) for v in (world.get("equipados") or {}).values() if isinstance(v, dict) and v.get("id")}
    return {i for i in ids if i}


_ORDEM_CATEGORIA = ("arma", "armadura", "escudo", "acessorio", "consumivel", "livro")


def _ordem(item: dict) -> tuple:
    cat = item.get("categoria")
    return (_ORDEM_CATEGORIA.index(cat) if cat in _ORDEM_CATEGORIA else len(_ORDEM_CATEGORIA), item["id"])


def livro(sheet: dict | None) -> dict:
    """Livro dos Achados: todos os épicos e lendários que podem cair, com a ficha completa e se o herói já achou.

    Tudo fica à vista (decisão do Erick): o que ainda não caiu vai em cinza na tela. Só lê a ficha.
    """
    from app.items import detalhar

    atual = estado(sheet)
    achados = set(atual["achados"])
    grupos = []
    for gid, nome, todos in (("epico", "Épicos", epicos()), ("lendario", "Lendários", lendarios())):
        itens = [{**detalhar(item["nome"]), "achado": pid in achados} for pid, item in sorted(todos.items(), key=lambda kv: _ordem(kv[1]))]
        grupos.append({"id": gid, "nome": nome, "itens": itens, "achados": sum(1 for i in itens if i["achado"])})
    chances = [
        {"rotulo": "Rotina", "valor": por_cento(CHANCE["rotina"])},
        {"rotulo": "Contrato", "valor": por_cento(CHANCE["missao"])},
        {"rotulo": "Ato de saga", "valor": por_cento(CHANCE["saga"])},
        {"rotulo": "Ato de campanha em grupo", "valor": por_cento(CHANCE["grupo"]) + " para cada herói"},
        {"rotulo": "Último ato de saga ou fim de campanha (só na primeira vez)", "valor": por_cento(CHANCE_FIM)},
    ]
    return {
        "total": sum(len(g["itens"]) for g in grupos),
        "achados": sum(g["achados"] for g in grupos),
        "grupos": grupos,
        "chances": chances,
        "regras": [
            "Só conta conclusão de rank B ou acima. No rank A e S, a chance vale "
            + f"{FATOR_RANK_ALTO:g}".replace(".", ",") + " vez.",
            "Repetir o mesmo roteiro dá metade da chance e, da terceira vez em diante, 10%. Herói acima do nível do "
            "rank tem um quarto da chance.",
            f"Depois de {GARANTIA} conclusões sem achado, a próxima garante um.",
            ("Lendário só no fim de saga ou campanha de rank A (1 em {A} achados) ou em qualquer achado de rank S "
             "(1 em {S}). Os outros achados de rank A são épicos.").format(**UM_EM_LENDARIO),
            "O item é um que o herói ainda não achou nem tem; poções podem repetir.",
        ],
        "garantia": publico(sheet)["texto"],
    }
