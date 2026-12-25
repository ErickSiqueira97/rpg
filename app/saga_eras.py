"""Saga 7 — As Seis Eras de Véspera (Fase C4 do plano de 08/12). Rank A, níveis 14 a 17.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
o grupo que viaja entre eras para impedir o fim do mundo, com companheiros de outras épocas e um problema em
cada era; e o vilão que junta seis peças para mudar tudo, os heróis que falham, e a virada com volta no tempo
e sacrifício. Teste do disfarce: não há gemas nem luva, nem máquina do tempo de ficção científica. As peças são
os seis Fios-Mestres do Véu, e o veículo é uma clepsidra que anda.

Fio de todas as sagas: o grão da Grande Ampulheta dizia "A quinta não precisa de ninguém: só de tempo". Aqui
Anacronte aparece em pessoa e o nome por trás do "A." é revelado. O que o personagem fez nas sagas anteriores
muda a entrada de alguns atos.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "seis-eras-de-vespera"
_CICATRIZ = "cicatriz-do-multiverso"
_URDUME = "cerco-de-urdume"
_FERRUGEM = "coroa-de-ferrugem"
_AREAL = "herdeiro-da-areia-lenta"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- O Véu foi tecido com seis Fios-Mestres, um para cada coisa que mantém um mundo inteiro: o começo, o fim, o lugar, o nome, a lembrança e a escolha. Depois da Costura, os seis se soltaram e se esconderam em seis eras de Véspera, a cidade onde a Cicatriz começou.
- Anacronte é o último arquivista da Ordem do Limiar, no último dia do Multiverso. Ele é Tácito Rubrica de uma linha do tempo que acabou: viu todos os mundos se desfazerem e voltou no tempo, ao contrário, gastando a própria vida, para reescrever a Costura. Por isso assina "A." e escreve registros do futuro: para ele, o futuro é lembrança.
- As tentativas de Urdume, do Gume e do Areal eram ensaios: ele queria uma porta sem dungeon que aguentasse os seis Fios. Agora ele mesmo vai buscá-los.
- Horácia Vau, que liderou a Expedição Clepsidra, está velha. Ela guarda a Clepsidra Andante, um relógio de água do tamanho de uma carroça que leva quem está dentro para outras eras de Véspera, e que só faz uma última viagem de volta, levando uma vida a menos.
- Brás Ontem é escudeiro na fundação de Véspera, trezentos anos atrás. Nina Depois é catadora na Véspera que caiu, o futuro em que a cidade virou Cinzário. Os dois viajam com o protagonista.
- Nina foi mandada por Anacronte para levar o protagonista até os Fios, mas mudou de lado no caminho.
- Anacronte consegue cinco Fios e para o tempo de Véspera: metade das pessoas fica parada no meio de um passo. Só um sacrifício desfaz a parada: alguém que não devia existir nesta era precisa sumir dela (Brás, Nina, ou a própria Horácia, que viveu duas vezes o mesmo ano).
- Nenhum final é limpo: devolver os Fios às eras mantém o Véu como está, com a Costura aberta; entregá-los a Anacronte reescreve a Costura, e ninguém sabe o que sobra; guardá-los com a Ordem dá a uma guilda o poder de um deus.
"""

ELENCO = (
    ("horacia", {"nome": "Horácia Vau", "papel": "guardiã da Clepsidra Andante", "grupo": "ordem"}),
    ("bras", {"nome": "Brás Ontem", "papel": "escudeiro da fundação de Véspera", "grupo": "eras"}),
    ("nina", {"nome": "Nina Depois", "papel": "catadora da Véspera que caiu", "grupo": "eras"}),
    ("anacronte", {"nome": "Anacronte", "papel": "o arquivista do fim", "grupo": "anacronte"}),
    ("prior", {"nome": "Prior Cândido Esteio", "papel": "prior do Arquivo da Ordem do Limiar", "grupo": "ordem"}),
)

GRUPOS = (
    ("ordem", "Ordem do Limiar"),
    ("eras", "os viajantes das eras"),
    ("anacronte", "os servos de Anacronte"),
)

_TITULO = "As Seis Eras de Véspera"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="eras-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: O arquivo que lembra amanhã",
    place="Arquivo da Ordem do Limiar, em Véspera",
    objective=(
        "O cofre do Arquivo da Ordem do Limiar, em Véspera, amanheceu aberto e sem um Fio-Mestre. Quem entrou sabia onde o fio ia estar amanhã e deixou na mesa um registro com essa data, assinado 'A.'. Ache essa pessoa. No mesmo dia chega a Clepsidra Andante: o Prior quer trancá-la, e a velha que a trouxe não pretende soltá-la."
    ),
    beats=(
        "Véspera, onde a Cicatriz começou, recebe você de volta. O Arquivo da Ordem do Limiar amanheceu com o cofre aberto e um registro novo na mesa, com a data de amanhã, assinado 'A.'.",
        "Horácia Vau, velha, chega ao Arquivo numa carroça que pinga: a Clepsidra Andante, um relógio de água que leva quem está dentro para outras eras. Ela diz que esperou por isso a vida inteira.",
        "O novo guarda do Arquivo, educado e prestativo, sabe de cor onde cada coisa estava, até o que ninguém mostrou a ele. Quando perguntam como, ele sorri e oferece mais ajuda. O Prior Cândido Esteio, que cuida do Arquivo da Ordem, quer a Clepsidra trancada.",
        "No cofre, o registro de amanhã lista seis eras de Véspera e seis Fios-Mestres, e risca o primeiro.",
        "O protagonista decide o destino da Clepsidra Andante: deixar com Horácia, entregar à Ordem do Limiar ou levá-la ele mesmo.",
    ),
    span="cerca de 12 turnos",
    recommended_level=14,
    markers=(
        ("arquivoExaminado", "O cofre do Arquivo examinado", "narrativo"),
        ("guardaIdentificado", "Quem abriu o cofre descoberto", "narrativo"),
        ("destinoDaClepsidra", "Destino da Clepsidra Andante decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "total")),
    atores=(
        {
            "id": "guarda_arquivo",
            "perfil": "guarda",
            "nomePublico": "guarda novo do Arquivo",
            "referencia": "guarda do Arquivo",
            "nomeReal": "guarda que recebe ordens do futuro",
            "identidade": "recebe todo dia um bilhete com a letra de 'A.' dizendo o que vai acontecer; abriu o cofre porque o bilhete de ontem acertou a morte do irmão dele",
            "segredo": "guarda uma caixa de bilhetes assinados A., em ordem de data, todos verdadeiros, o último com a data de depois de amanhã",
            "termos": ["abriu o cofre", "bilhetes do futuro"],
            "locais": ["arquivo", "cofre", "estantes", "mesa do registro"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "guardaIdentificado",
            "pistas": [
                {"id": "bilhetes", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "Debaixo da guarita do Arquivo, uma caixa de bilhetes assinados 'A.', em ordem de data, o último de depois de amanhã."},
                {"id": "chave", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "A chave do cofre no cinto do guarda está gasta de um lado só, como se tivesse girado uma vez, há pouco."},
                {"id": "irmao", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "Perguntado da família, o guarda diz que o irmão morreu 'exatamente como estava escrito' e se cala."},
                {"id": "pegadas", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "Entre as estantes há pegadas de água que andam para trás: começam no cofre e terminam no meio do corredor."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I no Arquivo da Ordem do Limiar, em Véspera, com o cofre aberto e um registro da data de amanhã sobre "
        "a mesa. Mostre Horácia Vau chegando com a Clepsidra Andante. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = (
    {"se": {"outraSaga": (_CICATRIZ, "no_estabilizado")}, "efeitos": (
        {"tipo": "pista", "texto": "Você reforçou o Bastidor do Nó: reconhece no registro o desenho dos seis fios que seguravam o aro."},
    )},
    {"se": {"outraSaga": (_AREAL, "ampulheta_virada")}, "efeitos": (
        {"tipo": "nota", "texto": "Desde que a Grande Ampulheta foi virada, as clepsidras de Véspera pingam ao contrário uma vez por dia: Horácia diz que é o rastro do protagonista."},
    )},
)

MARCAS_ATO_1 = (
    {"id": "clepsidra_com_horacia", "descricao": "A Clepsidra Andante ficou com Horácia.", "grupoExclusivo": "clepsidra",
     "texto": r"\b(deix\w*|entreg\w*|d(ei|ou)|fic\w*)\b.{0,40}\b(horacia|vau)\b",
     "relacoes": {"horacia": 2}},
    {"id": "clepsidra_com_ordem", "descricao": "A Clepsidra Andante foi entregue à Ordem do Limiar.", "grupoExclusivo": "clepsidra",
     "texto": r"\b(entreg\w*|d(ei|ou)|lev\w*)\b.{0,40}\b(ordem|prior|candido)\b",
     "reputacao": {"ordem": 2}, "relacoes": {"horacia": -2, "prior": 1}},
    {"id": "clepsidra_com_protagonista", "descricao": "Você levou a Clepsidra Andante.", "grupoExclusivo": "clepsidra",
     "texto": r"\b(lev\w* (eu|comigo)|fic\w* com (ela|a clepsidra)|guard\w*|pego)\b",
     "relacoes": {"horacia": 1}},
    {"id": "guarda_desmascarado", "descricao": "O guarda do Arquivo foi pego com os bilhetes do futuro.", "atorRevelado": "guarda_arquivo",
     "reputacao": {"anacronte": -1}},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="eras-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: A Véspera da fundação",
    place="Véspera da fundação, trezentos anos atrás",
    objective=(
        "A Clepsidra pinga para trás e deixa você em Véspera no dia da fundação, trezentos anos atrás, quando a cidade ainda é palha e pedra. Alguém ali guardou o segundo Fio-Mestre e não vai entregá-lo a um estranho. Ache o fio antes que a pedra fundamental seja assentada por cima dele."
    ),
    beats=(
        "A Clepsidra Andante pinga para trás e abre numa Véspera de palha e pedra, trezentos anos atrás, no dia em que a cidade foi fundada. Ninguém ali conhece a Ordem do Limiar.",
        "Brás Ontem, escudeiro dos fundadores, vê a Clepsidra chegar e jura segredo em troca de ver o futuro. A fundadora da cidade não deixa ninguém chegar perto da pedra que vai assentar e passa a mão nela quando acha que ninguém está olhando.",
        "Um servo de Anacronte já está na fundação, vestido de pedreiro, esperando a pedra ser assentada para arrancar o fio de dentro dela.",
        "No canteiro, a Sentinela do Primeiro Dia, um guardião de pedra viva que a fundadora acordou para proteger a cidade nascente, ataca quem toca na pedra. Pode ser enfrentada, acalmada pela fundadora ou contornada.",
        "O protagonista decide o destino da pedra fundamental: tirar o fio e levar, deixar a pedra como está, ou trocar o fio por uma cópia para enganar Anacronte.",
    ),
    span="cerca de 14 turnos",
    recommended_level=15,
    final_enemy=("sentinela_primeiro_dia", "Sentinela do Primeiro Dia", 130, 19),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 3), ("danoMod", 6), ("tipoDano", "contundente"),
                       ("resistencias", ("cortante", "perfurante"))),
    markers=(
        ("fundacaoAlcancada", "A Véspera da fundação alcançada", "narrativo"),
        ("fundadoraIdentificada", "Quem esconde o segundo fio descoberto", "narrativo"),
        ("sentinelaSuperada", "Sentinela do Primeiro Dia superada", "inimigo"),
        ("destinoDaPedra", "Destino da pedra fundamental decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "fundadora",
            "perfil": "civil",
            "nomePublico": "fundadora de Véspera de mãos sujas de barro",
            "referencia": "fundadora",
            "nomeReal": "fundadora que esconde o Fio do Começo",
            "identidade": "achou o Fio do Começo enterrado no barro e fundou a cidade em cima dele, porque onde ele está as coisas começam e não acabam",
            "segredo": "tem nas costas da mão uma linha brilhante que entrou na pele quando tocou o fio, e que pulsa quando a pedra é tocada",
            "termos": ["fio do comeco", "pedra fundamental"],
            "locais": ["canteiro", "pedra", "cabana", "rio"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "fundadoraIdentificada",
            "pistas": [
                {"id": "mao", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "Nas costas da mão da fundadora há uma linha brilhante, por baixo da pele, que pulsa quando alguém chega perto da pedra."},
                {"id": "buraco", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "A pedra fundamental tem um furo fino de ponta a ponta, e dentro dele algo brilha como um fio de luz."},
                {"id": "comeco", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "A fundadora diz que escolheu o lugar 'porque aqui as coisas começam e não acabam', e pede que ninguém pergunte mais."},
                {"id": "pedreiro", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Entre os pedreiros há um que não sua, não come e conta os minutos até a pedra ser assentada."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II com a Clepsidra Andante pingando para trás e se abrindo numa Véspera de palha e pedra, no dia da "
        "fundação. Mostre Brás Ontem, o escudeiro, vendo a chegada. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "clepsidra_com_horacia"}, "efeitos": (
        {"tipo": "elenco", "id": "horacia", "nota": "viajou junto e reconhece o rio da fundação: ela já esteve ali, numa expedição que ninguém registrou"},
    )},
    {"se": {"marca": "clepsidra_com_ordem"}, "efeitos": (
        {"tipo": "nota", "texto": "A Ordem do Limiar mandou dois cartógrafos junto na Clepsidra: eles anotam tudo e querem levar a pedra inteira para o Arquivo."},
    )},
    {"se": {"marca": "guarda_desmascarado"}, "efeitos": (
        {"tipo": "pista", "texto": "Um dos bilhetes do guarda dizia: 'o pedreiro que não sua tira o fio quando a pedra for assentada'."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "fio_do_comeco_levado", "descricao": "O Fio do Começo foi tirado da pedra e levado.", "grupoExclusivo": "pedra",
     "texto": r"\b(tir\w*|lev\w*|arranc\w*|pego)\b.{0,40}\b(fio|pedra)\b",
     "relacoes": {"bras": 1}},
    {"id": "pedra_intacta", "descricao": "A pedra fundamental ficou como estava, com o fio dentro.", "grupoExclusivo": "pedra",
     "texto": r"\b(deix\w*|mant\w*|nao toc\w*|assent\w*)\b",
     "relacoes": {"bras": 2}, "reputacao": {"eras": 1}},
    {"id": "fio_trocado", "descricao": "O Fio do Começo foi trocado por uma cópia para enganar Anacronte.", "grupoExclusivo": "pedra",
     "texto": r"\b(troc\w*|copia|falso|engan\w*)\b",
     "reputacao": {"anacronte": -1}, "relacoes": {"bras": 1}},
    {"id": "sentinela_acalmada", "descricao": "A Sentinela do Primeiro Dia foi superada sem ser destruída.", "inimigoSuperado": "sentinela_primeiro_dia"},
    {"id": "sentinela_quebrada", "descricao": "A Sentinela do Primeiro Dia foi destruída.", "inimigoCaido": "sentinela_primeiro_dia"},
    {"id": "fundadora_revelada", "descricao": "A fundadora mostrou o fio que tem na mão.", "atorRevelado": "fundadora"},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="eras-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: A Véspera que caiu",
    place="Véspera que caiu, no futuro que virou Cinzário",
    objective=(
        "Lá na frente, Véspera caiu e virou cinza, e alguém mandou chamar você até esse futuro. Uma catadora de cinza aparece na hora exata e conhece o caminho até o terceiro fio. Vá com ela, mas pergunte quem a mandou. Quando a Clepsidra estiver pronta para partir, Nina Depois vai esperar uma resposta sua."
    ),
    beats=(
        "A Clepsidra pinga para frente e abre numa Véspera de cinza, no futuro em que a cidade caiu e virou Cinzário. O mercado é um campo de vidro preto, e a torre da Ordem está de pé, vazia.",
        "Nina Depois, catadora de cinza, encontra você na hora certa demais e sabe o caminho até o terceiro fio, o Fio do Fim. Se alguém pergunta como ela sabia onde esperar, ela fala de outra coisa.",
        "No alto da torre, os arquivos da Ordem foram todos assinados com a mesma letra, a de 'A.', e o último registro traz o nome do herói como 'o que chegou tarde'.",
        "Na escada da torre, o Coletor de Fios, servo de Anacronte com mãos de agulha, já segura o Fio do Fim e quer cortar a Clepsidra. Pode ser enfrentado, enganado com um fio falso ou convencido por Nina.",
        "O protagonista decide o destino de Nina Depois: levá-la junto na Clepsidra, deixá-la na Véspera que caiu, ou entregá-la à Ordem do Limiar como espiã.",
    ),
    span="cerca de 14 turnos",
    recommended_level=15,
    final_enemy=("coletor_de_fios", "Coletor de Fios", 138, 19),
    final_enemy_stats=(("ataque", 11), ("dado", 8), ("qtdDados", 4), ("danoMod", 6), ("tipoDano", "perfurante")),
    markers=(
        ("cinzaAlcancada", "A Véspera que caiu alcançada", "narrativo"),
        ("ninaIdentificada", "Quem mandou chamar você descoberto", "narrativo"),
        ("coletorSuperado", "Coletor de Fios superado", "inimigo"),
        ("destinoDeNina", "Destino de Nina Depois decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "nina",
            "perfil": "contrabandista",
            "nomePublico": "catadora de cinza de óculos de vidro preto",
            "referencia": "catadora de cinza",
            "nomeReal": "Nina Depois, mandada por Anacronte",
            "identidade": "foi mandada por Anacronte para trazer o protagonista até o Fio do Fim, em troca de comida para a família; no caminho, decidiu não entregar ninguém",
            "segredo": "carrega no bolso um bilhete assinado A. com o desenho exato do rosto do protagonista e a hora da chegada",
            "termos": ["mandada por anacronte", "bilhete com o rosto"],
            "locais": ["torre", "escada da torre", "campo de vidro", "abrigo"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "ninaIdentificada",
            "pistas": [
                {"id": "retrato", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "No bolso da catadora, um bilhete assinado 'A.' com o seu rosto desenhado e a hora exata da chegada."},
                {"id": "hora", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "A catadora olhou para o relógio de sol quebrado antes de você aparecer, como quem esperava."},
                {"id": "familia", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "Perguntada de onde vem a comida da família, a catadora responde 'de quem escreve antes' e cospe no chão."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III com a Clepsidra Andante se abrindo numa Véspera de cinza e vidro preto, no futuro que caiu. "
        "Mostre a torre vazia da Ordem ao longe. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "pedra_intacta"}, "efeitos": (
        {"tipo": "elenco", "id": "bras", "nota": "pediu para vir junto: quer ver em que a cidade dele se transforma"},
    )},
    {"se": {"marca": "fio_trocado"}, "efeitos": (
        {"tipo": "pista", "texto": "O fio falso da fundação ainda brilha no bolso: o Coletor de Fios não sabe diferenciar um do outro."},
    )},
    {"se": {"marca": "sentinela_quebrada"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "coletor_de_fios", "vida": 6, "ataque": 1,
         "nota": "Sem a Sentinela, a fundação ficou mais fraca, e a Véspera que caiu caiu mais cedo: o Coletor teve mais tempo."},
    )},
    {"se": {"outraSaga": (_CICATRIZ, "desfiadora_destruida")}, "efeitos": (
        {"tipo": "nota", "texto": "Na Véspera que caiu, há uma estátua da Desfiadora destruída, erguida pelos sobreviventes: eles acham que foi ali que o fim começou."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "nina_junto", "descricao": "Nina Depois foi levada junto na Clepsidra.", "grupoExclusivo": "nina",
     "texto": r"\b(lev\w*|traz\w*|vem comigo|junto)\b.{0,40}\b(nina|ela|clepsidra)\b",
     "reputacao": {"eras": 1}, "relacoes": {"nina": 2}},
    {"id": "nina_deixada", "descricao": "Nina Depois ficou na Véspera que caiu.", "grupoExclusivo": "nina",
     "texto": r"\b(deix\w*|fic\w*)\b.{0,40}\b(nina|ela|cinza|aqui)\b",
     "relacoes": {"nina": -1}},
    {"id": "nina_entregue", "descricao": "Nina Depois foi entregue à Ordem do Limiar como espiã.", "grupoExclusivo": "nina",
     "texto": r"\b(entreg\w*|prend\w*|lev\w*)\b.{0,40}\b(ordem|prior|espia)\b",
     "reputacao": {"ordem": 1, "eras": -1}, "relacoes": {"nina": -3}},
    {"id": "coletor_enganado", "descricao": "O Coletor de Fios foi superado sem ser destruído.", "inimigoSuperado": "coletor_de_fios"},
    {"id": "coletor_destruido", "descricao": "O Coletor de Fios foi destruído.", "inimigoCaido": "coletor_de_fios",
     "reputacao": {"anacronte": -1}},
    {"id": "nina_revelada", "descricao": "Nina mostrou o bilhete de Anacronte com o seu rosto.", "atorRevelado": "nina"},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="eras-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: A torre do relógio partido",
    place="Torre do Relógio Partido, entre as eras de Véspera",
    objective=(
        "Anacronte já tem quase todos os Fios-Mestres. O último está no topo da Torre do Relógio Partido, que existe em todas as eras ao mesmo tempo: cada andar é uma época, e subir é atravessar trezentos anos de escada. Antes de pôr a mão nesse fio, entenda quanto vai custar a última viagem da Clepsidra."
    ),
    beats=(
        "A Torre do Relógio Partido existe em todas as eras de Véspera ao mesmo tempo: cada andar é uma época. Subir é atravessar trezentos anos de escada.",
        "Os registros da torre mostram que Anacronte já tem cinco Fios. Horácia lê a mesma página e fica quieta. Ela guarda sobre a Clepsidra uma coisa que nunca contou e desvia o olhar sempre que alguém fala da última viagem.",
        "Em cada andar, uma Véspera diferente: a de palha, a de pedra, a de hoje, a de cinza. Em todas, alguém cumprimenta você pelo nome, como se vocês já se conhecessem.",
        "No último andar, a Mão de Anacronte, um cavaleiro sem rosto feito das armaduras de todas as eras, guarda o sexto fio, o Fio da Escolha. Pode ser enfrentado, enganado pelas eras ou convencido a escolher.",
        "O protagonista decide o destino do último Fio-Mestre: esconder numa era que só ele conhece, carregar consigo, ou destruí-lo, mesmo sem saber o que acontece com a escolha.",
    ),
    span="cerca de 14 a 16 turnos",
    recommended_level=16,
    final_enemy=("mao_de_anacronte", "Mão de Anacronte", 146, 20),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 4), ("danoMod", 6), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante", "contundente"))),
    markers=(
        ("torreAlcancada", "A Torre do Relógio Partido alcançada", "narrativo"),
        ("precoDescoberto", "O preço da última viagem descoberto", "narrativo"),
        ("maoSuperada", "Mão de Anacronte superada", "inimigo"),
        ("destinoDoUltimoFio", "Destino do último Fio-Mestre decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "horacia",
            "perfil": "civil",
            "nomePublico": "Horácia Vau",
            "referencia": "Horácia",
            "nomeReal": "Horácia, que sabe o preço da última viagem",
            "identidade": "sabe que a Clepsidra Andante só faz mais uma viagem de volta e que ela leva uma vida a menos: quem não devia existir na era de chegada some",
            "segredo": "viveu o mesmo ano duas vezes, na Expedição Clepsidra, e por isso é a que menos devia existir de todos",
            "termos": ["preco da viagem", "uma vida a menos"],
            "locais": ["torre", "escada", "andar das eras", "clepsidra"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "precoDescoberto",
            "pistas": [
                {"id": "marcas", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "No casco da Clepsidra há marcas de viagens riscadas, e a última diz 'volta: um a menos', com a letra de Horácia."},
                {"id": "ano", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "Horácia conta que fez o mesmo aniversário duas vezes na Expedição, 'e o segundo bolo era pior'."},
                {"id": "despedida", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "Horácia arruma as coisas dela num saco pequeno, como quem não vai precisar de muita coisa."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV na base da Torre do Relógio Partido, onde cada andar é uma época de Véspera e a escada atravessa "
        "trezentos anos. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "nina_junto"}, "efeitos": (
        {"tipo": "elenco", "id": "nina", "nota": "conhece os andares da torre de cor: Anacronte a fez subir e descer cem vezes"},
        {"tipo": "pista", "texto": "Nina sabe que a Mão de Anacronte não enxerga a era em que está: só a que vem depois."},
    )},
    {"se": {"marca": "nina_entregue"}, "efeitos": (
        {"tipo": "nota", "texto": "A Ordem soltou Nina sem querer, e ela voltou para Anacronte: a Mão sabe que o protagonista está chegando."},
    )},
    {"se": {"marca": "coletor_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "mao_de_anacronte", "vida": 6, "ataque": 1,
         "nota": "A Mão de Anacronte vestiu as agulhas do Coletor destruído."},
    )},
    {"se": {"relacao": ("bras", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "bras", "nota": "sobe a torre com o protagonista e reconhece o primeiro andar: é a cabana dele"},
    )},
)

MARCAS_ATO_4 = (
    {"id": "ultimo_fio_escondido", "descricao": "O último Fio-Mestre foi escondido numa era que só você conhece.", "grupoExclusivo": "ultimo_fio",
     "texto": r"\b(escond\w*|enterr\w*|guard\w* (numa|em uma) era)\b",
     "reputacao": {"anacronte": -1}},
    {"id": "ultimo_fio_carregado", "descricao": "Você carrega o último Fio-Mestre.", "grupoExclusivo": "ultimo_fio",
     "texto": r"\b(carreg\w*|lev\w* comigo|fic\w* com|guard\w* comigo)\b"},
    {"id": "ultimo_fio_destruido", "descricao": "O último Fio-Mestre foi destruído.", "grupoExclusivo": "ultimo_fio",
     "texto": r"\b(destr[uo]\w*|queim\w*|cort\w*|romp\w*)\b",
     "reputacao": {"anacronte": -2, "ordem": -1}},
    {"id": "mao_enganada", "descricao": "A Mão de Anacronte foi superada sem ser destruída.", "inimigoSuperado": "mao_de_anacronte"},
    {"id": "mao_destruida", "descricao": "A Mão de Anacronte foi destruída.", "inimigoCaido": "mao_de_anacronte"},
    {"id": "preco_contado", "descricao": "Horácia contou o preço da última viagem da Clepsidra.", "atorRevelado": "horacia",
     "relacoes": {"horacia": 1}},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="eras-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: O dia em que tudo parou",
    place="Véspera parada, no dia de hoje",
    objective=(
        "Com cinco Fios nas mãos, Anacronte parou Véspera. Metade da cidade congelou no meio de um passo, de uma frase, de um gole, e o som do sino da Ordem ficou suspenso no ar. Os viajantes das eras se juntam na praça atrás de um jeito de soltar a cidade. Esse jeito existe, e cobra alguém."
    ),
    beats=(
        "Véspera está parada. Metade das pessoas congelou no meio de um passo, de uma frase, de um gole. A outra metade anda entre elas sem saber o que fazer. O sino da Ordem bateu e o som ficou no ar.",
        "Os viajantes das eras se juntam na praça. Brás Ontem conhece uma saída que ninguém quer ouvir e só fala dela quando todo mundo já desistiu das outras.",
        "Pelas ruas paradas anda alguém com o rosto do herói, mais velho e mais cansado: o mesmo herói, vindo de uma linha do tempo em que a escolha foi servir a Anacronte.",
        "Na praça do sino, o Eco do Protagonista, essa outra versão dele, bloqueia o caminho até a Clepsidra. Pode ser enfrentado, convencido do que ele mesmo perdeu ou contornado pela gente parada.",
        "O protagonista decide o destino do sacrifício: deixar Horácia fazer a última viagem sozinha, aceitar que Brás se apague da era dele, ou recusar qualquer sacrifício e procurar outro jeito.",
    ),
    span="cerca de 14 a 16 turnos",
    recommended_level=16,
    final_enemy=("eco_do_protagonista", "Eco do Protagonista", 152, 20),
    final_enemy_stats=(("ataque", 12), ("dado", 12), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("vesperaParada", "A Véspera parada atravessada", "narrativo"),
        ("saidaDescoberta", "Como desfazer a parada descoberto", "narrativo"),
        ("ecoSuperado", "Eco do Protagonista superado", "inimigo"),
        ("destinoDoSacrificio", "Destino do sacrifício decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "bras",
            "perfil": "civil",
            "nomePublico": "Brás Ontem",
            "referencia": "Brás",
            "nomeReal": "Brás, que sabe que pode se apagar",
            "identidade": "descobriu nos registros da torre que, se ele sumir da era de hoje, onde não devia estar, o tempo volta a andar; não quer morrer e não quer que ninguém morra",
            "segredo": "copiou numa tábua o próprio nome riscado do registro da fundação: na linha certa, ele nunca saiu de lá",
            "termos": ["se apagar", "nome riscado"],
            "locais": ["praca", "praca do sino", "rua parada", "clepsidra"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "saidaDescoberta",
            "pistas": [
                {"id": "tabua", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "Na mochila de Brás, uma tábua com o nome dele riscado, copiado do registro da fundação."},
                {"id": "maos", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "As mãos de Brás estão ficando transparentes nas pontas, como as de quem está no lugar errado do tempo."},
                {"id": "medo", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "Brás pergunta, baixinho, se alguém lembra de uma pessoa que nunca existiu."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V em Véspera parada, com metade das pessoas congeladas no meio de um passo e o som do sino da Ordem "
        "preso no ar. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "ultimo_fio_carregado"}, "efeitos": (
        {"tipo": "pista", "texto": "O Fio da Escolha, no seu bolso, é a única coisa que se mexe na praça parada: segurá-lo deixa escolher sem sacrifício por um instante."},
    )},
    {"se": {"marca": "ultimo_fio_destruido"}, "efeitos": (
        {"tipo": "nota", "texto": "Sem o Fio da Escolha, ninguém em Véspera consegue decidir nada: as pessoas que andam ficam paradas diante de qualquer porta."},
    )},
    {"se": {"marca": "preco_contado"}, "efeitos": (
        {"tipo": "elenco", "id": "horacia", "nota": "já subiu na Clepsidra e espera, com o saco pequeno no colo"},
    )},
    {"se": {"marca": "mao_destruida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "eco_do_protagonista", "vida": 6, "ataque": 1,
         "nota": "O Eco do Protagonista viu a Mão ser destruída e chegou pronto para lutar."},
    )},
)

MARCAS_ATO_5 = (
    {"id": "horacia_se_sacrifica", "descricao": "Horácia fez a última viagem sozinha.", "grupoExclusivo": "sacrificio",
     "texto": r"\b(deix\w* (a )?horacia|horacia (vai|faz|volta)|ela vai sozinha)\b",
     "relacoes": {"horacia": 2}, "reputacao": {"ordem": 1}},
    {"id": "bras_se_apaga", "descricao": "Brás Ontem se apagou da era de hoje.", "grupoExclusivo": "sacrificio",
     "texto": r"\b(bras (se apaga|some|volta)|aceit\w*)\b",
     "relacoes": {"bras": 2}, "reputacao": {"eras": 1}},
    {"id": "sem_sacrificio", "descricao": "Você recusou qualquer sacrifício e procurou outro jeito.", "grupoExclusivo": "sacrificio",
     "texto": r"\b(recus\w*|outro jeito|ninguem (vai )?(morr|some|se sacrific)\w*|sem sacrificio)\b",
     "relacoes": {"horacia": 1, "bras": 1, "nina": 1}},
    {"id": "eco_convencido", "descricao": "O Eco do Protagonista foi superado sem ser destruído.", "inimigoSuperado": "eco_do_protagonista"},
    {"id": "eco_destruido", "descricao": "O Eco do Protagonista foi destruído.", "inimigoCaido": "eco_do_protagonista"},
    {"id": "bras_contou", "descricao": "Brás contou que pode se apagar para o tempo voltar.", "atorRevelado": "bras"},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="eras-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: Anacronte",
    place="Arquivo do Último Dia, no fim do tempo de Véspera",
    objective=(
        "A Clepsidra Andante tem uma última gota, e ela leva ao Arquivo do Último Dia, a biblioteca no fim do tempo onde Anacronte reescreve a Costura. Atravesse as estantes que flutuam sobre o nada e chegue à mesa dele. Os Fios-Mestres estão ali, entre os dedos dele, e ainda podem mudar de mãos."
    ),
    beats=(
        "A Clepsidra Andante pinga a última gota e abre no Arquivo do Último Dia: uma biblioteca sem paredes, no fim do tempo, onde as estantes flutuam sobre o nada e cada livro é um mundo que acabou.",
        "Tudo o que você fez volta aqui: os fios que tirou, as pessoas que levou e quem se sacrificou. Os viajantes das eras chegam junto, se ainda existem.",
        "Anacronte está no centro, sentado a uma mesa de arquivista, com os Fios-Mestres entre os dedos. Ele tira o capuz e tem o rosto de Tácito Rubrica, velho como o tempo. Pode ser enfrentado, convencido a deixar o fim acontecer ou contido, e fica mais forte a cada fio que juntou.",
        "Anacronte diz que não fez a Costura: só tentou desfazê-la. A vitória cobra um preço de qualquer jeito: com os Fios devolvidos, a Costura fica aberta; com eles nas mãos dele, o Multiverso é reescrito.",
        "Ao encerrar o ato, narre a cena final: Anacronte, vencido ou não, entrega ao protagonista a última página do arquivo, em branco, com uma única linha: 'A Costura foi feita por três. Eu só cheguei tarde. Vá ao Avesso.'",
    ),
    span="cerca de 16 turnos",
    recommended_level=17,
    final_enemy=("anacronte", "Anacronte, o Arquivista do Fim", 160, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 4), ("danoMod", 7), ("tipoDano", "necrotico"),
                       ("resistencias", ("necrotico", "psiquico"))),
    markers=(
        ("arquivoFinalAlcancado", "O Arquivo do Último Dia alcançado", "narrativo"),
        ("anacronteSuperado", "Anacronte superado", "inimigo"),
        ("destinoDosFios", "Destino dos Fios-Mestres decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "nenhuma")),
    abertura=(
        "Abra o Ato VI com a Clepsidra Andante pingando a última gota no Arquivo do Último Dia, uma biblioteca sem paredes "
        "no fim do tempo. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "Anacronte fica mais forte: "
ENTRADA_ATO_6 = (
    {"se": {"marca": "fio_do_comeco_levado"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "anacronte", "vida": 6, "ataque": 1, "nota": _ESCALA + "o Fio do Começo tirado da pedra caiu nas mãos dele."},)},
    {"se": {"marca": "nina_entregue"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "anacronte", "vida": 6, "ataque": 0, "nota": _ESCALA + "Nina voltou para ele e contou tudo."},)},
    {"se": {"marca": "eco_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "anacronte", "vida": 6, "ataque": 1, "nota": _ESCALA + "o Eco destruído voltou para ele como lembrança."},)},
    {"se": {"marca": "mao_destruida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "anacronte", "vida": 6, "ataque": 0, "nota": _ESCALA + "as armaduras da Mão destruída cobrem as estantes."},)},
    {"se": {"outraSaga": (_URDUME, "lacada_completa")}, "efeitos": (
        {"tipo": "escalar", "inimigo": "anacronte", "vida": 6, "ataque": 0,
         "nota": _ESCALA + "a Laçada de Urdume se completou: o primeiro ensaio dele deu certo."},)},
    {"se": {"outraSaga": (_FERRUGEM, "isolda_rainha")}, "efeitos": (
        {"tipo": "escalar", "inimigo": "anacronte", "vida": 6, "ataque": 0,
         "nota": _ESCALA + "a coroa do Gume ficou com Isolda: o segundo ensaio dele deu certo."},)},
    {"se": {"outraSaga": (_AREAL, "ampulheta_selada")}, "efeitos": (
        {"tipo": "escalar", "inimigo": "anacronte", "vida": 6, "ataque": 0,
         "nota": _ESCALA + "a Grande Ampulheta foi selada com a Voz dentro: o terceiro ensaio dele deu certo."},)},
    # Poupar muda o final: sem sacrifício pedido a ninguém e com o Eco poupado, Anacronte reconhece a escolha que ele não fez.
    {"se": {"todas": ({"marca": "eco_convencido"}, {"nenhuma": ({"marca": "ultimo_fio_destruido"},)})}, "efeitos": (
        {"tipo": "nota", "texto": "Anacronte viu o protagonista poupar a si mesmo no Eco: ele pode ser convencido a soltar os Fios sem luta (Persuasão)."},
        {"tipo": "pista", "texto": "Tácito, no fundo de Anacronte, ainda lembra de você: chamá-lo pelo nome de arquivista o faz hesitar."},
    )},
    {"se": {"relacao": ("horacia", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "horacia", "nota": "chegou ao Arquivo, se ainda existe, e segura a porta da Clepsidra aberta"},
    )},
    {"se": {"relacao": ("nina", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "nina", "nota": "veio junto e sabe em que estante Anacronte guarda o nome dela"},
    )},
)

MARCAS_ATO_6 = (
    {"id": "fios_devolvidos", "descricao": "Os Fios-Mestres foram devolvidos às eras de Véspera.", "grupoExclusivo": "fios",
     "texto": r"\b(devolv\w*|volt\w* (para|as) (as )?eras|solt\w*)\b",
     "reputacao": {"eras": 2, "anacronte": -2}, "relacoes": {"bras": 1, "nina": 1}},
    {"id": "fios_com_anacronte", "descricao": "Os Fios-Mestres ficaram com Anacronte, e a Costura foi reescrita.", "grupoExclusivo": "fios",
     "texto": r"\b(entreg\w*|d(ei|ou)|deix\w*)\b.{0,40}\b(anacronte|tacito|arquivista)\b",
     "reputacao": {"anacronte": 3, "ordem": -2}, "relacoes": {"anacronte": 3}},
    {"id": "fios_com_ordem", "descricao": "Os Fios-Mestres foram guardados com a Ordem do Limiar.", "grupoExclusivo": "fios",
     "texto": r"\b(entreg\w*|d(ei|ou)|lev\w*|guard\w*)\b.{0,40}\b(ordem|prior|arquivo da ordem)\b",
     "reputacao": {"ordem": 3, "eras": -1}, "relacoes": {"prior": 2}},
    {"id": "anacronte_poupado", "descricao": "Anacronte foi superado sem ser destruído.", "inimigoSuperado": "anacronte"},
    {"id": "anacronte_destruido", "descricao": "Anacronte foi destruído no fim do tempo.", "inimigoCaido": "anacronte"},
)

ERAS = Saga(
    id=SAGA_ID,
    arco_origem=("J11", "L13"),
    titulo=_TITULO,
    genero="Mistério e fantasia do tempo",
    premissa=(
        "Um registro com a data de amanhã aparece no Arquivo da Ordem do Limiar, assinado 'A.'. Seis fios que seguram "
        "o Véu estão escondidos em seis eras de Véspera, e quem assina as cartas foi buscá-los em pessoa. Uma clepsidra "
        "que anda leva você da fundação da cidade ao dia em que ela caiu, com companheiros de outras épocas. Desta vez "
        "você vai ver o rosto por trás do 'A.'."
    ),
    lore=LORE,
    atos=(
        Ato(1, "O arquivo que lembra amanhã", "Trazer o 'A.' para perto de casa.",
            "O Arquivo da Ordem do Limiar amanhece com o cofre aberto e um registro da data de amanhã.",
            "Seis Fios-Mestres seguram o Véu, e quem assina 'A.' está juntando todos.",
            "A Ordem do Limiar fecha o Arquivo, e as clepsidras de Véspera começam a pingar fora de hora.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1, elenco=("horacia", "prior")),
        Ato(2, "A Véspera da fundação", "Viajar ao começo.",
            "A clepsidra se abre numa Véspera de palha e pedra, no dia em que a cidade foi fundada.",
            "Véspera foi fundada em cima de um Fio-Mestre, e Anacronte tem servos em todas as eras.",
            "Um nome novo aparece na lista dos fundadores de Véspera, gravada na pedra da praça.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2),
        Ato(3, "A Véspera que caiu", "Viajar ao fim.",
            "A clepsidra se abre numa Véspera de cinza, no futuro em que a cidade caiu.",
            "Anacronte conhece você há muito tempo e mandou chamar você até ali.",
            "Em Véspera, alguns moradores começam a sonhar com uma cidade de cinza.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3),
        Ato(4, "A torre do relógio partido", "Mostrar que os heróis podem falhar.",
            "Uma torre existe em todas as eras ao mesmo tempo, e cada andar é uma época.",
            "Anacronte já tem cinco Fios, e a última viagem da clepsidra leva uma vida a menos.",
            "O relógio da Ordem do Limiar para, e ninguém consegue acertá-lo.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4),
        Ato(5, "O dia em que tudo parou", "A queda e o preço da virada.",
            "Metade de Véspera congelou no meio de um passo, e o som do sino ficou no ar.",
            "Só alguém que não devia existir nesta era pode fazer o tempo andar de novo.",
            "Véspera volta a andar, e todo mundo sente que perdeu um minuto que não sabe qual foi.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5, elenco=("bras",)),
        Ato(6, "Anacronte", "Clímax e revelação.",
            "A última gota da clepsidra leva ao fim do tempo, onde alguém reescreve a Costura.",
            "Anacronte é Tácito Rubrica de uma linha do tempo que acabou, e a Costura foi feita por três.",
            "Véspera sente o destino dos Fios-Mestres, e uma página em branco aponta para o Avesso.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="A",
    rank="S",
)
