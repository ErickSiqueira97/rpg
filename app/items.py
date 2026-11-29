"""Catálogo universal de itens (definições) e as seis raridades.

Definição ≠ posse: aqui fica só o que um item É (id permanente, nome, categoria,
raridade, dados mecânicos). Quem tem o quê fica na mochila da ficha.

Regras deste catálogo:
- Ids são permanentes: nunca renomear nem reaproveitar um id.
- Raridade NÃO multiplica poder. Ela registra como o item se obtém, sua história e
  seu lugar na coleção. Todo número mecânico vem de `mecanica` e é validado aqui.
- Os itens atuais (armas do SRD, broquel, poções da loja) foram migrados com os
  mesmos ids e efeitos; o nome exibido na mochila continua o mesmo de antes.
"""

from __future__ import annotations

from app.engine.equipment import ALIASES, EQUIPMENT, item_id as equipment_id

RARIDADES = (
    {"id": "comum", "nome": "Comum", "ordem": 1},
    {"id": "incomum", "nome": "Incomum", "ordem": 2},
    {"id": "raro", "nome": "Raro", "ordem": 3},
    {"id": "epico", "nome": "Épico", "ordem": 4},
    {"id": "lendario", "nome": "Lendário", "ordem": 5},
    {"id": "mitico", "nome": "Mítico", "ordem": 6},
)
RARIDADE_IDS = tuple(item["id"] for item in RARIDADES)

CATEGORIAS = {
    "arma": "Arma",
    "armadura": "Armadura",
    "escudo": "Escudo",
    "acessorio": "Acessório",
    "consumivel": "Consumível",
    "material": "Material",
    "livro": "Livro ou pergaminho",
    "cosmetico": "Cosmético",
    "reliquia": "Relíquia",
    "especial": "Especial ou de missão",
}

# Campos mecânicos aceitos por categoria. Qualquer outro campo é erro de catálogo:
# descrição textual não vira efeito; só o que o motor já sabe aplicar.
CAMPOS_MECANICOS = {
    "arma": {"slot", "categoria", "dado", "dadoVersatil", "tipoDano", "propriedades"},
    "escudo": {"slot", "bonusCA", "conjunto"},
    "armadura": {"slot", "tipoArmadura", "caBase", "agiMax", "forcaMin", "efeitos", "conjunto"},
    "acessorio": {"slot", "efeitos", "conjunto"},
    "consumivel": {"cura", "colateral"},
    "livro": {"ensina"},
    "especial": set(),
    "cosmetico": set(),
}

# Itens que não vêm do equipamento do motor.
_EXTRAS = {
    "pocao_cura": {
        "nome": "Poção de Cura", "categoria": "consumivel", "raridade": "comum", "empilhavel": True,
        "descricao": "Restaura 2d4 + 2 de vida.", "origem": ["loja"],
        "mecanica": {"cura": [2, 4, 2], "colateral": ""},
    },
    "pocao_maior": {
        "nome": "Poção de Cura Maior", "categoria": "consumivel", "raridade": "incomum", "empilhavel": True,
        "descricao": "Restaura 4d4 + 4 de vida.", "origem": ["loja"],
        "mecanica": {"cura": [4, 4, 4], "colateral": ""},
    },
    "tonico": {
        "nome": "Tônico Instável", "categoria": "consumivel", "raridade": "comum", "empilhavel": True,
        "descricao": "Restaura 4d4 + 4 de vida, mas pode envenenar quem usa.", "origem": ["loja"],
        "mecanica": {"cura": [4, 4, 4], "colateral": "veneno"},
    },
    "elixir_furia": {
        "nome": "Elixir de Fúria", "categoria": "consumivel", "raridade": "incomum", "empilhavel": True,
        "descricao": "+1d4 de dano corpo a corpo por um tempo, com risco de efeito colateral.", "origem": ["loja"],
        "mecanica": {"cura": None, "colateral": "furia"},
    },
    "pertence_pessoal": {
        "nome": "um pertence pessoal", "categoria": "especial", "raridade": "comum", "empilhavel": False,
        "descricao": "Lembrança que acompanha o personagem desde a criação. Sem efeito mecânico.", "origem": ["criacao"],
        "mecanica": {},
    },
}

_DESCRICOES_ARMAS = {
    "arma": "Arma corpo a corpo do SRD 5.2.",
    "distancia": "Arma à distância do SRD 5.2.",
    "escudo": "Escudo leve: soma à CA quando equipado.",
}
_DESCRICOES_EXTRAS = {
    "manto_protecao": ("incomum", "Manto encantado do SRD 5.2: protege o corpo e a vontade."),
    "botas_elficas": ("incomum", "Botas do SRD 5.2 que abafam os passos."),
    "luvas_ladrao": ("incomum", "Luvas do SRD 5.2 que deixam os dedos leves."),
    "anel_resistencia_fogo": ("raro", "Anel do SRD 5.2 que protege do fogo."),
}
_CAMPOS_MOTOR = ("slot", "categoria", "dado", "dadoVersatil", "tipoDano", "propriedades", "bonusCA",
                 "tipoArmadura", "caBase", "agiMax", "forcaMin", "efeitos", "conjunto")


def _from_equipment(entry: dict) -> dict:
    slot = entry["slot"]
    mecanica = {key: entry[key] for key in _CAMPOS_MOTOR if key in entry}
    if slot in {"arma", "distancia"}:
        categoria, descricao, rar = "arma", _DESCRICOES_ARMAS[slot], "comum"
    elif slot == "escudo":
        categoria, descricao, rar = "escudo", _DESCRICOES_ARMAS[slot], "comum"
    elif slot == "acessorio":
        rar, descricao = _DESCRICOES_EXTRAS.get(entry["id"], ("comum", "Acessório."))
        categoria = "acessorio"
    else:
        categoria = "armadura"
        if slot == "armadura":
            rar, descricao = "comum", f"Armadura {entry['tipoArmadura']} do SRD 5.2."
        else:
            rar, descricao = _DESCRICOES_EXTRAS.get(entry["id"], ("comum", "Peça de armadura."))
    if entry.get("conjunto"):
        from app.engine.equipment import CONJUNTOS

        rar = "raro"  # raridade marca a identidade da coleção, não multiplica números
        descricao = f"Peça do conjunto {CONJUNTOS[entry['conjunto']]['nome']}."
    return {
        "nome": entry["nome"],
        "categoria": categoria,
        "raridade": rar,
        "empilhavel": False,
        "descricao": descricao,
        "origem": ["kit", "loja"],
        "mecanica": mecanica,
    }


def _pergaminhos() -> dict:
    """Um pergaminho por técnica de fonte "pergaminho": estudar = descobrir (não é aprender)."""
    from app.techniques import TECNICAS

    saida = {}
    for tecnica in TECNICAS.values():
        if tecnica["fonte"] != "pergaminho":
            continue
        key = "pergaminho_" + tecnica["id"]
        saida[key] = {
            "id": key, "nome": f"Pergaminho: {tecnica['nome']}", "categoria": "livro",
            "raridade": "incomum" if tecnica["circulo"] <= 1 else "raro", "empilhavel": False,
            "descricao": "Estudar revela a técnica. Aprender exige a mesma Via e o círculo permitido pelo nível.",
            "origem": ["loja", "recompensa"], "mecanica": {"ensina": tecnica["id"]},
        }
    return saida


def _build() -> dict:
    catalog = {}
    for key, entry in EQUIPMENT.items():
        catalog[key] = {"id": key, **_from_equipment(entry)}
    for key, entry in _EXTRAS.items():
        catalog[key] = {"id": key, **entry}
    catalog.update(_pergaminhos())
    return catalog


ITEMS = _build()
_POR_NOME = {" ".join(item["nome"].casefold().split()): key for key, item in ITEMS.items()}


def validar_catalogo(catalog: dict | None = None) -> list[str]:
    """Erros do catálogo (lista vazia = válido). Rodado nos testes e na carga do módulo."""
    erros = []
    for key, item in (catalog or ITEMS).items():
        if item.get("id") != key:
            erros.append(f"{key}: id diferente da chave")
        if item.get("raridade") not in RARIDADE_IDS:
            erros.append(f"{key}: raridade inválida")
        categoria = item.get("categoria")
        if categoria not in CATEGORIAS:
            erros.append(f"{key}: categoria inválida")
            continue
        permitidos = CAMPOS_MECANICOS.get(categoria)
        if permitidos is None:
            erros.append(f"{key}: categoria {categoria} ainda sem efeitos no motor")
            continue
        extras = set(item.get("mecanica") or {}) - permitidos
        if extras:
            erros.append(f"{key}: campos mecânicos sem regra no motor: {sorted(extras)}")
        from app.engine.effects import validar_efeito

        for efeito in (item.get("mecanica") or {}).get("efeitos") or []:
            erros.extend(f"{key}: {erro}" for erro in validar_efeito(efeito))
        conjunto = (item.get("mecanica") or {}).get("conjunto")
        if conjunto:
            from app.engine.equipment import CONJUNTOS

            if conjunto not in CONJUNTOS:
                erros.append(f"{key}: conjunto desconhecido")
    from app.engine.equipment import CONJUNTOS, pecas_do_conjunto

    for conjunto_id, conjunto in CONJUNTOS.items():
        slots = [peca["slot"] for peca in pecas_do_conjunto(conjunto_id)]
        if len(slots) != len(set(slots)):
            erros.append(f"conjunto {conjunto_id}: duas peças no mesmo espaço")
        for limiar, efeitos in conjunto["bonus"].items():
            if limiar > len(slots):
                erros.append(f"conjunto {conjunto_id}: bônus de {limiar} peças, mas o conjunto tem {len(slots)}")
            for efeito in efeitos:
                erros.extend(f"conjunto {conjunto_id}: {erro}" for erro in validar_efeito(efeito))
        if not str(item.get("nome") or "").strip():
            erros.append(f"{key}: sem nome")
    return erros


_ERROS = validar_catalogo()
if _ERROS:  # catálogo inválido não sobe
    raise ValueError("Catálogo de itens inválido: " + "; ".join(_ERROS))


def item_por_id(key: str) -> dict | None:
    item = ITEMS.get(str(key or ""))
    return dict(item) if item else None


def id_por_nome(nome: object) -> str:
    """Id permanente a partir do nome guardado na mochila (inclui apelidos antigos)."""
    texto = " ".join(str(nome or "").casefold().split())
    return _POR_NOME.get(texto) or equipment_id(texto) or ""


def raridade(key: str) -> dict:
    rid = (ITEMS.get(key) or {}).get("raridade") or "comum"
    return next(item for item in RARIDADES if item["id"] == rid)


def descrever(nome: object) -> dict:
    """Ficha pública de um item da mochila; nomes sem cadastro viram item especial sem efeito."""
    key = id_por_nome(nome)
    item = ITEMS.get(key)
    if item is None:
        return {"id": "", "nome": str(nome), "categoria": "especial", "categoriaNome": CATEGORIAS["especial"],
                "raridade": "comum", "raridadeNome": "Comum", "descricao": "Item narrativo, sem efeito mecânico."}
    rar = raridade(key)
    return {
        "id": key, "nome": str(nome), "categoria": item["categoria"], "categoriaNome": CATEGORIAS[item["categoria"]],
        "raridade": rar["id"], "raridadeNome": rar["nome"], "descricao": item["descricao"],
    }


def catalogo_publico() -> dict:
    return {
        "raridades": [dict(item) for item in RARIDADES],
        "categorias": [{"id": key, "nome": nome} for key, nome in CATEGORIAS.items()],
        "itens": [
            {key: value for key, value in item.items()} | {"raridadeNome": raridade(item["id"])["nome"]}
            for item in ITEMS.values()
        ],
        # Nomes antigos que ainda podem estar nas mochilas (ex.: "uma lâmina gasta").
        "apelidos": {apelido: key for apelido, key in ALIASES.items() if key in ITEMS},
    }
