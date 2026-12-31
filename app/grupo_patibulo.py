"""Plano de 15/12 (segunda rodada), item 3: a campanha em grupo S "A Praça do Patíbulo", no nível 20, em Véspera.

Peça planejada no mapeamento como S+ (plan-campanha-praca-do-patibulo). Com o ok da Sasa em 15/12, entrou como
rank S, dentro do teto atual do jogo, sem a Ascensão. Arcos A12 e A21 (docs/referencias; o nome das obras fica só no
mapeamento): a execução pública de um condenado que vira guerra numa praça, com muitas frentes ao mesmo tempo e um
comandante que quer a execução como recado; e as relíquias espalhadas pelo mundo, caçadas por um conquistador de
fora que já juntou as dos outros mundos. Teste do disfarce: não há marinha, chapéu de palha, baía, irmão de fogo,
esferas, guerreiro de outro planeta que se transforma nem tirano de cauda. Aqui a praça é a do Relento, em
Véspera, o condenado é o serralheiro que fez o patíbulo, e a relíquia é a Sétima Porta, que ele escondeu no
próprio alçapão da forca.

Entrega a Sétima Porta (porta_7), a única das Sete Portas que ainda não tinha conteúdo que a desse.
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.missions import MissionScript

_PREMISSA = (
    "Em Véspera, o Marechal Cipriano Forca marcou para o amanhecer a execução de Remígio Aldrava, o velho serralheiro do "
    "Relento, na Praça do Patíbulo, e fechou a cidade para que todos assistam. A acusação é traição: Remígio escondeu "
    "da Guarda uma relíquia. Rosa Ferrolho, carcereira da Cadeia da Praça, organiza em segredo a fuga do condenado, e "
    "lá fora das muralhas o Imperador Ozório Vastidão, um conquistador que veio de outro mundo pelas fendas, já juntou "
    "as relíquias de seis mundos e marcha para buscar a que falta. Segredo até as pistas: a relíquia é a Sétima "
    "Porta, e Remígio a escondeu no lugar mais vigiado da cidade, como a maçaneta do alçapão do próprio patíbulo que "
    "ele construiu. Quem abrir o alçapão gira a Sétima Porta; o Marechal sabe disso e marcou a execução como isca "
    "para Ozório."
)

PATIBULO_1 = MissionScript(
    id="grupo-patibulo-1",
    kind="missao",
    title="A Praça do Patíbulo · Noite I: A véspera da forca",
    place="Praça do Patíbulo, no Relento, em Véspera",
    objective="Entrar na cidade fechada, chegar à Cadeia da Praça, descobrir o que a carcereira esconde e escolher o rumo do plano de fuga.",
    beats=(
        _PREMISSA + " O grupo chega à noite, com os portões fechados e os sinos de Véspera calados por ordem do Marechal.",
        "As frentes acontecem ao mesmo tempo: o Portão do Relento, os Telhados da Praça, o Quartel da Guarda e a Cadeia da Praça.",
        "Soldados da Vastidão, os batedores do conquistador, já entraram disfarçados e procuram a relíquia de casa em casa. A cidade inteira dorme na praça para garantir lugar na execução.",
        "A carcereira de chaves no cinto conhece todas as fechaduras da cadeia e não deixa ninguém ver o condenado (NPC com segredo).",
        "Na Cadeia da Praça, o Executor de Praça, um carrasco de armadura negra que nunca tira o capuz, guarda a cela de Remígio. Pode ser enfrentado, distraído com uma ordem falsa do Marechal ou convencido de que a execução é uma armadilha para todos.",
        "O desfecho é uma decisão de grupo sobre o destino do plano de fuga: seguir o plano de Rosa e tirar Remígio esta noite, adiar a fuga para a hora da execução, contar o plano ao Marechal em troca de um julgamento ou deixar Remígio decidir.",
    ),
    span="cerca de 12 a 14 rodadas",
    recommended_level=20,
    final_enemy=("executor_de_praca", "Executor de Praça", 124, 20),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("planoDaCarcereira", "O que a carcereira esconde descoberto", "narrativo"),
        ("executorSuperado", "Executor de Praça superado", "inimigo"),
        ("destinoDaFuga", "Destino do plano de fuga decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "rosa_ferrolho",
            "perfil": "guarda",
            "nomePublico": "a carcereira de chaves no cinto",
            "referencia": "carcereira",
            "nomeReal": "Rosa Ferrolho, filha de Remígio, que organiza a fuga",
            "identidade": "carcereira da Cadeia da Praça e filha de Remígio Aldrava; organiza a fuga do pai e sabe que a relíquia é a maçaneta do alçapão do patíbulo",
            "segredo": "Rosa sabe que, se o pai fugir, o Marechal abre o alçapão vazio de qualquer jeito, e a Sétima Porta vai para quem estiver mais perto da forca ao amanhecer",
            "termos": ["filha de remigio", "plano de fuga", "macaneta do alcapao"],
            "locais": ["portao", "telhados", "quartel", "cadeia"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "planoDaCarcereira",
            "pistas": [
                {"id": "chave", "metodo": "investigar", "cd": 20, "peso": 2,
                 "texto": "No molho de chaves da carcereira há uma chave que não abre nenhuma cela, com a marca de serralheiro de Remígio gravada no cabo."},
                {"id": "olhar", "metodo": "observar", "cd": 20, "peso": 1,
                 "texto": "Quando passa pela praça, a carcereira olha para o alçapão do patíbulo, não para a forca."},
                {"id": "pai", "metodo": "conversar", "cd": 21, "peso": 1,
                 "texto": "Perguntada sobre o condenado, a carcereira diz 'ele fez todas as fechaduras desta cadeia, menos a última', e muda de assunto."},
                {"id": "telhado", "metodo": "arredores", "cd": 20, "peso": 1,
                 "texto": "Nos Telhados da Praça, uma corda escondida desce até a janela da cela de Remígio, com o nó que os serralheiros do Relento usam."},
            ],
        },
    ),
    abertura=("Abra a primeira noite diante do Portão do Relento, fechado, com a Praça do Patíbulo iluminada por "
              "tochas lá dentro, a forca nova recortada contra o céu e os sinos de Véspera calados. Apresente cada herói "
              "pelo nome e peça que escolham a frente de cada um."),
)

PATIBULO_2 = MissionScript(
    id="grupo-patibulo-2",
    kind="missao",
    title="A Praça do Patíbulo · Noite II: A guerra na praça",
    place="Praça do Patíbulo, no Relento, em Véspera",
    objective="Segurar a praça quando a execução vira guerra, alcançar o patíbulo, vencer o Marechal e escolher o que fazer por Remígio Aldrava.",
    beats=(
        _PREMISSA + " Segunda noite, ao amanhecer: o Marechal sobe ao patíbulo com Remígio, e os batedores de Ozório saem do meio da multidão ao mesmo tempo.",
        "As frentes acontecem ao mesmo tempo: a Escadaria do Paço, as Ruas do Relento, a Muralha da Praça e o Patíbulo.",
        "A praça vira guerra: a Guarda contra os soldados do conquistador, e a multidão no meio. Quem segura as Ruas do Relento tira o povo da praça; quem toma a Muralha impede que entrem mais soldados de fora.",
        "No Patíbulo, o Marechal Cipriano Forca, de montante na mão, segura o alçapão fechado até que Ozório apareça. Pode ser enfrentado, convencido a abrir mão da isca se o grupo provar que Ozório já está dentro da cidade, ou cercado se as outras frentes forem vencidas.",
        "O desfecho é uma decisão de grupo sobre o destino de Remígio Aldrava: tirá-lo da praça agora, deixá-lo abrir o alçapão ele mesmo, entregá-lo ao Marechal para ser julgado ou esconder o velho e a maçaneta em lugares diferentes.",
    ),
    span="cerca de 12 a 14 rodadas",
    recommended_level=20,
    final_enemy=("marechal_cipriano_forca", "Marechal Cipriano Forca", 128, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 12), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("patibuloAlcancado", "O Patíbulo alcançado", "narrativo"),
        ("marechalSuperado", "Marechal Cipriano Forca superado", "inimigo"),
        ("destinoDeRemigio", "Destino de Remígio Aldrava decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=("Abra a segunda noite ao amanhecer, com a Praça do Patíbulo lotada, Remígio Aldrava subindo os degraus "
              "da forca ao lado do Marechal e um grito vindo do meio da multidão. Apresente cada herói pelo nome e peça "
              "que escolham a frente de cada um."),
)

PATIBULO_3 = MissionScript(
    id="grupo-patibulo-3",
    kind="missao",
    title="A Praça do Patíbulo · Noite III: O conquistador de fora",
    place="Praça do Patíbulo, no Relento, em Véspera",
    objective="Enfrentar o conquistador que veio de outro mundo pela Sétima Porta, vencer o Imperador Ozório Vastidão e dizer a última palavra sobre a Sétima Porta.",
    beats=(
        _PREMISSA + " Terceira noite: com a praça em ruínas, o Imperador Ozório Vastidão atravessa a muralha em pessoa, trazendo as relíquias de seis mundos penduradas no peito.",
        "As frentes acontecem ao mesmo tempo: a Brecha da Muralha, o Paço em Chamas, a Torre dos Sinos e o Alçapão.",
        "Quem toca os sinos da Torre chama a cidade para lutar; quem apaga o Paço salva os registros de Véspera; quem fecha a Brecha corta a volta do exército de Ozório.",
        "No Alçapão, o Imperador Ozório Vastidão tenta girar a Sétima Porta e, a cada rodada, chama um batedor estelar do mundo dele para cobrir quem estiver perto. Pode ser enfrentado, cercado se a Brecha e a Torre forem tomadas, ou desarmado se alguém girar a maçaneta antes dele.",
        "O desfecho é uma decisão de grupo sobre o destino da Sétima Porta: levar a Sétima Porta com o grupo, devolvê-la a Remígio, quebrar a maçaneta para que ninguém a use ou entregá-la à Guilda de Véspera.",
    ),
    span="cerca de 12 a 14 rodadas",
    recommended_level=20,
    final_enemy=("ozorio_vastidao", "Imperador Ozório Vastidão", 130, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 12), ("qtdDados", 3), ("danoMod", 8), ("tipoDano", "radiante"),
                       ("resistencias", ("radiante", "fogo"))),
    markers=(
        ("alcapaoAlcancado", "O Alçapão alcançado", "narrativo"),
        ("ozorioSuperado", "Imperador Ozório Vastidão superado", "inimigo"),
        ("destinoDaSetimaPorta", "Destino da Sétima Porta decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=("Abra a terceira noite na praça em ruínas, com fumaça subindo do Paço, a muralha aberta ao meio e o "
              "Imperador Ozório Vastidão atravessando a brecha com seis maçanetas brilhando no peito. Apresente cada "
              "herói pelo nome e peça que escolham a frente de cada um."),
)

_SOLDADO = {"nome": "Soldado da Vastidão", "vida": 42, "ca": 18, "ataque": 11, "dado": 10, "danoMod": 5,
            "tipoDano": "cortante"}
_BATEDOR = {"nome": "Batedor estelar", "vida": 30, "ca": 18, "ataque": 11, "dado": 10, "danoMod": 5,
            "tipoDano": "radiante", "chamada": "um batedor estelar",
            "anuncio": "Ozório ergue a mão: um batedor estelar cai do céu do mundo dele {onde}."}

PATIBULO = CampanhaGrupo(
    id="grupo-praca-do-patibulo",
    arco_origem=("A12", "A21"),
    title="A Praça do Patíbulo",
    place="a Praça do Patíbulo, no Relento, em Véspera",
    objective="O Marechal marcou para o amanhecer a execução do velho serralheiro do Relento, e um conquistador de outro mundo marcha para a mesma praça. Entrem na cidade fechada, segurem a praça quando a execução virar guerra e descubram o que o condenado escondeu.",
    span="3 noites (uma sessão cada), 12 a 14 rodadas por noite",
    recommended_level=20,
    rank_minimo="S",
    minimo=2,
    recompensa_item="aldrava_do_patibulo",
    recompensa_extra=("porta_7",),
    resumo_atos=("A véspera da forca", "A guerra na praça", "O conquistador de fora"),
    atos=(
        AtoGrupo(PATIBULO_1, frentes=(("portao", "Portão do Relento"), ("telhados", "Telhados da Praça"),
                                      ("quartel", "Quartel da Guarda"), ("cadeia", "Cadeia da Praça")),
                 final_frente="cadeia",
                 inimigos_frente=tuple({**_SOLDADO, "frente": f, "id": f"soldado_vastidao_{f}"} for f in ("portao", "telhados"))),
        AtoGrupo(PATIBULO_2, frentes=(("paco", "Escadaria do Paço"), ("ruas", "Ruas do Relento"),
                                      ("muralha", "Muralha da Praça"), ("patibulo", "Patíbulo")),
                 final_frente="patibulo",
                 inimigos_frente=tuple({**_SOLDADO, "frente": f, "id": f"soldado_vastidao_{f}"}
                                       for f in ("paco", "ruas", "muralha"))),
        AtoGrupo(PATIBULO_3, frentes=(("brecha", "Brecha da Muralha"), ("chamas", "Paço em Chamas"),
                                      ("sinos", "Torre dos Sinos"), ("alcapao", "Alçapão")),
                 final_frente="alcapao", final_invocador=True, invocado=_BATEDOR,
                 inimigos_frente=tuple({**_SOLDADO, "frente": f, "id": f"soldado_vastidao_{f}"} for f in ("brecha", "sinos"))),
    ),
)
