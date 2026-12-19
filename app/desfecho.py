"""Fim de missão sem palavra mágica (feedback do Gustavo #3).

Quando os marcos "narrativo" e "inimigo" estão cumpridos e só falta o "final", a missão entra no
DESFECHO: o narrador apresenta as saídas, a tela mostra chips com elas e o motor aceita qualquer
verbo de decisão, sem exigir a palavra do rótulo. Depois de 2 turnos sem decisão o narrador pergunta
direto; a partir do 3º, a tela oferece "Encerrar a missão agora" (fecha sem IA e sem XP extra).

Também: a recusa de encerramento antecipado vira recado ("faltam X") e um marco narrativo citado
pelo jogador numa ação classificada "sem teste" ganha o teste da perícia sugerida pelo marco.

FIM LIBERADO (rede geral, relatos do Wendel em várias missões): um marco do meio que trava (NPC com segredo que
não se revela, inimigo que a história contornou, pista que o narrador esqueceu de marcar) deixava a missão sem
saída: o desfecho nunca abria e o jogador não via como encerrar. Agora, quando a história mostra que chegou ao
fim e o motor segue recusando, o fim fica liberado: os marcos do meio que faltam passam a contar como
contornados pela história, os chips da decisão final aparecem e a decisão fecha a missão. Vale para qualquer
missão, sem caso a caso. O CHEFE NUNCA É PULADO (pedido do Erick, 15/12, depois do cerco de Pedralva do Wendel):
só os passos narrativos ficam contornados. Com o chefe ainda de pé, o fim liberado chama o chefe para a cena, cara
a cara, e o desfecho só abre depois que ele for vencido (morto, rendido ou convencido com 20 natural,
app/engine/chefe.py). Os sinais (um basta), sempre fora de combate:
- o narrador tentou encerrar e o motor recusou RECUSAS_PARA_LIBERAR vezes;
- o jogador tentou tomar a decisão final DECISOES_PARA_LIBERAR vezes antes da hora;
- o jogador já tomou uma decisão sem volta (decisaoAntecipada) e nada mais avançou por TURNOS_COM_DECISAO turnos;
- nenhum marco avançou por TURNOS_PARADO_PARA_LIBERAR turnos seguidos.
Em viagem de navio, antes de chegar, nada disso conta: os dias são do motor e "Seguir viagem" sempre avança.
"""

from __future__ import annotations

import re
import unicodedata

# Turnos em desfecho sem decisão: no 2º o narrador pergunta direto; a partir do 3º, o botão aparece.
TURNOS_PERGUNTA_DIRETA = 2
TURNOS_BOTAO_ENCERRAR = 3
TEXTO_ENCERRAR = "Dou por encerrada a missão e sigo com a decisão que já tomei."

# Fim liberado (ver o topo): quantas vezes cada sinal precisa aparecer.
RECUSAS_PARA_LIBERAR = 2
DECISOES_PARA_LIBERAR = 2
TURNOS_COM_DECISAO = 2
TURNOS_PARADO_PARA_LIBERAR = 8
# Valor gravado no marco do meio que a história contornou. Desde 15/12 só passos narrativos; missões salvas antes
# podem ter o chefe assim (não conta como chefe vencido, app/guilda.py).
CONTORNADO = "contornado pela história"

# Saídas declaradas por rótulo do marco final (os roteiros que se repetem: contratos de rotina).
OPCOES_POR_ROTULO: dict[str, tuple[str, ...]] = {
    "Destino da carga decidido": ("Entregar a carga a quem contratou", "Devolver a carga ao dono",
                                  "Ficar com a carga", "Destruir a carga"),
    "Destino do ninho decidido": ("Destruir o ninho", "Deixar o ninho em paz e ir embora",
                                  "Levar um ovo de prova à Guilda"),
    "Destino do recado decidido": ("Entregar o recado lacrado", "Ler o recado antes de entregar",
                                   "Queimar o recado"),
    "Destino do relicário decidido": ("Devolver o relicário a quem pediu", "Guardar o relicário comigo",
                                      "Entregar o relicário à Guilda"),
}

# Verbos fortes de decisão: no desfecho, decidem sem a palavra do rótulo.
_DECISAO_FORTE = (
    r"\b(decid\w*|escolh\w*|entreg\w*|devolv\w*|destru\w*|queim\w*|aceit\w*|recus\w*|libert\w*|solt[oa]r?|"
    r"lacr\w*|espalh\w*|sepult\w*|vend\w*|rasg\w*|enterr\w*|afund\w*|encerr\w*|termin\w*|perdo\w*|poup\w*|prometo|confio|"
    r"fico com|deixo (?:\w+ ){0,3}(?:com|em paz|partir|ir|ficar|escolher)|fecho o caso|conto a|conto ao|conto tudo|"
    r"defend\w*|proteg\w*|fujo com|fugimos|fugir com|levo (?:\w+ ){0,3}(?:de volta|comigo|embora))\b"
    r"|\b(comi|comer|comemos|devor\w*|engul\w*|engol\w*|mord[oi])\b|\bcomo (?:o|a|os|as|um|uma|dois|duas|todos|todas)\b"
    r"|\blev\w*\b.{0,40}\bde volta\b"
)
# Ataque claro não é decisão, mesmo no desfecho ("ataco o contrabandista e termino com isso").
_ATAQUE = (
    r"\b(ataco|atacar|golpeio|golpear|esfaqueio|apunhalo|disparo|atiro|soco|chuto|mato|matar|luto|lutar)\b"
)

# Perícia sugerida por marco narrativo (pelo particípio do rótulo), quando o roteiro não declara.
_PERICIA_POR_PALAVRA = (
    (r"(descobert|identificad|examinad|investigad|esclarecid|entendid|revelad|mapead)", "investigacao"),
    (r"(encontrad|achad|vist[oa]s?$)", "percepcao"),
    (r"(seguid|rastread|percorrid)", "sobrevivencia"),
    (r"(alcancad|atravessad|cruzad)", "atletismo"),
    (r"(convencid|persuadid|ouvid|conquistad)", "persuasao"),
)
# A ação precisa tentar o marco pelo caminho da perícia ("examino o lacre", "sigo o rastro"), não só citar
# o objeto ("subo a escada do farol" não é tentar descobrir a causa do farol).
_VERBOS_DA_PERICIA = {
    "investigacao": r"\b(investig|examin|analis|estud|vasculh|revist|procur|busc|interrog|descobr|decifr|compar|confer|inspecion)",
    # Bug 1 (playtest de 15/12, noite): "pego o diário na cabine" é ir atrás do que se procura. Sem estes verbos,
    # a ação caía sem teste, o marco "encontrado" nunca fechava e a campanha repetia a entrega sem fim.
    "percepcao": r"\b(procur|busc|olh|observ|vasculh|escut|espi|rastei|examin|peg[oa]|pegamos|apanh|recolh|resgat|"
                 r"tir[oa]|tiramos|abr[oe]|abrimos|ach[oa]|achamos|encontr)",
    "sobrevivencia": r"\b(sig[ao]|sigo|segu|rastr|trilh|farej)",
    "atletismo": r"\b(escal|atravess|nad|pul|salt|corr|trep|alcan)",
    "persuasao": r"\b(convenc|persuad|pergunt|convers|interrog|pec[oa]|pe[cç]o|negoci)",
}
_GENERICAS = {"destino", "decidido", "decidida", "decidir", "escolhido", "escolhida", "quem", "missao"}


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _roteiro(world: dict):
    from app.missions import mission_by_id

    return mission_by_id(str(world.get("roteiroId") or ""))


def extras_do_marco(world: dict, chave: str) -> dict:
    """opcoes, como e pericia declarados no roteiro (MissionScript.marcos_extras) para um marco."""
    roteiro = _roteiro(world)
    for key, extra in getattr(roteiro, "marcos_extras", ()) or ():
        if key == chave and isinstance(extra, dict):
            return extra
    return {}


def _marcos(world: dict) -> list[dict]:
    from app.story import mission_markers

    return mission_markers(world)


def marco_final_pendente(world: dict) -> dict | None:
    progresso = world.get("progressoConclusao") or {}
    return next((m for m in _marcos(world) if m.get("tipo") == "final" and not progresso.get(m["id"])), None)


def em_desfecho(world: dict | None) -> bool:
    """Só falta a decisão final: marcos narrativo e inimigo cumpridos, missão ainda aberta."""
    from app.story import markers_satisfied

    if not isinstance(world, dict) or not world.get("roteiroId") or isinstance(world.get("prova"), dict):
        return False
    if world.get("derrota") or world.get("morto"):
        return False
    if str(world.get("objetivoStatus") or "ativa") not in {"ativa", "desviada", ""}:
        return False
    if marco_final_pendente(world) is None:
        return False
    if markers_satisfied(world, kinds=("narrativo", "inimigo")):
        return True
    return fim_liberado(world) and markers_satisfied(world, kinds=("inimigo",))


def _em_combate(world: dict) -> bool:
    from app.engine.acao_comum import _in_combat

    return _in_combat(world)


def fim_liberado(world: dict | None) -> bool:
    """O fim foi liberado (ver o topo) e não há luta em curso: a decisão final já pode fechar a missão."""
    return isinstance(world, dict) and bool(world.get("fimLiberado")) and not _em_combate(world)


def contornaveis(world: dict, progresso: dict | None = None) -> list[dict]:
    """Os passos narrativos do meio que ainda faltam: com o fim liberado, a história os contornou. O chefe, nunca."""
    progresso = progresso if progresso is not None else (world.get("progressoConclusao") or {})
    return [m for m in _marcos(world) if m.get("tipo") == "narrativo" and not progresso.get(m["id"])]


def estado_dos_marcos(world: dict | None) -> dict[str, str]:
    """O estado de cada marco para a tela, na ordem do roteiro (Fase 1d, bug da saga que saltava o objetivo):
    "feito" (cumprido no jogo), "pulado" (contornado pela história, ver FIM LIBERADO no topo), "atual" (o primeiro
    que falta: o objetivo de agora) ou "pendente". Só exibição: quem marca é o motor."""
    if not isinstance(world, dict):
        return {}
    progresso = world.get("progressoConclusao") or {}
    estados: dict[str, str] = {}
    achou_atual = False
    for marco in _marcos(world):
        valor = progresso.get(marco["id"])
        if valor == CONTORNADO:
            estados[marco["id"]] = "pulado"
        elif valor:
            estados[marco["id"]] = "feito"
        elif not achou_atual:
            estados[marco["id"]] = "atual"
            achou_atual = True
        else:
            estados[marco["id"]] = "pendente"
    return estados


def pular_impossiveis(world: dict) -> list[str]:
    """Registra como pulados, no turno em que o fim é liberado, os marcos que ficaram impossíveis (o NPC que
    guardava a verdade caiu, o objeto do marco foi destruído). É o evento que os pulou: a tela mostra "pulado"
    na hora, em vez de seguir com "0/3" até a decisão final contornar tudo de uma vez. Devolve os ids."""
    impossiveis = marcos_impossiveis(world)
    if not impossiveis:
        return []
    progresso = dict(world.get("progressoConclusao") or {})
    for marco in impossiveis:
        progresso[marco["id"]] = CONTORNADO
    world["progressoConclusao"] = progresso
    return [m["id"] for m in impossiveis]


def pulados_e_contornaveis(world: dict) -> list[dict]:
    """Com o fim liberado: os passos narrativos já pulados (marcados no evento) e os que ainda faltam, que a
    decisão final contorna. É a lista que a tela e o narrador recebem como "contornados pela história"."""
    progresso = world.get("progressoConclusao") or {}
    return [m for m in _marcos(world) if m.get("tipo") == "narrativo"
            and (progresso.get(m["id"]) == CONTORNADO or not progresso.get(m["id"]))]


def meio_pendente(world: dict) -> list[dict]:
    """Os marcos do meio (narrativo e inimigo) que ainda faltam: o que pode travar o fim."""
    progresso = world.get("progressoConclusao") or {}
    return [m for m in _marcos(world) if m.get("tipo") in {"narrativo", "inimigo"} and not progresso.get(m["id"])]


def chefe_pendente(world: dict) -> dict | None:
    """O chefe que ainda não foi vencido (marco de inimigo pendente) e segue de pé."""
    if not any(m.get("tipo") == "inimigo" for m in meio_pendente(world)):
        return None
    chefe = next((e for e in world.get("inimigos") or [] if isinstance(e, dict) and e.get("final")), None)
    if not chefe or int(chefe.get("vida") or 0) <= 0 or chefe.get("superado"):
        return None
    return chefe  # mesmo o que recuou depois da fuga do herói: ele volta para o confronto


def _objeto_do_rotulo(rotulo: str) -> str:
    """"Destino do livro de contas decidido" -> "o livro de contas"; "Destino de Ilka decidido" -> "Ilka"."""
    texto = re.sub(r"\s*,?\s*decidid[oa]\s*$", "", str(rotulo or "").strip(), flags=re.I)
    m = re.match(r"^(?:destino(?: final)?)\s+(do|da|dos|das|de)\s+(.+)$", texto, flags=re.I)
    if not m:
        return ""
    contr, resto = m.group(1).lower(), m.group(2).strip().rstrip(",")
    artigo = {"do": "o", "da": "a", "dos": "os", "das": "as", "de": ""}[contr]
    return (artigo + " " + resto).strip()


_PESSOAS = re.compile(r"\b(aprendiz|herdeir[oa]|examinadora|grevista|porta-estandarte|bando|marechal|familia|traidor|"
                      r"prisioneiros|hospedes|ninhada|frutos)\b")


# A primeira palavra de cada saída é um verbo no infinitivo ("defender", "entregá-lo", "deixá-la"); um pedaço
# que não começa assim continua a saída anterior ("entregar o pêndulo ao Cobrador, que oferece pagar bem").
_INFINITIVO = re.compile(r"^(?:[a-z]+(?:ar|er|ir|or)(?:-(?:o|a|os|as|lo|la|los|las))?|[a-z]+[aei]-(?:lo|la|los|las))$")


def opcoes_do_roteiro(world: dict) -> list[str]:
    """As saídas que o próprio roteiro escreve no passo da decisão ("O protagonista decide o destino da acusação
    contra Lúcio: defendê-lo diante da Casa, entregá-lo para ser julgado, ou fugir com ele atrás da Brasa").
    Assim os chips falam da história, não de "entregar a acusação a quem me contratou"."""
    roteiro = _roteiro(world)
    for beat in reversed(tuple(getattr(roteiro, "beats", ()) or ())):
        m = re.search(r"\b(?:decid\w*|escolh\w*|destino|desfecho)\b[^:]*:\s*([^:]*?\bou\b[^.:]*)", str(beat).strip())
        if not m:
            continue
        partes = [p.strip() for p in re.split(r"[,;]\s*(?:ou\s+)?|\s+ou\s+", m.group(1).strip()) if p.strip()]
        saidas: list[str] = []
        for parte in partes:
            if saidas and not _INFINITIVO.match(_fold(parte.split()[0])):
                saidas[-1] += ", " + parte
            else:
                saidas.append(parte)
        if len(saidas) >= 3:  # menos que isso: o passo cita duas saídas e não fecha a lista
            return [s[:1].upper() + s[1:] for s in saidas[:4]]
    return []


def opcoes(world: dict, marco: dict | None = None) -> list[str]:
    """3 a 4 saídas curtas para o marco final: as do roteiro, as da tabela, as do passo da decisão no roteiro,
    ou derivadas do rótulo."""
    marco = marco or marco_final_pendente(world)
    if not marco:
        return []
    declaradas = extras_do_marco(world, marco["id"]).get("opcoes") or marco.get("opcoes")
    if declaradas:
        return [str(o) for o in declaradas][:4]
    rotulo = str(marco.get("rotulo") or "")
    if rotulo in OPCOES_POR_ROTULO:
        return list(OPCOES_POR_ROTULO[rotulo])
    do_roteiro = opcoes_do_roteiro(world)
    if do_roteiro:
        return do_roteiro
    objeto = _objeto_do_rotulo(rotulo)
    if not objeto:
        return ["Tomar a decisão final e encerrar a missão"]
    pessoa = objeto[:1].isupper() or _PESSOAS.search(_fold(objeto)) is not None
    if pessoa:
        return [f"Entregar {objeto} à Guilda", f"Deixar {objeto} partir", f"Levar {objeto} comigo"]
    return [f"Entregar {objeto} a quem me contratou", f"Guardar {objeto} comigo", f"Destruir {objeto}"]


def texto_da_opcao(opcao: str) -> str:
    """O que o chip envia: "Decido: devolver o livro à Guilda do Sal." (o verbo "decido" sempre decide)."""
    texto = str(opcao or "").strip().rstrip(".")
    return "Decido: " + texto[:1].lower() + texto[1:] + "."


def decisao_no_desfecho(world: dict, texto: str) -> bool:
    """No desfecho, um verbo forte de decisão basta (sem a palavra do rótulo). Pergunta e ataque não decidem."""
    dobrado = _fold(texto).strip()
    if not dobrado or dobrado.endswith("?") or not em_desfecho(world):
        return False
    if re.search(_ATAQUE, dobrado):
        return False
    return re.search(_DECISAO_FORTE, dobrado) is not None


def pode_encerrar_agora(world: dict) -> bool:
    """O botão "Encerrar a missão agora": só no desfecho e depois de 3 turnos nele sem decisão. Quando o fim foi
    liberado porque a história já tinha terminado (o narrador encerrou ou o jogador já decidiu), na hora."""
    if not em_desfecho(world):
        return False
    if str(world.get("fimLiberado") or "") in {"recusas", "decisoes", "decisaoAntecipada"}:
        return True
    return int(world.get("turnosDesfecho") or 0) >= TURNOS_BOTAO_ENCERRAR


def pendentes(world: dict, progresso: dict | None = None) -> list[str]:
    progresso = progresso if progresso is not None else (world.get("progressoConclusao") or {})
    return [str(m.get("rotulo") or m["id"]) for m in _marcos(world) if not progresso.get(m["id"])]


def _motivo_para_liberar(world: dict, antes: dict, updates: dict) -> str:
    """Conta os sinais de fim travado (ver o topo) e devolve o motivo, se algum chegou ao limite."""
    marcos_antes = {k for k, v in (antes.get("progressoConclusao") or {}).items() if v}
    marcos_agora = {k for k, v in (world.get("progressoConclusao") or {}).items() if v}
    parado = 0 if marcos_agora - marcos_antes else int(antes.get("turnosSemMarco") or 0) + 1
    recusas = int(antes.get("recusasEncerramento") or 0) + (1 if updates.get("encerramentoRecusado") else 0)
    decisoes = int(antes.get("decisoesAntesDaHora") or 0) + (1 if updates.get("decisaoAntesDaHora") else 0)
    world["turnosSemMarco"] = parado
    world["recusasEncerramento"] = recusas
    world["decisoesAntesDaHora"] = decisoes
    if not world.get("roteiroId") or isinstance(world.get("prova"), dict) or world.get("fimLiberado"):
        return ""
    if world.get("derrota") or world.get("morto") or str(world.get("objetivoStatus") or "ativa") not in {"ativa", "desviada", ""}:
        return ""
    if marco_final_pendente(world) is None or not meio_pendente(world) or _em_combate(world):
        return ""
    from app.engine import viagem

    navio = viagem.estado(world)
    if navio and not navio.get("chegou"):
        # Em alto-mar quem conta os dias é o motor, e o chip "Seguir viagem" sempre leva adiante: não há trava.
        world["turnosSemMarco"] = 0
        return ""
    sinal = ""
    if recusas >= RECUSAS_PARA_LIBERAR:
        sinal = "recusas"
    elif decisoes >= DECISOES_PARA_LIBERAR:
        sinal = "decisoes"
    elif isinstance(world.get("decisaoAntecipada"), dict) and parado >= TURNOS_COM_DECISAO:
        sinal = "decisaoAntecipada"
    elif parado >= TURNOS_PARADO_PARA_LIBERAR:
        sinal = "parado"
    if not sinal:
        return ""
    # Rede mínima (Erick, 15/12): o sinal só libera o fim se um marco pendente ficou impossível. Antes disso, o
    # jogo aponta o caminho do marco que falta, em vez de dizer "a história já pode terminar" com 0/4.
    if marcos_impossiveis(world):
        return sinal
    world["dicaDoMarco"] = dica_do_marco(world)
    return ""


def marcos_impossiveis(world: dict) -> list[dict]:
    """Marcos narrativos pendentes que não podem mais ser cumpridos: o NPC que guardava a verdade morreu ou
    sumiu sem ser desmascarado, ou o objeto do marco foi destruído."""
    from app.engine.npcs import atores

    def primeiro(nome: object) -> str:
        return (re.findall(r"\w+", _fold(str(nome or ""))) or [""])[0]

    caidos = {primeiro(e.get("nome")) for e in world.get("inimigos") or []
              if isinstance(e, dict) and int(e.get("vida") or 0) <= 0}
    caidos |= {primeiro(n.get("nome")) for n in world.get("npcs") or []
               if isinstance(n, dict) and (n.get("morto") or n.get("fugiu"))}
    caidos.discard("")
    perdidos = {str(o.get("marco")) for o in world.get("objetos") or [] if isinstance(o, dict) and o.get("destruido")}
    impossiveis = []
    for marco in contornaveis(world):
        ator = next((a for a in atores(world) if a.get("marcoAoIdentificar") == marco["id"]), None)
        sem_ator = ator is not None and not ator.get("revelado") and primeiro(ator.get("nomePublico")) in caidos
        if sem_ator or marco["id"] in perdidos:
            impossiveis.append(marco)
    return impossiveis


def dica_do_marco(world: dict) -> str:
    """O caminho concreto do primeiro marco do meio que falta: o que fazer e onde (mapa da missão)."""
    from app.mapas import objetivo_do_marco, pontos_da_missao

    marco = next(iter(meio_pendente(world)), None)
    if not marco:
        return ""
    roteiro = str(world.get("roteiroId") or "")
    tarefa = objetivo_do_marco(roteiro, marco["id"], "")
    if not tarefa or tarefa.startswith("A cumprir"):
        tarefa = str(marco.get("rotulo") or marco["id"])
    onde = next((p["nome"] for p in pontos_da_missao(roteiro) if p["id"] == "obj-" + marco["id"]), "")
    como = extras_do_marco(world, marco["id"]).get("como") or ""
    return ("Falta: " + tarefa[:1].lower() + tarefa[1:] + (f", em {onde}" if onde else "") + "."
            + (f" {como[:1].upper() + como[1:]}." if como else ""))


def atualizar(world: dict, antes: dict, updates: dict | None = None) -> None:
    """Depois do turno: libera o fim travado, liga/desliga o desfecho, conta os turnos nele e guarda o recado
    da recusa."""
    world.pop("dicaDoMarco", None)  # volta abaixo enquanto o sinal de travado seguir de pé
    motivo = _motivo_para_liberar(world, antes, updates or {})
    if motivo:
        world["fimLiberado"] = motivo
        pular_impossiveis(world)
    if em_desfecho(world):
        world["fase"] = "desfecho"
        world["turnosDesfecho"] = int(antes.get("turnosDesfecho") or 0) + 1 if em_desfecho(antes) else 0
    else:
        world.pop("fase", None)
        world.pop("turnosDesfecho", None)
    if (updates or {}).get("encerramentoRecusado") and str(world.get("objetivoStatus") or "") not in {"concluida", "falhou"}:
        world["faltaParaEncerrar"] = pendentes(world)
    else:
        world.pop("faltaParaEncerrar", None)


def linhas_narrador(world: dict) -> list[str]:
    """O que o narrador precisa saber do desfecho e da última recusa, no bloco do mundo."""
    linhas: list[str] = []
    falta = [str(x) for x in world.get("faltaParaEncerrar") or [] if x]
    if falta:
        linhas.append("ENCERRAMENTO RECUSADO no turno anterior: o motor não fechou a missão porque faltam: "
                      + "; ".join(falta) + ". Não trate a missão como encerrada. Se a história já resolveu isso por outro "
                      "caminho, mande o marco em \"marcos\"; senão, conduza a cena até isso a partir de onde o "
                      "protagonista está, sem voltar a cenas antigas.")
    linhas.extend(_linhas_chefe(world))
    if not em_desfecho(world):
        return linhas
    marco = marco_final_pendente(world) or {}
    saidas = opcoes(world, marco)
    contornados = [str(m.get("rotulo") or m["id"]) for m in pulados_e_contornaveis(world)] if fim_liberado(world) else []
    if contornados:
        linhas.append("FIM LIBERADO: a história já chegou ao fim por outro caminho. O motor dá por contornados: "
                      + "; ".join(contornados) + ". Não exija mais esses passos, não volte a cenas antigas e não "
                      "abra investigação nova: conduza direto à decisão final.")
    linhas.append(
        f"DESFECHO: falta só a decisão final «{marco.get('rotulo') or 'decisão final'}». Apresente na cena, em prosa, "
        "as saídas possíveis (" + "; ".join(saidas) + ", ou outra que o jogador propuser) e pergunte o que o "
        "protagonista faz. Não abra cena nova."
    )
    if int(world.get("turnosDesfecho") or 0) >= TURNOS_PERGUNTA_DIRETA:
        linhas.append("DESFECHO PARADO: o jogador ainda não decidiu. Termine esta resposta com uma pergunta direta "
                      "e curta: qual destas saídas o protagonista escolhe?")
    return linhas


def _linhas_chefe(world: dict) -> list[str]:
    """Fim liberado com o chefe de pé: o chefe não se pula, ele aparece agora (app/engine/chefe.py)."""
    if not fim_liberado(world) or str(world.get("objetivoStatus") or "ativa") not in {"ativa", "desviada", ""}:
        return []
    chefe = chefe_pendente(world)
    if chefe is None:
        return []
    nome = str(chefe.get("nome") or "o chefe")
    pulados = [str(m.get("rotulo") or m["id"]) for m in contornaveis(world)]
    contorno = (" O motor dá por contornados: " + "; ".join(pulados) + ".") if pulados else ""
    return ["FIM LIBERADO, MAS O CHEFE NÃO SE PULA: a história chegou ao fim por outro caminho." + contorno
            + f" Falta {nome}: ele aparece agora, cara a cara com o protagonista, no lugar onde a cena está. "
            "Não volte a cenas antigas e não abra investigação nova. O protagonista pode lutar, render ou tentar "
            f"convencer {nome}; convencer só funciona com um 20 natural no dado, e se falhar ele ataca primeiro. "
            "Depois disso vem a decisão final."]


def publico(world: dict | None) -> dict | None:
    """Para a tela: a decisão que falta, os chips e se o botão de encerrar aparece."""
    if not isinstance(world, dict):
        return None
    falta = [str(x) for x in world.get("faltaParaEncerrar") or [] if x]
    if not em_desfecho(world):
        dica = str(world.get("dicaDoMarco") or "")
        if not (falta or dica):
            return None
        return {"ativa": False, "falta": falta, **({"dica": dica} if dica else {})}
    marco = marco_final_pendente(world) or {}
    como = extras_do_marco(world, marco.get("id", "")).get("como") or "escolha uma das saídas abaixo ou escreva a sua"
    contornados = [str(m.get("rotulo") or m["id"]) for m in pulados_e_contornaveis(world)] if fim_liberado(world) else []
    return {
        "ativa": True,
        "decisao": marco.get("rotulo") or "",
        "como": como,
        "opcoes": [{"rotulo": o, "texto": texto_da_opcao(o)} for o in opcoes(world, marco)],
        "podeEncerrar": pode_encerrar_agora(world),
        "turnos": int(world.get("turnosDesfecho") or 0),
        "falta": falta,
        **({"liberado": True, "contornados": contornados} if contornados else {}),
    }


def pericia_do_marco(world: dict, marco: dict) -> str:
    declarada = extras_do_marco(world, marco["id"]).get("pericia") or marco.get("pericia")
    if declarada:
        return str(declarada)
    for palavra in reversed(_fold(marco.get("rotulo") or "").split()):
        for padrao, pericia in _PERICIA_POR_PALAVRA:
            if re.search(padrao, palavra):
                return pericia
    return ""


def raizes_do_marco(world: dict, marco: dict) -> set[str]:
    """As raízes (5 letras) do objeto de um marco: do rótulo ("Motivo dos assaltos descoberto") e do objetivo
    que a tela mostra antes de cumprido ("Descobrir por que o bando rouba livros", app/mapas.objetivo_do_marco).
    O jogador escreve com as palavras que vê; o rótulo sozinho deixava "roubam livros" de fora."""
    from app.mapas import objetivo_do_marco

    alvo = [w for w in re.findall(r"\w+", _fold(marco.get("rotulo") or "")) if len(w) >= 4 and w not in _GENERICAS]
    # O particípio ("descoberto", "encontrada") não conta: só o objeto do marco.
    alvo = [w for w in alvo if not re.search(r"(ad[oa]s?|id[oa]s?|ert[oa]s?|vist[oa]s?)$", w)]
    pendente = objetivo_do_marco(str(world.get("roteiroId") or ""), marco["id"], "")
    if pendente and not pendente.startswith("A cumprir"):
        # A primeira palavra é o verbo do objetivo ("Descobrir", "Encarar"): não é o objeto.
        alvo += [w for w in re.findall(r"\w+", _fold(pendente))[1:] if len(w) >= 4 and w not in _GENERICAS]
    return {w[:5] for w in alvo}


def _marcos_narrativos_abertos(world: dict) -> list[dict]:
    from app.engine import viagem
    from app.engine.npcs import marco_bloqueado

    progresso = world.get("progressoConclusao") or {}
    return [m for m in _marcos(world) if m.get("tipo") == "narrativo" and not progresso.get(m["id"])
            and not marco_bloqueado(world, m["id"]) and not viagem.marco_bloqueado(world, m["id"])]


def marco_citado(world: dict, texto: str) -> dict | None:
    """O marco narrativo pendente que a ação do jogador cita (mesma raiz de 5 letras do rótulo ou do objetivo)."""
    palavras = {w[:5] for w in re.findall(r"\w+", _fold(texto)) if len(w) >= 4}
    if not palavras:
        return None
    for marco in _marcos_narrativos_abertos(world):
        if raizes_do_marco(world, marco) & palavras:
            return marco
    return None


def marco_da_acao(world: dict, texto: str, candidatos: list[str]) -> str | None:
    """De vários marcos narrativos que o turno poderia cumprir, o único que esta ação cumpre: o que ela cita, senão
    o do lugar onde o herói está; com um só candidato, ele. Sem relação nenhuma, nenhum (playtest da saga, 15/12:
    abrir o baú no cais creditou 3 marcos de uma vez)."""
    if len(candidatos) <= 1:
        return candidatos[0] if candidatos else None
    palavras = {w[:5] for w in re.findall(r"\w+", _fold(texto)) if len(w) >= 4}
    por_id = {m["id"]: m for m in _marcos(world)}
    citados = [c for c in candidatos if c in por_id and raizes_do_marco(world, por_id[c]) & palavras]
    if citados:
        return citados[0]
    from app.mapas import ponto_atual

    aqui = (ponto_atual(str(world.get("roteiroId") or ""), world) or {}).get("id")
    return next((c for c in candidatos if aqui == "obj-" + c), None)


def marco_descoberto_pela_pista(world: dict, texto: str, pistas_novas: list[str], progresso: dict | None) -> dict | None:
    """Pista nova que responde ao objetivo (bug do Wendel, "trocam livros por comida").

    O jogador foi atrás do marco narrativo (a ação cita o objetivo), venceu o teste no turno e o narrador
    revelou uma pista nova: o objetivo está descoberto, mesmo que o narrador esqueça de marcar o campo.
    Sem teste vencido, ou com uma ação que não mira o objetivo, nada muda (pista solta não fecha marco)."""
    if not pistas_novas or not (progresso or {}).get("testes"):
        return None
    if not world.get("roteiroId") or isinstance(world.get("prova"), dict):
        return None
    return marco_citado(world, texto)


def teste_do_marco(world: dict, texto: str, intent: dict) -> dict:
    """Marco narrativo sem beco: a ação cita o marco e caiu "sem teste"; roda o teste da perícia sugerida.

    Recebe e devolve a intenção já lida (parse_intent). A dificuldade fica "medio", a mesma que o motor
    usa no teste de reserva (as CDs não mudam). Em combate, a 0 PV ou numa pergunta, nada muda."""
    from app.engine.math import SKILLS

    if not isinstance(intent, dict) or str(intent.get("tipo") or "nenhum") != "nenhum":
        return intent
    dobrado = _fold(texto).strip()
    if not dobrado or dobrado.endswith("?") or not world.get("roteiroId") or isinstance(world.get("prova"), dict):
        return intent
    if int(world.get("vida") or 0) <= 0:
        return intent
    from app.engine.resolve import _in_combat

    if _in_combat(world):
        return intent
    marco = marco_citado(world, texto)
    if not marco:
        return intent
    pericia = pericia_do_marco(world, marco)
    if pericia not in SKILLS:
        return intent
    verbos = _VERBOS_DA_PERICIA.get(pericia)
    if verbos and re.search(verbos, dobrado) is None:
        return intent
    novo = dict(intent)
    novo.pop("dispensado", None)
    novo.update({"tipo": "pericia", "pericia": pericia, "atributo": SKILLS[pericia], "dificuldade": "medio",
                 "intencao": "teste", "forcado": True, "marcoTentado": marco["id"],
                 "motivoCd": novo.get("motivoCd") or f"rumo ao marco: {marco.get('rotulo')}"})
    return novo


# ---------------------------------------------------------------------------
# Marcos que valem pelo evento (Fase 1d, campanha em grupo "As Provas dos Novatos").
#
# "Chegar à Ponte Velha do Relento" só contava quando o narrador mandava o marco E um teste novo vencia na mesma
# rodada: o grupo chegou à ponte e o marco ficou 18 rodadas aberto, até um teste de Furtividade qualquer. Agora a
# chegada ao lugar do marco cumpre o marco, sem abordagem escondida. E um marco ligado a um inimigo pelo roteiro
# (marcos_extras {"inimigo": id}) vale quando o grupo encara, vence ou desmascara esse inimigo.
# ---------------------------------------------------------------------------
_CHEGADA = re.compile(r"^\s*(?:chegar|alcancar|atravessar|cruzar)\s+(?:(?:a|ao|aos|as|ate|em|no|na)\s+)?(.+?)\s*\.?$")
_CHEGADA_ROTULO = re.compile(r"^\s*(?:(?:o|a|os|as)\s+)?(.+?)\s+(?:alcancad|chegad|atravessad|cruzad)[oa]s?\s*$")
_VAZIAS = {"para", "pela", "pelo", "onde", "com", "antes", "depois", "lugar"}
# Desmascarar quem está por trás: acusar, denunciar ou entregar o inimigo ligado ao marco, pelo nome.
_DESMASCARAR = r"\b(acus\w*|denunci\w*|desmascar\w*|desment\w*|entreg\w*|apont\w*|expon\w*|exponho|revel\w*)\b"


def _extras_evento(world: dict, chave: str) -> dict:
    """marcos_extras do roteiro, também nos atos das campanhas em grupo (que não estão em mission_by_id)."""
    extra = extras_do_marco(world, chave)
    if extra:
        return extra
    roteiro = str(world.get("roteiroId") or "")
    if not roteiro.startswith("grupo-"):
        return {}
    from app.grupo_historias import HISTORIAS

    for campanha in HISTORIAS.values():
        for ato in campanha.atos:
            if ato.script.id == roteiro:
                return next((dict(e) for k, e in ato.script.marcos_extras if k == chave and isinstance(e, dict)), {})
    return {}


def _palavras_do_lugar(texto: str) -> set[str]:
    return {w for w in re.findall(r"\w+", _fold(texto)) if len(w) >= 4 and w not in _VAZIAS}


def lugar_de_chegada(world: dict, marco: dict) -> str:
    """O lugar de um marco de chegada ("Chegar à Ponte Velha do Relento" -> "ponte velha do relento"); "" se o marco
    não é de chegada. Vem do roteiro (marcos_extras {"chegada": ...}), do objetivo do marco ou do rótulo."""
    declarado = _extras_evento(world, marco["id"]).get("chegada")
    if declarado:
        return _fold(str(declarado))
    from app.mapas import objetivo_do_marco

    pendente = objetivo_do_marco(str(world.get("roteiroId") or ""), marco["id"], "")
    achado = _CHEGADA.match(_fold(pendente)) or _CHEGADA_ROTULO.match(_fold(marco.get("rotulo") or ""))
    return achado.group(1).strip() if achado else ""


def mesmo_lugar(lugar: str, alvo: str) -> bool:
    """"Ponte Velha" (a frente) é a "Ponte Velha do Relento" (o marco): as palavras de um cabem nas do outro."""
    a, b = _palavras_do_lugar(lugar), _palavras_do_lugar(alvo)
    return bool(a and b) and (a <= b or b <= a)


def _inimigo_encarado(world: dict, inimigo_id: str, texto: str) -> bool:
    """O inimigo ligado ao marco apareceu para o grupo (entrou na luta), foi ferido, vencido, rendido ou superado,
    ou foi desmascarado pelo nome numa ação ("acuso Severino diante da turma")."""
    inimigo = next((e for e in world.get("inimigos") or [] if isinstance(e, dict) and e.get("id") == inimigo_id), None)
    if inimigo is None:
        return False
    vida, vida_max = int(inimigo.get("vida") or 0), int(inimigo.get("vidaMax") or inimigo.get("vida") or 0)
    if inimigo.get("ativo") or vida <= 0 or vida < vida_max or inimigo.get("rendido") or inimigo.get("superado"):
        return True
    nome = [w for w in re.findall(r"\w+", _fold(inimigo.get("nome") or "")) if len(w) >= 4]
    dobrado = _fold(texto)
    return bool(nome) and re.search(r"\b" + re.escape(nome[0]) + r"\b", dobrado) is not None \
        and re.search(_DESMASCARAR, dobrado) is not None


def marcos_por_evento(world: dict, *, lugares: tuple[str, ...] | list[str] = (), texto: str = "") -> list[str]:
    """Cumpre (em world["progressoConclusao"]) os marcos narrativos que valem pelo evento: o lugar do marco de
    chegada está entre os ``lugares`` onde o grupo agiu, ou o inimigo ligado ao marco foi encarado. Devolve as
    chaves cumpridas agora. A travessia de navio continua só do motor da viagem."""
    progresso = world.get("progressoConclusao")
    if not isinstance(progresso, dict) or not world.get("roteiroId") or isinstance(world.get("prova"), dict):
        return []
    from app.engine import viagem

    novos = []
    for marco in _marcos(world):
        chave = marco["id"]
        if marco.get("tipo") != "narrativo" or progresso.get(chave) or viagem.marco_bloqueado(world, chave):
            continue
        alvo = lugar_de_chegada(world, marco)
        inimigo_id = str(_extras_evento(world, chave).get("inimigo") or "")
        if (alvo and any(mesmo_lugar(str(lugar or ""), alvo) for lugar in lugares)) or \
                (inimigo_id and _inimigo_encarado(world, inimigo_id, texto)):
            progresso[chave] = True
            novos.append(chave)
    return novos


_NOME_PERICIA = {"investigacao": "Investigação", "percepcao": "Percepção", "sobrevivencia": "Sobrevivência",
                 "atletismo": "Atletismo", "persuasao": "Persuasão", "furtividade": "Furtividade", "intuicao": "Intuição",
                 "enganacao": "Enganação", "intimidacao": "Intimidação", "arcanismo": "Arcanismo", "historia": "História"}


def abordagem_do_marco(world: dict, marco: dict, nomes_frente: dict[str, str] | None = None) -> str:
    """O que falta para um marco pendente, dito na tela ("falta: ..."), para o caminho nunca ficar escondido."""
    tipo, chave = marco.get("tipo"), marco["id"]
    if tipo == "final":
        return "decidir em grupo, depois dos outros marcos"
    if tipo == "inimigo":
        chefe = next((e for e in world.get("inimigos") or [] if isinstance(e, dict) and e.get("final")), None)
        return f"vencer, render ou convencer {chefe.get('nome')}" if chefe and chefe.get("nome") else "vencer o inimigo final"
    alvo = lugar_de_chegada(world, marco)
    if alvo:
        frente = next((n for n in (nomes_frente or {}).values() if mesmo_lugar(n, alvo)), "")
        return f"um herói chegar à frente {frente}" if frente else "um herói chegar ao lugar"
    inimigo_id = str(_extras_evento(world, chave).get("inimigo") or "")
    inimigo = next((e for e in world.get("inimigos") or [] if isinstance(e, dict) and e.get("id") == inimigo_id), None)
    if inimigo is not None:
        return f"encarar ou desmascarar {inimigo.get('nome') or 'quem está por trás'}"
    from app.engine.npcs import atores

    ator = next((a for a in atores(world) if a.get("marcoAoIdentificar") == chave and not a.get("revelado")), None)
    if ator is not None:
        return f"juntar as pistas sobre {ator.get('nomePublico') or 'o suspeito'}"
    pericia = pericia_do_marco(world, marco)
    if pericia:
        return f"vencer um teste de {_NOME_PERICIA.get(pericia, pericia)} mirando o objetivo"
    return "vencer um teste mirando o objetivo"
