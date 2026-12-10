"""Fontes de poder (Etapa 1 do plano de poderes, nomes aprovados em docs/poderes.md).

Cada fonte é a origem do poder do herói, com regra própria resolvida aqui e chamada por
`app/engine/resolve.py`. Fica na ficha em sheet["fontes"] (ids). Fôlego é de quem tem PE.
O narrador recebe o resultado como fato travado; nada aqui é pago (vem de criação, história,
nível ou missão).
"""

from __future__ import annotations

import re
import time
import unicodedata

from app.engine import condicoes as cond
from app.engine import usos

FONTES: dict[str, dict] = {
    "folego": {
        "nome": "Fôlego", "origem": "neutro: corpo",
        "descricao": "A reserva de energia que as técnicas gastam (o PE).",
        "regra": "Técnicas gastam Fôlego; a perícia decide a forma.",
        "comoUsar": "Use qualquer técnica do deck.",
    },
    "voto": {
        "nome": "Voto", "origem": "neutro: voto",
        "descricao": "Uma promessa que você se impõe deixa uma técnica mais forte.",
        "regra": "Declare um voto para uma técnica: com o voto cumprido, +2 no ataque e um dado a mais. "
                 "Usar a técnica quebrando o voto a apaga até o descanso longo.",
        "comoUsar": "Na aba Técnicas, escolha o voto de uma técnica preparada.",
    },
    "troca_equivalente": {
        "nome": "Forja do Preço", "origem": "neutro",
        "descricao": "Criar exige dar algo do mesmo valor.",
        "regra": "Transmutar custa 20 Runas. Sem Runas, custa 2 PV máximos na missão e deixa uma marca. "
                 "O que você forja dá vantagem no próximo teste.",
        "comoUsar": "Escreva \"forjo ...\" ou \"transmuto ...\" fora de combate.",
    },
    "pacto": {
        "nome": "Pacto do Avesso", "origem": "Avesso",
        "descricao": "Uma entidade do Poço do Avesso empresta poder e cobra depois.",
        "regra": "Diga \"pelo pacto\" ao usar uma técnica: ela não gasta PE e ganha um dado. Cada uso deixa uma marca; "
                 "a cada 3 marcas a entidade pede um favor na história.",
        "comoUsar": "Escreva \"uso <técnica> pelo pacto\".",
    },
    "despertar": {
        "nome": "Despertar", "origem": "neutro: sangue",
        "descricao": "No limite, o corpo acorda outra forma.",
        "regra": "Abaixo de 25% da vida, uma vez por missão: 3 rodadas com vantagem nos ataques e +1d6 de dano; "
                 "depois, Exausto por 2 rodadas.",
        "comoUsar": "Escreva \"desperto\" com a vida baixa.",
    },
    "linhagem": {
        "nome": "Marca de Linhagem", "origem": "neutro: sangue",
        "descricao": "Um dom herdado no sangue.",
        "regra": "Vantagem em Percepção e Investigação contra ilusão. Uma vez por missão, prevê um ataque: ele erra (reação).",
        "comoUsar": "A previsão dispara sozinha quando um golpe ia acertar.",
        "reacao": "prever_ataque",
    },
    "arma_de_nome": {
        "nome": "Arma de Nome", "origem": "neutro: nome",
        "descricao": "A arma aprendeu o seu nome e libera a forma verdadeira.",
        "regra": "Uma vez por missão, a liberação dura 3 rodadas: o dado da arma sobe dois passos e ganha o efeito do tipo "
                 "(cortante +1d4, perfurante crítico em 19, contundente derruba).",
        "comoUsar": "Escreva \"libero a arma\".",
    },
    "invocacao": {
        "nome": "Eco Invocado", "origem": "Avesso: eco",
        "descricao": "Chama um eco, aliado de outro lugar, por pouco tempo.",
        "regra": "Custa 4 PE: um eco luta ao seu lado por 3 rodadas (+4 no ataque, 1d8 + 2). Uma vez por missão.",
        "comoUsar": "Escreva \"invoco um eco\" em combate.",
    },
    "afinidade": {
        "nome": "Afinidade", "origem": "neutro",
        "descricao": "Você domina um elemento e lê o dos outros.",
        "regra": "Técnicas do seu elemento causam +2 de dano. Resistências e vulnerabilidades aparecem na rolagem.",
        "comoUsar": "O elemento é o tipo de dano da sua Via (ou o escolhido na ficha).",
    },
    "territorio": {
        "nome": "Território", "origem": "neutro",
        "descricao": "Por um instante, o lugar obedece às suas regras.",
        "regra": "Uma vez por descanso longo (ou por missão): 2 rodadas com vantagem em ataques e testes, "
                 "pela regra que você escolher (luz, cobertura ou ruído).",
        "comoUsar": "Escreva \"meu território: luz\" (ou cobertura, ruído).",
    },
    "missoes_diarias": {
        "nome": "Chamado do Poço", "origem": "Avesso",
        "descricao": "O Poço chama com tarefas curtas a cada dia.",
        "regra": "Três objetivos por dia (vencer um inimigo, passar num teste, usar uma técnica). Cada um cumprido dá 25 XP.",
        "comoUsar": "Os objetivos do dia aparecem na aba Técnicas; cumpra jogando.",
        "todos": True,
    },
    "ritual": {
        "nome": "Rito do Sino", "origem": "Cinzário",
        "descricao": "Magia lenta de luto e memória, feita com tempo.",
        "regra": "Fora de combate, 10 minutos de ficção: proteção (PV temporários = nível + 4), comunicação "
                 "(uma mensagem curta a alguém conhecido) ou abrir passagem (uma porta selada por magia).",
        "comoUsar": "Escreva \"faço o rito do sino de proteção\" (ou de comunicação, de passagem).",
    },
    # Fase C8 (pendências das fichas por obra). Mistura: o fruto que dá ao corpo uma forma e tira o mar de quem o
    # come; o mito de que quem come a comida do outro mundo fica preso a ele; e a velha regra de que o que é
    # encantado não atravessa água corrente.
    "dom_forma": {
        "nome": "Dom da Forma", "origem": "Avesso: fruto",
        "descricao": "Você comeu um fruto do Avesso, e o corpo aprendeu uma forma. O preço é antigo: a água funda não o aceita mais.",
        "regra": "Escolha a forma uma vez: Elástica (resistência a contundente, vantagem em Atletismo), de Brasa (resistência "
                 "a fogo, vantagem em Intimidação) ou de Areia (resistência a perfurante, vantagem em Furtividade). Molhado, o "
                 "Dom dorme. Em água funda você afunda: fica Impedido e Molhado.",
        "comoUsar": "Escreva \"minha forma: elástica\" (ou brasa, areia) uma vez. O resto é automático.",
    },
    # Fase C8. Mistura: a vontade treinada que endurece o golpe e lê o ataque antes dele vir; o olhar de soberano
    # das epopeias de conquista, que faz o exército inimigo hesitar; e a disciplina de quem conta cada gota de força.
    "ambicao": {
        "nome": "Marca de Ambição", "origem": "neutro: vontade",
        "descricao": "A vontade, treinada até doer, vira uma força que os outros sentem.",
        "regra": "Vontade = bônus de proficiência por descanso longo. Ambição de Ver (1): o próximo ataque contra você tem "
                 "desvantagem. Ambição de Ferro (1): o próximo acerto ignora resistências e soma 1d6. Ambição de Coroa (2, "
                 "nível 9 ou mais): cada inimigo ativo faz salvaguarda de Essência ou fica Amedrontado por 2 rodadas.",
        "comoUsar": "Escreva \"ambição de ver\" ou \"ambição de ferro\" (sozinhas ou junto do ataque) ou \"ambição de coroa\".",
    },
}

# Dom da Forma: cada forma dá uma resistência e uma perícia com vantagem (nada além disso).
FORMAS_DOM = {
    "elastica": {"nome": "Forma Elástica", "resistencia": "contundente", "pericia": "atletismo"},
    "brasa": {"nome": "Forma de Brasa", "resistencia": "fogo", "pericia": "intimidacao"},
    "areia": {"nome": "Forma de Areia", "resistencia": "perfurante", "pericia": "furtividade"},
}
AGUA_FUNDA = r"\b(nad\w*|mergulh\w*|a nado|pulo n[oa] (agua|rio|lago|poco|correnteza)|caio n[oa] (agua|rio|lago))\b"
CUSTO_VER = 1
CUSTO_FERRO = 1
CUSTO_COROA = 2
NIVEL_COROA = 9

RESTRICOES_VOTO = {
    "quem_me_feriu": "só contra quem me feriu",
    "sozinho": "só quando enfrento um inimigo sozinho",
    "ferido": "só com metade da vida ou menos",
}
CUSTO_FORJA_RUNAS = 20
CUSTO_ECO_PE = 4
XP_CHAMADO = 25
OBJETIVOS_CHAMADO = (
    ("vencer", "Vença um inimigo"),
    ("teste", "Passe num teste de perícia"),
    ("tecnica", "Use uma técnica"),
)


def _fold(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto).casefold()) if not unicodedata.combining(c))


def fontes_da_ficha(sheet: dict | None) -> list[str]:
    sheet = sheet or {}
    from app.poderes_mundo import poderes_da_ficha

    ids = [f for f in poderes_da_ficha(sheet)["fonte"] if f in FONTES]
    if str(sheet.get("reserva") or "nenhuma") != "nenhuma" and "folego" not in ids:
        ids.insert(0, "folego")
    if "missoes_diarias" not in ids:
        ids.append("missoes_diarias")
    return ids


def tem(sheet: dict | None, fonte: str) -> bool:
    return fonte in fontes_da_ficha(sheet)


def conceder(sheet: dict, fonte: str) -> bool:
    """Dá a fonte ao herói (criação, história, kit). Devolve False se já tinha ou não existe."""
    if fonte not in FONTES or fonte in (sheet.get("fontes") or []):
        return False
    sheet["fontes"] = [*(sheet.get("fontes") or []), fonte]
    return True


def publicas(sheet: dict | None) -> list[dict]:
    from app.engine import sombras

    saida = [{"id": f, **{k: v for k, v in FONTES[f].items() if k in {"nome", "origem", "descricao", "regra", "comoUsar"}}}
             for f in fontes_da_ficha(sheet)]
    if sombras.e_pastor(sheet):
        # Pastor de Sombras: o Eco vira as sombras (regra, como usar e as guardadas, com o limite do nível).
        saida = [sombras.fonte_publica(sheet) if f["id"] == "invocacao" else f for f in saida]
    return saida


# ---------------------------------------------------------------- Voto

def votos(sheet: dict) -> dict:
    return {tid: r for tid, r in (sheet.get("votos") or {}).items() if r in RESTRICOES_VOTO}


def declarar_voto(sheet: dict, tecnica_id: str, restricao: str) -> str:
    """'' se ok; senão o motivo."""
    if not tem(sheet, "voto"):
        return "Só quem tem a fonte Voto faz votos."
    if restricao not in RESTRICOES_VOTO:
        return "Voto desconhecido."
    from app.techniques import deck

    if tecnica_id not in deck(sheet):
        return "O voto vale só para uma técnica preparada."
    sheet["votos"] = {tecnica_id: restricao}  # um voto por vez
    return ""


def voto_cumprido(restricao: str, world: dict, alvo: dict | None) -> bool:
    if restricao == "quem_me_feriu":
        return bool(alvo and alvo.get("feriuHeroi"))
    if restricao == "sozinho":
        ativos = [e for e in world.get("inimigos") or [] if e.get("ativo") and int(e.get("vida") or 0) > 0]
        return len(ativos) == 1
    if restricao == "ferido":
        return int(world.get("vida") or 0) * 2 <= int(world.get("vidaMax") or 1)
    return False


def voto_quebrado(world: dict, tecnica_id: str) -> bool:
    return tecnica_id in (world.get("votosQuebrados") or [])


# ---------------------------------------------------------------- Despertar, Arma de Nome, Território

def pode_despertar(world: dict, sheet: dict) -> str:
    if not tem(sheet, "despertar"):
        return "sem_fonte"
    if int(world.get("vida") or 0) * 4 > int(world.get("vidaMax") or 1):
        return "Ainda não: o Despertar só vem abaixo de 25% da vida."
    if usos.restantes(world, sheet, "fonte:despertar", 1, "missao") <= 0:
        return "O Despertar já veio nesta missão."
    return ""


def despertar(world: dict, sheet: dict) -> list[str]:
    usos.gastar(world, sheet, "fonte:despertar", 1, "missao")
    world["despertarRodadas"] = 3
    return ["🔥 Despertar: 3 rodadas com vantagem nos ataques e +1d6 de dano. Depois, Exausto."]


def liberar_arma(world: dict, sheet: dict) -> list[str]:
    if not tem(sheet, "arma_de_nome"):
        return ["Sua arma ainda não tem nome."]
    if not usos.gastar(world, sheet, "fonte:arma_de_nome", 1, "missao"):
        return ["A liberação já foi usada nesta missão."]
    world["liberacaoRodadas"] = 3
    nome = sheet.get("armaNome") or "a arma"
    return [f"⚔️ Liberação: {nome} mostra a forma verdadeira por 3 rodadas (dado da arma sobe dois passos)."]


def dado_liberado(lados: int) -> int:
    passos = (4, 6, 8, 10, 12)
    if lados not in passos:
        return lados
    return passos[min(len(passos) - 1, passos.index(lados) + 2)]


def territorio(world: dict, sheet: dict, regra: str) -> list[str]:
    if not tem(sheet, "territorio"):
        return ["Você não tem um Território."]
    if not usos.gastar(world, sheet, "fonte:territorio", 1, "descanso_longo"):
        return ["O Território já foi usado; volta no descanso longo."]
    world["territorioRodadas"] = 2
    world["territorioRegra"] = regra
    return [f"🗺️ Território ({regra}): por 2 rodadas o lugar obedece a você. Vantagem em ataques e testes."]


def lados_de_fonte(world: dict, kind: str) -> tuple[bool, list[str]]:
    """Vantagem que vem de fonte ativa (Despertar, Território)."""
    notas = []
    if kind == "ataque" and int(world.get("despertarRodadas") or 0) > 0:
        notas.append("desperto")
    if kind in {"ataque", "pericia", "atributo"} and int(world.get("territorioRodadas") or 0) > 0:
        notas.append("território")
    return bool(notas), notas


def passar_rodada(world: dict) -> list[str]:
    """Começo da rodada: desconta Despertar, Liberação, Território e ecos."""
    linhas = []
    for chave in ("despertarRodadas", "liberacaoRodadas", "territorioRodadas"):
        if int(world.get(chave) or 0) > 0:
            world[chave] = int(world[chave]) - 1
            if world[chave] == 0 and chave == "despertarRodadas":
                cond.aplicar(world, "exausto", 2)
                linhas.append("O Despertar passa: Exausto por 2 rodadas.")
            elif world[chave] == 0 and chave == "liberacaoRodadas":
                linhas.append("A liberação da arma termina.")
            elif world[chave] == 0:
                linhas.append("O Território se desfaz.")
    aliados = []
    for aliado in world.get("aliados") or []:
        if aliado.get("sombra"):
            aliados.append(aliado)  # sombra do Pastor: fica até o fim do combate (app/engine/sombras.py)
            continue
        rodadas = int(aliado.get("rodadas") or 0) - 1
        if rodadas > 0:
            aliados.append({**aliado, "rodadas": rodadas})
        else:
            linhas.append(f"{aliado.get('nome') or 'O eco'} se desfaz.")
    if world.get("aliados"):
        world["aliados"] = aliados
    return linhas


# ---------------------------------------------------------------- Eco Invocado

def invocar_eco(world: dict, sheet: dict, nome_eco: str = "") -> tuple[list[str], int]:
    """(linhas, custo em PE). Custo 0 quando recusado."""
    if not tem(sheet, "invocacao"):
        return ["Você não sabe chamar ecos."], 0
    pe = int(world.get("pe") if world.get("pe") is not None else world.get("energia") or 0)
    if pe < CUSTO_ECO_PE:
        return [f"PE insuficiente para o eco ({pe}/{CUSTO_ECO_PE})."], 0
    if not usos.gastar(world, sheet, "fonte:invocacao", 1, "missao"):
        return ["O eco já veio nesta missão."], 0
    nome = f"Eco de {nome_eco}" if nome_eco else "Eco"
    world["aliados"] = [*(world.get("aliados") or []), {"nome": nome, "rodadas": 3, "ataque": 4, "dado": 8, "danoMod": 2}]
    return [f"👻 {nome} atende o chamado e luta ao seu lado por 3 rodadas (-{CUSTO_ECO_PE} PE)."], CUSTO_ECO_PE


# ---------------------------------------------------------------- Forja do Preço e Rito do Sino

# ---------------------------------------------------------------- Dom da Forma (Fase C8)

def forma_do_dom(sheet: dict | None) -> dict | None:
    """A forma escolhida, se o herói tem o Dom (None antes da escolha)."""
    if not tem(sheet, "dom_forma"):
        return None
    return FORMAS_DOM.get(str((sheet or {}).get("domForma") or ""))


def dom_ativo(world: dict, sheet: dict | None) -> dict | None:
    """A forma vale agora? Molhado, o Dom dorme."""
    forma = forma_do_dom(sheet)
    return forma if forma and not cond.tem(world, "molhado") else None


def escolher_forma(sheet: dict, folded: str) -> list[str]:
    if forma_do_dom(sheet):
        return [f"O Dom já tem forma: {forma_do_dom(sheet)['nome']}. Um fruto, uma forma."]
    for fid, forma in FORMAS_DOM.items():
        if fid in folded:
            sheet["domForma"] = fid
            return [f"🍎 Dom da Forma: o corpo aprende a {forma['nome']}. Resistência a {forma['resistencia']}; "
                    f"vantagem em {forma['pericia'].capitalize()}. A água funda não o aceita mais."]
    return ["Escolha a forma do Dom: elástica, brasa ou areia."]


def agua_funda(world: dict, sheet: dict | None, folded: str) -> list[str]:
    """O preço do Dom: em água funda o herói afunda (Impedido) e fica Molhado (o Dom dorme)."""
    if not tem(sheet, "dom_forma") or not re.search(AGUA_FUNDA, folded):
        return []
    cond.aplicar(world, "impedido", 1)
    cond.aplicar(world, "molhado", 3)
    return ["🌊 O Dom da Forma pesa: na água funda você afunda como pedra. Impedido nesta rodada e Molhado (o Dom dorme)."]


# ---------------------------------------------------------------- Marca de Ambição (Fase C8)

def vontade_maxima(sheet: dict | None) -> int:
    from app.engine.sheet import proficiency_bonus

    return proficiency_bonus(sheet or {})


def vontade(world: dict, sheet: dict) -> int:
    return usos.restantes(world, sheet, "fonte:ambicao", vontade_maxima(sheet), "descanso_longo")


def _gastar_vontade(world: dict, sheet: dict, custo: int) -> bool:
    if vontade(world, sheet) < custo:
        return False
    for _ in range(custo):
        usos.gastar(world, sheet, "fonte:ambicao", vontade_maxima(sheet), "descanso_longo")
    return True


def ambicao(world: dict, sheet: dict, tipo: str) -> list[str] | None:
    """Ver e Ferro: preparam o próximo golpe (o motor aplica). Devolve a linha, ou a recusa."""
    if not tem(sheet, "ambicao"):
        return ["Você não tem a Marca de Ambição."]
    custo = {"ver": CUSTO_VER, "ferro": CUSTO_FERRO}[tipo]
    if not _gastar_vontade(world, sheet, custo):
        return [f"Sem Vontade para a Ambição (volta no descanso longo; {vontade(world, sheet)} de {vontade_maxima(sheet)})."]
    resto = f"Vontade {vontade(world, sheet)}/{vontade_maxima(sheet)}"
    if tipo == "ver":
        world["ambicaoVer"] = True
        return [f"👁️ Ambição de Ver: você lê o próximo golpe antes de ele vir; o ataque seguinte contra você tem desvantagem ({resto})."]
    world["ambicaoFerro"] = True
    return [f"⚫ Ambição de Ferro: a vontade endurece o golpe; o próximo acerto ignora resistências e soma 1d6 ({resto})."]


def ambicao_coroa(character, world: dict, sheet: dict, seed: str, inimigos: list[dict]) -> list[str]:
    """Cada inimigo ativo faz salvaguarda de Essência (CD 8 + proficiência + Essência) ou fica Amedrontado 2 rodadas."""
    from app.engine.combat import enemy_save_bonus
    from app.engine.math import modifier
    from app.engine.rng import anotar, roll_d20, roller
    from app.engine.sheet import proficiency_bonus

    if not tem(sheet, "ambicao"):
        return ["Você não tem a Marca de Ambição."]
    if int(sheet.get("nivel") or 1) < NIVEL_COROA:
        return [f"A Ambição de Coroa só desperta no nível {NIVEL_COROA}."]
    if not inimigos:
        return ["A Ambição de Coroa precisa de inimigos diante de você."]
    if not _gastar_vontade(world, sheet, CUSTO_COROA):
        return [f"Sem Vontade para a Ambição de Coroa (custa {CUSTO_COROA}; {vontade(world, sheet)} de {vontade_maxima(sheet)})."]
    cd = 8 + proficiency_bonus(sheet) + modifier(character.attributes.get("essencia", 10))
    linhas = [f"👑 Ambição de Coroa (CD {cd}): a sua vontade pesa sobre todos ({vontade(world, sheet)}/{vontade_maxima(sheet)} de Vontade)."]
    for i, alvo in enumerate(inimigos):
        anotar(f"{seed}|coroa|{i}", nome=str(alvo.get("nome") or "o inimigo"))
        # Chefe (inimigo final) resiste melhor: vantagem na salvaguarda.
        _d, usado, _m = roll_d20(roller(f"{seed}|coroa|{i}"), bool(alvo.get("final")), False)
        total = usado + enemy_save_bonus(alvo, "essencia")
        if total >= cd:
            linhas.append(f"  {alvo.get('nome') or 'Alvo'}: {total} — resiste.")
        else:
            cond.aplicar(alvo, "amedrontado", 2)
            linhas.append(f"  {alvo.get('nome') or 'Alvo'}: {total} — hesita: Amedrontado (2 rodadas).")
    return linhas


def _material_na_mochila(world: dict) -> str:
    """Nome do primeiro material de forja na mochila (como está escrito no inventário), ou vazio."""
    from app.items import ITEMS, id_por_nome

    for nome in world.get("inventario") or []:
        item = ITEMS.get(id_por_nome(nome)) or {}
        if (item.get("mecanica") or {}).get("forja"):
            return nome
    return ""


def forjar(world: dict, sheet: dict, objeto: str) -> list[str]:
    if not tem(sheet, "troca_equivalente"):
        return ["Você não conhece a Forja do Preço."]
    objeto = objeto.strip()[:60] or "uma ferramenta"
    runas = int(world.get("runas") or 0)
    material = _material_na_mochila(world)
    if material:
        # Fase C7: um material da mochila paga a forja antes das Runas.
        inventario = list(world.get("inventario") or [])
        inventario.remove(material)
        world["inventario"] = inventario
        preco = f"gasta {material}"
    elif runas >= CUSTO_FORJA_RUNAS:
        world["runas"] = runas - CUSTO_FORJA_RUNAS
        preco = f"-{CUSTO_FORJA_RUNAS} Runas"
    else:
        world["vidaMax"] = max(1, int(world.get("vidaMax") or 1) - 2)
        world["vida"] = min(int(world.get("vida") or 0), world["vidaMax"])
        usos.marcar(sheet, "forja", motivo=f"forjou {objeto} sem material")
        preco = "sem material: -2 PV máximos nesta missão e uma marca de forja"
    world["vantagemProximoTeste"] = objeto
    return [f"⚒️ Forja do Preço: você transmuta {objeto} ({preco}). Vantagem no próximo teste em que usar."]


def rito(world: dict, sheet: dict, tipo: str, em_combate: bool) -> list[str]:
    if not tem(sheet, "ritual"):
        return ["Você não conhece o Rito do Sino."]
    if em_combate:
        return ["O Rito do Sino leva 10 minutos: não cabe no meio de um combate."]
    if tipo == "protecao":
        temp = int(sheet.get("nivel") or 1) + 4
        world["vidaTemp"] = max(int(world.get("vidaTemp") or 0), temp)
        return [f"🔔 Rito do Sino (proteção, 10 minutos): {temp} PV temporários (fica {world['vidaTemp']})."]
    if tipo == "comunicacao":
        world["ritoComunicacao"] = True
        return ["🔔 Rito do Sino (comunicação, 10 minutos): uma mensagem curta chega a alguém que você conhece."]
    if tipo == "passagem":
        world["ritoPassagem"] = True
        return ["🔔 Rito do Sino (passagem, 10 minutos): uma porta selada por magia se abre."]
    return ["Escolha o rito: proteção, comunicação ou passagem."]


def tipo_do_rito(folded: str) -> str:
    if re.search(r"\bprote", folded):
        return "protecao"
    if re.search(r"\bcomunica|mensagem", folded):
        return "comunicacao"
    if re.search(r"\bpassagem|abrir|porta", folded):
        return "passagem"
    return ""


# ---------------------------------------------------------------- Chamado do Poço

def _hoje(now: int | None) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(now if now else time.time()))


def chamado_do_dia(sheet: dict, now: int | None = None) -> dict:
    dia = _hoje(now)
    atual = sheet.get("chamadoDia") or {}
    if atual.get("dia") != dia:
        atual = {"dia": dia, "feitos": []}
        sheet["chamadoDia"] = atual
    return {"dia": dia, "objetivos": [{"id": oid, "titulo": titulo, "feito": oid in atual.get("feitos", [])}
                                      for oid, titulo in OBJETIVOS_CHAMADO], "xpPorObjetivo": XP_CHAMADO}


def registrar_chamado(sheet: dict, feito: str, now: int | None = None) -> list[str]:
    """Marca um objetivo do dia; o XP fica em xpChamadoPendente (o servidor aplica)."""
    if feito not in dict(OBJETIVOS_CHAMADO):
        return []
    chamado_do_dia(sheet, now)
    atual = sheet["chamadoDia"]
    if feito in atual["feitos"]:
        return []
    atual["feitos"] = [*atual["feitos"], feito]
    sheet["xpChamadoPendente"] = int(sheet.get("xpChamadoPendente") or 0) + XP_CHAMADO
    return [f"🕳️ O Poço chama: \"{dict(OBJETIVOS_CHAMADO)[feito]}\" cumprido (+{XP_CHAMADO} XP)."]
