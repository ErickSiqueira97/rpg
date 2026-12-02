"""Técnicas individuais, aprendizado híbrido e deck (F3).

Cada técnica é um modelo que o motor resolve de verdade (`_technique` em resolve.py):
- modo "ataque": rolagem de ataque contra a CA; dano = 2d6 (truque, círculo 0) ou (círculo + 2)d6 + mod.
- modo "cura": (círculo + 1)d6 + mod em si.
- modo "vigor": PV temporários = 2d4 + 4 no círculo 1, +5 por círculo acima (Vida Falsa do SRD 5.2);
  PV temporários não somam: fica o maior.
O que muda entre técnicas é o que o motor aplica: círculo/custo, modo e tipo de dano
(que conta contra resistências e vulnerabilidades). Nome sozinho não é efeito.

Fluxo de aprendizado (híbrido):
- fonte "via": desbloqueada pela progressão (Via da ficha + círculo permitido pelo nível).
- fonte "pergaminho": precisa ser DESCOBERTA (estudar o pergaminho) e depois APRENDIDA,
  e só se aprende se cumprir os requisitos (mesma Via e círculo permitido). Descobrir não é aprender.
- Preparada = está no deck. Só técnica aprendida entra no deck, sem repetir, até o limite.
"""

from __future__ import annotations

import re
import unicodedata

from app.engine.math import modifier

# (id, nome, via ("" = energia sem Via), círculo, modo, tipo de dano, fonte)
_TABELA = [
    # Fôlego Interior (Agilidade): selos de elemento.
    ("folego_lamina_vento", "Lâmina de Vento", "folego_interior", 0, "ataque", "cortante", "via"),
    ("folego_selo_fogo", "Selo do Fogo", "folego_interior", 1, "ataque", "fogo", "via"),
    ("folego_respiracao_calma", "Respiração Calma", "folego_interior", 1, "cura", "", "via"),
    ("folego_dragao_trovao", "Dragão do Trovão", "folego_interior", 1, "ataque", "trovao", "pergaminho"),
    # Aura (Força): o corpo como arma.
    ("aura_punho", "Punho de Aura", "aura", 0, "ataque", "energia", "via"),
    ("aura_impacto", "Impacto Concentrado", "aura", 1, "ataque", "contundente", "via"),
    ("aura_pele_ferro", "Pele de Ferro", "aura", 1, "vigor", "", "via"),
    ("aura_onda", "Estrondo de Aura", "aura", 1, "ataque", "trovao", "pergaminho"),
    # Grimório (Intelecto): afinidades elementais.
    ("grimorio_centelha", "Centelha", "grimorio", 0, "ataque", "fogo", "via"),
    ("grimorio_raio_gelo", "Raio de Gelo", "grimorio", 1, "ataque", "frio", "via"),
    ("grimorio_vida_falsa", "Vida Falsa", "grimorio", 1, "vigor", "", "via"),
    ("grimorio_relampago", "Relâmpago Acorrentado", "grimorio", 2, "ataque", "eletrico", "pergaminho"),
    # Transmutação (Intelecto): troca equivalente.
    ("trans_respingo_acido", "Respingo Ácido", "transmutacao", 0, "ataque", "acido", "via"),
    ("trans_lanca_pedra", "Lança de Pedra", "transmutacao", 1, "ataque", "perfurante", "via"),
    ("trans_remendo", "Remendo de Carne", "transmutacao", 1, "cura", "", "via"),
    ("trans_corrosao", "Corrosão Profunda", "transmutacao", 2, "ataque", "acido", "pergaminho"),
    # Rancor (Essência): maldições.
    ("rancor_toque", "Toque do Rancor", "rancor", 0, "ataque", "necrotico", "via"),
    ("rancor_grito", "Grito de Mágoa", "rancor", 1, "ataque", "psiquico", "via"),
    ("rancor_casca", "Casca de Ressentimento", "rancor", 1, "vigor", "", "via"),
    ("rancor_maldicao", "Maldição Antiga", "rancor", 2, "ataque", "necrotico", "pergaminho"),
    # Fé (Percepção): luz, cura e proteção.
    ("fe_chama_sagrada", "Chama Sagrada", "fe", 0, "ataque", "radiante", "via"),
    ("fe_lanca_luz", "Lança de Luz", "fe", 1, "ataque", "radiante", "via"),
    ("fe_maos_curam", "Mãos que Curam", "fe", 1, "cura", "", "via"),
    ("fe_juizo", "Juízo Trovejante", "fe", 2, "ataque", "trovao", "pergaminho"),
    # Engenho (Intelecto): gadgets.
    ("engenho_disparo", "Disparo de Engenho", "engenho", 0, "ataque", "perfurante", "via"),
    ("engenho_granada", "Granada de Pólvora", "engenho", 1, "ataque", "fogo", "via"),
    ("engenho_placa", "Placa de Reforço", "engenho", 1, "vigor", "", "via"),
    ("engenho_bobina", "Bobina Elétrica", "engenho", 2, "ataque", "eletrico", "pergaminho"),
    # Sangue (Vigor): fúria e formas.
    ("sangue_garra", "Garra Rubra", "sangue", 0, "ataque", "cortante", "via"),
    ("sangue_dreno", "Dreno Vital", "sangue", 1, "ataque", "necrotico", "via"),
    ("sangue_regeneracao", "Regeneração", "sangue", 1, "cura", "", "via"),
    ("sangue_frenesi", "Frenesi Escarlate", "sangue", 1, "ataque", "perfurante", "pergaminho"),
    # Culinária de Batalha (Percepção): porções que dão poder.
    ("culinaria_tempero", "Tempero Ardente", "culinaria", 0, "ataque", "fogo", "via"),
    ("culinaria_caldo", "Caldo Restaurador", "culinaria", 1, "cura", "", "via"),
    ("culinaria_prato_forte", "Prato Reforçado", "culinaria", 1, "vigor", "", "via"),
    ("culinaria_wok", "Chama do Wok", "culinaria", 1, "ataque", "fogo", "pergaminho"),
    # Energia sem Via (classes com reserva própria e sem Via escolhida).
    ("energia_golpe", "Golpe de Energia", "", 0, "ataque", "energia", "via"),
    ("energia_explosao", "Explosão de Energia", "", 1, "ataque", "energia", "via"),
]

MODOS = {
    "ataque": "Ataque", "cura": "Cura", "vigor": "PV temporários",
    # Etapa 0 do plano de poderes (o motor resolve; o conteúdo entra nas Etapas 1 a 3):
    "condicao": "Condição",   # alvo faz salvaguarda; falhou, recebe a condição
    "area": "Área",           # até N alvos, salvaguarda para metade do dano
    "reacao": "Reação",       # dispara sozinha num evento (uma por rodada)
    "utilidade": "Utilidade",  # efeito fora de combate, sem rolagem de ataque
}
# Campos extras de cada técnica (opcionais; ver validar_tecnica):
# - efeito: {"condicao", "rodadas", "salvar", "sair"} (condicao); {"alvos", "salvar", "condicao", "rodadas"} (area);
#           {"reacao": id de app/engine/reacoes.py} (reacao); {"descricao"} (utilidade)
# - usos: {"limite": int, "periodo": "rodada" | "missao" | "descanso_longo" | "dia"}

TECNICAS = {
    tid: {"id": tid, "nome": nome, "via": via, "circulo": circulo, "modo": modo, "dano": dano, "fonte": fonte}
    for tid, nome, via, circulo, modo, dano, fonte in _TABELA
}


def validar_tecnica(tecnica: dict) -> list[str]:
    from app.engine.condicoes import CONDICOES
    from app.engine.math import ATTR_NAMES
    from app.engine.usos import PERIODOS

    erros = []
    tid = tecnica.get("id", "?")
    modo = tecnica.get("modo")
    efeito = tecnica.get("efeito") or {}
    if modo not in MODOS:
        erros.append(f"{tid}: modo inválido")
    if modo == "condicao":
        if efeito.get("condicao") not in CONDICOES:
            erros.append(f"{tid}: condição inválida")
        if efeito.get("salvar") not in ATTR_NAMES:
            erros.append(f"{tid}: salvaguarda inválida")
    if modo == "area" and efeito.get("salvar", "agilidade") not in ATTR_NAMES:
        erros.append(f"{tid}: salvaguarda inválida")
    if modo == "area" and efeito.get("condicao") and efeito["condicao"] not in CONDICOES:
        erros.append(f"{tid}: condição inválida")
    if modo == "reacao":
        from app.engine.reacoes import REACOES

        if efeito.get("reacao") not in REACOES:
            erros.append(f"{tid}: reação desconhecida")
    usos = tecnica.get("usos")
    if usos and (usos.get("periodo") not in PERIODOS or int(usos.get("limite") or 0) < 1):
        erros.append(f"{tid}: usos inválidos")
    return erros


def _fold(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto).casefold()) if not unicodedata.combining(c))


def circulo_maximo(sheet: dict) -> int:
    """Mesmo teto de círculo que o motor usa em `_technique`."""
    from app.engine.sheet import circle_max

    reserva = str(sheet.get("reserva") or "nenhuma")
    nivel = int(sheet.get("nivel") or 1)
    if reserva in {"plena", "meia", "pacto"}:
        return max(1, circle_max(reserva, nivel))
    if reserva == "marcial":
        return 1
    return 1 if sheet.get("viaId") else 0


def via_da_ficha(sheet: dict) -> str | None:
    """Via usada para técnicas: a da ficha; '' = energia sem Via; None = a ficha não usa técnicas."""
    if sheet.get("traco") == "nulo":
        return None
    via = str(sheet.get("viaId") or "")
    if via:
        return via
    return "" if str(sheet.get("reserva") or "nenhuma") != "nenhuma" else None


def requisito_para_aprender(tecnica: dict, sheet: dict) -> str:
    via = via_da_ficha(sheet)
    if via is None:
        return "A ficha não usa técnicas (sem Via nem reserva de energia, ou traço Nulo)."
    if tecnica["via"] != via:
        return "Técnica de outra Via."
    if tecnica["circulo"] > circulo_maximo(sheet):
        return f"Exige círculo {tecnica['circulo']}: ainda não alcançado no nível atual."
    return ""


def _ids_validos(valores) -> list[str]:
    vistos, saida = set(), []
    for valor in valores or []:
        tid = valor.get("id") if isinstance(valor, dict) else valor
        if isinstance(tid, str) and tid in TECNICAS and tid not in vistos:
            vistos.add(tid)
            saida.append(tid)
    return saida


def aprendidas(sheet: dict) -> list[str]:
    """Desbloqueadas pela progressão + aprendidas no mundo (que ainda cumprem os requisitos)."""
    via = via_da_ficha(sheet)
    if via is None:
        return []
    auto = [t["id"] for t in TECNICAS.values() if t["fonte"] == "via" and t["via"] == via and not requisito_para_aprender(t, sheet)]
    mundo = [tid for tid in _ids_validos(sheet.get("tecnicasAprendidas")) if not requisito_para_aprender(TECNICAS[tid], sheet)]
    return auto + [tid for tid in mundo if tid not in auto]


def limite_deck(sheet: dict, attributes: dict) -> int:
    """Provisório até o balanceamento: bônus de proficiência + modificador do atributo da Via (mín. 2),
    no espírito das magias preparadas do SRD. Cresce com o nível e com o atributo."""
    from app.catalog import VIAS
    from app.engine.sheet import proficiency_bonus

    via = next((v for v in VIAS if v["id"] == sheet.get("viaId")), None)
    atributo = via["atributo"] if via else "intelecto"
    return max(2, proficiency_bonus(sheet) + modifier(int((attributes or {}).get(atributo, 10))))


def deck(sheet: dict) -> list[str]:
    validas = set(aprendidas(sheet))
    return [tid for tid in _ids_validos(sheet.get("deck")) if tid in validas]


def estado_tecnicas(sheet: dict, attributes: dict) -> dict:
    via = via_da_ficha(sheet)
    preparadas = deck(sheet)
    aprendidas_ids = aprendidas(sheet)
    descobertas = [tid for tid in _ids_validos(sheet.get("tecnicasDescobertas")) if tid not in aprendidas_ids]
    linhas = []
    for tecnica in TECNICAS.values():
        tid = tecnica["id"]
        if tid in preparadas:
            estado = "preparada"
        elif tid in aprendidas_ids:
            estado = "aprendida"
        elif tid in descobertas:
            estado = "descoberta"
        elif via is not None and tecnica["via"] == via and tecnica["fonte"] == "via":
            estado = "bloqueada"  # trilha fixa da Via: o jogador vê o que vem pela frente
        else:
            continue  # desconhecida: não aparece
        linhas.append({**publica(tecnica), "estado": estado, "requisito": requisito_para_aprender(tecnica, sheet)})
    from app.engine import fontes

    copia = dict(sheet)  # o painel do dia não grava nada na ficha
    return {
        "usaTecnicas": via is not None,
        "limiteDeck": limite_deck(sheet, attributes) if via is not None else 0,
        "deck": preparadas,
        "tecnicas": linhas,
        "fontes": fontes.publicas(sheet),
        "chamado": fontes.chamado_do_dia(copia),
        "votos": fontes.votos(sheet) if fontes.tem(sheet, "voto") else None,
        "restricoesVoto": [{"id": k, "nome": v} for k, v in fontes.RESTRICOES_VOTO.items()],
    }


def publica(tecnica: dict) -> dict:
    from app.catalog import PE_COST, VIAS

    via = next((v for v in VIAS if v["id"] == tecnica["via"]), None)
    c = tecnica["circulo"]
    if tecnica["modo"] == "ataque":
        efeito = f"{2 if c == 0 else c + 2}d6 + mod de dano {tecnica['dano']} (ataque contra a CA)"
    elif tecnica["modo"] == "cura":
        efeito = f"cura {c + 1}d6 + mod"
    else:
        efeito = f"{2}d4 + {4 + 5 * max(0, c - 1)} PV temporários"
    custo = "grátis (truque)" if c == 0 else f"{PE_COST.get(c, 2)} PE (marcial: 1 PE)"
    return {
        "id": tecnica["id"], "nome": tecnica["nome"], "via": tecnica["via"], "viaNome": via["nome"] if via else "Energia",
        "circulo": c, "modo": tecnica["modo"], "modoNome": MODOS[tecnica["modo"]], "dano": tecnica["dano"],
        "fonte": tecnica["fonte"], "efeito": efeito, "custo": custo,
    }


# ------------------------------------------------------------------ ações (validadas aqui, gravadas pelo store)
def estudar(sheet: dict, satchel: dict, item_nome: str) -> dict:
    """Estuda um pergaminho da mochila: a técnica fica DESCOBERTA e o pergaminho se gasta."""
    from app.items import descrever, item_por_id

    info = descrever(item_nome)
    definicao = item_por_id(info["id"]) if info["id"] else None
    ensina = ((definicao or {}).get("mecanica") or {}).get("ensina")
    if not ensina or ensina not in TECNICAS:
        return {"ok": False, "linhas": ["Isso não é um pergaminho de técnica."]}
    mochila = list(satchel.get("inventario") or [])
    indice = next((i for i, nome in enumerate(mochila) if descrever(nome)["id"] == info["id"]), None)
    if indice is None:
        return {"ok": False, "linhas": ["O pergaminho não está na mochila."]}
    tecnica = TECNICAS[ensina]
    if ensina in aprendidas(sheet) or ensina in _ids_validos(sheet.get("tecnicasDescobertas")):
        return {"ok": False, "linhas": [f"{tecnica['nome']} já é conhecida."]}
    mochila.pop(indice)
    satchel["inventario"] = mochila
    sheet["tecnicasDescobertas"] = _ids_validos(sheet.get("tecnicasDescobertas")) + [ensina]
    linhas = [f"Técnica descoberta: {tecnica['nome']}."]
    motivo = requisito_para_aprender(tecnica, sheet)
    linhas.append("Agora é possível aprendê-la." if not motivo else f"Ainda não dá para aprender: {motivo}")
    return {"ok": True, "linhas": linhas}


def aprender(sheet: dict, tecnica_id: str) -> dict:
    tecnica = TECNICAS.get(str(tecnica_id or ""))
    if tecnica is None:
        return {"ok": False, "linhas": ["Técnica desconhecida."]}
    if tecnica["id"] in aprendidas(sheet):
        return {"ok": False, "linhas": ["Essa técnica já foi aprendida."]}
    if tecnica["fonte"] != "via" and tecnica["id"] not in _ids_validos(sheet.get("tecnicasDescobertas")):
        return {"ok": False, "linhas": ["Primeiro é preciso descobrir essa técnica no mundo."]}
    motivo = requisito_para_aprender(tecnica, sheet)
    if motivo:
        return {"ok": False, "linhas": [motivo]}
    sheet["tecnicasAprendidas"] = _ids_validos(sheet.get("tecnicasAprendidas")) + [tecnica["id"]]
    return {"ok": True, "linhas": [f"Técnica aprendida: {tecnica['nome']}."]}


def preparar_deck(sheet: dict, attributes: dict, ids: list) -> dict:
    pedidos = [str(item) for item in (ids or [])]
    if len(pedidos) != len(set(pedidos)):
        return {"ok": False, "linhas": ["O deck não pode repetir técnica."]}
    validas = set(aprendidas(sheet))
    fora = [tid for tid in pedidos if tid not in validas]
    if fora:
        return {"ok": False, "linhas": ["Só técnicas aprendidas entram no deck."]}
    limite = limite_deck(sheet, attributes)
    if len(pedidos) > limite:
        return {"ok": False, "linhas": [f"O deck comporta {limite} técnicas no nível atual."]}
    sheet["deck"] = pedidos
    return {"ok": True, "linhas": [f"Deck preparado: {len(pedidos)}/{limite} técnicas."]}


# ------------------------------------------------------------------ escolha no motor
def escolher(sheet: dict, acao: str, cura: bool) -> dict:
    """Qual técnica o motor resolve. Fichas sem deck mantêm o comportamento genérico antigo.

    - Cita uma técnica preparada pelo nome: usa essa.
    - Cita uma técnica que existe mas não está preparada: recusa (não gasta PE).
    - Não cita nenhuma: usa a primeira preparada do modo pedido (cura/vigor ou ataque).
    """
    preparadas = deck(sheet)
    if not preparadas:
        return {}
    texto = _fold(acao)

    def citada(tid: str) -> bool:
        nome = _fold(TECNICAS[tid]["nome"])
        return bool(re.search(r"\b" + re.escape(nome) + r"\b", texto))

    for tid in preparadas:
        if citada(tid):
            return {"tecnica": TECNICAS[tid]}
    for tid in TECNICAS:
        if tid not in preparadas and citada(tid):
            return {"erro": f"{TECNICAS[tid]['nome']} não está preparada no deck."}
    if re.search(r"\b(vigor|protec|pele de|casca|reforc)", texto):
        quer = {"vigor"}
    elif cura:
        quer = {"cura", "vigor"}
    else:
        quer = {"ataque"}
    for tid in preparadas:
        if TECNICAS[tid]["modo"] in quer:
            return {"tecnica": TECNICAS[tid]}
    return {"erro": "Nenhuma técnica preparada serve para isso (veja o deck na ficha)."}
