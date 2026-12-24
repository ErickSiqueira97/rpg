"""Itens mágicos do SRD 5.2.1, Etapa 1, Parte 2: os Raros (docs/srd52-comparacao.md).

Mesma forma da Parte 1 (app/engine/itens_srd.py): cada peça traz os efeitos que o motor aplica, `catalogo` e
`origem_srd`. Os efeitos novos da Parte 2 (imunidade, dano contra um tipo de criatura, crítico, ferida, reação de
item, ver o invisível, desviar ataques, resistir a técnica, +2 num atributo, cura e sorteio no uso) estão em
app/engine/effects.py e app/engine/itens_golpe.py. Nenhum teto sobe: o que passa dele foi cortado (a Bola de Brasa
da varinha fica em 6d6; CD 15; atributo fixado em 19).

Os 3 amaldiçoados não vão para a loja: aparecem só por história.
"""

from __future__ import annotations

from typing import Any

from app.engine.itens_srd import _cond, _peca, _pocao, _resistir, _uso, _v

RARO = "raro"
_BASE_FORA = {"id", "nome", "slot", "efeitos", "catalogo", "origem_srd"}


def _p(pid: str, nome: str, slot: str, srd: str, descricao: str, efeitos: list | None = None, **mecanica: Any) -> dict:
    return _peca(pid, nome, slot, srd, descricao, efeitos, raridade=RARO, **mecanica)


def _derivada(base: dict, pid: str, nome: str, srd: str, descricao: str, efeitos: list) -> dict:
    """Uma peça do jogo com efeitos a mais (os da peça base continuam: a cota de malha ainda faz barulho)."""
    copia = {k: v for k, v in base.items() if k not in _BASE_FORA}
    return _p(pid, nome, base["slot"], srd, descricao, [*(base.get("efeitos") or []), *efeitos], **copia)


def _mais(n: int) -> list[dict]:
    return [{"tipo": "bonus_ataque", "bonus": n}, {"tipo": "bonus_dano", "bonus": n}]


def _contra(dado: int, qtd: int, contra: list[str] | None = None, tipo_dano: str = "") -> dict:
    efeito: dict[str, Any] = {"tipo": "dano_extra", "dado": dado, "qtd": qtd}
    if contra:
        efeito["contra"] = contra
    if tipo_dano:
        efeito["tipoDano"] = tipo_dano
    return efeito


def _armas(base: dict[str, Any]) -> list[dict]:
    espada, maca = base["espada_longa"], base["maca"]
    return [
        *(_derivada(base[bid], f"{bid}_tempera_dupla", nome, "weapon-2",
                    f"{nome[0].upper() + nome[1:]}: temperada duas vezes por um mestre. +2 no ataque e no dano.", _mais(2))
          for bid, nome in (("espada_longa", "a espada longa de têmpera dupla"), ("adaga", "a adaga de têmpera dupla"),
                            ("maca", "a maça de têmpera dupla"), ("arco_longo", "o arco longo de têmpera dupla"))),
        _derivada(base["adaga"], "adaga_peconha", "a Adaga da Peçonha", "dagger-of-venom",
                  "Uma vez por missão, a lâmina sua veneno (2d10 de veneno e Envenenado; Vigor CD 15 reduz e evita).",
                  [_cond(1, "a lâmina sua veneno", "envenenado", "inimigo", 15, "vigor", 3, dano=[2, 10], tipoDano="veneno")]),
        _derivada(espada, "matadora_serpes", "a Matadora de Serpes", "dragon-slayer",
                  "Espada longa forjada para caçar dragões. +1 no ataque e no dano; +2d6 contra dragões.",
                  [*_mais(1), _contra(6, 2, ["dragao"])]),
        _derivada(base["machado_grande"], "matadora_colossos", "a Matadora de Colossos", "giant-slayer",
                  "Machado grande que derruba os maiores. +1 no ataque e no dano; +2d6 contra gigantes.",
                  [*_mais(1), _contra(6, 2, ["gigante"])]),
        _derivada(espada, "lamina_acesa", "a Lâmina Acesa", "flame-tongue",
                  "Espada longa que pega fogo na mão de quem a empunha. +2d6 de fogo no acerto.", [_contra(6, 2, tipo_dano="fogo")]),
        _derivada(maca, "maca_clarao", "a Maça do Clarão", "mace-of-disruption",
                  "Maça que brilha perto dos mortos. +2d6 radiante contra corruptores e mortos-vivos.",
                  [_contra(6, 2, ["corruptor", "morto_vivo"], "radiante")]),
        _derivada(maca, "maca_golpe_certo", "a Maça do Golpe Certo", "mace-of-smiting",
                  "+1 no ataque e no dano; +2d6 contra constructos e +2d6 no crítico.",
                  [*_mais(1), _contra(6, 2, ["constructo"]), {"tipo": "no_critico", "dado": 6, "qtd": 2}]),
        _derivada(maca, "maca_pavor", "a Maça do Pavor", "mace-of-terror",
                  "Uma vez por missão, a maça solta um pavor em volta (Amedrontado; Essência CD 15).",
                  [_cond(1, "um pavor sai da maça", "amedrontado", "inimigos", 15, "essencia", 2)]),
        _derivada(espada, "lamina_sol", "a Lâmina do Sol", "sun-blade",
                  "Uma lâmina de luz que serve de lanterna. +2 no ataque e no dano, radiante; +1d8 contra mortos-vivos.",
                  [*_mais(2), _contra(8, 1, ["morto_vivo"], "radiante"), {"tipo": "visao_escuro"}]),
        _derivada(espada, "espada_bebe_vida", "a Espada Bebe-Vida", "sword-of-life-stealing",
                  "No crítico, bebe a vida do alvo: +3d6 necrótico (2 dados no teto do jogo) e você cura o mesmo.",
                  [{"tipo": "no_critico", "dado": 6, "qtd": 2, "dreno": True}]),
        _derivada(espada, "espada_ferida_aberta", "a Espada da Ferida Aberta", "sword-of-wounding",
                  "A ferida dela não fecha: o alvo atingido não cura até o fim do combate.", [{"tipo": "ferida"}]),
        _derivada(espada, "espada_cruel", "a Espada Cruel", "vicious-weapon", "Espada longa que morde fundo: +2d6 no crítico.",
                  [{"tipo": "no_critico", "dado": 6, "qtd": 2}]),
        _derivada(base["machado_grande"], "machado_furia_rubra", "o Machado da Fúria Rubra", "berserker-axe",
                  "Machado grande amaldiçoado. +1 no ataque e no dano; não sai da mão e cobra 1 PV por rodada de combate.",
                  [*_mais(1), {"tipo": "maldicao", "custo_pv": 1}]),
    ]


def _armaduras(base: dict[str, Any]) -> list[dict]:
    return [
        *(_derivada(base[bid], f"{bid}_tempera", nome, "armor-1",
                    f"{nome[0].upper() + nome[1:]}: rebatida por um mestre. +1 na defesa.", [{"tipo": "ca", "bonus": 1}])
          for bid, nome in (("couro_batido", "o couro batido de têmpera"), ("cota_malha", "a cota de malha de têmpera"),
                            ("peitoral_aco", "o peitoral de têmpera"))),
        *(_derivada(base["gibao_peles"], f"gibao_pele_firme_{dano}", f"o Gibão da Pele Firme ({nome})", "armor-of-resistance",
                    f"Gibão de peles curtido num banho que fecha a pele. Resistência a {nome}.", [_resistir(dano)])
          for dano, nome in (("fogo", "fogo"), ("frio", "frio"), ("eletrico", "raio"))),
        _derivada(base["camisao_malha"], "camisa_elo_leve", "a Camisa de Elo Leve", "elven-chain",
                  "Elos finos que não pedem treino. +1 na defesa.", [{"tipo": "ca", "bonus": 1}]),
        _derivada(base["couro_batido"], "couro_disfarce", "o Couro do Disfarce", "glamoured-studded-leather",
                  "Muda de aparência a um pensamento (o narrador conta). +1 na defesa.",
                  [{"tipo": "ca", "bonus": 1}, _uso(3, "a armadura muda de aparência")]),
        _derivada(base["peitoral_aco"], "couraca_preco", "a Couraça do Preço", "armor-of-vulnerability",
                  "Amaldiçoada: resiste a corte, mas não sai e cobra 1 PV por rodada de combate.",
                  [_resistir("cortante"), {"tipo": "maldicao", "custo_pv": 1}]),
        _p("broquel_tempera_dupla", "o broquel de têmpera dupla", "escudo", "shield-2", "Broquel temperado duas vezes. +2 na defesa.",
           [{"tipo": "ca", "bonus": 2}], bonusCA=2),
        _p("escudo_apara_flechas", "o Escudo Apara-Flechas", "escudo", "arrow-catching-shield",
           "Puxa para si o que vem de longe: reação de +2 na defesa contra o golpe vindo de fora do corpo a corpo.",
           [{"tipo": "reacao", "reacao": "apara_flechas"}], bonusCA=2),
        _p("escudo_ima", "o Escudo Ímã", "escudo", "shield-of-missile-attraction",
           "Amaldiçoado: os tiros procuram quem o carrega (o narrador conta). Não sai e cobra 1 PV por rodada de combate.",
           [{"tipo": "maldicao", "custo_pv": 1}], bonusCA=2),
    ]


_PECAS = [
    _p("anel_guarda", "o Anel da Guarda", "acessorio", "ring-of-protection", "+1 na defesa e nas resistências.",
       [{"tipo": "ca", "bonus": 1}, {"tipo": "salvaguarda", "atributo": "todas", "bonus": 1}]),
    _p("anel_olhar_fundo", "o Anel do Olhar Fundo", "acessorio", "ring-of-x-ray-vision",
       "Vê através de parede fina. Vantagem em Investigação.", [_v("investigacao")]),
    _p("anel_ariete", "o Anel do Aríete", "acessorio", "ring-of-the-ram",
       "Um aríete de força sai do anel (2d10 de força e empurra; Força CD 15 reduz).",
       [_uso(3, "um aríete de força sai do anel", alvo="inimigo", dano=[2, 10], tipoDano="energia", cd=15,
             salvaguarda="forca", empurra=True)]),
    _p("anel_esquiva", "o Anel da Esquiva", "acessorio", "ring-of-evasion",
       "Três vezes por missão, como reação, o golpe que acertaria entra pela metade.", [{"tipo": "reacao", "reacao": "esquiva_anel"}]),
    _p("anel_queda_leve", "o Anel da Queda Leve", "acessorio", "ring-of-feather-falling",
       "Quem o usa cai como pena: queda não machuca (o narrador conta). Vantagem em Acrobacia.", [_v("acrobacia")]),
    _p("anel_passo_solto", "o Anel do Passo Solto", "acessorio", "ring-of-free-action",
       "Nada prende quem o usa: imune a Paralisado, Contido e Impedido.",
       [{"tipo": "imune_condicao", "condicoes": ["paralisado", "contido", "impedido"]}]),
    _p("anel_eco_guardado", "o Anel do Eco Guardado", "acessorio", "ring-of-spell-storing",
       "Guarda o eco de uma técnica: uma vez por missão, a próxima técnica de círculo até 3 sai sem PE.",
       [_uso(1, "o anel guarda o eco de uma técnica", guardaTecnica=True)]),
    _p("anel_fala_mansa", "o Anel da Fala Mansa", "acessorio", "ring-of-animal-influence",
       "As feras escutam quem o usa. Vantagem em Adestrar Animais.",
       [_v("adestrar_animais"), _uso(3, "as feras da cena se acalmam e escutam")]),
    _p("amuleto_seiva_forte", "o Amuleto da Seiva Forte", "acessorio", "amulet-of-health", "Vigor pelo menos 19 enquanto usado.",
       [{"tipo": "atributo_minimo", "atributo": "vigor", "valor": 19}]),
    _p("periapto_antidoto", "o Periapto do Antídoto", "acessorio", "periapt-of-proof-against-poison",
       "Veneno nenhum pega em quem o usa: imune a dano de veneno e a Envenenado.",
       [{"tipo": "imune_dano", "dano": "veneno"}, {"tipo": "imune_condicao", "condicoes": ["envenenado"]}]),
    _p("cinturao_pedra_funda", "o Cinturão da Pedra Funda", "acessorio", "belt-of-dwarvenkind",
       "Resistência a veneno, visão no escuro e +2 em Vigor (até 20).",
       [_resistir("veneno"), {"tipo": "visao_escuro"}, {"tipo": "atributo_bonus", "atributo": "vigor", "bonus": 2}]),
    _p("cinturao_forca_colina", "o Cinturão da Força da Colina", "acessorio", "belt-of-giant-strength",
       "Força pelo menos 19 e vantagem em Atletismo.", [{"tipo": "atributo_minimo", "atributo": "forca", "valor": 19}, _v("atletismo")]),
    _p("bracadeiras_guarda", "as Braçadeiras da Guarda", "maos", "bracers-of-defense",
       "+2 na defesa de quem luta sem armadura e sem escudo.", [{"tipo": "ca", "bonus": 2, "semArmadura": True}]),
    _p("manto_borrao", "o Manto do Borrão", "manto", "cloak-of-displacement",
       "A imagem de quem o veste treme: quem ataca tem desvantagem até você ser atingido na rodada.", [{"tipo": "desvia_ataques"}]),
    _p("manto_asa_noturna", "o Manto da Asa Noturna", "manto", "cloak-of-the-bat",
       "Voa baixo no escuro: troca de zona sem ataque de oportunidade e vantagem em Furtividade.",
       [{"tipo": "passo_livre"}, _v("furtividade")]),
    _p("capa_sumico_ligeiro", "a Capa do Sumiço Ligeiro", "manto", "cape-of-the-mountebank",
       "Uma vez por missão, some numa fumaça e reaparece longe do corpo a corpo.",
       [_uso(1, "você some numa fumaça e reaparece mais longe", empurra=True)]),
    _p("manto_anti_encanto", "o Manto Anti-Encanto", "manto", "mantle-of-spell-resistance",
       "Vantagem para sair de condição que veio de técnica.", [{"tipo": "resiste_tecnicas"}]),
    _p("veste_cem_olhos", "a Veste dos Cem Olhos", "manto", "robe-of-eyes",
       "Olhos bordados que não piscam: vantagem em Percepção e vê o invisível.", [_v("percepcao"), {"tipo": "ve_invisivel"}]),
    _p("botas_pena_lenta", "as Botas da Pena Lenta", "pes", "boots-of-levitation",
       "Sobe no ar devagar: troca de zona sem ataque de oportunidade.", [{"tipo": "passo_livre"}]),
    _p("botas_vento_ligeiro", "as Botas do Vento Ligeiro", "pes", "boots-of-speed",
       "Passos rápidos: troca de zona sem ataque de oportunidade e +2 na iniciativa.",
       [{"tipo": "passo_livre"}, {"tipo": "iniciativa", "bonus": 2}]),
    _p("asas_dobraveis", "as Asas Dobráveis", "manto", "wings-of-flying",
       "Uma capa que vira asas: troca de zona sem ataque de oportunidade.", [{"tipo": "passo_livre"}]),
    _p("mochila_bolsos", "a Mochila dos Bolsos", "acessorio", "handy-haversack", "Bolsos dentro de bolsos. +10 espaços na mochila.",
       [{"tipo": "espaco_mochila", "bonus": 10}]),
    _p("poco_dobravel", "o Poço Dobrável", "acessorio", "portable-hole", "Um pano preto que abre um buraco. +10 espaços na mochila.",
       [{"tipo": "espaco_mochila", "bonus": 10}]),
    _p("pedra_orbita_guarda", "a Pedra de Órbita da Guarda", "cabeca", "ioun-stone",
       "Gira em volta da cabeça e apara golpes. +1 na defesa.", [{"tipo": "ca", "bonus": 1}]),
    _p("pedra_orbita_alerta", "a Pedra de Órbita do Alerta", "cabeca", "ioun-stone",
       "Gira em volta da cabeça e avisa do perigo. +2 na iniciativa.", [{"tipo": "iniciativa", "bonus": 2}]),
    _p("aljava_pontas_temperadas", "a Aljava de Pontas Temperadas", "acessorio", "ammunition-2",
       "Flechas e virotes de ponta temperada. +2 no dano à distância.", [{"tipo": "bonus_dano", "bonus": 2, "distancia": True}]),
]


def _dano_area(usos: int, descricao: str, dano: list, tipo: str, salvaguarda: str = "agilidade") -> dict:
    return _uso(usos, descricao, alvo="inimigos", dano=dano, tipoDano=tipo, cd=15, salvaguarda=salvaguarda)


_ACASO = [
    {"descricao": "uma bola de brasa", "alvo": "inimigos", "dano": [4, 6], "tipoDano": "fogo", "cd": 15, "salvaguarda": "agilidade"},
    {"descricao": "um raio", "alvo": "inimigo", "dano": [4, 6], "tipoDano": "eletrico", "cd": 15, "salvaguarda": "agilidade"},
    {"descricao": "uma névoa que cega", "alvo": "inimigos", "condicao": "cego", "cd": 15, "salvaguarda": "vigor", "rodadas": 1},
    {"descricao": "você some", "alvo": "proprio", "condicao": "invisivel", "rodadas": 2},
    {"descricao": "uma chuva de borboletas (nada acontece)"},
    {"descricao": "o alvo fica lento", "alvo": "inimigo", "condicao": "lento", "cd": 15, "salvaguarda": "essencia", "rodadas": 2},
]
_SEMENTES = [
    {"descricao": "brota uma muralha de espinhos", "alvo": "inimigos", "condicao": "impedido", "cd": 15, "salvaguarda": "agilidade",
     "rodadas": 1},
    {"descricao": "estoura uma vagem de fogo", "alvo": "inimigos", "dano": [3, 6], "tipoDano": "fogo", "cd": 15, "salvaguarda": "agilidade"},
    {"descricao": "nasce um fruto que cura", "cura": [2, 4, 2]},
    {"descricao": "sai uma fera da terra", "eco": "a fera do broto"},
    {"descricao": "brota uma árvore que esconde você", "alvo": "proprio", "condicao": "invisivel", "rodadas": 1},
    {"descricao": "nada brota"},
]

_USO = [
    _p("varinha_brasas", "a Varinha de Brasas", "acessorio", "wand-of-fireballs",
       "Solta uma bola de brasa (6d6 de fogo; Agilidade CD 15 reduz à metade).", [_dano_area(3, "uma bola de brasa", [6, 6], "fogo")]),
    _p("varinha_raio", "a Varinha do Raio", "acessorio", "wand-of-lightning-bolts",
       "Solta um raio em linha (6d6 de raio; Agilidade CD 15 reduz à metade).", [_dano_area(3, "um raio em linha", [6, 6], "eletrico")]),
    _p("varinha_amarra", "a Varinha da Amarra", "acessorio", "wand-of-binding",
       "Amarra o alvo no lugar (Paralisado; Essência CD 15).", [_cond(3, "fios de força amarram o alvo", "paralisado", "inimigo", 15, "essencia", 1)]),
    _p("varinha_torpor", "a Varinha do Torpor", "acessorio", "wand-of-paralysis",
       "Um raio que entorpece (Paralisado; Vigor CD 15).", [_cond(3, "um raio que entorpece", "paralisado", "inimigo", 15, "vigor", 1)]),
    _p("varinha_pavor", "a Varinha do Pavor", "acessorio", "wand-of-fear",
       "Um sopro de medo (Amedrontado; Essência CD 15).", [_cond(3, "um sopro de medo", "amedrontado", "inimigos", 15, "essencia", 2)]),
    _p("varinha_faro_hostil", "a Varinha do Faro Hostil", "acessorio", "wand-of-enemy-detection",
       "Aponta quem está escondido com más intenções.", [_uso(3, "a varinha aponta quem se esconde", tiraCondicao="escondido", alvo="inimigos")]),
    _p("batuta_compasso_firme", "a Batuta do Compasso Firme", "acessorio", "wand-of-the-war-mage-2",
       "Batuta de bronze que firma a técnica. +2 no ataque das técnicas.", [{"tipo": "bonus_ataque", "bonus": 2, "tecnica": True}]),
    _p("varinha_acaso", "a Varinha do Acaso", "acessorio", "wand-of-wonder",
       "Ninguém sabe o que sai dela: sorteia um de seis efeitos.", [_uso(3, "a varinha do acaso", tabela=_ACASO)]),
    _p("cajado_encanto", "o Cajado do Encanto", "acessorio", "staff-of-charming",
       "Faz o alvo querer agradar (Enfeitiçado; Essência CD 15).", [_cond(3, "um encanto", "enfeiticado", "inimigo", 15, "essencia", 3)]),
    _p("cajado_cura", "o Cajado da Cura", "acessorio", "staff-of-healing", "Cura 2d8 + 2 em quem o usa.",
       [_uso(3, "o cajado cura", cura=[2, 8, 2])]),
    _p("cajado_enxame", "o Cajado do Enxame", "acessorio", "staff-of-swarming-insects",
       "Solta um enxame que pica (4d10 perfurante; Vigor CD 15 reduz).", [_dano_area(3, "um enxame", [4, 10], "perfurante", "vigor")]),
    _p("cajado_bosque", "o Cajado do Bosque", "acessorio", "staff-of-the-woodlands",
       "Madeira viva. +2 no ataque das técnicas; fala com as plantas da cena.",
       [{"tipo": "bonus_ataque", "bonus": 2, "tecnica": True}, _uso(3, "as plantas da cena respondem")]),
    _p("cajado_murchar", "o Cajado do Murchar", "acessorio", "staff-of-withering",
       "Murcha o que toca (2d10 necrótico e Desorientado; Vigor CD 15).",
       [_cond(3, "o toque que murcha", "desorientado", "inimigo", 15, "vigor", 1, dano=[2, 10], tipoDano="necrotico")]),
    _p("cetro_mando", "o Cetro do Mando", "acessorio", "rod-of-rulership",
       "Uma vez por missão, todos em volta querem obedecer (Enfeitiçado; Essência CD 15).",
       [_cond(1, "o cetro manda", "enfeiticado", "inimigos", 15, "essencia", 3)]),
    _p("colar_brasas", "o Colar de Brasas", "acessorio", "necklace-of-fireballs",
       "Cada conta arrancada vira uma bola de brasa (6d6 de fogo; Agilidade CD 15).", [_dano_area(3, "uma conta vira brasa", [6, 6], "fogo")]),
    _p("colar_contas_prece", "o Colar de Contas de Prece", "acessorio", "necklace-of-prayer-beads",
       "Cada conta é uma prece que cura 2d8 + 2 e tira o Envenenado.",
       [_uso(3, "uma conta de prece", cura=[2, 8, 2], tiraCondicao="envenenado", alvo="proprio")]),
    _p("conta_cerco", "a Conta do Cerco", "acessorio", "bead-of-force",
       "Estoura numa esfera de força (5d4 de força e Contido; Agilidade CD 15).",
       [_cond(1, "a conta estoura numa esfera", "contido", "inimigo", 15, "agilidade", 1, dano=[5, 4], tipoDano="energia")]),
    _p("aros_ferro_fechado", "os Aros de Ferro Fechado", "acessorio", "iron-bands",
       "Aros que se fecham em volta do alvo (Contido; Agilidade CD 15).", [_cond(1, "os aros se fecham", "contido", "inimigo", 15, "agilidade", 3)]),
    _p("corda_laco", "a Corda do Laço", "acessorio", "rope-of-entanglement",
       "Laça o alvo (Contido; Agilidade CD 15).", [_cond(3, "a corda laça o alvo", "contido", "inimigo", 15, "agilidade", 2)]),
    _p("algemas_limiar_fechado", "as Algemas do Limiar Fechado", "acessorio", "dimensional-shackles",
       "Algemas que prendem até quem atravessa paredes (Contido; Força CD 15).",
       [_cond(1, "as algemas se fecham", "contido", "inimigo", 15, "forca", 3)]),
    _p("cubo_parede", "o Cubo da Parede", "acessorio", "cube-of-force",
       "Ergue paredes de força em volta (Impedido; Força CD 15).", [_cond(3, "paredes de força sobem", "impedido", "inimigos", 15, "forca", 1)]),
    _p("trompa_estrondo", "a Trompa do Estrondo", "acessorio", "horn-of-blasting",
       "Um estrondo que ensurdece (5d6 de trovão e Surdo; Vigor CD 15).",
       [_cond(1, "um estrondo", "surdo", "inimigos", 15, "vigor", 3, dano=[5, 6], tipoDano="trovao")]),
    _p("gema_olho_claro", "a Gema do Olho Claro", "acessorio", "gem-of-seeing",
       "Olhando por ela, você vê o invisível até o fim da missão.", [_uso(3, "você olha pela gema", veInvisivel=True)]),
    _p("bolsa_sementes_teimosas", "a Bolsa de Sementes Teimosas", "acessorio", "bag-of-beans",
       "Cada semente plantada brota uma coisa diferente: sorteia um de seis efeitos.", [_uso(3, "a semente brota", tabela=_SEMENTES)]),
    _p("tigela_mare_chamada", "a Tigela da Maré Chamada", "acessorio", "bowl-of-commanding-water-elementals",
       "Um elemental da água sobe da tigela e luta ao seu lado (os números do Eco Invocado).", [_uso(1, "a água sobe da tigela", eco="o elemental da água")]),
    _p("braseiro_chama_chamada", "o Braseiro da Chama Chamada", "acessorio", "brazier-of-commanding-fire-elementals",
       "Um elemental do fogo sai do braseiro e luta ao seu lado.", [_uso(1, "o fogo sai do braseiro", eco="o elemental do fogo")]),
    _p("incensario_vento_chamado", "o Incensário do Vento Chamado", "acessorio", "censer-of-controlling-air-elementals",
       "Um elemental do ar sai da fumaça e luta ao seu lado.", [_uso(1, "o vento sai do incensário", eco="o elemental do ar")]),
    _p("pedra_terra_chamada", "a Pedra da Terra Chamada", "acessorio", "stone-of-controlling-earth-elementals",
       "Um elemental da terra sobe do chão e luta ao seu lado.", [_uso(1, "a terra se levanta", eco="o elemental da terra")]),
    _p("trompa_antigos_prata", "a Trompa dos Antigos de Prata", "acessorio", "horn-of-valhalla-1",
       "Chama os guerreiros de antes, que lutam ao seu lado.", [_uso(1, "os guerreiros antigos respondem", eco="os guerreiros antigos")]),
    _p("trompa_antigos_latao", "a Trompa dos Antigos de Latão", "acessorio", "horn-of-valhalla-2",
       "Chama os guerreiros de antes, que lutam ao seu lado.", [_uso(1, "os guerreiros antigos respondem", eco="os guerreiros antigos")]),
    _p("estatueta_bolso", "a Estatueta de Bolso", "acessorio", "figurine-of-wondrous-power",
       "Jogada no chão, vira uma fera que luta ao seu lado.", [_uso(1, "a estatueta vira fera", eco="a fera da estatueta")]),
    _p("sineta_trancas", "a Sineta das Trancas", "acessorio", "chime-of-opening",
       "Tocada perto de uma tranca, abre.", [_uso(3, "a tranca abre ao som da sineta")]),
    _p("barco_bolso", "o Barco de Bolso", "acessorio", "folding-boat",
       "Uma caixinha que vira barco para uma travessia curta.", [_uso(1, "a caixa vira um barco para a travessia")]),
    _p("torre_bolso", "a Torre de Bolso", "acessorio", "instant-fortress",
       "Um cubo que vira torre: abrigo seguro nesta missão.", [_uso(1, "o cubo vira uma torre de abrigo")]),
    _p("pena_passaro_grande", "a Pena do Pássaro Grande", "acessorio", "feather-token",
       "Jogada para cima, vira um pássaro que leva você por cima do caminho.", [_uso(1, "um pássaro enorme leva você")]),
]


def montar(base: dict[str, Any]) -> dict[str, Any]:
    pecas = [*_armas(base), *_armaduras(base), *_PECAS, *_USO]
    return {p["id"]: p for p in pecas}


CONSUMIVEIS: dict[str, Any] = {
    "pocao_coragem": {**_pocao("Poção da Coragem", "potion-of-heroism", "10 de vida temporária e imune a Amedrontado até o fim da missão.",
                               [{"tipo": "imune_condicao", "condicoes": ["amedrontado"]}], raridade=RARO)},
    "pocao_sumico": _pocao("Poção do Sumiço", "potion-of-invisibility", "Some por 3 rodadas (Invisível).", [], raridade=RARO),
    "pocao_pele_pedra": _pocao("Poção da Pele de Pedra", "potion-of-invulnerability", "Resistência a todo dano até o fim da missão.",
                               [_resistir("todos")], raridade=RARO),
    "elixir_saude_limpa": _pocao("Elixir da Saúde Limpa", "elixir-of-health", "Tira Cego, Surdo, Paralisado e Envenenado.", [], raridade=RARO),
    "pocao_forca_bruta": _pocao("Poção da Força Bruta", "potion-of-giant-strength",
                                "Força pelo menos 19 e vantagem em Atletismo até o fim da missão.",
                                [{"tipo": "atributo_minimo", "atributo": "forca", "valor": 19}, _v("atletismo")], raridade=RARO),
    "pocao_encolhe": _pocao("Poção do Encolhe", "potion-of-diminution", "Encolhe: vantagem em Furtividade até o fim da missão.",
                            [_v("furtividade")], raridade=RARO),
    "pocao_nevoa": _pocao("Poção da Névoa", "potion-of-gaseous-form",
                          "Vira névoa: troca de zona sem ataque de oportunidade e vantagem em Furtividade até o fim da missão.",
                          [{"tipo": "passo_livre"}, _v("furtividade")], raridade=RARO),
    "pocao_olhar_longe": _pocao("Poção do Olhar Longe", "potion-of-clairvoyance",
                                "O narrador mostra um lugar que a missão já tem.",
                                [{"tipo": "uso_por_missao", "usos": 1, "descricao": "você vê um lugar da missão de longe"}], raridade=RARO),
    "pocao_escuta_muda": _pocao("Poção da Escuta Muda", "potion-of-mind-reading",
                                "Vantagem em Intuição; o narrador dá o que a ficha do NPC já tem.", [_v("intuicao")], raridade=RARO),
}
CONSUMIVEIS["pocao_coragem"]["mecanica"]["vidaTemp"] = 10
CONSUMIVEIS["pocao_sumico"]["mecanica"]["condicao"] = "invisivel"
CONSUMIVEIS["elixir_saude_limpa"]["mecanica"]["tiraCondicoes"] = ["cego", "surdo", "paralisado", "envenenado"]

# Amaldiçoados: só por história (não vão para a loja).
SO_HISTORIA = {"machado_furia_rubra", "couraca_preco", "escudo_ima"}

_PRECO_FIXO = {
    "anel_guarda": 600, "anel_olhar_fundo": 600, "anel_queda_leve": 600, "anel_fala_mansa": 600, "mochila_bolsos": 600,
    "poco_dobravel": 600, "pedra_orbita_guarda": 600, "pedra_orbita_alerta": 600, "aljava_pontas_temperadas": 600,
    "sineta_trancas": 600, "barco_bolso": 600, "couro_batido_tempera": 700, "camisa_elo_leve": 700, "couro_disfarce": 700,
    "anel_eco_guardado": 1200, "lamina_sol": 1200, "espada_bebe_vida": 1200, "varinha_brasas": 1200, "varinha_raio": 1200,
    "pena_passaro_grande": 300, "estatueta_bolso": 800,
}


def precos(pecas: dict[str, Any]) -> dict[str, int]:
    """Runas na Loja do Porto: 600 a 1.200 nas peças, 300 nas poções; os amaldiçoados ficam de fora."""
    saida = {pid: _PRECO_FIXO.get(pid, 900) for pid in pecas if pid not in SO_HISTORIA}
    saida.update({pid: 300 for pid in CONSUMIVEIS})
    return saida


# Itens que o jogo já tinha e que correspondem a um registro raro do SRD: só ganham a marca de origem.
JA_EXISTEM: dict[str, str] = {"anel_resistencia_fogo": "ring-of-resistance", "anel_resistencia_veneno": "ring-of-resistance"}
