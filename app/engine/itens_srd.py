"""Itens mágicos do SRD 5.2.1, Etapa 1, Parte 1: Comum e Incomum (docs/srd52-comparacao.md).

Cada peça é escrita aqui com os efeitos que o motor aplica (app/engine/effects.py) e entra em EQUIPMENT
(app/engine/equipment.py). `catalogo` diz raridade, descrição e de onde vem; `origem_srd` é o registro do
catálogo do SRD (`magic-items:<index>`), só para rastrear e para a atribuição. O motor não lê data/srd52/.

Nomes originais (regra de nomes de docs/referencias/prompt-poderes-habilidades-itens.md); ids pela função.
Preço em Runas na faixa dos incomuns do jogo (300 a 500) fica em app/shop.py.
"""

from __future__ import annotations

from typing import Any


def _v(pericia: str) -> dict:
    return {"tipo": "vantagem_pericia", "pericia": pericia}


def _uso(usos: int, descricao: str, **faz: Any) -> dict:
    return {"tipo": "uso_por_missao", "usos": usos, "descricao": descricao, **faz}


def _peca(pid: str, nome: str, slot: str, srd: str, descricao: str, efeitos: list | None = None,
          raridade: str = "incomum", **mecanica: Any) -> dict:
    return {"id": pid, "nome": nome, "slot": slot, "efeitos": list(efeitos or []), **mecanica,
            "catalogo": {"raridade": raridade, "descricao": descricao, "origem": ["loja"]},
            "origem_srd": f"magic-items:{srd}"}


_PASSIVOS = [
    _peca("capuz_corredor", "o Capuz do Corredor", "manto", "cloak-of-elvenkind",
          "Capuz cinza de quem atravessa os corredores do Rasgo sem ser notado. Vantagem em Furtividade.", [_v("furtividade")]),
    _peca("botas_geada_mansa", "as Botas da Geada Mansa", "pes", "boots-of-the-winterlands",
          "Forradas de pele que guarda o calor de quem as calça. Resistência a frio.", [{"tipo": "resistencia", "dano": "frio"}]),
    _peca("lentes_mirante", "as Lentes do Mirante", "cabeca", "eyes-of-the-eagle",
          "Duas lentes de vigia que trazem o longe para perto. Vantagem em Percepção.", [_v("percepcao")]),
    _peca("luvas_escalador", "as Luvas do Escalador", "maos", "gloves-of-swimming-and-climbing",
          "Palmas ásperas que não escorregam em pedra nem em corda molhada. Vantagem em Atletismo.", [_v("atletismo")]),
    _peca("chapeu_espelho", "o Chapéu do Espelho", "cabeca", "hat-of-disguise",
          "Por dentro da aba há um espelho do Avesso: quem o usa veste outro rosto. Vantagem em Enganação.", [_v("enganacao")]),
    _peca("seixo_bom_agouro", "o Seixo do Bom Agouro", "acessorio", "stone-of-good-luck-luckstone",
          "Pedra lisa que cai sempre do mesmo lado. +1 em todas as resistências.",
          [{"tipo": "salvaguarda", "atributo": "todas", "bonus": 1}]),
    _peca("malha_fio_claro", "a Malha de Fio Claro", "armadura", "mithral-armor",
          "Cota de malha de um metal claro e leve: não pede Força e não faz barulho.", [],
          tipoArmadura="pesada", caBase=16, agiMax=0, forcaMin=0),
    _peca("varinha_rangido", "a Varinha do Rangido", "acessorio", "wand-of-secrets",
          "Range quando passa perto de porta escondida ou armadilha. Vantagem em Investigação.", [_v("investigacao")]),
    _peca("batuta_compasso", "a Batuta do Compasso", "acessorio", "wand-of-the-war-mage-1",
          "Batuta de bronze do Metrônomo que marca o tempo da técnica. +1 no ataque das técnicas.",
          [{"tipo": "bonus_ataque", "bonus": 1, "tecnica": True}]),
    _peca("aljava_funda", "a Aljava Funda", "acessorio", "efficient-quiver",
          "Por dentro é maior do que por fora. +5 espaços na mochila.", [{"tipo": "espaco_mochila", "bonus": 5}]),
]

_CENA = [
    _peca("amuleto_sem_rastro", "o Amuleto Sem Rastro", "acessorio", "amulet-of-proof-against-detection-and-location",
          "Quem o usa não é achado por adivinhação nem por magia que procura. O narrador recebe isso como fato."),
    _peca("botas_passo_largo", "as Botas do Passo Largo", "pes", "boots-of-striding-and-springing",
          "Cada passo vai mais longe e cada salto vai mais alto. Vantagem em Acrobacia.", [_v("acrobacia")]),
    _peca("capa_guelras", "a Capa de Guelras", "manto", "cloak-of-the-manta-ray",
          "Com o capuz posto, respira debaixo d'água.", [_uso(3, "respira debaixo d'água nesta cena")]),
    _peca("jarra_sem_fundo", "a Jarra Sem Fundo", "acessorio", "decanter-of-endless-water",
          "Verte água sem parar; o jato forte empurra quem está na frente.",
          [_uso(3, "o jato da jarra empurra o inimigo da frente", empurra=True)]),
    _peca("po_leito_seco", "o Pó do Leito Seco", "acessorio", "dust-of-dryness",
          "Uma pitada seca a água de uma zona inteira.", [_uso(1, "a água da zona vira pó")]),
    _peca("barra_teimosa", "a Barra Teimosa", "acessorio", "immovable-rod",
          "Com um clique, trava no ar e não sai do lugar, nem com o peso de uma carroça.",
          [_uso(3, "a barra trava no ar e aguenta muito peso")]),
    _peca("colar_ar_limpo", "o Colar do Ar Limpo", "acessorio", "necklace-of-adaptation",
          "Deixa o ar sempre limpo para quem o usa: fumaça, gás ou água.", [_uso(3, "respira ar limpo nesta cena")]),
    _peca("anel_salto", "o Anel do Salto", "acessorio", "ring-of-jumping", "Salta três vezes mais longe. Vantagem em Atletismo.",
          [_v("atletismo")]),
    _peca("anel_mente_fechada", "o Anel da Mente Fechada", "acessorio", "ring-of-mind-shielding",
          "Ninguém lê os pensamentos de quem o usa. O narrador recebe isso como fato."),
    _peca("anel_nado", "o Anel do Nado", "acessorio", "ring-of-swimming", "Nada como peixe. Vantagem em Atletismo.",
          [_v("atletismo")]),
    _peca("anel_passo_seco", "o Anel do Passo Seco", "acessorio", "ring-of-water-walking",
          "Anda sobre água, lama e neve como em chão firme.", [_uso(3, "anda sobre a água nesta cena")]),
    _peca("corda_obediente", "a Corda Obediente", "acessorio", "rope-of-climbing",
          "Sobe, amarra e desamarra sozinha quando mandam.", [_uso(3, "a corda sobe e amarra sozinha")]),
    _peca("pedras_gemeas", "as Pedras Gêmeas", "acessorio", "sending-stones",
          "Duas pedras de um mesmo seixo: o que se diz a uma, a outra repete.",
          [_uso(1, "um recado curto chega a quem tem a outra pedra")]),
    _peca("sapatilhas_parede", "as Sapatilhas de Parede", "pes", "slippers-of-spider-climbing",
          "Grudam em parede e teto como se fossem chão.", [_uso(3, "anda em paredes e tetos nesta cena")]),
    _peca("elmo_pensamento_alto", "o Elmo do Pensamento Alto", "cabeca", "helm-of-telepathy",
          "Ouve o que alguém pensa, se pensar alto.",
          [_uso(3, "você ouve o que o NPC da cena pensa agora (só o que a ficha dele já tem)")]),
    _peca("medalhao_escuta", "o Medalhão da Escuta", "acessorio", "medallion-of-thoughts",
          "Encostado no peito, escuta o pensamento de quem está perto.",
          [_uso(3, "você ouve o que o NPC da cena pensa agora (só o que a ficha dele já tem)")]),
    _peca("flauta_ratos", "a Flauta dos Ratos", "acessorio", "pipes-of-the-sewers",
          "Os ratos da cena se acalmam ou vêm ao chamado.", [_uso(3, "os ratos da cena atendem à flauta")]),
    _peca("periapto_sangue_limpo", "o Periapto do Sangue Limpo", "acessorio", "periapt-of-health",
          "Quem o usa não pega doença. O narrador recebe isso como fato."),
    _peca("veste_remendos", "a Veste dos Remendos", "manto", "robe-of-useful-items",
          "Cada remendo arrancado vira um objeto comum: corda, escada curta, lanterna ou adaga.",
          [_uso(3, "um remendo vira um objeto comum (corda, escada curta, lanterna ou adaga)")]),
    _peca("varinha_faro_arcano", "a Varinha do Faro Arcano", "acessorio", "wand-of-magic-detection",
          "Esquenta perto de magia.", [_uso(3, "a varinha esquenta: você sabe o que a cena tem de mágico")]),
    # SRD 5.2.1, Etapa 4, Lote M2: a varinha dos Dardos de Tinta (a magia magic-missile, 3 vezes por missão).
    _peca("varinha_dardos_tinta", "a Varinha dos Dardos de Tinta", "acessorio", "wand-of-magic-missiles",
          "Três dardos de tinta que nunca erram.",
          [_uso(3, "três dardos de tinta saem da ponta", alvo="inimigo", dano=[3, 4], danoMais=3, tipoDano="energia",
                nuncaErra=True)]),
]


def _cond(usos: int, descricao: str, condicao: str, alvo: str, cd: int, salvaguarda: str, rodadas: int, **resto: Any) -> dict:
    return _uso(usos, descricao, condicao=condicao, alvo=alvo, cd=cd, salvaguarda=salvaguarda, rodadas=rodadas, **resto)


_MOTOR = [
    _peca("escudo_primeiro_alarme", "o Escudo do Primeiro Alarme", "escudo", "sentinel-shield",
          "Um olho pintado no metal que nunca dorme. +2 na iniciativa e vantagem em Percepção.",
          [{"tipo": "iniciativa", "bonus": 2}, _v("percepcao")], bonusCA=2),
    _peca("bracadeiras_arqueiro", "as Braçadeiras do Arqueiro", "maos", "bracers-of-archery",
          "Couro que firma o pulso na hora do tiro. +2 no dano à distância.",
          [{"tipo": "bonus_dano", "bonus": 2, "distancia": True}]),
    _peca("botas_passo_alto", "as Botas do Passo Alto", "pes", "winged-boots",
          "Pequenas asas no calcanhar: troca de zona sem ataque de oportunidade.", [{"tipo": "passo_livre"}]),
    _peca("vassoura_telhas", "a Vassoura das Telhas", "acessorio", "broom-of-flying",
          "Voa baixo, por cima das telhas: troca de zona sem ataque de oportunidade.", [{"tipo": "passo_livre"}]),
    _peca("diadema_brasa", "o Diadema da Brasa", "cabeca", "circlet-of-blasting",
          "Uma vez por missão, solta da testa um raio de brasa (4d6 fogo; Agilidade CD 13 reduz à metade).",
          [_uso(1, "um raio de brasa salta do diadema", alvo="inimigo", dano=[4, 6], tipoDano="fogo", cd=13, salvaguarda="agilidade")]),
    _peca("olhos_encanto", "os Olhos do Encanto", "cabeca", "eyes-of-charming",
          "Lentes que fazem quem olha querer agradar (Enfeitiçado, Essência CD 13).",
          [_cond(3, "um olhar que encanta", "enfeiticado", "inimigo", 13, "essencia", 3)]),
    _peca("varinha_fio_preso", "a Varinha do Fio Preso", "acessorio", "wand-of-web",
          "Lança fios grudentos na zona (Contido, Agilidade CD 15).",
          [_cond(3, "fios grudentos cobrem a zona", "contido", "inimigos", 15, "agilidade", 2)]),
    _peca("po_sumico", "o Pó do Sumiço", "acessorio", "dust-of-disappearance",
          "Uma pitada jogada para cima: quem está debaixo some por um tempo (Invisível).",
          [_uso(1, "o pó cai e você some", condicao="invisivel", alvo="proprio", rodadas=3)]),
    _peca("po_engasgo", "o Pó do Engasgo", "acessorio", "dust-of-sneezing-and-choking",
          "Quem respira não consegue parar de tossir (Incapacitado, Vigor CD 15).",
          [_cond(1, "uma nuvem de pó que faz tossir", "incapacitado", "inimigos", 15, "vigor", 2)]),
    _peca("garrafa_fumaca", "a Garrafa de Fumaça Densa", "acessorio", "eversmoking-bottle",
          "Destampada, enche a zona de fumaça (Cego, Vigor CD 13).",
          [_cond(3, "a fumaça enche a zona", "cego", "inimigos", 13, "vigor", 1)]),
    _peca("gema_clarao", "a Gema do Clarão", "acessorio", "gem-of-brightness",
          "Solta um clarão que cega (Cego, Vigor CD 15).",
          [_cond(3, "um clarão branco", "cego", "inimigo", 15, "vigor", 1)]),
    _peca("flauta_arrepio", "a Flauta do Arrepio", "acessorio", "pipes-of-haunting",
          "Uma melodia que dá medo (Amedrontado, Essência CD 15).",
          [_cond(3, "uma melodia que arrepia", "amedrontado", "inimigos", 15, "essencia", 2)]),
    _peca("baralho_figuras", "o Baralho das Figuras", "acessorio", "deck-of-illusions",
          "Cada carta jogada vira a figura de uma criatura, que some quando tocada.",
          [_uso(3, "uma carta vira a figura de uma criatura (ilusão; some ao ser tocada)")]),
    _peca("leque_lufada", "o Leque da Lufada", "acessorio", "wind-fan",
          "Uma lufada que empurra o inimigo da frente.", [_uso(3, "uma lufada forte", empurra=True)]),
    _peca("lanterna_contorno", "a Lanterna do Contorno", "acessorio", "lantern-of-revealing",
          "A luz dela mostra o contorno do que está invisível.",
          [_uso(3, "a luz mostra o contorno de quem estava invisível", tiraCondicao="invisivel", alvo="inimigos")]),
    _peca("luvas_apanhar", "as Luvas de Apanhar", "maos", "gloves-of-missile-snaring",
          "Agarram no ar uma flecha ou pedra que vem na sua direção.",
          [_uso(3, "você apanha no ar o projétil que vinha (o narrador conta; o dano daquele tiro não vem)")]),
    _peca("perola_folego", "a Pérola do Fôlego", "acessorio", "pearl-of-power",
          "Devolve um pouco de energia uma vez por missão (PE como o Elixir de Bronze).", [_uso(1, "a pérola devolve o fôlego", pe=True)]),
    _peca("oculos_breu", "os Óculos do Breu", "cabeca", "goggles-of-night", "Lentes escuras que enxergam no escuro.",
          [{"tipo": "visao_escuro"}]),
    _peca("manoplas_ogro", "as Manoplas do Ogro", "maos", "gauntlets-of-ogre-power", "Força pelo menos 19 enquanto vestidas.",
          [{"tipo": "atributo_minimo", "atributo": "forca", "valor": 19}]),
    _peca("tiara_intelecto", "a Tiara do Intelecto", "cabeca", "headband-of-intellect",
          "Intelecto pelo menos 19 enquanto vestida.", [{"tipo": "atributo_minimo", "atributo": "intelecto", "valor": 19}]),
    _peca("couraca_inquebravel", "a Couraça Inquebrável", "armadura", "adamantine-armor",
          "Placas de um metal que não racha: crítico contra quem veste vira acerto normal.",
          [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}, {"tipo": "sem_critico"}],
          tipoArmadura="pesada", caBase=18, agiMax=0, forcaMin=15),
    _peca("periapto_ferida_fechada", "o Periapto da Ferida Fechada", "acessorio", "periapt-of-wound-closure",
          "A 0 PV, estabiliza sozinho; os dados de vida curam o dobro.", [{"tipo": "fecha_feridas"}]),
    _peca("bolsa_bichos", "a Bolsa de Bichos", "acessorio", "bag-of-tricks",
          "De dentro sai uma fera que luta ao seu lado (os números do Eco Invocado).",
          [_uso(1, "uma fera sai da bolsa", eco="a fera da bolsa")]),
    _peca("gema_elemento", "a Gema do Elemento", "acessorio", "elemental-gem",
          "Quebrada, solta um elemental que luta ao seu lado (os números do Eco Invocado).",
          [_uso(1, "um elemental sai da gema", eco="o elemental da gema")]),
]


def _arma_de_tempera(base: dict, pid: str, nome: str) -> dict:
    """A arma +1 do SRD: a mesma arma do jogo com +1 no ataque e no dano."""
    copia = {k: v for k, v in base.items() if k not in {"id", "nome", "slot"}}
    return _peca(pid, nome, base["slot"], "weapon-1",
                 f"{nome[0].upper() + nome[1:]}: temperada de novo por um mestre. +1 no ataque e no dano.",
                 [{"tipo": "bonus_ataque", "bonus": 1}, {"tipo": "bonus_dano", "bonus": 1}], **copia)


def montar(base: dict[str, Any]) -> dict[str, Any]:
    """As peças da Parte 1, com as armas e o broquel prontos (+1) feitos a partir das peças do jogo."""
    pecas = [*_PASSIVOS, *_CENA, *_MOTOR]
    pecas += [
        _arma_de_tempera(base["espada_longa"], "espada_longa_tempera", "a espada longa de têmpera"),
        _arma_de_tempera(base["adaga"], "adaga_tempera", "a adaga de têmpera"),
        _arma_de_tempera(base["maca"], "maca_tempera", "a maça de têmpera"),
        _arma_de_tempera(base["arco_longo"], "arco_longo_tempera", "o arco longo de têmpera"),
        _peca("broquel_tempera", "o broquel de têmpera", "escudo", "shield-1", "Broquel temperado de novo. +1 na defesa.",
              [{"tipo": "ca", "bonus": 1}], bonusCA=2),
        _peca("lamina_alarme", "a Lâmina do Alarme", "arma", "weapon-of-warning",
              "Espada longa que zune antes do perigo. +2 na iniciativa.", [{"tipo": "iniciativa", "bonus": 2}],
              **{k: v for k, v in base["espada_longa"].items() if k not in {"id", "nome", "slot"}}),
        _peca("cajado_serpente", "o Cajado da Serpente", "arma", "staff-of-the-python",
              "Bordão que, jogado ao chão, vira uma serpente que luta ao seu lado (os números do Eco Invocado).",
              [_uso(1, "o cajado vira uma serpente", eco="a serpente do cajado")],
              **{k: v for k, v in base["bordao"].items() if k not in {"id", "nome", "slot"}}),
    ]
    return {p["id"]: p for p in pecas}


# Consumíveis (app/items.py): efeitos até o fim da missão (effects.aplicar_temporarios).
def _pocao(nome: str, srd: str, descricao: str, efeitos: list, raridade: str = "incomum", colateral: str = "") -> dict:
    return {"nome": nome, "categoria": "consumivel", "raridade": raridade, "empilhavel": True, "descricao": descricao,
            "origem": ["loja"], "mecanica": {"cura": None, "colateral": colateral, "efeitos": efeitos},
            "origem_srd": f"magic-items:{srd}"}


def _resistir(dano: str) -> dict:
    return {"tipo": "resistencia", "dano": dano}


CONSUMIVEIS: dict[str, Any] = {
    "oleo_liso": _pocao("Óleo Liso", "oil-of-slipperiness", "Escorrega de amarras: tira uma condição e dá vantagem em "
                        "Acrobacia até o fim da missão.", [_v("acrobacia")], colateral="limpa"),
    "filtro_encanto": _pocao("Filtro do Encanto", "philter-of-love", "Quem bebe fica encantado com a primeira pessoa que vê; "
                             "vantagem em Persuasão com ela até o fim da missão.", [_v("persuasao")]),
    "pocao_fera_mansa": _pocao("Poção da Fera Mansa", "potion-of-animal-friendship",
                               "As feras ficam mansas: vantagem em Adestrar Animais até o fim da missão.", [_v("adestrar_animais")]),
    "pocao_escalada": _pocao("Poção da Escalada", "potion-of-climbing", "Vantagem em Atletismo até o fim da missão.",
                             [_v("atletismo")], raridade="comum"),
    "pocao_gigante_breve": _pocao("Poção do Gigante Breve", "potion-of-growth",
                                  "Cresce por um tempo: +1d4 de dano e vantagem em Atletismo até o fim da missão.",
                                  [{"tipo": "dano_extra", "dado": 4}, _v("atletismo")]),
    "pocao_pele_firme_fogo": _pocao("Poção da Pele Firme (fogo)", "potion-of-resistance",
                                    "Resistência a fogo até o fim da missão.", [_resistir("fogo")]),
    "pocao_pele_firme_frio": _pocao("Poção da Pele Firme (frio)", "potion-of-resistance",
                                    "Resistência a frio até o fim da missão.", [_resistir("frio")]),
    "pocao_pele_firme_veneno": _pocao("Poção da Pele Firme (veneno)", "potion-of-resistance",
                                      "Resistência a veneno até o fim da missão.", [_resistir("veneno")]),
    "pocao_guelras": _pocao("Poção das Guelras", "potion-of-water-breathing", "Respira debaixo d'água até o fim da missão.",
                            [{"tipo": "uso_por_missao", "usos": 1, "descricao": "respira debaixo d'água"}]),
    # Parece Poção de Cura e envenena (o colateral do Tônico Instável). Não se vende: só aparece em história.
    "frasco_enganoso": {**_pocao("Frasco Enganoso", "potion-of-poison", "Parece uma Poção de Cura. Não cura e envenena.",
                                 [], colateral="veneno"), "origem": ["historia"]},
}

# Preço em Runas de cada peça e consumível à venda na Loja do Porto (app/shop.py).
PRECOS: dict[str, int] = {
    **{pid: 400 for pid in ("capuz_corredor", "botas_geada_mansa", "lentes_mirante", "luvas_escalador", "chapeu_espelho",
                            "seixo_bom_agouro", "batuta_compasso", "elmo_pensamento_alto", "medalhao_escuta",
                            "veste_remendos", "escudo_primeiro_alarme", "bracadeiras_arqueiro", "botas_passo_alto",
                            "vassoura_telhas", "diadema_brasa", "olhos_encanto", "varinha_fio_preso", "po_sumico",
                            "po_engasgo", "garrafa_fumaca", "gema_clarao", "flauta_arrepio", "baralho_figuras",
                            "leque_lufada", "lanterna_contorno", "luvas_apanhar", "perola_folego", "oculos_breu",
                            "periapto_ferida_fechada", "bolsa_bichos", "gema_elemento", "lamina_alarme", "cajado_serpente")},
    **{pid: 300 for pid in ("varinha_rangido", "aljava_funda", "amuleto_sem_rastro", "botas_passo_largo", "capa_guelras",
                            "jarra_sem_fundo", "po_leito_seco", "barra_teimosa", "colar_ar_limpo", "anel_salto",
                            "anel_mente_fechada", "anel_nado", "anel_passo_seco", "corda_obediente", "pedras_gemeas",
                            "sapatilhas_parede", "flauta_ratos", "periapto_sangue_limpo", "varinha_faro_arcano",
                            "varinha_dardos_tinta")},
    **{pid: 450 for pid in ("malha_fio_claro", "espada_longa_tempera", "adaga_tempera", "maca_tempera",
                            "arco_longo_tempera", "broquel_tempera")},
    "manoplas_ogro": 500, "tiara_intelecto": 500, "couraca_inquebravel": 1800,
    **{pid: 150 for pid in ("oleo_liso", "filtro_encanto", "pocao_fera_mansa", "pocao_gigante_breve",
                            "pocao_pele_firme_fogo", "pocao_pele_firme_frio", "pocao_pele_firme_veneno", "pocao_guelras")},
    "pocao_escalada": 50,
}

# Itens que o jogo já tinha e que correspondem a um registro do SRD: só ganham a marca de origem.
JA_EXISTEM: dict[str, str] = {
    "saco_contador": "bag-of-holding", "botas_elficas": "boots-of-elvenkind", "manto_protecao": "cloak-of-protection",
    "luvas_ladrao": "gloves-of-thievery", "broche_anteparo": "brooch-of-shielding", "lente_relojoeiro": "eyes-of-minute-seeing",
    "anel_resistencia_frio": "ring-of-warmth", "pocao_cura": "potions-of-healing", "pocao_maior": "potions-of-healing",
}
