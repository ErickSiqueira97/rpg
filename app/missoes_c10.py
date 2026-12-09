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
"""

from __future__ import annotations

from app.missions import CATALOG, MissionScript

ESTALAGEM = MissionScript(
    id="missao-estalagem-nomes-riscados",
    kind="missao",
    title="A estalagem dos nomes riscados",
    place="Estalagem do Pavio Baixo, no Cinzário",
    objective=(
        "Descobrir por que os hóspedes da Estalagem do Pavio Baixo acordam sem o próprio nome, achar quem risca os "
        "nomes no livro de hóspedes e decidir o destino do livro."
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
    kind="missao",
    title="O correio que entrega ontem",
    place="Posto de Correio da Rua do Sino Torto, no Metrônomo",
    objective=(
        "Cumprir o contrato contra a fera que ronda o Posto de Correio da Rua do Sino Torto, descobrir por que a rua "
        "muda um pouco a cada manhã e decidir o destino das cartas mandadas ao passado."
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

MISSOES_C10: tuple[MissionScript, ...] = (ESTALAGEM, CORREIO)

for _missao in MISSOES_C10:
    CATALOG[_missao.id] = _missao
