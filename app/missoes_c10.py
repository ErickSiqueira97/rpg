"""Fase C10 (arcos restantes das Referências): missões solo novas, um arco por PR, cada uma misturando duas fontes.

Fontes (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
- A estalagem dos nomes riscados: o livro em que quem escreve um nome apaga a pessoa, com o justiceiro que acha que
  só risca quem merece e o investigador que precisa descobrir quem escreve; e a casa de hóspedes de um mundo de
  espíritos onde quem entra esquece o próprio nome e passa a trabalhar para a dona da casa.
  Teste do disfarce: ninguém morre pelo livro, não há deus da morte nem detetive rival, não há banho, bruxa nem
  dragão. O nome riscado vira trabalho, e quem risca é um escrivão que se acha juiz.
- O correio que entrega ontem: as mensagens mandadas ao passado que mudam o presente, cada uma com um preço, até
  ser preciso desfazer tudo para salvar alguém; e o contrato de caçador em que o monstro raramente é o vilão.
  Teste do disfarce: não há micro-ondas, telefone, laboratório nem bruxo de olhos de gato. Quem muda o passado é um
  carteiro com saudade da filha, e o "monstro" do contrato é o cão que come as cartas para proteger o bairro.
- O exame da Casa dos Cartógrafos: a prova de admissão em etapas com regras escondidas, em que o examinador é mais
  perigoso que as provas; e a organização secreta de gente com dons, com o mais forte do grupo sendo o que menos
  quer brigar.
  Teste do disfarce: não há túnel, maratona, cartão de licença nem menino de cem por cento. O exame é de mapa, num
  vale pintado que muda, e a liga recruta quem a examinadora reprova de propósito.
- O torneio da taça rachada: o torneio numa terra hostil, com plateia inimiga e um organizador que é o vilão de
  verdade; e a batalha em que invocadores trazem campeões do passado até sobrar um, por um prêmio corrompido.
  Teste do disfarce: não há equipes de cinco, ilha, mestre de arte marcial, cálice dourado nem servos com classes.
  Os campeões são ecos que o Rasgo devolve, e o organizador alimenta a taça com quem perde.
- A muralha de Brumal: a cidade presa atrás de muros contra gigantes, em que o inimigo era gente e a verdade está
  num porão; e as ameaças que chegam uma a uma por uma fenda, com um conselho que quer que elas venham.
  Teste do disfarce: não há equipamento de cabos, tropa de reconhecimento, máquina pilotada nem anjo. Os gigantes
  são exilados que a névoa do Avesso mudou, e o conselho abre a fenda para manter a cidade com medo.
"""

from __future__ import annotations

from app.missions import CATALOG, MissionScript

ESTALAGEM = MissionScript(
    id="missao-estalagem-nomes-riscados",
    arco_origem=("A19", "L17"),
    kind="missao",
    title="A estalagem dos nomes riscados",
    place="Estalagem do Pavio Baixo, no Cinzário",
    objective=(
        "Descobrir por que os hóspedes da Estalagem do Pavio Baixo acordam sem o próprio nome, achar quem risca os "
        "nomes no livro de hóspedes e escolher com quem fica o livro."
    ),
    beats=(
        "Uma tropeira de Véspera, Graça Lamparina, paga para o protagonista achar o marido, que pernoitou na Estalagem do Pavio Baixo, no caminho de cinza do Cinzário, e nunca voltou. Na estalagem, um homem que é o retrato dele serve mesas, sorri para Graça e não sabe quem ela é.",
        "Todos os criados da estalagem são hóspedes antigos que acordaram sem nome. Trabalham contentes, chamados pelo número do quarto. Dona Zuleica Brasa, a estalajadeira, jura que eles ficam porque querem, e oferece um quarto ao protagonista para a noite.",
        "O escrivão da casa, Elói Fuligem, cuida do livro de hóspedes, de capa de cinza prensada (NPC com segredo). Quando ele risca um nome no livro, a pessoa esquece quem é. Elói só risca quem fez mal a alguém na estrada e acha que isso é justiça. O marido de Graça vendeu um cavalo doente a uma família pobre.",
        "Quando o protagonista chega perto da verdade, o nome dele aparece no livro com a tinta ainda fresca. Os nomes riscados se juntam na fumaça da lareira e formam o Vulto de Fuligem, que guarda o livro. Pode ser enfrentado, acalmado chamando cada criado pelo nome verdadeiro, ou distraído enquanto alguém tira o livro do fogo.",
        "O protagonista decide o destino do livro de hóspedes: queimar o livro e devolver todos os nomes, culpados e inocentes; devolver só os nomes de quem não fez mal; entregar o livro à Guilda; ou deixar Elói como guardião, proibido de riscar de novo.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=7,
    rank_minimo="C",
    final_enemy=("vulto_de_fuligem", "Vulto de Fuligem", 50, 15),
    final_enemy_stats=(("ataque", 6), ("dado", 8), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "necrotico"),
                       ("resistencias", ("contundente",))),
    markers=(
        ("escrivaoDescoberto", "Quem risca os nomes no livro descoberto", "narrativo"),
        ("vultoSuperado", "Vulto de Fuligem superado", "inimigo"),
        ("destinoDosHospedes", "Destino do livro de hóspedes decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "eloi",
            "perfil": "civil",
            "nomePublico": "o escrivão de dedos sujos de cinza",
            "referencia": "escrivão",
            "nomeReal": "Elói Fuligem, que risca os nomes no livro",
            "identidade": "cuida do livro de hóspedes da estalagem e risca o nome de quem fez mal na estrada; quem tem o nome riscado esquece quem é e fica trabalhando na casa",
            "segredo": "o primeiro nome riscado no livro é o do próprio pai de Elói, e Zuleica Brasa é a mãe dele, que ficou para cuidar do marido sem nome",
            "termos": ["livro de hospedes", "nome riscado", "pai de eloi"],
            "locais": ["balcao", "salao", "lareira", "quartos"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "escrivaoDescoberto",
            "pistas": [
                {"id": "dedos", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "O escrivão tem os dedos pretos de cinza até a segunda falange, mas a lareira do salão é limpa por outro criado."},
                {"id": "pagina", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "No livro de hóspedes, o nome do marido de Graça está riscado com um traço reto e, na margem, a nota 'cavalo doente, família Pires, ponte velha'."},
                {"id": "juiz", "metodo": "conversar", "cd": 14, "peso": 1,
                 "texto": "Perguntado sobre os criados, o escrivão diz 'aqui ninguém fica sem motivo' e muda de assunto rápido demais."},
                {"id": "quarto", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "O quarto número 1 é o único sem criado. Na porta, alguém gravou 'pai' com a ponta de uma faca e depois tentou apagar."},
            ],
        },
    ),
    abertura=(
        "Abra a missão no salão da Estalagem do Pavio Baixo, à noite, com a lareira acesa, Graça Lamparina ao lado do "
        "protagonista e o marido dela servindo sopa sem reconhecê-la. Não decida a ação do protagonista."
    ),
)

CORREIO = MissionScript(
    id="missao-correio-que-entrega-ontem",
    arco_origem=("A31", "L07"),
    kind="missao",
    title="O correio que entrega ontem",
    place="Posto de Correio da Rua do Sino Torto, no Metrônomo",
    objective=(
        "Cumprir o contrato contra a fera que ronda o Posto de Correio da Rua do Sino Torto, descobrir por que a rua "
        "muda um pouco a cada manhã e escolher o que fazer com as cartas mandadas ao passado."
    ),
    beats=(
        "A Guilda paga pela cabeça de uma fera que invade o Posto de Correio da Rua do Sino Torto toda madrugada e come as cartas da mala. Na rua, a padaria virou chapelaria de um dia para o outro, e os moradores juram que sempre foi assim.",
        "O agente do correio, Silvano Carimbo, um viúvo gentil de luvas pretas, recebe o protagonista com chá e mostra as marcas de dentes na mala. Ele fala da filha, Celina, sempre no presente, e ninguém na rua lembra de ter visto a menina.",
        "Silvano manda cartas para o dia de ontem pela caixa velha dos fundos, que o Metrônomo esqueceu de fechar (NPC com segredo). Cada carta tenta desfazer o acidente da carroça que levou Celina, e cada uma muda a rua um pouco: uma loja, uma família, uma lembrança.",
        "A fera do contrato é o Mastim do Carimbo, o cão de guarda que o Metrônomo deixou no posto para comer as cartas que voltam no tempo. Sem ele, a rua inteira já teria se desfeito. Pode ser enfrentado, acalmado devolvendo a ele a mala dos fundos, ou distraído enquanto alguém lacra a caixa velha.",
        "O protagonista decide o destino das cartas ao passado: deixar o Mastim comer todas e devolver a rua ao que era, mandar uma última carta por Celina e pagar o preço, lacrar a caixa velha para sempre ou entregar o posto à Guilda.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=13,
    rank_minimo="A",
    final_enemy=("mastim_do_carimbo", "Mastim do Carimbo", 92, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "perfurante"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("caixaDescoberta", "Quem manda as cartas ao passado descoberto", "narrativo"),
        ("mastimSuperado", "Mastim do Carimbo superado", "inimigo"),
        ("destinoDasCartas", "Destino das cartas ao passado decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "silvano",
            "perfil": "comerciante",
            "nomePublico": "o agente do correio de luvas pretas",
            "referencia": "agente",
            "nomeReal": "Silvano Carimbo, que manda cartas para o dia de ontem",
            "identidade": "agente do Posto de Correio da Rua do Sino Torto; manda cartas para o dia de ontem pela caixa velha dos fundos tentando desfazer o acidente que levou a filha, e cada carta muda a rua",
            "segredo": "na primeira carta, Silvano mandou a si mesmo ficar em casa naquele dia, e foi por isso que Celina saiu sozinha com a carroça",
            "termos": ["caixa velha", "carta para ontem", "celina"],
            "locais": ["balcao", "fundos", "rua", "padaria"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "caixaDescoberta",
            "pistas": [
                {"id": "luvas", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "Quando o agente tira as luvas para servir o chá, os dedos estão manchados de uma tinta que ainda não secou, com a data de ontem."},
                {"id": "caixa", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "Nos fundos, uma caixa de correio de ferro tem o relógio do Metrônomo gravado na tampa, e a fenda está quente."},
                {"id": "filha", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "Perguntado sobre Celina, Silvano diz 'amanhã ela volta, já mandei avisar' e olha para os fundos."},
                {"id": "rua", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "No muro da chapelaria, por baixo da tinta nova, ainda se lê 'Padaria' e um recado: 'Celina, o pão é por conta da casa'."},
            ],
        },
    ),
    abertura=(
        "Abra a missão de madrugada no Posto de Correio da Rua do Sino Torto, com a mala das cartas rasgada no chão, "
        "marcas de dentes na madeira e o chá de Silvano esfriando no balcão. Não decida a ação do protagonista."
    ),
)

EXAME = MissionScript(
    id="missao-exame-dos-cartografos",
    arco_origem=("A00", "A34"),
    kind="missao",
    title="O exame dos cartógrafos",
    place="Vale da Tinta Molhada, na Aquarela",
    objective=(
        "Passar no exame de admissão da Casa dos Cartógrafos no Vale da Tinta Molhada, descobrir por que tantos "
        "candidatos bons são reprovados e decidir o que fazer com a examinadora."
    ),
    beats=(
        "A Casa dos Cartógrafos da Aquarela aprova um candidato a cada estação. O protagonista se inscreve no exame: desenhar o mapa do Vale da Tinta Molhada, um vale pintado que muda de forma quando ninguém olha. Junto vão outros cinco candidatos, entre eles Caio Sépia, um rapaz calado que pinta coisas que ficam de verdade e se recusa a usar o dom.",
        "As regras mudam a cada etapa sem aviso: na primeira, quem anda sozinho perde; na segunda, quem divide o mapa perde. A examinadora, Mestra Íngrid Carmim, sorri e anota tudo num caderno de capa vermelha.",
        "Mestra Íngrid reprova de propósito os candidatos com dom e depois os recruta para a Liga do Pincel Seco, um bando de renegados da Aquarela que quer apagar os mapas da Casa (NPC com segredo). Caio é o alvo dela este ano.",
        "Na última etapa, Íngrid solta a Sentinela de Tinta Fresca, um guardião de tinta que ela pintou para 'testar a coragem', e manda que ele derrube Caio. Pode ser enfrentado, apagado com água do rio do vale ou distraído enquanto Caio escolhe se usa o dom.",
        "O protagonista decide o que fazer com a examinadora: entregá-la à Casa dos Cartógrafos com o caderno vermelho, fingir que aceita entrar na Liga para descobrir o resto do bando, deixar Caio escolher o destino dela ou passar no exame e ficar calado.",
    ),
    span="cerca de 12 turnos",
    recommended_level=4,
    rank_minimo="D",
    final_enemy=("sentinela_tinta_fresca", "Sentinela de Tinta Fresca", 32, 13),
    final_enemy_stats=(("ataque", 5), ("dado", 8), ("qtdDados", 1), ("danoMod", 3), ("tipoDano", "contundente"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("examinadoraDescoberta", "Por que os candidatos com dom são reprovados descoberto", "narrativo"),
        ("sentinelaDeTintaSuperada", "Sentinela de Tinta Fresca superada", "inimigo"),
        ("destinoDaExaminadora", "Destino da examinadora decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "ingrid",
            "perfil": "civil",
            "nomePublico": "a examinadora de avental manchado",
            "referencia": "examinadora",
            "nomeReal": "Mestra Íngrid Carmim, que recruta para a Liga do Pincel Seco",
            "identidade": "examinadora da Casa dos Cartógrafos; reprova de propósito os candidatos com dom e depois os recruta para a Liga do Pincel Seco, que quer apagar os mapas da Casa",
            "segredo": "Íngrid foi reprovada pela Casa vinte anos atrás porque pintava coisas que ficavam de verdade, como Caio",
            "termos": ["liga do pincel seco", "caderno vermelho", "reprova de proposito"],
            "locais": ["tenda", "vale", "rio", "mirante"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "examinadoraDescoberta",
            "pistas": [
                {"id": "caderno", "metodo": "investigar", "cd": 12, "peso": 2,
                 "texto": "No caderno vermelho da examinadora, os nomes dos reprovados das últimas estações têm um pincel seco desenhado ao lado, e um endereço na Borra."},
                {"id": "olhar", "metodo": "observar", "cd": 11, "peso": 1,
                 "texto": "A examinadora quase não olha para os mapas: olha para as mãos de Caio toda vez que ele segura o pincel."},
                {"id": "regras", "metodo": "conversar", "cd": 12, "peso": 1,
                 "texto": "Perguntada sobre as regras, a examinadora diz 'a Casa nunca quis gente como vocês' e corrige para 'como os fracos'."},
                {"id": "marcas", "metodo": "arredores", "cd": 11, "peso": 1,
                 "texto": "Nas pedras do mirante, alguém pintou pincéis secos cruzados, e a tinta ainda escorre."},
            ],
        },
    ),
    abertura=(
        "Abra a missão na beira do Vale da Tinta Molhada, de manhã, com seis candidatos diante da tenda da Casa dos "
        "Cartógrafos e a examinadora lendo as regras da primeira etapa. Não decida a ação do protagonista."
    ),
)

TORNEIO = MissionScript(
    id="missao-torneio-da-taca-rachada",
    arco_origem=("A20", "A23"),
    kind="missao",
    title="O torneio da taça rachada",
    place="Arena do Fundo Rasgado, no Rasgo",
    objective=(
        "Lutar no torneio da Arena do Fundo Rasgado, descobrir o que acontece com os ecos que perdem e escolher com quem "
        "fica a taça rachada."
    ),
    beats=(
        "Um convite lacrado chama o protagonista para o torneio da Arena do Fundo Rasgado, num pedaço de mundo que o Rasgo arrancou e deixou boiando. Cada lutador recebe um patrono e luta ao lado de um eco: um campeão de outro tempo que o Rasgo devolveu sem memória. O prêmio é a taça rachada, que realiza um desejo.",
        "A plateia torce contra quem vem de fora e joga pedras na areia. O eco do protagonista é um guerreiro sem rosto que só lembra de uma canção de ninar. Os ecos que perdem não saem da arena: somem na areia.",
        "O organizador, o Barão Lázaro Taipa, recebe os lutadores com banquete e promete o desejo a quem vencer (NPC com segredo). Ele alimenta a taça com os ecos derrotados para nunca envelhecer, e a rachadura vaza: todo desejo feito nela volta torto.",
        "Na final, o Barão manda o Eco do Campeão Sem Rosto, o mais antigo da arena, contra o protagonista. Pode ser enfrentado, acalmado cantando a canção de ninar que ele lembra, ou evitado se alguém quebrar a corrente que o prende à taça.",
        "O protagonista decide o destino da taça rachada: quebrá-la e libertar os ecos presos, usar o desejo sabendo que volta torto, entregá-la à Guilda para ser estudada ou devolvê-la ao Rasgo junto com o Barão.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=10,
    rank_minimo="B",
    final_enemy=("eco_campeao_sem_rosto", "Eco do Campeão Sem Rosto", 70, 16),
    final_enemy_stats=(("ataque", 7), ("dado", 10), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "cortante"),
                       ("resistencias", ("necrotico",))),
    markers=(
        ("taipaDescoberto", "O que acontece com os ecos que perdem descoberto", "narrativo"),
        ("ecoSuperado", "Eco do Campeão Sem Rosto superado", "inimigo"),
        ("destinoDaTaca", "Destino da taça rachada decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "taipa",
            "perfil": "comerciante",
            "nomePublico": "o anfitrião de casaca bordada",
            "referencia": "anfitrião",
            "nomeReal": "o Barão Lázaro Taipa, que alimenta a taça com os ecos",
            "identidade": "organizador do torneio da Arena do Fundo Rasgado; alimenta a taça rachada com os ecos derrotados para nunca envelhecer, e por isso todo desejo feito nela volta torto",
            "segredo": "o Barão venceu o primeiro torneio há trezentos anos e pediu para viver para sempre; o desejo voltou torto e ele só vive enquanto a taça come ecos",
            "termos": ["taca rachada", "ecos derrotados", "nunca envelhecer"],
            "locais": ["camarote", "banquete", "areia", "porao"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "taipaDescoberto",
            "pistas": [
                {"id": "retrato", "metodo": "observar", "cd": 15, "peso": 1,
                 "texto": "No salão do banquete, o retrato do primeiro campeão do torneio, pintado há trezentos anos, tem o rosto do anfitrião, sem uma ruga a menos."},
                {"id": "porao", "metodo": "investigar", "cd": 16, "peso": 2,
                 "texto": "No porão da arena, a taça rachada fica sobre um ralo de areia, e a areia que escorre dela tem a forma de mãos."},
                {"id": "desejo", "metodo": "conversar", "cd": 16, "peso": 1,
                 "texto": "Perguntado sobre o desejo dele, o anfitrião ri e diz 'eu já fiz o meu, e ainda estou pagando'."},
                {"id": "areia", "metodo": "arredores", "cd": 15, "peso": 1,
                 "texto": "Na areia da arena, onde os ecos sumiram, há marcas de arrasto que levam todas para o camarote do anfitrião."},
            ],
        },
    ),
    abertura=(
        "Abra a missão no túnel de entrada da Arena do Fundo Rasgado, à noite, com a plateia gritando lá em cima, o "
        "eco sem rosto ao lado do protagonista e o anfitrião erguendo a taça rachada no camarote. Não decida a ação do "
        "protagonista."
    ),
)

MURALHA = MissionScript(
    id="missao-muralha-de-brumal",
    arco_origem=("A15", "A35"),
    kind="missao",
    title="A muralha de Brumal",
    place="Cidade Murada de Brumal, no Avesso",
    objective=(
        "Segurar a muralha de Brumal contra os gigantes de névoa que saem da fenda toda noite, descobrir o que o "
        "porão do conselho esconde e escolher o futuro da cidade."
    ),
    beats=(
        "Brumal é a última cidade de pé num canto do Avesso, cercada por uma muralha de pedra branca. Toda noite, gigantes de névoa saem de uma fenda no vale e batem na muralha até o sol nascer. O Conselho dos Sete Selos chama o protagonista para comandar a defesa da noite mais longa do ano.",
        "Os gigantes não atacam quem está fora do muro: passam pelos pastores do vale sem tocar neles. Cada gigante tem no peito uma marca de ferro igual à que a cidade põe nos exilados, e um deles para diante da muralha e chama um nome.",
        "A conselheira Vitória Alpendre guarda a chave do porão do conselho, onde fica a alavanca que abre a fenda (NPC com segredo). Os gigantes são os exilados de Brumal, que a névoa do Avesso mudou. O conselho abre a fenda nas noites de eleição para que a cidade, com medo, nunca questione os selos.",
        "Quando a verdade aparece, o conselho abre a fenda por inteiro, e o Primeiro Visitante, o gigante mais antigo, que foi o fundador da muralha exilado pelos próprios filhos, avança sobre o portão. Pode ser enfrentado, acalmado chamando-o pelo nome que a cidade apagou ou parado se alguém fechar a fenda pela alavanca do porão.",
        "O protagonista decide o destino de Brumal: abrir os portões e deixar os exilados voltarem, levar a verdade do porão para a praça e derrubar o conselho, fechar a fenda para sempre deixando os gigantes do lado de fora, ou guardar o segredo e manter a cidade de pé como está.",
    ),
    span="cerca de 14 turnos",
    recommended_level=17,
    rank_minimo="S",
    final_enemy=("primeiro_visitante", "Primeiro Visitante", 150, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 12), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "contundente"),
                       ("resistencias", ("frio", "necrotico"))),
    markers=(
        ("poraoDescoberto", "O que o porão do conselho esconde descoberto", "narrativo"),
        ("visitanteSuperado", "Primeiro Visitante superado", "inimigo"),
        ("destinoDeBrumal", "Destino da cidade murada decidido", "final"),
    ),
    ambiente=(("luz", "nevoa"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "vitoria",
            "perfil": "civil",
            "nomePublico": "a conselheira de luvas brancas",
            "referencia": "conselheira",
            "nomeReal": "Vitória Alpendre, que guarda a chave do porão do conselho",
            "identidade": "conselheira dos Sete Selos; guarda a chave do porão onde fica a alavanca que abre a fenda, e sabe que os gigantes de névoa são os exilados de Brumal",
            "segredo": "o irmão de Vitória foi exilado há dez anos por pedir para ver o porão, e ela o reconhece toda noite entre os gigantes",
            "termos": ["porao do conselho", "alavanca da fenda", "exilados"],
            "locais": ["muralha", "portao", "conselho", "porao"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "poraoDescoberto",
            "pistas": [
                {"id": "chave", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "A conselheira de luvas brancas toca no peito, onde guarda uma chave presa num cordão, toda vez que um gigante bate no portão."},
                {"id": "porao", "metodo": "investigar", "cd": 20, "peso": 2,
                 "texto": "Nos registros do conselho, cada noite de ataque cai na véspera de uma eleição dos selos, e a última página tem o desenho de uma alavanca."},
                {"id": "irmao", "metodo": "conversar", "cd": 20, "peso": 1,
                 "texto": "Perguntada sobre os exilados, a conselheira diz 'eles nunca foram embora' e pede para mudar de assunto."},
                {"id": "marcas", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "Do alto da muralha, dá para ver que o gigante que para e chama um nome tem no peito a marca de ferro dos exilados."},
            ],
        },
    ),
    abertura=(
        "Abra a missão no alto da muralha de Brumal ao pôr do sol da noite mais longa do ano, com a névoa subindo do "
        "vale, os sinos do conselho tocando e a fenda começando a brilhar. Não decida a ação do protagonista."
    ),
)

MISSOES_C10: tuple[MissionScript, ...] = (ESTALAGEM, CORREIO, EXAME, TORNEIO, MURALHA)

for _missao in MISSOES_C10:
    CATALOG[_missao.id] = _missao
