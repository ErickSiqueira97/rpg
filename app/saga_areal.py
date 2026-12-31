"""Saga 6 — O Herdeiro da Areia Lenta (Fase C4 do plano de 08/12). Rank A, níveis 11 a 14.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
a família que recebe uma terra valiosa como armadilha, a traição por dentro e o herdeiro que foge para o deserto
e vira líder profético; e o príncipe exilado que ganha o poder de mandar, lidera uma rebelião de máscara e tem
um plano final de sacrifício. Teste do disfarce: não há especiaria, nem vermes gigantes, nem olho que manda. O
deserto é de areia de tempo, a "voz" é uma palavra escrita na língua, e cada ordem apaga alguém da memória dele.

Fio das sagas anteriores: a moeda do Gume dizia "A terceira tinha coroa. A quarta terá um herdeiro". Quem
assina "A." escreve na língua do herdeiro a Voz de Mando. O que o personagem fez no Gume e em Urdume muda a
entrada de alguns atos.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "herdeiro-da-areia-lenta"
_CICATRIZ = "cicatriz-do-multiverso"
_URDUME = "cerco-de-urdume"
_FERRUGEM = "coroa-de-ferrugem"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- O Areal das Horas é um deserto em que a areia é tempo: ela corre morro acima, em direção à Grande Ampulheta, uma torre de vidro do tamanho de uma montanha. Quem pisa na areia lenta envelhece devagar; quem cai na areia ligeira envelhece um ano numa tarde.
- O Conselho dos Ponteiros governa os mundos vizinhos e vende o vidro de tempo do Areal. Ele deu o feudo do Areal à Casa Alvarenga como presente, mas era uma armadilha: a Casa Bragante, rival, já tinha a ordem secreta de tomar o feudo e matar a família.
- O duque Teobaldo Alvarenga é um homem justo e cansado. O herdeiro, Ciro Alvarenga, tem dezesseis anos. A tutora, Ilda Gaveta, ensina o menino a ler o vento e a mentir para sobreviver.
- O Mestre Ampulheiro da Casa, Tadeu Grão, é o traidor: a Casa Bragante tem a filha dele presa numa ampulheta de areia ligeira, e cada dia que ele demora custa um ano da menina.
- No deserto vivem os Errantes do Vidro, nômades que sopram vidro de areia de tempo. A profecia deles fala de 'um menino que manda no vento'. A profecia foi escrita por uma velha errante, Mãe Cascalho, para dar esperança ao povo; ela não acreditava nela até Ciro aparecer.
- Uma carta assinada "A." chega a Ciro no deserto e escreve na língua dele a Voz de Mando: quem ouve a voz obedece. Cada ordem apaga da memória de Ciro uma pessoa que o ama. Ele começa pelos que estão longe e chega, no fim, à tutora.
- Ciro vira o Sem-Rosto, líder mascarado da rebelião do Areal. O plano final dele: mandar o Areal inteiro odiá-lo, unir as casas contra ele e se enterrar na Grande Ampulheta, porque só um corpo com a Voz para a areia que vaza do Areal para os outros mundos. Ele acredita que é sacrifício. Quem assina "A." quer que a Ampulheta, cheia da Voz, vire uma porta que manda no tempo: a quarta tentativa sem dungeon.
- Nenhum final é limpo: quebrar a Ampulheta solta o tempo do Areal sobre os vizinhos; virá-la faz o Areal recomeçar e esquecer; selar Ciro dentro dela para a areia, ao preço dele.
"""

ELENCO = (
    ("ciro", {"nome": "Ciro Alvarenga", "papel": "herdeiro da Casa Alvarenga, o Sem-Rosto", "grupo": "alvarenga"}),
    ("ilda", {"nome": "Ilda Gaveta", "papel": "tutora do herdeiro", "grupo": "alvarenga"}),
    ("cascalho", {"nome": "Mãe Cascalho", "papel": "velha dos Errantes do Vidro", "grupo": "errantes"}),
    ("tadeu", {"nome": "Tadeu Grão", "papel": "Mestre Ampulheiro da Casa Alvarenga", "grupo": "alvarenga"}),
    ("bragante", {"nome": "Leocádia Bragante", "papel": "matriarca da Casa Bragante", "grupo": "bragante"}),
)

GRUPOS = (
    ("alvarenga", "Casa Alvarenga"),
    ("bragante", "Casa Bragante"),
    ("errantes", "os Errantes do Vidro"),
    ("conselho", "o Conselho dos Ponteiros"),
)

_TITULO = "O Herdeiro da Areia Lenta"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="areal-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: O feudo envenenado",
    place="Palácio de Vidraça, no Areal das Horas",
    objective=(
        "A Casa Alvarenga mal assumiu o Areal das Horas, e no palácio de Vidraça uma porta do jardim amanheceu destrancada por dentro. Quem a abriu janta à mesa do duque. Olhe bem para cada prato."
    ),
    beats=(
        "Você chega a Vidraça, cidade de vidro no Areal das Horas, como escolta da Casa Alvarenga, que acaba de receber o feudo do Conselho dos Ponteiros. A areia do deserto corre morro acima, em direção a uma torre de vidro do tamanho de uma montanha.",
        "O duque Teobaldo Alvarenga agradece o presente e desconfia dele. O herdeiro, Ciro, tem dezesseis anos e faz perguntas demais; a tutora, Ilda Gaveta, ensina o menino a ler o vento.",
        "No palácio, as ampulhetas da casa marcam horas erradas, e uma porta do jardim ficou destrancada por dentro. O Mestre Ampulheiro da Casa confere as ampulhetas mais vezes do que precisa e, quando acha que ninguém olha, aperta um caco de vidro pendurado no pescoço.",
        "Pela cidade correm boatos de que a Casa Bragante, rival dos Alvarenga, comprou metade dos guardas, e de que o Conselho sabe.",
        "O protagonista decide o destino do traidor: expor ao duque, poupá-lo em troca de saber o plano da Casa Bragante, ou deixá-lo ir salvar a filha.",
    ),
    span="cerca de 12 turnos",
    recommended_level=11,
    markers=(
        ("palacioConhecido", "O Palácio de Vidraça conhecido", "narrativo"),
        ("traidorIdentificado", "Quem trai os Alvarenga descoberto", "narrativo"),
        ("destinoDoTraidor", "Destino de Tadeu, o traidor, decidido", "final"),
    ),
    marcos_extras=(
        ("palacioConhecido", {"pericia": "investigacao"}),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "tadeu",
            "perfil": "civil",
            "nomePublico": "Mestre Ampulheiro de mãos trêmulas",
            "referencia": "Mestre Ampulheiro",
            "nomeReal": "Tadeu Grão, o traidor da Casa Alvarenga",
            "identidade": "vai abrir o palácio à Casa Bragante na noite certa, porque a filha dele está presa numa ampulheta de areia ligeira e envelhece um ano por dia",
            "segredo": "carrega um caco de vidro com um fio de cabelo branco dentro: o cabelo da filha, que tem nove anos",
            "termos": ["trai os alvarenga", "filha presa"],
            "locais": ["palacio", "jardim", "sala das ampulhetas", "porta do jardim"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "traidorIdentificado",
            "pistas": [
                {"id": "ampulhetas", "metodo": "observar", "cd": 16, "peso": 1,
                 "texto": "As ampulhetas da casa foram todas viradas na mesma hora errada: alguém marcou uma noite."},
                {"id": "caco", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "No bolso do Mestre Ampulheiro, um caco de vidro com um fio de cabelo branco dentro e um nome de menina na borda."},
                {"id": "filha", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "Perguntado da família, o Mestre Ampulheiro diz que a filha 'está ficando velha depressa' e começa a chorar."},
                {"id": "porta", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "A porta do jardim tem areia ligeira na fechadura, e só o Mestre Ampulheiro guarda essa areia."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I na chegada da Casa Alvarenga a Vidraça, com a areia correndo morro acima e o duque Teobaldo "
        "recebendo as chaves do palácio. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = (
    {"se": {"outraSaga": (_FERRUGEM, "coroa_quebrada")}, "efeitos": (
        {"tipo": "nota", "texto": "A notícia da coroa quebrada no Gume chegou ao Areal: o Conselho dos Ponteiros sabe o nome do protagonista e o observa."},
    )},
    {"se": {"outraSaga": (_FERRUGEM, "isolda_salva")}, "efeitos": (
        {"tipo": "pista", "texto": "Uma carta de Isolda Rubra, salva no Gume, avisa: 'quem paga com A. já escreveu a palavra seguinte. É herdeiro.'"},
    )},
)

MARCAS_ATO_1 = (
    {"id": "tadeu_exposto_ao_duque", "descricao": "Tadeu foi exposto ao duque Teobaldo.", "grupoExclusivo": "traidor",
     "texto": r"\b(expo\w*|denunci\w*|cont\w*|revel\w*|entreg\w*)\b.{0,40}\b(duque|teobaldo|alvarenga)\b",
     "reputacao": {"alvarenga": 1}, "relacoes": {"tadeu": -2, "ilda": 1}},
    {"id": "tadeu_poupado_pelo_plano", "descricao": "Tadeu foi poupado em troca do plano da Casa Bragante.", "grupoExclusivo": "traidor",
     "texto": r"\b(poup\w*|troca|acordo|plano)\b",
     "relacoes": {"tadeu": 1}},
    {"id": "tadeu_solto", "descricao": "Tadeu foi deixado ir salvar a filha.", "grupoExclusivo": "traidor",
     "texto": r"\b(deix\w* (ele )?ir|solt\w*|salv\w* a filha|liber\w*)\b",
     "reputacao": {"alvarenga": -1}, "relacoes": {"tadeu": 3}},
    {"id": "tadeu_desmascarado", "descricao": "O Mestre Ampulheiro foi reconhecido como traidor.", "atorRevelado": "tadeu"},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="areal-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: A noite das areias",
    place="Muralhas de Vidraça, no Areal das Horas",
    objective=(
        "A Casa Bragante entra de noite em Vidraça pelas portas que deviam estar fechadas, e o duque manda você tirar o filho dele dali. Um guia do deserto conhece o único caminho seguro, e tem pressa demais."
    ),
    beats=(
        "Na noite marcada, a Casa Bragante entra em Vidraça pelas portas que deviam estar fechadas. O vidro da cidade estoura em chuva, e o duque Teobaldo manda você tirar o filho dali.",
        "Ciro e a tutora Ilda correm pelas muralhas; a cidade arde em luz de vidro derretido. Um guia do deserto oferece o único caminho seguro pela areia lenta. Cobra adiantado e guarda as moedas sem contar, numa bolsa do cinto que ele mantém virada para dentro.",
        "Do alto da muralha se vê o duque cair no pátio. Ciro quer voltar; Ilda o segura pelo braço e não chora.",
        "No portão da areia, o Capitão-Lâmina de Bragante, um duelista de armadura espelhada que reflete a luz de quem o encara, barra a fuga. Pode ser enfrentado, cegado pelo próprio reflexo ou contornado pela areia ligeira.",
        "O protagonista decide o destino do herdeiro: fugir com ele para o deserto, entregá-lo ao Conselho dos Ponteiros em troca de proteção, ou escondê-lo na cidade.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=12,
    final_enemy=("capitao_lamina_bragante", "Capitão-Lâmina de Bragante", 100, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 8), ("qtdDados", 3), ("danoMod", 5), ("tipoDano", "cortante")),
    markers=(
        ("fugaComecada", "A fuga pelas muralhas começou", "narrativo"),
        ("guiaIdentificado", "Quem guia os atacantes descoberto", "narrativo"),
        ("capitaoSuperado", "Capitão-Lâmina de Bragante superado", "inimigo"),
        ("destinoDoHerdeiro", "Destino do herdeiro decidido", "final"),
    ),
    marcos_extras=(
        ("fugaComecada", {"pericia": "atletismo"}),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "guia",
            "perfil": "contrabandista",
            "nomePublico": "guia do deserto de lenço no rosto",
            "referencia": "guia do deserto",
            "nomeReal": "guia que serve aos dois lados",
            "identidade": "guiou os soldados de Bragante até a cidade e agora guia o herdeiro para fora, porque cobra dos dois lados e quer viver",
            "segredo": "tem no cinto duas bolsas de pagamento, uma com o brasão de Bragante e outra vazia, esperando o dos Alvarenga",
            "termos": ["serve aos dois lados", "guiou bragante"],
            "locais": ["muralha", "portao da areia", "duna", "escada"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "guiaIdentificado",
            "pistas": [
                {"id": "bolsa", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "No cinto do guia, uma bolsa cheia com o brasão de Bragante e outra vazia, aberta, esperando."},
                {"id": "pegadas", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "As pegadas dos atacantes na areia lenta seguem um caminho que só alguém do deserto conheceria."},
                {"id": "pressa", "metodo": "observar", "cd": 16, "peso": 1,
                 "texto": "O guia não olha para trás nenhuma vez, como quem já sabe o que vai ver."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II no meio da noite, com a Casa Bragante entrando em Vidraça e o vidro da cidade estourando em chuva. "
        "Mostre o duque Teobaldo mandando o protagonista salvar o filho. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "tadeu_poupado_pelo_plano"}, "efeitos": (
        {"tipo": "pista", "texto": "Tadeu contou o plano: Bragante entra pelo jardim e pelo portão da areia; a muralha do leste fica sem ninguém."},
    )},
    {"se": {"marca": "tadeu_exposto_ao_duque"}, "efeitos": (
        {"tipo": "nota", "texto": "O duque mandou prender Tadeu, mas a Casa Bragante já sabia: atacou uma hora antes do combinado."},
    )},
    {"se": {"marca": "tadeu_solto"}, "efeitos": (
        {"tipo": "elenco", "id": "tadeu", "nota": "voltou de madrugada com a filha velha nos braços para mostrar o caminho do leste"},
    )},
)

MARCAS_ATO_2 = (
    {"id": "capitao_cegado", "descricao": "O Capitão-Lâmina foi superado sem ser morto.", "inimigoSuperado": "capitao_lamina_bragante"},
    {"id": "capitao_morto", "descricao": "O Capitão-Lâmina foi morto.", "inimigoCaido": "capitao_lamina_bragante",
     "reputacao": {"bragante": -2}},
    {"id": "herdeiro_no_deserto", "descricao": "Você fugiu com o herdeiro para o deserto.", "grupoExclusivo": "herdeiro",
     "texto": r"\b(fug\w*|lev\w*|corr\w*)\b.{0,40}\b(deserto|dunas|areia)\b",
     "reputacao": {"alvarenga": 1}, "relacoes": {"ciro": 2, "ilda": 1}},
    {"id": "herdeiro_com_conselho", "descricao": "O herdeiro foi entregue ao Conselho dos Ponteiros.", "grupoExclusivo": "herdeiro",
     "texto": r"\b(entreg\w*|lev\w*)\b.{0,40}\b(conselho|ponteiros)\b",
     "reputacao": {"conselho": 2, "alvarenga": -1}, "relacoes": {"ciro": -2, "ilda": -2}},
    {"id": "herdeiro_escondido", "descricao": "O herdeiro foi escondido na cidade.", "grupoExclusivo": "herdeiro",
     "texto": r"\b(escond\w*|abrig\w*)\b.{0,40}\b(cidade|vidraca|casa|porao)\b",
     "relacoes": {"ciro": 1}},
    {"id": "guia_desmascarado", "descricao": "O guia foi pego servindo aos dois lados.", "atorRevelado": "guia"},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="areal-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: Os Errantes do Vidro",
    place="Acampamento dos Errantes do Vidro, nas dunas do Areal",
    objective=(
        "No fundo do deserto, os Errantes do Vidro recebem Ciro com medo e com festa: a profecia deles fala de um menino que manda no vento. Ela chegou na hora certa demais. Pergunte à velha que a guarda onde a ouviu."
    ),
    beats=(
        "Os Errantes do Vidro vivem entre dunas que andam, soprando vidro de areia de tempo em fornos de pedra. Eles recebem Ciro e Ilda com medo e com festa.",
        "A profecia dos Errantes fala de 'um menino que manda no vento' e chegou na hora certa demais. A velha que guarda a profecia evita contar onde a ouviu e, quando alguém insiste, aperta contra o peito um vidro soprado em forma de lágrima.",
        "Uma carta chega a Ciro pelo vento, dobrada como as do Gume e de Urdume, assinada 'A.'. Quando ele a lê, uma palavra fica escrita na língua dele. Ele manda o fogo apagar, e o fogo apaga. Ele esquece o nome do pai.",
        "Na beira do acampamento, o Escaravelho das Horas, um besouro do tamanho de uma casa que come areia lenta e deixa areia ligeira, ataca os fornos. Pode ser enfrentado, guiado para longe ou acalmado com vidro soprado.",
        "O protagonista decide o destino da profecia: deixar o povo crer em Ciro, desmentir a profecia em público, ou usar a profecia com regras para o menino não mandar em ninguém sem pedir.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=12,
    final_enemy=("escaravelho_das_horas", "Escaravelho das Horas", 108, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 3), ("danoMod", 5), ("tipoDano", "perfurante"),
                       ("resistencias", ("contundente",))),
    markers=(
        ("acampamentoAlcancado", "O acampamento dos Errantes alcançado", "narrativo"),
        ("profetisaIdentificada", "Quem escreveu a profecia descoberto", "narrativo"),
        ("escaravelhoSuperado", "Escaravelho das Horas superado", "inimigo"),
        ("destinoDaProfecia", "Destino da profecia decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "nenhuma")),
    atores=(
        {
            "id": "cascalho",
            "perfil": "civil",
            "nomePublico": "velha errante que guarda a profecia",
            "referencia": "velha errante",
            "nomeReal": "Mãe Cascalho, que inventou a profecia",
            "identidade": "escreveu ela mesma a profecia, há trinta anos, para o povo ter esperança numa seca de tempo; nunca acreditou nela até Ciro aparecer",
            "segredo": "guarda o primeiro rascunho da profecia, com rasuras e a letra dela, num vidro soprado em forma de lágrima",
            "termos": ["inventou a profecia", "rascunho da profecia"],
            "locais": ["acampamento", "forno", "tenda da profecia", "duna"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "profetisaIdentificada",
            "pistas": [
                {"id": "rascunho", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "Dentro de um vidro em forma de lágrima, o rascunho da profecia, cheio de rasuras, com a letra da velha."},
                {"id": "palavras", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "A velha recita a profecia e erra uma palavra, depois corrige para a versão que o povo canta."},
                {"id": "olhar", "metodo": "observar", "cd": 16, "peso": 1,
                 "texto": "Quando o povo se ajoelha para Ciro, a velha é a única que fica de pé, branca de susto."},
                {"id": "forno", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "No forno mais velho, vidros com frases riscadas: tentativas de uma profecia que ainda não tinha forma."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III nas dunas que andam, com o acampamento dos Errantes do Vidro aparecendo entre fornos de pedra "
        "e o povo cantando a profecia. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "herdeiro_no_deserto"}, "efeitos": (
        {"tipo": "elenco", "id": "ciro", "nota": "chegou ao acampamento ao lado do protagonista, de lenço no rosto"},
        {"tipo": "elenco", "id": "ilda", "nota": "não larga o braço do menino"},
    )},
    {"se": {"marca": "herdeiro_com_conselho"}, "efeitos": (
        {"tipo": "nota", "texto": "O Conselho dos Ponteiros perdeu Ciro no caminho: ele fugiu sozinho para o deserto e chegou aos Errantes antes do protagonista, desconfiado dele."},
    )},
    {"se": {"marca": "capitao_morto"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "escaravelho_das_horas", "vida": 4, "ataque": 0,
         "nota": "A Casa Bragante quer vingança pelo Capitão-Lâmina e espantou os escaravelhos do sul para o acampamento."},
    )},
    {"se": {"outraSaga": (_URDUME, "muralhas_justas")}, "efeitos": (
        {"tipo": "pista", "texto": "Você já viu anos fiados em linha em Urdume: a areia ligeira do escaravelho é o mesmo tipo de tempo, só que solto."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "profecia_mantida", "descricao": "O povo continuou crendo que Ciro é o menino da profecia.", "grupoExclusivo": "profecia",
     "texto": r"\b(deix\w* (o povo )?crer|mant\w*|confirm\w*|abenco\w*)\b",
     "reputacao": {"errantes": 2}, "relacoes": {"cascalho": -1, "ciro": 1}},
    {"id": "profecia_desmentida", "descricao": "A profecia foi desmentida em público.", "grupoExclusivo": "profecia",
     "texto": r"\b(desment\w*|revel\w*|expo\w*|cont\w* a verdade)\b",
     "reputacao": {"errantes": -1}, "relacoes": {"cascalho": 1, "ciro": -1}},
    {"id": "profecia_com_regras", "descricao": "A profecia foi usada com regras: Ciro só manda em quem pede.", "grupoExclusivo": "profecia",
     "texto": r"\b(regra\w*|limit\w*|so manda|pedir|pacto)\b",
     "reputacao": {"errantes": 1}, "relacoes": {"cascalho": 2, "ilda": 1}},
    {"id": "escaravelho_guiado", "descricao": "O Escaravelho das Horas foi superado sem ser morto.", "inimigoSuperado": "escaravelho_das_horas",
     "reputacao": {"errantes": 1}},
    {"id": "escaravelho_morto", "descricao": "O Escaravelho das Horas foi morto.", "inimigoCaido": "escaravelho_das_horas"},
    {"id": "cascalho_revelada", "descricao": "Mãe Cascalho contou que escreveu a profecia.", "atorRevelado": "cascalho"},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="areal-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: O Sem-Rosto",
    place="Mina de Vidro Fundo, no Areal das Horas",
    objective=(
        "Ciro virou o Sem-Rosto, o mascarado que a rebelião do Areal obedece sem discutir, e a cada ordem ele esquece alguém. Desça com ele à Mina de Vidro Fundo. Repare quantos nomes ele ainda acerta."
    ),
    beats=(
        "A rebelião do Areal toma as minas de vidro da Casa Bragante uma a uma. Quem a lidera é o Sem-Rosto, um mascarado que dá ordens e é obedecido sem discussão.",
        "Na Mina de Vidro Fundo, o Sem-Rosto fala com você e não lembra do seu nome, ou lembra errado. A máscara fala às vezes com outra voz, e ele a ajeita no queixo como quem veste uma coisa emprestada.",
        "Os rebeldes contam que o Sem-Rosto manda até no vento, e que depois de cada vitória ele pergunta quem são as pessoas à volta dele.",
        "No fundo da mina, o Comandante de Vidro, general da Casa Bragante com o corpo coberto de vidro de tempo, defende a última galeria. Pode ser enfrentado, quebrado com som ou convencido a render a mina.",
        "O protagonista decide o destino da Voz de Mando: arrancar a palavra da língua de Ciro, deixá-la com ele, ou ensinar o menino a usá-la com limite.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=13,
    final_enemy=("comandante_de_vidro", "Comandante de Vidro", 114, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 12), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante", "perfurante"))),
    markers=(
        ("minaTomada", "A Mina de Vidro Fundo alcançada", "narrativo"),
        ("mascaraIdentificada", "Quem está por baixo da máscara descoberto", "narrativo"),
        ("comandanteSuperado", "Comandante de Vidro superado", "inimigo"),
        ("destinoDaVoz", "Destino da Voz de Mando de Ciro decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "total")),
    atores=(
        {
            "id": "mascara",
            "perfil": "guarda",
            "nomePublico": "o Sem-Rosto",
            "referencia": "Sem-Rosto",
            "nomeReal": "Ilda Gaveta, que usa a máscara quando Ciro esquece demais",
            "identidade": "a tutora veste a máscara nos dias em que Ciro esquece tanto que não consegue mais comandar; os rebeldes não sabem que o Sem-Rosto são dois",
            "segredo": "a máscara tem por dentro duas marcas de queixo: uma de menino e uma de mulher, gastas em lugares diferentes",
            "termos": ["sao dois", "ilda na mascara"],
            "locais": ["mina", "galeria", "tenda do sem-rosto", "poco da mina"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "mascaraIdentificada",
            "pistas": [
                {"id": "queixo", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "Por dentro, a máscara tem duas marcas de uso: uma pequena, de queixo de menino, e outra maior, mais antiga."},
                {"id": "voz", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "O Sem-Rosto que dá as ordens da manhã é mais baixo do que o da noite, e não manda no vento."},
                {"id": "nome", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "Perguntado da tutora, o Sem-Rosto diz 'ela está descansando' com a voz de Ilda, e se corrige."},
                {"id": "tenda", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "Na tenda do Sem-Rosto há duas camas, e numa delas um caderno com nomes riscados, um por vitória."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV na entrada da Mina de Vidro Fundo, com os rebeldes do Areal gritando o nome do Sem-Rosto e o "
        "mascarado erguendo a mão para o vento parar. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "profecia_com_regras"}, "efeitos": (
        {"tipo": "pista", "texto": "Pela regra combinada com os Errantes, o Sem-Rosto só manda em quem pede: o Comandante de Vidro pode pedir para render a mina."},
    )},
    {"se": {"marca": "profecia_mantida"}, "efeitos": (
        {"tipo": "nota", "texto": "Os Errantes adoram o Sem-Rosto e fazem qualquer coisa que ele mande. Ele já esqueceu metade dos nomes do acampamento."},
    )},
    {"se": {"marca": "escaravelho_morto"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "comandante_de_vidro", "vida": 4, "ataque": 1,
         "nota": "Sem o Escaravelho, a areia lenta ficou parada nas minas: o vidro do Comandante endureceu."},
    )},
    {"se": {"relacao": ("ilda", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "ilda", "nota": "procura o protagonista em segredo, antes da batalha, com um caderno de nomes riscados"},
    )},
)

MARCAS_ATO_4 = (
    {"id": "voz_arrancada", "descricao": "A Voz de Mando foi arrancada da língua de Ciro.", "grupoExclusivo": "voz",
     "texto": r"\b(arranc\w*|tir\w*|apag\w*|queim\w*)\b.{0,40}\b(voz|palavra|lingua)\b",
     "reputacao": {"errantes": -1}, "relacoes": {"ciro": -1, "ilda": 2}},
    {"id": "voz_mantida", "descricao": "A Voz de Mando ficou com Ciro.", "grupoExclusivo": "voz",
     "texto": r"\b(deix\w*|mant\w*|fic\w* com (ele|ciro))\b",
     "reputacao": {"errantes": 1}, "relacoes": {"ciro": 1, "ilda": -1}},
    {"id": "voz_com_limite", "descricao": "Você ensinou Ciro a usar a Voz com limite.", "grupoExclusivo": "voz",
     "texto": r"\b(ensin\w*|limit\w*|regra\w*|so (uma|em quem))\b",
     "relacoes": {"ciro": 2, "ilda": 1}},
    {"id": "comandante_rendido", "descricao": "O Comandante de Vidro foi superado sem ser morto.", "inimigoSuperado": "comandante_de_vidro",
     "reputacao": {"bragante": 1}},
    {"id": "comandante_morto", "descricao": "O Comandante de Vidro foi morto.", "inimigoCaido": "comandante_de_vidro",
     "reputacao": {"bragante": -1}},
    {"id": "mascara_revelada", "descricao": "Descobriu-se que Ilda também usa a máscara do Sem-Rosto.", "atorRevelado": "mascara",
     "relacoes": {"ilda": 1}},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="areal-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: O Conselho dos Ponteiros",
    place="Paço dos Ponteiros, na beira do Areal",
    objective=(
        "No Paço dos Ponteiros, Leocádia Bragante quer a cabeça do Sem-Rosto, e o julgamento começa sem o réu. Ilda Gaveta chega sozinha e pede para falar com você longe do Conselho."
    ),
    beats=(
        "O Paço dos Ponteiros é um palácio de relógios parados, na beira do Areal, onde o Conselho decide quanto vale o tempo dos mundos. As casas Bragante e Alvarenga são chamadas para julgar o Sem-Rosto.",
        "Leocádia Bragante, matriarca da casa rival, exige a cabeça do mascarado. Ilda Gaveta chega sozinha ao Paço, sem Ciro, e sabe mais do que diz. Ela guarda uma folha dobrada dentro da manga e não a solta nem para cumprimentar o Conselho.",
        "Pelo Paço corre um boato: o Sem-Rosto vai mandar o Areal inteiro odiá-lo. Nos relógios parados do Conselho, um deles anda para trás.",
        "Na sala do julgamento, o Guarda-Mor dos Ponteiros, um gigante de ponteiros de relógio que pune quem atrasa o Conselho, protege a porta. Pode ser enfrentado, parado com a hora certa ou convencido a abrir.",
        "O protagonista decide o destino do plano final de Ciro: impedir o sacrifício, ajudar o menino a cumprir o plano, ou contar o plano ao povo do Areal.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=13,
    final_enemy=("guarda_mor_ponteiros", "Guarda-Mor dos Ponteiros", 120, 19),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 3), ("danoMod", 6), ("tipoDano", "contundente")),
    markers=(
        ("pacoAlcancado", "O Paço dos Ponteiros alcançado", "narrativo"),
        ("planoDescoberto", "O plano final de Ciro descoberto", "narrativo"),
        ("guardaMorSuperado", "Guarda-Mor dos Ponteiros superado", "inimigo"),
        ("destinoDoPlano", "Destino do plano final e do sacrifício de Ciro decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "ilda",
            "perfil": "civil",
            "nomePublico": "Ilda Gaveta",
            "referencia": "tutora Ilda",
            "nomeReal": "Ilda, que conhece o plano final do menino",
            "identidade": "sabe que Ciro vai mandar o Areal odiá-lo e se enterrar na Grande Ampulheta para parar a areia que vaza para os outros mundos, e que ele já esqueceu dela",
            "segredo": "carrega a última página do caderno de nomes de Ciro: só falta um nome riscar, e é o dela",
            "termos": ["plano final", "enterrar na ampulheta"],
            "locais": ["paco", "sala do julgamento", "galeria dos relogios", "porta do conselho"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "planoDescoberto",
            "pistas": [
                {"id": "pagina", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "No bolso de Ilda, a última página do caderno de nomes: todos riscados, menos um, 'Ilda'."},
                {"id": "relogio", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "O relógio do Paço que anda para trás marca o dia e a hora em que a Grande Ampulheta vai virar."},
                {"id": "olhos", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "Ilda olha para a janela que dá para a Grande Ampulheta como quem se despede."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V no Paço dos Ponteiros, com as casas Bragante e Alvarenga chegando para o julgamento do Sem-Rosto e "
        "os relógios parados do Conselho. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "voz_com_limite"}, "efeitos": (
        {"tipo": "pista", "texto": "Ciro, que aprendeu a mandar com limite, ainda lembra de você: deixou com você um recado para Ilda."},
    )},
    {"se": {"marca": "voz_arrancada"}, "efeitos": (
        {"tipo": "nota", "texto": "Sem a Voz, Ciro perdeu metade da rebelião, mas parou de esquecer. O Conselho acha que o Sem-Rosto está fraco."},
    )},
    {"se": {"marca": "mascara_revelada"}, "efeitos": (
        {"tipo": "elenco", "id": "ilda", "nota": "veio ao Paço sem máscara e não esconde mais quem é"},
    )},
    {"se": {"marca": "comandante_morto"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "guarda_mor_ponteiros", "vida": 4, "ataque": 1,
         "nota": "A Casa Bragante pediu vingança pelo Comandante, e o Conselho reforçou o Guarda-Mor."},
    )},
    {"se": {"reputacao": ("bragante", ">=", 1)}, "efeitos": (
        {"tipo": "elenco", "id": "bragante", "nota": "lembra que o protagonista poupou os dela e aceita ouvir antes de condenar"},
    )},
)

MARCAS_ATO_5 = (
    {"id": "plano_impedido", "descricao": "Você decidiu impedir o sacrifício de Ciro.", "grupoExclusivo": "plano",
     "texto": r"\b(imped\w*|par\w* o plano|nao deix\w*|salv\w* (o menino|ciro))\b",
     "relacoes": {"ilda": 2, "ciro": 1}},
    {"id": "plano_ajudado", "descricao": "Você decidiu ajudar Ciro a cumprir o plano.", "grupoExclusivo": "plano",
     "texto": r"\b(ajud\w*|cumpr\w*|apoi\w*)\b.{0,40}\b(ciro|menino|plano|sacrificio)\b",
     "reputacao": {"conselho": 1}, "relacoes": {"ilda": -2, "ciro": 2}},
    {"id": "plano_contado_ao_povo", "descricao": "O plano de Ciro foi contado ao povo do Areal.", "grupoExclusivo": "plano",
     "texto": r"\b(cont\w*|revel\w*|anunci\w*)\b.{0,40}\b(povo|todos|areal|errantes)\b",
     "reputacao": {"errantes": 2, "conselho": -2}, "relacoes": {"cascalho": 1}},
    {"id": "guarda_mor_parado", "descricao": "O Guarda-Mor foi superado sem ser destruído.", "inimigoSuperado": "guarda_mor_ponteiros"},
    {"id": "guarda_mor_destruido", "descricao": "O Guarda-Mor foi destruído.", "inimigoCaido": "guarda_mor_ponteiros",
     "reputacao": {"conselho": -1}},
    {"id": "ilda_aliada", "descricao": "Ilda Gaveta ficou ao seu lado.", "elencoAcompanha": "ilda", "relacoes": {"ilda": 1}},
    {"id": "pagina_de_ilda_vista", "descricao": "Ilda mostrou a página com o último nome que falta.", "atorRevelado": "ilda"},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="areal-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: A Grande Ampulheta",
    place="A Grande Ampulheta, no centro do Areal",
    objective=(
        "Ciro subiu à Grande Ampulheta para se enterrar nela, e a areia do Areal inteiro corre pelo gargalo para outros mundos. Suba a escada de vidro atrás dele. Lá em cima, o menino ainda lembra um último nome."
    ),
    beats=(
        "A Grande Ampulheta é uma torre de vidro do tamanho de uma montanha. A areia do Areal inteiro sobe por dentro dela e escorre, pelo gargalo, para fendas que dão em outros mundos.",
        "Tudo o que você fez volta aqui: o que fez com a profecia, com a Voz e com o plano. Os aliados e os rivais sobem a escada de vidro atrás de você.",
        "No gargalo, Ciro, o Herdeiro Mandante, fala com a Voz e com a voz das cartas ao mesmo tempo. Ele pode ser enfrentado, convencido pelo último nome que ainda lembra ou contido, e fica mais perigoso a cada ordem que já deu.",
        "A Ampulheta só aceita uma decisão. A vitória cobra um preço de qualquer jeito: quebrada, solta o tempo do Areal sobre os vizinhos; virada, faz o Areal recomeçar e esquecer; selada, fica com alguém dentro.",
        "Ao encerrar o ato, narre a cena final: no fundo da Ampulheta, um grão de areia que não cai, e dentro dele, escrito pequeno, 'A quarta tinha herdeiro. A quinta não precisa de ninguém: só de tempo.'",
    ),
    span="cerca de 14 a 16 turnos",
    recommended_level=14,
    final_enemy=("herdeiro_mandante", "Ciro, o Herdeiro Mandante", 128, 19),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 3), ("danoMod", 6), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("gargaloAlcancado", "O gargalo da Grande Ampulheta alcançado", "narrativo"),
        ("herdeiroSuperado", "Ciro, o Herdeiro Mandante, superado", "inimigo"),
        ("destinoDaAmpulheta", "Destino da Grande Ampulheta decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "nenhuma"), ("ruido", "alto")),
    abertura=(
        "Abra o Ato VI na base da Grande Ampulheta, com a areia do Areal subindo por dentro do vidro e Ciro visto lá no "
        "alto, no gargalo. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "Ciro, o Herdeiro Mandante, fica mais forte: "
ENTRADA_ATO_6 = (
    {"se": {"marca": "profecia_mantida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "herdeiro_mandante", "vida": 6, "ataque": 1, "nota": _ESCALA + "o Areal inteiro acredita nele e obedece."},)},
    {"se": {"marca": "voz_mantida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "herdeiro_mandante", "vida": 8, "ataque": 1, "nota": _ESCALA + "a Voz ficou com ele, e ele já não lembra de quase ninguém."},)},
    {"se": {"marca": "plano_ajudado"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "herdeiro_mandante", "vida": 6, "ataque": 1, "nota": _ESCALA + "o protagonista ajudou o plano, e a Ampulheta já está cheia da Voz."},)},
    {"se": {"marca": "comandante_morto"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "herdeiro_mandante", "vida": 6, "ataque": 0, "nota": _ESCALA + "o vidro do Comandante morto foi soprado na torre."},)},
    {"se": {"outraSaga": (_FERRUGEM, "isolda_rainha")}, "efeitos": (
        {"tipo": "escalar", "inimigo": "herdeiro_mandante", "vida": 6, "ataque": 0,
         "nota": _ESCALA + "Isolda, que reina no Gume com a coroa, mandou ferro para segurar a torre de vidro."},)},
    {"se": {"outraSaga": (_CICATRIZ, "confia_entrelinha")}, "efeitos": (
        {"tipo": "nota", "texto": "Dom Entrelinha, que o protagonista ajudou no Nó, aparece na escada e cochicha: 'A. não é um de nós três. É o que sobra de todos nós.'"},
    )},
    # Poupar muda o final: quem impediu o sacrifício e ensinou o limite pode convencer o menino pelo último nome.
    {"se": {"todas": ({"marca": "plano_impedido"}, {"nenhuma": ({"marca": "voz_mantida"},)})}, "efeitos": (
        {"tipo": "nota", "texto": "Ciro ainda lembra de um nome, o de Ilda: dito por ela, ele desce do gargalo sem luta (Persuasão)."},
        {"tipo": "elenco", "id": "ilda", "nota": "sobe a escada de vidro chamando o menino pelo nome de criança"},
    )},
    {"se": {"marca": "ilda_aliada"}, "efeitos": (
        {"tipo": "elenco", "id": "ilda", "nota": "segura a escada com os Errantes que ainda lembram do nome do Sem-Rosto"},
    )},
    {"se": {"marca": "plano_contado_ao_povo"}, "efeitos": (
        {"tipo": "elenco", "id": "cascalho", "nota": "trouxe os Errantes até a base da torre, cantando a profecia ao contrário para acordar o menino"},
    )},
)

MARCAS_ATO_6 = (
    {"id": "ampulheta_quebrada", "descricao": "A Grande Ampulheta foi quebrada, e o tempo do Areal correu solto.", "grupoExclusivo": "ampulheta",
     "texto": r"\b(quebr\w*|estour\w*|destr[uo]\w*|esmag\w*)\b",
     "reputacao": {"conselho": -2, "errantes": 1}},
    {"id": "ampulheta_virada", "descricao": "A Grande Ampulheta foi virada, e o Areal recomeçou.", "grupoExclusivo": "ampulheta",
     "texto": r"\b(vir\w* a ampulheta|vir\w*|recome\w*|invert\w*)\b",
     "reputacao": {"errantes": 2, "bragante": -1}, "relacoes": {"ciro": 1}},
    {"id": "ampulheta_selada", "descricao": "A Grande Ampulheta foi selada, com alguém dentro.", "grupoExclusivo": "ampulheta",
     "texto": r"\b(sel\w*|lacr\w*|enterr\w*|tranc\w*)\b",
     "reputacao": {"conselho": 2}, "relacoes": {"ilda": -2}},
    {"id": "ciro_salvo", "descricao": "Ciro foi superado sem morrer.", "inimigoSuperado": "herdeiro_mandante"},
    {"id": "ciro_morto", "descricao": "Ciro morreu no gargalo da Ampulheta.", "inimigoCaido": "herdeiro_mandante"},
)

AREAL = Saga(
    id=SAGA_ID,
    arco_origem=("A30", "L08"),
    titulo=_TITULO,
    genero="Intriga e fantasia do deserto",
    premissa=(
        "No Areal das Horas, a areia é tempo e corre morro acima até uma ampulheta do tamanho de uma montanha. Uma casa "
        "nobre ganha o deserto de presente e cai numa armadilha na primeira noite. O herdeiro, um menino de dezesseis "
        "anos, foge para as dunas e ganha uma voz que todos obedecem, e cada ordem dele apaga alguém que o ama. Você vai "
        "decidir até onde segui-lo."
    ),
    lore=LORE,
    atos=(
        Ato(1, "O feudo envenenado", "Apresentar o Areal e a Casa Alvarenga.",
            "Uma casa nobre recebe um deserto de presente, e as ampulhetas do palácio marcam horas erradas.",
            "O feudo é uma armadilha, e há um traidor dentro da casa.",
            "A Casa Alvarenga assume Vidraça, e a Casa Bragante some da cidade de um dia para o outro.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1, elenco=("ciro", "ilda")),
        Ato(2, "A noite das areias", "Derrubar a casa e começar a fuga.",
            "Na noite marcada, a cidade de vidro estoura em chuva, e o duque manda salvar o filho.",
            "A Casa Bragante tomou o feudo com a ordem do Conselho dos Ponteiros.",
            "A Casa Alvarenga cai, e o herdeiro some no deserto.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2, elenco=("ilda",)),
        Ato(3, "Os Errantes do Vidro", "Dar ao herdeiro um povo e um poder.",
            "No fundo do deserto, um povo espera um menino que manda no vento.",
            "Quem assina 'A.' escreveu na língua do herdeiro uma Voz que todos obedecem, e que cobra memória.",
            "Os Errantes do Vidro deixam as dunas e marcham para as minas.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3),
        Ato(4, "O Sem-Rosto", "Mostrar o preço do poder de mandar.",
            "Um mascarado lidera a rebelião do Areal e pergunta, depois de cada vitória, quem são as pessoas à volta.",
            "O Sem-Rosto são dois, e cada ordem apaga alguém da memória do herdeiro.",
            "As minas de vidro mudam de dono, e o Conselho dos Ponteiros convoca as casas.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4, elenco=("ciro",)),
        Ato(5, "O Conselho dos Ponteiros", "Revelar o plano final.",
            "O Conselho convoca as casas para julgar o Sem-Rosto, e um relógio parado anda para trás.",
            "Ciro quer ser odiado e se enterrar na Grande Ampulheta, e quem assina 'A.' quer a Ampulheta cheia da Voz.",
            "O Areal inteiro se volta para a Grande Ampulheta, e a areia começa a subir mais depressa.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5, elenco=("bragante",)),
        Ato(6, "A Grande Ampulheta", "Clímax e decisão moral.",
            "O herdeiro subiu ao gargalo da ampulheta do tamanho de uma montanha.",
            "Quem assina 'A.' quer uma porta que mande no tempo, e a quinta tentativa não precisará de ninguém.",
            "O Areal sente o destino da Grande Ampulheta, e um grão de areia que não cai fala de tempo.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="A",
)
