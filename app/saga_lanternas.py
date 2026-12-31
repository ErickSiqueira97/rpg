"""Saga 14 — O Pacto das Lanternas Acesas (Plano de melhoria de 15/12, item 1c). Rank S, níveis 17 a 20.

Saga nova, sem peça planejada no mapeamento: sai de duas obras que rendem arco (Fase 5 do mapeamento; os nomes
delas ficam só em docs/referencias/mapeamento.json, em obras_par). Da primeira: uma criatura pequena e educada
oferece um desejo a jovens em troca de lutarem contra monstros, e os monstros são o que elas viram quando a
esperança acaba. Da segunda: uma vila industriosa derruba a floresta antiga para sobreviver, a senhora da vila
cuida dos doentes que ninguém quer, e o grande espírito da floresta pode ter a cabeça cortada.
Teste do disfarce: não há gato branco de olhos vermelhos, nem gema da alma, nem bruxas em labirintos, nem lobos
gigantes, nem deus cervo, nem javalis, nem cidade de ferro com mosquetes. Aqui o pacto é de tinta, as lanternas
queimam cor, os monstros são Desbotados, e o espírito da floresta é uma garça.

Fio com outras sagas: o que o personagem fez com o Véu no fim de O Avesso da Costura muda o Ato 1.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "pacto-das-lanternas-acesas"
_AVESSO = "avesso-da-costura"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- A Aquarela é um mundo pintado: as cores de tudo desbotam devagar com o tempo, e alguém precisa repintar. Há duzentos anos quem repinta é o Tinteiro, uma criatura pequena de tinta branca, educada e sem pressa, que vive no fundo do Poço de Tinta.
- O Tinteiro oferece a jovens um desejo, qualquer um, em troca de virarem Lanternas: guardiões que queimam a própria cor para lutar contra os Desbotados, sombras sem cor que atacam vilas e bosques. Cada Lanterna leva no peito uma lanterna de vidro com a cor que lhe resta.
- A verdade: os Desbotados são Lanternas cuja cor acabou. Quando uma Lanterna apaga, a cor que sobra escorre para o Poço de Tinta, e o Tinteiro a usa para repintar a Aquarela. Sem as Lanternas, a Aquarela desbota inteira em um ano. O Tinteiro não mente: só não conta.
- Na Vila do Pigmento, Dona Ocre Moenda mói as árvores do Bosque Desbotado para fazer pigmento. O pigmento é a única coisa que segura o desbotamento dos doentes, gente que perde a cor em vida, e Ocre abriga os doentes que nenhuma outra vila quer. Ela mesma está desbotando por dentro.
- No Bosque Desbotado vive a Garça Grande, espírito da floresta. A Garça foi uma Lanterna, Dona Íris Nanquim, que desejou que o bosque nunca morresse; o desejo a fez espírito, e ela se esqueceu de ser gente. Lina Nanquim, filha dela, foi criada pelas raposas de nanquim do bosque.
- Clara Vigília é a Lanterna mais velha da Vila. Desejou, anos atrás, que a irmã doente vivesse. A lanterna dela está quase apagada.
- Ocre quer a cabeça da Garça: a cor de um espírito, de uma vez, cura os doentes por uma geração. Mas o bosque morre junto.
- Nenhum final é limpo: quebrar o pacto liberta as Lanternas, mas a Aquarela desbota em um ano; um último desejo pode reescrever o pacto, mas o Tinteiro cobra o desejo de alguém; tomar o lugar do Tinteiro mantém a Aquarela pintada e faz do protagonista quem decide quem vira Lanterna.
"""

ELENCO = (
    ("clara", {"nome": "Clara Vigília", "papel": "a Lanterna mais velha da Vila do Pigmento", "grupo": "lanternas"}),
    ("lina", {"nome": "Lina Nanquim", "papel": "menina criada pelas raposas do bosque", "grupo": "bosque"}),
    ("ocre", {"nome": "Dona Ocre Moenda", "papel": "senhora da Vila do Pigmento", "grupo": "vila"}),
    ("tinteiro", {"nome": "o Tinteiro", "papel": "a criatura que oferece desejos", "grupo": "lanternas"}),
)

GRUPOS = (
    ("lanternas", "as Lanternas"),
    ("bosque", "o Bosque Desbotado"),
    ("vila", "a Vila do Pigmento"),
)

_TITULO = "O Pacto das Lanternas Acesas"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="lanternas-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: A lanterna que apaga",
    place="Vila do Pigmento, na Aquarela",
    objective=(
        "Um Desbotado arranca a cor da ponte da Vila do Pigmento, e a lanterna no peito de Clara Vigília mal acende. Segure a ponte com ela. Depois da luta, alguém vai oferecer um desejo, e desejo ali tem preço."
    ),
    beats=(
        "A Vila do Pigmento fica na beira de um bosque cinzento da Aquarela, entre moinhos que moem madeira e soltam pó colorido. As casas são pintadas de cores fortes, e o bosque em volta está quase sem cor nenhuma.",
        "Na ponte da vila, uma sombra sem cor, do tamanho de um homem, arranca a tinta das tábuas por onde passa. É um Desbotado.",
        "Clara Vigília, a Lanterna mais velha da vila, defende a ponte com uma lanterna de vidro no peito, de luz fraca, e evita olhar para o Desbotado de perto. Quando ele avança, ela aperta o bolso do casaco como quem segura alguma coisa que pode quebrar.",
        "O Desbotado da ponte avança sobre a vila. Pode ser enfrentado, segurado na luz da lanterna de Clara, ou levado de volta ao bosque por quem souber chamá-lo pelo nome que tinha.",
        "Depois da luta, uma criatura pequena de tinta branca, o Tinteiro, aparece no parapeito e oferece ao protagonista um desejo, qualquer um, em troca de virar Lanterna. O protagonista decide o destino da oferta do Tinteiro: aceitar o desejo, recusar a oferta, ou pedir o desejo para salvar a luz de Clara.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=17,
    final_enemy=("desbotado_da_ponte", "Desbotado da Ponte", 150, 20),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "necrotico"),
                       ("resistencias", ("necrotico",))),
    markers=(
        ("vilaAlcancada", "A Vila do Pigmento alcançada", "narrativo"),
        ("luzQueAcaba", "O que acontece quando a luz de uma Lanterna acaba descoberto", "narrativo"),
        ("desbotadoSuperado", "Desbotado da Ponte superado", "inimigo"),
        ("destinoDaOferta", "Destino da oferta do Tinteiro decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "baixo")),
    atores=(
        {
            "id": "clara",
            "perfil": "guarda",
            "nomePublico": "Clara Vigília, a Lanterna da ponte",
            "referencia": "Lanterna Clara",
            "nomeReal": "Clara, que já viu uma Lanterna virar Desbotado",
            "identidade": "viu com os próprios olhos a amiga de pacto apagar e virar Desbotado; sabe que o Desbotado da ponte tem o andar dela, e que a lanterna do próprio peito está no fim",
            "segredo": "guarda no bolso o vidro rachado da lanterna da amiga, sem cor nenhuma por dentro",
            "termos": ["lanterna apagando", "lanterna vira desbotado"],
            "locais": ["ponte da vila", "vila do pigmento", "moinho velho", "casa de clara"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "luzQueAcaba",
            "pistas": [
                {"id": "vidro", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "No bolso de Clara, o vidro rachado de uma lanterna igual à dela, sem cor nenhuma por dentro, com um nome riscado na tampa."},
                {"id": "andar", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "O Desbotado da ponte anda arrastando o pé esquerdo, como alguém que mancava em vida. Clara manca do mesmo jeito quando está cansada."},
                {"id": "nome", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "Clara chama o Desbotado de 'ela' e, por um instante, quase diz um nome antes de se calar."},
                {"id": "tinta", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Onde o Desbotado passou, a tinta das tábuas não sumiu: escorreu num fio fino, na direção do bosque e de um poço."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I na ponte da Vila do Pigmento, com os moinhos soltando pó colorido, o bosque cinzento em volta e "
        "uma sombra sem cor arrancando a tinta das tábuas enquanto Clara ergue a lanterna fraca. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = (
    {"se": {"outraSaga": (_AVESSO, "veu_descosturado")}, "efeitos": (
        {"tipo": "pista", "texto": "Você descosturou o Véu: reconhece na sombra sem cor o mesmo vazio do Avesso, de onde a cor escorre."},
    )},
    {"se": {"outraSaga": (_AVESSO, "veu_arrematado")}, "efeitos": (
        {"tipo": "nota", "texto": "Com o Véu arrematado, a Aquarela desbota mais devagar: o Tinteiro está mais paciente que de costume."},
    )},
)

MARCAS_ATO_1 = (
    {"id": "desejo_por_clara", "descricao": "Você pediu o desejo para salvar a luz de Clara.", "grupoExclusivo": "oferta",
     "texto": r"\b(para|por|salvar)\b.{0,30}\bclara\b",
     "reputacao": {"lanternas": 1}, "relacoes": {"clara": 3, "tinteiro": 1}},
    {"id": "oferta_recusada", "descricao": "Você recusou a oferta do Tinteiro.", "grupoExclusivo": "oferta",
     "texto": r"\b(recus\w*|n[aã]o aceit\w*|nego)\b",
     "reputacao": {"bosque": 1}, "relacoes": {"tinteiro": -1}},
    {"id": "desejo_aceito", "descricao": "Você aceitou o desejo e virou Lanterna.", "grupoExclusivo": "oferta",
     "texto": r"\b(aceit\w*|desej\w*)\b",
     "reputacao": {"lanternas": 2}, "relacoes": {"tinteiro": 2, "clara": -1}},
    {"id": "desbotado_levado", "descricao": "O Desbotado da Ponte foi superado sem ser desfeito.", "inimigoSuperado": "desbotado_da_ponte",
     "relacoes": {"clara": 1}},
    {"id": "desbotado_desfeito", "descricao": "O Desbotado da Ponte foi desfeito.", "inimigoCaido": "desbotado_da_ponte",
     "relacoes": {"clara": -1}},
    {"id": "clara_revelada", "descricao": "Clara contou que já viu uma Lanterna virar Desbotado.", "atorRevelado": "clara",
     "relacoes": {"clara": 1}},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="lanternas-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: O bosque desbotado",
    place="Bosque Desbotado, na Aquarela",
    objective=(
        "No Bosque Desbotado, uma menina criada pelas raposas ataca quem vem da Vila. Chegue perto dela sem ferir as raposas e pergunte quem é a Garça Grande. A Vila quer lenha; o bosque ainda respira."
    ),
    beats=(
        "O Bosque Desbotado é uma floresta antiga da Aquarela em que as árvores perderam quase toda a cor: troncos cinza, folhas brancas, musgo da cor de papel. Aqui e ali, uma flor ainda vermelha.",
        "Raposas de nanquim, pretas como tinta fresca, seguem você entre as árvores sem fazer barulho. No fundo do bosque, às vezes, passa uma garça enorme de penas coloridas.",
        "Lina Nanquim, uma menina de rosto pintado de preto que vive com as raposas, ataca quem vem da Vila e fala da Garça Grande como de alguém da família. Quando fala dela, fecha a mão sobre alguma coisa pendurada no pescoço, por baixo da roupa.",
        "A maior das raposas, a Raposa de Nanquim Grande, defende a menina e o bosque. Pode ser enfrentada, acalmada por Lina, ou distraída com tinta fresca, que as raposas bebem.",
        "O protagonista decide o destino do Bosque Desbotado: defender o bosque contra a Vila, negociar uma trégua entre o bosque e a Vila, ou deixar a Vila cortar a parte do bosque que já está morta.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=18,
    final_enemy=("raposa_de_nanquim", "Raposa de Nanquim Grande", 158, 20),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "perfurante"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("bosqueAlcancado", "O Bosque Desbotado alcançado", "narrativo"),
        ("garcaDeLina", "Quem é a Garça Grande para Lina descoberto", "narrativo"),
        ("raposaSuperada", "Raposa de Nanquim Grande superada", "inimigo"),
        ("destinoDoBosque", "Destino do Bosque Desbotado decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "total")),
    atores=(
        {
            "id": "lina",
            "perfil": "civil",
            "nomePublico": "Lina Nanquim, a menina das raposas",
            "referencia": "menina das raposas",
            "nomeReal": "Lina, filha da Garça Grande",
            "identidade": "é filha de Íris Nanquim, uma Lanterna que desejou que o bosque nunca morresse e virou a Garça Grande; a mãe esqueceu de ser gente, e Lina foi criada pelas raposas",
            "segredo": "usa no pescoço a tampa de uma lanterna de Lanterna, com o nome 'Íris' gravado, achada no ninho da Garça",
            "termos": ["garca e minha mae", "desejo da floresta"],
            "locais": ["toca das raposas", "bosque desbotado", "ninho da garca", "clareira branca"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "garcaDeLina",
            "pistas": [
                {"id": "tampa", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "No pescoço de Lina, a tampa de uma lanterna igual à de Clara, com um nome gravado: 'Íris'."},
                {"id": "olhos", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "Quando a Garça Grande passa ao longe, Lina para de lutar e olha para ela do jeito que uma criança olha para a mãe."},
                {"id": "mae", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "Lina diz que 'ela pediu para o bosque nunca morrer, e o bosque ficou com ela', e se cala."},
                {"id": "ninho", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "No ninho da Garça, entre gravetos, um avental de mulher desbotado e uma lanterna de vidro vazia."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II na entrada do Bosque Desbotado, com as árvores cinzentas, uma flor ainda vermelha no chão e "
        "raposas de nanquim olhando de longe. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "desejo_por_clara"}, "efeitos": (
        {"tipo": "elenco", "id": "clara", "nota": "anda ao lado do protagonista com a lanterna acesa de novo, sem saber o que o desejo vai custar"},
    )},
    {"se": {"marca": "desejo_aceito"}, "efeitos": (
        {"tipo": "nota", "texto": "O protagonista agora leva uma lanterna no peito: as raposas de nanquim sentem a cor dele de longe e rosnam."},
    )},
    {"se": {"marca": "desbotado_desfeito"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "raposa_de_nanquim", "vida": 4, "ataque": 0,
         "nota": "O Desbotado desfeito na ponte era alguém do bosque, e as raposas sabem."},
    )},
    {"se": {"marca": "clara_revelada"}, "efeitos": (
        {"tipo": "pista", "texto": "Clara contou que o fio de tinta dos Desbotados leva a um poço; no caminho, passa pelo ninho da Garça."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "bosque_cortado", "descricao": "A Vila pôde cortar a parte morta do bosque.", "grupoExclusivo": "bosque",
     "texto": r"\b(cort\w*|deix\w* a vila)\b",
     "reputacao": {"vila": 1, "bosque": -1}, "relacoes": {"lina": -2, "ocre": 1}},
    {"id": "bosque_em_tregua", "descricao": "O bosque e a Vila fizeram uma trégua.", "grupoExclusivo": "bosque",
     "texto": r"\b(tr[eé]gua|negoci\w*|acord\w*)\b",
     "reputacao": {"vila": 1, "bosque": 1}, "relacoes": {"lina": 1, "ocre": 1}},
    {"id": "bosque_defendido", "descricao": "Você defendeu o bosque contra a Vila.", "grupoExclusivo": "bosque",
     "texto": r"\b(defend\w*|proteg\w*)\b",
     "reputacao": {"bosque": 2, "vila": -1}, "relacoes": {"lina": 2, "ocre": -1}},
    {"id": "raposa_acalmada", "descricao": "A Raposa de Nanquim Grande foi superada sem morrer.", "inimigoSuperado": "raposa_de_nanquim",
     "relacoes": {"lina": 1}},
    {"id": "raposa_morta", "descricao": "A Raposa de Nanquim Grande morreu.", "inimigoCaido": "raposa_de_nanquim",
     "relacoes": {"lina": -2}},
    {"id": "lina_revelada", "descricao": "Lina contou que a Garça Grande é a mãe dela.", "atorRevelado": "lina",
     "relacoes": {"lina": 1}},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="lanternas-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: A moenda",
    place="Moenda do Pigmento, na Aquarela",
    objective=(
        "As rodas da Moenda do Pigmento moem o bosque dia e noite, e Dona Ocre não pede desculpas por isso. Toda noite ela desce sozinha a uma ala fechada, com um balde de pigmento. Siga o balde."
    ),
    beats=(
        "A Moenda do Pigmento é a maior construção da Vila: rodas de pedra que moem troncos do bosque e soltam pó de todas as cores. Os trabalhadores saem com a pele tingida até o cotovelo.",
        "Dona Ocre Moenda, a senhora da Vila, recebe você no alto da moenda. É firme e cansada, e não pede desculpas por moer o bosque.",
        "No fundo da moenda, Ocre mantém uma ala fechada onde entra sozinha, toda noite, com um balde de pigmento fresco. Ela não tira as luvas nem para comer, nem no calor das rodas.",
        "Quando alguém força a ala fechada, a Guarda da Moenda, um autômato de rodas de pedra e braços de pilão, desce para barrar. Pode ser enfrentada, parada no freio das rodas, ou mandada de volta pela palavra de Ocre.",
        "O protagonista decide o destino da moenda: parar a moenda de vez, deixar a moenda moer só madeira morta, ou ajudar Ocre a caçar a Garça Grande pela cor que cura.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=18,
    final_enemy=("guarda_da_moenda", "Guarda da Moenda", 164, 21),
    final_enemy_stats=(("ataque", 11), ("dado", 12), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "contundente"),
                       ("resistencias", ("perfurante",))),
    markers=(
        ("moendaAlcancada", "A Moenda do Pigmento alcançada", "narrativo"),
        ("pigmentoQueCura", "Para que Ocre usa o pigmento descoberto", "narrativo"),
        ("guardaSuperada", "Guarda da Moenda superada", "inimigo"),
        ("destinoDaMoenda", "Destino da moenda decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "ocre",
            "perfil": "guarda",
            "nomePublico": "Dona Ocre Moenda, a senhora da Vila",
            "referencia": "Dona Ocre",
            "nomeReal": "Ocre, que cura os desbotados com o bosque",
            "identidade": "abriga na ala fechada os doentes de desbotamento que nenhuma outra vila quer, e o pigmento do bosque é o único remédio que segura a cor deles; ela mesma está desbotando por dentro",
            "segredo": "por baixo das luvas, as mãos de Ocre estão brancas como papel até o pulso",
            "termos": ["remedio de pigmento", "ocre desbotando"],
            "locais": ["ala fechada", "moenda do pigmento", "alto da moenda", "rodas de pedra"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "pigmentoQueCura",
            "pistas": [
                {"id": "maos", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "Por baixo das luvas de Ocre, as mãos estão brancas como papel até o pulso, sem cor nenhuma."},
                {"id": "balde", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "O balde que Ocre leva para a ala fechada volta vazio, e as paredes da ala têm marcas de mãos coloridas, de muita gente."},
                {"id": "doentes", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "Ocre diz que 'ninguém quer gente que perde a cor', e que a madeira do bosque é 'o que eles têm'."},
                {"id": "ala", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Pela fresta da ala fechada, camas em fila e gente meio desbotada, pintada de pigmento fresco do pescoço para baixo."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III no pátio da Moenda do Pigmento, com as rodas de pedra girando, pó de todas as cores no ar e Dona "
        "Ocre Moenda olhando do alto. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "bosque_defendido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "guarda_da_moenda", "vida": 4, "ataque": 1,
         "nota": "A Vila soube que o protagonista defendeu o bosque contra ela: a Guarda da Moenda está avisada."},
    )},
    {"se": {"marca": "bosque_em_tregua"}, "efeitos": (
        {"tipo": "elenco", "id": "lina", "nota": "veio à Vila pela primeira vez, sem pintura no rosto, para conferir a trégua"},
    )},
    {"se": {"marca": "lina_revelada"}, "efeitos": (
        {"tipo": "pista", "texto": "Lina contou que a Vila só começou a moer o bosque inteiro depois que a gente começou a desbotar."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "garca_cacada", "descricao": "Você aceitou ajudar Ocre a caçar a Garça.", "grupoExclusivo": "moenda",
     "texto": r"\b(ca[cç]\w*|ajud\w* (dona )?ocre)\b",
     "reputacao": {"vila": 2, "bosque": -2}, "relacoes": {"ocre": 2, "lina": -3}},
    {"id": "moenda_madeira_morta", "descricao": "A moenda passou a moer só madeira morta.", "grupoExclusivo": "moenda",
     "texto": r"\b(madeira morta|s[oó] (a )?morta|s[oó] o que morreu)\b",
     "reputacao": {"vila": 1, "bosque": 1}, "relacoes": {"ocre": 1, "lina": 1}},
    {"id": "moenda_parada", "descricao": "A moenda foi parada de vez.", "grupoExclusivo": "moenda",
     "texto": r"\b(par\w*|fech\w*)\b",
     "reputacao": {"bosque": 2, "vila": -2}, "relacoes": {"ocre": -2, "lina": 1}},
    {"id": "guarda_freada", "descricao": "A Guarda da Moenda foi superada sem ser quebrada.", "inimigoSuperado": "guarda_da_moenda"},
    {"id": "guarda_quebrada", "descricao": "A Guarda da Moenda foi quebrada.", "inimigoCaido": "guarda_da_moenda",
     "relacoes": {"ocre": -1}},
    {"id": "ocre_revelada", "descricao": "Ocre mostrou que cura os desbotados com o pigmento e que está desbotando também.", "atorRevelado": "ocre",
     "relacoes": {"ocre": 1}},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="lanternas-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: A luz de Clara",
    place="Arquivo das Lanternas, na Aquarela",
    objective=(
        "A luz de Clara acabou, e o que se levantou no lugar dela anda pelo Arquivo das Lanternas, esvaziando vidro por vidro. O velho arquivista anota cada um que apaga. Faça-o dizer para onde vai a cor."
    ),
    beats=(
        "O Arquivo das Lanternas é uma torre de prateleiras na Aquarela onde cada Lanterna tem um vidro com o nome e o desejo dela. Muitos vidros estão vazios.",
        "Na noite em que você chega, a lanterna de Clara apaga. O que se levanta no lugar dela é a Clara Desbotada: o corpo de Clara, sem cor nenhuma, de lanterna escura no peito.",
        "O arquivista das Lanternas, um velho de óculos tingidos, anota num livro grosso cada vidro que esvazia e sabe para onde a cor vai. Quando alguém chega perto do livro, ele cobre a última página com a mão aberta.",
        "A Clara Desbotada anda entre as prateleiras arrancando a cor dos vidros. Pode ser enfrentada, segurada na luz de outra lanterna, ou chamada pelo desejo que ela fez pela irmã.",
        "O protagonista decide o destino de Clara: devolver a cor de Clara com um desejo, apagar de vez a lanterna dela para ela descansar, ou guardar Clara presa no arquivo até achar uma cura.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=19,
    final_enemy=("clara_desbotada", "Clara Desbotada", 170, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "necrotico"),
                       ("resistencias", ("necrotico",))),
    markers=(
        ("arquivoAlcancado", "O Arquivo das Lanternas alcançado", "narrativo"),
        ("corDasLanternas", "Para onde vai a cor das Lanternas descoberto", "narrativo"),
        ("claraSuperada", "Clara Desbotada superada", "inimigo"),
        ("destinoDeClara", "Destino de Clara decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "baixo")),
    atores=(
        {
            "id": "arquivista",
            "perfil": "civil",
            "nomePublico": "o arquivista de óculos tingidos",
            "referencia": "arquivista das Lanternas",
            "nomeReal": "Mestre Gualter Sépia, que sabe para onde a cor vai",
            "identidade": "anota há cinquenta anos cada lanterna que apaga e sabe que a cor que sobra escorre para o Poço de Tinta, onde o Tinteiro a usa para repintar a Aquarela; sem as Lanternas, o mundo desbota em um ano",
            "segredo": "o livro grosso dele tem, na última página, a conta do Tinteiro: quantas Lanternas por ano a Aquarela gasta para continuar pintada",
            "termos": ["cor das lanternas", "pinta a aquarela"],
            "locais": ["mesa do arquivista", "arquivo das lanternas", "prateleiras de vidro", "escada do arquivo"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "corDasLanternas",
            "pistas": [
                {"id": "livro", "metodo": "investigar", "cd": 20, "peso": 2,
                 "texto": "Na última página do livro do arquivista, uma conta: 'doze Lanternas por ano para a Aquarela não desbotar'."},
                {"id": "vidros", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "Os vidros vazios têm, no fundo, um fio de tinta seca que sai por um furo e desce pela parede, na direção de um poço."},
                {"id": "tinteiro", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "O arquivista diz que o Tinteiro 'nunca mentiu para ninguém', e que isso é pior do que se tivesse mentido."},
                {"id": "pintura", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "Pela janela do arquivo, a encosta lá fora ganha um pouco de verde no mesmo instante em que a lanterna de Clara apaga."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV no Arquivo das Lanternas, entre as prateleiras de vidros com nomes, na noite em que a lanterna de "
        "Clara apaga e alguma coisa sem cor se levanta no lugar dela. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "desejo_por_clara"}, "efeitos": (
        {"tipo": "nota", "texto": "O desejo pela luz de Clara foi cumprido ao pé da letra: a luz voltou, e queimou duas vezes mais depressa."},
    )},
    {"se": {"marca": "ocre_revelada"}, "efeitos": (
        {"tipo": "pista", "texto": "Ocre contou que os doentes de desbotamento começaram no mesmo ano em que o Tinteiro passou a pedir mais Lanternas."},
    )},
    {"se": {"marca": "moenda_parada"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "clara_desbotada", "vida": 4, "ataque": 1,
         "nota": "Sem pigmento da moenda, a Vila desbota mais depressa, e a Clara Desbotada fica mais forte com a cor que escorre."},
    )},
)

MARCAS_ATO_4 = (
    {"id": "clara_guardada", "descricao": "Clara foi guardada presa no arquivo até achar uma cura.", "grupoExclusivo": "clara",
     "texto": r"\b(guard\w*|pres\w*|prend\w*)\b",
     "reputacao": {"lanternas": 1}, "relacoes": {"clara": 1}},
    {"id": "clara_descansa", "descricao": "A lanterna de Clara foi apagada de vez para ela descansar.", "grupoExclusivo": "clara",
     "texto": r"\b(apag\w*|descans\w*)\b",
     "reputacao": {"bosque": 1}, "relacoes": {"clara": 2, "tinteiro": -1}},
    {"id": "clara_com_cor", "descricao": "A cor de Clara foi devolvida com um desejo.", "grupoExclusivo": "clara",
     "texto": r"\b(devolv\w*|desej\w*)\b",
     "reputacao": {"lanternas": 2}, "relacoes": {"clara": 3, "tinteiro": 2}},
    {"id": "clara_segurada", "descricao": "A Clara Desbotada foi superada sem ser desfeita.", "inimigoSuperado": "clara_desbotada",
     "relacoes": {"clara": 1}},
    {"id": "clara_desfeita", "descricao": "A Clara Desbotada foi desfeita.", "inimigoCaido": "clara_desbotada",
     "relacoes": {"clara": -3, "lina": -1}},
    {"id": "arquivista_contou", "descricao": "O arquivista contou que a cor das Lanternas repinta a Aquarela.", "atorRevelado": "arquivista"},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="lanternas-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: A Garça Grande",
    place="Lago da Garça, no fundo do Bosque Desbotado, na Aquarela",
    objective=(
        "No Lago da Garça, os caçadores de Ocre fecham o cerco, e a Garça Grande, ferida, ataca quem chega. Chegue a ela antes das lanças. A cabeça dela cura uma geração de doentes e mata o bosque inteiro."
    ),
    beats=(
        "O Lago da Garça é o último lugar colorido do Bosque Desbotado: água verde, juncos amarelos, flores de todas as cores. No meio, de pé numa pedra, a Garça Grande, do tamanho de uma casa, com penas que mudam de cor.",
        "Os caçadores da Vila cercam o lago com redes e lanças. Eles querem a cabeça da Garça: a cor de um espírito, de uma vez, cura os doentes por uma geração.",
        "Uma caçadora velha da Vila, de cicatriz de pena no rosto, comanda o cerco e já esteve neste lago antes, há muito tempo. Quando a Garça grita, a mão dela vai à bolsa do cinto e fica lá.",
        "A Garça Grande, ferida e assustada, ataca todos, os caçadores e você. Pode ser enfrentada, acalmada por Lina chamando o nome de gente dela, ou cansada até pousar.",
        "O protagonista decide o destino da Garça Grande: proteger a Garça dos caçadores, deixar Ocre levar a cor da Garça para os doentes, ou entregar a Garça a Lina para ela tentar trazer a mãe de volta.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=19,
    final_enemy=("garca_grande", "Garça Grande", 178, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 2), ("danoMod", 7), ("tipoDano", "radiante"),
                       ("resistencias", ("radiante", "psiquico"))),
    markers=(
        ("lagoAlcancado", "O Lago da Garça alcançado", "narrativo"),
        ("precoDaGarca", "O que acontece se a Garça morrer descoberto", "narrativo"),
        ("garcaSuperada", "Garça Grande superada", "inimigo"),
        ("destinoDaGarca", "Destino da Garça Grande decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "cacadora",
            "perfil": "guarda",
            "nomePublico": "caçadora velha de cicatriz de pena",
            "referencia": "caçadora velha",
            "nomeReal": "Benta Junco, que já cortou a cabeça de um espírito",
            "identidade": "há quarenta anos ajudou a cortar a cabeça do espírito de outro bosque da Aquarela; a cor curou uma vila por uma geração, e o bosque inteiro morreu em uma semana, junto com as raposas",
            "segredo": "guarda na bolsa uma pena de outro espírito, já sem cor, e nunca conseguiu jogar fora",
            "termos": ["outro espirito", "bosque morreu"],
            "locais": ["margem do lago", "lago da garca", "juncos amarelos", "pedra da garca"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "precoDaGarca",
            "pistas": [
                {"id": "pena", "metodo": "investigar", "cd": 20, "peso": 2,
                 "texto": "Na bolsa da caçadora, uma pena enorme, branca e seca, de um espírito que não é a Garça."},
                {"id": "cicatriz", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "A cicatriz no rosto da caçadora tem a forma de uma pena, e ela toca nela toda vez que a Garça grita."},
                {"id": "historia", "metodo": "conversar", "cd": 20, "peso": 1,
                 "texto": "A caçadora diz que 'a cor cura uma geração e o bosque morre numa semana', como quem já viu."},
                {"id": "margem", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "Nas margens do lago, raposas de nanquim deitadas em roda, fracas, perdendo a tinta: o bosque já sente a Garça ferida."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V na beira do Lago da Garça, com a água verde, os juncos amarelos, os caçadores de redes em volta e a "
        "Garça Grande de pé na pedra do meio, ferida. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "garca_cacada"}, "efeitos": (
        {"tipo": "elenco", "id": "ocre", "nota": "comanda os caçadores ao lado do protagonista, de mãos brancas até o cotovelo"},
    )},
    {"se": {"marca": "lina_revelada"}, "efeitos": (
        {"tipo": "elenco", "id": "lina", "nota": "corre para a beira do lago chamando a Garça pelo nome de gente: Íris"},
    )},
    {"se": {"marca": "raposa_morta"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "garca_grande", "vida": 6, "ataque": 1,
         "nota": "A Garça sentiu a raposa grande morrer no bosque e não confia em mais ninguém."},
    )},
    {"se": {"marca": "arquivista_contou"}, "efeitos": (
        {"tipo": "pista", "texto": "O livro do arquivista diz que a Garça foi uma Lanterna: a cor dela, se ela morrer, vai inteira para o Poço de Tinta."},
    )},
)

MARCAS_ATO_5 = (
    {"id": "garca_com_lina", "descricao": "A Garça foi entregue a Lina para ela tentar trazer a mãe de volta.", "grupoExclusivo": "garca",
     "texto": r"\b(entreg\w*|lina)\b",
     "reputacao": {"bosque": 2}, "relacoes": {"lina": 3}},
    {"id": "garca_para_ocre", "descricao": "Ocre levou a cor da Garça para os doentes.", "grupoExclusivo": "garca",
     "texto": r"\b(deix\w* (dona )?ocre|lev\w* a cor|doentes)\b",
     "reputacao": {"vila": 2, "bosque": -3}, "relacoes": {"ocre": 2, "lina": -3}},
    {"id": "garca_protegida", "descricao": "Você protegeu a Garça dos caçadores.", "grupoExclusivo": "garca",
     "texto": r"\b(proteg\w*|defend\w*)\b",
     "reputacao": {"bosque": 2, "vila": -1}, "relacoes": {"lina": 1, "ocre": -1}},
    {"id": "garca_pousou", "descricao": "A Garça Grande foi superada sem morrer.", "inimigoSuperado": "garca_grande",
     "relacoes": {"lina": 1}},
    {"id": "garca_morta", "descricao": "A Garça Grande morreu no lago.", "inimigoCaido": "garca_grande",
     "reputacao": {"bosque": -3}, "relacoes": {"lina": -3}},
    {"id": "cacadora_contou", "descricao": "A caçadora contou que já viu um bosque morrer pela cabeça de um espírito.", "atorRevelado": "cacadora"},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="lanternas-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: O último desejo",
    place="Fundo do Poço de Tinta, na Aquarela",
    objective=(
        "No fundo do Poço de Tinta, o Tinteiro explica sem mentir por que a Aquarela precisa das Lanternas e oferece a você um último desejo. Ouça a conta inteira antes de responder: ele nunca errou uma."
    ),
    beats=(
        "O fundo do Poço de Tinta é uma caverna redonda cheia de tinta de todas as cores, que sobe pelas paredes em fios e sai pelo alto para repintar o mundo. No meio, numa ilha de papel, está o Tinteiro: pequeno, branco, educado.",
        "O Tinteiro explica tudo, sem mentir: a Aquarela desbota sozinha; a cor das Lanternas a repinta; sem elas, o mundo some em um ano. Ele não sente prazer nisso. Só faz a conta.",
        "Quem veio junto até o fundo espera para ver o que você vai fazer. Se Lina e Ocre estiverem ali, as duas se olham como quem também tem uma conta a fazer.",
        "O Tinteiro, quando ameaçado, se espalha pela tinta da caverna inteira e ataca de todos os lados. Pode ser enfrentado, convencido de que existe outra conta, ou distraído pela cor de uma lanterna oferecida.",
        "O protagonista decide o destino do pacto das Lanternas: quebrar o pacto e libertar as Lanternas, fazer um último desejo que reescreve as regras do pacto, ou tomar o lugar do Tinteiro no fundo do Poço.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=20,
    final_enemy=("tinteiro", "o Tinteiro", 190, 22),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 3), ("danoMod", 6), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico", "necrotico"))),
    markers=(
        ("pocoAlcancado", "O fundo do Poço de Tinta alcançado", "narrativo"),
        ("contaDoTinteiro", "A conta do Tinteiro sobre a Aquarela ouvida", "narrativo"),
        ("tinteiroSuperado", "O Tinteiro superado", "inimigo"),
        ("destinoDoPacto", "Destino do pacto das Lanternas decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    abertura=(
        "Abra o Ato VI no fundo do Poço de Tinta, com a tinta de todas as cores subindo pelas paredes e o Tinteiro, "
        "pequeno e branco, esperando numa ilha de papel. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "O Tinteiro chega mais forte: "

ENTRADA_ATO_6 = (
    {"se": {"marca": "garca_morta"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "tinteiro", "vida": 6, "ataque": 1,
         "nota": _ESCALA + "a cor inteira da Garça morta escorreu para o Poço, e ele nunca teve tanta tinta."},)},
    {"se": {"marca": "garca_para_ocre"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "tinteiro", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "o bosque está morrendo, e a cor dele escorre toda para o Poço."},)},
    {"se": {"marca": "clara_desfeita"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "tinteiro", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "a última cor de Clara foi para o Poço quando ela se desfez."},)},
    # Quem salvou a Garça para a filha e ouviu o arquivista pode acabar a luta na palavra.
    {"se": {"todas": ({"marca": "garca_com_lina"}, {"marca": "arquivista_contou"})}, "efeitos": (
        {"tipo": "nota", "texto": "Com a Garça viva ao lado de Lina e a conta do arquivista na mão, o Tinteiro pode aceitar outra conta sem luta (Persuasão)."},
        {"tipo": "elenco", "id": "lina", "nota": "trouxe a mãe até o Poço: a Garça pousa na beira da tinta e olha o Tinteiro de cima"},
    )},
    {"se": {"marca": "clara_descansa"}, "efeitos": (
        {"tipo": "nota", "texto": "O vidro de Clara, apagado e em paz, pesa no bolso do protagonista: o Tinteiro o reconhece e baixa a voz."},
    )},
)

MARCAS_ATO_6 = (
    {"id": "lugar_do_tinteiro", "descricao": "Você tomou o lugar do Tinteiro no fundo do Poço.", "grupoExclusivo": "pacto",
     "texto": r"\b(tom\w* o lugar|assum\w*|fic\w* no lugar)\b",
     "reputacao": {"lanternas": 1, "vila": 1}, "relacoes": {"tinteiro": 2, "lina": -1}},
    {"id": "pacto_reescrito", "descricao": "Um último desejo reescreveu as regras do pacto.", "grupoExclusivo": "pacto",
     "texto": r"\b(reescrev\w*|[uú]ltimo desejo|novas regras)\b",
     "reputacao": {"lanternas": 2, "bosque": 1}, "relacoes": {"tinteiro": 1, "lina": 1, "ocre": 1}},
    {"id": "pacto_quebrado", "descricao": "O pacto foi quebrado, e as Lanternas ficaram livres.", "grupoExclusivo": "pacto",
     "texto": r"\b(quebr\w*|romp\w*|libert\w*)\b",
     "reputacao": {"lanternas": 2, "vila": -1}, "relacoes": {"tinteiro": -3}},
    {"id": "tinteiro_convencido", "descricao": "O Tinteiro foi superado sem se desfazer.", "inimigoSuperado": "tinteiro"},
    {"id": "tinteiro_desfeito", "descricao": "O Tinteiro se desfez na tinta do Poço.", "inimigoCaido": "tinteiro",
     "reputacao": {"vila": -1}},
)

LANTERNAS = Saga(
    id=SAGA_ID,
    arco_origem=(),
    titulo=_TITULO,
    genero="Pacto de desejos, floresta contra vila e uma conta que ninguém quer fazer",
    premissa=(
        "Na Aquarela, um mundo pintado que desbota sozinho, jovens viram Lanternas em troca de um desejo e queimam a "
        "própria cor contra sombras sem cor. Numa vila que mói o bosque antigo para curar os doentes, a Lanterna mais "
        "velha está apagando. Você vai decidir o que fazer com o pacto quando souber para onde vai a cor."
    ),
    lore=LORE,
    atos=(
        Ato(1, "A lanterna que apaga", "Apresentar as Lanternas, os Desbotados e o pacto.",
            "Um Desbotado atacou a ponte, e a Lanterna que a defende está apagando.",
            "Os Desbotados são Lanternas cuja luz acabou.",
            "As cores da Vila do Pigmento ficam um tom mais fracas, todas ao mesmo tempo.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1, elenco=("clara",)),
        Ato(2, "O bosque desbotado", "Mostrar o outro lado da guerra.",
            "O fio de tinta leva a um bosque defendido por uma menina das raposas.",
            "A Garça Grande, espírito do bosque, é a mãe da menina e foi uma Lanterna.",
            "As raposas de nanquim saem do bosque pela primeira vez e rondam a Vila à noite.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2),
        Ato(3, "A moenda", "Tirar o vilão fácil da história.",
            "A senhora da Vila mói o bosque e esconde uma ala fechada.",
            "O pigmento do bosque é o único remédio de quem desbota, e Ocre desbota também.",
            "A moenda da Vila muda de ritmo, e o pó colorido no ar fica mais ralo ou mais grosso.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3),
        Ato(4, "A luz de Clara", "Cobrar o preço do pacto de alguém querido.",
            "A luz de Clara acaba, e o que sobra dela anda pelo arquivo.",
            "A cor das Lanternas que apagam repinta a Aquarela.",
            "Uma encosta inteira da Aquarela ganha cor numa noite, e ninguém sabe por quê.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4),
        Ato(5, "A Garça Grande", "Pôr a floresta e os doentes na mesma balança.",
            "Os caçadores da Vila cercam a Garça no último lago colorido.",
            "A cor de um espírito cura uma geração, e o bosque dele morre em uma semana.",
            "O Bosque Desbotado prende a respiração, e todas as flores fecham ao mesmo tempo.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5),
        Ato(6, "O último desejo", "Clímax e decisão moral.",
            "No fundo do Poço de Tinta, o Tinteiro faz a conta e oferece um último desejo.",
            "O Tinteiro nunca mentiu: a Aquarela só existe porque alguém paga com a própria cor.",
            "A Aquarela inteira sente o destino do pacto: por um instante, todas as cores do mundo tremem.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="S",
)
