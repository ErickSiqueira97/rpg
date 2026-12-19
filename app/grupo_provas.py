"""Campanha em grupo "As Provas dos Novatos" (Referências F4, peça 2). Rank E, nível 2, 2 noites, Véspera e o Relento.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome da obra fica só neste comentário): o exame em
etapas de uma turma de novatos que é atacado no torneio final (arco A06), e a perseguição a um colega que deserta
atrás de poder fácil, com a equipe se separando para segurar cada perseguidor (arco A07). Teste do disfarce: não
há aldeias de ninjas, pergaminhos, floresta da morte nem invasor que troca de corpo. Aqui a prova é da Guilda do
Arremate, o "atalho" é um carimbo de rank vendido por um examinador expulso, e quem guarda a ponte é um bicho que
cobra passagem.
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.missions import MissionScript

_PREMISSA_PROVAS = (
    "Em Véspera, a Guilda do Arremate reúne uma turma de novatos para a Prova de Turma: três etapas num dia só, com o "
    "examinador Fausto Régua anotando tudo e sem ajudar ninguém. Na turma estão os heróis, a rival Zuleica Cerca, de "
    "outra turma, e Nico Desgarrado, um novato de família antiga que perde sempre por pouco. Segredo até as pistas: "
    "Severino Atalho, examinador expulso da Guilda por vender aprovação, voltou e oferece aos novatos um 'atalho', "
    "um carimbo de rank que pega sem prova. Zuleica recebeu a oferta e recusou; Nico ainda não respondeu."
)

PROVAS_1 = MissionScript(
    id="grupo-provas-1",
    kind="missao",
    title="As Provas dos Novatos · Noite I: A prova da turma",
    place="Terreiro da Guilda do Arremate, em Véspera",
    objective="Passar pelas etapas da Prova de Turma, descobrir quem oferece o atalho aos novatos e decidir o destino de Nico na prova.",
    beats=(
        _PREMISSA_PROVAS + " O grupo chega ao terreiro de madrugada, com a turma em fila e o examinador lendo as regras devagar.",
        "As frentes acontecem ao mesmo tempo: a Sala do Mapa em Branco, onde se desenha de memória o caminho de uma fenda; o Bosque das Raposas, onde é preciso guardar a insígnia até o amanhecer; o Pátio dos Bonecos; e o Terreiro do Torneio.",
        "As Raposas de Prova roubam a insígnia de quem dorme, e alguém encantou os bonecos de treino para revidar. Quem ajuda um colega de outra turma ganha a confiança do examinador.",
        "A rival de outra turma luta como quem tem pressa e guarda no bolso um cartão que não é da Guilda (NPC com segredo).",
        "No Terreiro do Torneio, no meio da luta final, Severino Atalho invade a arena de capa de examinador e chama os novatos para o atalho. Pode ser enfrentado, desmentido diante da turma ou expulso do terreiro pelo examinador.",
        "O desfecho é uma decisão de grupo sobre o destino de Nico na prova: aprová-lo mesmo derrotado, reprová-lo pela regra ou pedir ao examinador uma nova prova para ele.",
    ),
    span="cerca de 8 a 10 rodadas",
    recommended_level=2,
    final_enemy=("severino_atalho", "Severino Atalho", 20, 13),
    final_enemy_stats=(("ataque", 3), ("dado", 6), ("qtdDados", 1), ("danoMod", 2), ("tipoDano", "perfurante")),
    markers=(
        ("atalhoDescoberto", "Quem oferece o atalho aos novatos descoberto", "narrativo"),
        ("severinoSuperado", "Severino Atalho superado", "inimigo"),
        ("destinoDeNico", "Destino de Nico na prova decidido", "final"),
    ),
    # Fase 1d (bug 2): quem oferece o atalho é Severino, não a rival. O marco era ligado à identidade de Zuleica e
    # nunca marcava; agora vale quando o grupo encara, vence ou desmascara Severino (app/desfecho.marcos_por_evento).
    marcos_extras=(
        ("atalhoDescoberto", {"inimigo": "severino_atalho",
                              "como": "encarar, vencer ou desmascarar Severino Atalho, que oferece o atalho aos novatos"}),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "zuleica",
            "perfil": "guarda",
            "nomePublico": "a rival de outra turma, de rapieira na cintura",
            "referencia": "rival",
            "nomeReal": "Zuleica Cerca, que recusou o atalho",
            "identidade": "recebeu de Severino Atalho a oferta de um carimbo que pega sem prova e recusou; desde então ele ronda a turma atrás de quem aceite",
            "segredo": "guarda no bolso o cartão de Severino, com o lugar do encontro escrito atrás: a Ponte Velha do Relento",
            "termos": ["cartao do atalho", "recusou o atalho"],
            "locais": ["mapa", "bosque", "patio", "terreiro"],
            "pistasParaIdentificar": 3,
            "pistas": [
                {"id": "cartao", "metodo": "investigar", "cd": 11, "peso": 2,
                 "texto": "No bolso da rival, um cartão sem selo da Guilda: 'O atalho pega sem prova. Ponte Velha do Relento, depois do torneio.'"},
                {"id": "olhar", "metodo": "observar", "cd": 10, "peso": 1,
                 "texto": "A rival não tira os olhos de Nico Desgarrado, como quem sabe de uma oferta que ele ainda não recusou."},
                {"id": "recusa", "metodo": "conversar", "cd": 11, "peso": 1,
                 "texto": "Perguntada por que luta com tanta pressa, a rival diz: 'Porque eu disse não a um homem que vende carimbo.'"},
                {"id": "bonecos", "metodo": "arredores", "cd": 10, "peso": 1,
                 "texto": "Nos bonecos de treino encantados há o mesmo cheiro de cera do cartão: alguém de fora mexeu neles de noite."},
            ],
        },
    ),
    abertura=("Abra a primeira noite no Terreiro da Guilda do Arremate, de madrugada, com a turma em fila, o examinador "
              "lendo as regras e Nico Desgarrado ajeitando a espada curta. Apresente cada herói pelo nome e peça que "
              "escolham a frente de cada um."),
)

PROVAS_2 = MissionScript(
    id="grupo-provas-2",
    kind="missao",
    title="As Provas dos Novatos · Noite II: A ponte do desertor",
    place="Ponte Velha do Relento, em Véspera",
    objective="Alcançar Nico antes da Ponte Velha, segurar os perseguidores de Severino e decidir o destino de Nico.",
    beats=(
        _PREMISSA_PROVAS + " Segunda noite: Nico Desgarrado sumiu da Guilda depois da prova, com a espada curta e o cartão de Severino. Ele vai encontrar o atalho na Ponte Velha do Relento.",
        "As frentes acontecem ao mesmo tempo: a Estrada do Relento, o Campo de Cardos, o Moinho Velho e a Ponte Velha. Em cada frente, um Perseguidor de Capuz de Severino tenta atrasar quem vem atrás.",
        "Cada herói segura um perseguidor para que os outros sigam: quem fica para trás não chega à ponte, mas sem ele ninguém chega.",
        "Debaixo da Ponte Velha mora a Cobra-de-Ponte, que cobra passagem em sangue. Ela deixou Nico passar sem cobrar e se enrola nas tábuas para os heróis. Pode ser enfrentada, paga com um corte pequeno ou distraída com o cartão de Severino, que cheira a quem a alimenta.",
        "O desfecho é uma decisão de grupo sobre o destino de Nico: trazê-lo de volta à Guilda, deixá-lo seguir o atalho ou entregá-lo ao examinador como desertor.",
    ),
    span="cerca de 8 a 10 rodadas",
    recommended_level=2,
    final_enemy=("cobra_de_ponte", "Cobra-de-Ponte", 22, 13),
    final_enemy_stats=(("ataque", 4), ("dado", 6), ("qtdDados", 1), ("danoMod", 2), ("tipoDano", "veneno"),
                       ("resistencias", ("veneno",))),
    markers=(
        ("pontePerto", "A Ponte Velha do Relento alcançada", "narrativo"),
        ("cobraSuperada", "Cobra-de-Ponte superada", "inimigo"),
        ("destinoDoDesertor", "Destino de Nico, o desertor, decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    abertura=("Abra a segunda noite na Estrada do Relento, com a lua baixa, o rastro das botas de Nico na terra e quatro "
              "capuzes esperando adiante. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

_RAPOSA = {"nome": "Raposa de Prova", "vida": 6, "ca": 12, "ataque": 3, "dado": 4, "danoMod": 1, "tipoDano": "perfurante"}
_BONECO = {"nome": "Boneco de Palha Armado", "vida": 8, "ca": 11, "ataque": 3, "dado": 6, "danoMod": 1,
           "tipoDano": "contundente"}
_PERSEGUIDOR = {"nome": "Perseguidor de Capuz", "vida": 9, "ca": 12, "ataque": 3, "dado": 6, "danoMod": 1,
                "tipoDano": "cortante"}

PROVAS = CampanhaGrupo(
    id="grupo-provas-dos-novatos",
    arco_origem=("A06", "A07"),
    title="As Provas dos Novatos",
    place="Véspera e o Relento",
    objective="A Guilda do Arremate põe a turma à prova, e um examinador expulso oferece aos novatos um atalho. Passem pela prova juntos e alcancem quem desertar antes da ponte.",
    span="2 noites (uma sessão cada), 8 a 10 rodadas por noite",
    recommended_level=2,
    rank_minimo="E",
    minimo=2,
    recompensa_item="apito_de_turma",
    resumo_atos=("A prova da turma", "A ponte do desertor"),
    atos=(
        AtoGrupo(PROVAS_1, frentes=(("mapa", "Sala do Mapa em Branco"), ("bosque", "Bosque das Raposas"),
                                    ("patio", "Pátio dos Bonecos"), ("terreiro", "Terreiro do Torneio")),
                 final_frente="terreiro",
                 inimigos_frente=({**_RAPOSA, "frente": "bosque", "id": "raposa_de_prova_bosque"},
                                  {**_BONECO, "frente": "patio", "id": "boneco_palha_armado_patio"})),
        AtoGrupo(PROVAS_2, frentes=(("estrada", "Estrada do Relento"), ("cardos", "Campo de Cardos"),
                                    ("moinho", "Moinho Velho"), ("ponte", "Ponte Velha")),
                 final_frente="ponte",
                 inimigos_frente=tuple({**_PERSEGUIDOR, "frente": f, "id": f"perseguidor_capuz_{f}"}
                                       for f in ("estrada", "cardos", "moinho"))),
    ),
)
