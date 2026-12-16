"""SRD 5.2.1, Etapa 2, Parte B: os itens de aventura com efeito e os venenos, como consumíveis.

Usar gasta um da mochila; a Loja do Porto vende de novo pelo custo do SRD em ouro. O motor resolve em
app/engine/itens_frasco.py, com os mesmos campos do uso por missão (app/engine/itens_uso.py), sem regra por item:

- `arremesso`: o frasco vai no inimigo da frente (`alvo` "inimigo") ou em todos na zona ("inimigos"). O alvo
  faz a salvaguarda (`salvaguarda`, `cd`; sem `cd`, 8 + Agilidade + proficiência de quem joga, como no SRD, até
  o teto de CD 17) e leva `dano` (metade se passar) ou fica com a `condicao` por `rodadas`. `contra` limita o
  efeito a tipos de criatura (água consagrada); `precisa` exige que o alvo já esteja com uma das condições
  (grilhões).
- `lamina`: o veneno vai na arma e vale nos próximos GOLPES_DA_LAMINA acertos de dano cortante ou perfurante. Com
  `cd`, o alvo faz salvaguarda de Vigor: falhou, leva o dano todo e a condição; passou, a metade e nada mais.

Os tetos dos itens valem para todos (até 6 dados, CD 17, 3 rodadas): o veneno do verme roxo fica em 6d6 e CD 17.
O sono e a paralisia do SRD viram Atordoado por 1 rodada (perde a vez, quem o ataca tem vantagem): no motor de hoje,
Inconsciente e Paralisado não tiram a vez de um inimigo.
Os 5 venenos de copo (sangue amargo, tintura pálida, torpor, lágrimas da meia-noite e soro da verdade) precisam
de uma marca na pessoa da cena e ficam para a Parte C.
"""

from __future__ import annotations

from typing import Any

GOLPES_DA_LAMINA = 3


def _item(nome: str, srd: str, descricao: str, arte: str, mecanica: dict, raridade: str = "comum") -> dict:
    tipo = "poisons" if srd.startswith("poison:") else "equipment"
    return {"nome": nome, "categoria": "consumivel", "raridade": raridade, "empilhavel": True, "descricao": descricao,
            "origem": ["loja"], "mecanica": {"cura": None, "colateral": "", **mecanica},
            "origem_srd": f"{tipo}:{srd.removeprefix('poison:')}", "arte": f"consumiveis/{arte}"}


def _jogar(alvo: str = "inimigo", **efeito) -> dict:
    return {"arremesso": {"alvo": alvo, **efeito}}


def _lamina(**efeito) -> dict:
    return {"lamina": {"alvo": "inimigo", "salvaguarda": "vigor", "tipoDano": "veneno", **efeito}}


CONSUMIVEIS: dict[str, Any] = {
    # Itens de aventura com efeito (o SRD chama de Adventuring Gear).
    "frasco_acido": _item("Frasco de Ácido", "acid", "Jogado no inimigo: salvaguarda de Agilidade ou 2d6 de ácido.",
                          "tonico", _jogar(salvaguarda="agilidade", dano=[2, 6], tipoDano="acido")),
    "fogo_de_frasco": _item("Fogo de Frasco", "alchemists-fire", "Jogado no inimigo, pega fogo: salvaguarda de Agilidade "
                            "ou 2d4 de fogo.", "elixir-furia", _jogar(salvaguarda="agilidade", dano=[2, 4], tipoDano="fogo")),
    "agua_consagrada": _item("Água Consagrada", "holy-water", "Jogada num corruptor ou morto-vivo: salvaguarda de Agilidade "
                             "ou 2d8 radiante. Nos outros, não faz nada.", "agua-relento",
                             _jogar(salvaguarda="agilidade", dano=[2, 8], tipoDano="radiante", contra=["corruptor", "morto_vivo"])),
    "rede": _item("Rede", "net", "Jogada no inimigo: salvaguarda de Agilidade ou Impedido por até 3 rodadas.", "tonico-tinta",
                  _jogar(salvaguarda="agilidade", condicao="impedido", rodadas=3)),
    "bolinhas_ferro": _item("Bolinhas de Ferro", "ball-bearings", "Espalhadas no chão: cada inimigo faz salvaguarda de "
                            "Agilidade CD 10 ou fica Caído.", "elixir-bronze",
                            _jogar("inimigos", salvaguarda="agilidade", cd=10, condicao="caido", rodadas=1)),
    "estrepes": _item("Estrepes", "caltrops", "Espalhados no chão: cada inimigo faz salvaguarda de Agilidade CD 15 ou "
                      "não troca de zona na próxima rodada.", "elixir-bronze",
                      _jogar("inimigos", salvaguarda="agilidade", cd=15, condicao="lento", rodadas=1)),
    "armadilha_caca": _item("Armadilha de Caça", "hunting-trap", "Armada no caminho do inimigo: salvaguarda de Agilidade "
                            "CD 13 ou 1d4 perfurante e Impedido por até 3 rodadas.", "elixir-bronze",
                            _jogar(salvaguarda="agilidade", cd=13, dano=[1, 4], tipoDano="perfurante", condicao="impedido",
                                   rodadas=3)),
    "grilhoes": _item("Grilhões", "manacles", "Presos num inimigo Agarrado, Incapacitado ou Impedido: salvaguarda de "
                      "Agilidade CD 13 ou Impedido por 3 rodadas.", "elixir-bronze",
                      _jogar(salvaguarda="agilidade", cd=13, condicao="impedido", rodadas=3,
                             precisa=["agarrado", "incapacitado", "impedido"])),
    "antidoto": _item("Antídoto", "antitoxin", "Bebido: tira Envenenado e dá +2 nas salvaguardas de Vigor até o fim da "
                      "missão.", "agua-relento", {"tiraCondicoes": ["envenenado"],
                                                  "efeitos": [{"tipo": "salvaguarda", "atributo": "vigor", "bonus": 2}]}),
    "veneno_simples": _item("Veneno Simples", "poison-basic", f"Passado na lâmina: +1d4 de veneno nos próximos "
                            f"{GOLPES_DA_LAMINA} acertos cortantes ou perfurantes.", "tonico", _lamina(dano=[1, 4])),
    # Venenos de lâmina (o SRD chama de ferimento).
    "peconha_serpente": _item("Peçonha de Serpente", "poison:serpent-venom", "Passada na lâmina: no acerto, salvaguarda de "
                              "Vigor CD 11 ou 3d6 de veneno (metade se passar).", "tonico", _lamina(cd=11, dano=[3, 6]),
                              raridade="incomum"),
    "ferroada_aranha": _item("Ferroada de Aranha", "poison:spiders-sting", "Passada na lâmina: no acerto, salvaguarda de "
                             "Vigor CD 13 ou Envenenado por 3 rodadas.", "tonico", _lamina(cd=13, condicao="envenenado", rodadas=3),
                             raridade="incomum"),
    "veneno_serpe_alada": _item("Veneno de Serpe Alada", "poison:wyvern-poison", "Passado na lâmina: no acerto, salvaguarda "
                                "de Vigor CD 14 ou 6d6 de veneno (metade se passar).", "tonico", _lamina(cd=14, dano=[6, 6]),
                                raridade="raro"),
    "veneno_verme_roxo": _item("Veneno do Verme Roxo", "poison:purple-worm-poison", "Passado na lâmina: no acerto, "
                               "salvaguarda de Vigor CD 17 ou 6d6 de veneno (metade se passar).", "tonico",
                               _lamina(cd=17, dano=[6, 6]), raridade="raro"),
    # Venenos de nuvem e de contato: jogados no inimigo (o SRD chama de inalado e contato).
    "fumaca_raiz": _item("Fumaça de Raiz Queimada", "poison:burnt-othur-fumes", "Frasco que estoura em fumaça: "
                         "salvaguarda de Vigor CD 13 ou 3d6 de veneno e Envenenado por 3 rodadas.", "elixir-furia",
                         _jogar(salvaguarda="vigor", cd=13, dano=[3, 6], tipoDano="veneno", condicao="envenenado", rodadas=3),
                         raridade="incomum"),
    "nevoa_sono": _item("Névoa do Sono", "poison:essence-of-ether", "Frasco que estoura em névoa: salvaguarda de Vigor "
                        "CD 15 ou cai no sono: Atordoado, perde a próxima vez e quem o ataca tem vantagem.", "tonico-tinta",
                        _jogar(salvaguarda="vigor", cd=15, condicao="atordoado", rodadas=1), raridade="incomum"),
    "po_cegueira": _item("Pó da Cegueira", "poison:malice", "Soprado no rosto: salvaguarda de Vigor CD 15 ou Cego por "
                         "3 rodadas.", "tonico-tinta", _jogar(salvaguarda="vigor", cd=15, condicao="cego", rodadas=3),
                         raridade="incomum"),
    "muco_paralisante": _item("Muco Paralisante", "poison:crawler-mucus", "Jogado na pele: salvaguarda de Vigor CD 13 ou "
                              "fica duro: Atordoado, perde a próxima vez e quem o ataca tem vantagem.", "tonico-tinta",
                              _jogar(salvaguarda="vigor", cd=13, condicao="atordoado", rodadas=1), raridade="incomum"),
    "oleo_desmaio": _item("Óleo do Desmaio", "poison:oil-of-taggit", "Jogado na pele: salvaguarda de Vigor CD 13 ou "
                          "desmaia: Atordoado, perde a próxima vez e quem o ataca tem vantagem.", "tonico-tinta",
                          _jogar(salvaguarda="vigor", cd=13, condicao="atordoado", rodadas=1), raridade="incomum"),
}

# Preço na Loja do Porto: o custo do SRD em ouro.
PRECOS = {
    "frasco_acido": 25, "fogo_de_frasco": 50, "agua_consagrada": 25, "rede": 1, "bolinhas_ferro": 1, "estrepes": 1,
    "armadilha_caca": 5, "grilhoes": 2, "antidoto": 50, "veneno_simples": 100, "peconha_serpente": 200,
    "ferroada_aranha": 200, "veneno_serpe_alada": 1200, "veneno_verme_roxo": 2000, "fumaca_raiz": 500, "nevoa_sono": 300,
    "po_cegueira": 250, "muco_paralisante": 200, "oleo_desmaio": 400,
}
