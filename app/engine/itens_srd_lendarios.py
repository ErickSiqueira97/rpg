"""Itens mágicos do SRD 5.2.1, Etapa 1, Parte 4: os Lendários (docs/srd52-comparacao.md).

Mesma forma da Parte 3 (app/engine/itens_srd_epicos.py), com raridade Lendário. Não vão para a loja: caem no achado
da conclusão (app/achado_epico.py) de rank A (1 em 4 achados) e S (1 em 3). Nenhum teto sobe, e a raridade não
multiplica poder: a Armadura +3 fica em +2 na CA e o Cinturão da tempestade em Força 19. O lendário junta mais efeitos
numa peça, não um número maior.

O que a Parte 4 acrescenta ao motor:
- L1 uso que dá Inspiração Heroica (`inspiracao`, app/engine/itens_uso.py), a rolagem de novo que o jogo já tem;
- L2 reação contra técnica inimiga (`soTecnica` em app/engine/reacoes.py): o dano de quem usa técnicas entra pela
  metade, 3 vezes por missão.
"""

from __future__ import annotations

from typing import Any

from app.engine import itens_srd_epicos as _ep
from app.engine.itens_srd import _cond, _resistir, _uso, _v

LENDARIO = "lendario"


def _lendaria(peca: dict) -> dict:
    peca["catalogo"]["raridade"] = LENDARIO
    return peca


def _p(pid: str, nome: str, slot: str, srd: str, descricao: str, efeitos: list | None = None, **mecanica: Any) -> dict:
    return _lendaria(_ep._p(pid, nome, slot, srd, descricao, efeitos, **mecanica))


def _derivada(base: dict, pid: str, nome: str, srd: str, descricao: str, efeitos: list) -> dict:
    return _lendaria(_ep._derivada(base, pid, nome, srd, descricao, efeitos))


_CONTRA_TECNICA = {"tipo": "resiste_tecnicas"}


def _sumico() -> dict:
    return _uso(3, "você some de vista", alvo="proprio", condicao="invisivel", rodadas=3)


def _armas(base: dict[str, Any]) -> list[dict]:
    espada, maca = base["espada_longa"], base["maca"]
    return [
        _derivada(espada, "guardia", "a Guardiã", "defender",
                  "Espada longa que guarda quem a empunha. +2 no ataque e no dano e +1 na defesa.", [*_ep._mais(2), {"tipo": "ca", "bonus": 1}]),
        _derivada(maca, "martelo_ceu_partido", "o Martelo do Céu Partido", "hammer-of-thunderbolts",
                  "+1 no ataque e no dano; +2d6 contra gigantes; uma vez por missão, um trovão que atordoa (4d6 de trovão e "
                  "Atordoado; Vigor CD 15).",
                  [*_ep._mais(1), _ep._contra(6, 2, ["gigante"]),
                   _cond(1, "o martelo parte o céu num trovão", "atordoado", "inimigos", 15, "vigor", 1, dano=[4, 6], tipoDano="trovao")]),
        _derivada(espada, "lamina_promessa", "a Lâmina da Promessa", "holy-avenger",
                  "+3 no ataque e no dano; +2d8 radiante contra corruptores e mortos-vivos; vantagem para sair de condição de técnica.",
                  [*_ep._mais(3), _ep._contra(8, 2, ["corruptor", "morto_vivo"], "radiante"), _CONTRA_TECNICA]),
        _derivada(espada, "lamina_bom_agouro", "a Lâmina do Bom Agouro", "luck-blade",
                  "+1 no ataque e no dano e +1 nas resistências; uma vez por missão, a sorte vira (Inspiração Heroica).",
                  [*_ep._mais(1), {"tipo": "salvaguarda", "atributo": "todas", "bonus": 1},
                   _uso(1, "a lâmina chama a sorte", inspiracao=True)]),
        _derivada(maca, "bastao_senhor", "o Bastão do Senhor", "rod-of-lordly-might",
                  "Bastão de ferro que vira maça. +3 no ataque e no dano; três vezes por missão, impõe medo (Amedrontado; "
                  "Essência CD 15).",
                  [*_ep._mais(3), _cond(3, "o bastão impõe medo", "amedrontado", "inimigos", 15, "essencia", 2)]),
        _derivada(espada, "espada_fio_sem_fim", "a Espada do Fio Sem Fim", "vorpal-sword",
                  "Um fio que não para no osso. +3 no ataque e no dano; +2d8 no crítico.",
                  [*_ep._mais(3), {"tipo": "no_critico", "dado": 8, "qtd": 2}]),
    ]


def _armaduras(base: dict[str, Any]) -> list[dict]:
    return [
        *(_derivada(base[bid], f"{bid}_tempera_tripla", nome, "armor-3",
                    f"{_ep._maiuscula(nome)}: rebatida três vezes por um mestre. +2 na defesa (o teto).", [{"tipo": "ca", "bonus": 2}])
          for bid, nome in (("couro_batido", "o couro batido de têmpera tripla"), ("cota_malha", "a cota de malha de têmpera tripla"),
                            ("peitoral_aco", "o peitoral de têmpera tripla"))),
        _derivada(base["placas"], "placas_inquebravel", "as Placas da Inquebrável", "armor-of-invulnerability",
                  "Placas que nada amassa: resistência a corte, perfuração e impacto.",
                  [_resistir("cortante"), _resistir("perfurante"), _resistir("contundente")]),
    ]


_ELEMENTOS = (("ar", "do Ar", "eletrico", "raio", "resistência a raio e troca de zona sem ataque de oportunidade",
               [_resistir("eletrico"), {"tipo": "passo_livre"}]),
              ("terra", "da Terra", "acido", "ácido", "resistência a ácido", [_resistir("acido")]),
              ("fogo", "do Fogo", "fogo", "fogo", "imune a fogo", [{"tipo": "imune_dano", "dano": "fogo"}]),
              ("agua", "da Água", "frio", "gelo", "resistência a frio e vantagem em Atletismo", [_resistir("frio"), _v("atletismo")]))

_PECAS = [
    _p("manto_sem_vulto", "o Manto Sem Vulto", "manto", "cloak-of-invisibility",
       "Com o capuz posto, ninguém vê quem o veste: três vezes por missão, Invisível por 3 rodadas.", [_sumico()]),
    _p("anel_sem_vulto", "o Anel Sem Vulto", "acessorio", "ring-of-invisibility",
       "Girado no dedo, some com quem o usa: três vezes por missão, Invisível por 3 rodadas.", [_sumico()]),
    _p("esfera_mente_aberta", "a Esfera da Mente Aberta", "acessorio", "crystal-ball-of-mind-reading",
       "Mostra um lugar da missão e o que a ficha do NPC já tem. Vantagem em Intuição.",
       [_v("intuicao"), _uso(1, "a esfera mostra um lugar e um pensamento")]),
    _p("esfera_voz_longe", "a Esfera da Voz Longe", "acessorio", "crystal-ball-of-telepathy",
       "Mostra um lugar da missão e leva a sua voz até lá (o narrador conta).", [_uso(1, "a esfera leva a sua voz longe")]),
    _p("esfera_olhar_verdadeiro", "a Esfera do Olhar Verdadeiro", "acessorio", "crystal-ball-of-true-seeing",
       "Mostra um lugar da missão sem as ilusões; quem a usa vê o invisível.",
       [{"tipo": "ve_invisivel"}, _uso(1, "a esfera mostra o lugar como ele é")]),
    _p("trompa_antigos_ferro", "a Trompa dos Antigos de Ferro", "acessorio", "horn-of-valhalla-4",
       "Chama os guerreiros mais velhos, que lutam ao seu lado.", [_uso(1, "os guerreiros de ferro respondem", eco="os guerreiros de ferro")]),
    _p("frasco_ferro_lacrado", "o Frasco de Ferro Lacrado", "acessorio", "iron-flask",
       "Aberto, solta a criatura presa nele, que luta ao seu lado uma vez.", [_uso(1, "a criatura sai do frasco", eco="a criatura do frasco")],
       arte="especiais/pertence-pessoal"),
    _p("anel_espirito_vento", "o Anel do Espírito do Vento", "acessorio", "ring-of-djinni-summoning",
       "Chama um espírito do vento que luta ao seu lado.", [_uso(1, "o espírito do vento sai do anel", eco="o espírito do vento")]),
    *(_p(f"anel_mando_{eid}", f"o Anel do Mando {titulo}", "acessorio", "ring-of-elemental-command",
         f"+1d8 contra elementais; {texto}; três vezes por missão, 6d6 de {nome_dano}.",
         [_ep._contra(8, 1, ["elemental"]), *extra, _ep._area(f"o anel solta {nome_dano}", [6, 6], dano)])
      for eid, titulo, dano, nome_dano, texto, extra in _ELEMENTOS),
    _p("anel_encanto_devolvido", "o Anel do Encanto Devolvido", "acessorio", "ring-of-spell-turning",
       "Vantagem para sair de condição de técnica; três vezes por missão, o dano de quem usa técnicas entra pela metade.",
       [_CONTRA_TECNICA, {"tipo": "reacao", "reacao": "encanto_devolvido"}]),
    _p("veste_grao_mestre", "a Veste do Grão-Mestre", "manto", "robe-of-the-archmagi",
       "+2 na defesa sem armadura e sem escudo, vantagem para sair de condição de técnica e +2 no ataque das técnicas.",
       [{"tipo": "ca", "bonus": 2, "semArmadura": True}, _CONTRA_TECNICA, {"tipo": "bonus_ataque", "bonus": 2, "tecnica": True}]),
    _p("escaravelho_guardiao", "o Escaravelho Guardião", "acessorio", "scarab-of-protection",
       "+1 nas resistências, vantagem para sair de condição de técnica, e crítico contra você vira acerto normal.",
       [{"tipo": "salvaguarda", "atributo": "todas", "bonus": 1}, _CONTRA_TECNICA, {"tipo": "sem_critico"}], arte="acessorios/simbolo-lume"),
    _p("cola_nao_solta", "a Cola Que Não Solta", "acessorio", "sovereign-glue",
       "Cola qualquer coisa em qualquer coisa, para sempre (o narrador conta).", [_uso(1, "a cola prende de vez")], arte="consumiveis/tonico-tinta"),
    _p("solvente_tudo_solta", "o Solvente Que Tudo Solta", "acessorio", "universal-solvent",
       "Dissolve qualquer cola, até a que não solta (o narrador conta).", [_uso(1, "o solvente desfaz a cola")], arte="consumiveis/tonico-tinta"),
    _p("cajado_mestres", "o Cajado dos Mestres", "acessorio", "staff-of-the-magi",
       "+2 no ataque das técnicas e vantagem para sair de condição de técnica; três vezes por missão, uma bola de fogo "
       "(6d6; Agilidade CD 15).",
       [{"tipo": "bonus_ataque", "bonus": 2, "tecnica": True}, _CONTRA_TECNICA, _ep._area("uma bola de fogo sai do cajado", [6, 6], "fogo")]),
    _p("pedra_orbita_maestria", "a Pedra de Órbita da Maestria", "cabeca", "ioun-stone",
       "Gira em volta da cabeça e afina a mão. +1 nas resistências e nos ataques.",
       [{"tipo": "salvaguarda", "atributo": "todas", "bonus": 1}, {"tipo": "bonus_ataque", "bonus": 1}]),
    _p("pedra_orbita_seiva", "a Pedra de Órbita da Seiva", "cabeca", "ioun-stone",
       "Gira em volta da cabeça e não deixa sangrar: estabiliza sozinho a 0 PV, e os dados de vida curam o dobro.",
       [{"tipo": "fecha_feridas"}]),
    _p("pedra_orbita_absorcao", "a Pedra de Órbita da Absorção Maior", "cabeca", "ioun-stone",
       "Gira em volta da cabeça e bebe técnicas: três vezes por missão, o dano de quem usa técnicas entra pela metade.",
       [{"tipo": "reacao", "reacao": "encanto_devolvido"}]),
    _p("cinturao_forca_tempestade", "o Cinturão da Força da Tempestade", "acessorio", "belt-of-giant-strength",
       "Força pelo menos 19 e vantagem em Atletismo.", [{"tipo": "atributo_minimo", "atributo": "forca", "valor": 19}, _v("atletismo")]),
]


def montar(base: dict[str, Any]) -> dict[str, Any]:
    pecas = [*_armas(base), *_armaduras(base), *_PECAS]
    return {p["id"]: p for p in pecas}


# Itens que o jogo já tinha e que correspondem a um registro lendário do SRD: só ganham a marca de origem.
JA_EXISTEM: dict[str, str] = {}
