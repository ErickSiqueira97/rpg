"""Fase C10 (arcos restantes das Referências): campanhas em grupo novas, um arco por PR.

Fontes (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
- A Caravana do Sono Lento: o veículo longo cheio de passageiros que um inimigo prende em sonhos, com cada herói
  preso no próprio sonho até acordar; e o assalto em camadas de sonho, cada camada mais funda e com o tempo mais
  lento, para tirar uma coisa da cabeça de alguém.
Teste do disfarce: não há trem, espadachim de brinco, pião que gira nem arquiteto de sonhos contratado. É uma
caravana de carroças na estrada do Relento, e quem faz dormir é uma tecelã que guarda o próprio luto nas camadas.
- A Feira que Virou Pedra: a noite de festa que vira armadilha planejada, com o protetor da cidade preso numa caixa
  e cada grupo segurando um bairro; e o surto que transforma gente em estátua, com uma criança que não é afetada e
  precisa ser levada através da cidade.
Teste do disfarce: não há estação de metrô, feiticeiro de venda nos olhos, cubo-prisão, fungo nem zumbi. O protetor
é o sineiro de Véspera, a caixa é uma caixa de música, e o surto vem de um pó de estátua vendido como açúcar.
- A Serpe Debaixo da Prata: a mina contratada que cava fundo demais e acorda o que dorme sobre o tesouro, com o
  contador que descobre a verdade nos livros; e o punhado de heróis que segura um desfiladeiro estreito por noites
  seguidas enquanto o povo atravessa.
Teste do disfarce: não há anões, ladrão contratado, anel, reis de capa vermelha nem exército de milhares. É uma vila
de mineiros do Cinzário, o tesouro é um veio de prata que canta e quem dorme nele é uma serpe de cinza que só quer
voltar a dormir.
- O Viveiro que Apagou o Vale: as criaturas mágicas que fogem do jardim de quem as cuida e precisam ser recolhidas
  sem machucar; e o nobre de terra estrangeira que prende um vale inteiro numa estação parada por causa de um luto.
Teste do disfarce: não há maleta com bichos, cidade grande, castelo de vampiro nem caçadores de monstros. É um vale
da Aquarela, os bichos foram pintados vivos por um mestre-pintor e o conde quer só um outono que não acabe.
- As Seis Lentes do Rasgo: o conquistador que quase completa um conjunto de seis peças de poder, com uma primeira
  noite que termina em derrota; e a magia que cobra em memória, com o conselho da cidade preparando um ritual em
  que todos pagam.
Teste do disfarce: não há manopla, estalar de dedos, titã roxo nem forja de anões. As peças são lentes de um
astrolábio, o conquistador é um lapidador que esqueceu o próprio mundo e o preço do escudo da cidade é uma lembrança
de cada morador.
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.missions import MissionScript

_PREMISSA_SONO = (
    "A Caravana Lenta cruza a estrada do Relento em doze carroças cobertas, sempre à noite. Desde a última lua, os "
    "passageiros dormem ao partir e acordam do outro lado sem uma lembrança. O grupo embarca para descobrir por quê. "
    "Segredo até as pistas: a tecelã Morgana Fiandeira, que faz os cobertores da caravana, costura neles fios de sono "
    "para guardar, nas camadas dos sonhos dos passageiros, a última tarde que passou com a filha."
)

SONO_1 = MissionScript(
    id="grupo-sono-1",
    kind="missao",
    title="A Caravana do Sono Lento · Noite I: O primeiro sono",
    place="Caravana Lenta, na estrada do Relento",
    objective="Ficar acordado na caravana, descobrir quem faz os passageiros dormirem e escolher o que fazer com os cobertores.",
    beats=(
        _PREMISSA_SONO + " O grupo sobe na caravana ao anoitecer. Os passageiros bocejam antes da primeira curva.",
        "As frentes acontecem ao mesmo tempo: a Carroça dos Cobertores, a Boleia do Cocheiro, a Carroça dos Passageiros e a Carroça do Fundo, onde os sonhos de todos se encontram.",
        "Quem dorme cai num sonho próprio e só acorda se outro herói o chamar pelo nome ou se achar uma porta no sonho.",
        "A tecelã de dedos enrolados em fio sabe por que todos dormem (NPC com segredo).",
        "Na Carroça do Fundo, o Guardião do Primeiro Sono, um gigante feito de cobertores costurados, guarda a passagem para o sonho mais fundo. Pode ser enfrentado, desfeito puxando o fio certo ou embalado até dormir ele mesmo.",
        "O desfecho é uma decisão de grupo sobre o destino dos cobertores: queimá-los e acordar todo mundo de uma vez, desfazer os fios um por um, guardar um cobertor para entrar nos sonhos de novo ou deixar a tecelã decidir.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=10,
    final_enemy=("guardiao_primeiro_sono", "Guardião do Primeiro Sono", 58, 16),
    final_enemy_stats=(("ataque", 7), ("dado", 8), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "contundente"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("tecelaDescoberta", "Quem faz os passageiros dormirem descoberto", "narrativo"),
        ("primeiroSonoSuperado", "Guardião do Primeiro Sono superado", "inimigo"),
        ("destinoDosCobertores", "Destino dos cobertores da caravana decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "tecela",
            "perfil": "comerciante",
            "nomePublico": "a tecelã de dedos enrolados em fio",
            "referencia": "tecelã",
            "nomeReal": "Morgana Fiandeira, que costura fios de sono nos cobertores",
            "identidade": "faz os cobertores da Caravana Lenta e costura neles fios de sono; guarda nas camadas dos sonhos dos passageiros a última tarde que passou com a filha",
            "segredo": "cada passageiro esquece uma lembrança porque a tecelã troca essa lembrança por um pedaço da tarde da filha",
            "termos": ["fios de sono", "tarde da filha", "cobertores"],
            "locais": ["cobertores", "boleia", "passageiros", "fundo"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "tecelaDescoberta",
            "pistas": [
                {"id": "fio", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "Na barra de cada cobertor há um fio cinza que brilha fraco no escuro e termina num nó igual em todos."},
                {"id": "dedos", "metodo": "observar", "cd": 14, "peso": 1,
                 "texto": "A tecelã é a única passageira que nunca boceja, e os dedos dela estão enrolados no mesmo fio cinza."},
                {"id": "filha", "metodo": "conversar", "cd": 15, "peso": 2,
                 "texto": "Perguntada sobre a família, a tecelã diz 'ela adorava viajar à noite' e para de costurar."},
                {"id": "lembranca", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "Os passageiros que acordaram em viagens anteriores contam, cada um, um sonho com a mesma menina de chapéu de palha."},
            ],
        },
    ),
    abertura=("Abra a primeira noite na partida da Caravana Lenta, com as doze carroças acendendo as lanternas e os "
              "passageiros bocejando. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

SONO_2 = MissionScript(
    id="grupo-sono-2",
    kind="missao",
    title="A Caravana do Sono Lento · Noite II: As camadas fundas",
    place="Sonho fundo da Caravana Lenta",
    objective="Descer pelas camadas do sonho até a tarde guardada, enfrentar a Senhora do Sono Fundo e dizer a última palavra sobre a tarde guardada.",
    beats=(
        _PREMISSA_SONO + " Segunda noite: o grupo dorme de propósito para descer ao sonho que todos os passageiros dividem. Em cada camada o tempo anda mais devagar; quem cai numa camada funda demais pode não voltar.",
        "As frentes acontecem ao mesmo tempo: a Camada da Estrada, a Camada da Vila, a Camada do Quarto e a Tarde Guardada, a camada mais funda.",
        "A cada rodada a Senhora do Sono Fundo chama um sonâmbulo, um passageiro preso que anda dormindo. Quem segura a Camada da Estrada mantém aberto o caminho de volta.",
        "Na Tarde Guardada, a filha da tecelã brinca num campo de trigo que nunca escurece e pergunta aos heróis se eles vieram buscá-la. O grupo pode discordar e a cena mostra isso.",
        "A Senhora do Sono Fundo é o luto da tecelã que ganhou forma no sonho. Pode ser enfrentada, acalmada contando a ela o que a filha diria, ou deixada para trás se o grupo acordar todos antes.",
        "O desfecho é uma decisão de grupo sobre o destino da tarde guardada: desfazê-la e devolver as lembranças dos passageiros, deixar a tecelã ficar nela para sempre, levar a tarde para um único cobertor que só ela usa, ou contar tudo aos passageiros e deixar que decidam.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=11,
    final_enemy=("senhora_sono_fundo", "Senhora do Sono Fundo", 50, 15),
    final_enemy_stats=(("ataque", 7), ("dado", 10), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "psiquico")),
    markers=(
        ("tardeAlcancada", "A tarde guardada alcançada", "narrativo"),
        ("senhoraDoSonoSuperada", "Senhora do Sono Fundo superada", "inimigo"),
        ("destinoDaTarde", "Destino da tarde guardada decidido", "final"),
    ),
    ambiente=(("luz", "nevoa"), ("ruido", "baixo")),
    abertura=("Abra a segunda noite com o grupo deitado nas carroças, os olhos pesando e a primeira camada do sonho "
              "se abrindo: a mesma estrada, mas com as lanternas paradas no ar. Apresente cada herói pelo nome e "
              "peça que escolham a frente de cada um."),
)

_SONAMBULO = {"nome": "Sonâmbulo", "vida": 14, "ca": 13, "ataque": 5, "dado": 6, "danoMod": 2, "tipoDano": "contundente",
              "chamada": "um sonâmbulo", "anuncio": "A Senhora estala os dedos: um sonâmbulo se levanta {onde}."}
_COCHEIRO_SONHO = {"nome": "Cocheiro do Sonho", "vida": 22, "ca": 14, "ataque": 6, "dado": 8, "danoMod": 3,
                   "tipoDano": "cortante"}

SONO = CampanhaGrupo(
    id="grupo-caravana-sono-lento",
    arco_origem=("A16", "L14"),
    title="A Caravana do Sono Lento",
    place="Relento",
    objective="Uma caravana onde todos dormem e acordam sem uma lembrança. Fiquem acordados, desçam ao sonho e tragam de volta o que foi levado.",
    span="2 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=10,
    rank_minimo="B",
    minimo=2,
    recompensa_item="cobertor_do_despertar",
    resumo_atos=("O primeiro sono", "As camadas fundas"),
    atos=(
        AtoGrupo(SONO_1, frentes=(("cobertores", "Carroça dos Cobertores"), ("boleia", "Boleia do Cocheiro"),
                                  ("passageiros", "Carroça dos Passageiros"), ("fundo", "Carroça do Fundo")),
                 final_frente="fundo",
                 inimigos_frente=tuple({**_COCHEIRO_SONHO, "frente": f, "id": f"cocheiro_sonho_{f}"}
                                       for f in ("boleia", "passageiros"))),
        AtoGrupo(SONO_2, frentes=(("estrada", "Camada da Estrada"), ("vila", "Camada da Vila"),
                                  ("quarto", "Camada do Quarto"), ("tarde", "Tarde Guardada")),
                 final_frente="tarde", final_invocador=True, invocado=_SONAMBULO,
                 inimigos_frente=tuple({**_COCHEIRO_SONHO, "frente": f, "id": f"cocheiro_sonho_{f}"}
                                       for f in ("estrada", "vila"))),
    ),
)

_PREMISSA_FEIRA = (
    "Na noite da Feira das Lanternas, todo o Largo do Mercado Velho de Véspera sai às ruas. Durante a festa, o "
    "Sineiro Bento Badalo, que toca o sino que afasta os perigos da cidade, é trancado dentro de uma caixa de música "
    "e o sino para. Ao mesmo tempo, quem come os doces da feira começa a virar pedra, devagar, dos pés à cabeça. "
    "Segredo até as pistas: o doceiro Quirino Melaço vendeu, sem saber, um açúcar misturado com pó de estátua do "
    "Cinzário; quem pagou o açúcar foi a mesma mão que trancou o sineiro."
)

FEIRA_1 = MissionScript(
    id="grupo-feira-1",
    kind="missao",
    title="A Feira que Virou Pedra · Noite I: O sino calado",
    place="Largo do Mercado Velho, em Véspera",
    objective="Segurar os bairros durante a festa, descobrir de onde vem o açúcar que vira pedra e escolher o que fazer com a caixa de música.",
    beats=(
        _PREMISSA_FEIRA + " O grupo está na feira quando o sino para no meio de uma badalada e as primeiras pessoas param de se mexer.",
        "As frentes acontecem ao mesmo tempo: a Rua dos Doces, a Torre do Sino, o Beco das Lanternas e a Praça do Coreto, onde a caixa de música toca sozinha.",
        "O doceiro de avental branco sabe de onde veio o açúcar e tem medo de ser culpado (NPC com segredo).",
        "Na Praça do Coreto, o Mascarado da Caixa, um vulto de máscara de porcelana que dá corda na caixa de música, guarda o sineiro preso. Pode ser enfrentado, enganado com uma caixa igual ou distraído enquanto alguém para a corda.",
        "O desfecho é uma decisão de grupo sobre o destino da caixa de música: quebrá-la e soltar o sineiro na hora, levá-la fechada para a Guilda estudar, dar corda ao contrário para ver quem a fez ou entregá-la ao povo da feira.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=7,
    final_enemy=("mascarado_caixa", "Mascarado da Caixa", 40, 14),
    final_enemy_stats=(("ataque", 5), ("dado", 8), ("qtdDados", 1), ("danoMod", 3), ("tipoDano", "perfurante")),
    markers=(
        ("acucarDescoberto", "De onde vem o açúcar que vira pedra descoberto", "narrativo"),
        ("mascaradoSuperado", "Mascarado da Caixa superado", "inimigo"),
        ("destinoDaCaixa", "Destino da caixa de música decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "doceiro",
            "perfil": "comerciante",
            "nomePublico": "o doceiro de avental branco",
            "referencia": "doceiro",
            "nomeReal": "Quirino Melaço, que vendeu o açúcar de pedra",
            "identidade": "doceiro da feira; comprou um açúcar barato de um vendedor mascarado e vendeu doces feitos com ele a noite toda, sem saber que era pó de estátua",
            "segredo": "o vendedor pagou ao doceiro com uma moeda que tem o brasão da Torre do Sino",
            "termos": ["acucar de pedra", "po de estatua", "vendedor mascarado"],
            "locais": ["doces", "torre", "lanternas", "coreto"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "acucarDescoberto",
            "pistas": [
                {"id": "saco", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "Atrás da banca de doces, um saco de açúcar cinza que range como areia, sem marca de moinho nenhum."},
                {"id": "maos", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "O doceiro esconde as mãos no avental; as pontas dos dedos dele já estão duras e brancas como pedra."},
                {"id": "moeda", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Perguntado sobre o açúcar, o doceiro mostra a moeda com que foi pago e diz 'era o melhor preço da vida'."},
                {"id": "criancas", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Em volta da banca, só uma menina que comeu três doces continua se mexendo sem nenhuma mancha de pedra."},
            ],
        },
    ),
    abertura=("Abra a primeira noite no meio da Feira das Lanternas, com música, doces e lanternas, um segundo antes "
              "de o sino parar. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

FEIRA_2 = MissionScript(
    id="grupo-feira-2",
    kind="missao",
    title="A Feira que Virou Pedra · Noite II: A menina que não vira pedra",
    place="Ruas de pedra de Véspera",
    objective="Levar a menina que não vira pedra até a botica do outro lado da cidade, enfrentar a Mão do Sino e escolher a quem vai a cura.",
    beats=(
        _PREMISSA_FEIRA + " Segunda noite: metade do bairro virou estátua. Dorinha, a menina que comeu os doces e não endureceu, tem no sangue o que a boticária precisa para a cura.",
        "As frentes acontecem ao mesmo tempo: a Ladeira das Estátuas, a Ponte dos Lampiões, o Mercado Fechado e a Botica da Esquina.",
        "A cada rodada a Mão do Sino toca um sininho e uma estátua de pedra volta a andar sob as ordens dela. Quem segura a Ponte dos Lampiões mantém aberto o caminho até a botica.",
        "Dorinha tem medo e pede para voltar para a mãe, que virou estátua na feira. O grupo pode discordar sobre parar ou seguir, e a cena mostra isso.",
        "A Mão do Sino é a ajudante do sineiro, Adélia Badalo, que quis o sino só para ela e trancou o mestre. Pode ser enfrentada, desmascarada diante das estátuas que ainda escutam, ou convencida a tocar o sino de volta.",
        "O desfecho é uma decisão de grupo sobre o destino da cura: dar a cura a todo o bairro de uma vez, curar primeiro a mãe de Dorinha, guardar o sangue da menina com a Guilda para outros surtos ou deixar Dorinha e a mãe decidirem.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=8,
    final_enemy=("mao_do_sino", "Mão do Sino", 36, 14),
    final_enemy_stats=(("ataque", 5), ("dado", 6), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "trovao")),
    markers=(
        ("boticaAlcancada", "A botica alcançada com Dorinha", "narrativo"),
        ("maoSuperada", "Mão do Sino superada", "inimigo"),
        ("destinoDaCura", "Destino da cura do bairro decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("ruido", "baixo")),
    abertura=("Abra a segunda noite nas ruas de pedra de Véspera, com estátuas paradas no meio de um passo, lanternas "
              "caídas e Dorinha segurando a mão de um dos heróis. Apresente cada herói pelo nome e peça que escolham "
              "a frente de cada um."),
)

_ESTATUA = {"nome": "Estátua andante", "vida": 12, "ca": 14, "ataque": 4, "dado": 6, "danoMod": 2, "tipoDano": "contundente",
            "chamada": "uma estátua andante", "anuncio": "Um sininho toca: uma estátua de pedra volta a andar {onde}."}
_VENDEDOR_PO = {"nome": "Vendedor de pó", "vida": 14, "ca": 13, "ataque": 4, "dado": 6, "danoMod": 2,
                "tipoDano": "cortante"}

FEIRA = CampanhaGrupo(
    id="grupo-feira-virou-pedra",
    arco_origem=("A17", "J09"),
    title="A Feira que Virou Pedra",
    place="Véspera",
    objective="Na noite da festa, o sino da cidade parou e quem comeu os doces está virando pedra. Segurem os bairros e levem a única menina imune até a cura.",
    span="2 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=7,
    rank_minimo="C",
    minimo=2,
    recompensa_item="sininho_do_sineiro",
    resumo_atos=("O sino calado", "A menina que não vira pedra"),
    atos=(
        AtoGrupo(FEIRA_1, frentes=(("doces", "Rua dos Doces"), ("torre", "Torre do Sino"),
                                   ("lanternas", "Beco das Lanternas"), ("coreto", "Praça do Coreto")),
                 final_frente="coreto",
                 inimigos_frente=tuple({**_VENDEDOR_PO, "frente": f, "id": f"vendedor_po_{f}"} for f in ("doces", "lanternas"))),
        AtoGrupo(FEIRA_2, frentes=(("ladeira", "Ladeira das Estátuas"), ("ponte", "Ponte dos Lampiões"),
                                   ("mercado", "Mercado Fechado"), ("botica", "Botica da Esquina")),
                 final_frente="botica", final_invocador=True, invocado=_ESTATUA,
                 inimigos_frente=tuple({**_VENDEDOR_PO, "frente": f, "id": f"vendedor_po_{f}"} for f in ("ladeira", "mercado"))),
    ),
)

_PREMISSA_SERPE = (
    "Vila Candeia, na Serra do Carvoeiro do Cinzário, vive da prata do Veio Cantante, que zumbe baixinho quando é "
    "cavado. Há um mês a mina respira: sopros quentes sobem das galerias, as lamparinas se apagam sozinhas e a prata "
    "sai morna das paredes. A Companhia Lavra-Funda chamou o grupo para descobrir o motivo. Segredo até as pistas: o "
    "dono da Companhia, Otaviano Crisol, mandou cavar abaixo da marca que o avô dele deixou na rocha, porque vendeu "
    "adiantada a prata de um ano inteiro; abaixo da marca dorme a Serpe de Cinza, enrolada no veio."
)

SERPE_1 = MissionScript(
    id="grupo-serpe-1",
    kind="missao",
    title="A Serpe Debaixo da Prata · Noite I: O veio que respira",
    place="Mina do Veio Cantante, na Serra do Carvoeiro",
    objective="Descer na mina que respira, descobrir por que cavaram fundo demais e escolher com quem fica o segundo livro de contas.",
    beats=(
        _PREMISSA_SERPE + " O grupo desce no turno da noite, quando os mineiros sobem com pressa e não querem falar.",
        "As frentes acontecem ao mesmo tempo: a Galeria Alta, o Poço do Elevador, a Sala dos Livros e o Veio Cantante, onde a parede de prata está quente ao toque.",
        "A contadora de óculos sujos de cinza guarda um segundo livro de contas e tem medo de perder o emprego e a casa (NPC com segredo).",
        "No Veio Cantante, a Guarda de Prata Viva, uma figura feita da prata que escorreu e esfriou com a forma de um mineiro, não deixa ninguém cavar mais. Pode ser enfrentada, atraída para a galeria alagada onde a água fria a endurece, ou acalmada devolvendo à parede a prata tirada abaixo da marca.",
        "O desfecho é uma decisão de grupo sobre o destino do segundo livro de contas: lê-lo em voz alta na praça de Candeia, entregá-lo à Guilda, usá-lo para obrigar Otaviano a pagar a saída da vila ou queimá-lo para proteger a contadora.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=13,
    final_enemy=("guarda_prata_viva", "Guarda de Prata Viva", 76, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "contundente"),
                       ("resistencias", ("cortante", "perfurante"))),
    markers=(
        ("livroDescoberto", "Por que cavaram fundo demais descoberto", "narrativo"),
        ("guardaDePrataSuperada", "Guarda de Prata Viva superada", "inimigo"),
        ("destinoDoLivro", "Destino do segundo livro de contas decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "contadora",
            "perfil": "civil",
            "nomePublico": "a contadora de óculos sujos de cinza",
            "referencia": "contadora",
            "nomeReal": "Benedita Ábaco, que guarda o segundo livro de contas",
            "identidade": "contadora da Companhia Lavra-Funda; anotou num segundo livro, escondido, cada palmo cavado abaixo da marca do avô e cada carroça de prata vendida adiantada",
            "segredo": "Otaviano pagou a contadora para refazer o livro oficial e apagar a marca do avô das contas",
            "termos": ["segundo livro", "marca do avo", "prata adiantada"],
            "locais": ["galeria", "elevador", "livros", "veio"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "livroDescoberto",
            "pistas": [
                {"id": "marca", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "Na Galeria Alta, uma linha antiga riscada na rocha com a frase 'daqui pra baixo, não'; as marcas de picareta continuam muito abaixo dela."},
                {"id": "tinta", "metodo": "observar", "cd": 14, "peso": 1,
                 "texto": "O livro oficial da Sala dos Livros tem as últimas páginas escritas com tinta nova sobre números raspados."},
                {"id": "medo", "metodo": "conversar", "cd": 15, "peso": 1,
                 "texto": "Perguntada sobre a profundidade, a contadora responde rápido demais e pergunta se a Guilda protege quem fala."},
                {"id": "carrocas", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "No pátio, carroças carregadas de prata com o selo de um comprador de fora, pagas há meses e ainda esperando a carga."},
            ],
        },
    ),
    abertura=("Abra a primeira noite na boca da Mina do Veio Cantante, com o zumbido da prata subindo pelo chão e um "
              "sopro quente apagando as lamparinas. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

SERPE_2 = MissionScript(
    id="grupo-serpe-2",
    kind="missao",
    title="A Serpe Debaixo da Prata · Noite II: O passo das três fogueiras",
    place="Garganta do Carvoeiro, acima de Vila Candeia",
    objective="Segurar a Garganta do Carvoeiro enquanto Candeia atravessa, enfrentar a Serpe de Cinza e escolher o futuro do Veio Cantante.",
    beats=(
        _PREMISSA_SERPE + " Segunda noite: a Serpe acordou e sobe pela mina. O único caminho para fora da serra é a Garganta do Carvoeiro, estreita o bastante para três pessoas lado a lado.",
        "As frentes acontecem ao mesmo tempo: a Boca da Mina, a Ponte de Corda, a Garganta do Carvoeiro e o Ninho da Serpe, no fundo da galeria aberta.",
        "As carroças de Candeia atravessam a garganta durante a noite inteira. Três fogueiras marcam o caminho: enquanto alguém segura cada uma, as carroças passam; se todas apagarem, a fila para.",
        "A cada rodada a Serpe de Cinza sacode a serra e uma cria de brasa se solta das paredes. Quem segura a Ponte de Corda impede que as crias cheguem às carroças.",
        "A Serpe não quer a vila, quer dormir de novo sobre a prata. Pode ser enfrentada, embalada com o canto antigo dos mineiros que o avô de Otaviano deixou escrito, ou acalmada com a prata vendida trazida de volta ao ninho.",
        "O desfecho é uma decisão de grupo sobre o destino do Veio Cantante: lacrar a mina com a Serpe dormindo, devolver toda a prata e deixar o veio para ela, levar a Serpe para longe numa trilha de prata ou deixar o povo de Candeia votar.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=14,
    final_enemy=("serpe_de_cinza", "Serpe de Cinza", 84, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "fogo"),
                       ("resistencias", ("fogo",))),
    markers=(
        ("gargantaSegura", "Candeia atravessou a Garganta do Carvoeiro", "narrativo"),
        ("serpeSuperada", "Serpe de Cinza superada", "inimigo"),
        ("destinoDoVeio", "Destino do Veio Cantante decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=("Abra a segunda noite na Garganta do Carvoeiro, com as três fogueiras acesas, a fila de carroças de "
              "Candeia esperando e a serra tremendo lá embaixo. Apresente cada herói pelo nome e peça que escolham "
              "a frente de cada um."),
)

_CRIA_BRASA = {"nome": "Cria de brasa", "vida": 18, "ca": 15, "ataque": 6, "dado": 8, "danoMod": 3, "tipoDano": "fogo",
               "chamada": "uma cria de brasa", "anuncio": "A serra treme: uma cria de brasa se solta da parede {onde}."}
_MORCEGO_CINZA = {"nome": "Morcego de cinza", "vida": 20, "ca": 15, "ataque": 6, "dado": 8, "danoMod": 3,
                  "tipoDano": "perfurante"}

SERPE = CampanhaGrupo(
    id="grupo-serpe-debaixo-da-prata",
    arco_origem=("L02", "L15"),
    title="A Serpe Debaixo da Prata",
    place="Cinzário",
    objective="A mina de Vila Candeia cavou fundo demais e acordou o que dormia sob a prata. Descubram quem mandou cavar e segurem a garganta enquanto a vila atravessa.",
    span="2 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=13,
    rank_minimo="A",
    minimo=2,
    recompensa_item="segundo_livro_de_benedita",
    resumo_atos=("O veio que respira", "O passo das três fogueiras"),
    atos=(
        AtoGrupo(SERPE_1, frentes=(("galeria", "Galeria Alta"), ("elevador", "Poço do Elevador"),
                                   ("livros", "Sala dos Livros"), ("veio", "Veio Cantante")),
                 final_frente="veio",
                 inimigos_frente=tuple({**_MORCEGO_CINZA, "frente": f, "id": f"morcego_cinza_{f}"}
                                       for f in ("galeria", "elevador"))),
        AtoGrupo(SERPE_2, frentes=(("boca", "Boca da Mina"), ("ponte", "Ponte de Corda"),
                                   ("garganta", "Garganta do Carvoeiro"), ("ninho", "Ninho da Serpe")),
                 final_frente="ninho", final_invocador=True, invocado=_CRIA_BRASA,
                 inimigos_frente=tuple({**_MORCEGO_CINZA, "frente": f, "id": f"morcego_cinza_{f}"}
                                       for f in ("boca", "garganta"))),
    ),
)

_PREMISSA_VIVEIRO = (
    "No Vale do Anil, na Aquarela, o mestre-pintor Florêncio Ocre guarda num viveiro de vidro as criaturas que pintou "
    "vivas: pássaros de aquarela, lagartos de tinta e um pavão que come luz. Há uma semana o viveiro amanheceu aberto, "
    "os lampiões do vale se apagaram e a tarde de outono não passa: as folhas ficam no ar sem cair. Segredo até as "
    "pistas: a aprendiz Ceci Anil abriu o viveiro a pedido de um visitante de casaca vermelha, o Conde Vermelhão do "
    "Cinzário, que prometeu ensinar a ela a cor que não desbota; o conde usa as cores das criaturas para pintar o "
    "vale num outono parado, o mesmo em que perdeu a esposa."
)

VIVEIRO_1 = MissionScript(
    id="grupo-viveiro-1",
    kind="missao",
    title="O Viveiro que Apagou o Vale · Noite I: As gaiolas abertas",
    place="Vila do Vale do Anil, na Aquarela",
    objective="Recolher as criaturas pintadas que fugiram, descobrir quem abriu o viveiro e escolher o que fazer pelas criaturas.",
    beats=(
        _PREMISSA_VIVEIRO + " O grupo chega ao vale no fim da tarde que não termina, com folhas paradas no ar e lampiões apagados.",
        "As frentes acontecem ao mesmo tempo: o Viveiro de Vidro, a Rua das Tintas, o Moinho de Pigmento e o Ateliê do Mestre, onde o pavão se escondeu.",
        "As criaturas pintadas não são más: assustam, mordem e fogem. Quem as recolhe sem machucar ganha a ajuda do mestre-pintor.",
        "A aprendiz de mãos manchadas de anil sabe quem abriu o viveiro e tem vergonha de contar (NPC com segredo).",
        "No Ateliê do Mestre, o Pavão de Tinta Escura, um pavão do tamanho de uma carroça que engoliu a luz dos lampiões, abre a cauda e deixa a sala no escuro. Pode ser enfrentado, atraído de volta para a gaiola com um lampião aceso ou acalmado pintando nele a cor que falta.",
        "O desfecho é uma decisão de grupo sobre o destino das criaturas: prendê-las de volta no viveiro, soltá-las no vale para sempre, levá-las para a Guilda cuidar ou deixar a aprendiz decidir.",
    ),
    span="cerca de 8 a 10 rodadas",
    recommended_level=4,
    final_enemy=("pavao_tinta_escura", "Pavão de Tinta Escura", 26, 13),
    final_enemy_stats=(("ataque", 4), ("dado", 6), ("qtdDados", 1), ("danoMod", 2), ("tipoDano", "cortante")),
    markers=(
        ("aprendizDescoberta", "Quem abriu o viveiro descoberto", "narrativo"),
        ("pavaoSuperado", "Pavão de Tinta Escura superado", "inimigo"),
        ("destinoDasCriaturas", "Destino das criaturas pintadas decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "aprendiz",
            "perfil": "civil",
            "nomePublico": "a aprendiz de mãos manchadas de anil",
            "referencia": "aprendiz",
            "nomeReal": "Ceci Anil, que abriu o viveiro",
            "identidade": "aprendiz do mestre-pintor; abriu o viveiro de noite porque um visitante de casaca vermelha prometeu ensinar a ela a cor que não desbota",
            "segredo": "o visitante levou um pote com a cor de cada criatura que fugiu e foi para o solar no alto do vale",
            "termos": ["casaca vermelha", "cor que nao desbota", "viveiro aberto"],
            "locais": ["viveiro", "tintas", "moinho", "atelie"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "aprendizDescoberta",
            "pistas": [
                {"id": "trinco", "metodo": "investigar", "cd": 12, "peso": 2,
                 "texto": "O trinco do viveiro foi aberto por dentro, com a chave pequena que fica pendurada no ateliê, e tem anil na alça."},
                {"id": "maos", "metodo": "observar", "cd": 11, "peso": 1,
                 "texto": "A aprendiz esconde as mãos nos bolsos; o anil nelas é igual ao do trinco, e ela não olha para o viveiro."},
                {"id": "promessa", "metodo": "conversar", "cd": 12, "peso": 1,
                 "texto": "Perguntada sobre a noite em que o viveiro abriu, a aprendiz pergunta se existe mesmo uma cor que não desbota."},
                {"id": "pegadas", "metodo": "arredores", "cd": 11, "peso": 1,
                 "texto": "Na lama do caminho, pegadas de botas finas sobem para o solar, e em cada uma há uma gota de tinta de uma cor diferente."},
            ],
        },
    ),
    abertura=("Abra a primeira noite na vila do Vale do Anil, com as folhas paradas no ar, os lampiões apagados e um "
              "pássaro de aquarela pousado no ombro de um dos heróis. Apresente cada herói pelo nome e peça que "
              "escolham a frente de cada um."),
)

VIVEIRO_2 = MissionScript(
    id="grupo-viveiro-2",
    kind="missao",
    title="O Viveiro que Apagou o Vale · Noite II: O outono que não cai",
    place="Solar do alto do Vale do Anil",
    objective="Subir até o solar pelo bosque parado, enfrentar o Conde Vermelhão e escolher com quem fica o quadro do outono.",
    beats=(
        _PREMISSA_VIVEIRO + " Segunda noite: as cores das criaturas estão no solar do alto do vale, num quadro enorme do outono que o conde não termina nunca.",
        "As frentes acontecem ao mesmo tempo: o Bosque Parado, a Ponte das Folhas, a Estrada do Solar e o Salão do Quadro.",
        "A cada rodada o Conde Vermelhão pinta uma folha no quadro e uma folha andante se solta do bosque para barrar o caminho. Quem segura a Ponte das Folhas mantém aberta a subida para o solar.",
        "O conde não quer machucar ninguém, quer que a tarde em que a esposa dele ainda estava viva não termine. Pode ser enfrentado, convencido a pintar a primavera seguinte ou deixado sem o pincel de cor que não desbota.",
        "O desfecho é uma decisão de grupo sobre o destino do quadro do outono: rasgá-lo e deixar o inverno chegar, levá-lo para o ateliê do mestre-pintor, deixá-lo com o conde num quarto fechado ou pendurá-lo na praça da vila.",
    ),
    span="cerca de 8 a 10 rodadas",
    recommended_level=5,
    final_enemy=("conde_vermelhao", "Conde Vermelhão", 24, 14),
    final_enemy_stats=(("ataque", 4), ("dado", 6), ("qtdDados", 2), ("danoMod", 2), ("tipoDano", "psiquico")),
    markers=(
        ("solarAlcancado", "O solar do alto do vale alcançado", "narrativo"),
        ("condeSuperado", "Conde Vermelhão superado", "inimigo"),
        ("destinoDoQuadro", "Destino do quadro do outono decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    abertura=("Abra a segunda noite na trilha do bosque parado, com folhas vermelhas presas no ar como num quadro e as "
              "janelas do solar acesas lá no alto. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

_FOLHA_ANDANTE = {"nome": "Folha andante", "vida": 7, "ca": 12, "ataque": 3, "dado": 6, "danoMod": 1,
                  "tipoDano": "cortante", "chamada": "uma folha andante",
                  "anuncio": "O conde pinta mais uma folha: uma folha andante se solta do bosque {onde}."}
_LAGARTO_TINTA = {"nome": "Lagarto de tinta", "vida": 9, "ca": 12, "ataque": 3, "dado": 6, "danoMod": 1,
                  "tipoDano": "perfurante"}

VIVEIRO = CampanhaGrupo(
    id="grupo-viveiro-apagou-vale",
    arco_origem=("L16", "L18"),
    title="O Viveiro que Apagou o Vale",
    place="Aquarela",
    objective="As criaturas pintadas fugiram do viveiro, os lampiões apagaram e o outono não passa. Recolham os bichos sem machucar e subam até quem parou a estação.",
    span="2 noites (uma sessão cada), 8 a 10 rodadas por noite",
    recommended_level=4,
    rank_minimo="D",
    minimo=2,
    recompensa_item="lume_do_viveiro",
    resumo_atos=("As gaiolas abertas", "O outono que não cai"),
    atos=(
        AtoGrupo(VIVEIRO_1, frentes=(("viveiro", "Viveiro de Vidro"), ("tintas", "Rua das Tintas"),
                                     ("moinho", "Moinho de Pigmento"), ("atelie", "Ateliê do Mestre")),
                 final_frente="atelie",
                 inimigos_frente=tuple({**_LAGARTO_TINTA, "frente": f, "id": f"lagarto_tinta_{f}"}
                                       for f in ("tintas", "moinho"))),
        AtoGrupo(VIVEIRO_2, frentes=(("bosque", "Bosque Parado"), ("ponte", "Ponte das Folhas"),
                                     ("estrada", "Estrada do Solar"), ("salao", "Salão do Quadro")),
                 final_frente="salao", final_invocador=True, invocado=_FOLHA_ANDANTE,
                 inimigos_frente=tuple({**_LAGARTO_TINTA, "frente": f, "id": f"lagarto_tinta_{f}"}
                                       for f in ("bosque", "estrada"))),
    ),
)

_PREMISSA_LENTES = (
    "Arco-Torto é a cidade de vidro que vive na borda do Rasgo. Lá se guarda a última das Seis Lentes do Rasgo; as "
    "outras cinco foram tiradas, uma por uma, de cinco mundos pelo Lapidador Clemente Lúzio, que quer montá-las no "
    "Astrolábio Partido e abrir ou fechar o Rasgo como quem gira uma chave. Para resistir, o Conselho dos Lapidários "
    "prepara a Redoma, um escudo que só se acende se cada morador der uma lembrança à Forja da Lembrança. Segredo até "
    "as pistas: a conselheira Isaura Vidrilho já trocou cartas com o Lapidador e prometeu entregar a sexta lente se "
    "ele poupar a cidade, porque não confia que a Redoma aguente."
)

LENTES_1 = MissionScript(
    id="grupo-lentes-1",
    kind="missao",
    title="As Seis Lentes do Rasgo · Noite I: A cidade que paga com lembranças",
    place="Arco-Torto, na borda do Rasgo",
    objective="Segurar Arco-Torto enquanto a Redoma se acende, descobrir quem negociou a sexta lente e decidir que lembrança a cidade paga.",
    beats=(
        _PREMISSA_LENTES + " O grupo chega quando a frota de vidro do Lapidador já aparece no céu vermelho do Rasgo.",
        "As frentes acontecem ao mesmo tempo: a Muralha de Vidro, a Praça do Ritual, a Forja da Lembrança e o Mirante das Lentes, onde a sexta lente está guardada.",
        "Toda magia lançada dentro da Redoma custa uma lembrança pequena de quem a lança: o nome de uma rua, o gosto de um doce. A cena diz qual.",
        "A conselheira de luvas de vidro sabe mais do que diz sobre o Lapidador e evita o Mirante (NPC com segredo).",
        "No Mirante das Lentes, o Arauto de Vidro, um gigante oco e transparente com cinco lentes acesas no peito, vem buscar a sexta. Pode ser enfrentado, enganado com uma lente falsa ou parado quebrando a lente que o guia.",
        "A noite termina em derrota, qualquer que seja o desfecho: ao amanhecer, o Lapidador leva a sexta lente pelo Rasgo. O desfecho é uma decisão de grupo sobre a lembrança que a cidade paga para a Redoma: a lembrança mais feliz de cada um, o nome da cidade, a lembrança do próprio Lapidador que os velhos guardam ou nenhuma, deixando a Redoma apagada.",
    ),
    span="cerca de 12 a 14 rodadas",
    recommended_level=17,
    final_enemy=("arauto_vidro", "Arauto de Vidro", 118, 20),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "cortante"),
                       ("resistencias", ("perfurante",))),
    markers=(
        ("conselheiraDescoberta", "Quem negociou a sexta lente descoberto", "narrativo"),
        ("arautoSuperado", "Arauto de Vidro superado", "inimigo"),
        ("lembrancaPaga", "A lembrança que a cidade paga decidida", "final"),
    ),
    # Cartão 410: as saídas do próprio roteiro, que o passo da decisão não lista no formato que o desfecho lê.
    marcos_extras=(("lembrancaPaga", {"opcoes": (
        "Pagar com a lembrança mais feliz de cada um",
        "Pagar com o nome da cidade",
        "Pagar com a lembrança do Lapidador que os velhos guardam",
        "Não pagar nenhuma e deixar a Redoma apagada",
    )}),),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "conselheira",
            "perfil": "civil",
            "nomePublico": "a conselheira de luvas de vidro",
            "referencia": "conselheira",
            "nomeReal": "Isaura Vidrilho, que negociou a sexta lente",
            "identidade": "conselheira dos Lapidários de Arco-Torto; trocou cartas com o Lapidador e prometeu a sexta lente em troca da cidade, porque não acredita que a Redoma aguente",
            "segredo": "o Lapidador nasceu num mundo que o Rasgo engoliu e não lembra mais o nome dele",
            "termos": ["cartas do lapidador", "sexta lente", "troca pela cidade"],
            "locais": ["muralha", "ritual", "forja", "mirante"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "conselheiraDescoberta",
            "pistas": [
                {"id": "cartas", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "Na Forja da Lembrança, cinzas de cartas queimadas com o selo de cinco lentes ainda legível num canto."},
                {"id": "luvas", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "A conselheira não entrega a própria lembrança à Forja; ela finge e guarda a mão fechada dentro da luva."},
                {"id": "mirante", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "Perguntada sobre o Mirante, a conselheira diz que a sexta lente 'já não é nossa para defender'."},
                {"id": "guardas", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "Os guardas do Mirante foram mandados para a Muralha por uma ordem assinada só por ela, uma hora antes do ataque."},
            ],
        },
    ),
    abertura=("Abra a primeira noite em Arco-Torto, com o céu do Rasgo vermelho, os moradores na fila da Forja da "
              "Lembrança e a frota de vidro do Lapidador cortando as nuvens. Apresente cada herói pelo nome e peça "
              "que escolham a frente de cada um."),
)

LENTES_2 = MissionScript(
    id="grupo-lentes-2",
    kind="missao",
    title="As Seis Lentes do Rasgo · Noite II: O astrolábio completo",
    place="Observatório Partido, dentro do Rasgo",
    objective="Atravessar o Rasgo até o Observatório Partido, enfrentar o Lapidador antes que ele gire o astrolábio e escolher em que mãos ficam as seis lentes.",
    beats=(
        _PREMISSA_LENTES + " Segunda noite: com as seis lentes no Astrolábio Partido, o Lapidador pode abrir o Rasgo sobre qualquer mundo. O grupo entra no Rasgo pelo buraco que a frota deixou.",
        "As frentes acontecem ao mesmo tempo: a Ponte Partida, a Escadaria de Vidro, a Sala das Lembranças, onde estão as lembranças que a cidade pagou, e o Coração do Astrolábio.",
        "A cada rodada o Lapidador gira uma lente e um reflexo dele sai do vidro para lutar. Quem segura a Escadaria de Vidro impede que os reflexos desçam até a Sala das Lembranças.",
        "O Lapidador esqueceu o mundo de onde veio; uma das lembranças guardadas na Sala é dele. Pode ser enfrentado, lembrado do próprio mundo com essa lembrança, ou desarmado tirando uma lente do astrolábio.",
        "O desfecho é uma decisão de grupo sobre o destino das seis lentes: espalhá-las de novo por seis mundos, quebrá-las e fechar o astrolábio para sempre, guardá-las na Guilda ou usá-las uma vez para devolver a Arco-Torto as lembranças pagas.",
    ),
    span="cerca de 12 a 14 rodadas",
    recommended_level=18,
    final_enemy=("lapidador", "Lapidador Clemente Lúzio", 112, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 12), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "energia"),
                       ("resistencias", ("energia",))),
    markers=(
        ("coracaoAlcancado", "O Coração do Astrolábio alcançado", "narrativo"),
        ("lapidadorSuperado", "Lapidador Clemente Lúzio superado", "inimigo"),
        ("destinoDasLentes", "Destino das seis lentes decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    abertura=("Abra a segunda noite dentro do Rasgo, com pedaços de mundos flutuando em volta, a Ponte Partida sob os "
              "pés dos heróis e o Observatório Partido girando devagar lá na frente. Apresente cada herói pelo nome e "
              "peça que escolham a frente de cada um."),
)

_REFLEXO = {"nome": "Reflexo do Lapidador", "vida": 30, "ca": 18, "ataque": 10, "dado": 10, "danoMod": 5,
            "tipoDano": "energia", "chamada": "um reflexo do Lapidador",
            "anuncio": "O Lapidador gira uma lente: um reflexo do Lapidador sai do vidro {onde}."}
_SOLDADO_VIDRO = {"nome": "Soldado de vidro", "vida": 40, "ca": 18, "ataque": 10, "dado": 10, "danoMod": 5,
                  "tipoDano": "cortante"}

LENTES = CampanhaGrupo(
    id="grupo-seis-lentes-rasgo",
    arco_origem=("A14", "L13"),
    title="As Seis Lentes do Rasgo",
    place="Rasgo",
    objective="O Lapidador já tem cinco das seis lentes do Rasgo e vem buscar a última em Arco-Torto. Segurem a cidade que paga com lembranças e alcancem-no antes que ele gire o astrolábio.",
    span="2 noites (uma sessão cada), 12 a 14 rodadas por noite",
    recommended_level=17,
    rank_minimo="S",
    minimo=2,
    recompensa_item="sexta_lente_rachada",
    resumo_atos=("A cidade que paga com lembranças", "O astrolábio completo"),
    atos=(
        AtoGrupo(LENTES_1, frentes=(("muralha", "Muralha de Vidro"), ("ritual", "Praça do Ritual"),
                                    ("forja", "Forja da Lembrança"), ("mirante", "Mirante das Lentes")),
                 final_frente="mirante",
                 inimigos_frente=tuple({**_SOLDADO_VIDRO, "frente": f, "id": f"soldado_vidro_{f}"}
                                       for f in ("muralha", "ritual"))),
        AtoGrupo(LENTES_2, frentes=(("ponte", "Ponte Partida"), ("escadaria", "Escadaria de Vidro"),
                                    ("sala", "Sala das Lembranças"), ("coracao", "Coração do Astrolábio")),
                 final_frente="coracao", final_invocador=True, invocado=_REFLEXO,
                 inimigos_frente=tuple({**_SOLDADO_VIDRO, "frente": f, "id": f"soldado_vidro_{f}"}
                                       for f in ("ponte", "sala"))),
    ),
)

GRUPO_C10: tuple[CampanhaGrupo, ...] = (SONO, FEIRA, SERPE, VIVEIRO, LENTES)
