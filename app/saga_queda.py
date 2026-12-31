"""Saga 13 — O Dia em que Véspera Caiu (Plano de melhoria de 15/12, item 1c). Rank A, níveis 13 a 16.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
o órfão de uma guerra antiga que volta e derruba a cidade principal com uma força que puxa tudo para baixo, movendo
corpos emprestados de longe, e que pode ser vencido convencendo (arco A09); e o caçador de elmo fechado que
persegue o herói pela cidade e tem laço de sangue com alguém próximo dele, revelado no meio da jornada (arco L09).
Teste do disfarce: não há vila escondida na folha, nem olhos de anéis, nem seis corpos com piercings, nem respiração
de máscara, nem espada de luz, nem "eu sou seu pai". Aqui a força é o peso do Poço de Véspera, os corpos são
soldados de uma guerra que a cidade esqueceu, e o laço de sangue é da mentora com o caçador.

Fio com outras sagas: o que o personagem fez com o Nó Primordial em A Cicatriz do Multiverso muda o Ato 1, e o que
fez com a Draga-Mãe em A Companhia que Bebe a Terra muda o Ato 3.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "dia-em-que-vespera-caiu"
_CICATRIZ = "cicatriz-do-multiverso"
_SEIVA = "companhia-que-bebe-a-terra"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- Há trinta anos, Véspera lutou a Guerra do Vale Queimado contra as aldeias do Vale, que se recusavam a entregar a água das cisternas. A companhia de Anunciata Prumo, então capitã, queimou a aldeia de Desterro e foi embora. Véspera ganhou, e a cidade esqueceu a guerra.
- Na aldeia queimada sobreviveram dois irmãos, Abel e Tiago Desterro. Tiago morreu de febre no inverno seguinte. Abel desceu sozinho ao fundo do Poço de Véspera, por uma fenda do Vale, e aprendeu a puxar para cima o peso que o Poço guarda: o peso de todas as coisas que caíram nele.
- Abel move de longe os corpos dos soldados que morreram no Vale, os Corpos Emprestados, e o corpo do irmão, Tiago, que ele nunca deixou ir. Diz que vai fazer Véspera sentir uma vez o que o Vale sentiu, e depois parar. É um órfão de guerra, não um conquistador: pode ser vencido convencendo, se alguém da cidade admitir o que foi feito.
- Neném Cardo é uma menina do Vale que Abel criou. Ela segue Abel, desenha círculos no chão onde o peso vai cair e quer que ele pare.
- Ivo Lajedo, o caçador de elmo fechado que Abel mandou atrás de quem pode pará-lo, é filho de Anunciata. Ela o deixou para trás, bebê, num orfanato do Vale quando a companhia saiu às pressas. Ivo foi criado no Vale e não sabe quem é a mãe. Usa o Elmo sem Rosto, forjado com o bronze do sino da aldeia de Desterro, para não ver o próprio rosto no espelho.
- Anunciata Prumo é hoje mestra respeitada em Véspera. Sabe quem é Ivo desde o primeiro dia e nunca contou.
- Nenhum final é limpo: devolver o peso ao fundo do Poço o faz cair de novo em algum lugar no futuro; dividir o peso entre os mundos espalha um pouco da queda por todos; prender o peso no alto, sobre a cidade, deixa Véspera para sempre lembrando da guerra, e com medo.
"""

ELENCO = (
    ("anunciata", {"nome": "Anunciata Prumo", "papel": "mestra de Véspera, antiga capitã da guerra", "grupo": "vespera"}),
    ("ivo", {"nome": "Ivo Lajedo", "papel": "caçador de elmo fechado", "grupo": "vale"}),
    ("nenem", {"nome": "Neném Cardo", "papel": "menina do Vale que segue Abel", "grupo": "vale"}),
    ("abel", {"nome": "Abel Desterro", "papel": "órfão da Guerra do Vale Queimado", "grupo": "vale"}),
)

GRUPOS = (
    ("vespera", "a gente de Véspera"),
    ("vale", "os órfãos do Vale Queimado"),
    ("guarda", "a Guarda da Cidade"),
)

_TITULO = "O Dia em que Véspera Caiu"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="queda-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: Os gaviões chegam antes",
    place="Alto da Cisterna, em Véspera",
    objective=(
        "Gaviões de Ruína, que só pousam onde algo vai cair, cobrem os telhados do Alto da Cisterna, e embaixo dos maiores bandos uma menina descalça desenha círculos de giz. Alcance a menina antes da Guarda."
    ),
    beats=(
        "O Alto da Cisterna é o bairro mais velho de Véspera, em volta da grande cisterna de pedra. Nesta manhã, centenas de gaviões cinzentos pousaram nos telhados e não fazem barulho nenhum.",
        "Os velhos do bairro dizem que os Gaviões de Ruína só pousam onde alguma coisa vai cair. A Guarda da Cidade manda todo mundo ficar em casa.",
        "Uma menina desconhecida, de pés descalços e sotaque do Vale, desenha círculos de giz no chão da praça, exatamente embaixo dos maiores bandos. Ela não olha para cima nenhuma vez e, entre um círculo e outro, aperta alguma coisa no bolso.",
        "Quando alguém tenta apagar os círculos, o maior dos Gaviões de Ruína desce da torre da cisterna. Pode ser enfrentado, espantado com o sino da cisterna, ou deixado em paz se ninguém tocar nos círculos.",
        "O protagonista decide o destino de Neném Cardo: entregar a menina à Guarda da Cidade, abrigar a menina com ele, ou deixá-la ir embora para onde ela quer.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=13,
    final_enemy=("gaviao_de_ruina", "Gavião de Ruína", 114, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 8), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "perfurante")),
    markers=(
        ("altoAlcancado", "O Alto da Cisterna alcançado", "narrativo"),
        ("origemDaMenina", "De onde veio a menina dos círculos descoberto", "narrativo"),
        ("gaviaoSuperado", "Gavião de Ruína superado", "inimigo"),
        ("destinoDeNenem", "Destino de Neném Cardo decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "baixo")),
    atores=(
        {
            "id": "nenem",
            "perfil": "civil",
            "nomePublico": "menina descalça dos círculos de giz",
            "referencia": "menina dos círculos",
            "nomeReal": "Neném Cardo, que veio com Abel",
            "identidade": "veio do Vale Queimado com Abel Desterro, que a criou; os círculos de giz marcam onde o peso do Poço vai cair, e ela os desenha para as pessoas saírem de baixo",
            "segredo": "tem no bolso um pedaço de bronze de sino derretido, igual ao que Abel usa no pescoço",
            "termos": ["veio com abel", "onde o peso cai"],
            "locais": ["praca da cisterna", "alto da cisterna", "torre da cisterna", "escadaria do bairro"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "origemDaMenina",
            "pistas": [
                {"id": "bronze", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "No bolso da menina, um pedaço de bronze derretido, com metade de uma letra gravada: um D."},
                {"id": "circulos", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "Os círculos de giz ficam exatamente embaixo das casas mais pesadas do bairro, as de pedra de três andares."},
                {"id": "sotaque", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "A menina diz 'quando ele puxar' e depois 'quando cair', e pede para ninguém ficar dentro dos círculos."},
                {"id": "pegadas", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "Na escadaria do bairro, pegadas pequenas e descalças ao lado de botas grandes, que somem no meio de um degrau."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I na praça do Alto da Cisterna, com centenas de gaviões cinzentos em silêncio nos telhados, a Guarda "
        "fechando as janelas e uma menina descalça desenhando círculos de giz no chão. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = (
    {"se": {"outraSaga": (_CICATRIZ, "no_alterado")}, "efeitos": (
        {"tipo": "pista", "texto": "Você alterou o Nó Primordial: sente que o Poço de Véspera ficou mais pesado desde então, como se alguém puxasse de baixo."},
    )},
    {"se": {"outraSaga": (_CICATRIZ, "no_estabilizado")}, "efeitos": (
        {"tipo": "nota", "texto": "Com o Nó Primordial estabilizado, a cisterna do Alto não treme: o peso que vem de baixo vai ter de fazer mais força."},
    )},
)

MARCAS_ATO_1 = (
    {"id": "nenem_entregue", "descricao": "Neném foi entregue à Guarda da Cidade.", "grupoExclusivo": "nenem",
     "texto": r"\b(entreg\w*|guarda)\b",
     "reputacao": {"guarda": 1, "vale": -1}, "relacoes": {"nenem": -2}},
    {"id": "nenem_abrigada", "descricao": "Você deu abrigo a Neném.", "grupoExclusivo": "nenem",
     "texto": r"\b(abrig\w*|proteg\w*|comig\w*)\b",
     "reputacao": {"vale": 1}, "relacoes": {"nenem": 2}},
    {"id": "nenem_solta", "descricao": "Neném foi embora para onde queria.", "grupoExclusivo": "nenem",
     "texto": r"\b(deix\w*|solt\w*|embora)\b",
     "reputacao": {"vale": 1, "guarda": -1}, "relacoes": {"nenem": 1, "abel": 1}},
    {"id": "gaviao_espantado", "descricao": "O Gavião de Ruína foi superado sem morrer.", "inimigoSuperado": "gaviao_de_ruina"},
    {"id": "gaviao_morto", "descricao": "O Gavião de Ruína morreu na praça.", "inimigoCaido": "gaviao_de_ruina"},
    {"id": "nenem_revelada", "descricao": "Neném contou que veio com Abel e que os círculos marcam onde o peso cai.", "atorRevelado": "nenem",
     "relacoes": {"nenem": 1}},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="queda-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: Os corpos emprestados",
    place="Rua dos Ofícios, em Véspera",
    objective=(
        "Soldados mortos há trinta anos andam em fila pela Rua dos Ofícios, revirando as oficinas. A mestra Anunciata Prumo chega de manto fechado e chama dois deles pelo nome. Ache o que eles procuram; a mestra parece já saber."
    ),
    beats=(
        "A Rua dos Ofícios é uma rua comprida de oficinas, com as portas abertas para a calçada. Nesta noite, homens de uniforme velho, cinzentos e sem olhar, andam por ela em fila, todos no mesmo passo.",
        "São os Corpos Emprestados: soldados de Véspera mortos há trinta anos, que alguém move de longe. Eles não atacam ninguém; procuram alguma coisa nas oficinas.",
        "Anunciata Prumo, mestra respeitada de Véspera, vem até a rua de manto fechado e chama dois dos soldados pelo nome. Ela segura o manto fechado no peito com as duas mãos, mesmo quando o vento para.",
        "Na frente da oficina do sineiro, o maior dos Corpos Emprestados, um sargento com o uniforme rasgado, para e se vira para você. Pode ser enfrentado, cortado do fio que o move, ou dispensado com a ordem certa, dada na voz da guerra.",
        "O protagonista decide o destino dos corpos emprestados: enterrar os corpos de novo com nome e data, queimar os corpos para ninguém mais os mover, ou seguir o fio até quem os move.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=14,
    final_enemy=("corpo_emprestado", "Corpo Emprestado", 120, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "contundente"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("ruaAlcancada", "A Rua dos Ofícios alcançada", "narrativo"),
        ("guerraDaMestra", "De onde a mestra conhece os corpos descoberto", "narrativo"),
        ("corpoSuperado", "Corpo Emprestado superado", "inimigo"),
        ("destinoDosCorpos", "Destino dos corpos emprestados decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "anunciata",
            "perfil": "guarda",
            "nomePublico": "Anunciata Prumo, a mestra de manto fechado",
            "referencia": "mestra Anunciata",
            "nomeReal": "Anunciata, a capitã que queimou o Vale",
            "identidade": "foi a capitã da companhia que queimou a aldeia de Desterro na Guerra do Vale Queimado; os corpos são os soldados dela, mortos no Vale",
            "segredo": "guarda no manto as divisas de capitã da guerra, com o nome da companhia bordado: Companhia do Vale",
            "termos": ["companhia de anunciata", "vale queimado"],
            "locais": ["oficina do sineiro", "rua dos oficios", "calcada das oficinas", "fim da rua"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "guerraDaMestra",
            "pistas": [
                {"id": "divisas", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "No forro do manto de Anunciata, divisas velhas de capitã e um nome bordado: 'Companhia do Vale'."},
                {"id": "nomes", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "Anunciata chama dois soldados pelo nome e eles param, como quem ainda obedece à voz dela."},
                {"id": "guerra", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "Perguntada da guerra, Anunciata diz 'nós ganhamos', e depois, mais baixo, 'Véspera ganhou'."},
                {"id": "uniforme", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "Os uniformes dos corpos têm cinza de queimada nas mangas e o mesmo brasão: uma cisterna com uma tocha."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II na Rua dos Ofícios, à noite, com as oficinas de porta aberta e uma fila de soldados cinzentos de "
        "uniforme velho andando no mesmo passo. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "nenem_abrigada"}, "efeitos": (
        {"tipo": "elenco", "id": "nenem", "nota": "segura a mão do protagonista e diz que os soldados procuram 'o sino do Vale'"},
    )},
    {"se": {"marca": "nenem_entregue"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "corpo_emprestado", "vida": 4, "ataque": 0,
         "nota": "Abel soube que a menina foi presa e mandou os corpos com mais força."},
    )},
    {"se": {"marca": "nenem_revelada"}, "efeitos": (
        {"tipo": "pista", "texto": "Neném contou que Abel 'tem amigos que não respiram' e que eles procuram uma coisa de bronze."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "corpos_queimados", "descricao": "Os corpos emprestados foram queimados.", "grupoExclusivo": "corpos",
     "texto": r"\b(queim\w*|fog\w*|cremar)\b",
     "reputacao": {"guarda": 1, "vale": -1}, "relacoes": {"anunciata": -1, "abel": -1}},
    {"id": "fio_seguido", "descricao": "Você seguiu o fio até quem move os corpos.", "grupoExclusivo": "corpos",
     "texto": r"\b(segu\w*|fio|rastr\w*)\b",
     "reputacao": {"vale": 1}, "relacoes": {"abel": 1}},
    {"id": "corpos_enterrados", "descricao": "Os corpos foram enterrados de novo, com nome e data.", "grupoExclusivo": "corpos",
     "texto": r"\b(enterr\w*|sepult\w*|nome e data)\b",
     "reputacao": {"vespera": 1, "vale": 1}, "relacoes": {"anunciata": 1}},
    {"id": "corpo_dispensado", "descricao": "O Corpo Emprestado foi superado sem ser desfeito.", "inimigoSuperado": "corpo_emprestado"},
    {"id": "corpo_desfeito", "descricao": "O Corpo Emprestado foi desfeito.", "inimigoCaido": "corpo_emprestado"},
    {"id": "anunciata_revelada", "descricao": "Anunciata contou que foi a capitã que queimou o Vale.", "atorRevelado": "anunciata",
     "relacoes": {"anunciata": 1}},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="queda-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: O dia da queda",
    place="Bairro do Arco, em Véspera",
    objective=(
        "Ao meio-dia, o Bairro do Arco afundou como se algo muito pesado tivesse sentado em cima, e metade do bairro virou escombro. Um caçador de elmo fechado tira gente das pedras e foge da Guarda. Cave junto com ele."
    ),
    beats=(
        "O Bairro do Arco era o centro de Véspera, com o grande arco de pedra no meio da praça. Ao meio-dia, sem barulho, o chão afundou como se alguma coisa muito pesada tivesse sentado em cima. Metade do bairro virou escombro.",
        "Entre as pedras, gente presa grita; e os Ecos de Escombro, mortos da queda que ainda tentam sair de casa, andam pelo que eram as ruas.",
        "Um caçador de elmo fechado, de bronze escuro, tira gente dos escombros com uma força que não é de gente comum, e evita a Guarda. Quando para de cavar, leva a mão ao pescoço, por baixo da gola, e confere alguma coisa presa ali.",
        "Debaixo do arco caído, o maior dos Ecos de Escombro, um pedreiro que ainda carrega a própria parede, barra o caminho dos soterrados. Pode ser enfrentado, chamado pelo nome até lembrar, ou levado para fora da casa que já não existe.",
        "O protagonista decide o destino dos soterrados do Arco: salvar os soterrados primeiro, perseguir Abel enquanto o peso ainda cai, ou evacuar a cidade inteira antes da próxima queda.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=14,
    final_enemy=("eco_de_escombro", "Eco de Escombro", 128, 19),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "necrotico"),
                       ("resistencias", ("contundente",))),
    markers=(
        ("arcoAlcancado", "O Bairro do Arco alcançado", "narrativo"),
        ("cacadorIdentificado", "Quem é o caçador sem rosto descoberto", "narrativo"),
        ("ecoSuperado", "Eco de Escombro superado", "inimigo"),
        ("destinoDosSoterrados", "Destino dos soterrados do Arco decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "ivo",
            "perfil": "guarda",
            "nomePublico": "caçador de elmo fechado de bronze escuro",
            "referencia": "caçador sem rosto",
            "nomeReal": "Ivo Lajedo, filho de Anunciata",
            "identidade": "é o caçador que Abel mandou atrás de quem pode pará-lo; foi criado num orfanato do Vale e não sabe que é filho de Anunciata Prumo, que o deixou lá, bebê, quando a companhia fugiu",
            "segredo": "traz no pescoço uma fita de orfanato com um sobrenome riscado e, por baixo, 'Prumo'",
            "termos": ["filho de anunciata", "cacador de abel"],
            "locais": ["arco caido", "bairro do arco", "praca dos escombros", "casa do pedreiro"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "cacadorIdentificado",
            "pistas": [
                {"id": "fita", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "No pescoço do caçador, uma fita de orfanato do Vale com um sobrenome riscado; por baixo, ainda se lê 'Prumo'."},
                {"id": "forca", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "O caçador ergue uma viga que três homens não ergueriam, e o elmo de bronze esquenta quando ele faz força."},
                {"id": "abel", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "O caçador diz que veio 'buscar uma pessoa para alguém', e pergunta se você conhece uma mestra chamada Prumo."},
                {"id": "elmo", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "Num caco de vidro no chão, o reflexo do caçador: ele vira o rosto de elmo para não se ver, mesmo de elmo fechado."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III no Bairro do Arco, logo depois da queda, com metade das casas no chão, poeira no ar, gente "
        "gritando debaixo das pedras e um caçador de elmo de bronze erguendo uma viga. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "fio_seguido"}, "efeitos": (
        {"tipo": "pista", "texto": "O fio dos corpos levava a uma fenda no fundo do Vale: o peso que caiu no Arco subiu de lá."},
    )},
    {"se": {"marca": "corpos_queimados"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "eco_de_escombro", "vida": 4, "ataque": 1,
         "nota": "A fumaça dos corpos queimados desceu sobre o Arco, e os mortos da queda acordaram mais bravos."},
    )},
    {"se": {"marca": "anunciata_revelada"}, "efeitos": (
        {"tipo": "elenco", "id": "anunciata", "nota": "cava nos escombros ao lado do protagonista e não tira os olhos do caçador de elmo"},
    )},
    {"se": {"outraSaga": (_SEIVA, "draga_virada")}, "efeitos": (
        {"tipo": "nota", "texto": "Desde que a seiva voltou à terra do Cinzário, as pedras de Véspera estão mais leves: o peso caiu, mas o Arco não afundou inteiro."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "abel_perseguido", "descricao": "Você perseguiu Abel enquanto o peso caía.", "grupoExclusivo": "soterrados",
     "texto": r"\b(persegu\w*|ca[cç]\w* abel|atr[aá]s de abel)\b",
     "reputacao": {"vespera": -1, "guarda": 1}, "relacoes": {"abel": -1}},
    {"id": "cidade_evacuada", "descricao": "A cidade inteira foi evacuada antes da próxima queda.", "grupoExclusivo": "soterrados",
     "texto": r"\b(evacu\w*|esvazi\w*)\b",
     "reputacao": {"vespera": 1, "guarda": 1}},
    {"id": "soterrados_salvos", "descricao": "Os soterrados do Arco foram salvos primeiro.", "grupoExclusivo": "soterrados",
     "texto": r"\b(salv\w*|cav\w*|soterr\w*)\b",
     "reputacao": {"vespera": 2}, "relacoes": {"ivo": 1}},
    {"id": "eco_levado_pra_fora", "descricao": "O Eco de Escombro foi superado sem ser desfeito.", "inimigoSuperado": "eco_de_escombro",
     "reputacao": {"vespera": 1}},
    {"id": "eco_desfeito", "descricao": "O Eco de Escombro foi desfeito.", "inimigoCaido": "eco_de_escombro"},
    {"id": "ivo_revelado", "descricao": "Ficou claro que o caçador sem rosto é Ivo, filho de Anunciata.", "atorRevelado": "ivo",
     "relacoes": {"ivo": 1}},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="queda-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: O caçador sem rosto",
    place="Muralha Velha de Véspera",
    objective=(
        "Na Muralha Velha, Ivo Lajedo espera de elmo fechado para levar a mestra Prumo até Abel, e jura que ninguém mais precisa se machucar. Uma armeira velha conserta esse elmo há anos. Suba à torre dela enquanto Ivo espera."
    ),
    beats=(
        "A Muralha Velha de Véspera é o que sobrou do muro da cidade antiga, alto, de pedra rachada, com uma passarela em cima. Daqui se vê o Arco caído e, longe, o Vale.",
        "Ivo Lajedo espera na passarela de elmo fechado. Diz que veio buscar a mestra Prumo para Abel, e que ninguém mais precisa se machucar.",
        "Uma armeira velha do Vale, que mora numa torre da muralha, conserta o elmo de Ivo há anos e sabe de onde veio o bronze. Na bancada dela, uma peça de sino fica coberta por um pano que ela não deixa ninguém levantar.",
        "Ivo luta com a força do peso do Poço, que Abel empresta a ele pelo elmo. Pode ser enfrentado, convencido pela verdade sobre a mãe dele, ou desarmado tirando o elmo, que é de onde vem a força.",
        "O protagonista decide o destino de Ivo Lajedo: contar a Ivo quem é a mãe dele, prender o caçador na muralha, ou deixá-lo ir até Abel.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=15,
    final_enemy=("ivo_lajedo", "Ivo Lajedo", 134, 19),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "cortante")),
    markers=(
        ("muralhaAlcancada", "A Muralha Velha alcançada", "narrativo"),
        ("bronzeDoElmo", "De onde veio o bronze do elmo descoberto", "narrativo"),
        ("ivoSuperado", "Ivo Lajedo superado", "inimigo"),
        ("destinoDeIvo", "Destino de Ivo Lajedo decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "nenhuma"), ("ruido", "baixo")),
    atores=(
        {
            "id": "armeira",
            "perfil": "civil",
            "nomePublico": "armeira velha da torre da muralha",
            "referencia": "armeira da muralha",
            "nomeReal": "Zélia Bigorna, que forjou o Elmo sem Rosto",
            "identidade": "forjou o Elmo sem Rosto com o bronze do sino da aldeia de Desterro, queimada pela companhia de Anunciata; Ivo pediu um elmo que não o deixasse ver o próprio rosto, porque não sabe de quem é",
            "segredo": "guarda na bancada o badalo do sino de Desterro, a única parte que não foi para o elmo",
            "termos": ["sino de desterro", "nao ver o proprio rosto"],
            "locais": ["torre da armeira", "muralha velha", "passarela da muralha", "escada da torre"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "bronzeDoElmo",
            "pistas": [
                {"id": "badalo", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "Na bancada da armeira, um badalo de sino de bronze com a letra D gravada, a mesma do bronze de Neném."},
                {"id": "elmo", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "O elmo de Ivo não tem fresta para os olhos por dentro: só por fora. Quem o usa vê o mundo, mas nunca a si mesmo."},
                {"id": "pedido", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "A armeira conta que Ivo pediu 'um elmo que não deixe ver de quem é este rosto', e que ela usou o sino que ninguém mais tocava."},
                {"id": "torre", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Na parede da torre, um desenho a carvão da aldeia de Desterro antes do fogo, com o sino no alto da capela."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV na passarela da Muralha Velha, com o Arco caído lá embaixo, o Vale ao longe e Ivo Lajedo de elmo "
        "fechado esperando no meio da passarela. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "ivo_revelado"}, "efeitos": (
        {"tipo": "elenco", "id": "anunciata", "nota": "subiu a muralha atrás do protagonista e para a dez passos de Ivo, sem conseguir falar"},
    )},
    {"se": {"marca": "soterrados_salvos"}, "efeitos": (
        {"tipo": "nota", "texto": "Ivo viu o protagonista cavar ao lado dele no Arco: abaixa a arma antes de levantar, e espera ser ouvido."},
    )},
    {"se": {"marca": "abel_perseguido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "ivo_lajedo", "vida": 6, "ataque": 1,
         "nota": "Abel sentiu a perseguição e emprestou a Ivo mais peso do Poço pelo elmo."},
    )},
)

MARCAS_ATO_4 = (
    {"id": "ivo_preso", "descricao": "Ivo foi preso na Muralha Velha.", "grupoExclusivo": "ivo",
     "texto": r"\b(pres\w*|prend\w*|amarr\w*)\b",
     "reputacao": {"guarda": 2, "vale": -1}, "relacoes": {"ivo": -2}},
    {"id": "ivo_solto", "descricao": "Ivo foi deixado ir até Abel.", "grupoExclusivo": "ivo",
     "texto": r"\b(deix\w*|solt\w*)\b.{0,40}\b(ir|abel|ivo|ele)\b",
     "reputacao": {"vale": 1}, "relacoes": {"ivo": 1, "abel": 1}},
    {"id": "ivo_sabe_da_mae", "descricao": "Você contou a Ivo quem é a mãe dele.", "grupoExclusivo": "ivo",
     "texto": r"\b(cont\w*|revel\w*|m[aã]e)\b",
     "reputacao": {"vespera": 1, "vale": 1}, "relacoes": {"ivo": 2, "anunciata": 1}},
    {"id": "ivo_sem_elmo", "descricao": "Ivo foi superado sem cair.", "inimigoSuperado": "ivo_lajedo",
     "relacoes": {"ivo": 1}},
    {"id": "ivo_caido", "descricao": "Ivo caiu da Muralha Velha.", "inimigoCaido": "ivo_lajedo",
     "relacoes": {"anunciata": -3, "nenem": -1}},
    {"id": "armeira_contou", "descricao": "A armeira contou que o elmo foi forjado com o sino de Desterro.", "atorRevelado": "armeira"},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="queda-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: O órfão do Vale",
    place="Cratera do Largo, no meio de Véspera",
    objective=(
        "No fundo da Cratera do Largo, Abel Desterro espera cercado pelos corpos que move e diz que Véspera nunca pediu desculpa. Desça até ele. Um corpo mais novo fica sempre um passo atrás, falando no ouvido dele."
    ),
    beats=(
        "A Cratera do Largo é o buraco que o peso abriu no meio de Véspera, onde antes havia o mercado. As bordas ainda desmoronam devagar. No fundo, Abel Desterro está sentado numa pedra, com um colar de bronze derretido no pescoço.",
        "Abel fala com calma: Véspera queimou a aldeia dele e esqueceu. Ele vai fazer a cidade sentir uma vez o que o Vale sentiu, e depois para. Diz que ninguém em Véspera nunca pediu desculpa.",
        "Ao lado de Abel, sempre um passo atrás, fica um corpo emprestado mais novo que os outros, de roupa de criança grande, que fala baixinho no ouvido dele. Quando Abel se exalta, o corpo pousa a mão no ombro dele, e Abel se acalma.",
        "Abel se levanta e o chão da cratera pesa: a força do Poço puxa tudo para baixo. Pode ser enfrentado, convencido se alguém de Véspera admitir o que a cidade fez, ou cansado até soltar o peso.",
        "O protagonista decide o destino de Abel Desterro: oferecer a Abel um lugar em Véspera reconstruída, prender Abel e entregá-lo à cidade, ou deixar Abel descer sozinho ao fundo do Poço.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=15,
    final_enemy=("abel_desterro", "Abel Desterro", 140, 19),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "energia"),
                       ("resistencias", ("energia",))),
    markers=(
        ("crateraAlcancada", "A Cratera do Largo alcançada", "narrativo"),
        ("irmaoDeAbel", "Quem é o corpo ao lado de Abel descoberto", "narrativo"),
        ("abelSuperado", "Abel Desterro superado", "inimigo"),
        ("destinoDeAbel", "Destino de Abel Desterro decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "tiago",
            "perfil": "civil",
            "nomePublico": "corpo emprestado de roupa de criança grande",
            "referencia": "corpo ao lado de Abel",
            "nomeReal": "Tiago Desterro, irmão de Abel",
            "identidade": "é o corpo do irmão de Abel, morto de febre no inverno depois do fogo; Abel o move há trinta anos para não ficar sozinho, e é dele a voz baixa que pede para Abel parar",
            "segredo": "tem nas costas da mão uma cicatriz de queimadura igual à de Abel, do dia em que os dois saíram juntos da aldeia em chamas",
            "termos": ["irmao de abel", "nao ficar sozinho"],
            "locais": ["fundo da cratera", "cratera do largo", "borda da cratera", "pedra de abel"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "irmaoDeAbel",
            "pistas": [
                {"id": "cicatriz", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "Nas costas da mão do corpo mais novo, uma queimadura antiga com a mesma forma da que Abel tem na mão dele."},
                {"id": "passo", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "Todos os corpos andam no mesmo passo, menos este: ele anda no passo de Abel, um pouco atrás, como irmão mais novo."},
                {"id": "voz", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "O corpo mais novo diz, com uma voz que não é dele, 'chega, Abel', e Abel finge que não ouviu."},
                {"id": "pedra", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Na pedra onde Abel sentava, dois nomes riscados com ponta de faca, um em cima do outro: Abel e Tiago."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V na borda da Cratera do Largo, com as bordas desmoronando devagar, os corpos emprestados em roda e "
        "Abel Desterro sentado numa pedra no fundo. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "ivo_sabe_da_mae"}, "efeitos": (
        {"tipo": "elenco", "id": "ivo", "nota": "desceu a cratera sem elmo, ao lado de Anunciata, e diz a Abel que agora sabe de quem é o próprio rosto"},
    )},
    {"se": {"marca": "anunciata_revelada"}, "efeitos": (
        {"tipo": "nota", "texto": "Anunciata está disposta a dizer diante de Abel o que a companhia dela fez no Vale."},
    )},
    {"se": {"marca": "ivo_preso"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "abel_desterro", "vida": 4, "ataque": 1,
         "nota": "Abel soube que Ivo foi preso pela cidade e não espera mais nada de Véspera."},
    )},
    {"se": {"relacao": ("nenem", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "nenem", "nota": "corre até o fundo da cratera antes de todos e segura a mão de Abel"},
    )},
)

MARCAS_ATO_5 = (
    {"id": "abel_preso", "descricao": "Abel foi preso e entregue à cidade.", "grupoExclusivo": "abel",
     "texto": r"\b(prend\w*|pres\w*|entreg\w*)\b",
     "reputacao": {"guarda": 2, "vale": -2}, "relacoes": {"abel": -2, "nenem": -2}},
    {"id": "abel_desce_sozinho", "descricao": "Abel foi deixado descer sozinho ao fundo do Poço.", "grupoExclusivo": "abel",
     "texto": r"\b(sozinh\w*|desc\w*)\b",
     "reputacao": {"vale": -1}, "relacoes": {"abel": 1, "nenem": -1}},
    {"id": "abel_acolhido", "descricao": "Abel recebeu um lugar em Véspera reconstruída.", "grupoExclusivo": "abel",
     "texto": r"\b(ofere\w*|acolh\w*|lugar em v[eé]spera|perdo\w*)\b",
     "reputacao": {"vale": 2, "vespera": 1}, "relacoes": {"abel": 3, "nenem": 2}},
    {"id": "abel_convencido", "descricao": "Abel foi superado sem cair.", "inimigoSuperado": "abel_desterro",
     "relacoes": {"abel": 1}},
    {"id": "abel_caido", "descricao": "Abel caiu no fundo da cratera.", "inimigoCaido": "abel_desterro",
     "reputacao": {"vale": -2}, "relacoes": {"nenem": -3}},
    {"id": "tiago_reconhecido", "descricao": "Ficou claro que o corpo ao lado de Abel é o irmão dele, Tiago.", "atorRevelado": "tiago"},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="queda-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: O peso que cai",
    place="Boca do Poço, embaixo de Véspera",
    objective=(
        "Abel soltou o peso, ou o perdeu, e agora o Peso que Cai sobe sozinho pela boca do Poço, embaixo de Véspera. Tudo em volta pesa: as pedras, as roupas, os ossos. Segure-o no lugar com quem desceu junto."
    ),
    beats=(
        "A Boca do Poço fica embaixo de Véspera, numa galeria de pedra que poucos conhecem. Lá embaixo, uma forma escura do tamanho de uma casa sobe devagar, e tudo em volta pesa: as pedras, as roupas, os ossos.",
        "É o Peso que Cai: o peso de tudo o que já caiu no Poço, puxado para cima por Abel e agora solto, sem ninguém para segurá-lo.",
        "Quem veio junto até a boca espera o que você vai fazer. Abel, se estiver ali, diz que nunca soube como devolver.",
        "O Peso que Cai sobe pela boca e puxa tudo para baixo. Pode ser enfrentado, empurrado de volta com a força de todos juntos, ou segurado no lugar enquanto se decide o que fazer com ele.",
        "O protagonista decide o destino do peso do Poço: devolver o peso ao fundo do Poço, dividir o peso entre os mundos, ou prender o peso no alto, sobre Véspera, para a cidade nunca esquecer.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=16,
    final_enemy=("peso_que_cai", "O Peso que Cai", 148, 20),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 3), ("danoMod", 5), ("tipoDano", "contundente"),
                       ("resistencias", ("contundente", "energia"))),
    markers=(
        ("bocaAlcancada", "A Boca do Poço alcançada", "narrativo"),
        ("pesoCompreendido", "O que o peso do Poço é de verdade compreendido", "narrativo"),
        ("pesoSuperado", "O Peso que Cai superado", "inimigo"),
        ("destinoDoPeso", "Destino do peso do Poço decidido", "final"),
    ),
    marcos_extras=(
        ("pesoCompreendido", {"pericia": "investigacao"}),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "parcial")),
    abertura=(
        "Abra o Ato VI na galeria da Boca do Poço, embaixo de Véspera, com uma forma escura do tamanho de uma casa subindo "
        "devagar e tudo em volta ficando pesado. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "O Peso que Cai chega maior: "

ENTRADA_ATO_6 = (
    {"se": {"marca": "abel_caido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "peso_que_cai", "vida": 6, "ataque": 1,
         "nota": _ESCALA + "Abel caiu, e ninguém mais segura o peso por baixo."},)},
    {"se": {"marca": "abel_preso"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "peso_que_cai", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "Abel, preso lá em cima, soltou o peso de raiva."},)},
    {"se": {"marca": "ivo_caido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "peso_que_cai", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "o peso que Abel emprestava a Ivo voltou inteiro para o Poço quando ele caiu."},)},
    # Quem acolheu Abel pode fazê-lo segurar o peso enquanto todos empurram.
    {"se": {"marca": "abel_acolhido"}, "efeitos": (
        {"tipo": "nota", "texto": "Abel, acolhido, segura o peso por baixo com o que sobrou da força dele: o Peso que Cai pode ser devolvido sem luta (Persuasão ou Atletismo de todos juntos)."},
        {"tipo": "elenco", "id": "abel", "nota": "desceu até a boca e segura o peso com os dois braços, chorando, ao lado de Tiago"},
    )},
    {"se": {"marca": "ivo_sabe_da_mae"}, "efeitos": (
        {"tipo": "elenco", "id": "ivo", "nota": "empurra o peso ao lado de Anunciata, sem elmo"},
    )},
)

MARCAS_ATO_6 = (
    {"id": "peso_dividido", "descricao": "O peso do Poço foi dividido entre os mundos.", "grupoExclusivo": "peso",
     "texto": r"\b(divid\w*|repart\w*|entre os mundos)\b",
     "reputacao": {"vespera": 1, "vale": 1}, "relacoes": {"abel": 1}},
    {"id": "peso_no_alto", "descricao": "O peso foi preso no alto, sobre Véspera, para a cidade não esquecer.", "grupoExclusivo": "peso",
     "texto": r"\b(prend\w*|no alto|segur\w*|nunca esquecer)\b",
     "reputacao": {"vale": 2, "vespera": -2}, "relacoes": {"abel": 2, "anunciata": -1}},
    {"id": "peso_devolvido", "descricao": "O peso foi devolvido ao fundo do Poço.", "grupoExclusivo": "peso",
     "texto": r"\b(devolv\w*|empurr\w*|fundo do po[cç]o)\b",
     "reputacao": {"vespera": 2, "guarda": 1}, "relacoes": {"anunciata": 1}},
    {"id": "peso_contido", "descricao": "O Peso que Cai foi superado sem se desfazer.", "inimigoSuperado": "peso_que_cai"},
    {"id": "peso_desfeito", "descricao": "O Peso que Cai se desfez na luta, e caiu em pedaços pela cidade.", "inimigoCaido": "peso_que_cai",
     "reputacao": {"vespera": -1}},
)

QUEDA = Saga(
    id=SAGA_ID,
    arco_origem=("A09", "L09"),
    titulo=_TITULO,
    genero="Cidade em ruína, órfão de guerra e um laço de sangue escondido",
    premissa=(
        "Gaviões que só pousam onde algo vai cair cobriram os telhados de Véspera. Um órfão de uma guerra que a cidade "
        "esqueceu voltou com o peso do Poço nas mãos, e um caçador de elmo fechado procura alguém que a cidade respeita. "
        "Você vai decidir o que fazer com o peso quando ele subir pela boca do Poço."
    ),
    lore=LORE,
    atos=(
        Ato(1, "Os gaviões chegam antes", "Apresentar o aviso da queda e a menina do Vale.",
            "Gaviões de Ruína cobriram o Alto da Cisterna, e uma menina desenha círculos no chão.",
            "A menina veio com um órfão do Vale, e os círculos marcam onde o peso vai cair.",
            "Os gaviões levantam voo todos ao mesmo tempo e pousam no Bairro do Arco.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1),
        Ato(2, "Os corpos emprestados", "Trazer a guerra esquecida para a rua.",
            "Soldados mortos de uma guerra antiga andam pela Rua dos Ofícios.",
            "A mestra Anunciata foi a capitã que queimou a aldeia do Vale.",
            "Véspera começa a lembrar, aos pedaços, da Guerra do Vale Queimado.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2, elenco=("anunciata",)),
        Ato(3, "O dia da queda", "Derrubar a cidade.",
            "O peso do Poço caiu sobre o Bairro do Arco.",
            "O caçador sem rosto é filho de Anunciata e não sabe.",
            "O grande arco de Véspera está no chão, e a cidade inteira dorme na rua.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3, elenco=("anunciata",)),
        Ato(4, "O caçador sem rosto", "Pôr o laço de sangue em jogo.",
            "O caçador espera na Muralha Velha para levar a mestra até Abel.",
            "O elmo do caçador foi forjado com o sino da aldeia queimada.",
            "A Muralha Velha racha de cima a baixo, e o Vale aparece no horizonte de toda a cidade.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4, elenco=("anunciata",)),
        Ato(5, "O órfão do Vale", "Encarar o vilão que pode ser convencido.",
            "Abel espera no fundo da cratera, cercado pelos corpos que move.",
            "Abel move o corpo do irmão há trinta anos para não ficar sozinho.",
            "A Cratera do Largo para de desmoronar, ou abre mais um palmo.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5),
        Ato(6, "O peso que cai", "Clímax e decisão moral.",
            "O peso do Poço sobe sozinho pela boca, embaixo de Véspera.",
            "O peso é tudo o que já caiu no Poço, e nada que cai some de verdade.",
            "Véspera sente o destino do peso nas pernas de todo mundo, ao mesmo tempo.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="A",
)
