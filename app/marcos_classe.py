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

Fase C3: as faixas A e S ganham os marcos de 11, 14 e 20, com os mesmos tipos e bônus pequenos (+1 ou +2,
crítico no 19 ou no 18). Os tetos de ataque, CA e CD do nível continuam valendo. Como tudo sai do nível da
ficha, a ficha antiga recebe os marcos novos sem migração.
"""

from __future__ import annotations

TIPOS = ("ataque", "dano_arma", "critico", "ca", "salvaguarda", "pericia", "cd_tecnica", "dano_tecnica", "cura_tecnica")
NIVEIS = (5, 9, 11, 14, 20)
# O crítico de marco nunca fica abaixo disto.
CRITICO_PISO = 18


def _m(nivel: int, nome: str, descricao: str, tipo: str, valor: int, alvos: tuple[str, ...] = ()) -> dict:
    return {"nivel": nivel, "nome": nome, "descricao": descricao,
            "efeito": {"tipo": tipo, "valor": valor, **({"alvos": list(alvos)} if alvos else {})}}


MARCOS_CLASSE: dict[str, list[dict]] = {
    "espadachim": [
        _m(5, "Pés Firmes", "+2 em Atletismo e Acrobacia.", "pericia", 2, ("atletismo", "acrobacia")),
        _m(9, "Corte Decisivo", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
        _m(11, "Leitura de Duelo", "+2 em Intuição e Percepção.", "pericia", 2, ("intuicao", "percepcao")),
        _m(14, "Fio Afiado", "Crítico com arma no 19 ou 20.", "critico", 19),
        _m(20, "Mestre do Duelo", "+1 nos ataques com arma.", "ataque", 1),
    ],
    "furioso": [
        _m(5, "Instinto da Fera", "+2 em Percepção e Sobrevivência.", "pericia", 2, ("percepcao", "sobrevivencia")),
        _m(9, "Fúria Afiada", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
        _m(11, "Fúria Que Resiste", "+1 nas salvaguardas de Força e Vigor.", "salvaguarda", 1, ("forca", "vigor")),
        _m(14, "Golpe Esmagador Maior", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
        _m(20, "Rugido Final", "Crítico com arma no 18, 19 ou 20.", "critico", 18),
    ],
    "punho_de_aura": [
        _m(5, "Punho Firme", "+2 no dano de cada acerto com arma ou desarmado.", "dano_arma", 2),
        _m(9, "Punho Certeiro", "+1 nos ataques com arma ou desarmado.", "ataque", 1),
        _m(11, "Pele de Aura", "+1 na CA.", "ca", 1),
        _m(14, "Mãos Pesadas", "+2 no dano de cada acerto com arma ou desarmado.", "dano_arma", 2),
        _m(20, "Corpo Desperto", "+1 em todas as salvaguardas.", "salvaguarda", 1),
    ],
    "sombra": [
        _m(5, "Esquiva Ligeira", "+1 na CA.", "ca", 1),
        _m(9, "Corte Preciso", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
        _m(11, "Golpe Pelas Costas", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
        _m(14, "Fuga Limpa", "+1 na salvaguarda de Agilidade.", "salvaguarda", 1, ("agilidade",)),
        _m(20, "Silêncio Mortal", "Crítico com arma no 18, 19 ou 20.", "critico", 18),
    ],
    "cacador": [
        _m(5, "Mira Firme", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
        _m(9, "Couro de Trilha", "+1 na CA.", "ca", 1),
        _m(11, "Pele Curtida", "+1 na CA.", "ca", 1),
        _m(14, "Rastro Frio", "+2 em Sobrevivência e Percepção.", "pericia", 2, ("sobrevivencia", "percepcao")),
        _m(20, "Último Disparo", "+1 nos ataques com arma.", "ataque", 1),
    ],
    "sentinela": [
        _m(5, "Escudo Firme", "+1 na CA.", "ca", 1),
        _m(9, "Muralha Viva", "+2 em Atletismo e Percepção.", "pericia", 2, ("atletismo", "percepcao")),
        _m(11, "Vigília Atenta", "+2 em Atletismo e Intuição.", "pericia", 2, ("atletismo", "intuicao")),
        _m(14, "Resposta Firme", "+1 em todas as salvaguardas.", "salvaguarda", 1),
        _m(20, "Bastião", "+1 na CA.", "ca", 1),
    ],
    "exorcista": [
        _m(5, "Selo Cortante", "+3 no dano das técnicas de ataque e de área.", "dano_tecnica", 3),
        _m(9, "Expulsão Dura", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
        _m(11, "Espírito Blindado", "+1 nas salvaguardas de Essência e Percepção.", "salvaguarda", 1, ("essencia", "percepcao")),
        _m(14, "Selo Profundo", "+1 na CD das técnicas.", "cd_tecnica", 1),
        _m(20, "Rito Final", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
    ],
    "grimorista": [
        _m(5, "Fórmula Densa", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
        _m(9, "Assinatura Arcana", "+1 na CD das técnicas.", "cd_tecnica", 1),
        _m(11, "Biblioteca Interior", "+2 em Arcano e História.", "pericia", 2, ("arcano", "historia")),
        _m(14, "Escudo de Runas", "+1 na CA.", "ca", 1),
        _m(20, "Grimório Vivo", "+1 na CD das técnicas.", "cd_tecnica", 1),
    ],
    "alquimista": [
        _m(5, "Reação Violenta", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
        _m(9, "Catalisador Instável", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
        _m(11, "Proporção Exata", "+1 na CD das técnicas.", "cd_tecnica", 1),
        _m(14, "Pele de Mercúrio", "+1 na CA.", "ca", 1),
        _m(20, "Grande Obra", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
    ],
    "desperto": [
        _m(5, "Dom Estável", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
        _m(9, "Transbordar", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
        _m(11, "Mente Ancorada", "+1 em todas as salvaguardas.", "salvaguarda", 1),
        _m(14, "Dom Afinado", "+1 na CD das técnicas.", "cd_tecnica", 1),
        _m(20, "Despertar Pleno", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
    ],
    "invocador": [
        _m(5, "Laço Firme", "+1 na CD das técnicas.", "cd_tecnica", 1),
        _m(9, "Eco do Chamado", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
        _m(11, "Chamado Forte", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
        _m(14, "Presença Guardiã", "+1 na CA.", "ca", 1),
        _m(20, "Laço Eterno", "+1 em todas as salvaguardas.", "salvaguarda", 1),
    ],
    "devoto": [
        _m(5, "Chama da Fé", "+3 no dano das técnicas de ataque e de área.", "dano_tecnica", 3),
        _m(9, "Convicção Inabalável", "+1 em todas as salvaguardas.", "salvaguarda", 1),
        _m(11, "Palavra Sagrada", "+1 na CD das técnicas.", "cd_tecnica", 1),
        _m(14, "Juízo", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
        _m(20, "Fé Que Protege", "+1 na CA.", "ca", 1),
    ],
    "idolo": [
        _m(5, "Voz Que Comanda", "+1 na CD das técnicas.", "cd_tecnica", 1),
        _m(9, "Palco Aberto", "+2 em Persuasão, Atuação e Enganação.", "pericia", 2, ("persuasao", "atuacao", "enganacao")),
        _m(11, "Nervos de Palco", "+1 na salvaguarda de Essência.", "salvaguarda", 1, ("essencia",)),
        _m(14, "Refrão Cortante", "+2 no dano das técnicas de ataque e de área.", "dano_tecnica", 2),
        _m(20, "Ovação", "+1 na CD das técnicas.", "cd_tecnica", 1),
    ],
    "cozinheiro_de_batalha": [
        _m(5, "Tempero Certo", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
        _m(9, "Panela Pesada", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
        _m(11, "Avental de Couro Grosso", "+1 na CA.", "ca", 1),
        _m(14, "Faca Afiada", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
        _m(20, "Chef de Guerra", "+1 nos ataques com arma.", "ataque", 1),
    ],
    "artifice": [
        _m(5, "Ferramenta Ajustada", "+2 no dano de cada acerto com arma.", "dano_arma", 2),
        _m(9, "Blindagem de Oficina", "+1 na CA.", "ca", 1),
        _m(11, "Placa Extra", "+1 na CA.", "ca", 1),
        _m(14, "Olho de Oficina", "+2 em Investigação e Arcano.", "pericia", 2, ("investigacao", "arcano")),
        _m(20, "Obra-Prima", "Crítico com arma no 19 ou 20.", "critico", 19),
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
    melhor, nome = atual, ""
    for item in ativos(sheet):
        valor = max(CRITICO_PISO, int(item["efeito"]["valor"]))
        if item["efeito"]["tipo"] == "critico" and valor < melhor:
            melhor, nome = valor, item["nome"].lower()
    return melhor, nome
