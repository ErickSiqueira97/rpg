"""Lojas e comerciantes (E3): ofertas por categoria, preço e moeda definidos só aqui.

Uma oferta liga um item do catálogo (ou um serviço, como a Casa) a um preço numa moeda.
Cada comerciante tem a própria lista de ofertas (pronto para mercadores por região).
O cliente só envia o id da oferta; preço, moeda, limite e requisitos são do servidor.

Preços: 1 Runa equivale a 1 peça de ouro do SRD 5.2 (a Poção de Cura custa 50 nos dois).
"""

from __future__ import annotations

from app.items import ITEMS, raridade

CATEGORIAS_LOJA = {
    "arsenal": "Arsenal",
    "armaduras": "Armaduras",
    "alquimia": "Alquimia",
    "materiais": "Materiais",
    "conhecimento": "Conhecimento",
    "cosmeticos": "Cosméticos",
    "reliquias": "Relíquias",
    "especiais": "Especiais",
}

# Categoria do item -> seção da loja.
_SECAO = {
    "arma": "arsenal", "escudo": "arsenal", "armadura": "armaduras", "acessorio": "armaduras",
    "consumivel": "alquimia", "material": "materiais", "livro": "conhecimento",
    "cosmetico": "cosmeticos", "reliquia": "reliquias", "especial": "especiais",
}

SERVICOS = {
    "casa": {
        "nome": "Casa", "descricao": "Um teto próprio no Porto de Véspera: descanso longo seguro e um baú para guardar itens.",
        "efeito": "casa", "limite": 1,
    },
}


def _oferta(item_id: str, preco: int, moeda: str = "runas", **extra) -> dict:
    return {"id": item_id, "itemId": item_id, "preco": int(preco), "moeda": moeda, **extra}


def _servico(servico_id: str, preco: int, moeda: str = "runas") -> dict:
    return {"id": servico_id, "servicoId": servico_id, "preco": int(preco), "moeda": moeda}


# Preços do SRD 5.2 (em po) para as armas e o escudo; poções e casa como já eram.
_ARSENAL_PORTO = [
    _oferta("adaga", 2), _oferta("bordao", 1), _oferta("maca", 5), _oferta("espada_curta", 10),
    _oferta("espada_longa", 15), _oferta("rapieira", 25), _oferta("machado_grande", 30),
    _oferta("arco_curto", 25), _oferta("arco_longo", 50), _oferta("besta_leve", 25),
    _oferta("besta_pesada", 50), _oferta("broquel", 10),
]
# Armaduras pelo preço do SRD 5.2; peças mágicas incomuns na faixa de preço do SRD.
_ARMADURAS_PORTO = [
    _oferta("couro", 10), _oferta("couro_batido", 45), _oferta("gibao_peles", 10), _oferta("camisao_malha", 50),
    _oferta("peitoral_aco", 400), _oferta("meia_armadura", 750), _oferta("cota_malha", 75), _oferta("placas", 1500),
    _oferta("manto_protecao", 400), _oferta("botas_elficas", 400), _oferta("luvas_ladrao", 400),
]
# Conjunto Vigia da Névoa: peças raras pela identidade, com efeitos modestos (+1).
_RELIQUIAS_PORTO = [
    _oferta("elmo_vigia", 250), _oferta("couraca_vigia", 300), _oferta("luvas_vigia", 250),
    _oferta("botas_vigia", 250), _oferta("manto_vigia", 250), _oferta("broquel_vigia", 150),
]
def _conhecimento() -> list[dict]:
    # Preço na faixa dos pergaminhos de magia do SRD: círculo 1 = 100, círculo 2 = 250.
    from app.techniques import TECNICAS

    return [_oferta("pergaminho_" + t["id"], 100 if t["circulo"] <= 1 else 250)
            for t in TECNICAS.values() if t["fonte"] == "pergaminho"]


_ALQUIMIA = [_oferta("pocao_cura", 50), _oferta("pocao_maior", 200), _oferta("tonico", 50), _oferta("elixir_furia", 80)]

COMERCIANTES = {
    "porto_vespera": {
        "id": "porto_vespera", "nome": "Loja do Porto", "regiao": "Porto de Véspera",
        "ofertas": _ARSENAL_PORTO + _ARMADURAS_PORTO + _RELIQUIAS_PORTO + _ALQUIMIA + _conhecimento() + [_servico("casa", 100)],
    },
}
COMERCIANTE_PADRAO = "porto_vespera"


def validar_ofertas() -> list[str]:
    erros = []
    for comerciante in COMERCIANTES.values():
        vistos = set()
        for oferta in comerciante["ofertas"]:
            if oferta["id"] in vistos:
                erros.append(f"{comerciante['id']}: oferta repetida {oferta['id']}")
            vistos.add(oferta["id"])
            if oferta["preco"] <= 0:
                erros.append(f"{oferta['id']}: preço inválido")
            if oferta.get("servicoId"):
                if oferta["servicoId"] not in SERVICOS:
                    erros.append(f"{oferta['id']}: serviço desconhecido")
                continue
            item = ITEMS.get(oferta.get("itemId") or "")
            if item is None:
                erros.append(f"{oferta['id']}: item fora do catálogo")
                continue
            # Diamantes só para cosméticos; cosméticos só por Diamantes.
            if (item["categoria"] == "cosmetico") != (oferta["moeda"] == "diamantes"):
                erros.append(f"{oferta['id']}: moeda incompatível com a categoria")
    return erros


_ERROS = validar_ofertas()
if _ERROS:
    raise ValueError("Ofertas inválidas: " + "; ".join(_ERROS))


def oferta(comerciante_id: str, oferta_id: str) -> dict | None:
    comerciante = COMERCIANTES.get(comerciante_id)
    if not comerciante:
        return None
    return next((dict(item) for item in comerciante["ofertas"] if item["id"] == oferta_id), None)


def descrever_oferta(item: dict) -> dict:
    if item.get("servicoId"):
        servico = SERVICOS[item["servicoId"]]
        return {**item, "nome": servico["nome"], "descricao": servico["descricao"], "secao": "especiais",
                "categoria": "servico", "categoriaNome": "Serviço", "raridade": "", "raridadeNome": "", "detalhes": []}
    definicao = ITEMS[item["itemId"]]
    rar = raridade(item["itemId"])
    mecanica = definicao.get("mecanica") or {}
    detalhes = []
    if mecanica.get("dado"):
        dado = f"d{mecanica['dado']}" + (f"/d{mecanica['dadoVersatil']}" if mecanica.get("dadoVersatil") else "")
        detalhes.append(f"{dado} {mecanica.get('tipoDano', '')}".strip())
    nomes_prop = {"acuidade": "acuidade", "leve": "leve", "arremesso": "arremesso", "versatil": "versátil",
                  "duas_maos": "duas mãos", "pesada": "pesada", "municao": "munição"}
    if mecanica.get("propriedades"):
        detalhes.append(", ".join(nomes_prop.get(p, p) for p in mecanica["propriedades"]))
    if mecanica.get("bonusCA"):
        detalhes.append(f"+{mecanica['bonusCA']} CA")
    if mecanica.get("caBase"):
        agi = mecanica.get("agiMax")
        agi_txt = "" if agi == 0 else (" + Agilidade" if agi is None else f" + Agilidade (máx. +{agi})")
        detalhes.append(f"CA {mecanica['caBase']}{agi_txt} · armadura {mecanica['tipoArmadura'].replace('media', 'média')}")
        if mecanica.get("forcaMin"):
            detalhes.append(f"exige Força {mecanica['forcaMin']}")
    from app.engine.effects import descrever_efeito

    detalhes.extend(descrever_efeito(e) for e in mecanica.get("efeitos") or [])
    if mecanica.get("conjunto"):
        from app.engine.equipment import CONJUNTOS

        detalhes.append(f"peça do conjunto {CONJUNTOS[mecanica['conjunto']]['nome']}")
    if mecanica.get("ensina"):
        from app.techniques import TECNICAS, publica

        info = publica(TECNICAS[mecanica["ensina"]])
        detalhes.append(f"ensina {info['nome']} ({info['viaNome']}, círculo {info['circulo']}): {info['efeito']}")
    if mecanica.get("slot") == "distancia":
        detalhes.append("arma à distância")
    secao = "reliquias" if mecanica.get("conjunto") else _SECAO[definicao["categoria"]]
    return {
        **item, "nome": definicao["nome"], "descricao": definicao["descricao"], "secao": secao,
        "categoria": definicao["categoria"], "raridade": rar["id"], "raridadeNome": rar["nome"], "detalhes": detalhes,
    }


def vitrine(comerciante_id: str = COMERCIANTE_PADRAO) -> dict:
    """Ofertas agrupadas por seção, só as seções que têm algo à venda (nada simulado)."""
    comerciante = COMERCIANTES[comerciante_id]
    secoes = []
    for secao_id, nome in CATEGORIAS_LOJA.items():
        itens = [descrever_oferta(item) for item in comerciante["ofertas"]]
        itens = [item for item in itens if item["secao"] == secao_id]
        if itens:
            secoes.append({"id": secao_id, "nome": nome, "ofertas": itens})
    return {"id": comerciante["id"], "nome": comerciante["nome"], "regiao": comerciante["regiao"], "secoes": secoes}


def comprar(satchel: dict, comerciante_id: str, oferta_id: str, capacidade: int | None = None) -> dict:
    """Aplica a compra na mochila (que chega com `runas` = saldo). Não grava: quem chama grava."""
    item = oferta(comerciante_id, str(oferta_id or ""))
    if item is None:
        return {"ok": False, "linhas": ["Esse comerciante não vende isso."]}
    if item["moeda"] != "runas":
        return {"ok": False, "linhas": ["Essa oferta é paga em Diamantes."]}
    preco = item["preco"]
    saldo = int(satchel.get("runas") or 0)
    if item.get("servicoId"):
        servico = SERVICOS[item["servicoId"]]
        if servico["efeito"] == "casa" and satchel.get("casa"):
            return {"ok": False, "linhas": ["Você já tem uma casa."]}
    elif capacidade is not None and len(satchel.get("inventario") or []) + 1 > capacidade:
        return {"ok": False, "linhas": ["Não cabe mais nada na mochila."]}
    if saldo < preco:
        return {"ok": False, "linhas": [f"Faltam Runas ({saldo}/{preco})."]}
    satchel["runas"] = saldo - preco
    if item.get("servicoId"):
        satchel["casa"] = True
        nome = SERVICOS[item["servicoId"]]["nome"]
        linhas = [f"Compra: {nome} por {preco} Runas.", "A casa é um descanso longo seguro e tem um baú para guardar itens."]
    else:
        nome = ITEMS[item["itemId"]]["nome"]
        satchel["inventario"] = list(satchel.get("inventario") or []) + [nome]
        linhas = [f"Compra: {nome} por {preco} Runas.", f"{nome} foi para a mochila."]
    return {"ok": True, "linhas": linhas, "itemId": item["id"], "motivo": linhas[0]}
