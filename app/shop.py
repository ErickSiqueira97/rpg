"""Lojas e comerciantes (E3): ofertas por categoria, preço e moeda definidos só aqui.

Uma oferta liga um item do catálogo (ou um serviço, como a Casa) a um preço numa moeda.
Cada comerciante tem a própria lista de ofertas (pronto para mercadores por região).
O cliente só envia o id da oferta; preço, moeda, limite e requisitos são do servidor.

Preços: 1 Runa equivale a 1 peça de ouro do SRD 5.2 (a Poção de Cura custa 50 nos dois).
"""

from __future__ import annotations

from app.items import ITEMS
from app.engine import itens_srd as _itens_srd
from app.engine import itens_srd_raros as _itens_raros
from app.engine import itens_srd_armas as _itens_armas
from app.engine import itens_srd_frascos as _itens_frascos
from app.engine import itens_srd_aventura as _itens_aventura
from app.engine.equipment import EQUIPMENT
from app.frases import frase

CATEGORIAS_LOJA = {
    "arsenal": "Arsenal",
    "armaduras": "Armaduras",
    "alquimia": "Alquimia",
    "materiais": "Materiais",
    "conhecimento": "Conhecimento",
    "cosmeticos": "Cosméticos",
    "reliquias": "Relíquias",
    "especiais": "Especiais",
    "aventura": "Aventura",
}

# Categoria do item -> seção da loja.
_SECAO = {
    "arma": "arsenal", "escudo": "arsenal", "armadura": "armaduras", "acessorio": "armaduras",
    "consumivel": "alquimia", "material": "materiais", "livro": "conhecimento",
    "cosmetico": "cosmeticos", "reliquia": "reliquias", "especial": "especiais",
    "ferramenta": "aventura", "aventura": "aventura",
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
    _oferta("espada_longa", 15), _oferta("rapieira", 25), _oferta("machado_grande", 30), _oferta("montante", 50),
    _oferta("arco_curto", 25), _oferta("arco_longo", 50), _oferta("besta_leve", 25),
    _oferta("besta_pesada", 50), _oferta("broquel", 10),
]
# SRD 5.2.1, Etapa 2, Parte A: as armas que faltavam, pelo custo do SRD em ouro (app/engine/itens_srd_armas.py).
_ARMAS_SRD = [_oferta(pid, preco) for pid, preco in _itens_armas.PRECOS.items()]
# Etapa 2, Parte B: frascos, antídoto e venenos (app/engine/itens_srd_frascos.py), na aba Alquimia.
_FRASCOS = [_oferta(pid, preco) for pid, preco in _itens_frascos.PRECOS.items()]
# Etapa 2, Parte C: ferramentas, focos, equipamento de aventura e venenos de copo, na aba Aventura.
_AVENTURA = [_oferta(pid, preco) for pid, preco in _itens_aventura.PRECOS.items()]
# Armaduras pelo preço do SRD 5.2; peças mágicas incomuns na faixa de preço do SRD.
_ARMADURAS_PORTO = [
    _oferta("couro", 10), _oferta("couro_batido", 45), _oferta("gibao_peles", 10), _oferta("camisao_malha", 50),
    _oferta("peitoral_aco", 400), _oferta("meia_armadura", 750), _oferta("cota_malha", 75), _oferta("placas", 1500),
    # Fase C7: as quatro armaduras do SRD que faltavam, pelo preço do SRD.
    _oferta("acolchoada", 5), _oferta("brunea", 50), _oferta("cota_aneis", 30), _oferta("talas", 200),
    _oferta("manto_protecao", 400), _oferta("botas_elficas", 400), _oferta("luvas_ladrao", 400),
]
# Conjunto Vigia da Névoa: peças raras pela identidade, com efeitos modestos (+1).
_VIGIA = {"elmo_vigia": 250, "couraca_vigia": 300, "luvas_vigia": 250, "botas_vigia": 250, "manto_vigia": 250, "broquel_vigia": 150}
# Conjuntos básicos (incomuns): armadura pelo preço do SRD da armadura equivalente + 40; escudo
# pelo do broquel + 40; as outras peças (efeito +1) custam 60.
_PRECO_ARMADURA_SRD = {("leve", 11): 10, ("leve", 12): 45, ("media", 12): 10, ("media", 13): 50, ("pesada", 16): 75}


def _preco_peca(peca: dict) -> int:
    if peca["id"] in _VIGIA:
        return _VIGIA[peca["id"]]
    if peca["slot"] == "armadura":
        return _PRECO_ARMADURA_SRD[(peca["tipoArmadura"], peca["caBase"])] + 40
    if peca["slot"] == "escudo":
        return 10 + 40
    return 60


def _conjuntos() -> list[dict]:
    from app.engine.equipment import CONJUNTOS, pecas_do_conjunto

    # Conjuntos que só vêm da história (soHistoria) ficam fora da loja.
    return [_oferta(peca["id"], _preco_peca(peca)) for conjunto_id, conjunto in CONJUNTOS.items()
            if not conjunto.get("soHistoria") for peca in pecas_do_conjunto(conjunto_id)]
def _conhecimento() -> list[dict]:
    # Uso único em missão (22/12/2026). Preço na faixa dos pergaminhos de magia do SRD: círculo 1 = 100, círculo 2 = 250.
    from app.techniques import TECNICAS

    return [_oferta("pergaminho_" + t["id"], 100 if t["circulo"] <= 1 else 250)
            for t in TECNICAS.values() if t["fonte"] == "pergaminho"]


_ALQUIMIA = [_oferta("pocao_cura", 50), _oferta("pocao_maior", 200), _oferta("tonico", 50), _oferta("elixir_furia", 80),
             # Etapa 4 do plano de poderes: poções por mundo e dois itens de efeito comprados com Runas.
             _oferta("agua_relento", 90), _oferta("tonico_tinta", 150), _oferta("elixir_bronze", 150),
             _oferta("saco_contador", 300), _oferta("mascara_cera", 400),
             # Fase C7: acessórios na faixa dos itens incomuns e raros do SRD, e os materiais da Forja do Preço
             # (um pouco mais baratos que as Runas que a forja cobra sem material).
             _oferta("anel_resistencia_frio", 600), _oferta("anel_resistencia_veneno", 600), _oferta("broche_anteparo", 400),
             _oferta("pingente_batedor", 300), _oferta("lente_relojoeiro", 300), _oferta("fita_da_promessa", 400),
             # SRD 5.2.1, Etapa 1, Parte 1: itens mágicos comuns e incomuns (app/engine/itens_srd.py).
             *(_oferta(pid, preco) for pid, preco in _itens_srd.PRECOS.items()),
             # Parte 2: os raros, menos os amaldiçoados (só por história).
             *(_oferta(pid, preco) for pid, preco in _itens_raros.precos(_itens_raros.montar(EQUIPMENT)).items()),
             *(_oferta(m, 15) for m in ("ferro_velho", "fio_de_cobre", "po_de_vidro", "cinza_assentada", "resina_aquarela", "areia_ampulheta"))]

COMERCIANTES = {
    "porto_vespera": {
        "id": "porto_vespera", "nome": "Loja do Porto", "regiao": "Porto de Véspera",
        "ofertas": _ARSENAL_PORTO + _ARMAS_SRD + _ARMADURAS_PORTO + _conjuntos() + _ALQUIMIA + _FRASCOS + _AVENTURA + _conhecimento() + [_servico("casa", 100)],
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
    from app.items import detalhar

    definicao = ITEMS[item["itemId"]]
    ficha = detalhar(definicao["nome"])
    detalhes = [f"{a['rotulo']} {a['valor']}" for a in ficha["atributos"]]
    if ficha["propriedades"]:
        detalhes.append(", ".join(ficha["propriedades"]).lower())
    detalhes.extend(ficha["efeitosTexto"])
    detalhes.extend(r for r in ficha["requisitos"] if r.startswith("Força"))
    if ficha["slot"] and ficha["slot"] != "armadura":  # a armadura já diz "Armadura leve/média/pesada"
        detalhes.insert(0, ficha["slotNome"])
    conjunto = ficha["conjunto"]
    secao = "conjunto:" + conjunto if conjunto else _SECAO[definicao["categoria"]]
    return {
        **item, "nome": definicao["nome"], "descricao": definicao["descricao"], "secao": secao,
        "categoria": definicao["categoria"], "raridade": ficha["raridade"], "raridadeNome": ficha["raridadeNome"],
        "detalhes": detalhes, "conjunto": conjunto,
    }


# Abas da loja em Runas (a aba de Diamantes, a mesa de dados, fica na janela da Loja).
ABAS_RUNAS = (("equipamentos", "Equipamentos"), ("pocoes", "Alquimia"), ("pergaminhos", "Pergaminhos"),
              ("aventura", "Aventura"), ("servicos", "Serviços"))
_ABA_POR_CATEGORIA = {"arma": "equipamentos", "escudo": "equipamentos", "armadura": "equipamentos", "acessorio": "equipamentos",
                      "consumivel": "pocoes", "material": "pocoes", "livro": "pergaminhos",
                      "ferramenta": "aventura", "aventura": "aventura"}


# Armas novas do SRD 5.2.1 que a loja destaca com o selo "Novo" (Fase 1d).
NOVIDADES_DA_LOJA = frozenset({"pistola", "mosquete"})


def _para_personagem(oferta: dict, personagem: dict | None) -> dict:
    """Aba, gênero, ficha e, com personagem, se a classe usa e o que muda em relação ao que veste."""
    if oferta.get("servicoId"):
        return {**oferta, "aba": "servicos", "genero": ""}
    from app.engine.equipment import comparar, requisito_para_equipar
    from app.items import detalhar, item_por_id, marcar_requisitos

    ficha = detalhar(oferta["nome"])
    # Fase 1d (loja): arma nova no catálogo leva o selo "Novo" e aparece mesmo com "Só o que minha classe usa".
    if oferta.get("itemId") in NOVIDADES_DA_LOJA:
        oferta = {**oferta, "novo": True}
    saida = {**oferta, "aba": _ABA_POR_CATEGORIA.get(oferta["categoria"], "equipamentos"), "genero": ficha["genero"], "ficha": ficha}
    peca = EQUIPMENT.get(oferta["itemId"])
    if personagem and ((item_por_id(oferta["itemId"]) or {}).get("mecanica") or {}).get("conjura"):
        ficha["requisitosMarcados"] = marcar_requisitos(oferta["nome"], personagem["classe"], personagem["atributos"], personagem["sheet"])
    if peca and personagem:
        motivo = requisito_para_equipar(peca, personagem["classe"], personagem["atributos"])
        saida["permitido"] = not motivo
        saida["motivo"] = motivo
        ficha["requisitosMarcados"] = marcar_requisitos(oferta["nome"], personagem["classe"], personagem["atributos"])
        saida["comparacao"] = comparar(personagem["mundo"], peca, personagem["atributos"], personagem["sheet"])
    return saida


def vitrine(comerciante_id: str = COMERCIANTE_PADRAO, personagem: dict | None = None) -> dict:
    """Ofertas agrupadas por seção, só as seções que têm algo à venda (nada simulado).

    `personagem` ({mundo, classe, atributos, sheet}) acrescenta a cada peça se a classe usa e a
    comparação com o que está vestido; a conta é a mesma do inventário (equipment.comparar).
    """
    from app.engine.equipment import CONJUNTOS
    from app.engine.sheet import NOMES_CLASSES

    from app.reputacao import fator_de_preco
    from app.reputacao import preco as preco_com_reputacao

    comerciante = COMERCIANTES[comerciante_id]
    ofertas = [_para_personagem(descrever_oferta(item), personagem) for item in comerciante["ofertas"]]
    ficha = (personagem or {}).get("sheet") or None
    fator = fator_de_preco(ficha) if ficha else 1.0
    if fator != 1.0:
        # Fase 2, item 24: a Guilda lembra do herói. O preço mostrado é o que será cobrado.
        ofertas = [{**o, "precoBase": o["preco"], "preco": preco_com_reputacao(o["preco"], ficha)}
                   if o.get("moeda") == "runas" else o for o in ofertas]
    # Uma seção por categoria e, depois do arsenal e das armaduras, uma por conjunto.
    nomes = dict(CATEGORIAS_LOJA)
    ordem = ["arsenal", "armaduras"]
    for conjunto_id, conjunto in CONJUNTOS.items():
        para = ", ".join(NOMES_CLASSES.get(c, c) for c in conjunto.get("pensadoPara") or [])
        nomes["conjunto:" + conjunto_id] = f"Conjunto {conjunto['nome']}" + (f" · para {para}" if para else "")
        ordem.append("conjunto:" + conjunto_id)
    ordem += [c for c in CATEGORIAS_LOJA if c not in ordem]
    secoes = []
    for secao_id in ordem:
        itens = [item for item in ofertas if item["secao"] == secao_id]
        if itens:
            secoes.append({"id": secao_id, "nome": nomes[secao_id], "ofertas": itens})
    from app.items import GENEROS
    from app.progressao import tabela_publica
    from app.wallet import RECOMPENSAS

    presentes = {item["genero"] for item in ofertas}
    return {
        "id": comerciante["id"], "nome": comerciante["nome"], "regiao": comerciante["regiao"], "secoes": secoes,
        "abas": [{"id": aid, "nome": nome} for aid, nome in ABAS_RUNAS if any(o["aba"] == aid for o in ofertas)],
        "generos": [{"id": gid, "nome": nome} for gid, nome in GENEROS if gid in presentes],
        "conjuntos": [{"id": cid, "nome": c["nome"]} for cid, c in CONJUNTOS.items()],
        "recompensas": {**RECOMPENSAS, "porRank": tabela_publica()},
        "reputacao": ({"fator": fator, "texto": (f"Sua fama baixa os preços em {round((1 - fator) * 100)}%." if fator < 1
                                                 else f"Sua infâmia sobe os preços em {round((fator - 1) * 100)}%.")}
                      if fator != 1.0 else None),
    }


def comprar(satchel: dict, comerciante_id: str, oferta_id: str, capacidade: int | None = None,
            sheet: dict | None = None) -> dict:
    """Aplica a compra na mochila (que chega com `runas` = saldo). Não grava: quem chama grava.

    Com a ficha, o preço segue a reputação do herói (Fase 2, item 24: fama baixa, infâmia sobe, de 10% a 25%)."""
    from app.reputacao import preco as preco_com_reputacao

    item = oferta(comerciante_id, str(oferta_id or ""))
    if item is None:
        return {"ok": False, "linhas": ["Esse comerciante não vende isso."]}
    if item["moeda"] != "runas":
        return {"ok": False, "linhas": ["Essa oferta é paga em Diamantes."]}
    preco = preco_com_reputacao(item["preco"], sheet)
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
        linhas = [frase("comprar", nome, preco=preco), "A casa é um descanso longo seguro e tem um baú para guardar itens."]
    else:
        nome = ITEMS[item["itemId"]]["nome"]
        satchel["inventario"] = list(satchel.get("inventario") or []) + [nome]
        linhas = [frase("comprar", nome, preco=preco), "Foi para a mochila."]
    return {"ok": True, "linhas": linhas, "itemId": item["id"], "motivo": linhas[0]}
