"""Cosméticos da mesa de dados: o que existe, o que a conta tem e o que está em uso.

A mesa padrão é completa e grátis. Os premium só trocam a aparência, a animação ou o
efeito ao parar. Nada aqui é lido pelo motor de resolução: dados, CD, dano e resultado
são os mesmos com qualquer cosmético. A compra passa por `wallet.gastar_diamantes`.
"""

from __future__ import annotations

from app.items import ENCAIXES_MESA, VISUAIS_GRATIS, cosmeticos_da_mesa

NOMES_ENCAIXE = {"tabuleiro": "Tabuleiro", "aparencia": "Dados", "animacao": "Animação", "efeito": "Efeito ao parar",
                 "moldura": "Moldura da carta", "selo": "Selo de pronto", "marcador": "Marcador no mapa"}
NOMES_GRATIS = {
    "tabuleiro": {"padrao": ("Pedra Rúnica", "A mesa de pedra escura com o círculo rúnico. A mesa de todos.")},
    "moldura": {"padrao": ("Moldura de Pergaminho", "A carta de retrato de sempre, em papel e tinta.")},
    "selo": {"padrao": ("Lacre de Cera", "O lacre carmim que aparece quando você marca pronto na campanha.")},
    "marcador": {"padrao": ("Anel Carmim", "O círculo de “Você está aqui” nas cartas.")},
    "aparencia": {"padrao": ("Pedra Rúnica", "Pedra escura com números em ouro velho. A mesa de todos.")},
    "animacao": {
        "padrao": ("Lance", "Os dados rolam e quicam até parar."),
        "rapida": ("Lance rápido", "A mesma física, mais depressa."),
    },
    "efeito": {
        "padrao": ("Pulso", "Um pulso de luz discreto; destaque no 20 e no 1 naturais."),
        "nenhum": ("Sem efeito", "Os dados só param."),
    },
}


class CosmeticoErro(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _premium_por_visual(encaixe: str) -> dict[str, dict]:
    return {c["cosmetico"]["visual"]: c for c in cosmeticos_da_mesa() if c["cosmetico"]["encaixe"] == encaixe}


def permitido(encaixe: str, visual: str, possui: set[str]) -> bool:
    if visual in VISUAIS_GRATIS.get(encaixe, ()):
        return True
    item = _premium_por_visual(encaixe).get(visual)
    return bool(item and item["id"] in possui)


def equipada(prefs: dict, possui: set[str]) -> dict:
    """O que está em uso. Escolha inválida (ou item que a conta não tem) volta ao padrão grátis."""
    salvo = prefs.get("mesa") if isinstance(prefs.get("mesa"), dict) else {}
    return {
        encaixe: (salvo.get(encaixe) if permitido(encaixe, str(salvo.get(encaixe) or ""), possui) else "padrao")
        for encaixe in ENCAIXES_MESA
    }


def vitrine(prefs: dict, possui: set[str], diamantes: int) -> dict:
    uso = equipada(prefs, possui)
    encaixes = []
    for encaixe in ENCAIXES_MESA:
        opcoes = []
        for visual, (nome, descricao) in NOMES_GRATIS[encaixe].items():
            opcoes.append({"visual": visual, "nome": nome, "descricao": descricao, "gratis": True,
                           "itemId": None, "preco": 0, "possui": True, "emUso": uso[encaixe] == visual})
        for visual, item in _premium_por_visual(encaixe).items():
            if item.get("exclusivo") and item["id"] not in possui:
                continue  # exclusivo (Pacote Inicial): só aparece para quem tem
            opcoes.append({"visual": visual, "nome": item["nome"], "descricao": item["descricao"], "gratis": False,
                           "itemId": item["id"], "preco": int((item.get("preco") or {}).get("diamantes") or 0),
                           "exclusivo": bool(item.get("exclusivo")),
                           "possui": item["id"] in possui, "emUso": uso[encaixe] == visual,
                           "raridade": item["raridade"]})
        encaixes.append({"id": encaixe, "nome": NOMES_ENCAIXE[encaixe], "opcoes": opcoes})
    return {"diamantes": int(diamantes), "emUso": uso, "encaixes": encaixes, "conjuntos": conjuntos(possui)}


def preco_conjunto(conjunto_id: str, possui: set[str]) -> tuple[int, list[str]]:
    """Preço do que falta (com o desconto) e as peças que entram. Já tem tudo: (0, [])."""
    from app.items import CONJUNTOS_COSMETICOS, DESCONTO_CONJUNTO, item_por_id

    conjunto = CONJUNTOS_COSMETICOS[conjunto_id]
    faltam = [i for i in conjunto["itens"] if i not in possui]
    cheio = sum(int((item_por_id(i)["preco"] or {}).get("diamantes") or 0) for i in faltam)
    return int(cheio * (1 - DESCONTO_CONJUNTO) + 0.999), faltam


def conjuntos(possui: set[str]) -> list[dict]:
    from app.items import CONJUNTOS_COSMETICOS, item_por_id

    lista = []
    for cid, c in CONJUNTOS_COSMETICOS.items():
        preco, faltam = preco_conjunto(cid, possui)
        cheio = sum(int((item_por_id(i)["preco"] or {}).get("diamantes") or 0) for i in faltam)
        lista.append({"id": cid, "nome": c["nome"], "descricao": c["descricao"], "preco": preco, "precoCheio": cheio,
                      "pecas": [{"id": i, "nome": item_por_id(i)["nome"], "possui": i in possui} for i in c["itens"]],
                      "completo": not faltam})
    return lista


def escolher(prefs: dict, possui: set[str], pedido: dict) -> dict:
    """Novo valor de prefs["mesa"] depois de equipar. Recusa o que a conta não tem."""
    atual = equipada(prefs, possui)
    for encaixe in ENCAIXES_MESA:
        if encaixe not in pedido:
            continue
        visual = str(pedido.get(encaixe) or "")
        if not permitido(encaixe, visual, possui):
            raise CosmeticoErro("cosmetico_indisponivel", "Esse visual não está na sua coleção.")
        atual[encaixe] = visual
    return atual
