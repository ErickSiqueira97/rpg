"""Pontos de interesse e rumo (feedback do Gustavo #2).

Pontos de interesse (PdI) são os lugares, pessoas e coisas que a investigação da missão precisa olhar.
O roteiro pode declarar `pontos` (MissionScript.pontos); sem isso, cada NPC com pistas estruturadas
ganha um ponto por método (observar, conversar, investigar, arredores, seguir). O motor marca
"visto" e "achado" (rota alternativa vale: `equivalentes`), conta os turnos parados e devolve um
rumo grátis, sem IA, quando o jogador trava. O narrador recebe só rótulo e local dos pendentes:
`entrega`, identidade e segredo nunca saem daqui.
"""

from __future__ import annotations

import re
import unicodedata

PARADO_ACENO = 3  # turnos sem progresso: o narrador planta um aceno na ficção e o rumo fica disponível
PARADO_EXPLICITO = 5  # o aceno passa a ser explícito
INTERVALO_RUMO = 3  # no máximo 1 rumo a cada 3 turnos

# Os nomes públicos misturam nome próprio e descrição ("Joaquim, o neto de Celeste", "homem de capa
# encerada"): o rótulo usa "Nome: o que fazer" para não depender de artigo nem de gênero.
_ROTULO_POR_METODO = {
    "observar": "{Nome}: o comportamento",
    "conversar": "{Nome}: uma conversa",
    "investigar": "{Nome}: o que está por perto",
    "arredores": "{Nome}: os arredores",
    "seguir": "{Nome}: para onde vai",
}
_DICA_POR_METODO = {
    "observar": "Vale observar com calma, de perto: {nome}.",
    "conversar": "Vale puxar conversa: {nome}.",
    "investigar": "Vale examinar com cuidado o que está perto: {nome}.",
    "arredores": "Vale olhar os arredores de onde fica: {nome}.",
    "seguir": "Vale seguir sem ser visto: {nome}.",
}
_ORDEM_METODOS = ("observar", "conversar", "investigar", "arredores", "seguir")


def _fold(text: object) -> str:
    normalized = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _roteiro(world: dict):
    from app.missions import mission_by_id

    return mission_by_id(str(world.get("roteiroId") or ""))


def _atores(world: dict) -> list[dict]:
    from app.engine.npcs import atores

    return atores(world)


def _local_legivel(local: object) -> str:
    return str(local or "").replace("_", " ").replace("-", " ").strip()


def derivar(atores: list[dict]) -> list[dict]:
    """Um ponto por NPC e método de pista. As pistas com a mesma `tag` são equivalentes entre si."""
    pontos: list[dict] = []
    for ator in atores:
        pistas = [p for p in ator.get("pistas") or [] if isinstance(p, dict) and p.get("id")]
        if not pistas:
            continue
        nome = re.sub(r"^(o|a)\s+", "", str(ator.get("nomePublico") or "alguém").split(",")[0].strip())
        nome_cap = nome[:1].upper() + nome[1:]
        por_metodo: dict[str, list[dict]] = {}
        for pista in pistas:
            por_metodo.setdefault(str(pista.get("metodo") or "observar"), []).append(pista)
        for metodo in sorted(por_metodo, key=lambda m: _ORDEM_METODOS.index(m) if m in _ORDEM_METODOS else 99):
            grupo = por_metodo[metodo]
            tags = {p.get("tag") for p in grupo if p.get("tag")}
            equivalentes = [p["id"] for p in pistas if p not in grupo and p.get("tag") in tags]
            pontos.append({
                "id": f"{ator['id']}-{metodo}",
                "rotulo": _ROTULO_POR_METODO.get(metodo, "{Nome}").format(Nome=nome_cap),
                "onde": _local_legivel((ator.get("locais") or [""])[0]),
                "entrega": " ".join(str(p.get("texto") or "") for p in grupo).strip(),
                "alimenta": str(ator.get("marcoAoIdentificar") or ""),
                "metodos": [metodo],
                "pistas": [p["id"] for p in grupo],
                "equivalentes": equivalentes,
                "dica": _DICA_POR_METODO.get(metodo, "Vale olhar {nome} de novo.").format(nome=nome),
                "ator": ator["id"],
            })
    return pontos


def pontos_do_mundo(world: dict) -> list[dict]:
    """Os pontos da missão: os declarados no roteiro ou, sem eles, os derivados das pistas dos NPCs."""
    if not isinstance(world, dict) or not world.get("roteiroId") or isinstance(world.get("prova"), dict):
        return []
    declarados = getattr(_roteiro(world), "pontos", ()) or ()
    if declarados:
        return [dict(p) for p in declarados if isinstance(p, dict) and p.get("id")]
    return derivar(_atores(world))


def tem_pontos_declarados(world: dict) -> bool:
    """O roteiro declara os pontos (o Farol): só aí o ponto citado escolhe a pista. Os derivados das pistas (rotinas)
    repetem as palavras do lugar e trocariam o método do verbo ("examino o selo da pedreira" virava "observar")."""
    return bool(isinstance(world, dict) and world.get("roteiroId") and getattr(_roteiro(world), "pontos", ()))


# Palavras do rótulo que não apontam para um ponto ("O poste riscado do cais" é o poste, não o cais).
_VAZIAS_DO_ROTULO = frozenset({"perto", "longe", "vista", "visto", "outro", "outra", "sobre", "entre", "quem", "mais",
                               "olha", "olhar", "marca", "lugar"})


def termos_do_ponto(world: dict, ponto: dict) -> list[str]:
    """Como o jogador chama o ponto: os ``termos`` declarados e as palavras fortes do rótulo (5+ letras), menos as
    do título e do lugar da missão ("farol" em "Os degraus do farol" é a missão inteira, não os degraus)."""
    roteiro = _roteiro(world)
    da_missao = set(re.findall(r"\w+", _fold(f"{getattr(roteiro, 'title', '')} {getattr(roteiro, 'place', '')}")))
    do_rotulo = [w for w in re.findall(r"\w+", _fold(ponto.get("rotulo") or ""))
                 if len(w) >= 5 and w not in da_missao and w not in _VAZIAS_DO_ROTULO]
    declarados = [_fold(t) for t in ponto.get("termos") or [] if str(t).strip()]
    return list(dict.fromkeys([*declarados, *do_rotulo]))


def ponto_citado(world: dict, folded_acao: str) -> dict | None:
    """O ponto de interesse que a ação cita, no lugar onde o herói está, com pista ainda por revelar.

    Reteste do Bambu (22/12): "Investigo o símbolo riscado no poste do cais" classificado pelo narrador como
    Percepção ou Intuição caía no método "observar" e soltava as pistas de outros pontos (até as pegadas da
    escadaria, ainda no cais); a do poste (o selo) nunca saía e o Mapa ficava em 0/3. O ponto citado diz qual
    pista a ação procura, seja qual for a perícia que o narrador escolheu."""
    if not folded_acao or not world.get("roteiroId"):
        return None
    local = _fold(world.get("local") or "")
    reveladas = _pistas_reveladas(world)
    # Só pistas que existem nos atores do mundo: um roteiro sem atores não tem pista a soltar.
    existentes = {str(p.get("id")) for a in _atores(world) for p in a.get("pistas") or [] if isinstance(p, dict)}
    melhor, acertos = None, 0
    for ponto in pontos_do_mundo(world):
        pendentes = [p for p in ponto.get("pistas") or [] if p in existentes and p not in reveladas]
        onde = _fold(ponto.get("onde") or "")
        if not pendentes or (onde and local and onde not in local and local not in onde):
            continue
        n = sum(1 for t in termos_do_ponto(world, ponto) if re.search(r"\b" + re.escape(t) + r"s?\b", folded_acao))
        if n > acertos:
            melhor, acertos = {**ponto, "pistasPendentes": pendentes}, n
    return melhor


_PERICIA_DO_METODO = {"investigar": "investigacao", "observar": "percepcao", "arredores": "percepcao"}
# O motor só pede o teste quando o jogador EXAMINA: verbo de olhar/procurar. "Mostro a caixa ao Guardião" cita a
# caixa (palavra do método investigar) mas é gesto social, não exame.
EXAMINAR = (r"\b(investig\w*|examin\w*|vasculh\w*|procur\w*|revist\w*|inspecion\w*|observ\w*|olho|olhar|analis\w*|"
            r"estud\w*|verific\w*|reparo|confiro|conferir|sigo as pegadas|sigo o rastro)\b")


def teste_do_ponto(world: dict, texto: str, intent: dict) -> dict:
    """O jogador examina um ponto de interesse com pista pendente e o narrador não pediu teste: o motor pede.

    Reteste do Bambu (22/12): "Investigo o símbolo" classificado "sem teste" não rolava, não soltava pista nenhuma e
    o Mapa ficava em 0/3. Mesma regra do teste_do_marco (app/desfecho.py): fora da luta, de pé, sem pergunta; a CD é a
    da pista (app/engine/npcs.contexto_do_teste)."""
    if not isinstance(intent, dict) or str(intent.get("tipo") or "nenhum") != "nenhum" or intent.get("marcoTentado"):
        return intent
    dobrado = _fold(texto).strip()
    if not dobrado or dobrado.endswith("?") or isinstance(world.get("prova"), dict) or int(world.get("vida") or 0) <= 0:
        return intent
    if _em_combate(world):
        return intent
    from app.engine.npcs import PADROES

    metodos = [m for m in ("investigar", "arredores", "observar") if re.search(PADROES[m], dobrado)]
    ponto = ponto_citado(world, dobrado) if metodos and re.search(EXAMINAR, dobrado) else None
    if ponto is None:
        return intent
    pericia = _PERICIA_DO_METODO[metodos[0]]
    from app.engine.math import SKILLS

    novo = dict(intent)
    novo.pop("dispensado", None)
    novo.update({"tipo": "pericia", "intencao": "teste", "pericia": pericia, "atributo": SKILLS[pericia],
                 "dificuldade": "medio", "corrigido": "ponto_citado"})
    return novo


def _pistas_reveladas(world: dict) -> set[str]:
    return {str(p.get("id")) for a in _atores(world) for p in a.get("pistas") or [] if p.get("revelada")}


def _visto(world: dict, ponto: dict, folded_acao: str) -> bool:
    ator = next((a for a in _atores(world) if a.get("id") == ponto.get("ator")), None)
    if ator is not None and ator.get("emCena"):
        return True
    local = _fold(world.get("local") or "")
    onde = _fold(ponto.get("onde") or "")
    if onde and local and (onde in local or local in onde):
        return True
    if ator is not None:
        palavras = [w for w in re.findall(r"\w+", _fold(ator.get("nomePublico") or "")) if len(w) >= 5]
        if any(w in folded_acao for w in palavras):
            return True
    return False


def estados(world: dict, folded_acao: str = "") -> dict[str, str]:
    """{id: oculto|visto|achado}. Nunca volta atrás. Achado pela pista do ponto ou por um equivalente."""
    pontos = pontos_do_mundo(world)
    anteriores = world.get("pontos") if isinstance(world.get("pontos"), dict) else {}
    reveladas = _pistas_reveladas(world)
    novos: dict[str, str] = {}
    for ponto in pontos:
        if any(pid in reveladas for pid in ponto.get("pistas") or []):
            novos[ponto["id"]] = "achado"
    # Equivalentes: outra pista revelada, ou outro ponto achado, entrega a mesma informação.
    for _ in range(2):
        for ponto in pontos:
            if novos.get(ponto["id"]) == "achado":
                continue
            for eq in ponto.get("equivalentes") or []:
                if eq in reveladas or novos.get(eq) == "achado" or anteriores.get(eq) == "achado":
                    novos[ponto["id"]] = "achado"
                    break
    for ponto in pontos:
        pid = ponto["id"]
        if anteriores.get(pid) == "achado" or novos.get(pid) == "achado":
            novos[pid] = "achado"
        elif anteriores.get(pid) == "visto" or _visto(world, ponto, folded_acao):
            novos[pid] = "visto"
        else:
            novos[pid] = "oculto"
    return novos


def _recursos(world: dict) -> tuple:
    return (int(world.get("pe", world.get("energia")) or 0), len(world.get("inventario") or []))


def _em_combate(world: dict) -> bool:
    try:
        from app.engine.resolve import _in_combat

        return bool(_in_combat(world))
    except Exception:
        return False


def atualizar(world: dict, antes: dict, player_text: str = "") -> None:
    """Depois do turno: estados dos pontos, turnos parados e o intervalo do rumo."""
    if not world.get("roteiroId") or isinstance(world.get("prova"), dict):
        return
    novos = estados(world, _fold(player_text))
    antigos = antes.get("pontos") if isinstance(antes.get("pontos"), dict) else {}
    if novos:
        world["pontos"] = novos
    achou = any(v == "achado" and antigos.get(k) != "achado" for k, v in novos.items())
    marcos_antes = {k for k, v in (antes.get("progressoConclusao") or {}).items() if v}
    marcos_agora = {k for k, v in (world.get("progressoConclusao") or {}).items() if v}
    pistas_novas = len(world.get("pistas") or []) > len(antes.get("pistas") or []) or (
        (world.get("pistas") or [])[-1:] != (antes.get("pistas") or [])[-1:])
    mudou_cena = _fold(world.get("local")) != _fold(antes.get("local"))
    gastou = any(a < b for a, b in zip(_recursos(world), _recursos(antes)))
    progresso = achou or bool(marcos_agora - marcos_antes) or pistas_novas or mudou_cena or gastou or _em_combate(world)
    world["turnosSemProgresso"] = 0 if progresso else int(antes.get("turnosSemProgresso") or 0) + 1
    if "turnosDesdeRumo" in antes:
        world["turnosDesdeRumo"] = int(antes.get("turnosDesdeRumo") or 0) + 1


def pendentes(world: dict) -> list[dict]:
    """Pontos ainda não achados, o mais à mão primeiro: visto, depois o que alimenta o próximo marco."""
    pontos = pontos_do_mundo(world)
    estado = world.get("pontos") if isinstance(world.get("pontos"), dict) else {}
    progresso = world.get("progressoConclusao") or {}
    abertos = [p for p in pontos if estado.get(p["id"]) != "achado" and not progresso.get(p.get("alimenta") or "\0")]
    return sorted(abertos, key=lambda p: (0 if estado.get(p["id"]) == "visto" else 1, pontos.index(p)))


def _proximo_marco(world: dict) -> str:
    from app.mapas import objetivo_do_marco
    from app.story import mission_markers

    progresso = world.get("progressoConclusao") or {}
    marco = next((m for m in mission_markers(world) if not progresso.get(m["id"])), None)
    if not marco:
        return ""
    return objetivo_do_marco(str(world.get("roteiroId") or ""), marco["id"], str(marco.get("rotulo") or ""))


def rumo_disponivel(world: dict) -> bool:
    if not world.get("roteiroId") or world.get("objetivoStatus") in {"concluida", "falhou"} or world.get("derrota"):
        return False
    if int(world.get("turnosSemProgresso") or 0) < PARADO_ACENO:
        return False
    return "turnosDesdeRumo" not in world or int(world.get("turnosDesdeRumo") or 0) >= INTERVALO_RUMO


def texto_do_rumo(world: dict) -> str:
    """A dica do ponto pendente mais à mão; sem ponto, o próximo marco em linguagem comum. Sem rótulo "Rumo:": o
    texto do jogo não expõe a máquina (Nota 91); a tela marca o parágrafo pela classe ``rumo``."""
    from app.desfecho import em_desfecho, marco_final_pendente

    if em_desfecho(world):
        marco = marco_final_pendente(world) or {}
        return f"Só falta decidir. {marco.get('rotulo') or 'A decisão final'}: a escolha é sua."
    from app.engine.apresentacao import cita_desconhecido

    # A dica cita o NPC pelo nome: só vale para quem a narração já apresentou.
    abertos = [p for p in pendentes(world) if not cita_desconhecido(world, str(p.get("dica") or ""))]
    if abertos and abertos[0].get("dica"):
        return str(abertos[0]["dica"])
    proximo = _proximo_marco(world)
    if proximo:
        return proximo.rstrip(".") + "."
    return "Siga o objetivo da missão e veja quem, na cena, pode ajudar."


def usar_rumo(world: dict) -> str:
    texto = texto_do_rumo(world)
    world["turnosDesdeRumo"] = 0
    return texto


def linhas_narrador(world: dict) -> list[str]:
    """Bloco do mundo: achados e pendentes (só rótulo e local) e, parado, o aceno. Nada de entrega ou segredo."""
    pontos = pontos_do_mundo(world)
    parado = int(world.get("turnosSemProgresso") or 0)
    linhas: list[str] = []
    if pontos:
        estado = world.get("pontos") if isinstance(world.get("pontos"), dict) else {}
        achados = [p["rotulo"] for p in pontos if estado.get(p["id"]) == "achado"]
        abertos = pendentes(world)
        if abertos or achados:
            pend = "; ".join(f"{p['rotulo']}" + (f" ({p['onde']})" if p.get("onde") else "") for p in abertos[:4])
            linhas.append(
                "PONTOS DE INTERESSE (foque nos pendentes; não invente pista que substitua um deles; se o jogador "
                "chegar à informação por outro caminho, narre e aceite): achados: " + ("; ".join(achados) or "nenhum")
                + ". Pendentes: " + (pend or "nenhum") + "."
            )
    if parado >= PARADO_ACENO and world.get("roteiroId"):
        alvo = pendentes(world)[:1]
        destino = f"«{alvo[0]['rotulo']}»" if alvo else f"«{_proximo_marco(world) or 'o objetivo'}»"
        if parado >= PARADO_EXPLICITO:
            linhas.append(f"JOGADOR PARADO há {parado} turnos: o aceno agora é explícito; um NPC ou detalhe aponta "
                          f"claramente para {destino}, sem dar a solução.")
        else:
            linhas.append(f"JOGADOR PARADO há {parado} turnos: plante UM aceno na ficção (NPC comenta, ruído, objeto "
                          f"em destaque) apontando para {destino}, sem dar a solução.")
    return linhas


def publico(world: dict | None, mapa: dict | None = None) -> dict | None:
    """Para a tela: pontos em aberto (só rótulos), contagem e se o rumo está disponível. ``mapa``: o mapa da missão
    já montado para a mesma tela (poupa montar de novo para saber o que está sob a névoa)."""
    if not isinstance(world, dict) or not world.get("roteiroId"):
        return None
    pontos = pontos_do_mundo(world)
    estado = world.get("pontos") if isinstance(world.get("pontos"), dict) else {}
    abertos = pendentes(world)
    dados = {
        "abertos": [{"id": p["id"], "rotulo": p["rotulo"], "estado": estado.get(p["id"]) or "oculto"} for p in abertos],
        "achados": sum(1 for p in pontos if estado.get(p["id"]) == "achado"),
        "total": len(pontos),
        "rumo": rumo_disponivel(world),
        "objetivos": objetivos_da_historia(world, mapa),
    }
    return dados


def objetivos_da_historia(world: dict, mapa: dict | None = None) -> list[dict]:
    """Diário: os marcos da missão ou do ato como objetivos da história (o que fazer e onde), no lugar dos pontos
    genéricos repetidos (playtest da saga, 15/12). Cumprido mostra o rótulo do marco; pendente, a tarefa do mapa.
    Marco com o ponto sob a névoa do mapa sai sem lugar nem como, como o guardado (cartão 279: o Diário do Farol
    contava no 1º turno onde ficava o Guardião e as opções da caixa, com o mapa ainda cobrindo os dois)."""
    from app.desfecho import extras_do_marco
    from app.mapas import marcos_sob_nevoa, objetivo_do_marco, objetivo_guardado, pontos_da_missao
    from app.story import mission_markers

    roteiro = str(world.get("roteiroId") or "")
    lugares = {p["id"]: p["nome"] for p in pontos_da_missao(roteiro)}
    progresso = world.get("progressoConclusao") or {}
    cobertos = marcos_sob_nevoa(roteiro, world, mapa) if lugares else set()
    objetivos = []
    for marco in mission_markers(world):
        feito = bool(progresso.get(marco["id"]))
        rotulo = str(marco.get("rotulo") or marco["id"])
        # Anti-spoiler (régua do Krampus): o texto revelado só depois da cena de descoberta; antes, nem o lugar
        # nem o "como" do marco guardado (app/mapas.objetivo_guardado).
        tarefa = objetivo_do_marco(roteiro, marco["id"], rotulo, progresso, world)
        # O marco sob a névoa do mapa segue a mesma régua: a tarefa neutra fica, o lugar e o como esperam o mapa.
        guardado = not feito and (marco["id"] in cobertos or objetivo_guardado(roteiro, marco["id"], progresso, world))
        objetivos.append({
            "id": marco["id"], "feito": feito,
            "texto": rotulo if feito or tarefa.startswith("A cumprir") else tarefa,
            "onde": "" if feito or guardado else lugares.get("obj-" + marco["id"], ""),
            "como": "" if feito or guardado else str(extras_do_marco(world, marco["id"]).get("como") or ""),
        })
    return objetivos
