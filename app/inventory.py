"""Mochila e baú (E2).

Fonte única de verdade: a ficha guarda `inventario` (mochila) e `bau` (baú da casa) como
listas de unidades (um nome por unidade). Empilhar é só apresentação: itens empilháveis
aparecem agrupados com quantidade; os demais, um por linha. O baú nunca vai para a missão.
"""

from __future__ import annotations

from app.engine.world import consumable_effect
from app.frases import frase
from app.items import GRUPOS, como_epico_de_historia, descrever, detalhar, item_por_id, marcar_requisitos

# Capacidade ainda não balanceada: None = sem limite. O código já respeita um número se definido.
MOCHILA_CAPACIDADE: int | None = None
BAU_CAPACIDADE: int | None = None
MAX_CHAVES = 30


def motivo_insubstituivel(nome: object) -> str:
    """Itens da história (categoria "especial": pertence pessoal, chaves e achados de missão) não
    têm outra cópia à venda. Descartar some com eles para sempre, então a mochila não deixa."""
    if descrever(nome)["categoria"] == "especial":
        return "Item da sua história: não está à venda em lugar nenhum e pode ser importante numa missão. Por isso não dá para descartá-lo."
    return ""


def chave_item(nome: object) -> str:
    info = descrever(nome)
    return info["id"] or "nome:" + " ".join(str(nome).casefold().split())


def agrupar(nomes: list, para_equipar: list | None = None, classe: tuple[str, dict | None] = ("", None),
            historia_epica: set[str] | None = None) -> list[dict]:
    """Linhas para a tela: empilháveis somados; não empilháveis um por linha.

    `classe` (id da classe, atributos) marca em cada requisito se a ficha atende ("requisitosMarcados").
    `historia_epica` (app.items.historia_epica da ficha): lendários da Cicatriz ganhos já como épicos (Fase 1e).
    """
    linhas: list[dict] = []
    por_chave: dict[str, dict] = {}
    opcoes = {chave_item(item["nome"]): item for item in (para_equipar or [])}
    for nome in nomes or []:
        info = descrever(nome)
        chave = chave_item(nome)
        definicao = item_por_id(info["id"]) if info["id"] else None
        empilhavel = bool(definicao and definicao.get("empilhavel"))
        if empilhavel and chave in por_chave:
            por_chave[chave]["quantidade"] += 1
            continue
        linha = {
            **como_epico_de_historia(detalhar(nome), historia_epica),
            "requisitosMarcados": marcar_requisitos(nome, *classe),
            "chave": chave,
            "quantidade": 1,
            "empilhavel": empilhavel,
            "usavel": info["categoria"] == "consumivel",
            # Consumível que cura (Poção de Cura e afins): a mochila da cidade também oferece "Usar".
            "cura": bool(definicao and (definicao.get("mecanica") or {}).get("cura")),
            "equipar": opcoes.get(chave),
            # 2f: a tela desabilita "Descartar" e mostra o motivo (o servidor recusa do mesmo jeito).
            "motivoNaoDescarta": motivo_insubstituivel(nome),
        }
        leitura = _leitura(definicao)
        if leitura:
            linha["leitura"] = leitura
        linhas.append(linha)
        if empilhavel:
            por_chave[chave] = linha
    return linhas


def _leitura(definicao: dict | None) -> dict | None:
    """Pergaminho de uso único: o que a tela precisa para o botão "Ler" (o texto da ação e se pede alvo)."""
    from app.techniques import TECNICAS

    tid = ((definicao or {}).get("mecanica") or {}).get("conjura")
    if not tid:
        return None
    return {"tecnica": TECNICAS[tid]["nome"], "contraAlvo": TECNICAS[tid]["modo"] in {"ataque", "area", "condicao"}}


def painel(world: dict, equipamento: dict, classe: tuple[str, dict | None] = ("", None),
           historia_epica: set[str] | None = None) -> dict:
    """Pacote único do inventário para a tela (cidade e missão usam o mesmo).

    `equipamento` é o resultado de equipment_details para o mesmo mundo. Cada item aparece num
    lugar só: o que está vestido fica nos espaços; o que está na mochila, na grade.
    """
    from app.engine.equipment import SLOT_NAMES

    vestidos = {entrada["slot"]: entrada for entrada in equipamento.get("equipados") or []}
    espacos = [
        {"slot": slot, "nome": nome,
         "item": _com_dano_no_golpe(como_epico_de_historia(detalhar(vestidos[slot]["nome"]), historia_epica),
                                    vestidos[slot]) if slot in vestidos else None}
        for slot, nome in SLOT_NAMES.items()
    ]
    mochila = agrupar(list(world.get("inventario") or []), equipamento.get("paraEquipar"), classe, historia_epica)
    # Selo "Novo": o que entrou na mochila (recompensa ou fim de missão) até a pessoa abrir a aba.
    novos = {chave_item(nome) for nome in (world.get("novos") or [])}
    for linha in mochila:
        if linha["chave"] in novos:
            linha["novo"] = True
    presentes = {linha["grupo"] for linha in mochila}
    return {
        "espacos": espacos,
        "mochila": mochila,
        "grupos": [{"id": gid, "nome": nome} for gid, nome in GRUPOS if gid in presentes],
        "conjuntos": equipamento.get("conjuntos") or [],
        "capacidade": capacidade_mochila(MOCHILA_CAPACIDADE, world),
    }


def _com_dano_no_golpe(linha: dict, vestido: dict) -> dict:
    """Cartão 443: a arma vestida mostra o dano que o golpe soma de verdade (a conta do motor, com atributo, marcos,
    itens e evolução), no lugar dos dados crus do catálogo. Sem a conta (painel sem ficha), fica o catálogo."""
    dano = vestido.get("danoNoGolpe")
    if not dano:
        return linha
    valor = dano["texto"] + (f" ({dano['detalhe']})" if dano.get("detalhe") else "")
    atributos = [{**a, "valor": valor} if a.get("rotulo") == "Dano" else a for a in linha.get("atributos") or []]
    return {**linha, "atributos": atributos, "danoNoGolpe": dano}


def capacidade_mochila(base: int | None, world: dict | None) -> int | None:
    """Itens com espaco_mochila (Etapa 0) aumentam a capacidade; sem limite continua sem limite."""
    from app.engine.effects import capacidade_mochila as _com_itens

    return _com_itens(base, world)


def _tirar(lista: list, chave: str, quantidade: int) -> list[str]:
    tirados = []
    for _ in range(quantidade):
        indice = next((i for i, nome in enumerate(lista) if chave_item(nome) == chave), None)
        if indice is None:
            break
        tirados.append(lista.pop(indice))
    return tirados


def _cabe(lista: list, capacidade: int | None, quantidade: int) -> bool:
    return capacidade is None or len(lista) + quantidade <= capacidade


def _repetida(satchel: dict, chave: str) -> bool:
    return bool(chave) and chave in (satchel.get("chavesRecentes") or [])


def _lembrar(satchel: dict, chave: str) -> None:
    if chave:
        satchel["chavesRecentes"] = ((satchel.get("chavesRecentes") or []) + [chave])[-MAX_CHAVES:]


def mover_bau(satchel: dict, acao: str, item: str, quantidade: int = 1, chave: str = "") -> dict:
    """Guardar (mochila → baú) ou retirar (baú → mochila). Exige casa. Nada some nem duplica."""
    if _repetida(satchel, chave):
        return {"ok": True, "repetida": True, "linhas": ["Pedido repetido ignorado."]}
    if not satchel.get("casa"):
        return {"ok": False, "linhas": ["O baú fica na casa: compre a Casa na loja para usá-lo."]}
    quantidade = max(1, min(99, int(quantidade or 1)))
    mochila = list(satchel.get("inventario") or [])
    bau = list(satchel.get("bau") or [])
    alvo = chave_item(item)
    if acao == "guardar":
        origem, destino, capacidade, onde = mochila, bau, BAU_CAPACIDADE, "baú"
    elif acao == "retirar":
        origem, destino, capacidade, onde = bau, mochila, capacidade_mochila(MOCHILA_CAPACIDADE, satchel), "mochila"
    else:
        return {"ok": False, "linhas": ["Ação do baú inválida."]}
    disponivel = sum(1 for nome in origem if chave_item(nome) == alvo)
    if disponivel < quantidade:
        return {"ok": False, "linhas": ["Não há essa quantidade para mover."]}
    if not _cabe(destino, capacidade, quantidade):
        return {"ok": False, "linhas": [f"Não cabe mais nada na {onde}."]}
    movidos = _tirar(origem, alvo, quantidade)
    destino.extend(movidos)
    satchel["inventario"], satchel["bau"] = mochila, bau
    _lembrar(satchel, chave)
    return {"ok": True, "linhas": [frase(acao, movidos[0], quantidade=len(movidos))]}


def descartar(bolsa: dict, item: str, quantidade: int = 1, chave: str = "") -> dict:
    """Descarta da mochila (cidade ou missão). Item equipado precisa ser desequipado antes."""
    if _repetida(bolsa, chave):
        return {"ok": True, "repetida": True, "linhas": ["Pedido repetido ignorado."]}
    quantidade = max(1, min(99, int(quantidade or 1)))
    mochila = list(bolsa.get("inventario") or [])
    alvo = chave_item(item)
    if sum(1 for nome in mochila if chave_item(nome) == alvo) < quantidade:
        return {"ok": False, "linhas": ["Esse item não está na mochila (se estiver equipado, desequipe antes)."]}
    motivo = motivo_insubstituivel(item)
    if motivo:
        return {"ok": False, "linhas": [motivo]}
    tirados = _tirar(mochila, alvo, quantidade)
    bolsa["inventario"] = mochila
    _lembrar(bolsa, chave)
    return {"ok": True, "linhas": [frase("descartar", tirados[0], quantidade=len(tirados))]}


def usar_na_cidade(satchel: dict, item: str, vida: int, vida_max: int, seed: str, chave: str = "") -> dict:
    """Usa um consumível de cura fora da missão, pela mesma regra da missão (com a vida cheia, avisa
    e não gasta). Fora da missão o herói está com a vida da ficha (vida e vidaMax)."""
    info = descrever(item)
    definicao = item_por_id(info["id"]) if info["id"] else None
    if not definicao or not (definicao.get("mecanica") or {}).get("cura"):
        return {"ok": False, "linhas": ["Fora da missão, só dá para usar itens de cura."]}
    mundo = {"inventario": list(satchel.get("inventario") or []), "vida": int(vida), "vidaMax": int(vida_max),
             "chavesRecentes": list(satchel.get("chavesRecentes") or [])}
    resultado = usar(mundo, item, seed, chave)
    if resultado.get("ok") and not resultado.get("repetida"):
        satchel["inventario"] = mundo["inventario"]
        satchel["chavesRecentes"] = mundo.get("chavesRecentes") or []
    resultado["vida"] = mundo["vida"]
    return resultado


_JEITO_DO_FRASCO = {
    "lamina": "Isso se usa na luta: escreva, por exemplo, \"passo o veneno na arma\".",
    "arremesso": "Isso se usa na luta: escreva, por exemplo, \"jogo o frasco no inimigo\".",
    "copo": "Isso vai no copo de alguém, fora da luta: escreva, por exemplo, \"ponho o veneno no copo do guarda\".",
}

CAIDO_SEM_ITENS = ("Você está caído e não consegue beber a poção sozinho. Siga com os testes contra a morte: "
                   "com 3 sucessos fica estável e, sem luta, se levanta com 1 PV. Aí a poção funciona.")


def _cura_que_nao_pega(world: dict, mecanica: dict) -> str:
    """Cartão 335: poção que só cura, em quem não recebe cura (Amaldiçoado), não é gasta. Devolve o motivo, ou ""."""
    from app.engine import condicoes as cond

    bloqueio = cond.cura_bloqueada(world)
    so_cura = mecanica.get("cura") and not any(mecanica.get(c) for c in (
        "colateral", "efeitos", "condicao", "tiraCondicoes", "vidaTemp", "curaTotal"))
    if not bloqueio or not so_cura:
        return ""
    return f"A cura não pega: você está {cond.nome(bloqueio).lower()}. A poção fica na mochila."


def usar(world: dict, item: str, seed: str, chave: str = "") -> dict:
    """Usa um consumível da mochila durante a missão: efeito do motor e uma unidade a menos."""
    if _repetida(world, chave):
        return {"ok": True, "repetida": True, "linhas": ["Pedido repetido ignorado."]}
    if world.get("derrota") or world.get("morto"):
        return {"ok": False, "linhas": ["Personagem derrotado não pode usar itens nesta missão."]}
    if int(world.get("vida") or 0) <= 0:
        # SRD 5.2: inconsciente não age; a poção não se bebe sozinho (decisão da Sasa, rodada 4).
        return {"ok": False, "linhas": [CAIDO_SEM_ITENS]}
    info = descrever(item)
    definicao = item_por_id(info["id"]) if info["id"] else None
    if (definicao or {}).get("mecanica", {}).get("conjura"):
        # A leitura é a ação da rodada e pode pedir alvo: quem resolve é o turno (app/engine/pergaminhos.py).
        return {"ok": False, "linhas": [f"Pergaminho se lê na sua ação: escreva, por exemplo, \"leio o {definicao['nome']}\"."]}
    if not definicao or definicao["categoria"] != "consumivel":
        return {"ok": False, "linhas": ["Esse item não é consumível."]}
    mochila = list(world.get("inventario") or [])
    alvo = chave_item(item)
    if not any(chave_item(nome) == alvo for nome in mochila):
        return {"ok": False, "linhas": ["Esse item não está na mochila."]}
    mecanica = definicao.get("mecanica") or {}
    if mecanica.get("arremesso") or mecanica.get("lamina") or mecanica.get("copo"):
        # Frasco e veneno (Etapa 2, Partes B e C) vão no inimigo, na arma ou no copo: a ação é que diz onde.
        return {"ok": False, "linhas": [_JEITO_DO_FRASCO[next(m for m in _JEITO_DO_FRASCO if mecanica.get(m))]]}
    cura = tuple(mecanica["cura"]) if mecanica.get("cura") else None
    if cura and mecanica.get("colateral") not in {"limpa"} and int(world.get("vida") or 0) >= int(world.get("vidaMax") or 0):
        return {"ok": False, "linhas": ["A vida já está cheia: a poção ficaria desperdiçada."]}
    if mecanica.get("colateral") == "furia" and world.get("elixir"):
        return {"ok": False, "linhas": ["Já há um elixir ativo."]}
    bloqueio = _cura_que_nao_pega(world, mecanica)
    if bloqueio:
        return {"ok": False, "linhas": [bloqueio]}
    linhas = consumable_effect(world, cura, mecanica.get("colateral") or "", seed)
    if mecanica.get("efeitos"):
        from app.engine.effects import aplicar_temporarios

        # Poções de efeito (SRD 5.2.1, Etapa 1): valem até o fim da missão.
        linhas.extend(aplicar_temporarios(world, definicao["nome"], list(mecanica["efeitos"])))
    from app.engine.itens_uso import na_pocao

    linhas.extend(na_pocao(world, mecanica))
    _tirar(mochila, alvo, 1)
    world["inventario"] = mochila
    _lembrar(world, chave)
    return {"ok": True, "linhas": [frase("usar", definicao["nome"])] + linhas}
