"""Itens mágicos do SRD 5.2.1, Etapa 1, Parte 3: os Muito raros, que no jogo são Épicos (docs/srd52-comparacao.md).

Mesma forma das Partes 1 e 2 (app/engine/itens_srd.py e itens_srd_raros.py). Os épicos não vão para a loja:
caem na conclusão de missão, saga e campanha (app/achado_epico.py). Nenhum teto sobe: a arma fica em +3, o
escudo em +2 na CA, o cinturão em Força 19, os livros dão +2 até 20 e cada dano a mais tem até 2 dados.

O que a Parte 3 acrescenta ao motor:
- S1 livro que sobe um atributo da ficha (`sobeAtributo`), lido fora da missão (app/livros_atributo.py);
- S2 escudo que vale com arma de duas mãos (`soltoNasMaos`, app/engine/equipment.conflito_de_maos);
- S3 dano a mais só à distância contra um tipo de criatura (`distancia` no dano_extra, itens_golpe.no_acerto);
- S4 inimigo jurado (uso `jura` marca o alvo; dano_extra com `jurado` só vale nele);
- S5 poção que cura toda a vida e tira Exausto (`curaTotal`, itens_uso.na_pocao).
"""

from __future__ import annotations

from typing import Any

from app.engine.itens_srd import _cond, _peca, _pocao, _resistir, _uso, _v
from app.engine.math import ATTR_NAMES

EPICO = "epico"
ORIGEM = ["recompensa"]
_BASE_FORA = {"id", "nome", "slot", "efeitos", "catalogo", "origem_srd"}

# Gravura de cada épico (static/img/itens/), reaproveitando as que existem. Vai no próprio item (campo `arte`, que o
# inventário lê quando static/arte-ia.js não tem o id): assim os épicos não pesam na primeira tela.
_ARTE_BASE = {"espada_longa": "armas/espada-longa", "adaga": "armas/adaga", "maca": "armas/maca", "arco_longo": "armas/arco-longo",
              "espada_curta": "armas/espada-curta", "bordao": "armas/bordao", "couro_batido": "armaduras/couro-batido",
              "cota_malha": "armaduras/cota-malha", "peitoral_aco": "armaduras/peitoral-aco", "brunea": "armaduras/meia-armadura",
              "placas": "armaduras/placas"}
_ARTE_SLOT = {"escudo": "escudos/broquel", "manto": "mantos/manto-protecao", "cabeca": "cabeca/oculos-engenho",
              "acessorio": "especiais/chave-porteiro"}
_ARTE_PREFIXO = {"aljava": "acessorios/saco-contador", "anel": "acessorios/anel-giz", "cinturao": "acessorios/simbolo-lume",
                 "trompa": "especiais/sino-de-bolso", "garrafa": "especiais/pertence-pessoal", "estatueta": "especiais/pertence-pessoal",
                 "tintas": "consumiveis/tonico-tinta", "esfera": "especiais/bussola-mente", "bolsa": "acessorios/saco-contador",
                 "tapete": "mantos/manto-limiar", "elmo": "cabeca/elmo-vigia", "chapeu": "cabeca/chapeu-giz", "veste": "mantos/manto-sereno"}


def _arte(pid: str, slot: str) -> str:
    return next((arte for prefixo, arte in _ARTE_PREFIXO.items() if pid.startswith(prefixo + "_")), _ARTE_SLOT.get(slot, ""))


def _p(pid: str, nome: str, slot: str, srd: str, descricao: str, efeitos: list | None = None, arte: str = "",
       **mecanica: Any) -> dict:
    peca = _peca(pid, nome, slot, srd, descricao, efeitos, raridade=EPICO, **mecanica)
    peca["catalogo"]["origem"] = list(ORIGEM)
    peca["catalogo"]["arte"] = arte or _arte(pid, slot)
    return peca


def _derivada(base: dict, pid: str, nome: str, srd: str, descricao: str, efeitos: list) -> dict:
    copia = {k: v for k, v in base.items() if k not in _BASE_FORA}
    return _p(pid, nome, base["slot"], srd, descricao, [*(base.get("efeitos") or []), *efeitos], arte=_ARTE_BASE[base["id"]], **copia)


def _mais(n: int) -> list[dict]:
    return [{"tipo": "bonus_ataque", "bonus": n}, {"tipo": "bonus_dano", "bonus": n}]


def _contra(dado: int, qtd: int, contra: list[str] | None = None, tipo_dano: str = "", **extra: Any) -> dict:
    efeito: dict[str, Any] = {"tipo": "dano_extra", "dado": dado, "qtd": qtd, **extra}
    if contra:
        efeito["contra"] = contra
    if tipo_dano:
        efeito["tipoDano"] = tipo_dano
    return efeito


def _area(descricao: str, dano: list, tipo: str, salvaguarda: str = "agilidade", usos: int = 3) -> dict:
    return _uso(usos, descricao, alvo="inimigos", dano=dano, tipoDano=tipo, cd=15, salvaguarda=salvaguarda)


def _maiuscula(nome: str) -> str:
    return nome[0].upper() + nome[1:]


def _armas(base: dict[str, Any]) -> list[dict]:
    espada, maca, arco, bordao = base["espada_longa"], base["maca"], base["arco_longo"], base["bordao"]
    return [
        *(_derivada(base[bid], f"{bid}_tempera_tripla", nome, "weapon-3",
                    f"{_maiuscula(nome)}: temperada três vezes por um mestre. +3 no ataque e no dano.", _mais(3))
          for bid, nome in (("espada_longa", "a espada longa de têmpera tripla"), ("adaga", "a adaga de têmpera tripla"),
                            ("maca", "a maça de têmpera tripla"), ("arco_longo", "o arco longo de têmpera tripla"))),
        _derivada(maca, "martelo_volta", "o Martelo da Volta", "dwarven-thrower",
                  "Martelo de cabo curto que volta à mão depois de arremessado (o narrador conta). +3 no ataque e no dano; "
                  "+2d8 contra gigantes.", [*_mais(3), _contra(8, 2, ["gigante"])]),
        _derivada(espada, "lamina_geada", "a Lâmina da Geada", "frost-brand",
                  "Espada longa coberta de geada que não derrete. +1d6 de frio no acerto e resistência a fogo.",
                  [_contra(6, 1, tipo_dano="frio"), _resistir("fogo")]),
        _derivada(espada, "espada_dancante", "a Espada Dançante", "dancing-sword",
                  "Solta no ar, luta sozinha ao seu lado por um tempo (os números do Eco Invocado).",
                  [_uso(1, "a espada sai da mão e luta sozinha", eco="a espada dançante")]),
        _derivada(arco, "arco_fio_luz", "o Arco do Fio de Luz", "energy-bow",
                  "Arco sem corda: a flecha é um fio de luz que nasce na mão. +1 no ataque e no dano.", _mais(1)),
        _derivada(espada, "lamina_nove_vidas", "a Lâmina das Nove Vidas", "nine-lives-stealer",
                  "Espada longa que conta as vidas que leva. +2 no ataque e no dano; +2d8 no crítico.",
                  [*_mais(2), {"tipo": "no_critico", "dado": 8, "qtd": 2}]),
        _derivada(arco, "arco_juramento", "o Arco do Juramento", "oathbow",
                  "Uma vez por missão, você jura um inimigo: contra ele, o arco dá +2d6.",
                  [_uso(1, "você jura o inimigo diante de você", jura=True), _contra(6, 2, jurado=True)]),
        _derivada(base["espada_curta"], "lamina_ligeira", "a Lâmina Ligeira", "scimitar-of-speed",
                  "Espada curta leve como um risco no ar. +2 no ataque e no dano.", _mais(2)),
        _derivada(espada, "espada_fio_fino", "a Espada do Fio Fino", "sword-of-sharpness",
                  "Um fio que corta o que tocar. +2d8 no crítico.", [{"tipo": "no_critico", "dado": 8, "qtd": 2}]),
        _derivada(maca, "clava_trovao", "a Clava do Trovão", "thunderous-greatclub",
                  "Uma vez por missão, bate no chão e o trovão derruba quem está perto (4d6 de trovão e Caído; Força CD 15).",
                  [_cond(1, "a clava bate no chão como trovão", "caido", "inimigos", 15, "forca", 1, dano=[4, 6], tipoDano="trovao")]),
        _derivada(bordao, "bordao_acrobata", "o Bordão do Acrobata", "quarterstaff-of-the-acrobat",
                  "Bordão que vira vara de salto. +2 no ataque e no dano; vantagem em Acrobacia.", [*_mais(2), _v("acrobacia")]),
        _derivada(bordao, "cajado_golpe", "o Cajado do Golpe", "staff-of-striking",
                  "Bordão de madeira dura que bate com força guardada. +3 no ataque e no dano.", _mais(3)),
    ]


def _aljavas() -> list[dict]:
    matadoras = (("dragao", "Serpes", "dragões"), ("morto_vivo", "Mortos", "mortos-vivos"), ("gigante", "Colossos", "gigantes"))
    return [
        _p("aljava_pontas_tripla", "a Aljava de Pontas de Têmpera Tripla", "acessorio", "ammunition-3",
           "Flechas e virotes temperados três vezes. +3 no dano à distância.", [{"tipo": "bonus_dano", "bonus": 3, "distancia": True}]),
        *(_p(f"aljava_matadora_{tipo}", f"a Aljava Matadora de {nome}", "acessorio", "ammunition-of-slaying",
             f"Pontas forjadas para um só tipo de presa. +2d8 à distância contra {plural}.",
             [_contra(8, 2, [tipo], distancia=True)])
          for tipo, nome, plural in matadoras),
    ]


def _armaduras(base: dict[str, Any]) -> list[dict]:
    placas = base["placas"]
    return [
        *(_derivada(base[bid], f"{bid}_tempera_dupla", nome, "armor-2",
                    f"{_maiuscula(nome)}: rebatida duas vezes por um mestre. +2 na defesa.", [{"tipo": "ca", "bonus": 2}])
          for bid, nome in (("couro_batido", "o couro batido de têmpera dupla"), ("cota_malha", "a cota de malha de têmpera dupla"),
                            ("peitoral_aco", "o peitoral de têmpera dupla"))),
        *(_derivada(base["brunea"], f"brunea_escama_{dano}", f"a Brunea de Escama ({nome})", "dragon-scale-mail",
                    f"Brunea feita de escamas grandes que não queimam. +1 na defesa e resistência a {nome}.",
                    [{"tipo": "ca", "bonus": 1}, _resistir(dano)])
          for dano, nome in (("fogo", "fogo"), ("frio", "frio"), ("acido", "ácido"))),
        _derivada(placas, "placas_pedra_funda", "as Placas da Pedra Funda", "dwarven-plate",
                  "Placas pesadas que ninguém derruba. +2 na defesa e imune a Caído.",
                  [{"tipo": "ca", "bonus": 2}, {"tipo": "imune_condicao", "condicoes": ["caido"]}]),
        _derivada(placas, "placas_avesso", "as Placas do Avesso", "demon-armor",
                  "Amaldiçoadas: garras nas manoplas (+1 no ataque) e +1 na defesa, mas não saem e cobram 1 PV por rodada de combate.",
                  [{"tipo": "ca", "bonus": 1}, {"tipo": "bonus_ataque", "bonus": 1}, {"tipo": "maldicao", "custo_pv": 1}]),
        _p("broquel_tempera_tripla", "o broquel de têmpera tripla", "escudo", "shield-3", "Broquel temperado três vezes. +2 na defesa (o teto).",
           [{"tipo": "ca", "bonus": 2}], bonusCA=2),
        _p("escudo_anda_so", "o Escudo que Anda Só", "escudo", "animated-shield",
           "Flutua na frente de quem o carrega e defende sozinho: vale junto com arma de duas mãos.", [], bonusCA=2, soltoNasMaos=True),
        _p("escudo_cavaleiro", "o Escudo do Cavaleiro", "escudo", "shield-of-the-cavalier",
           "Escudo largo de quem segura a linha. +2 na defesa; três vezes por missão, empurra o inimigo da frente.",
           [_uso(3, "o escudo empurra o inimigo da frente", empurra=True)], bonusCA=2),
        _p("escudo_guarda_encanto", "o Escudo Guarda-Encanto", "escudo", "spellguard-shield",
           "Escudo gravado que segura técnicas. Vantagem para sair de condição que veio de técnica.",
           [{"tipo": "resiste_tecnicas"}], bonusCA=2),
    ]


_ATRIBUTOS_ORBITA = (("forca", "da Força"), ("agilidade", "do Passo"), ("vigor", "do Fôlego"), ("percepcao", "do Olhar"),
                     ("intelecto", "da Mente"), ("essencia", "da Voz"))

_CHAPEU = [
    {"descricao": "uma chama", "alvo": "inimigo", "dano": [4, 6], "tipoDano": "fogo", "cd": 15, "salvaguarda": "agilidade"},
    {"descricao": "um frio que trava", "alvo": "inimigo", "condicao": "lento", "cd": 15, "salvaguarda": "vigor", "rodadas": 2},
    {"descricao": "um sono pesado", "alvo": "inimigo", "condicao": "incapacitado", "cd": 15, "salvaguarda": "essencia", "rodadas": 1},
    {"descricao": "um véu que esconde", "alvo": "proprio", "condicao": "invisivel", "rodadas": 2},
    {"descricao": "um sopro de cura", "cura": [2, 8, 2]},
    {"descricao": "um coelho sai do chapéu (nada acontece)"},
]

_PECAS = [
    _p("manto_aranha", "o Manto da Aranha", "manto", "cloak-of-arachnida",
       "Sobe parede como aranha: resistência a veneno e vantagem em Atletismo; uma vez por missão, solta uma teia (Contido; Agilidade CD 15).",
       [_resistir("veneno"), _v("atletismo"), _cond(1, "uma teia sai do manto", "contido", "inimigo", 15, "agilidade", 2)]),
    _p("tapete_vento", "o Tapete do Vento", "acessorio", "carpet-of-flying",
       "Um tapete que leva quem senta nele: troca de zona sem ataque de oportunidade.", [{"tipo": "passo_livre"}]),
    _p("veste_cores", "a Veste das Cores", "manto", "robe-of-scintillating-colors",
       "As cores mudam sem parar: quem ataca tem desvantagem até você ser atingido; três vezes por missão, "
       "um clarão atordoa (Atordoado; Essência CD 15).",
       [{"tipo": "desvia_ataques"}, _cond(3, "um clarão de cores", "atordoado", "inimigos", 15, "essencia", 1)]),
    _p("veste_estrelas", "a Veste das Estrelas", "manto", "robe-of-stars",
       "Estrelas bordadas que se soltam. +1 nas resistências; três vezes por missão, uma estrela fere (4d4 de energia).",
       [{"tipo": "salvaguarda", "atributo": "todas", "bonus": 1}, _area("uma estrela se solta da veste", [4, 4], "energia")]),
    _p("elmo_brilho", "o Elmo do Brilho", "cabeca", "helm-of-brilliance",
       "Elmo cravejado de pedras quentes. Resistência a fogo; três vezes por missão, uma pedra estoura (6d6 de fogo; Agilidade CD 15).",
       [_resistir("fogo"), _area("uma pedra do elmo estoura em fogo", [6, 6], "fogo")]),
    _p("chapeu_muitas_tecnicas", "o Chapéu das Muitas Técnicas", "cabeca", "hat-of-many-spells",
       "Ninguém sabe o que sai dele: sorteia um de seis efeitos.", [_uso(3, "você tira algo do chapéu", tabela=_CHAPEU)]),
    _p("bastao_prontidao", "o Bastão da Prontidão", "acessorio", "rod-of-alertness",
       "Quem o segura não é pego de surpresa. +2 na iniciativa e vantagem em Percepção.",
       [{"tipo": "iniciativa", "bonus": 2}, _v("percepcao")]),
    _p("bastao_absorcao", "o Bastão da Absorção", "acessorio", "rod-of-absorption",
       "Bebe a energia das técnicas em volta: três vezes por missão, recupera PE.", [_uso(3, "o bastão devolve a energia guardada", pe=True)]),
    _p("anel_seiva_viva", "o Anel da Seiva Viva", "acessorio", "ring-of-regeneration",
       "Quem o usa não sangra até o fim: estabiliza sozinho a 0 PV, e os dados de vida curam o dobro.", [{"tipo": "fecha_feridas"}]),
    _p("anel_estrelas_cadentes", "o Anel das Estrelas Cadentes", "acessorio", "ring-of-shooting-stars",
       "Três vezes por missão, estrelas cadentes caem nos inimigos (4d6 de raio; Agilidade CD 15).",
       [_area("estrelas cadentes", [4, 6], "eletrico")]),
    _p("anel_mao_longa", "o Anel da Mão Longa", "acessorio", "ring-of-telekinesis",
       "Uma mão sem corpo segura e empurra: três vezes por missão, prende o inimigo (Contido; Força CD 15) e o tira de perto.",
       [_cond(3, "a mão longa agarra o inimigo", "contido", "inimigo", 15, "forca", 1, empurra=True)]),
    _p("batuta_compasso_mestre", "a Batuta do Compasso Mestre", "acessorio", "wand-of-the-war-mage-3",
       "A batuta dos mestres do compasso. +3 no ataque das técnicas.", [{"tipo": "bonus_ataque", "bonus": 3, "tecnica": True}]),
    _p("varinha_pele_trocada", "a Varinha da Pele Trocada", "acessorio", "wand-of-polymorph",
       "Troca a forma do alvo pela de um bicho pequeno por um tempo (Incapacitado 2 rodadas; Essência CD 15).",
       [_cond(3, "o alvo vira um bicho pequeno", "incapacitado", "inimigo", 15, "essencia", 2)]),
    _p("cajado_fogo", "o Cajado do Fogo", "acessorio", "staff-of-fire",
       "Resistência a fogo; três vezes por missão, uma bola de fogo (6d6; Agilidade CD 15).",
       [_resistir("fogo"), _area("uma bola de fogo sai do cajado", [6, 6], "fogo")]),
    _p("cajado_gelo", "o Cajado do Gelo", "acessorio", "staff-of-frost",
       "Resistência a frio; três vezes por missão, um cone de gelo (6d6; Vigor CD 15).",
       [_resistir("frio"), _area("um cone de gelo sai do cajado", [6, 6], "frio", "vigor")]),
    _p("cajado_trovao", "o Cajado do Trovão", "acessorio", "staff-of-thunder-and-lightning",
       "Resistência a raio; três vezes por missão, um trovão com raio (6d6; Agilidade CD 15).",
       [_resistir("eletrico"), _area("trovão e raio saem do cajado", [6, 6], "eletrico")]),
    _p("cajado_poder", "o Cajado do Poder", "acessorio", "staff-of-power",
       "+2 no ataque das técnicas, +2 na defesa e nas resistências; três vezes por missão, uma onda de força (6d6 de energia).",
       [{"tipo": "bonus_ataque", "bonus": 2, "tecnica": True}, {"tipo": "ca", "bonus": 2},
        {"tipo": "salvaguarda", "atributo": "todas", "bonus": 2}, _area("uma onda de força sai do cajado", [6, 6], "energia")]),
    *(_p(f"cinturao_forca_{nome}", f"o Cinturão da Força do {titulo}", "acessorio", "belt-of-giant-strength",
         "Força pelo menos 19 e vantagem em Atletismo.",
         [{"tipo": "atributo_minimo", "atributo": "forca", "valor": 19}, _v("atletismo")])
      for nome, titulo in (("gelo", "Gelo"), ("fogo", "Fogo"))),
    *(_p(f"pedra_orbita_{atributo}", f"a Pedra de Órbita {titulo}", "cabeca", "ioun-stone",
         f"Gira em volta da cabeça. +2 em {ATTR_NAMES[atributo]} (até 20).",
         [{"tipo": "atributo_bonus", "atributo": atributo, "bonus": 2}])
      for atributo, titulo in _ATRIBUTOS_ORBITA),
    _p("trompa_antigos_bronze", "a Trompa dos Antigos de Bronze", "acessorio", "horn-of-valhalla-3",
       "Chama os guerreiros de antes, que lutam ao seu lado.", [_uso(1, "os guerreiros antigos respondem", eco="os guerreiros antigos")]),
    _p("garrafa_brasa_presa", "a Garrafa da Brasa Presa", "acessorio", "efreeti-bottle",
       "Aberta, solta um espírito de fogo que luta ao seu lado uma vez.", [_uso(1, "o espírito de fogo sai da garrafa", eco="o espírito da brasa")]),
    _p("estatueta_corcel", "a Estatueta do Corcel", "acessorio", "figurine-of-wondrous-power",
       "Jogada no chão, vira um corcel de obsidiana que luta ao seu lado.", [_uso(1, "a estatueta vira corcel", eco="o corcel de obsidiana")]),
    _p("tintas_vivas", "as Tintas Vivas", "acessorio", "marvelous-pigments",
       "O que se pinta com elas ganha corpo por uma cena (o narrador conta).", [_uso(1, "o que você pinta ganha corpo")]),
    _p("esfera_longe", "a Esfera do Longe", "acessorio", "crystal-ball",
       "Mostra um lugar ou alguém que a missão já tem.", [_uso(1, "a esfera mostra um lugar da missão")]),
    _p("bastao_abrigo", "o Bastão do Abrigo", "acessorio", "rod-of-security",
       "Abre um abrigo seguro para descansar nesta missão.", [_uso(1, "o bastão abre um abrigo seguro")]),
    _p("bolsa_faminta", "a Bolsa Faminta", "acessorio", "bag-of-devouring",
       "Amaldiçoada: come o que se guarda nela (o narrador conta), não sai e cobra 1 PV por rodada de combate.",
       [{"tipo": "maldicao", "custo_pv": 1}]),
]


def montar(base: dict[str, Any]) -> dict[str, Any]:
    pecas = [*_armas(base), *_aljavas(), *_armaduras(base), *_PECAS]
    return {p["id"]: p for p in pecas}


def _epica(entrada: dict, arte: str = "consumiveis/tonico") -> dict:
    return {**entrada, "origem": list(ORIGEM), "arte": arte}


CONSUMIVEIS: dict[str, Any] = {
    "oleo_fio": _epica(_pocao("Óleo do Fio", "oil-of-sharpness", "Passado na lâmina: +3 no ataque e no dano até o fim da missão.",
                              [{"tipo": "bonus_ataque", "bonus": 3}, {"tipo": "bonus_dano", "bonus": 3}], raridade=EPICO),
                       "consumiveis/tonico-tinta"),
    "pocao_voo": _epica(_pocao("Poção do Voo", "potion-of-flying", "Voa baixo: troca de zona sem ataque de oportunidade até o fim da missão.",
                               [{"tipo": "passo_livre"}], raridade=EPICO)),
    "pocao_pressa": _epica(_pocao("Poção da Pressa", "potion-of-speed", "Tudo fica lento em volta: +2 na defesa e vantagem em Acrobacia "
                                  "até o fim da missão.", [{"tipo": "ca", "bonus": 2}, _v("acrobacia")], raridade=EPICO)),
    "pocao_vitalidade": _epica(_pocao("Poção da Vitalidade", "potion-of-vitality", "Cura toda a vida e tira o Exausto.", [], raridade=EPICO),
                               "consumiveis/elixir-bronze"),
}
CONSUMIVEIS["pocao_vitalidade"]["mecanica"]["curaTotal"] = True
CONSUMIVEIS["pocao_vitalidade"]["mecanica"]["tiraCondicoes"] = ["exausto", "exaustao"]

# S1: livros que sobem um atributo da ficha (+2, até 20), uma vez por livro em cada herói.
_LIVROS = (("manual_corpo", "Manual do Corpo", "manual-of-gainful-exercise", "forca", "Força"),
           ("manual_passo", "Manual do Passo", "manual-of-quickness-of-action", "agilidade", "Agilidade"),
           ("manual_saude", "Manual da Saúde", "manual-of-bodily-health", "vigor", "Vigor"),
           ("tomo_mente", "Tomo da Mente", "tome-of-clear-thought", "intelecto", "Intelecto"),
           ("tomo_voz", "Tomo da Voz", "tome-of-leadership-and-influence", "essencia", "Essência"),
           ("tomo_olhar", "Tomo do Olhar", "tome-of-understanding", "percepcao", "Percepção"))
LIVROS: dict[str, Any] = {
    lid: {"nome": nome, "categoria": "livro", "raridade": EPICO, "empilhavel": False,
          "descricao": f"Lido com calma, fora da missão: +2 em {rotulo} na ficha (até 20). Cada herói aproveita um livro destes uma vez.",
          "origem": list(ORIGEM), "mecanica": {"sobeAtributo": atributo}, "origem_srd": f"magic-items:{srd}",
          "arte": "especiais/livro-caixa"}
    for lid, nome, srd, atributo, rotulo in _LIVROS
}

# Amaldiçoados: caem como os outros (o risco faz parte do achado), mas nunca estão à venda.
AMALDICOADOS = {"placas_avesso", "bolsa_faminta"}

# Itens que o jogo já tinha e que correspondem a um registro muito raro do SRD: só ganham a marca de origem.
JA_EXISTEM: dict[str, str] = {}
