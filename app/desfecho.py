"""Fim de missão sem palavra mágica (feedback do Gustavo #3).

Quando os marcos "narrativo" e "inimigo" estão cumpridos e só falta o "final", a missão entra no
DESFECHO: o narrador apresenta as saídas, a tela mostra chips com elas e o motor aceita qualquer
verbo de decisão, sem exigir a palavra do rótulo. Depois de 2 turnos sem decisão o narrador pergunta
direto; a partir do 3º, a tela oferece "Encerrar a missão agora" (fecha sem IA e sem XP extra).

Também: a recusa de encerramento antecipado vira recado ("faltam X") e um marco narrativo citado
pelo jogador numa ação classificada "sem teste" ganha o teste da perícia sugerida pelo marco.
"""

from __future__ import annotations

import re
import unicodedata

# Turnos em desfecho sem decisão: no 2º o narrador pergunta direto; a partir do 3º, o botão aparece.
TURNOS_PERGUNTA_DIRETA = 2
TURNOS_BOTAO_ENCERRAR = 3
TEXTO_ENCERRAR = "Dou por encerrada a missão e sigo com a decisão que já tomei."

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
    r"fico com|deixo (?:\w+ ){0,3}(?:com|em paz|partir|ir)|fecho o caso|conto a|conto ao|conto tudo)\b"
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
    "percepcao": r"\b(procur|busc|olh|observ|vasculh|escut|espi|rastei|examin)",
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
    return markers_satisfied(world, kinds=("narrativo", "inimigo"))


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


def opcoes(world: dict, marco: dict | None = None) -> list[str]:
    """3 a 4 saídas curtas para o marco final: as do roteiro, as da tabela, ou derivadas do rótulo."""
    marco = marco or marco_final_pendente(world)
    if not marco:
        return []
    declaradas = extras_do_marco(world, marco["id"]).get("opcoes") or marco.get("opcoes")
    if declaradas:
        return [str(o) for o in declaradas][:4]
    rotulo = str(marco.get("rotulo") or "")
    if rotulo in OPCOES_POR_ROTULO:
        return list(OPCOES_POR_ROTULO[rotulo])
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
    """O botão "Encerrar a missão agora": só no desfecho e depois de 3 turnos nele sem decisão."""
    return em_desfecho(world) and int(world.get("turnosDesfecho") or 0) >= TURNOS_BOTAO_ENCERRAR


def pendentes(world: dict, progresso: dict | None = None) -> list[str]:
    progresso = progresso if progresso is not None else (world.get("progressoConclusao") or {})
    return [str(m.get("rotulo") or m["id"]) for m in _marcos(world) if not progresso.get(m["id"])]


def atualizar(world: dict, antes: dict, updates: dict | None = None) -> None:
    """Depois do turno: liga/desliga o desfecho, conta os turnos nele e guarda o recado da recusa."""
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
    if not em_desfecho(world):
        return linhas
    marco = marco_final_pendente(world) or {}
    saidas = opcoes(world, marco)
    linhas.append(
        f"DESFECHO: falta só a decisão final «{marco.get('rotulo') or 'decisão final'}». Apresente na cena, em prosa, "
        "as saídas possíveis (" + "; ".join(saidas) + ", ou outra que o jogador propuser) e pergunte o que o "
        "protagonista faz. Não abra cena nova."
    )
    if int(world.get("turnosDesfecho") or 0) >= TURNOS_PERGUNTA_DIRETA:
        linhas.append("DESFECHO PARADO: o jogador ainda não decidiu. Termine esta resposta com uma pergunta direta "
                      "e curta: qual destas saídas o protagonista escolhe?")
    return linhas


def publico(world: dict | None) -> dict | None:
    """Para a tela: a decisão que falta, os chips e se o botão de encerrar aparece."""
    if not isinstance(world, dict):
        return None
    falta = [str(x) for x in world.get("faltaParaEncerrar") or [] if x]
    if not em_desfecho(world):
        return {"ativa": False, "falta": falta} if falta else None
    marco = marco_final_pendente(world) or {}
    como = extras_do_marco(world, marco.get("id", "")).get("como") or "escolha uma das saídas abaixo ou escreva a sua"
    return {
        "ativa": True,
        "decisao": marco.get("rotulo") or "",
        "como": como,
        "opcoes": [{"rotulo": o, "texto": texto_da_opcao(o)} for o in opcoes(world, marco)],
        "podeEncerrar": pode_encerrar_agora(world),
        "turnos": int(world.get("turnosDesfecho") or 0),
        "falta": falta,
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
