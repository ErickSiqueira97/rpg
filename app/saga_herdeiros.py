"""Saga 10 — Os Herdeiros do Inverno Parado (Fase 4 do mapeamento das Referências). Rank C, níveis 5 a 8.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
os filhos de grandes antigos que crescem num abrigo à parte, um deles acusado de roubar o objeto de poder de um
pai, a jornada para devolvê-lo antes da guerra e o amigo que trai por inveja (arco L03); e a passagem escondida
para uma terra presa num inverno sem fim, governada por uma rainha branca que transforma gente em estátua (arco
L05). Teste do disfarce: não há deuses do Olimpo, nem acampamento, nem raio roubado, nem guarda-roupa, nem leão
que se sacrifica, nem doce encantado. Aqui o objeto é uma brasa de forja, a passagem é a boca de um forno que
alguém apagou de propósito, e a Regente é irmã da mestra dos herdeiros.

Fio com outras sagas: o Inverno Parado é o primeiro sopro do Inverno sem Data de A Coroa de Ferrugem, e o que o
personagem faz com a brasa muda a entrada do Passo da Geada naquela saga. O que ele fez em Urdume muda o Ato 2.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "herdeiros-do-inverno-parado"
_URDUME = "cerco-de-urdume"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- No Gume, os antigos Mestres-Forjadores fizeram os portões, as pontes e as espadas do reino. Os filhos e netos deles crescem na Casa dos Herdeiros, uma forja-escola nas montanhas, sob Dona Ferrenha Estanho. Cada herdeiro carrega a marca da linhagem na palma: uma queimadura em forma de bigorna que esquenta perto de metal mal forjado.
- O coração da Casa é a Brasa que Não Esfria, guardada na Forja-Mãe. Enquanto ela queima, os fornos do Gume acendem sozinhos de manhã. Sem ela, o reino esfria e o ferro fica quebradiço.
- Há vinte anos, Dona Ferrenha apagou de propósito o Forno Velho de Valcinzel para trancar do outro lado a irmã, Albina, que queria a Brasa para si. O forno apagado virou uma passagem: do outro lado ficou o Vale Parado, onde o tempo não anda e o inverno não acaba. Albina se fez Regente de lá e vive com frio por dentro desde então.
- O inverno do Vale Parado é o primeiro sopro do Inverno sem Data: a neve tem cinza, pedaços de calendário e sinos de um mundo que já acabou. A Regente aprendeu a moldar essa neve em guardas.
- Cássio Rebite, herdeiro brilhante e invejoso, roubou a Brasa e a levou pela boca do forno. A Regente prometeu fazer dele o Mestre de todas as forjas do Gume. Ele deixou pó de rebite na bigorna de Lúcio Bigorna para que a culpa caísse nele.
- Lúcio Bigorna é o herdeiro teimoso acusado do roubo. Íris Têmpera, herdeira que lida com o gelo, viu Cássio na forja naquela noite e não contou, porque ele é o melhor amigo dela.
- A Regente engoliu a Brasa: ela queima no peito dela e é a única coisa que a mantém viva. Tirar a Brasa a congela; deixá-la mantém o Gume esfriando.
- Nenhum final é limpo: devolver a Brasa à Forja-Mãe congela a Regente e descongela o Vale de uma vez, e o degelo inunda as aldeias de baixo; dividir a Brasa entre as irmãs acende os dois lados, mas o Gume fica mais fraco contra o Inverno sem Data; deixar a Brasa com Albina e reacender o forno de Valcinzel liga os dois vales e põe a Regente perto demais da Casa.
"""

ELENCO = (
    ("lucio", {"nome": "Lúcio Bigorna", "papel": "herdeiro acusado de roubar a Brasa", "grupo": "herdeiros"}),
    ("ferrenha", {"nome": "Dona Ferrenha Estanho", "papel": "mestra da Casa dos Herdeiros", "grupo": "herdeiros"}),
    ("iris", {"nome": "Íris Têmpera", "papel": "herdeira que lida com o gelo", "grupo": "herdeiros"}),
    ("cassio", {"nome": "Cássio Rebite", "papel": "herdeiro brilhante e invejoso", "grupo": "herdeiros"}),
    ("albina", {"nome": "Albina Frieza", "papel": "Regente do Vale Parado", "grupo": "regencia"}),
)

GRUPOS = (
    ("herdeiros", "a Casa dos Herdeiros"),
    ("vale", "o povo do Vale Parado"),
    ("regencia", "a Regência Branca"),
)

_TITULO = "Os Herdeiros do Inverno Parado"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="herdeiros-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: A brasa roubada",
    place="Casa dos Herdeiros, nas montanhas do Gume",
    objective=(
        "Nenhum forno do Gume acendeu sozinho esta manhã: a Brasa que Não Esfria sumiu, e havia pó de rebite na bigorna de Lúcio Bigorna. Escute os herdeiros um por um. Alguém viu o ladrão e ficou calado."
    ),
    beats=(
        "A Casa dos Herdeiros é uma forja-escola nas montanhas do Gume, onde os filhos dos antigos Mestres-Forjadores aprendem o ofício. Nesta manhã, nenhum forno do reino acendeu sozinho: a Brasa que Não Esfria sumiu da Forja-Mãe.",
        "Dona Ferrenha Estanho reúne os herdeiros no pátio. Na bigorna de Lúcio Bigorna acharam pó de rebite da Forja-Mãe, e Lúcio jura que não foi ele. Cássio Rebite, o herdeiro mais brilhante da Casa, pede calma e um julgamento justo.",
        "Íris Têmpera, herdeira que lida com o gelo, evita olhar para os amigos e sabe mais do que diz. Mantém a mão fechada dentro do bolso do avental o tempo todo.",
        "Sem a Brasa, os Lobos de Limalha, matilhas de pó de ferro que se juntam com o frio, descem da montanha e cercam a Casa. Pode ser enfrentada, espantada com fogo de forja ou guiada para longe pela trilha das minas.",
        "O protagonista decide o destino da acusação contra Lúcio: defendê-lo diante da Casa, entregá-lo para ser julgado, ou fugir com ele atrás da Brasa.",
    ),
    span="cerca de 12 turnos",
    recommended_level=5,
    final_enemy=("lobo_de_limalha", "Lobo de Limalha", 30, 14),
    final_enemy_stats=(("ataque", 5), ("dado", 8), ("qtdDados", 1), ("danoMod", 3), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("casaConhecida", "A Casa dos Herdeiros conhecida", "narrativo"),
        ("testemunhaIdentificada", "Quem viu o ladrão da Brasa descoberto", "narrativo"),
        ("loboSuperado", "Lobo de Limalha superado", "inimigo"),
        ("destinoDaAcusacao", "Destino da acusação contra Lúcio decidido", "final"),
    ),
    marcos_extras=(
        ("casaConhecida", {"pericia": "investigacao"}),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "iris",
            "perfil": "civil",
            "nomePublico": "Íris Têmpera, de luvas sempre frias",
            "referencia": "herdeira Íris",
            "nomeReal": "Íris, que viu o ladrão e se calou",
            "identidade": "viu Cássio sair da Forja-Mãe na noite do roubo com uma luz no bolso e não contou, porque ele é o melhor amigo dela",
            "segredo": "guarda no avental um rebite da porta da Forja-Mãe que caiu do bolso de Cássio",
            "termos": ["viu o ladrao", "rebite da porta"],
            "locais": ["patio", "forja-mae", "dormitorio dos herdeiros", "bigorna de lucio"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "testemunhaIdentificada",
            "pistas": [
                {"id": "rebite", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "No avental de Íris, um rebite quente da porta da Forja-Mãe, ainda com o brilho da Brasa."},
                {"id": "olhar", "metodo": "observar", "cd": 14, "peso": 1,
                 "texto": "Quando Cássio fala em julgamento justo, Íris aperta as luvas frias até os nós dos dedos ficarem brancos."},
                {"id": "noite", "metodo": "conversar", "cd": 15, "peso": 1,
                 "texto": "Perguntada onde estava na noite do roubo, Íris diz 'acordada' e depois 'quer dizer, dormindo'."},
                {"id": "po", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "O pó de rebite na bigorna de Lúcio foi espalhado por cima da fuligem: alguém o pôs lá depois."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I no pátio da Casa dos Herdeiros, numa manhã em que nenhum forno do Gume acendeu, com Dona Ferrenha "
        "Estanho diante da Forja-Mãe vazia e Lúcio Bigorna de punhos fechados. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = ()

MARCAS_ATO_1 = (
    {"id": "lucio_defendido", "descricao": "Você defendeu Lúcio diante da Casa.", "grupoExclusivo": "acusacao",
     "texto": r"\b(defend\w*|protej\w*|inocen\w*)\b",
     "reputacao": {"herdeiros": 1}, "relacoes": {"lucio": 2, "cassio": -1}},
    {"id": "lucio_fugiu_junto", "descricao": "Você fugiu com Lúcio atrás da Brasa.", "grupoExclusivo": "acusacao",
     "texto": r"\b(fug\w*|sai\w*|part\w*)\b.{0,40}\b(lucio|ele|brasa)\b",
     "reputacao": {"herdeiros": -1}, "relacoes": {"lucio": 3, "ferrenha": -1}},
    {"id": "lucio_entregue", "descricao": "Lúcio foi entregue para ser julgado pela Casa.", "grupoExclusivo": "acusacao",
     "texto": r"\b(entreg\w*|julg\w*|prend\w*)\b",
     "reputacao": {"herdeiros": 1}, "relacoes": {"lucio": -2, "ferrenha": 1}},
    {"id": "lobos_espantados", "descricao": "Os Lobos de Limalha foram superados sem morrer.", "inimigoSuperado": "lobo_de_limalha"},
    {"id": "lobos_mortos", "descricao": "Os Lobos de Limalha foram destruídos.", "inimigoCaido": "lobo_de_limalha"},
    {"id": "iris_revelada", "descricao": "Íris contou que viu o ladrão na noite do roubo.", "atorRevelado": "iris",
     "relacoes": {"iris": 1}},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="herdeiros-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: O forno apagado",
    place="Forno Velho de Valcinzel, no Gume",
    objective=(
        "O rastro da Brasa termina no Forno Velho de Valcinzel, apagado há vinte anos, que sopra neve pela boca. Um forneiro varre a frente dele todo dia e jura que ele se apagou sozinho. Os corvos dos telhados sabem que não."
    ),
    beats=(
        "Valcinzel é uma aldeia de ferreiros abandonada no fundo de um vale do Gume. No meio dela fica o Forno Velho, do tamanho de uma capela, apagado há vinte anos. Da boca do forno sai um vento frio que não devia existir.",
        "Corvos de Estanho pousam nos telhados e olham tudo. Contam tudo o que veem a alguém do outro lado do forno, menos uma coisa.",
        "Um forneiro velho que nunca saiu de Valcinzel varre a frente do forno todo dia e jura que ele se apagou sozinho. Não larga a vassoura nem quando se senta.",
        "O maior dos Corvos de Estanho, de bico de rebite, guarda a boca do forno e chama a revoada. Pode ser enfrentado, enganado com um recado falso para a Regente, ou desligado pela chave de corda que tem nas costas.",
        "O protagonista decide o destino da boca do forno: atravessar e deixá-la aberta para voltar, lacrá-la atrás do grupo, ou deixar um vigia da Casa do lado de cá.",
    ),
    span="cerca de 12 turnos",
    recommended_level=6,
    final_enemy=("corvo_de_estanho", "Corvo de Estanho", 36, 15),
    final_enemy_stats=(("ataque", 6), ("dado", 6), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "perfurante")),
    markers=(
        ("valcinzelAlcancada", "A aldeia de Valcinzel alcançada", "narrativo"),
        ("quemApagouDescoberto", "Quem apagou o Forno Velho descoberto", "narrativo"),
        ("corvoSuperado", "Corvo de Estanho superado", "inimigo"),
        ("destinoDaBocaDoForno", "Destino da boca do Forno Velho decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "baixo")),
    atores=(
        {
            "id": "forneiro",
            "perfil": "civil",
            "nomePublico": "forneiro velho de vassoura na mão",
            "referencia": "forneiro velho",
            "nomeReal": "Aurélio Fuligem, que viu Dona Ferrenha apagar o forno",
            "identidade": "há vinte anos viu Dona Ferrenha Estanho apagar o Forno Velho com as próprias mãos, com a irmã dela ainda do outro lado, e prometeu nunca contar",
            "segredo": "guarda debaixo da vassoura a tampa de ferro do forno, com duas mãos marcadas: uma grande, que empurrou, e uma menor, do outro lado",
            "termos": ["ferrenha apagou", "irma do outro lado"],
            "locais": ["valcinzel", "boca do forno", "casa do forneiro", "praca da aldeia"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "quemApagouDescoberto",
            "pistas": [
                {"id": "tampa", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "Debaixo da vassoura do forneiro, a tampa de ferro do forno com duas marcas de mão: uma grande por fora, uma menor por dentro."},
                {"id": "nome", "metodo": "conversar", "cd": 15, "peso": 1,
                 "texto": "O forneiro pergunta se 'a menina Ferrenha' ainda é mestra, e se ela ainda tem as mãos queimadas."},
                {"id": "corvo", "metodo": "observar", "cd": 14, "peso": 1,
                 "texto": "Os corvos de estanho nunca pousam na casa do forneiro, como se alguém do outro lado tivesse mandado poupá-la."},
                {"id": "data", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "Na parede do forno, uma data riscada a ferro quente, de vinte anos atrás, e um nome raspado embaixo: 'Albina'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II na entrada de Valcinzel, com as casas de ferreiro vazias, corvos de estanho nos telhados e o vento "
        "frio saindo da boca do Forno Velho. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "lucio_fugiu_junto"}, "efeitos": (
        {"tipo": "elenco", "id": "lucio", "nota": "chegou a Valcinzel ao lado do protagonista, procurado pela Casa e mais teimoso do que nunca"},
    )},
    {"se": {"marca": "lucio_defendido"}, "efeitos": (
        {"tipo": "elenco", "id": "lucio", "nota": "veio com a bênção de Dona Ferrenha, que mandou o protagonista vigiá-lo"},
    )},
    {"se": {"marca": "lucio_entregue"}, "efeitos": (
        {"tipo": "nota", "texto": "Lúcio ficou preso na Casa dos Herdeiros. Dona Ferrenha mandou Cássio Rebite junto com o protagonista, 'para ajudar'."},
        {"tipo": "elenco", "id": "cassio", "nota": "acompanha o protagonista com um sorriso fácil e olha demais para a boca do forno"},
    )},
    {"se": {"marca": "lobos_mortos"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "corvo_de_estanho", "vida": 4, "ataque": 0,
         "nota": "Os corvos viram a matilha cair e contaram à Regente, que mandou o maior deles guardar o forno."},
    )},
    {"se": {"outraSaga": (_URDUME, "muralhas_desfeitas")}, "efeitos": (
        {"tipo": "pista", "texto": "Você já viu anos desfiados em Urdume: o vento do forno carrega o mesmo cheiro de tempo solto."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "forno_lacrado", "descricao": "A boca do Forno Velho foi lacrada atrás do grupo.", "grupoExclusivo": "boca_do_forno",
     "texto": r"\b(lacr\w*|fech\w*|tamp\w*|sel\w*)\b",
     "reputacao": {"regencia": -1}, "relacoes": {"ferrenha": 1}},
    {"id": "forno_com_vigia", "descricao": "Um vigia da Casa ficou na boca do forno.", "grupoExclusivo": "boca_do_forno",
     "texto": r"\b(vigia|guarda|sentinela)\b",
     "reputacao": {"herdeiros": 1}},
    {"id": "forno_aberto", "descricao": "A boca do Forno Velho ficou aberta para a volta.", "grupoExclusivo": "boca_do_forno",
     "texto": r"\b(atravess\w*|abert\w*|deix\w*|volt\w*)\b",
     "reputacao": {"vale": 1}, "relacoes": {"albina": 1}},
    {"id": "corvo_enganado", "descricao": "O Corvo de Estanho foi superado sem ser destruído.", "inimigoSuperado": "corvo_de_estanho"},
    {"id": "corvo_destruido", "descricao": "O Corvo de Estanho foi destruído.", "inimigoCaido": "corvo_de_estanho",
     "reputacao": {"regencia": -1}},
    {"id": "forneiro_contou", "descricao": "O forneiro contou que Dona Ferrenha apagou o forno com a irmã do outro lado.", "atorRevelado": "forneiro",
     "relacoes": {"ferrenha": -1}},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="herdeiros-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: O Vale Parado",
    place="Vale Parado, do outro lado do Forno Velho, no Gume",
    objective=(
        "Do outro lado do forno, o Vale Parado vive um inverno sem fim, com gente parada no meio de um gesto. Aqueça uma estátua até ela lembrar quem era. Na estalagem, um herdeiro da Casa está à vontade demais."
    ),
    beats=(
        "Do outro lado do Forno Velho fica o Vale Parado: uma aldeia de ferreiros igual a Valcinzel, só que coberta de neve cinza, com sinos e pedaços de calendário presos no gelo. O tempo não anda: a fumaça das chaminés fica parada no ar.",
        "Pela rua, gente parada no meio de um gesto: um ferreiro de martelo erguido, uma menina correndo. São as Estátuas de Geada, gente que o inverno parou. Algumas ainda piscam.",
        "Na estalagem do vale está hospedado um herdeiro da Casa, muito à vontade, que diz ter vindo procurar a Brasa antes de todos. Ele cumprimenta com a mão esquerda e mantém a direita fechada.",
        "Na praça, a maior das Estátuas de Geada, um antigo ferreiro que a Regente fez acordar, guarda o caminho do Paço Branco. Pode ser enfrentada, aquecida com fogo de forja até lembrar quem era, ou contornada pelas chaminés.",
        "O protagonista decide o destino das estátuas de geada: aquecê-las uma a uma agora, levá-las pela boca do forno até a Forja-Mãe, ou deixá-las paradas até a Brasa voltar.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=6,
    final_enemy=("estatua_de_geada", "Estátua de Geada", 44, 15),
    final_enemy_stats=(("ataque", 6), ("dado", 10), ("qtdDados", 1), ("danoMod", 3), ("tipoDano", "frio"),
                       ("resistencias", ("perfurante",))),
    markers=(
        ("valeAlcancado", "O Vale Parado alcançado", "narrativo"),
        ("ladraoIdentificado", "Quem levou a Brasa para o Vale descoberto", "narrativo"),
        ("estatuaSuperada", "Estátua de Geada superada", "inimigo"),
        ("destinoDasEstatuas", "Destino das estátuas de geada decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "cassio",
            "perfil": "contrabandista",
            "nomePublico": "Cássio Rebite, o herdeiro brilhante",
            "referencia": "herdeiro Cássio",
            "nomeReal": "Cássio, que roubou a Brasa para a Regente",
            "identidade": "roubou a Brasa da Forja-Mãe e a levou pela boca do forno; a Regente prometeu fazer dele o Mestre de todas as forjas do Gume, e ele pôs a culpa em Lúcio",
            "segredo": "tem a palma da mão queimada em forma de brasa, sem a marca de bigorna da linhagem por baixo: a marca derreteu quando ele carregou a Brasa",
            "termos": ["roubou a brasa", "mestre de todas as forjas"],
            "locais": ["vale", "estalagem do vale", "praca de gelo", "chamines"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "ladraoIdentificado",
            "pistas": [
                {"id": "palma", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "Na palma de Cássio, uma queimadura redonda de brasa onde devia estar a marca de bigorna da linhagem."},
                {"id": "neve", "metodo": "observar", "cd": 15, "peso": 1,
                 "texto": "A neve derrete em volta das botas de Cássio, e só das dele, como se ele tivesse andado ao lado de um fogo."},
                {"id": "promessa", "metodo": "conversar", "cd": 15, "peso": 1,
                 "texto": "Cássio fala das forjas do Gume como quem já é dono delas: 'quando eu mandar nelas, ninguém vai precisar de Brasa'."},
                {"id": "estalagem", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "No quarto de Cássio na estalagem, uma carta com o selo branco da Regência: 'Mestre Cássio, como combinado'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III do outro lado do Forno Velho, com o Vale Parado coberto de neve cinza, a fumaça das chaminés "
        "parada no ar e um ferreiro de geada de martelo erguido na entrada. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "forno_aberto"}, "efeitos": (
        {"tipo": "nota", "texto": "Com a boca do forno aberta, um vento morno do Gume entra no Vale: as estátuas perto da passagem já piscam."},
    )},
    {"se": {"marca": "forno_lacrado"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "estatua_de_geada", "vida": 4, "ataque": 0,
         "nota": "Com o forno lacrado atrás, nenhum calor do Gume entra no Vale, e a geada da praça endureceu."},
    )},
    {"se": {"marca": "iris_revelada"}, "efeitos": (
        {"tipo": "pista", "texto": "Íris contou o que viu: quem saiu da Forja-Mãe com a luz no bolso tinha o andar de Cássio."},
        {"tipo": "elenco", "id": "iris", "nota": "atravessou o forno atrás do protagonista para encarar o amigo"},
    )},
)

MARCAS_ATO_3 = (
    {"id": "estatuas_aquecidas", "descricao": "As estátuas de geada foram aquecidas uma a uma.", "grupoExclusivo": "estatuas",
     "texto": r"\b(aquec\w*|esquent\w*|descongel\w*)\b",
     "reputacao": {"vale": 2, "regencia": -1}},
    {"id": "estatuas_levadas", "descricao": "As estátuas foram levadas pela boca do forno até a Forja-Mãe.", "grupoExclusivo": "estatuas",
     "texto": r"\b(lev\w*|carreg\w*)\b.{0,40}\b(forja|forno|casa)\b",
     "reputacao": {"herdeiros": 1, "vale": 1}},
    {"id": "estatuas_esperam", "descricao": "As estátuas ficaram paradas até a Brasa voltar.", "grupoExclusivo": "estatuas",
     "texto": r"\b(deix\w*|esper\w*)\b",
     "reputacao": {"vale": -1}},
    {"id": "estatua_acordada", "descricao": "A Estátua de Geada foi superada sem ser quebrada.", "inimigoSuperado": "estatua_de_geada",
     "reputacao": {"vale": 1}},
    {"id": "estatua_quebrada", "descricao": "A Estátua de Geada foi quebrada.", "inimigoCaido": "estatua_de_geada",
     "reputacao": {"vale": -2}},
    {"id": "cassio_desmascarado", "descricao": "Cássio foi pego como o ladrão da Brasa.", "atorRevelado": "cassio",
     "relacoes": {"cassio": -1, "lucio": 1}},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="herdeiros-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: O herdeiro que trai",
    place="Ponte de Gelo do Vale Parado, no Gume",
    objective=(
        "Cássio Rebite espera no meio da Ponte de Gelo, com uma espada que ele mesmo forjou, e diz que só a Regente o viu de verdade. Dona Ferrenha chegou ao Vale sem avisar ninguém. Atravesse a ponte com ela às suas costas."
    ),
    beats=(
        "A Ponte de Gelo atravessa o rio parado do Vale até o Paço Branco, onde mora a Regente. O rio está congelado no meio de uma cheia, com as ondas em pé.",
        "Cássio Rebite espera no meio da ponte com uma espada curta que ele mesmo forjou. Diz que ninguém na Casa nunca o viu de verdade, e que a Regente viu.",
        "Dona Ferrenha Estanho chega ao Vale sem a Casa saber, de bordão na mão, e fala do Paço Branco como quem já esteve lá. Ela não tira as luvas de couro e segura o bordão com as palmas para dentro.",
        "Na ponte, Cássio luta com a fúria de quem não tem para onde voltar. Pode ser enfrentado, convencido pelo que perdeu ou desarmado pela própria espada, que tem uma falha que só um herdeiro vê.",
        "O protagonista decide o destino de Cássio: trazê-lo de volta à Casa, entregá-lo à justiça dos herdeiros, ou deixá-lo ficar com a Regente.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=7,
    final_enemy=("cassio_rebite", "Cássio Rebite", 48, 16),
    final_enemy_stats=(("ataque", 7), ("dado", 6), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "perfurante")),
    markers=(
        ("ponteAlcancada", "A Ponte de Gelo alcançada", "narrativo"),
        ("mestraDescoberta", "O que Dona Ferrenha esconde descoberto", "narrativo"),
        ("cassioSuperado", "Cássio Rebite superado", "inimigo"),
        ("destinoDeCassio", "Destino de Cássio Rebite decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "nenhuma"), ("ruido", "baixo")),
    atores=(
        {
            "id": "ferrenha",
            "perfil": "guarda",
            "nomePublico": "Dona Ferrenha Estanho, de bordão na mão",
            "referencia": "mestra Ferrenha",
            "nomeReal": "Ferrenha, irmã da Regente",
            "identidade": "é irmã de Albina Frieza; há vinte anos apagou o Forno Velho para trancá-la do outro lado, quando Albina quis a Brasa, e nunca contou aos herdeiros",
            "segredo": "as mãos de Ferrenha têm a queimadura da tampa do forno, a mesma marca grande que ficou no ferro",
            "termos": ["irma da regente", "apagou o forno"],
            "locais": ["ponte de gelo", "retrato congelado", "cabeceira da ponte", "margem do rio parado"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "mestraDescoberta",
            "pistas": [
                {"id": "maos", "metodo": "investigar", "cd": 16, "peso": 2,
                 "texto": "Nas palmas de Dona Ferrenha, por baixo das luvas, uma queimadura grande com a forma da tampa de um forno."},
                {"id": "nome", "metodo": "conversar", "cd": 15, "peso": 1,
                 "texto": "Ferrenha chama a Regente de 'Bina', como só se chama uma irmã pequena, e se cala em seguida."},
                {"id": "caminho", "metodo": "observar", "cd": 15, "peso": 1,
                 "texto": "Ferrenha atravessa a ponte sem olhar onde pisa: conhece cada tábua de gelo, como quem já fez o caminho."},
                {"id": "retrato", "metodo": "arredores", "cd": 15, "peso": 1,
                 "texto": "Na cabeceira da ponte, um retrato congelado de duas meninas com aventais de forja, uma alta e uma pequena."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV na cabeceira da Ponte de Gelo, com o rio parado no meio de uma cheia e Cássio Rebite esperando "
        "no meio da ponte. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "cassio_desmascarado"}, "efeitos": (
        {"tipo": "nota", "texto": "Desmascarado no Vale, Cássio correu para o Paço Branco e mandou avisar a Regente: a ponte é dele."},
    )},
    {"se": {"marca": "estatuas_aquecidas"}, "efeitos": (
        {"tipo": "elenco", "id": "iris", "nota": "chegou à ponte com os ferreiros do Vale que o protagonista aqueceu, de martelos na mão"},
    )},
    {"se": {"marca": "estatua_quebrada"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "cassio_rebite", "vida": 4, "ataque": 1,
         "nota": "A Regente deu a Cássio os cacos da estátua quebrada: o gelo deles cobre a armadura dele."},
    )},
    {"se": {"relacao": ("lucio", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "lucio", "nota": "quer falar com Cássio antes de qualquer luta: foram irmãos de bigorna na Casa"},
    )},
)

MARCAS_ATO_4 = (
    {"id": "cassio_trazido", "descricao": "Cássio foi trazido de volta à Casa.", "grupoExclusivo": "cassio",
     "texto": r"\b(traz\w*|volt\w*|perdo\w*)\b",
     "reputacao": {"herdeiros": 1}, "relacoes": {"cassio": 2, "lucio": 1}},
    {"id": "cassio_julgado", "descricao": "Cássio foi entregue à justiça dos herdeiros.", "grupoExclusivo": "cassio",
     "texto": r"\b(entreg\w*|julg\w*|prend\w*|justi\w*)\b",
     "reputacao": {"herdeiros": 2}, "relacoes": {"cassio": -2}},
    {"id": "cassio_com_regente", "descricao": "Cássio foi deixado com a Regente.", "grupoExclusivo": "cassio",
     "texto": r"\b(deix\w*|fic\w*)\b.{0,40}\b(regente|albina|paco)\b",
     "reputacao": {"regencia": 1}, "relacoes": {"cassio": 1, "albina": 1}},
    {"id": "cassio_desarmado", "descricao": "Cássio foi superado sem cair.", "inimigoSuperado": "cassio_rebite",
     "relacoes": {"cassio": 1}},
    {"id": "cassio_caido", "descricao": "Cássio caiu na Ponte de Gelo.", "inimigoCaido": "cassio_rebite",
     "reputacao": {"herdeiros": -1}, "relacoes": {"lucio": -1, "iris": -2}},
    {"id": "ferrenha_revelada", "descricao": "Dona Ferrenha contou que é irmã da Regente.", "atorRevelado": "ferrenha",
     "relacoes": {"ferrenha": 1}},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="herdeiros-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: O Paço Branco",
    place="Paço Branco do Vale Parado, no Gume",
    objective=(
        "A Regente manda dizer, por um corvo, que devolve a Brasa se Ferrenha vier buscá-la sozinha. No Paço Branco, uma camareira de mãos azuis leva chá ao salão do trono várias vezes por dia, sem xícara. Para quem é esse chá?"
    ),
    beats=(
        "O Paço Branco é um palácio de neve moldada, com colunas que ainda têm a forma das chaminés que eram. Lá dentro faz mais frio do que fora.",
        "A Regente Albina Frieza manda dizer, por um corvo de estanho, que devolve a Brasa se Ferrenha vier buscá-la sozinha, sem herdeiros, até o salão do trono.",
        "Uma camareira do Paço, de mãos azuis de frio, leva chá quente para o salão do trono várias vezes por dia e nunca leva xícara. Anda com um lenço chamuscado enrolado no pulso e o esconde na manga quando alguém olha.",
        "Na porta do salão, a Guarda de Neve Fundida, uma armadura feita da neve cinza que cai do Vale, barra a passagem. Pode ser enfrentada, derretida com fogo de forja, ou convencida pela camareira a abrir.",
        "O protagonista decide o destino da oferta da Regente: levar Ferrenha sozinha como ela pede, recusar e entrar todos juntos, ou enganar a Regente com uma brasa falsa.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=7,
    final_enemy=("guarda_neve_fundida", "Guarda de Neve Fundida", 54, 16),
    final_enemy_stats=(("ataque", 7), ("dado", 8), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "frio"),
                       ("resistencias", ("contundente",))),
    markers=(
        ("pacoAlcancado", "O Paço Branco alcançado", "narrativo"),
        ("brasaLocalizada", "Onde a Brasa está de verdade descoberto", "narrativo"),
        ("guardaSuperada", "Guarda de Neve Fundida superada", "inimigo"),
        ("destinoDaOferta", "Destino da oferta da Regente decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "camareira",
            "perfil": "civil",
            "nomePublico": "camareira de mãos azuis de frio",
            "referencia": "camareira do Paço",
            "nomeReal": "Neves, camareira que sabe que a Regente engoliu a Brasa",
            "identidade": "serve à Regente há vinte anos e sabe que ela engoliu a Brasa para não morrer de frio: o chá sem xícara é para esfriar o peito dela, que queima",
            "segredo": "carrega um lenço chamuscado em forma de mão, de quando a Regente a tocou depois de engolir a Brasa",
            "termos": ["engoliu a brasa", "peito que queima"],
            "locais": ["paco branco", "cozinha do paco", "corredor das colunas", "porta do salao"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "brasaLocalizada",
            "pistas": [
                {"id": "lenco", "metodo": "investigar", "cd": 16, "peso": 2,
                 "texto": "No bolso da camareira, um lenço chamuscado com a marca de uma mão pequena, queimada por dentro."},
                {"id": "cha", "metodo": "observar", "cd": 15, "peso": 1,
                 "texto": "A camareira leva o bule de chá ao salão do trono sem xícara, e o bule volta vazio e fervendo."},
                {"id": "medo", "metodo": "conversar", "cd": 15, "peso": 1,
                 "texto": "Perguntada da Brasa, a camareira diz 'ela não pode devolver o que está dentro dela' e tapa a boca."},
                {"id": "neve", "metodo": "arredores", "cd": 15, "peso": 1,
                 "texto": "Em todo o Paço, só a neve em volta do trono derreteu, num círculo do tamanho de uma pessoa sentada."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V na escadaria do Paço Branco, com as colunas de neve moldada e um corvo de estanho trazendo o recado "
        "da Regente. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "ferrenha_revelada"}, "efeitos": (
        {"tipo": "elenco", "id": "ferrenha", "nota": "sobe a escadaria do Paço ao lado do protagonista, dizendo que esta vez não vai apagar nada"},
    )},
    {"se": {"marca": "cassio_trazido"}, "efeitos": (
        {"tipo": "pista", "texto": "Cássio contou o caminho de dentro do Paço: a Guarda de Neve Fundida derrete perto de fogo de forja e obedece à camareira."},
        {"tipo": "elenco", "id": "cassio", "nota": "vem atrás do grupo de cabeça baixa, com a espada embainhada"},
    )},
    {"se": {"marca": "cassio_com_regente"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "guarda_neve_fundida", "vida": 6, "ataque": 1,
         "nota": "Cássio, ao lado da Regente, forjou para a Guarda de Neve Fundida uma armadura de rebites de gelo."},
    )},
    {"se": {"marca": "forno_com_vigia"}, "efeitos": (
        {"tipo": "nota", "texto": "O vigia da Casa na boca do forno mandou dizer: os fornos do Gume já não acendem nem com lenha."},
    )},
)

MARCAS_ATO_5 = (
    {"id": "brasa_falsa", "descricao": "A Regente foi enganada com uma brasa falsa.", "grupoExclusivo": "oferta",
     "texto": r"\b(engan\w*|fals\w*|trapac\w*)\b",
     "reputacao": {"regencia": -2}, "relacoes": {"albina": -2}},
    {"id": "ferrenha_foi_sozinha", "descricao": "Ferrenha foi sozinha até a Regente, como ela pediu.", "grupoExclusivo": "oferta",
     "texto": r"\b(sozinh\w*|lev\w* (dona )?ferrenha|como ela pede)\b",
     "reputacao": {"regencia": 1}, "relacoes": {"ferrenha": 1, "albina": 2}},
    {"id": "oferta_recusada", "descricao": "A oferta foi recusada, e todos entraram juntos.", "grupoExclusivo": "oferta",
     "texto": r"\b(recus\w*|junt\w*|todos)\b",
     "reputacao": {"herdeiros": 1}, "relacoes": {"lucio": 1, "iris": 1}},
    {"id": "guarda_derretida", "descricao": "A Guarda de Neve Fundida foi superada sem ser destruída.", "inimigoSuperado": "guarda_neve_fundida"},
    {"id": "guarda_destruida", "descricao": "A Guarda de Neve Fundida foi destruída.", "inimigoCaido": "guarda_neve_fundida"},
    {"id": "camareira_contou", "descricao": "A camareira contou que a Regente engoliu a Brasa.", "atorRevelado": "camareira"},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="herdeiros-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: O inverno parado",
    place="Salão do Trono do Paço Branco, no Gume",
    objective=(
        "No salão do trono, o único lugar quente do Vale Parado, a Regente Albina Frieza tem a Brasa acesa no peito. Aproxime-se do trono. Sem a Brasa, ela morre de frio; com ela, o Gume esfria."
    ),
    beats=(
        "O salão do trono é o único lugar quente do Vale Parado. No trono de neve, a Regente Albina Frieza tem o peito aceso por dentro, como uma lanterna: ela engoliu a Brasa para não morrer de frio.",
        "Albina conta a versão dela: há vinte anos quis a Brasa porque o Gume esfriaria sem um segundo fogo, e a irmã a trancou do outro lado em vez de ouvir. A neve cinza que cai lá fora, ela diz, vem de um inverno muito maior que está vindo do norte.",
        "Se Ferrenha estiver presente, as duas irmãs se olham pela primeira vez em vinte anos. Lúcio, Íris e Cássio esperam o que você vai fazer.",
        "A Regente se levanta do trono com a Brasa brilhando no peito e o salão congela em volta. Pode ser enfrentada, convencida pela irmã a soltar a Brasa, ou mantida aquecida com fogo de forja enquanto se conversa.",
        "O protagonista decide o destino da Brasa que Não Esfria: arrancá-la e devolvê-la à Forja-Mãe, dividi-la entre as duas irmãs, ou deixá-la com Albina e reacender o Forno Velho para ligar os dois vales.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=8,
    final_enemy=("albina_frieza", "Regente Albina Frieza", 64, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 8), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "frio"),
                       ("resistencias", ("frio",))),
    markers=(
        ("salaoAlcancado", "O salão do trono do Paço Branco alcançado", "narrativo"),
        ("versaoDaRegente", "A versão da Regente sobre a Brasa ouvida", "narrativo"),
        ("albinaSuperada", "Regente Albina Frieza superada", "inimigo"),
        ("destinoDaBrasa", "Destino da Brasa que Não Esfria decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    abertura=(
        "Abra o Ato VI na porta do salão do trono do Paço Branco, com o calor vindo de dentro pela primeira vez no Vale "
        "e a Regente de peito aceso no trono de neve. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "A Regente chega mais forte: "

ENTRADA_ATO_6 = (
    {"se": {"marca": "brasa_falsa"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "albina_frieza", "vida": 6, "ataque": 1,
         "nota": _ESCALA + "percebeu a brasa falsa e não acredita em mais nenhuma palavra do grupo."},)},
    {"se": {"marca": "cassio_caido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "albina_frieza", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "Cássio caiu na ponte, e ela culpa os herdeiros por mais uma criança perdida."},)},
    {"se": {"marca": "estatua_quebrada"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "albina_frieza", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "o ferreiro de geada quebrado na praça era o pai da camareira, e o Paço inteiro sabe."},)},
    # Quem ouviu a irmã e não enganou ninguém pode acabar a luta na palavra.
    {"se": {"todas": ({"marca": "ferrenha_revelada"}, {"nenhuma": ({"marca": "brasa_falsa"},)})}, "efeitos": (
        {"tipo": "nota", "texto": "Com Ferrenha no salão dizendo a verdade do forno, a Regente pode soltar a Brasa sem luta (Persuasão)."},
        {"tipo": "elenco", "id": "ferrenha", "nota": "tira as luvas e mostra à irmã as mãos queimadas pela tampa do forno"},
    )},
    {"se": {"marca": "estatuas_aquecidas"}, "efeitos": (
        {"tipo": "elenco", "id": "iris", "nota": "trouxe para a porta do salão os ferreiros do Vale que voltaram a se mexer"},
    )},
    {"se": {"relacao": ("lucio", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "lucio", "nota": "fica ao lado do protagonista de maça na mão, pronto para segurar o salão se o gelo vier"},
    )},
)

MARCAS_ATO_6 = (
    {"id": "brasa_dividida", "descricao": "A Brasa foi dividida entre as duas irmãs.", "grupoExclusivo": "brasa",
     "texto": r"\b(divid\w*|parti\w*|metade|as duas)\b",
     "reputacao": {"herdeiros": 1, "vale": 2}, "relacoes": {"ferrenha": 2, "albina": 2}},
    {"id": "brasa_com_albina", "descricao": "A Brasa ficou com Albina, e o Forno Velho foi reaceso para ligar os vales.", "grupoExclusivo": "brasa",
     "texto": r"\b(deix\w*|fic\w*)\b.{0,40}\b(albina|regente|com ela)\b|\breacend\w*",
     "reputacao": {"regencia": 2, "herdeiros": -1}, "relacoes": {"albina": 3, "ferrenha": -1}},
    {"id": "brasa_devolvida", "descricao": "A Brasa foi arrancada e devolvida à Forja-Mãe.", "grupoExclusivo": "brasa",
     "texto": r"\b(arranc\w*|devolv\w*|tir\w*)\b",
     "reputacao": {"herdeiros": 2, "vale": -1}, "relacoes": {"albina": -3}},
    {"id": "albina_poupada", "descricao": "A Regente foi superada sem cair.", "inimigoSuperado": "albina_frieza"},
    {"id": "albina_caida", "descricao": "A Regente caiu no salão do trono.", "inimigoCaido": "albina_frieza",
     "relacoes": {"ferrenha": -2}},
)

HERDEIROS = Saga(
    id=SAGA_ID,
    arco_origem=("L03", "L05"),
    titulo=_TITULO,
    genero="Aventura de herdeiros e conto de inverno",
    premissa=(
        "No Gume, os filhos dos antigos Mestres-Forjadores crescem numa forja-escola nas montanhas. Numa manhã, nenhum "
        "forno do reino acende: a Brasa que Não Esfria sumiu, e um herdeiro é acusado. O rastro leva a um forno apagado "
        "há vinte anos, de onde sopra neve. Você vai decidir o que fazer com a Brasa quando encontrar quem a levou."
    ),
    lore=LORE,
    atos=(
        Ato(1, "A brasa roubada", "Apresentar a Casa dos Herdeiros e o roubo.",
            "Nenhum forno do Gume acendeu, e um herdeiro é acusado de roubar a Brasa.",
            "A acusação contra Lúcio foi armada, e alguém viu o ladrão naquela noite.",
            "Os fornos do Gume amanhecem frios, e a Casa dos Herdeiros fecha os portões.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1, elenco=("lucio",)),
        Ato(2, "O forno apagado", "Abrir a passagem para o inverno.",
            "O rastro da Brasa leva a um forno apagado há vinte anos, de onde sopra neve.",
            "O forno foi apagado de propósito, com alguém do outro lado.",
            "Valcinzel volta a ter gente, e o vento frio do forno chega às aldeias de baixo.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2, elenco=("lucio",)),
        Ato(3, "O Vale Parado", "Mostrar o preço do inverno.",
            "Do outro lado do forno, o tempo não anda, e as pessoas viraram estátuas.",
            "Quem levou a Brasa foi um herdeiro, em troca de uma promessa da Regente.",
            "O Vale Parado sente calor pela primeira vez em vinte anos, ou fica mais parado ainda.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3),
        Ato(4, "O herdeiro que trai", "Pôr a traição e a família em jogo.",
            "O ladrão espera na Ponte de Gelo, e a mestra da Casa chega ao Vale sem avisar ninguém.",
            "Dona Ferrenha é irmã da Regente e foi ela quem a trancou do outro lado.",
            "A Casa dos Herdeiros descobre que a mestra tem uma irmã, e o rio parado racha no meio.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4, elenco=("lucio",)),
        Ato(5, "O Paço Branco", "Revelar onde a Brasa está.",
            "A Regente oferece devolver a Brasa se a irmã vier sozinha.",
            "A Regente engoliu a Brasa e só está viva por causa dela.",
            "O Paço Branco começa a derreter por dentro, e a neve cinza cai mais grossa.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5, elenco=("lucio",)),
        Ato(6, "O inverno parado", "Clímax e decisão moral.",
            "No salão do trono, a Brasa queima no peito da Regente.",
            "A neve cinza do Vale é o primeiro sopro de um inverno muito maior, que vem do norte.",
            "O Gume sente o destino da Brasa, e no norte a neve cinza para por um dia para escutar.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6, elenco=("lucio",)),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="C",
    rank="B",
)
