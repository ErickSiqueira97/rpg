"""De onde vêm os poderes (Etapas 5 e 6 do plano de poderes).

- Instrutores: NPCs de Véspera que ensinam por Runas.
- Especialização por subclasse: cada subclasse destrava 1 poder no nível 3.
- Recompensas de história: cada roteiro declara os poderes e itens que dá ao ser concluído.
- Kit do arquétipo: 1 fonte, 1 habilidade, 1 técnica de círculo baixo (às vezes 1 item) na criação,
  e a trilha do arquétipo, que destrava pelo nível (3, 5, 7).

O que é derivado (subclasse, kit, trilha) não é gravado na ficha: é calculado, então mudar a tabela
não exige migração. O que é concedido (instrutor, recompensa) fica em `fontes`, `habilidades`,
`tecnicasConcedidas` e `feitos` da ficha.
"""

from __future__ import annotations

from app import dados_missoes as _dados_missoes

TIPOS = ("fonte", "habilidade", "tecnica")
NIVEIS_TRILHA = (3, 5, 7)
NIVEL_SUBCLASSE = 3


def tipo_de(pid: str) -> str:
    from app.engine.fontes import FONTES
    from app.engine.habilidades import HABILIDADES
    from app.techniques import TECNICAS

    if pid in FONTES:
        return "fonte"
    if pid in HABILIDADES:
        return "habilidade"
    if pid in TECNICAS:
        return "tecnica"
    return ""


def nome_de(pid: str) -> str:
    from app.engine.fontes import FONTES
    from app.engine.habilidades import HABILIDADES
    from app.items import ITEMS
    from app.techniques import TECNICAS

    for tabela in (FONTES, HABILIDADES, TECNICAS, ITEMS):
        if pid in tabela:
            return tabela[pid]["nome"]
    return pid


def regra_de(pid: str) -> str:
    """Uma linha do que o poder faz (só texto, para a lista dos instrutores)."""
    from app.engine.fontes import FONTES
    from app.engine.habilidades import HABILIDADES
    from app.techniques import TECNICAS, publica

    for tabela in (FONTES, HABILIDADES):
        if pid in tabela:
            return tabela[pid].get("regra") or tabela[pid].get("descricao") or ""
    if pid in TECNICAS:
        return publica(TECNICAS[pid]).get("efeito", "")
    return ""


# ---------------------------------------------------------------- Etapa 5: subclasses

SUBCLASSE_PODERES = {
    "Lâmina Campeã": "contra_ataque", "Cadências Elementais": "afinidade", "Múltiplas Lâminas": "combo",
    "Caminho do Furioso": "golpe_carregado", "Fera Interior": "despertar", "Corpo-Arma": "arma_de_nome",
    "Palma Aberta": "combo", "Rajada de Aura": "fuga", "Ascensão": "despertar",
    "Lâmina Silenciosa": "ataque_furtivo", "Mestre dos Selos": "magia_selamento", "Andarilho da Bruma": "magia_invisibilidade",
    "Caçador": "ler_adversario", "Batedor da Muralha": "fuga", "Caçador da Noite": "linhagem",
    "Juramento da Vigília": "comando", "Juramento da Caçada Noturna": "voto", "Juramento do Escudo": "provocar",
    "Pacto Abissal": "pacto", "Técnica Herdada": "linhagem", "Hospedeiro": "invocacao",
    "Evocador": "magia_area_fogo", "Afinidade Elemental": "afinidade", "Mago de Barreiras": "magia_barreira",
    "Alquimista de Combate": "troca_equivalente", "Alquimista Médico": "magia_cura_basica", "Alquimista Proibido": "pacto",
    "Sangue Dracônico": "afinidade", "Dom Singular": "linhagem", "Mutante": "magia_metamorfose",
    "Círculo da Terra": "territorio", "Pastor de Sombras": "invocacao", "Domador de Feras": "comando",
    "Domínio da Vida": "magia_cura_basica", "Chama Interior": "voto", "Domínio do Selo": "magia_selamento",
    "Colégio do Saber": "deducao", "Palco": "magia_ilusao", "Contador de Lendas": "magia_eco_dos_mortos",
    "Caçador de Ingredientes": "ler_adversario", "Chef de Campanha": "comando", "Lâminas de Cozinha": "combo",
    "Armadura Motorizada": "magia_barreira", "Pistoleiro": "ler_adversario", "Construtor de Autômatos": "troca_equivalente",
}


# ---------------------------------------------------------------- Etapa 5: instrutores

# Retrato provisório de cada instrutor (busto de raça já existente em static/img/retratos/racas/) até os
# retratos próprios. Só exibição: não muda o que ensinam nem o preço.
RETRATO_INSTRUTOR = {"tome_ferreiro": "humano", "ilda_relento": "feral", "irma_cendra": "noturno", "cartografo_rasgo": "automato",
                     "capita_benedita": "humano-feminino"}

INSTRUTORES = {
    "tome_ferreiro": {
        "nome": "Tomé, o ferreiro das docas", "local": "Porto de Véspera",
        "fala": "Golpe bom é golpe repetido. Pague e eu repito com você até doer.",
        "ensina": {"contra_ataque": 250, "golpe_carregado": 250, "combo": 250, "segundo_folego": 250, "golpe_no_folego": 300},
    },
    "ilda_relento": {
        "nome": "Ilda, do Relento", "local": "Salinas do Relento",
        "fala": "No Relento quem não sabe correr nem barganhar não volta para casa.",
        "ensina": {"fuga": 200, "labia": 200, "ataque_furtivo": 300, "faro": 200, "esquiva_instinto": 300},
    },
    "irma_cendra": {
        "nome": "Irmã Cendra, que veio do Cinzário", "local": "Porto de Véspera",
        "fala": "Eu aprendi a ouvir os mortos. Ensino a quem promete não abusar.",
        "ensina": {"ritual": 400, "ler_adversario": 250, "voto": 400, "teimosia": 300},
    },
    "cartografo_rasgo": {
        "nome": "O Cartógrafo do Rasgo", "local": "Ordem do Limiar",
        "fala": "Mapas mentem. Eu ensino a ler o que eles escondem.",
        "ensina": {"deducao": 250, "comando": 250, "territorio": 500, "mira_paciente": 250},
    },
    # Fase C8: a capitã do Corvo-Marinho ensina a Marca de Ambição na proa (também vem da travessia do imediato).
    "capita_benedita": {
        "nome": "Capitã Benedita Brisa, do Corvo-Marinho", "local": "a bordo do Corvo-Marinho",
        "fala": "Vontade é músculo. Toda manhã, na proa, até o braço parar de tremer.",
        "ensina": {"ambicao": 800},
    },
}


# ---------------------------------------------------------------- Etapa 5: recompensas de história

RECOMPENSAS_PODER = {
    # Missões avulsas
    "farol-de-vespera": {"poderes": [], "itens": ["Água do Relento", "Pergaminho: Folhear o Amanhã"]},
    "livro-do-sal": {"poderes": ["deducao"], "itens": ["Livro-Caixa"]},
    # Pacote comprado (19/12/2026): a Missão 01 adaptada entrega o Martelo ao concluir (uma vez por herói).
    "cripta-de-khorval": {"poderes": [], "itens": ["Martelo de Khorval"]},
    # Saga 1: A Cicatriz do Multiverso (uma Porta por ato a partir do II; o fim dá a lâmina e a bússola)
    "cicatriz-ato-1": {"poderes": [], "itens": ["Chave do Porteiro"]},
    "cicatriz-ato-2": {"poderes": ["ler_adversario"], "itens": ["Primeira Porta"]},
    "cicatriz-ato-3": {"poderes": ["territorio"], "itens": ["Segunda Porta", "Máscara de Cera"]},
    "cicatriz-ato-4": {"poderes": ["ritual"], "itens": ["Terceira Porta", "o Anel de Cinza Negra"]},
    "cicatriz-ato-5": {"poderes": [], "itens": ["Quarta Porta", "Carta que Respira"]},
    "cicatriz-ato-6": {"poderes": [], "itens": ["Quinta Porta", "Bússola que Mente", "a Lâmina do Primeiro Rasgo"],
                       "feitos": ["primeiro_rasgo"]},
    # Saga 2: A Colmeia de Bronze (as Vestes do Compasso, peça a peça, só por história)
    "colmeia-ato-3": {"poderes": [], "itens": ["o chapéu do compasso"]},
    "colmeia-ato-4": {"poderes": [], "itens": ["Diário do Relojoeiro Mudo", "as luvas do compasso"]},
    "colmeia-ato-5": {"poderes": [], "itens": ["as botas do compasso"]},
    "colmeia-ato-6": {"poderes": [], "itens": ["o casaco do compasso"]},
    # Saga 3: A Cidade Sem Retrato (a Moldura que Prende é amaldiçoada: só pesa em quem a veste)
    "retrato-ato-2": {"poderes": [], "itens": ["o Gibão de Borrão"]},
    "retrato-ato-4": {"poderes": [], "itens": ["Manual da Moldura"]},
    "retrato-ato-5": {"poderes": [], "itens": ["a Moldura que Prende"]},
    "retrato-ato-6": {"poderes": [], "itens": ["Sexta Porta"]},
    # Fase C8: travessias no Corvo-Marinho. O fruto dá o Dom da Forma; a capitã ensina a Ambição a quem chega.
    "travessia-livro-de-contas": {"poderes": [], "itens": ["Lingote de Ferro Velho"]},
    "travessia-fruto-que-nao-apodrece": {"poderes": ["dom_forma"], "itens": []},
    "travessia-imediato-partido": {"poderes": ["ambicao"], "itens": []},
    # Saga 4: O Cerco de Urdume (a Malha de Urdume, peça a peça, só por história)
    "urdume-ato-3": {"poderes": [], "itens": ["o capuz de urdume"]},
    "urdume-ato-4": {"poderes": [], "itens": ["as luvas de urdume"]},
    "urdume-ato-5": {"poderes": [], "itens": ["as botas de urdume"]},
    "urdume-ato-6": {"poderes": [], "itens": ["o manto de urdume"]},
    # Saga 8: O Avesso da Costura (o Arremate do Avesso, peça a peça)
    "avesso-ato-3": {"poderes": [], "itens": ["as luvas do avesso"]},
    "avesso-ato-4": {"poderes": [], "itens": ["o capuz do avesso"]},
    "avesso-ato-5": {"poderes": [], "itens": ["as botas do avesso"]},
    "avesso-ato-6": {"poderes": [], "itens": ["o manto do avesso"]},
    # Saga 7: As Seis Eras de Véspera (o Relicário das Eras, peça a peça)
    "eras-ato-3": {"poderes": [], "itens": ["o diadema das eras"]},
    "eras-ato-4": {"poderes": [], "itens": ["as luvas das eras"]},
    "eras-ato-5": {"poderes": [], "itens": ["as botas das eras"]},
    "eras-ato-6": {"poderes": [], "itens": ["o manto das eras"]},
    # Saga 6: O Herdeiro da Areia Lenta (o Traje de Vidro Soprado, peça a peça)
    "areal-ato-3": {"poderes": [], "itens": ["o lenço de vidro soprado"]},
    "areal-ato-4": {"poderes": [], "itens": ["as luvas de vidro soprado"]},
    "areal-ato-5": {"poderes": [], "itens": ["as sandálias de vidro soprado"]},
    "areal-ato-6": {"poderes": [], "itens": ["o manto de vidro soprado"]},
    # Saga 9: As Fendas do Chamado (as Vestes do Chamado, peça a peça)
    "fendas-ato-3": {"poderes": [], "itens": ["o capuz do chamado"]},
    "fendas-ato-4": {"poderes": [], "itens": ["as luvas do chamado"]},
    "fendas-ato-5": {"poderes": [], "itens": ["as botas do chamado"]},
    "fendas-ato-6": {"poderes": [], "itens": ["o manto do chamado"]},
    # Saga 10: Os Herdeiros do Inverno Parado (o Avental da Têmpera, peça a peça, e a Lasca da Brasa no fim)
    "herdeiros-ato-3": {"poderes": [], "itens": ["a touca da têmpera"]},
    "herdeiros-ato-4": {"poderes": [], "itens": ["as luvas da têmpera"]},
    "herdeiros-ato-5": {"poderes": [], "itens": ["as botas da têmpera"]},
    "herdeiros-ato-6": {"poderes": [], "itens": ["o avental da têmpera", "a Lasca da Brasa que Não Esfria"]},
    # Saga 11: Os Quatro Mestres Antes do Ocaso (cada mestre ensina o golpe dele; o molho das quatro torres no fim)
    "mestres-ato-1": {"poderes": ["esquiva_instinto"], "itens": []},
    "mestres-ato-2": {"poderes": ["golpe_carregado"], "itens": []},
    "mestres-ato-3": {"poderes": ["mira_paciente"], "itens": []},
    "mestres-ato-4": {"poderes": ["contra_ataque"], "itens": []},
    "mestres-ato-6": {"poderes": [], "itens": ["Molho das Quatro Torres"]},
    # Saga 12: A Companhia que Bebe a Terra (o golpe de Elói, a fuga de Marta e a medalha do Diretor no fim)
    "seiva-ato-1": {"poderes": ["golpe_carregado"], "itens": []},
    "seiva-ato-2": {"poderes": ["fuga"], "itens": []},
    "seiva-ato-6": {"poderes": [], "itens": ["Medalha de Memória Alheia"]},
    # Saga 13: O Dia em que Véspera Caiu (a dedução de Anunciata, o faro de Ivo e o Elmo sem Rosto no fim)
    "queda-ato-2": {"poderes": ["deducao"], "itens": []},
    "queda-ato-4": {"poderes": ["faro"], "itens": []},
    "queda-ato-6": {"poderes": [], "itens": ["o Elmo sem Rosto"]},
    # Saga 14: O Pacto das Lanternas Acesas (o comando de Ocre e o vidro de uma lanterna apagada no fim)
    "lanternas-ato-3": {"poderes": ["comando"], "itens": []},
    "lanternas-ato-6": {"poderes": [], "itens": ["Vidro de Lanterna Apagada"]},
    # Saga 15: A Legião que Ninguém Conta (ler o adversário, a fuga da fundição e a plaqueta sem nome no fim)
    "legiao-ato-1": {"poderes": ["ler_adversario"], "itens": []},
    "legiao-ato-3": {"poderes": ["fuga"], "itens": []},
    "legiao-ato-6": {"poderes": [], "itens": ["Plaqueta Sem Nome"]},
    "descida-ato-1": {"poderes": ["segundo_folego"], "itens": []},
    "descida-ato-3": {"poderes": ["faro"], "itens": []},
    "descida-ato-6": {"poderes": [], "itens": ["Agulha do Fundo"]},
    # Saga 5: A Coroa de Ferrugem (o Arnês do Fio Rubro, peça a peça)
    "ferrugem-ato-3": {"poderes": [], "itens": ["o elmo do fio rubro"]},
    "ferrugem-ato-4": {"poderes": [], "itens": ["as braçadeiras do fio rubro"]},
    "ferrugem-ato-5": {"poderes": [], "itens": ["as grevas do fio rubro"]},
    "ferrugem-ato-6": {"poderes": [], "itens": ["a capa do fio rubro"]},
}
# Missões geradas pelo importador (scripts/gerar_missao.py): a entrega mora no data/missoes/<id>.json.
RECOMPENSAS_PODER.update(_dados_missoes.entregas())


# Recompensa na hora em que o inimigo final cai ou é superado (missões avulsas): um pouco de XP e um
# item pequeno na mochila, para a vitória não passar em branco antes do desfecho. Uma vez por missão.
XP_GUARDIAO = 25
RECOMPENSA_GUARDIAO = {
    "farol-de-vespera": "Poção de Cura",
    "livro-do-sal": "Poção de Cura",
}


def recompensa_publica(roteiro_id: str, rank: str | None = None, tipo: str = "missao") -> dict:
    """O que o cartão do carrossel mostra como recompensa de um roteiro: só leitura, tirado das tabelas
    acima (itens da história e o item do guardião) e, com rank, do XP e das Runas base de app/progressao.py
    (primeira vez, antes dos freios de nível e de repetição, que dependem do herói). Não muda o que o motor paga."""
    itens = list((RECOMPENSAS_PODER.get(roteiro_id) or {}).get("itens") or [])
    guardiao = RECOMPENSA_GUARDIAO.get(roteiro_id)
    if guardiao and guardiao not in itens:
        itens.append(guardiao)
    from app.items import LENDARIOS_DA_CICATRIZ, descrever

    itens = [f"{nome} (épico)" if descrever(nome)["id"] in LENDARIOS_DA_CICATRIZ else nome for nome in itens]
    saida: dict = {"itens": itens}
    if rank:
        from app.progressao import recompensa_de_conclusao

        base = recompensa_de_conclusao(rank, tipo, None, 0)
        saida.update(xp=base["xp"], runas=base["runas"])
        from app.achado_epico import chance_do_roteiro, texto_da_chance, ultimo_ato_da_saga

        # Chance de achado épico (app/achado_epico.py): 0 abaixo do rank B, e o cartão não mostra. É a da primeira
        # vez; repetir e jogar acima da faixa baixam a chance (Fase 1e), como no XP.
        pct = chance_do_roteiro(roteiro_id, rank, tipo)
        if pct:
            saida.update(epico=pct, epicoTexto=texto_da_chance(pct, rank, ultimo=ultimo_ato_da_saga(roteiro_id)))
    return saida


def recompensa_do_guardiao(world: dict) -> dict | None:
    """O que o herói ganha ao superar o inimigo final, se ainda não ganhou. Não muda nada."""
    from app.story import mission_markers

    item = RECOMPENSA_GUARDIAO.get(str(world.get("roteiroId") or ""))
    if not item or world.get("recompensaGuardiaoPaga"):
        return None
    progresso = world.get("progressoConclusao") or {}
    marcos = [m["id"] for m in mission_markers(world) if m.get("tipo") == "inimigo"]
    if not marcos or not all(progresso.get(m) for m in marcos):
        return None
    from app.engine.resolve import xp_da_missao

    xp = xp_da_missao(world, XP_GUARDIAO)
    extra = " (Implacável: +50%)" if xp != XP_GUARDIAO else ""
    return {"xp": xp, "item": item, "linha": f"Você ganhou {xp} XP{extra} e encontrou {item}."}


def entregar_na_mochila(satchel: dict, chave: str, item: str) -> dict:
    """Põe um item ganho na mochila persistente, uma vez por chave, e marca como novo (selo "Novo")."""
    recebidas = list(satchel.get("recompensasRecebidas") or [])
    if chave in recebidas:
        return {"ok": True, "repetida": True}
    satchel["recompensasRecebidas"] = [*recebidas, chave][-200:]
    satchel["inventario"] = [*(satchel.get("inventario") or []), item]
    satchel["novos"] = [*(satchel.get("novos") or []), item][-20:]
    return {"ok": True}


def conceder(sheet: dict, pid: str) -> bool:
    """Grava um poder concedido na ficha. False se já tinha ou não existe."""
    tipo = tipo_de(pid)
    chave = {"fonte": "fontes", "habilidade": "habilidades", "tecnica": "tecnicasConcedidas"}.get(tipo)
    if not chave or pid in (sheet.get(chave) or []):
        return False
    sheet[chave] = [*(sheet.get(chave) or []), pid]
    return True


def conceder_recompensas(sheet: dict, world: dict, roteiro_id: str) -> list[str]:
    """Na conclusão de um roteiro: poderes vão para a ficha, itens para a mochila. Uma vez por roteiro."""
    regra = RECOMPENSAS_PODER.get(str(roteiro_id or ""))
    if not regra or roteiro_id in (sheet.get("recompensasPoder") or []):
        return []
    sheet["recompensasPoder"] = [*(sheet.get("recompensasPoder") or []), roteiro_id]
    linhas = []
    for pid in regra.get("poderes") or []:
        if conceder(sheet, pid):
            linhas.append(f"Novo poder: {nome_de(pid)}.")
    for feito in regra.get("feitos") or []:
        if feito not in (sheet.get("feitos") or []):
            sheet["feitos"] = [*(sheet.get("feitos") or []), feito]
    if regra.get("itens"):
        world["inventario"] = [*(world.get("inventario") or []), *regra["itens"]]
        # Fase 1e: os lendários da Cicatriz chegam como épicos (mesmo item e efeito; app/items.py).
        from app.items import CAMPO_HISTORIA_EPICA, LENDARIOS_DA_CICATRIZ, descrever

        epicos = [nome for nome in regra["itens"] if descrever(nome)["id"] in LENDARIOS_DA_CICATRIZ]
        if epicos:
            ja = [str(x) for x in sheet.get(CAMPO_HISTORIA_EPICA) or []]
            sheet[CAMPO_HISTORIA_EPICA] = [*ja, *(descrever(n)["id"] for n in epicos if descrever(n)["id"] not in ja)]
        nomes = [f"{nome} (épico)" if nome in epicos else nome for nome in regra["itens"]]
        linhas.append("Na mochila: " + ", ".join(nomes) + ".")
    return linhas


def aprender_com_instrutor(sheet: dict, satchel: dict, instrutor_id: str, pid: str) -> dict:
    instrutor = INSTRUTORES.get(str(instrutor_id or ""))
    if instrutor is None or pid not in instrutor["ensina"]:
        return {"ok": False, "linhas": ["Esse instrutor não ensina isso."]}
    if pid in poderes_da_ficha(sheet)["todos"]:
        return {"ok": False, "linhas": [f"Você já tem {nome_de(pid)}."]}
    preco = int(instrutor["ensina"][pid])
    runas = int(satchel.get("runas") or 0)
    if runas < preco:
        return {"ok": False, "linhas": [f"{instrutor['nome']} cobra {preco} Runas; você tem {runas}."]}
    satchel["runas"] = runas - preco
    conceder(sheet, pid)
    return {"ok": True, "linhas": [f"{instrutor['nome']} ensina {nome_de(pid)} (-{preco} Runas)."]}


def instrutores_publicos(sheet: dict) -> list[dict]:
    ja = set(poderes_da_ficha(sheet)["todos"])
    return [{"id": iid, "nome": i["nome"], "local": i["local"], "fala": i["fala"], "retrato": RETRATO_INSTRUTOR.get(iid, ""),
             "ensina": [{"id": pid, "nome": nome_de(pid), "tipo": tipo_de(pid), "preco": preco, "jaTem": pid in ja, "regra": regra_de(pid)}
                        for pid, preco in i["ensina"].items()]}
            for iid, i in INSTRUTORES.items()]


# ---------------------------------------------------------------- Etapa 6: kit do arquétipo

def kit_do_arquetipo(arquetipo_id: str) -> dict | None:
    from app.catalog import ARCHETYPES_BY_ID

    row = ARCHETYPES_BY_ID.get(str(arquetipo_id or ""))
    return dict(row["kit"]) if row and row.get("kit") else None


def arquetipo_para(classe: str, subclasse: str = "", preferido: str = "") -> str:
    """Arquétipo do kit: o escolhido na criação, se bater com a classe; senão o da classe e subclasse."""
    from app.catalog import ARCHETYPES, ARCHETYPES_BY_ID

    if preferido in ARCHETYPES_BY_ID and ARCHETYPES_BY_ID[preferido]["classe"] == classe:
        return preferido
    mesmo = [a for a in ARCHETYPES if a["classe"] == classe]
    exato = next((a for a in mesmo if a["subclasse"] == subclasse), None)
    if exato:
        return exato["id"]
    return mesmo[0]["id"] if mesmo else ""


# ---------------------------------------------------------------- criação livre: kit editável

PECAS_KIT = ("fonte", "habilidade", "tecnica")
# Fontes que só funcionam com técnicas ou com reserva de PE: o traço Nulo não tem nenhuma das duas.
FONTES_QUE_PEDEM_TECNICA = frozenset({"folego", "voto", "pacto", "afinidade", "invocacao"})


def tecnicas_de_kit() -> list[str]:
    """Técnicas que cabem no kit inicial: os pergaminhos de círculo 1 (as mesmas que os 25 arquétipos usam)."""
    from app.techniques import TECNICAS

    return [tid for tid, t in TECNICAS.items()
            if tid.startswith("magia_") and t.get("fonte") == "pergaminho" and t["circulo"] == 1]


def opcoes_kit() -> dict:
    """O que o jogador pode pôr em cada peça do kit na criação (só leitura, para a tela)."""
    from app.engine.fontes import FONTES
    from app.engine.habilidades import HABILIDADES

    def item(pid: str) -> dict:
        return {"id": pid, "nome": nome_de(pid), "regra": regra_de(pid), "pedeTecnica": pid in FONTES_QUE_PEDEM_TECNICA}

    return {
        "fonte": [item(pid) for pid in FONTES],
        "habilidade": [item(pid) for pid in HABILIDADES],
        "tecnica": [item(pid) for pid in tecnicas_de_kit()],
    }


def bloqueado_pelo_nulo(pid: str) -> bool:
    """Peça que o traço Nulo não usa: técnica ou fonte que pede técnica."""
    return pid in FONTES_QUE_PEDEM_TECNICA or tipo_de(pid) == "tecnica"


def conflitos_com_nulo(kit: dict) -> list[str]:
    """Peças do kit que o traço Nulo não consegue usar (dependem de técnica ou de PE)."""
    saida = []
    if kit.get("fonte") in FONTES_QUE_PEDEM_TECNICA:
        saida.append(nome_de(kit["fonte"]))
    if kit.get("tecnica"):
        saida.append(nome_de(kit["tecnica"]))
    return saida


def validar_kit_personalizado(pedido, arquetipo_id: str, traco: str = "") -> dict:
    """Confere a troca de peças pedida na criação e devolve só o que difere do kit do arquétipo.

    Recusa (ValueError) o que quebraria o jogo: poder que não existe, peça no lugar errado, técnica
    acima do círculo 1 e, com o traço Nulo, fonte ou técnica que dependem de técnica.
    """
    base = kit_do_arquetipo(arquetipo_id) or {}
    if pedido in (None, ""):
        pedido = {}
    if not isinstance(pedido, dict):
        raise ValueError("Poderes iniciais inválidos.")
    extras = set(pedido) - set(PECAS_KIT)
    if extras:
        raise ValueError("Poderes iniciais: só dá para trocar fonte, habilidade e técnica.")
    tecnicas = set(tecnicas_de_kit())
    trocas: dict[str, str] = {}
    for peca in PECAS_KIT:
        if peca not in pedido:
            continue
        valor = pedido[peca]
        if valor is None:
            valor = ""
        if not isinstance(valor, str):
            raise ValueError("Poderes iniciais inválidos.")
        if peca == "tecnica":
            if valor and valor not in tecnicas:
                raise ValueError("Essa técnica não existe ou não cabe no começo (só círculo 1).")
        elif not valor:
            raise ValueError(f"Escolha uma {'fonte de poder' if peca == 'fonte' else 'habilidade'}.")
        elif tipo_de(valor) != peca:
            raise ValueError("Esse poder não existe no jogo.")
        if valor != (base.get(peca) or ""):
            trocas[peca] = valor
    final = {peca: trocas.get(peca, base.get(peca) or "") for peca in PECAS_KIT}
    if traco == "nulo":
        conflitos = conflitos_com_nulo(final)
        if conflitos:
            raise ValueError("Com o traço Nulo o herói não usa técnicas nem Pontos de Energia: troque "
                             + " e ".join(conflitos) + ".")
    return trocas


def _kit_com_trocas(arquetipo_id: str, personalizado: dict | None = None) -> dict | None:
    kit = kit_do_arquetipo(arquetipo_id)
    if not kit:
        return None
    for peca, valor in (personalizado or {}).items():
        if peca in PECAS_KIT and isinstance(valor, str) and (not valor and peca == "tecnica" or tipo_de(valor) == peca):
            kit[peca] = valor
    return kit


def poderes_do_kit(arquetipo_id: str, nivel: int, personalizado: dict | None = None) -> tuple[list[str], list[dict]]:
    """(poderes ativos do kit, trilha com o nível de cada passo). `personalizado` = peças trocadas na criação."""
    kit = _kit_com_trocas(arquetipo_id, personalizado)
    if not kit:
        return [], []
    base = [pid for pid in (kit.get("fonte"), kit.get("habilidade"), kit.get("tecnica")) if pid]
    trilha = [{"id": pid, "nome": nome_de(pid), "nivel": NIVEIS_TRILHA[min(i, len(NIVEIS_TRILHA) - 1)]}
              for i, pid in enumerate(kit.get("trilha") or [])]
    ativos = base + [passo["id"] for passo in trilha if nivel >= passo["nivel"]]
    return ativos, trilha


def poderes_da_ficha(sheet: dict | None) -> dict:
    """Tudo que o herói tem, por tipo: concedido (gravado) + subclasse + kit e trilha (derivados)."""
    sheet = sheet or {}
    nivel = int(sheet.get("nivel") or 1)
    derivados = []
    if nivel >= NIVEL_SUBCLASSE and sheet.get("subclasse") in SUBCLASSE_PODERES:
        derivados.append(SUBCLASSE_PODERES[sheet["subclasse"]])
    if sheet.get("arquetipoKit"):
        derivados.extend(poderes_do_kit(sheet["arquetipoKit"], nivel, sheet.get("kitPersonalizado"))[0])
    if sheet.get("traco") == "nulo":
        # Anti-magia (criação livre, Fase 3): passo da trilha que pede técnica não chega ao Nulo.
        derivados = [pid for pid in derivados if not bloqueado_pelo_nulo(pid)]
    saida = {"fonte": list(sheet.get("fontes") or []), "habilidade": list(sheet.get("habilidades") or []),
             "tecnica": list(sheet.get("tecnicasConcedidas") or [])}
    for pid in derivados:
        tipo = tipo_de(pid)
        if tipo and pid not in saida[tipo]:
            saida[tipo].append(pid)
    saida["todos"] = [*saida["fonte"], *saida["habilidade"], *saida["tecnica"]]
    return saida


def kit_publico(sheet: dict) -> dict | None:
    aid = sheet.get("arquetipoKit") or ""
    trocas = sheet.get("kitPersonalizado") or {}
    kit = _kit_com_trocas(aid, trocas)
    if not kit:
        return None
    from app.catalog import ARCHETYPES_BY_ID

    _ativos, trilha = poderes_do_kit(aid, int(sheet.get("nivel") or 1), trocas)
    nivel = int(sheet.get("nivel") or 1)
    nulo = sheet.get("traco") == "nulo"
    return {
        "arquetipo": ARCHETYPES_BY_ID[aid]["nome"],
        "iniciais": [{"id": pid, "nome": nome_de(pid), "tipo": tipo_de(pid)}
                     for pid in (kit.get("fonte"), kit.get("habilidade"), kit.get("tecnica")) if pid],
        "pecas": {peca: kit.get(peca) or "" for peca in PECAS_KIT},
        "personalizado": bool(trocas),
        "item": nome_de(kit["item"]) if kit.get("item") else "",
        "trilha": [{**passo, "liberado": nivel >= passo["nivel"] and not (nulo and bloqueado_pelo_nulo(passo["id"])),
                    **({"bloqueado": "Nulo"} if nulo and bloqueado_pelo_nulo(passo["id"]) else {})} for passo in trilha],
        "itensSugeridos": [nome_de(i) for i in kit.get("itensSugeridos") or []],
    }


def aplicar_kit(sheet: dict, satchel: dict | None, arquetipo_id: str, trocas: dict | None = None) -> list[str]:
    """Na criação (ou no botão das fichas antigas, uma vez só): grava o arquétipo do kit e entrega o item.

    `trocas` (já validadas por validar_kit_personalizado) ficam em `kitPersonalizado`; sem trocas, nada é
    gravado além do arquétipo, e a ficha segue derivada da tabela como antes."""
    kit = kit_do_arquetipo(arquetipo_id)
    if not kit or sheet.get("kitPoderesRecebido"):
        return []
    sheet["arquetipoKit"] = arquetipo_id
    if trocas:
        sheet["kitPersonalizado"] = dict(trocas)
    sheet["kitPoderesRecebido"] = True
    linhas = ["Seus poderes iniciais: " + ", ".join(p["nome"] for p in kit_publico(sheet)["iniciais"]) + "."]
    if kit.get("item") and satchel is not None:
        from app.items import ITEMS

        satchel["inventario"] = [*(satchel.get("inventario") or []), ITEMS[kit["item"]]["nome"]]
        linhas.append(f"Na mochila: {ITEMS[kit['item']]['nome']}.")
    return linhas


def validar() -> list[str]:
    """Todo arquétipo tem kit válido; toda subclasse, instrutor e recompensa aponta para algo que existe."""
    from app.catalog import ARCHETYPES, SUBCLASSES
    from app.items import ITEMS, descrever

    erros = []
    for a in ARCHETYPES:
        kit = a.get("kit")
        if not kit:
            erros.append(f"{a['id']}: sem kit")
            continue
        if tipo_de(kit.get("fonte", "")) != "fonte":
            erros.append(f"{a['id']}: fonte inválida")
        if tipo_de(kit.get("habilidade", "")) != "habilidade":
            erros.append(f"{a['id']}: habilidade inválida")
        if kit.get("tecnica"):
            from app.techniques import TECNICAS

            if tipo_de(kit["tecnica"]) != "tecnica" or TECNICAS[kit["tecnica"]]["circulo"] > 1:
                erros.append(f"{a['id']}: técnica inválida (precisa ser de círculo baixo)")
        if a.get("traco") == "nulo" and (conflitos_com_nulo(kit) or any(
                pid in FONTES_QUE_PEDEM_TECNICA or tipo_de(pid) == "tecnica" for pid in kit.get("trilha") or [])):
            erros.append(f"{a['id']}: traço Nulo com poder que depende de técnica")
        if kit.get("arma"):
            from app.engine.equipment import opcoes_item_inicial

            if kit["arma"] not in {op["id"] for op in opcoes_item_inicial(a["classe"])}:
                erros.append(f"{a['id']}: arma {kit['arma']} não é opção de arma inicial da classe")
        for pid in kit.get("trilha") or []:
            if not tipo_de(pid):
                erros.append(f"{a['id']}: trilha com id desconhecido {pid}")
        for iid in [kit.get("item")] + list(kit.get("itensSugeridos") or []):
            if iid and iid not in ITEMS:
                erros.append(f"{a['id']}: item desconhecido {iid}")
            elif iid and ITEMS[iid]["raridade"] in {"lendario", "mitico"}:
                erros.append(f"{a['id']}: item lendário não entra no kit")
    todas = {s for lista in SUBCLASSES.values() for s in lista}
    for sub, pid in SUBCLASSE_PODERES.items():
        if sub not in todas or not tipo_de(pid):
            erros.append(f"subclasse {sub}: inválida")
    for iid, inst in INSTRUTORES.items():
        for pid in inst["ensina"]:
            if not tipo_de(pid):
                erros.append(f"instrutor {iid}: {pid} desconhecido")
    for rid, regra in RECOMPENSAS_PODER.items():
        for pid in regra.get("poderes") or []:
            if not tipo_de(pid):
                erros.append(f"recompensa {rid}: {pid} desconhecido")
        for nome in regra.get("itens") or []:
            if not descrever(nome)["id"]:
                erros.append(f"recompensa {rid}: item {nome} desconhecido")
    return erros
