"""Fase C6 (Referências, Fase 2): 3 missões solo novas, cada uma misturando pelo menos duas fontes.

Fontes (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
- A urna da velha companhia: a jornada depois do fim, refazendo a rota da vitória décadas depois, com uma lembrança
  em cada lugar; e a viagem para espalhar as cinzas de uma mulher no topo de uma montanha com um menino que não
  confia em quem o acompanha.
- A família de Rufino Arado: a busca pela filha sumida que revela o que o pai fez em casa; e o guerreiro que larga
  a espada para trabalhar a terra e precisa recusar a velha companhia que vem buscá-lo.
- A hora que se repete: o mundo que é o sonho de uma máquina, e quem acorda passa a ver as engrenagens; e o herói
  preso na mesma hora, que lembra de tudo enquanto os outros esquecem.
Teste do disfarce: não há elfa maga, nem deus da guerra com o filho, nem barão bêbado, nem pílula vermelha.
Distintas das sagas da Fase C4, das campanhas da Fase C5 e dos contratos da Fase C2 (docs/mapa-do-que-falta.md).
"""

from __future__ import annotations

from app.missions import CATALOG, MissionScript

URNA = MissionScript(
    id="missao-urna-da-companhia",
    arco_origem=("A25", "J08"),
    kind="missao",
    title="A urna da velha companhia",
    place="Trilha dos Cinco Marcos, no Relento",
    objective=(
        "Levar a urna de Dona Celeste Vau, a curandeira da companhia que venceu o Lobo do Relento há quarenta anos, "
        "pela rota da velha vitória, ganhar a confiança do neto dela e decidir o destino das cinzas."
    ),
    beats=(
        "Dona Celeste Vau, a velha curandeira da companhia que livrou o Relento do Lobo, morreu em Véspera. O testamento pede que as cinzas subam a Trilha dos Cinco Marcos até o Pico do Relento, e que o neto, Joaquim, de catorze anos, vá junto. O protagonista foi contratado para levar os dois.",
        "Cada marco da trilha guarda uma lembrança da companhia: a ponte que o anão Bento escorou, a pedra onde a arqueira Lúcia contou piadas, o abrigo onde todos dormiram com medo. Joaquim lê as anotações da avó e não fala com o protagonista.",
        "Joaquim sabe o que a avó queria de verdade e esconde por medo de desobedecer o testamento (NPC com segredo). A carta que ele guarda não é a mesma que o tabelião leu.",
        "No caminho do Pico, a Sentinela de Pedra que a companhia deixou dormindo para guardar a trilha acorda e não reconhece ninguém. Pode ser enfrentada, acalmada com a canção que Celeste cantava ou contornada pela trilha velha.",
        "O protagonista decide o destino das cinzas: subir até o Pico como manda o testamento, espalhá-las no lugar que a carta de Joaquim indica, dividir entre os dois lugares ou deixar Joaquim escolher sozinho.",
    ),
    span="cerca de 12 turnos",
    recommended_level=4,
    rank_minimo="D",
    final_enemy=("sentinela_pedra_relento", "Sentinela de Pedra do Relento", 34, 14),
    final_enemy_stats=(("ataque", 5), ("dado", 8), ("qtdDados", 1), ("danoMod", 3), ("tipoDano", "contundente"),
                       ("resistencias", ("perfurante",))),
    markers=(
        ("joaquimConfia", "O que a avó queria de verdade descoberto", "narrativo"),
        ("sentinelaSuperada", "Sentinela de Pedra superada", "inimigo"),
        ("destinoDasCinzas", "Destino das cinzas de Celeste decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "joaquim",
            "perfil": "civil",
            "nomePublico": "Joaquim, o neto de Celeste",
            "referencia": "Joaquim",
            "nomeReal": "Joaquim, que guarda a última carta da avó",
            "identidade": "guarda a última carta de Celeste, escrita na véspera da morte, que pede as cinzas no vale onde a arqueira Lúcia caiu, e não no Pico",
            "segredo": "a carta diz 'o Pico foi da companhia; o vale foi meu. Leve-me para perto de Lúcia'",
            "termos": ["ultima carta", "vale de lucia"],
            "locais": ["ponte", "pedra", "abrigo", "trilha"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "joaquimConfia",
            "pistas": [
                {"id": "carta", "metodo": "investigar", "cd": 12, "peso": 2,
                 "texto": "No forro da mochila de Joaquim, uma carta dobrada com a letra tremida de Celeste e o nome 'Lúcia' sublinhado."},
                {"id": "vale", "metodo": "observar", "cd": 11, "peso": 1,
                 "texto": "Toda vez que a trilha mostra o vale lá embaixo, Joaquim para e olha mais tempo do que para o Pico."},
                {"id": "medo", "metodo": "conversar", "cd": 12, "peso": 1,
                 "texto": "Joaquim pergunta se 'desobedecer um testamento dá azar' e se arrepende na hora."},
                {"id": "anotacoes", "metodo": "arredores", "cd": 11, "peso": 1,
                 "texto": "Nas anotações da avó, o Pico tem uma linha; o vale tem três páginas e uma flor seca."},
            ],
        },
    ),
    abertura=(
        "Abra a missão no começo da Trilha dos Cinco Marcos, de manhã, com a urna de Celeste no alforje e Joaquim "
        "andando três passos atrás, sem falar. Não decida a ação do protagonista."
    ),
)

RUFINO = MissionScript(
    id="missao-familia-de-rufino",
    arco_origem=("A33", "J03"),
    kind="missao",
    title="A família de Rufino Arado",
    place="Sítio dos Arados, no Campo de Sal",
    objective=(
        "Achar Clara, a filha sumida de Rufino Arado, descobrir o que aconteceu naquela casa e decidir o destino da "
        "família de Rufino."
    ),
    beats=(
        "Rufino Arado, um homem enorme de mãos calejadas, paga para o protagonista achar Clara, a filha de nove anos, sumida com a mãe, Odete, há uma semana. Ele jura que alguém as levou. O sítio está arrumado demais.",
        "Na vila do Campo de Sal, todo mundo gosta de Rufino e ninguém quer falar de Odete. A vizinha mais velha sabe o que acontecia na casa (NPC com segredo).",
        "O rastro leva a um moinho abandonado, onde Odete e Clara se escondem. Clara tem um braço enfaixado.",
        "Ao mesmo tempo, a velha companhia de Rufino chega à vila: Gaudêncio Ferrete, o chefe dos mercenários, quer Rufino de volta para uma guerra e acha que a família é o que o prende. Ele pode ser enfrentado, despistado ou convencido de que Rufino já largou a espada.",
        "O protagonista decide o destino da família de Rufino: levar Odete e Clara de volta, ajudá-las a fugir para longe, entregar Rufino à justiça da vila ou deixar que Rufino volte com a companhia.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=7,
    rank_minimo="C",
    final_enemy=("gaudencio_ferrete", "Gaudêncio Ferrete", 52, 16),
    final_enemy_stats=(("ataque", 6), ("dado", 10), ("qtdDados", 1), ("danoMod", 4), ("tipoDano", "cortante")),
    markers=(
        ("verdadeDaCasa", "O que acontecia naquela casa descoberto", "narrativo"),
        ("gaudencioSuperado", "Gaudêncio Ferrete superado", "inimigo"),
        ("destinoDaFamilia", "Destino da família de Rufino decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "vizinha",
            "perfil": "civil",
            "nomePublico": "a vizinha de xale cinza",
            "referencia": "vizinha",
            "nomeReal": "Dona Zulmira, que escondeu Odete e Clara",
            "identidade": "ouvia as brigas do sítio toda noite e ajudou Odete a fugir com Clara depois que Rufino quebrou o braço da menina",
            "segredo": "a chave do moinho abandonado está pendurada no pescoço dela, debaixo do xale",
            "termos": ["fuga de odete", "braco de clara", "moinho"],
            "locais": ["vila", "sitio", "moinho", "estrada"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "verdadeDaCasa",
            "pistas": [
                {"id": "chave", "metodo": "observar", "cd": 14, "peso": 1,
                 "texto": "A vizinha mexe sem parar num cordão debaixo do xale, de onde aparece a ponta de uma chave velha."},
                {"id": "louca", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "No sítio, a louça foi trocada toda de uma vez, e há um buraco tampado na parede da cozinha na altura de um punho."},
                {"id": "brigas", "metodo": "conversar", "cd": 15, "peso": 2,
                 "texto": "A vizinha diz que 'aquela casa nunca dormia quieta' e pergunta se o protagonista trabalha para Rufino."},
                {"id": "pao", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "Na estrada do moinho abandonado, migalhas de pão fresco e a marca de um sapato pequeno."},
            ],
        },
    ),
    abertura=(
        "Abra a missão no Sítio dos Arados, com Rufino Arado mostrando o quarto de Clara arrumado demais e a "
        "estrada da vila ao fundo. Não decida a ação do protagonista."
    ),
)

HORA = MissionScript(
    id="missao-hora-que-se-repete",
    arco_origem=("A29", "L11"),
    kind="missao",
    title="A hora que se repete",
    place="Bairro do Pêndulo Parado, no Metrônomo",
    objective=(
        "Escapar da hora que se repete no Bairro do Pêndulo Parado, descobrir de onde vem o sonho e decidir o destino "
        "do relógio que sonha."
    ),
    beats=(
        "O protagonista entra no Bairro do Pêndulo Parado às três da tarde. Às quatro, o sino toca, e são três da tarde de novo: o mesmo vendedor derruba as mesmas maçãs, o mesmo cão late para a mesma porta. Só o protagonista lembra.",
        "A cada volta da hora, um detalhe muda: uma rachadura no céu que parece mostrador, uma engrenagem no lugar de uma pedra. O bairro é o sonho de alguma coisa.",
        "A relojoeira Íris Mola também percebe as voltas, mas finge que não (NPC com segredo). Ela sabe o que está sonhando.",
        "No coração do bairro, o Ponteiro Desperto, a peça do relógio que não quer que o sonho acabe, defende a hora. Pode ser enfrentado, parado entre dois tique-taques ou convencido de que um relógio que sonha também pode acordar.",
        "O protagonista decide o destino do relógio que sonha: acordá-lo e deixar o bairro voltar ao tempo, deixá-lo sonhar com o bairro preso para sempre, ou dar a ele uma hora nova para sonhar, sem ninguém dentro.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=10,
    rank_minimo="B",
    final_enemy=("ponteiro_desperto", "Ponteiro Desperto", 72, 17),
    final_enemy_stats=(("ataque", 7), ("dado", 10), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "perfurante"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("sonhoDescoberto", "De onde vem o sonho descoberto", "narrativo"),
        ("ponteiroSuperado", "Ponteiro Desperto superado", "inimigo"),
        ("destinoDoRelogio", "Destino do relógio que sonha decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "iris",
            "perfil": "comerciante",
            "nomePublico": "Íris Mola, a relojoeira",
            "referencia": "relojoeira",
            "nomeReal": "Íris Mola, que fez o relógio sonhar",
            "identidade": "construiu o grande relógio do bairro e o deixou sonhar com a tarde em que o irmão dela ainda estava vivo; o bairro inteiro ficou preso no sonho",
            "segredo": "o irmão dela, Teodoro, é o vendedor das maçãs, e ele só existe dentro da hora",
            "termos": ["relogio que sonha", "teodoro", "tarde do irmao"],
            "locais": ["oficina", "praca", "feira", "torre"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "sonhoDescoberto",
            "pistas": [
                {"id": "macas", "metodo": "observar", "cd": 16, "peso": 1,
                 "texto": "A cada volta da hora, a relojoeira para na feira e olha o vendedor das maçãs derrubar as maçãs, sempre sorrindo."},
                {"id": "plantas", "metodo": "investigar", "cd": 16, "peso": 2,
                 "texto": "Na oficina, a planta do grande relógio tem uma peça a mais desenhada a lápis: 'mola de sonhar'."},
                {"id": "irmao", "metodo": "conversar", "cd": 17, "peso": 2,
                 "texto": "Perguntada sobre o vendedor, Íris diz 'ele sempre gostou desta hora' e percebe tarde demais o que disse."},
                {"id": "ceu", "metodo": "arredores", "cd": 15, "peso": 1,
                 "texto": "A rachadura no céu tem números, e os ponteiros dela estão parados nas três da tarde."},
            ],
        },
    ),
    abertura=(
        "Abra a missão às três da tarde no Bairro do Pêndulo Parado, com o vendedor derrubando maçãs na feira e um "
        "sino que vai tocar às quatro. Não decida a ação do protagonista."
    ),
)

MISSOES_C6: tuple[MissionScript, ...] = (URNA, RUFINO, HORA)

for _missao in MISSOES_C6:
    CATALOG[_missao.id] = _missao
