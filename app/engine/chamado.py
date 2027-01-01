"""Chamado do Poço (feedback do Gustavo, prompt 05): objetivos diários, XP pelo rank do herói,
a Restauração do Poço e o traço Sistema.

- Por dia, 3 objetivos sorteados de uma lista de 8, fixos pela data + id do herói (`chamadoSemente`).
- Cada objetivo vale 10% do XP de um contrato do rank do herói (app.guilda.rank_por_nivel e
  app.progressao.XP_POR_RANK): E 18, D 48, C 108, B 204, A 282, S 432 (Fase 1d: caiu junto com o contrato). O freio de nível de
  app/progressao.py nunca dispara aqui, porque o rank vem do nível do próprio herói.
- 3/3 no dia: 1 carga da Restauração do Poço (no máximo 1 guardada, vale 7 dias). Com o traço
  Sistema, também a Inspiração Heroica.
- Restauração: PV e PE ao máximo, sem condições ruins; 1 por missão; não vale em duelo/PvP, Prova,
  campanha em grupo nem a 0 PV.
- Sistema: quem jogou um turno de missão num dia e fechou o dia com 0/3 recebe 1 nível de Exaustão
  no primeiro turno do dia seguinte (no máximo 1 por dia; sai no descanso longo).
- Ficha antiga: `chamadoDia` sem `objetivos` é do dia em curso antes do deploy: segue com os 3
  objetivos antigos a 25 XP até virar o dia.

Nada aqui chama IA nem custa moeda.
"""

from __future__ import annotations

import hashlib
import time

from app.engine.tipos import como_dict

OBJETIVOS = {
    "vencer": "Vença um inimigo",
    "vencer_ileso": "Derrube um inimigo sem perder PV na luta",
    "percepcao": "Passe num teste de Percepção ou Investigação",
    "tecnica": "Execute uma técnica",
    "concluir": "Conclua uma missão",
    "pocao": "Use uma poção",
    "social": "Tenha sucesso em Persuasão, Enganação, Intimidação ou Atuação",
    "fugir": "Escape de uma luta",
}
# O Chamado de antes (a lista fixa de 3, a 25 XP): vale para o dia em curso de fichas antigas.
OBJETIVOS_ANTIGOS = (("vencer", "Vença um inimigo"), ("teste", "Passe num teste de perícia"), ("tecnica", "Use uma técnica"))
XP_ANTIGO = 25
POR_DIA = 3
FRACAO_DO_CONTRATO = 0.10
VALIDADE_CARGA_DIAS = 7
PERICIAS_PERCEPCAO = {"percepcao", "investigacao"}
PERICIAS_SOCIAIS = {"persuasao", "enganacao", "intimidacao", "atuacao"}
# Condições que a restauração não tira: as que ajudam o herói (e a Exaustão em níveis, que é do descanso longo).
CONDICOES_QUE_FICAM = {"escondido", "invisivel", "exaustao", "inconsciente"}
TRACO_SISTEMA = "sistema"


def hoje(now: int | None = None) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(now if now else time.time()))


def _mais_dias(dia: str, dias: int) -> str:
    base = time.mktime(time.strptime(dia, "%Y-%m-%d")) + 12 * 3600  # meio-dia: sem tropeço de fuso
    return time.strftime("%Y-%m-%d", time.localtime(base + dias * 86400))


def xp_por_objetivo(sheet: dict | None) -> int:
    from app.guilda import rank_por_nivel
    from app.progressao import XP_POR_RANK

    rank = rank_por_nivel(int((sheet or {}).get("nivel") or 1))
    return int(round(XP_POR_RANK[rank] * FRACAO_DO_CONTRATO))


def sortear(dia: str, semente: str) -> list[str]:
    """3 objetivos do dia, sempre os mesmos para a mesma data e o mesmo herói."""
    ids = sorted(OBJETIVOS)
    ordem = sorted(ids, key=lambda oid: hashlib.sha256(f"{dia}|{semente}|{oid}".encode()).hexdigest())
    escolhidos = set(ordem[:POR_DIA])
    return [oid for oid in OBJETIVOS if oid in escolhidos]  # na ordem da lista, para a tela


def _registro(sheet: dict, now: int | None = None) -> dict:
    """O dia em curso em sheet["chamadoDia"]; vira o dia (e cobra a Exaustão do Sistema) quando muda."""
    dia = hoje(now)
    atual = como_dict(sheet.get("chamadoDia"))
    if atual.get("dia") == dia:
        if "objetivos" not in atual:
            atual["legado"] = True  # ficha de antes do deploy: o dia em curso segue o Chamado antigo
        return atual
    if (atual.get("dia") and atual.get("jogou") and not atual.get("feitos")
            and sheet.get("traco") == TRACO_SISTEMA and atual.get("objetivos")):
        sheet["exaustaoSistemaPendente"] = atual["dia"]
    novo = {"dia": dia, "feitos": [], "objetivos": sortear(dia, str(sheet.get("chamadoSemente") or ""))}
    sheet["chamadoDia"] = novo
    return novo


def _objetivos(atual: dict) -> list[tuple[str, str]]:
    if atual.get("legado"):
        return list(OBJETIVOS_ANTIGOS)
    return [(oid, OBJETIVOS[oid]) for oid in atual.get("objetivos") or [] if oid in OBJETIVOS]


def _xp(sheet: dict, atual: dict) -> int:
    return XP_ANTIGO if atual.get("legado") else xp_por_objetivo(sheet)


def carga(sheet: dict | None, now: int | None = None) -> dict | None:
    """A carga guardada, se ainda vale (a vencida some)."""
    if not isinstance(sheet, dict):
        return None
    atual = sheet.get("cargaPoco")
    if not isinstance(atual, dict) or not atual.get("expira"):
        return None
    if str(atual["expira"]) < hoje(now):
        sheet.pop("cargaPoco", None)
        return None
    return atual


def painel(sheet: dict, now: int | None = None) -> dict:
    """O que a aba Técnicas e o HUD mostram."""
    atual = _registro(sheet, now)
    xp = _xp(sheet, atual)
    objetivos = [{"id": oid, "titulo": titulo, "feito": oid in atual.get("feitos", []), "xp": xp}
                 for oid, titulo in _objetivos(atual)]
    c = carga(sheet, now)
    return {"dia": atual["dia"], "objetivos": objetivos, "xpPorObjetivo": xp,
            "feitos": sum(1 for o in objetivos if o["feito"]), "total": len(objetivos),
            "carga": {"expira": c["expira"]} if c else None, "sistema": sheet.get("traco") == TRACO_SISTEMA}


def marcar_jogou(sheet: dict, now: int | None = None) -> None:
    _registro(sheet, now)["jogou"] = True


def registrar(sheet: dict, feito: str, now: int | None = None) -> list[str]:
    """Marca um objetivo do dia; o XP fica em xpChamadoPendente (o servidor aplica)."""
    atual = _registro(sheet, now)
    objetivos = dict(_objetivos(atual))
    if feito not in objetivos or feito in atual.get("feitos", []):
        return []
    atual["feitos"] = [*atual.get("feitos", []), feito]
    atual["jogou"] = True
    xp = _xp(sheet, atual)
    sheet["xpChamadoPendente"] = int(sheet.get("xpChamadoPendente") or 0) + xp
    linhas = [f"🕳️ O Poço chama: \"{objetivos[feito]}\" cumprido (+{xp} XP). {len(atual['feitos'])}/{len(objetivos)} hoje."]
    if len(atual["feitos"]) == len(objetivos) and not atual.get("completo"):
        atual["completo"] = True
        dia = atual["dia"]
        sheet["cargaPoco"] = {"ganha": dia, "expira": _mais_dias(dia, VALIDADE_CARGA_DIAS)}
        linhas.append("🕳️ Chamado do Poço completo: a Restauração do Poço está carregada (vale 7 dias). "
                      "Escreva \"uso a restauração do Poço\" para voltar com PV e PE cheios.")
        if sheet.get("traco") == TRACO_SISTEMA:
            sheet["inspiracao"] = True
            linhas.append("✨ Sistema: missão diária completa. Você ganha Inspiração Heroica.")
    return linhas


# O que o motor marca do Chamado na ficha durante uma ação; a mesa guarda o mesmo que o solo (cartão 390).
CHAVES_DA_FICHA = ("chamadoDia", "xpChamadoPendente", "cargaPoco", "exaustaoSistemaPendente")


def pagar_pendente(sheet: dict, attributes: dict) -> tuple[dict, str]:
    """XP dos objetivos cumpridos na ação (xpChamadoPendente) entra na ficha. Devolve (ficha, linha de nível ou '').
    O mesmo caminho para o solo (narrator) e a mesa (grupo_narracao)."""
    from app.engine.explicar import linha_de_nivel
    from app.engine.sheet import grant_xp, recompute_pe

    if int((sheet or {}).get("xpChamadoPendente") or 0) <= 0:
        return sheet, ""
    antes = dict(sheet)
    sheet = dict(sheet)
    pendente = int(sheet.pop("xpChamadoPendente"))
    sheet = recompute_pe(grant_xp(sheet, pendente, attributes["vigor"]), attributes)
    return sheet, linha_de_nivel(antes, sheet)


def cobrar_exaustao_do_sistema(world: dict, sheet: dict) -> list[str]:
    """Primeiro turno do dia seguinte a um dia jogado com 0/3 (só com o traço Sistema)."""
    dia = sheet.pop("exaustaoSistemaPendente", None)
    if not dia or sheet.get("traco") != TRACO_SISTEMA:
        return []
    world["exaustao"] = min(6, int(world.get("exaustao") or 0) + 1)
    return [f"⚠️ Sistema: a missão diária de {dia[8:10]}/{dia[5:7]} ficou sem nenhum objetivo. "
            f"Exaustão {world['exaustao']} (sai no descanso longo)."]


# ---------------------------------------------------------------- Restauração do Poço

RESTAURAR = r"\b(uso|usar|ativo|ativar|gasto|gastar)\s+(a\s+|minha\s+)?restauracao(\s+do\s+poco)?\b|\brestauracao do poco\b"
USO_MISSAO = "poco:restauracao"


def bloqueio(world: dict, sheet: dict, now: int | None = None) -> str:
    """'' quando pode usar; senão o motivo."""
    from app.engine import prova, usos

    if carga(sheet, now) is None:
        return "Você não tem a Restauração do Poço carregada. Cumpra os 3 objetivos do Chamado de um dia."
    if world.get("pvp") or world.get("treino") or world.get("duelo"):
        return "A Restauração do Poço não vale em duelo nem em treino."
    if prova.eh_prova(world) or world.get("prova"):
        return "Na Prova da Guilda, o Poço não responde."
    if world.get("heroiChave"):
        return "Na campanha em grupo, o Poço não responde."
    if int(world.get("vida") or 0) <= 0:
        return "A Restauração do Poço não levanta quem caiu a 0 PV."
    if usos.usados(world, sheet, USO_MISSAO, "missao") >= 1:
        return "A Restauração do Poço já foi usada nesta missão."
    return ""


def restaurar(world: dict, sheet: dict, now: int | None = None) -> tuple[list[str], bool]:
    """(linhas, usou). PV e PE ao máximo e condições ruins removidas; gasta a carga."""
    from app.engine import condicoes as cond
    from app.engine import usos

    motivo = bloqueio(world, sheet, now)
    if motivo:
        return [motivo], False
    usos.gastar(world, sheet, USO_MISSAO, 1, "missao")
    sheet.pop("cargaPoco", None)
    vida_max = int(world.get("vidaMax") or world.get("vida") or 1)
    world["vida"] = vida_max
    pe_max = int(world.get("peMax") or world.get("energiaMax") or sheet.get("peMax") or 0)
    if pe_max:
        world["pe"] = world["energia"] = pe_max
    removidas = [c for c in cond.ativas(world) if c not in CONDICOES_QUE_FICAM]
    for cid in removidas:
        cond.remover(world, cid)
    nomes = f" Some: {', '.join(cond.nome(c) for c in removidas)}." if removidas else ""
    pe = f", PE {pe_max}/{pe_max}" if pe_max else ""
    return [f"🕳️ Restauração do Poço: Vida {vida_max}/{vida_max}{pe}.{nomes}"], True


def publico(world: dict, sheet: dict | None, em_combate: bool, now: int | None = None) -> dict | None:
    """Resumo para a tela do jogo (world["chamado"]): a faixa "Chamado do Poço 1/3" e o chip."""
    if not isinstance(sheet, dict) or world.get("pvp") or world.get("treino"):
        return None
    p = painel(sheet, now)
    pode = not bloqueio(world, sheet, now)
    return {"feitos": p["feitos"], "total": p["total"], "carga": bool(p["carga"]), "podeRestaurar": pode,
            "sugerirRestaurar": pode and (em_combate or int(world.get("vida") or 0) < int(world.get("vidaMax") or 0))}
