"""Marcos de classe nos níveis 5 e 9 (plano de progressão, faixas C e B).

Cada classe ganha um marco no nível 5 e outro no 9. Cada marco é **uma linha de efeito que o
motor aplica** (o servidor é o juiz), sempre de um destes tipos:

- ``ataque``: soma no teste de ataque com arma (respeita o teto de bônus de ataque do nível).
- ``dano_arma``: soma no dano de cada acerto com arma.
- ``critico``: crítico com arma a partir do valor indicado no d20.
- ``ca``: soma na CA (respeita o teto de CA do nível).
- ``salvaguarda``: soma nas salvaguardas (todas, ou só as dos atributos listados).
- ``pericia``: soma nos testes das perícias listadas.
- ``cd_tecnica``: soma na CD das técnicas (respeita o teto de CD do nível).
- ``dano_tecnica``: soma no dano das técnicas de ataque e de área.
- ``cura_tecnica``: soma na cura das técnicas de cura.

Os marcos de 11, 14 e 20 ficam para a fase das faixas A e S.
"""

from __future__ import annotations

TIPOS = ("ataque", "dano_arma", "critico", "ca", "salvaguarda", "pericia", "cd_tecnica", "dano_tecnica", "cura_tecnica")
NIVEIS = (5, 9)


def _m(nivel: int, nome: str, descricao: str, tipo: str, valor: int, alvos: tuple[str, ...] = ()) -> dict:
    return {"nivel": nivel, "nome": nome, "descricao": descricao,
            "efeito": {"tipo": tipo, "valor": valor, **({"alvos": list(alvos)} if alvos else {})}}


MARCOS_CLASSE: dict[str, list[dict]] = {
    "espadachim": [
        _m(5, "Postura de Duelo", "+1 nos ataques com arma.", "ataque", 1),
        _m(9, "Corte Decisivo", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
    ],
    "furioso": [
        _m(5, "Couro Calejado", "+1 na CA.", "ca", 1),
        _m(9, "Golpe Brutal", "Crítico com arma no 19 ou 20.", "critico", 19),
    ],
    "punho_de_aura": [
        _m(5, "Corpo Treinado", "+1 em todas as salvaguardas.", "salvaguarda", 1),
        _m(9, "Punho Certeiro", "+1 nos ataques com arma ou desarmado.", "ataque", 1),
    ],
    "sombra": [
        _m(5, "Passos Leves", "+2 em Furtividade e Acrobacia.", "pericia", 2, ("furtividade", "acrobacia")),
        _m(9, "Lâmina Paciente", "Crítico com arma no 19 ou 20.", "critico", 19),
    ],
    "cacador": [
        _m(5, "Mira Firme", "+1 nos ataques com arma.", "ataque", 1),
        _m(9, "Rastro Frio", "+2 em Sobrevivência e Percepção.", "pericia", 2, ("sobrevivencia", "percepcao")),
    ],
    "sentinela": [
        _m(5, "Escudo Firme", "+1 em todas as salvaguardas.", "salvaguarda", 1),
        _m(9, "Muralha Viva", "+1 na CA.", "ca", 1),
    ],
    "exorcista": [
        _m(5, "Selo Apertado", "+1 na CD das técnicas.", "cd_tecnica", 1),
        _m(9, "Expulsão Dura", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
    ],
    "grimorista": [
        _m(5, "Fórmula Densa", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
        _m(9, "Assinatura Arcana", "+1 na CD das técnicas.", "cd_tecnica", 1),
    ],
    "alquimista": [
        _m(5, "Reagente Puro", "+2 na cura das técnicas de cura.", "cura_tecnica", 2),
        _m(9, "Catalisador Instável", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
    ],
    "desperto": [
        _m(5, "Dom Estável", "+1 na CD das técnicas.", "cd_tecnica", 1),
        _m(9, "Transbordar", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
    ],
    "invocador": [
        _m(5, "Laço Firme", "+1 na CD das técnicas.", "cd_tecnica", 1),
        _m(9, "Presença Guardiã", "+1 na CA.", "ca", 1),
    ],
    "devoto": [
        _m(5, "Mão Que Ampara", "+2 na cura das técnicas de cura.", "cura_tecnica", 2),
        _m(9, "Convicção Inabalável", "+1 em todas as salvaguardas.", "salvaguarda", 1),
    ],
    "idolo": [
        _m(5, "Voz Que Comanda", "+1 na CD das técnicas.", "cd_tecnica", 1),
        _m(9, "Palco Aberto", "+2 em Persuasão, Atuação e Enganação.", "pericia", 2, ("persuasao", "atuacao", "enganacao")),
    ],
    "cozinheiro_de_batalha": [
        _m(5, "Tempero Certo", "+2 na cura das técnicas de cura.", "cura_tecnica", 2),
        _m(9, "Panela Pesada", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
    ],
    "artifice": [
        _m(5, "Ferramenta Ajustada", "+1 nos ataques com arma.", "ataque", 1),
        _m(9, "Blindagem de Oficina", "+1 na CA.", "ca", 1),
    ],
}


def marcos_da_classe(class_id: str) -> list[dict]:
    return [dict(item) for item in MARCOS_CLASSE.get(class_id, [])]


def ativos(sheet: dict | None) -> list[dict]:
    """Marcos que a ficha já alcançou pelo nível."""
    sheet = sheet or {}
    level = int(sheet.get("nivel") or 1)
    return [item for item in MARCOS_CLASSE.get(str(sheet.get("classeId") or ""), []) if level >= item["nivel"]]


def bonus(sheet: dict | None, tipo: str, *, alvo: str = "") -> tuple[int, list[str]]:
    """Soma dos marcos ativos de um tipo. ``alvo`` é a perícia ou o atributo da salvaguarda."""
    total = 0
    notas: list[str] = []
    for item in ativos(sheet):
        efeito = item["efeito"]
        if efeito["tipo"] != tipo:
            continue
        alvos = efeito.get("alvos")
        if alvos and alvo not in alvos:
            continue
        total += int(efeito["valor"])
        notas.append(f"{item['nome'].lower()} +{efeito['valor']}")
    return total, notas


def critico_minimo(sheet: dict | None, atual: int) -> tuple[int, str]:
    """Menor valor do d20 que é crítico com arma, levando os marcos em conta."""
    for item in ativos(sheet):
        if item["efeito"]["tipo"] == "critico" and int(item["efeito"]["valor"]) < atual:
            return int(item["efeito"]["valor"]), item["nome"].lower()
    return atual, ""
