"""Campanha em grupo "O Leilão da Casa Ponteiro" (Fase C5). Rank C, 2 noites, no Metrônomo.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
o golpe em grupo planejado em detalhe, em que cada um tem um papel e o plano dá errado no meio; e o baile de
máscaras com um impostor no lugar do anfitrião. Teste do disfarce: não há cassino, nem bando com nomes conhecidos,
nem castelo de vampiro. É um leilão de relojoeiros numa cidade de engrenagens, e o impostor é um duplo de corda.
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.missions import MissionScript

_PREMISSA = (
    "No Metrônomo, a cidade de engrenagens, cada morador tem um pêndulo pequeno no peito, que bate junto com o coração. "
    "Na Casa Ponteiro, a família mais rica dos relojoeiros, o Barão Ponteiro vai leiloar à meia-noite a Corda-Mestra: "
    "uma chave de dar corda que para o pêndulo de qualquer um. Alguém contratou o grupo para tirá-la de lá antes do "
    "último lance (segredo até as pistas: o barão do salão é um duplo de corda, e o verdadeiro está preso no cofre)."
)

LEILAO_1 = MissionScript(
    id="grupo-leilao-1",
    kind="missao",
    title="O Leilão da Casa Ponteiro · Noite I: O lance da meia-noite",
    place="Casa Ponteiro, no alto do Metrônomo",
    objective=(
        "Entrar no baile de máscaras da Casa Ponteiro, descobrir quem é o barão de verdade e decidir o destino da "
        "Corda-Mestra antes do último lance."
    ),
    beats=(
        _PREMISSA + " O grupo chega mascarado ao baile, cada um com um papel no plano: quem conversa, quem vigia, quem abre o cofre e quem prepara a fuga pelo telhado.",
        "As frentes acontecem ao mesmo tempo: o Salão dos Lances, a Galeria das Máscaras, o Cofre de Engrenagens e o Telhado das Polias. Uma ação sozinha raramente basta: o plano depende de todos.",
        "O mordomo de luvas brancas sabe demais sobre o barão (NPC com segredo). O barão do salão não pisca e o pêndulo dele bate sem coração.",
        "No Cofre de Engrenagens, o Autômato dos Lances guarda a Corda-Mestra e o barão verdadeiro, amarrado entre as engrenagens. Pode ser enfrentado, enganado com um lance falso ou desligado pela chave de serviço.",
        "Ao bater a meia-noite, o plano dá errado em algum ponto: a guarda percebe uma máscara, o duplo pede a Corda-Mestra antes da hora ou a fuga pelo telhado fica cercada.",
        "O desfecho é uma decisão de grupo sobre o destino da Corda-Mestra: levá-la para quem contratou, devolvê-la ao barão verdadeiro, quebrá-la ou ficar com ela. O grupo pode discordar e a cena mostra isso.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=6,
    final_enemy=("automato_lances", "Autômato dos Lances", 40, 15),
    final_enemy_stats=(("ataque", 6), ("dado", 8), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "contundente")),
    markers=(
        ("duploIdentificado", "O barão falso descoberto", "narrativo"),
        ("automatoSuperado", "Autômato dos Lances superado", "inimigo"),
        ("destinoDaCorda", "Destino da Corda-Mestra decidido", "final"),
    ),
    ambiente=(("luz", "salão iluminado, cofre na penumbra"), ("ruido", "valsa e engrenagens")),
    atores=(
        {
            "id": "mordomo",
            "perfil": "civil",
            "nomePublico": "o mordomo de luvas brancas",
            "referencia": "mordomo",
            "nomeReal": "Lauro Bisel, o mordomo que montou o duplo",
            "identidade": "montou, a mando de um rival, um duplo de corda do Barão Ponteiro e trancou o barão verdadeiro no cofre",
            "segredo": "a chave de corda do duplo está no bolso de dentro do colete dele",
            "termos": ["duplo de corda", "barao falso", "lauro bisel"],
            "locais": ["salao", "galeria", "cofre"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "duploIdentificado",
            "pistas": [
                {"id": "pendulo", "metodo": "observar", "cd": 14, "peso": 1,
                 "texto": "O pêndulo no peito do barão bate certinho demais, sem acelerar quando ele ri."},
                {"id": "luvas", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "As luvas brancas do mordomo têm graxa de engrenagem por dentro, e ele nunca as tira."},
                {"id": "convite", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "Na galeria, a lista de convidados tem o nome do barão riscado e escrito de novo com outra letra."},
                {"id": "nervoso", "metodo": "conversar", "cd": 15, "peso": 2,
                 "texto": "Perguntado sobre o barão, o mordomo diz 'ele não vai precisar de nós depois da meia-noite' e cala na hora."},
            ],
        },
    ),
    abertura=("Abra o baile de máscaras da Casa Ponteiro com a valsa tocando e o relógio do salão marcando onze horas. "
              "Apresente cada herói pelo nome e pelo papel no plano, e peça que escolham a frente de cada um."),
)

LEILAO_2 = MissionScript(
    id="grupo-leilao-2",
    kind="missao",
    title="O Leilão da Casa Ponteiro · Noite II: A décima terceira badalada",
    place="Ruas do Metrônomo, com os portões fechados",
    objective=(
        "Sair do Metrônomo antes que os portões se fechem para sempre, segurar os guardas de corda do duplo e decidir "
        "o destino do duplo."
    ),
    beats=(
        _PREMISSA + " Noite seguinte: o duplo de corda tomou o lugar do barão na cidade e mandou dar a décima terceira badalada, que tranca todos os portões do Metrônomo.",
        "As frentes acontecem ao mesmo tempo: o Portão de Latão, a Praça do Pêndulo, as Galerias de Vapor e a Torre do Relógio Mestre, onde o duplo dá corda aos guardas.",
        "A cada rodada o duplo dá corda a mais um guarda, que sai andando de onde estiver parado. Quem segura uma frente impede que os outros sejam cercados.",
        "Na Torre do Relógio Mestre, o duplo do Barão Ponteiro, com o rosto do barão e a voz de uma caixa de música, defende a corda da cidade. Pode ser enfrentado, parado pela própria chave de corda ou convencido de que não precisa obedecer a quem o montou.",
        "O desfecho é uma decisão de grupo sobre o destino do duplo: desmontá-lo, entregá-lo ao barão verdadeiro, deixá-lo fugir pelas galerias ou dar a ele a própria chave de corda.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=7,
    final_enemy=("duplo_barao", "Duplo do Barão Ponteiro", 36, 14),
    final_enemy_stats=(("ataque", 6), ("dado", 8), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "perfurante")),
    markers=(
        ("portaoAberto", "Um portão aberto para a fuga", "narrativo"),
        ("duploSuperado", "Duplo do Barão superado", "inimigo"),
        ("destinoDoDuplo", "Destino do duplo de corda decidido", "final"),
    ),
    marcos_extras=(
        ("portaoAberto", {"pericia": "percepcao"}),
    ),
    ambiente=(("luz", "noite, lampiões de gás"), ("ruido", "badaladas e engrenagens")),
    abertura=("Abra a segunda noite com a décima terceira badalada soando e os portões do Metrônomo descendo devagar. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

_GUARDA_DE_CORDA = {"nome": "Guarda de corda", "vida": 12, "ca": 14, "ataque": 5, "dado": 6, "danoMod": 2,
                    "tipoDano": "contundente", "chamada": "um guarda de corda",
                    "anuncio": "O duplo gira a chave: um guarda de corda volta a andar {onde}."}

LEILAO = CampanhaGrupo(
    id="grupo-leilao-ponteiro",
    title="O Leilão da Casa Ponteiro",
    place="Metrônomo",
    objective="Um baile de máscaras, um leilão à meia-noite e uma chave que para corações. Tirem a Corda-Mestra de lá.",
    span="2 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=6,
    rank_minimo="C",
    minimo=2,
    recompensa_item="mascara_de_lance",
    resumo_atos=("O lance da meia-noite", "A décima terceira badalada"),
    atos=(
        AtoGrupo(LEILAO_1, frentes=(("salao", "Salão dos Lances"), ("galeria", "Galeria das Máscaras"),
                                    ("cofre", "Cofre de Engrenagens"), ("telhado", "Telhado das Polias")),
                 final_frente="cofre",
                 inimigos_frente=(
                     {"frente": "galeria", "id": "seguranca_galeria", "nome": "Segurança mascarado", "vida": 14, "ca": 14,
                      "ataque": 5, "dado": 6, "danoMod": 2, "tipoDano": "contundente"},
                     {"frente": "telhado", "id": "sentinela_polias", "nome": "Sentinela das polias", "vida": 14, "ca": 13,
                      "ataque": 5, "dado": 8, "danoMod": 1, "tipoDano": "perfurante"})),
        AtoGrupo(LEILAO_2, frentes=(("portao", "Portão de Latão"), ("praca", "Praça do Pêndulo"),
                                    ("galerias", "Galerias de Vapor"), ("torre", "Torre do Relógio Mestre")),
                 final_frente="torre", final_invocador=True, invocado=_GUARDA_DE_CORDA,
                 inimigos_frente=({"frente": "portao", "id": "trava_portao", "nome": "Guarda do portão", "vida": 16, "ca": 14,
                                   "ataque": 5, "dado": 6, "danoMod": 2, "tipoDano": "contundente"},)),
    ),
)
