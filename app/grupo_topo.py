"""Plano de melhoria de 15/12, item 1: as 6 campanhas em grupo que faltavam no topo (1 no rank B, 3 no A e 2 no S).

Cinco são as peças planejadas no docs/referencias/mapeamento.json (com os nomes, os personagens e os itens do universo
de cada uma) e a sexta sai de duas obras triadas como "rende arco". O formato e os números seguem as campanhas que já
existiam nos mesmos ranks (A Caçada do Cervo de Vidro no B, O Cerco do Bastião Cinzento e A Serpe Debaixo da Prata no
A, As Seis Lentes do Rasgo e A Escadaria das Doze Horas no S).

Fontes (só esqueleto e tropos; o nome das obras fica só neste comentário):
- A Torre das Cartas Vivas (B, 9, Metrônomo; A02 + A28): o mundo-jogo em que tudo é carta e só sai quem junta o
  baralho, com caçadores de jogadores; e os presos num mundo de andares em que só o último abre a saída.
  Teste do disfarce: não há ilha, console, espada de dois gumes nem menino de vara de pescar. A torre é do Metrônomo,
  e a carta que falta é a própria anfitriã.
- A Semente que Cobra (A, 12, Avesso; J06 + A32): o parasita que dá poder e ameaça transformar quem o carrega; e os
  pactos que cobram partes de quem os faz, com uma agência de caçadores e uma chefe que manipula tudo.
  Teste do disfarce: não há nave, girino, cérebro, motosserra nem demônio. É uma semente do Avesso, a cobrança é de
  memória e de corpo, e a chefe é uma planta.
- Os Salões do Avesso de Alguém (A, 14, Avesso; J10 + L12): entrar no mundo interior de alguém e vencer a sombra dele,
  com prazo; e a tripulação amaldiçoada que só se desfaz devolvendo cada moeda roubada.
  Teste do disfarce: não há escola, celular, máscara de persona, navio, pirata nem ouro asteca. O avesso é de um
  mercador de Véspera, e as moedas são medalhas de uma tropa que ele abandonou.
- As Horas Vazias do Areal (A, 15, Areal das Horas; A05 + a obra Dororo): a travessia até a fortaleza no deserto sob
  a lua, com guardiões numerados, duelos separados e uma resgatada que hesita; e as partes de alguém guardadas por
  quem as tomou, recuperadas uma a uma.
  Teste do disfarce: não há espada de alma, lua eterna, buraco no peito nem demônios com partes do corpo. Os
  guardiões têm ampulhetas no peito, e o que guardam são as lembranças de Amália.
- A Rachadura na Bigorna de Mundos (S, 18, o Rasgo; J05 + L10): recrutar especialistas, ganhar a lealdade de cada um
  e escolher quem faz o quê na missão sem volta; e o plano para destruir uma arma colossal por uma falha de projeto.
  Teste do disfarce: não há nave, estação espacial, raio, cavaleiro de capa preta nem colecionador alienígena. A
  arma é uma bigorna que prega mundos, e a falha foi deixada de propósito pelo engenheiro.
- A Fiandeira Atrás das Linhas (S, 19, Urdume): a humanidade guardada como gado numa cidade subterrânea pelos que
  vivem do sangue dela; e o esquadrão mandado atrás das linhas para trazer um único soldado cujos irmãos já morreram.
  Teste do disfarce: não há vampiro, sangue, praia de desembarque, guerra mundial nem soldado com nome de família
  famosa. Os carcereiros são os Desfiados, o que eles tiram dos presos é fio, e quem o esquadrão busca é a última
  fiandeira do Urdume, que não quer ser resgatada.
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.missions import MissionScript

# --------------------------------------------------------------------------- A Torre das Cartas Vivas (B)

_PREMISSA_TORRE = (
    "No Metrônomo, a Torre do Baralho prende quem atravessa a porta: lá dentro tudo vira carta, as ruas, as armas e a "
    "comida, e a saída só abre no último andar para quem juntar o baralho inteiro. Madame Valete Corda recebe os "
    "recém-chegados como anfitriã, a Velha Ludovina Naipe treina quem quer subir e Joca Trunfo caça jogadores para "
    "roubar as cartas deles. Segredo até as pistas: Madame Valete é a Dama do Último Andar, a carta que falta no "
    "baralho de todo mundo. O arquiteto Cristóvão Andar desenhou a dama com o rosto dela, e ela mantém o jogo de pé "
    "porque, sem presos, a torre a apaga."
)

TORRE_1 = MissionScript(
    id="grupo-torre-cartas-1",
    kind="missao",
    title="A Torre das Cartas Vivas · Noite I: Os andares de baixo",
    place="Torre do Baralho, no Metrônomo",
    objective="Aprender as regras da torre, descobrir quem mantém o jogo de pé e escolher o que fazer com as cartas que Joca Trunfo roubou.",
    beats=(
        _PREMISSA_TORRE + " O grupo atravessa a porta da torre e vira um maço de cartas na mão de cada um.",
        "As frentes acontecem ao mesmo tempo: o Salão dos Naipes, o Treino da Velha Ludovina, o Mercado de Cartas e a Escada do Trunfo.",
        "No Salão dos Naipes, soldados de papel duro marcham em fila e cobram uma carta de quem passa. A Velha Ludovina ensina a respirar fundo antes de jogar, e quem treina com ela ganha tempo na prova seguinte.",
        "A anfitriã de vestido de naipes sabe mais sobre a carta que falta do que conta (NPC com segredo).",
        "Na Escada do Trunfo, Joca Trunfo, o caçador de jogadores, espera com uma besta carregada de ases e o maço roubado de vinte presos. Pode ser enfrentado, vencido numa partida pelas regras da torre ou convencido a trocar de lado se souber o que a anfitriã esconde.",
        "O desfecho é uma decisão de grupo sobre o destino das cartas que Joca roubou: devolver cada carta ao preso dono dela, guardar o maço para subir mais depressa ou rasgar as cartas e descobrir o que a torre faz quando uma carta some.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=9,
    final_enemy=("joca_trunfo", "Joca Trunfo, o Caçador de Jogadores", 56, 16),
    final_enemy_stats=(("ataque", 8), ("dado", 8), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "perfurante")),
    markers=(
        ("anfitriaDescoberta", "Quem mantém o jogo da torre de pé descoberto", "narrativo"),
        ("jocaSuperado", "Joca Trunfo superado", "inimigo"),
        ("destinoDasCartasRoubadas", "Destino das cartas roubadas decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "valete",
            "perfil": "civil",
            "nomePublico": "a anfitriã de vestido de naipes",
            "referencia": "anfitriã",
            "nomeReal": "Madame Valete Corda, a Dama do Último Andar",
            "identidade": "anfitriã da Torre do Baralho; é a carta que falta no baralho de todo mundo e mantém o jogo de pé porque, sem presos, a torre a apaga",
            "segredo": "o arquiteto Cristóvão Andar desenhou a dama com o rosto dela por amor, e ela ainda guarda o primeiro esboço",
            "termos": ["carta que falta", "dama do ultimo andar", "sem presos"],
            "locais": ["salao", "treino", "mercado", "escada"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "anfitriaDescoberta",
            "pistas": [
                {"id": "baralho", "metodo": "investigar", "cd": 16, "peso": 2,
                 "texto": "Em todo baralho completo que os presos montam falta a mesma carta, uma dama, e nenhum mercador da torre sabe desenhá-la."},
                {"id": "rosto", "metodo": "observar", "cd": 15, "peso": 1,
                 "texto": "No broche da anfitriã há uma dama de cartas pintada à mão, com o mesmo rosto dela, só que mais jovem."},
                {"id": "saida", "metodo": "conversar", "cd": 16, "peso": 1,
                 "texto": "Perguntada sobre a saída, a anfitriã diz 'ninguém precisa sair de onde é feliz' e muda de assunto para o banquete."},
                {"id": "esboco", "metodo": "arredores", "cd": 15, "peso": 1,
                 "texto": "No Mercado de Cartas, um esboço amassado assinado por Cristóvão Andar mostra uma dama com a legenda 'a última, a minha'."},
            ],
        },
    ),
    abertura=("Abra a primeira noite na porta da Torre do Baralho, com o grupo virando cartas na mão de cada um, a "
              "anfitriã sorrindo no alto da escada e os soldados de naipe marchando em fila. Apresente cada herói pelo "
              "nome e peça que escolham a frente de cada um."),
)

TORRE_2 = MissionScript(
    id="grupo-torre-cartas-2",
    kind="missao",
    title="A Torre das Cartas Vivas · Noite II: O último andar",
    place="Último Andar da Torre do Baralho, no Metrônomo",
    objective="Subir até o último andar com os presos, vencer a Dama do Último Andar e escolher o futuro da Torre do Baralho.",
    beats=(
        _PREMISSA_TORRE + " Segunda noite: o grupo sobe com os presos que confiam nele, e a torre inteira começa a se embaralhar.",
        "As frentes acontecem ao mesmo tempo: o Andar dos Espelhos, a Ponte de Cartas, a Sala dos Presos e o Último Andar.",
        "Cada andar cobra uma carta para deixar passar. Quem segura a Ponte de Cartas impede que ela desmonte com os presos em cima, e quem fica na Sala dos Presos acorda os que já viraram parte do jogo.",
        "No Último Andar, a Dama do Último Andar sai do próprio baralho com o rosto de Madame Valete e chama ases voadores a cada rodada. Pode ser enfrentada, completada se alguém der a ela o esboço de Cristóvão, ou trocada pela carta em branco que ninguém usou.",
        "O desfecho é uma decisão de grupo sobre o destino da Torre do Baralho: juntar o baralho e abrir a saída para todos, deixar a torre de pé com a Dama livre para ir embora, fechar a porta da torre para ninguém mais entrar ou entregar a torre à Guilda.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=10,
    final_enemy=("dama_ultimo_andar", "A Dama do Último Andar", 52, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("ultimoAndarAlcancado", "O Último Andar alcançado", "narrativo"),
        ("damaSuperada", "A Dama do Último Andar superada", "inimigo"),
        ("destinoDaTorre", "Destino da Torre do Baralho decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=("Abra a segunda noite na base da escada final, com os presos atrás do grupo, os espelhos do andar "
              "refletindo cartas em vez de rostos e a torre rangendo como um baralho sendo embaralhado. Apresente cada "
              "herói pelo nome e peça que escolham a frente de cada um."),
)

_SOLDADO_NAIPE = {"nome": "Soldado de Naipe", "vida": 18, "ca": 14, "ataque": 6, "dado": 6, "danoMod": 3,
                  "tipoDano": "cortante"}
_AS_VOADOR = {"nome": "Ás voador", "vida": 16, "ca": 15, "ataque": 6, "dado": 6, "danoMod": 3, "tipoDano": "cortante",
              "chamada": "um ás voador", "anuncio": "A Dama ergue a mão: um ás voador corta o ar {onde}."}

TORRE = CampanhaGrupo(
    id="grupo-torre-das-cartas-vivas",
    arco_origem=("A02", "A28"),
    title="A Torre das Cartas Vivas",
    place="a Torre do Baralho, no Metrônomo",
    objective="Na Torre do Baralho tudo vira carta, e só sai quem junta o baralho inteiro no último andar. Cooperem com os outros presos, cuidado com quem caça jogadores e descubram qual carta falta.",
    span="2 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=9,
    rank_minimo="B",
    minimo=2,
    recompensa_item="carta_em_branco",
    resumo_atos=("Os andares de baixo", "O último andar"),
    atos=(
        AtoGrupo(TORRE_1, frentes=(("salao", "Salão dos Naipes"), ("treino", "Treino da Velha Ludovina"),
                                   ("mercado", "Mercado de Cartas"), ("escada", "Escada do Trunfo")),
                 final_frente="escada",
                 inimigos_frente=tuple({**_SOLDADO_NAIPE, "frente": f, "id": f"soldado_naipe_{f}"}
                                       for f in ("salao", "mercado"))),
        AtoGrupo(TORRE_2, frentes=(("espelhos", "Andar dos Espelhos"), ("ponte", "Ponte de Cartas"),
                                   ("presos", "Sala dos Presos"), ("ultimo", "Último Andar")),
                 final_frente="ultimo", final_invocador=True, invocado=_AS_VOADOR,
                 inimigos_frente=tuple({**_SOLDADO_NAIPE, "frente": f, "id": f"soldado_naipe_{f}"}
                                       for f in ("espelhos", "ponte"))),
    ),
)

# --------------------------------------------------------------------------- A Semente que Cobra (A)

_PREMISSA_SEMENTE = (
    "No Avesso, sementes do tamanho de uma unha caem de uma planta que ninguém viu e se prendem no peito de quem passa. "
    "Cada uma dá uma técnica nova, e cada uso cobra uma coisa: um dia de lembrança, um dedo que fica dormente, o gosto "
    "da comida. O grupo carrega uma semente cada um desde a última travessia. A Agência do Selo, da Agente Odete "
    "Selo, caça portadores com cães de raiz, a Doutora Cândida Enxerto promete tirar as sementes na clínica dela, e "
    "Ezequiel Rama, o portador mais antigo, está quase tomado. Segredo até as pistas: a Doutora Cândida trabalha para "
    "a Matriarca Raiz-Funda, a planta de onde as sementes caem. Ela entrega à Matriarca a lembrança que cada uso "
    "cobra, e a Agência do Selo é paga para empurrar os portadores para a clínica."
)

SEMENTE_1 = MissionScript(
    id="grupo-semente-1",
    kind="missao",
    title="A Semente que Cobra · Noite I: A clínica do enxerto",
    place="Clínica do Enxerto, no Avesso",
    objective="Fugir dos cães da Agência, descobrir para onde vai o que as sementes cobram e resolver o que será de Ezequiel Rama.",
    beats=(
        _PREMISSA_SEMENTE + " O grupo chega à clínica de madrugada, com os cães de raiz farejando na viela e a semente de cada um pulsando no peito.",
        "As frentes acontecem ao mesmo tempo: a Clínica da Doutora Cândida, a Viela dos Cães, o Escritório da Agência e o Jardim dos Brotados, onde portadores antigos criaram raiz.",
        "Cada vez que um herói usa a técnica da semente, a semente cobra: o narrador diz o que ele esquece ou o que deixa de sentir até o fim da noite. Dividir os usos entre o grupo divide o custo.",
        "A doutora de luvas verdes sabe para onde vai o que as sementes cobram (NPC com segredo).",
        "No Jardim dos Brotados, Ezequiel Rama, o portador mais antigo, já é mais raiz que gente e ataca quem chega perto da clínica. Pode ser enfrentado, acalmado se alguém dividir com ele o custo de um uso, ou contido pela Agente Odete se o grupo aceitar trabalhar para ela.",
        "O desfecho é uma decisão de grupo sobre o destino de Ezequiel Rama: levá-lo junto e dividir o peso da semente dele, entregá-lo à Agência do Selo, deixá-lo virar raiz em paz no jardim ou cortar a semente dele à força.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=12,
    final_enemy=("ezequiel_quase_tomado", "Ezequiel Rama, o Quase Tomado", 72, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "necrotico"),
                       ("resistencias", ("contundente",))),
    markers=(
        ("doutoraDescoberta", "Para onde vai o que as sementes cobram descoberto", "narrativo"),
        ("ezequielSuperado", "Ezequiel Rama superado", "inimigo"),
        ("destinoDeEzequiel", "Destino de Ezequiel Rama decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "candida",
            "perfil": "civil",
            "nomePublico": "a doutora de luvas verdes",
            "referencia": "doutora",
            "nomeReal": "Doutora Cândida Enxerto, que trabalha para a Matriarca Raiz-Funda",
            "identidade": "dona da Clínica do Enxerto; promete tirar as sementes, mas entrega à Matriarca Raiz-Funda a lembrança que cada uso cobra, e a Agência do Selo é paga para empurrar os portadores para ela",
            "segredo": "a primeira semente caiu no peito da filha de Cândida, e a Matriarca devolve à filha um dia de vida por portador entregue",
            "termos": ["matriarca raiz funda", "lembranca cobrada", "agencia paga"],
            "locais": ["clinica", "viela", "escritorio", "jardim"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "doutoraDescoberta",
            "pistas": [
                {"id": "frascos", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "No armário da clínica há frascos de seiva com nomes de portadores, e cada frasco brilha com uma lembrança que não é da doutora."},
                {"id": "luvas", "metodo": "observar", "cd": 16, "peso": 1,
                 "texto": "Por baixo das luvas verdes da doutora, as mãos têm raízes finas no lugar das veias, como as dos brotados do jardim."},
                {"id": "agencia", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "Perguntada sobre a Agência do Selo, a doutora diz 'eles mandam os doentes, eu cuido' e depois 'quer dizer, mandavam'."},
                {"id": "recibo", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "No Escritório da Agência, um recibo assinado pela clínica paga 'por portador entregue', com uma folha verde no lugar do selo."},
            ],
        },
    ),
    abertura=("Abra a primeira noite na porta da Clínica do Enxerto, de madrugada, com a semente de cada herói pulsando "
              "no peito, os cães de raiz uivando na viela e a doutora abrindo a porta com um sorriso cansado. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

SEMENTE_2 = MissionScript(
    id="grupo-semente-2",
    kind="missao",
    title="A Semente que Cobra · Noite II: A raiz funda",
    place="Raiz Funda, debaixo do Avesso",
    objective="Descer pela raiz até a Matriarca, vencê-la antes que ela cobre todas as sementes de uma vez e dizer a última palavra sobre as sementes.",
    beats=(
        _PREMISSA_SEMENTE + " Segunda noite: a Matriarca sentiu que o grupo sabe, e todas as sementes começam a cobrar mais.",
        "As frentes acontecem ao mesmo tempo: o Túnel de Raiz, o Bosque dos Brotados, a Câmara das Lembranças e o Coração da Matriarca.",
        "Na Câmara das Lembranças, as lembranças cobradas de todos os portadores pendem como frutos. Quem fica lá pode devolver algumas aos donos, inclusive aos heróis, enquanto os outros seguram o caminho.",
        "No Coração da Matriarca, a Matriarca Raiz-Funda abre as folhas e solta, a cada rodada, um enxerto errante feito do pedaço de algum portador. Pode ser enfrentada, envenenada com a própria seiva da clínica ou convencida a soltar as sementes se alguém oferecer a ela uma lembrança que valha mais.",
        "O desfecho é uma decisão de grupo sobre o destino das sementes: arrancar todas e perder as técnicas, ficar com uma semente domada cada um, entregar a raiz à Agência do Selo ou deixar a Matriarca viva, mas presa a um acordo.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=13,
    final_enemy=("matriarca_raiz_funda", "Matriarca Raiz-Funda", 80, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "necrotico"),
                       ("resistencias", ("contundente", "necrotico"))),
    markers=(
        ("coracaoDaRaizAlcancado", "O Coração da Matriarca alcançado", "narrativo"),
        ("matriarcaSuperada", "Matriarca Raiz-Funda superada", "inimigo"),
        ("destinoDasSementes", "Destino das sementes decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "parcial")),
    abertura=("Abra a segunda noite na boca do Túnel de Raiz, com o chão pulsando como um coração, as sementes do grupo "
              "doendo no peito e o cheiro de terra molhada subindo do fundo. Apresente cada herói pelo nome e peça que "
              "escolham a frente de cada um."),
)

_CAO_RAIZ = {"nome": "Cão de raiz", "vida": 20, "ca": 15, "ataque": 7, "dado": 8, "danoMod": 3, "tipoDano": "perfurante"}
_ENXERTO = {"nome": "Enxerto errante", "vida": 20, "ca": 15, "ataque": 7, "dado": 8, "danoMod": 3, "tipoDano": "necrotico",
            "chamada": "um enxerto errante",
            "anuncio": "A Matriarca abre as folhas: um enxerto errante cai do galho {onde}."}

SEMENTE = CampanhaGrupo(
    id="grupo-semente-que-cobra",
    arco_origem=("J06", "A32"),
    title="A Semente que Cobra",
    place="o Avesso",
    objective="Cada um carrega uma semente que dá técnicas e cobra algo a cada uso, e uma agência caça os portadores. Dividam o custo, descubram para onde vai o que a semente cobra e cheguem à raiz.",
    span="2 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=12,
    rank_minimo="A",
    minimo=2,
    recompensa_item="semente_domada",
    resumo_atos=("A clínica do enxerto", "A raiz funda"),
    atos=(
        AtoGrupo(SEMENTE_1, frentes=(("clinica", "Clínica da Doutora Cândida"), ("viela", "Viela dos Cães"),
                                     ("escritorio", "Escritório da Agência"), ("jardim", "Jardim dos Brotados")),
                 final_frente="jardim",
                 inimigos_frente=tuple({**_CAO_RAIZ, "frente": f, "id": f"cao_raiz_{f}"} for f in ("viela", "escritorio"))),
        AtoGrupo(SEMENTE_2, frentes=(("tunel", "Túnel de Raiz"), ("bosque", "Bosque dos Brotados"),
                                     ("camara", "Câmara das Lembranças"), ("coracao", "Coração da Matriarca")),
                 final_frente="coracao", final_invocador=True, invocado=_ENXERTO,
                 inimigos_frente=tuple({**_CAO_RAIZ, "frente": f, "id": f"cao_raiz_{f}"} for f in ("tunel", "bosque"))),
    ),
)

# --------------------------------------------------------------------------- Os Salões do Avesso de Alguém (A)

_PREMISSA_SALOES = (
    "Em Véspera, o mercador Caetano Véu dorme há sete dias e não acorda, e a cada noite a casa dele fica mais fria. "
    "Lívia Espelhada, uma guia que atravessa espelhos, abre para o grupo a porta do avesso dele: um salão por noite, "
    "cada um guardando algo que ele esconde, e se a sétima noite chegar ele não acorda mais. Lá dentro marcha a tropa "
    "da Sargenta Benvinda Brasão, soldados que não morrem enquanto as medalhas deles estiverem longe. Segredo até as "
    "pistas: Caetano comandou essa tropa, vendeu as medalhas dela e a deixou para trás numa guerra do Avesso. O Outro "
    "Caetano, que reina no último salão, é a parte dele que fez a venda. E Lívia é a filha que ele também deixou."
)

SALOES_1 = MissionScript(
    id="grupo-saloes-1",
    kind="missao",
    title="Os Salões do Avesso de Alguém · Noite I: O salão das portas",
    place="Avesso de Caetano Véu, no Avesso",
    objective="Entrar no avesso de Caetano, descobrir quem é de verdade a guia que abriu a porta e escolher com quem fica a primeira medalha.",
    beats=(
        _PREMISSA_SALOES + " O grupo atravessa o espelho do quarto de Caetano e cai num salão de portas que se abrem para lembranças dele.",
        "As frentes acontecem ao mesmo tempo: o Salão de Entrada, o Corredor dos Retratos, o Acampamento da Tropa e a Porta Trancada.",
        "No Acampamento da Tropa, a Sargenta Benvinda Brasão pede as medalhas de volta e oferece a tropa a quem as devolver. No Corredor dos Retratos, todos os retratos de Caetano têm o rosto de uma criança raspado.",
        "A guia de espelho na mão conhece o avesso de Caetano bem demais para uma estranha (NPC com segredo).",
        "Na Porta Trancada, uma Lembrança Armada, a lembrança de Caetano que aprendeu a se defender, guarda a primeira medalha. Pode ser enfrentada, desarmada se alguém disser em voz alta o que ela lembra ou distraída pela tropa de Benvinda.",
        "O desfecho é uma decisão de grupo sobre o destino da primeira medalha: devolvê-la à Sargenta Benvinda, guardá-la para obrigar a tropa a seguir o grupo ou quebrá-la para que a lembrança nunca mais volte.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=14,
    final_enemy=("lembranca_armada", "Lembrança Armada", 82, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("guiaDescoberta", "Quem é de verdade a guia do avesso descoberto", "narrativo"),
        ("lembrancaSuperada", "Lembrança Armada superada", "inimigo"),
        ("destinoDaPrimeiraMedalha", "Destino da primeira medalha decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "livia",
            "perfil": "civil",
            "nomePublico": "a guia de espelho na mão",
            "referencia": "guia",
            "nomeReal": "Lívia Espelhada, a filha que Caetano deixou",
            "identidade": "guia que atravessa espelhos; abriu o avesso de Caetano Véu porque é a filha que ele deixou junto com a tropa, e quer saber por que ele foi embora antes que ele não acorde mais",
            "segredo": "o rosto raspado dos retratos é o dela, e foi ela quem fez Caetano dormir, para obrigá-lo a encarar o que fez",
            "termos": ["filha de caetano", "rosto raspado", "fez caetano dormir"],
            "locais": ["entrada", "retratos", "acampamento", "porta"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "guiaDescoberta",
            "pistas": [
                {"id": "retratos", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "Num retrato do corredor, o rosto raspado da criança deixou à mostra um espelho pequeno, igual ao que a guia carrega."},
                {"id": "caminho", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "A guia abre as portas do avesso sem procurar a maçaneta, como quem já morou ali."},
                {"id": "pai", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "Perguntada sobre Caetano, a guia diz 'ele sempre vai embora no meio da história' e não explica de quem."},
                {"id": "sono", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "No Salão de Entrada, um copo de chá de espelho, que faz dormir, está pela metade, com a marca do batom da guia."},
            ],
        },
    ),
    abertura=("Abra a primeira noite no quarto de Caetano Véu, com ele dormindo, o espelho da parede ondulando e a "
              "guia estendendo a mão para o grupo atravessar. Apresente cada herói pelo nome e peça que escolham a "
              "frente de cada um."),
)

SALOES_2 = MissionScript(
    id="grupo-saloes-2",
    kind="missao",
    title="Os Salões do Avesso de Alguém · Noite II: O salão dos guardas",
    place="Terceiro Salão do avesso de Caetano Véu, no Avesso",
    objective="Atravessar o salão dos guardas com a tropa ou sem ela, chegar ao terceiro salão e escolher o rumo da tropa de Benvinda.",
    beats=(
        _PREMISSA_SALOES + " Segunda noite: o avesso sabe que o grupo entrou, e os guardas de salão têm o rosto das pessoas que Caetano mais teme.",
        "As frentes acontecem ao mesmo tempo: o Pátio de Treino, o Arsenal, o Salão dos Rostos e o Terceiro Salão.",
        "No Salão dos Rostos, cada guarda tem a cara de alguém que Caetano teme: um credor, a mãe, a própria Sargenta Benvinda. Quem reconhece o rosto acerta onde dói. Os soldados sem medalha lutam de qualquer lado, conforme a última medalha devolvida.",
        "No Terceiro Salão, o maior Guarda de Salão, com o rosto de Lívia ainda criança, bloqueia a escada para o salão do Outro. Pode ser enfrentado, desfeito se Lívia o encarar, ou contornado pela tropa se ela marchar com o grupo.",
        "O desfecho é uma decisão de grupo sobre o destino da tropa de Benvinda: marchar com ela até o último salão, mandá-la de volta ao acampamento para não arriscar as medalhas ou liberar os soldados que já têm a medalha de volta.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=14,
    final_enemy=("guarda_de_salao", "Guarda de Salão", 88, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 12), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("terceiroSalaoAlcancado", "O Terceiro Salão alcançado", "narrativo"),
        ("guardaDeSalaoSuperado", "Guarda de Salão superado", "inimigo"),
        ("destinoDaTropa", "Destino da tropa de Benvinda decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=("Abra a segunda noite no Pátio de Treino do avesso, com a tropa de Benvinda em forma, os guardas de "
              "salão virando o rosto devagar para o grupo e um sino de quartel marcando a quarta noite de Caetano. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

SALOES_3 = MissionScript(
    id="grupo-saloes-3",
    kind="missao",
    title="Os Salões do Avesso de Alguém · Noite III: O salão do Outro",
    place="Trono do Outro, no fundo do avesso de Caetano Véu",
    objective="Chegar ao trono do Outro Caetano com as medalhas que restam, vencê-lo e resolver o que será de Caetano Véu.",
    beats=(
        _PREMISSA_SALOES + " Terceira noite: é a sexta noite do sono de Caetano, e o salão do Outro se abre no fundo do avesso.",
        "As frentes acontecem ao mesmo tempo: a Ponte das Medalhas, o Salão do Espelho, a Tropa em Marcha e o Trono do Outro.",
        "Na Ponte das Medalhas, as últimas medalhas pendem sobre o vazio; quem as pega e devolve à tropa dá a Benvinda o fim que ela quer. No Salão do Espelho, Caetano dorme de verdade, e quem fala com ele pode convencê-lo a encarar o Outro.",
        "No Trono do Outro, o Outro Caetano, tudo o que Caetano diz que não é, chama a cada rodada um reflexo de Caetano para lutar no lugar dele. Pode ser enfrentado, desmentido se Caetano assumir em voz alta a venda das medalhas, ou cercado pela tropa inteira se todas as medalhas tiverem voltado.",
        "O desfecho é uma decisão de grupo sobre o destino de Caetano Véu: acordá-lo inteiro, com a parte que vendeu a tropa; acordá-lo sem o Outro, mais leve e sem lembrar; deixá-lo dormir para sempre, como a tropa ficou; ou deixar Lívia decidir pelo pai.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=15,
    final_enemy=("outro_caetano", "O Outro Caetano", 78, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico", "necrotico"))),
    markers=(
        ("tronoDoOutroAlcancado", "O Trono do Outro alcançado", "narrativo"),
        ("outroCaetanoSuperado", "O Outro Caetano superado", "inimigo"),
        ("destinoDeCaetano", "Destino de Caetano Véu decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "parcial")),
    abertura=("Abra a terceira noite na Ponte das Medalhas, com as medalhas tilintando sobre o vazio, a tropa de "
              "Benvinda esperando a ordem e, lá no fundo, um homem igual a Caetano sentado num trono de espelho. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

_SOLDADO_SEM_MEDALHA = {"nome": "Soldado sem medalha", "vida": 22, "ca": 15, "ataque": 8, "dado": 8, "danoMod": 3,
                        "tipoDano": "necrotico"}
_REFLEXO_CAETANO = {"nome": "Reflexo de Caetano", "vida": 22, "ca": 16, "ataque": 8, "dado": 8, "danoMod": 4,
                    "tipoDano": "psiquico", "chamada": "um reflexo de Caetano",
                    "anuncio": "O Outro Caetano bate no espelho: um reflexo de Caetano sai do vidro {onde}."}

SALOES = CampanhaGrupo(
    id="grupo-saloes-do-avesso",
    arco_origem=("J10", "L12"),
    title="Os Salões do Avesso de Alguém",
    place="o avesso de Caetano Véu, no Avesso",
    objective="Um mercador de Véspera dorme há sete dias. Entrem no avesso dele, um salão por noite, vençam o que ele esconde e devolvam à tropa amaldiçoada cada medalha que ele tomou, antes que ele não acorde mais.",
    span="3 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=14,
    rank_minimo="A",
    minimo=2,
    recompensa_item="medalha_devolvida",
    resumo_atos=("O salão das portas", "O salão dos guardas", "O salão do Outro"),
    atos=(
        AtoGrupo(SALOES_1, frentes=(("entrada", "Salão de Entrada"), ("retratos", "Corredor dos Retratos"),
                                    ("acampamento", "Acampamento da Tropa"), ("porta", "Porta Trancada")),
                 final_frente="porta",
                 inimigos_frente=({**_SOLDADO_SEM_MEDALHA, "frente": "acampamento", "id": "soldado_sem_medalha_acampamento"},)),
        AtoGrupo(SALOES_2, frentes=(("patio", "Pátio de Treino"), ("arsenal", "Arsenal"),
                                    ("rostos", "Salão dos Rostos"), ("terceiro", "Terceiro Salão")),
                 final_frente="terceiro",
                 inimigos_frente=tuple({**_SOLDADO_SEM_MEDALHA, "frente": f, "id": f"soldado_sem_medalha_{f}"}
                                       for f in ("patio", "arsenal"))),
        AtoGrupo(SALOES_3, frentes=(("ponte", "Ponte das Medalhas"), ("espelho", "Salão do Espelho"),
                                    ("tropa", "Tropa em Marcha"), ("trono", "Trono do Outro")),
                 final_frente="trono", final_invocador=True, invocado=_REFLEXO_CAETANO,
                 inimigos_frente=tuple({**_SOLDADO_SEM_MEDALHA, "frente": f, "id": f"soldado_sem_medalha_{f}"}
                                       for f in ("ponte", "tropa"))),
    ),
)

# --------------------------------------------------------------------------- As Horas Vazias do Areal (A)

_PREMISSA_HORAS = (
    "No Areal das Horas, a areia corre morro acima e cada grão é uma hora que alguém não viveu. Bartira Grão, guia do "
    "deserto, leva o grupo até a fortaleza das Horas Vazias, onde o Senhor Tadeu Ermo guarda as horas de ninguém. Lá "
    "está Amália Clepsidra, que sumiu de Vidraça há um mês. Cada guardião numerado da fortaleza tem no peito uma "
    "ampulheta com um pedaço das lembranças dela, e quanto menos areia na ampulheta, mais forte ele fica. Hortênsia "
    "Prima guarda a primeira hora e Nonato Véspero a última. Segredo até as pistas: Amália foi por vontade própria. "
    "Tadeu prometeu devolver a ela as horas do irmão que morreu na tempestade, e ela não sabe se quer voltar."
)

HORAS_1 = MissionScript(
    id="grupo-horas-vazias-1",
    kind="missao",
    title="As Horas Vazias do Areal · Noite I: A travessia",
    place="Deserto do Areal das Horas, a caminho da fortaleza das Horas Vazias",
    objective="Atravessar o deserto até o portão da fortaleza, descobrir como Amália chegou lá e escolher o que fazer com o primeiro grão da ampulheta dela.",
    beats=(
        _PREMISSA_HORAS + " O grupo parte com a caravana de Bartira ao pôr do sol, quando a areia começa a subir.",
        "As frentes acontecem ao mesmo tempo: a Duna do Vidro, a Caravana de Bartira, o Poço Seco e o Portão das Horas.",
        "Chacais de vidro caçam em silêncio e brilham só quando mordem. No Poço Seco, quem desce encontra horas perdidas de outras pessoas e pode trazer uma de volta, por um preço.",
        "A guia de lenço cor de areia já fez essa travessia com alguém antes (NPC com segredo).",
        "No Portão das Horas, Hortênsia Prima, guardiã da primeira hora, espera com uma ampulheta quase cheia no peito e o primeiro grão das lembranças de Amália. Pode ser enfrentada, vencida num duelo de um só herói pelas regras da fortaleza ou convencida a abrir o portão se alguém lembrar a ela a primeira hora que ela mesma perdeu.",
        "O desfecho é uma decisão de grupo sobre o destino do primeiro grão: guardá-lo na ampulheta partida para devolver a Amália, devolvê-lo ao deserto para que ninguém o use ou trocá-lo com Tadeu por passagem segura.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=15,
    final_enemy=("hortensia_prima", "Hortênsia Prima, Guardiã da Primeira Hora", 88, 18),
    final_enemy_stats=(("ataque", 9), ("dado", 12), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "cortante")),
    markers=(
        ("guiaDoDesertoDescoberta", "Como Amália chegou à fortaleza descoberto", "narrativo"),
        ("hortensiaSuperada", "Hortênsia Prima superada", "inimigo"),
        ("destinoDoPrimeiroGrao", "Destino do primeiro grão decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "bartira",
            "perfil": "comerciante",
            "nomePublico": "a guia de lenço cor de areia",
            "referencia": "guia",
            "nomeReal": "Bartira Grão, que levou Amália até a fortaleza",
            "identidade": "guia do deserto do Areal das Horas; levou Amália Clepsidra até a fortaleza das Horas Vazias a pedido dela, há um mês, e não contou a ninguém em Vidraça",
            "segredo": "Amália pagou a travessia com a última hora que tinha passado com o irmão, e Bartira guarda essa hora num frasco no pescoço",
            "termos": ["levou amalia", "frasco no pescoco", "por vontade propria"],
            "locais": ["duna", "caravana", "poco", "portao"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "guiaDoDesertoDescoberta",
            "pistas": [
                {"id": "frasco", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "A guia carrega no pescoço um frasco com um único grão de areia que brilha, e segura o frasco quando alguém fala de Amália."},
                {"id": "rastro", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "Nas marcas da caravana do mês passado, só há dois pares de pegadas até o portão, e nenhum sinal de luta ou de arrasto."},
                {"id": "pedido", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "Perguntada sobre Amália, a guia diz 'ninguém leva quem não quer ir' e logo pergunta se o grupo trouxe água bastante."},
                {"id": "bilhete", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Preso numa pedra do Poço Seco, um bilhete na letra de Amália: 'Bartira, se vierem me buscar, não diga que eu pedi'."},
            ],
        },
    ),
    abertura=("Abra a primeira noite na saída de Vidraça, ao pôr do sol, com a caravana de Bartira pronta, a areia "
              "começando a correr morro acima e a fortaleza das Horas Vazias brilhando longe, no alto de uma duna. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

HORAS_2 = MissionScript(
    id="grupo-horas-vazias-2",
    kind="missao",
    title="As Horas Vazias do Areal · Noite II: Os duelos das horas",
    place="Salas das Horas, dentro da fortaleza das Horas Vazias, no Areal das Horas",
    objective="Separar-se pelas salas das horas, vencer os guardiões numerados, chegar à sala da última hora e pesar o que fazer com as ampulhetas dos guardiões.",
    beats=(
        _PREMISSA_HORAS + " Segunda noite: dentro da fortaleza, o corredor se divide em salas numeradas, e cada uma só deixa entrar um herói por vez.",
        "As frentes acontecem ao mesmo tempo: a Sala da Segunda Hora, a Sala da Sexta Hora, a Sala da Nona Hora e a Sala da Última Hora.",
        "Cada sala é um duelo: o guardião de ampulheta fica mais forte conforme a areia do peito acaba, e quem vence um guardião ganha um grão das lembranças de Amália. Os heróis só se ouvem pelos ecos que atravessam as paredes.",
        "Na Sala da Última Hora, Nonato Véspero, guardião da última hora e o mais antigo da fortaleza, quase sem areia no peito, guarda a lembrança do irmão de Amália. Pode ser enfrentado, vencido em duelo antes que a areia acabe, ou poupado se alguém contar a ele a hora que Tadeu lhe tirou.",
        "O desfecho é uma decisão de grupo sobre o destino das ampulhetas dos guardiões: quebrar todas e soltar as horas que elas guardam, devolver a cada guardião a própria hora, ou guardá-las para negociar com Tadeu na noite final.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=15,
    final_enemy=("nonato_vespero", "Nonato Véspero, Guardião da Última Hora", 94, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "necrotico"),
                       ("resistencias", ("necrotico",))),
    markers=(
        ("ultimaHoraAlcancada", "A Sala da Última Hora alcançada", "narrativo"),
        ("nonatoSuperado", "Nonato Véspero superado", "inimigo"),
        ("destinoDasAmpulhetas", "Destino das ampulhetas dos guardiões decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    abertura=("Abra a segunda noite no corredor das salas numeradas da fortaleza, com as portas se abrindo uma para "
              "cada herói, o som de areia escorrendo atrás de todas elas e a voz de Tadeu Ermo contando as horas. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

HORAS_3 = MissionScript(
    id="grupo-horas-vazias-3",
    kind="missao",
    title="As Horas Vazias do Areal · Noite III: A mulher que não sabe se volta",
    place="Trono das Horas Vazias, no alto da fortaleza, no Areal das Horas",
    objective="Chegar ao Trono das Horas Vazias, vencer Tadeu Ermo e resolver o que será de Amália Clepsidra.",
    beats=(
        _PREMISSA_HORAS + " Terceira noite: Amália espera no alto da fortaleza, ao lado do Trono das Horas Vazias, e ainda não decidiu.",
        "As frentes acontecem ao mesmo tempo: a Escadaria de Areia, o Jardim das Horas, o Quarto de Amália e o Trono das Horas Vazias.",
        "No Quarto de Amália, quem conversa com ela pode devolver os grãos de lembrança juntados pelo caminho, e com todos ela lembra por que partiu. No Jardim das Horas, crescem as horas que o irmão dela não viveu, e Tadeu as colhe para ela.",
        "No Trono das Horas Vazias, Tadeu Ermo, Senhor das Horas Vazias, chama a cada rodada uma miragem armada com o rosto de um aliado que não está ali. Pode ser enfrentado, desmentido se Amália disser que o irmão não voltaria daquele jeito, ou vencido pela areia se todas as ampulhetas tiverem sido quebradas.",
        "O desfecho é uma decisão de grupo sobre o destino de Amália Clepsidra: levá-la de volta a Vidraça, deixá-la escolher ficar com as horas do irmão, trazê-la sem as lembranças que doem ou entregar a ela a fortaleza no lugar de Tadeu.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=16,
    final_enemy=("tadeu_ermo", "Tadeu Ermo, Senhor das Horas Vazias", 86, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 12), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "necrotico"),
                       ("resistencias", ("necrotico",))),
    markers=(
        ("tronoDasHorasAlcancado", "O Trono das Horas Vazias alcançado", "narrativo"),
        ("tadeuSuperado", "Tadeu Ermo superado", "inimigo"),
        ("destinoDeAmalia", "Destino de Amália Clepsidra decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    abertura=("Abra a terceira noite ao pé da Escadaria de Areia, com a lua parada sobre a fortaleza, os grãos de "
              "lembrança brilhando na ampulheta partida do grupo e Amália, lá no alto, olhando para baixo sem acenar. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

_CHACAL_VIDRO = {"nome": "Chacal de vidro", "vida": 24, "ca": 16, "ataque": 8, "dado": 8, "danoMod": 4,
                 "tipoDano": "perfurante"}
_GUARDIAO_AMPULHETA = {"nome": "Guardião de ampulheta", "vida": 24, "ca": 16, "ataque": 8, "dado": 8, "danoMod": 4,
                       "tipoDano": "cortante"}
_MIRAGEM = {"nome": "Miragem armada", "vida": 24, "ca": 16, "ataque": 8, "dado": 8, "danoMod": 4, "tipoDano": "psiquico",
            "chamada": "uma miragem armada",
            "anuncio": "Tadeu vira a ampulheta do trono: uma miragem armada se ergue da areia {onde}."}

HORAS_VAZIAS = CampanhaGrupo(
    id="grupo-horas-vazias-do-areal",
    arco_origem=("A05",),
    title="As Horas Vazias do Areal",
    place="a fortaleza das Horas Vazias, no Areal das Horas",
    objective="Atravessem o deserto de areia de tempo até a fortaleza das Horas Vazias. Cada guardião guarda um pedaço das lembranças da mulher que vocês vieram buscar, e ela não sabe se quer voltar.",
    span="3 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=15,
    rank_minimo="A",
    minimo=2,
    recompensa_item="ampulheta_de_amalia",
    resumo_atos=("A travessia", "Os duelos das horas", "A mulher que não sabe se volta"),
    atos=(
        AtoGrupo(HORAS_1, frentes=(("duna", "Duna do Vidro"), ("caravana", "Caravana de Bartira"),
                                   ("poco", "Poço Seco"), ("portao", "Portão das Horas")),
                 final_frente="portao",
                 inimigos_frente=tuple({**_CHACAL_VIDRO, "frente": f, "id": f"chacal_vidro_{f}"} for f in ("duna", "poco"))),
        AtoGrupo(HORAS_2, frentes=(("segunda", "Sala da Segunda Hora"), ("sexta", "Sala da Sexta Hora"),
                                   ("nona", "Sala da Nona Hora"), ("ultima", "Sala da Última Hora")),
                 final_frente="ultima",
                 inimigos_frente=tuple({**_GUARDIAO_AMPULHETA, "frente": f, "id": f"guardiao_ampulheta_{f}"}
                                       for f in ("segunda", "sexta", "nona"))),
        AtoGrupo(HORAS_3, frentes=(("escadaria", "Escadaria de Areia"), ("jardim", "Jardim das Horas"),
                                   ("quarto", "Quarto de Amália"), ("trono", "Trono das Horas Vazias")),
                 final_frente="trono", final_invocador=True, invocado=_MIRAGEM,
                 inimigos_frente=tuple({**_GUARDIAO_AMPULHETA, "frente": f, "id": f"guardiao_ampulheta_{f}"}
                                       for f in ("escadaria", "jardim"))),
    ),
)

# --------------------------------------------------------------------------- A Rachadura na Bigorna de Mundos (S)

_PREMISSA_BIGORNA = (
    "No Rasgo, a Bigorna de Mundos, uma arma do tamanho de uma cidade, prega pedaços de mundo uns nos outros e parte o "
    "que sobra. Quem a comanda é o Arconte Valdemar Quebra. A Comandante Ana Baluarte chama o grupo: a bigorna tem uma "
    "rachadura, mas só um esquadrão preparado chega até ela. Antes do assalto é preciso recrutar Quirino Gazua, que "
    "entra em qualquer lugar, o Doutor Leopoldo Estilhaço, que conhece a máquina, e Tânia Desvio, que deve a vida a "
    "alguém do lado de lá. Segredo até as pistas: Leopoldo projetou a bigorna e deixou a rachadura de propósito, para "
    "o dia em que se arrependesse; e Tânia deve a vida ao próprio Arconte, e vai entregar o plano se ninguém a livrar "
    "da dívida."
)

BIGORNA_1 = MissionScript(
    id="grupo-bigorna-1",
    kind="missao",
    title="A Rachadura na Bigorna de Mundos · Noite I: O recrutamento",
    place="Doca dos Destroços, no Rasgo",
    objective="Recrutar o esquadrão para o assalto, descobrir quem sabe da rachadura e por quê, e escolher o que fazer com Tânia Desvio.",
    beats=(
        _PREMISSA_BIGORNA + " O grupo chega à Doca dos Destroços, onde pedaços de mundo boiam amarrados com correntes, e a Comandante Ana abre o mapa da bigorna.",
        "As frentes acontecem ao mesmo tempo: a Oficina de Leopoldo, a Prisão Flutuante onde está Quirino, a Feira dos Partidos onde Tânia se esconde e o Posto do Vigia.",
        "Cada recrutado só vem depois de uma prova de lealdade: tirar Quirino da prisão sem alarme, consertar com Leopoldo a ferramenta que ele perdeu, pagar a dívida pequena de Tânia para ouvir a grande. Quem é bem recrutado volta na noite final no papel certo.",
        "O engenheiro de óculos de lente partida sabe da rachadura mais do que deveria (NPC com segredo).",
        "No Posto do Vigia, um Martelete de Guerra, máquina que prega pedaços de mundo na bigorna, vem buscar a Doca para pregar. Pode ser enfrentado, desligado por Leopoldo se ele já tiver sido recrutado ou desviado para um pedaço de mundo vazio.",
        "O desfecho é uma decisão de grupo sobre o destino de Tânia Desvio: levá-la no assalto sabendo da dívida, pagar a dívida dela com o Arconte de algum jeito, deixá-la fora do plano ou usá-la para passar informação falsa ao Arconte.",
    ),
    span="cerca de 12 a 14 rodadas",
    recommended_level=18,
    final_enemy=("martelete_de_guerra", "Martelete de Guerra", 122, 20),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "contundente"),
                       ("resistencias", ("contundente",))),
    markers=(
        ("engenheiroDescoberto", "Quem sabe da rachadura e por quê descoberto", "narrativo"),
        ("marteleteSuperado", "Martelete de Guerra superado", "inimigo"),
        ("destinoDeTania", "Destino de Tânia Desvio decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "leopoldo",
            "perfil": "civil",
            "nomePublico": "o engenheiro de óculos de lente partida",
            "referencia": "engenheiro",
            "nomeReal": "Doutor Leopoldo Estilhaço, que projetou a bigorna",
            "identidade": "engenheiro recrutado para o assalto; projetou a Bigorna de Mundos para o Arconte e deixou a rachadura de propósito, para o dia em que se arrependesse",
            "segredo": "o primeiro mundo que a bigorna partiu foi o de Leopoldo, e a rachadura tem a forma da rua onde ele nasceu",
            "termos": ["projetou a bigorna", "rachadura de proposito", "mundo partido"],
            "locais": ["oficina", "prisao", "feira", "posto"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "engenheiroDescoberto",
            "pistas": [
                {"id": "plantas", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "Na oficina do engenheiro, as plantas originais da bigorna estão assinadas com a mão dele, e a rachadura está desenhada a lápis, com cuidado."},
                {"id": "olhos", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "O engenheiro aponta a rachadura no mapa da Comandante sem precisar procurar, e desvia o olhar logo depois."},
                {"id": "culpa", "metodo": "conversar", "cd": 20, "peso": 1,
                 "texto": "Perguntado sobre a bigorna, o engenheiro diz 'toda máquina tem um defeito que o pai deixa para ela' e se cala."},
                {"id": "rua", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "Na Feira dos Partidos, um velho reconhece o engenheiro: 'você é o menino da Rua dos Tornos, a primeira que caiu'."},
            ],
        },
    ),
    abertura=("Abra a primeira noite na Doca dos Destroços, com a Comandante Ana abrindo o mapa da bigorna sobre um "
              "caixote, pedaços de mundo boiando presos a correntes e, lá longe, o som da bigorna batendo como um sino "
              "do fim. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

BIGORNA_2 = MissionScript(
    id="grupo-bigorna-2",
    kind="missao",
    title="A Rachadura na Bigorna de Mundos · Noite II: O preparo",
    place="Plataforma de Aproximação, diante da Bigorna de Mundos, no Rasgo",
    objective="Cumprir as missões de preparo, chegar à plataforma de aproximação e escolher o rumo do plano de assalto.",
    beats=(
        _PREMISSA_BIGORNA + " Segunda noite: o esquadrão se espalha para preparar o assalto, e cada preparo feito vira uma vantagem na noite final.",
        "As frentes acontecem ao mesmo tempo: a Ponte dos Martelos, o Arsenal do Arconte, a Torre de Sinal e a Plataforma de Aproximação.",
        "Quem sabota o Arsenal tira os soldados de estilhaço da noite final; quem cala a Torre de Sinal impede que o Arconte saiba do assalto; quem segura a Ponte dos Martelos garante a volta. O que não for feito vira desvantagem.",
        "Na Plataforma de Aproximação, a Capitã de Estilhaço, presa numa armadura feita de pedaços do próprio mundo, defende a única passagem para a bigorna. Pode ser enfrentada, libertada se alguém quebrar a peça da armadura que vem da casa dela, ou convencida a desertar se Tânia estiver do lado do grupo.",
        "O desfecho é uma decisão de grupo sobre o destino do plano de assalto: seguir o plano da Comandante, mudar os papéis de última hora para proteger quem não está pronto, contar o plano inteiro a todo o esquadrão ou deixar só os heróis saberem a parte final.",
    ),
    span="cerca de 12 a 14 rodadas",
    recommended_level=18,
    final_enemy=("capita_de_estilhaco", "Capitã de Estilhaço", 126, 20),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("plataformaAlcancada", "A Plataforma de Aproximação alcançada", "narrativo"),
        ("capitaSuperada", "Capitã de Estilhaço superada", "inimigo"),
        ("destinoDoPlano", "Destino do plano de assalto decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=("Abra a segunda noite no ponto de encontro do esquadrão, com a Comandante Ana dividindo as tarefas, a "
              "Bigorna de Mundos enchendo metade do céu do Rasgo e o Plano em Sete Dobras aberto sobre uma pedra. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

BIGORNA_3 = MissionScript(
    id="grupo-bigorna-3",
    kind="missao",
    title="A Rachadura na Bigorna de Mundos · Noite III: O assalto",
    place="Rachadura da Bigorna de Mundos, no Rasgo",
    objective="Entrar na bigorna pelo caminho preparado, chegar à rachadura, vencer a Bigorna de Mundos e dizer a última palavra sobre ela.",
    beats=(
        _PREMISSA_BIGORNA + " Terceira noite: o assalto começa. Cada papel escolhido na noite anterior entra em jogo, e quem não foi bem preparado corre risco de não voltar.",
        "As frentes acontecem ao mesmo tempo: o Casco da Bigorna, o Túnel de Infiltração, a Ponte do Arconte e a Rachadura da Bigorna.",
        "O Arconte Valdemar Quebra comanda da Ponte do Arconte e fecha um caminho a cada rodada que ninguém o segura. No Túnel de Infiltração, Quirino abre portas se tiver sido bem recrutado; se não, as portas abrem para os martelos.",
        "Na Rachadura da Bigorna, a própria Bigorna de Mundos acorda e solta, a cada rodada, um martelete de guerra para pregar quem estiver perto. Pode ser enfrentada pela rachadura, desligada por Leopoldo se ele estiver no papel certo ou partida de uma vez se todos os preparos tiverem sido feitos.",
        "O desfecho é uma decisão de grupo sobre o destino da Bigorna de Mundos: partir a bigorna e soltar todos os mundos pregados, desligá-la e devolver os pedaços um a um com a ajuda de Leopoldo, entregar a bigorna à Guilda ou ficar com o comando dela para segurar o Rasgo.",
    ),
    span="cerca de 12 a 14 rodadas",
    recommended_level=19,
    final_enemy=("bigorna_de_mundos", "A Bigorna de Mundos", 116, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 12), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "contundente"),
                       ("resistencias", ("contundente", "cortante"))),
    markers=(
        ("rachaduraAlcancada", "A Rachadura da Bigorna alcançada", "narrativo"),
        ("bigornaSuperada", "A Bigorna de Mundos superada", "inimigo"),
        ("destinoDaBigorna", "Destino da Bigorna de Mundos decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=("Abra a terceira noite no casco da Bigorna de Mundos, com o esquadrão em posição, a batida da bigorna "
              "sacudindo o Rasgo inteiro e o Arconte Valdemar Quebra aparecendo no alto da ponte. Apresente cada herói "
              "pelo nome e peça que escolham a frente de cada um."),
)

_VIGIA_RASGO = {"nome": "Vigia do Rasgo", "vida": 40, "ca": 18, "ataque": 10, "dado": 10, "danoMod": 5,
                "tipoDano": "psiquico"}
_SOLDADO_ESTILHACO = {"nome": "Soldado de estilhaço", "vida": 40, "ca": 18, "ataque": 10, "dado": 10, "danoMod": 5,
                      "tipoDano": "cortante"}
_MARTELETE = {"nome": "Martelete solto", "vida": 30, "ca": 18, "ataque": 10, "dado": 10, "danoMod": 5,
              "tipoDano": "contundente", "chamada": "um martelete solto",
              "anuncio": "A Bigorna bate: um martelete solto se desprende do casco {onde}."}

BIGORNA = CampanhaGrupo(
    id="grupo-rachadura-na-bigorna",
    arco_origem=("J05", "L10"),
    title="A Rachadura na Bigorna de Mundos",
    place="o Rasgo",
    objective="Uma arma do tamanho de uma cidade parte mundos no Rasgo, e tem uma rachadura. Recrutem o esquadrão, preparem o assalto e escolham quem faz o quê: o preparo decide quem volta.",
    span="3 noites (uma sessão cada), 12 a 14 rodadas por noite",
    recommended_level=18,
    rank_minimo="S",
    minimo=2,
    recompensa_item="plano_em_sete_dobras",
    resumo_atos=("O recrutamento", "O preparo", "O assalto"),
    atos=(
        AtoGrupo(BIGORNA_1, frentes=(("oficina", "Oficina de Leopoldo"), ("prisao", "Prisão Flutuante"),
                                     ("feira", "Feira dos Partidos"), ("posto", "Posto do Vigia")),
                 final_frente="posto",
                 inimigos_frente=tuple({**_VIGIA_RASGO, "frente": f, "id": f"vigia_rasgo_{f}"} for f in ("prisao", "feira"))),
        AtoGrupo(BIGORNA_2, frentes=(("ponte", "Ponte dos Martelos"), ("arsenal", "Arsenal do Arconte"),
                                     ("torre", "Torre de Sinal"), ("plataforma", "Plataforma de Aproximação")),
                 final_frente="plataforma",
                 inimigos_frente=tuple({**_SOLDADO_ESTILHACO, "frente": f, "id": f"soldado_estilhaco_{f}"}
                                       for f in ("ponte", "arsenal", "torre"))),
        AtoGrupo(BIGORNA_3, frentes=(("casco", "Casco da Bigorna"), ("tunel", "Túnel de Infiltração"),
                                     ("arconte", "Ponte do Arconte"), ("rachadura", "Rachadura da Bigorna")),
                 final_frente="rachadura", final_invocador=True, invocado=_MARTELETE,
                 inimigos_frente=tuple({**_SOLDADO_ESTILHACO, "frente": f, "id": f"soldado_estilhaco_{f}"}
                                       for f in ("casco", "arconte"))),
    ),
)

# --------------------------------------------------------------------------- A Fiandeira Atrás das Linhas (S)

_PREMISSA_FIANDEIRA = (
    "No Urdume, os Desfiados, gente que perdeu o próprio fio e agora vive de desfiar os outros, tomaram a Cidade "
    "Afundada do Novelo, debaixo da Planície Cardada, e guardam os vivos em gaiolas de lã para tirar fio deles. A Casa "
    "do Fuso manda o grupo atrás das linhas com uma ordem: trazer Marta Lançadeira, a última fiandeira que sabe "
    "re-tecer a planície. Os três irmãos dela já morreram na guerra, e a Casa quer a quarta viva. O Sargento Inácio "
    "Trama guia o grupo e acha que nenhuma vida vale um esquadrão inteiro. Segredo até as pistas: Inácio leva uma "
    "segunda ordem, a de queimar Marta se ela não puder ser trazida, para que os Desfiados não a usem. E Marta não quer "
    "ser resgatada: ficou de propósito para tecer, dentro da cidade, a fuga de todos os presos."
)

FIANDEIRA_1 = MissionScript(
    id="grupo-fiandeira-1",
    kind="missao",
    title="A Fiandeira Atrás das Linhas · Noite I: Atrás das linhas",
    place="Trincheiras da Planície Cardada, no Urdume",
    objective="Cruzar as linhas dos Desfiados até o portão da Cidade Afundada, descobrir a ordem que o sargento esconde e tomar uma posição sobre essa ordem.",
    beats=(
        _PREMISSA_FIANDEIRA + " O grupo sai da última trincheira da Casa do Fuso de madrugada, com a planície coberta de fios soltos que se mexem com o vento.",
        "As frentes acontecem ao mesmo tempo: a Trincheira da Lã, a Ponte Partida da Planície, a Torre de Vigia Desfiada e o Portão do Novelo.",
        "Desfiados de patrulha cruzam a planície puxando fios de quem dorme. Cada soldado da Casa que o grupo encontra pelo caminho pergunta se vale a pena morrer por uma só fiandeira.",
        "O sargento de manto remendado leva uma segunda ordem selada (NPC com segredo).",
        "No Portão do Novelo, a Sentinela Desfiada, um gigante de fios embolados com os rostos dos que já desfiou, guarda a descida para a cidade. Pode ser enfrentada, desembolada puxando o fio certo do peito dela ou distraída por um soldado da Casa que se oferece para ficar.",
        "O desfecho é uma decisão de grupo sobre o destino da ordem da Casa: obedecer às duas ordens, rasgar a segunda ordem na frente do sargento, guardá-la sem dizer nada ou mandar Inácio de volta com ela.",
    ),
    span="cerca de 12 a 14 rodadas",
    recommended_level=19,
    final_enemy=("sentinela_desfiada", "Sentinela Desfiada", 128, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 3), ("danoMod", 8), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("ordemDescoberta", "A ordem que o sargento esconde descoberta", "narrativo"),
        ("sentinelaDesfiadaSuperada", "Sentinela Desfiada superada", "inimigo"),
        ("destinoDaOrdem", "Destino da ordem da Casa do Fuso decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "inacio",
            "perfil": "guarda",
            "nomePublico": "o sargento de manto remendado",
            "referencia": "sargento",
            "nomeReal": "Sargento Inácio Trama, que leva a ordem de queimar Marta",
            "identidade": "sargento da Casa do Fuso que guia o grupo; leva uma segunda ordem selada, a de queimar Marta Lançadeira se ela não puder ser trazida, para que os Desfiados não a usem",
            "segredo": "Inácio foi noivo de Marta antes da guerra, e pediu para ser ele a levar a segunda ordem para que ninguém mais a cumprisse",
            "termos": ["segunda ordem", "queimar marta", "ordem selada"],
            "locais": ["trincheira", "ponte", "torre", "portao"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "ordemDescoberta",
            "pistas": [
                {"id": "selo", "metodo": "observar", "cd": 20, "peso": 1,
                 "texto": "No manto remendado do sargento, costurado por dentro, há um envelope com o selo vermelho da Casa do Fuso, o selo das ordens de fogo."},
                {"id": "ordem", "metodo": "investigar", "cd": 21, "peso": 2,
                 "texto": "No caderno de campo do sargento, a última página diz 'se não vier, que não fique para eles', com uma pederneira desenhada ao lado."},
                {"id": "noiva", "metodo": "conversar", "cd": 21, "peso": 1,
                 "texto": "Perguntado sobre Marta, o sargento diz 'ela sempre terminava o que começava' e depois 'termina', corrigindo o tempo."},
                {"id": "fogo", "metodo": "arredores", "cd": 20, "peso": 1,
                 "texto": "Na Torre de Vigia, os soldados da Casa comentam que o sargento é o único que pediu óleo e pederneira para uma missão de resgate."},
            ],
        },
    ),
    abertura=("Abra a primeira noite na última trincheira da Casa do Fuso, de madrugada, com o Sargento Inácio Trama "
              "conferindo o mapa, a planície coberta de fios que se mexem sozinhos e o brilho fraco da Cidade Afundada "
              "do Novelo lá no fundo. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

FIANDEIRA_2 = MissionScript(
    id="grupo-fiandeira-2",
    kind="missao",
    title="A Fiandeira Atrás das Linhas · Noite II: A cidade afundada",
    place="Cidade Afundada do Novelo, debaixo da Planície Cardada, no Urdume",
    objective="Achar Marta Lançadeira na Cidade Afundada do Novelo, vencer o Rei Desfiado e resolver o que será de Marta.",
    beats=(
        _PREMISSA_FIANDEIRA + " Segunda noite: dentro da Cidade Afundada, Marta tece no meio das gaiolas, e o Rei Desfiado já sabe que o grupo chegou.",
        "As frentes acontecem ao mesmo tempo: as Gaiolas de Lã, o Tear de Marta, a Rua dos Desfiados e o Salão do Rei Desfiado.",
        "No Tear de Marta, ela mostra a fuga que está tecendo para os presos e pede mais uma noite para terminar. Quem fica nas Gaiolas de Lã solta os presos aos poucos, e quem segura a Rua dos Desfiados ganha o tempo que ela pede.",
        "No Salão do Rei Desfiado, o primeiro de todos os Desfiados, o único cujo fio Marta ainda saberia tecer de volta, chama a cada rodada um fio solto que se enrola em quem estiver perto. Pode ser enfrentado, re-tecido por Marta se alguém segurar o tear por ela, ou deixado sem fio se a fuga dos presos terminar.",
        "O desfecho é uma decisão de grupo sobre o destino de Marta Lançadeira: levá-la de volta à Casa do Fuso agora, ficar até ela terminar a fuga de todos os presos, deixar Marta escolher o próprio caminho ou cumprir a segunda ordem.",
    ),
    span="cerca de 12 a 14 rodadas",
    recommended_level=20,
    final_enemy=("rei_desfiado", "o Rei Desfiado", 120, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 12), ("qtdDados", 3), ("danoMod", 8), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico", "necrotico"))),
    markers=(
        ("salaoDoReiAlcancado", "O Salão do Rei Desfiado alcançado", "narrativo"),
        ("reiDesfiadoSuperado", "O Rei Desfiado superado", "inimigo"),
        ("destinoDeMarta", "Destino de Marta Lançadeira decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "parcial")),
    abertura=("Abra a segunda noite no fundo da escadaria da Cidade Afundada do Novelo, com gaiolas de lã penduradas "
              "até onde a vista alcança, o barulho de um tear vindo do meio delas e os Desfiados virando a cabeça ao "
              "mesmo tempo. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

_DESFIADO = {"nome": "Desfiado de patrulha", "vida": 42, "ca": 18, "ataque": 11, "dado": 10, "danoMod": 5,
             "tipoDano": "psiquico"}
_FIO_SOLTO = {"nome": "Fio solto", "vida": 30, "ca": 18, "ataque": 11, "dado": 10, "danoMod": 5, "tipoDano": "cortante",
              "chamada": "um fio solto",
              "anuncio": "O Rei Desfiado puxa a própria trama: um fio solto se ergue do chão {onde}."}

FIANDEIRA = CampanhaGrupo(
    id="grupo-fiandeira-atras-das-linhas",
    title="A Fiandeira Atrás das Linhas",
    place="a Cidade Afundada do Novelo, no Urdume",
    objective="A Casa do Fuso manda o grupo atrás das linhas dos Desfiados para trazer a última fiandeira do Urdume, cujos três irmãos já morreram. Cruzem a planície, entrem na cidade afundada e descubram se ela quer mesmo ser trazida.",
    span="2 noites (uma sessão cada), 12 a 14 rodadas por noite",
    recommended_level=19,
    rank_minimo="S",
    minimo=2,
    recompensa_item="fuso_da_ultima_fiandeira",
    resumo_atos=("Atrás das linhas", "A cidade afundada"),
    atos=(
        AtoGrupo(FIANDEIRA_1, frentes=(("trincheira", "Trincheira da Lã"), ("ponte", "Ponte Partida da Planície"),
                                       ("torre", "Torre de Vigia Desfiada"), ("portao", "Portão do Novelo")),
                 final_frente="portao",
                 inimigos_frente=tuple({**_DESFIADO, "frente": f, "id": f"desfiado_patrulha_{f}"} for f in ("ponte", "torre"))),
        AtoGrupo(FIANDEIRA_2, frentes=(("gaiolas", "Gaiolas de Lã"), ("tear", "Tear de Marta"),
                                       ("rua", "Rua dos Desfiados"), ("salao", "Salão do Rei Desfiado")),
                 final_frente="salao", final_invocador=True, invocado=_FIO_SOLTO,
                 inimigos_frente=tuple({**_DESFIADO, "frente": f, "id": f"desfiado_patrulha_{f}"} for f in ("gaiolas", "rua"))),
    ),
)

GRUPO_TOPO: tuple[CampanhaGrupo, ...] = (TORRE, SEMENTE, SALOES, HORAS_VAZIAS, BIGORNA, FIANDEIRA)
