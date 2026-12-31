"""Saga 4 — O Cerco de Urdume (Fase C4 do plano de 08/12). Rank C, níveis 5 a 8.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
a humanidade presa atrás de muralhas contra criaturas de fora, com a verdade guardada num porão e o inimigo que
vira aliado; e o ritual que usa uma cidade inteira, com dois irmãos tentando consertar um erro e o poder que
custa vidas. Teste do disfarce: não há gigantes, nem alquimia, nem porão de casa de família. As muralhas são
tecidas com os anos de vida dos moradores, os de fora são moradores desfiados, e o ritual é um nó.

Fio da Saga 1: o documento assinado "A." dizia que a próxima ruptura não precisaria de uma dungeon. Urdume é a
segunda tentativa: uma cidade inteira sendo amarrada num Nó novo. O que o personagem fez com a Desfiadora e com
o Nó Primordial (marcas da Cicatriz) muda a entrada de alguns atos ({"outraSaga": ...}).
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "cerco-de-urdume"
_CICATRIZ = "cicatriz-do-multiverso"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- Urdume é uma cidade cercada por três anéis de muralha tecida, no meio da Planície Cardada. A planície apareceu depois que o Nó Primordial foi mexido: é um retalho de mundo que ficou entre os outros.
- As muralhas são tecidas pelas Tecelãs do Fuso com anos de vida. Aos dezesseis anos, cada morador entrega a dízima: um ano fiado em linha. Os pobres pagam mais do que um ano, e ninguém conta.
- Lá fora vagam os Desfiados, vultos de linha solta que desmancham o que tocam. Eles são moradores de Urdume: quando uma fileira da muralha se desfaz, quem deu os anos daquela fileira vira um Desfiado do lado de fora. Eles lembram da cidade e tentam voltar para casa.
- Teodoro Linho é o primeiro Desfiado que lembra o próprio nome. Ele quer voltar, não atacar.
- Dália Cardoso, guarda da muralha, deu três anos a mais na dízima para pagar o remédio do irmão, Bento. Bento, aprendiz de tecelão, descobriu e tenta puxar de volta os anos da irmã. Foi ele quem desfiou a primeira fileira.
- Na Adega do Novelo, sob a Casa do Fuso, fica o Livro dos Anos: o livro com o nome e os anos de cada morador. Junto dele, cartas com datas que ainda não chegaram, assinadas "A.", ensinam a Tecelã-Mor a amarrar os três anéis num nó só, na noite da Laçada Maior.
- Urraca Fiandeira, a Tecelã-Mor, acredita que o nó vai proteger Urdume para sempre. Na verdade, ele faria da cidade uma porta entre os mundos, sem precisar de dungeon. Quem escreve as cartas nunca aparece.
- O Capitão Rufino Ameia, da Guarda da Muralha, recebe anos do Livro dos Anos como pagamento para fechar os portões na noite da Laçada.
- Nenhum final é limpo: desfazer as muralhas devolve os anos e os Desfiados voltam a ser gente, mas a cidade fica aberta à planície; manter as muralhas mantém a cidade de pé e os Desfiados do lado de fora.
"""

ELENCO = (
    ("dalia", {"nome": "Dália Cardoso", "papel": "guarda da muralha, irmã de Bento", "grupo": "guarda_muralha"}),
    ("bento", {"nome": "Bento Cardoso", "papel": "aprendiz de tecelão", "grupo": "tecelas"}),
    ("urraca", {"nome": "Urraca Fiandeira", "papel": "Tecelã-Mor da Casa do Fuso", "grupo": "tecelas"}),
    ("teodoro", {"nome": "Teodoro Linho", "papel": "o Desfiado que lembra o próprio nome", "grupo": "desfiados"}),
    ("rufino", {"nome": "Rufino Ameia", "papel": "capitão da Guarda da Muralha", "grupo": "guarda_muralha"}),
)

GRUPOS = (
    ("tecelas", "Tecelãs do Fuso"),
    ("guarda_muralha", "Guarda da Muralha"),
    ("desfiados", "os Desfiados"),
)

_TITULO = "O Cerco de Urdume"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="urdume-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: A fileira que desfiou",
    place="Anel de dentro da muralha de Urdume",
    objective=(
        "Na noite passada, uma fileira do anel de dentro de Urdume se desfez como tricô puxado, e a Guarda culpa os Desfiados. Examine o buraco: a linha foi puxada por dentro, e no barro ficou uma mão pequena."
    ),
    beats=(
        "Você chega a Urdume, cidade cercada por três anéis de muralha tecida no meio da Planície Cardada. Na noite anterior, uma fileira do anel de dentro se desfez como tricô puxado, e a Guarda da Muralha fala em ataque dos Desfiados.",
        "Dália Cardoso, guarda da muralha, mostra o buraco: a linha não foi cortada nem roída, foi puxada por dentro. As Tecelãs do Fuso chegam para remendar e pedem silêncio.",
        "Na beira do buraco há fiapos de uma linha mais escura do que as outras, e uma marca de mão pequena no barro. Um aprendiz de tecelão parece saber demais sobre a fileira e mantém uma das mãos sempre no bolso.",
        "Do lado de fora, na planície, vultos de linha solta param diante do buraco e olham para a cidade sem entrar.",
        "O protagonista decide o destino do aprendiz que puxou o fio: entregá-lo à Tecelã-Mor, contar à irmã dele ou guardar o segredo.",
    ),
    span="cerca de 10 turnos",
    recommended_level=5,
    markers=(
        ("buracoExaminado", "Buraco da muralha examinado", "narrativo"),
        ("puxadorIdentificado", "Quem puxou o fio descoberto", "narrativo"),
        ("destinoDoAprendiz", "Destino do aprendiz Bento decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "bento",
            "perfil": "civil",
            "nomePublico": "aprendiz de tecelão de dedos feridos",
            "referencia": "aprendiz de tecelão",
            "nomeReal": "Bento Cardoso, que puxou a fileira",
            "identidade": "puxou a fileira de propósito: os três anos que a irmã deu a mais na dízima estavam tecidos ali, e ele quer devolvê-los a ela",
            "segredo": "guarda num carretel, no bolso, uma linha escura que ainda está quente, feita de anos de gente",
            "termos": ["puxou o fio", "anos da irma"],
            "locais": ["muralha", "casa do fuso", "oficina", "buraco"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "puxadorIdentificado",
            "pistas": [
                {"id": "dedos", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "Os dedos do aprendiz têm cortes finos e fundos, como quem segurou uma linha que não queria sair."},
                {"id": "carretel", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "No bolso do aprendiz há um carretel com linha escura ainda morna, igual aos fiapos da beira do buraco."},
                {"id": "irma", "metodo": "conversar", "cd": 14, "peso": 1,
                 "texto": "Perguntado da família, o aprendiz diz que a irmã é guarda e que 'pagou caro demais por ele'."},
                {"id": "barro", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "A marca de mão no barro, junto do buraco, tem o mesmo corte no polegar que o aprendiz esconde."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I no anel de dentro da muralha de Urdume, de manhã, diante do buraco da fileira desfeita. Mostre "
        "Dália Cardoso, da Guarda da Muralha, e as Tecelãs do Fuso chegando para remendar. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = (
    # Fios da Saga 1 (o mesmo personagem que esteve no Nó Primordial).
    {"se": {"outraSaga": (_CICATRIZ, "desfiadora_contida")}, "efeitos": (
        {"tipo": "nota", "texto": "O protagonista conteve a Desfiadora no Nó: os vultos de linha solta da planície o reconhecem e ficam olhando para ele."},
    )},
    {"se": {"outraSaga": (_CICATRIZ, "desfiadora_destruida")}, "efeitos": (
        {"tipo": "pista", "texto": "Você já viu a Desfiadora se desmanchar no Nó: a linha dos vultos da planície é do mesmo tipo, só que mais fraca."},
    )},
)

MARCAS_ATO_1 = (
    {"id": "bento_entregue", "descricao": "Bento foi entregue à Tecelã-Mor.", "grupoExclusivo": "aprendiz",
     "texto": r"\b(entreg\w*|lev\w*|denunci\w*)\b.{0,40}\b(urraca|tecela\w*|casa do fuso)\b",
     "reputacao": {"tecelas": 1}, "relacoes": {"bento": -2, "dalia": -1}},
    {"id": "bento_contado_a_dalia", "descricao": "Dália soube que o irmão puxou a fileira.", "grupoExclusivo": "aprendiz",
     "texto": r"\b(cont\w*|revel\w*|mostr\w*|fal\w*)\b.{0,40}\b(dalia|irma)\b",
     "relacoes": {"dalia": 1, "bento": -1}},
    {"id": "bento_acobertado", "descricao": "Você guardou o segredo de Bento.", "grupoExclusivo": "aprendiz",
     "texto": r"\b(proteg\w*|acobert\w*|guard\w* (o )?segredo|nao cont\w*|deix\w*|poup\w*)\b",
     "relacoes": {"bento": 2}},
    {"id": "bento_exposto", "descricao": "Bento foi reconhecido como quem puxou a fileira.", "atorRevelado": "bento"},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="urdume-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: A Planície Cardada",
    place="Planície Cardada, fora da muralha de Urdume",
    objective=(
        "A patrulha da Guarda sai ao amanhecer pela Planície Cardada, onde todos os rastros dos Desfiados andam para a cidade. Saia com ela. Um dos vultos carrega um brinquedo de Urdume, gasto de tanto ser apertado."
    ),
    beats=(
        "A patrulha da Guarda sai pelo portão de fora ao amanhecer. A Planície Cardada é um campo de lã cinza que range sob os pés, e os rastros dos Desfiados andam sempre em direção à cidade.",
        "O sargento da patrulha manda atirar em qualquer vulto, mas ele mesmo desvia o olhar de um deles. Antes de dar a ordem, toca o bolso da farda, onde leva um papel dobrado.",
        "Os Desfiados não atacam quem fica parado: eles tocam, e o que tocam se desmancha um pouco. Um deles carrega um brinquedo de Urdume, gasto de tanto ser apertado.",
        "No meio da planície, o Novelo Errante, um bolo de Desfiados enrolados do tamanho de uma carroça, rola atrás da patrulha. Pode ser enfrentado, desenrolado com cuidado ou despistado.",
        "Dentro do Novelo, o protagonista acha um fio com um nome bordado: o nome de alguém de Urdume. Ele decide o destino do fio de nome: levar à Tecelã-Mor, entregar a Dália, guardar ou devolver aos Desfiados.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=6,
    final_enemy=("novelo_errante", "Novelo Errante", 48, 14),
    final_enemy_stats=(("ataque", 6), ("dado", 8), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "contundente")),
    markers=(
        ("planicieCruzada", "Planície Cardada cruzada", "narrativo"),
        ("sargentoIdentificado", "O que o sargento esconde descoberto", "narrativo"),
        ("noveloSuperado", "Novelo Errante superado", "inimigo"),
        ("destinoDoFio", "Destino do fio de nome decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "nenhuma")),
    atores=(
        {
            "id": "sargento",
            "perfil": "guarda",
            "nomePublico": "sargento da patrulha",
            "referencia": "sargento",
            "nomeReal": "sargento que conversa com o pai desfiado",
            "identidade": "sai na patrulha para ver o pai, que virou Desfiado quando a fileira dele se desfez; deixa comida na planície e manda os soldados mirarem longe",
            "segredo": "carrega uma lista com os nomes dos Desfiados que reconheceu, copiada escondido do Livro dos Anos",
            "termos": ["pai desfiado", "lista de nomes"],
            "locais": ["portao", "planicie", "patrulha", "acampamento"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "sargentoIdentificado",
            "pistas": [
                {"id": "comida", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "Atrás de uma pedra da planície há pão de Urdume embrulhado, deixado ali faz pouco tempo."},
                {"id": "lista", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "No forro do casaco do sargento, uma lista de nomes copiada do Livro dos Anos, com um deles sublinhado: o sobrenome dele."},
                {"id": "mira", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "Quando um vulto de chapéu se aproxima, o sargento manda baixar as bestas antes de qualquer um atirar."},
            ],
        },
    ),
    objetos=(
        {"id": "fio_de_nome", "nome": "fio de nome", "termos": ["fio de nome", "fio bordado", "nome bordado"],
         "local": "planície", "portador": ""},
    ),
    abertura=(
        "Abra o Ato II no portão de fora de Urdume, com a patrulha da Guarda saindo para a Planície Cardada ao amanhecer. "
        "Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "bento_acobertado"}, "efeitos": (
        {"tipo": "pista", "texto": "Bento contou baixinho: os Desfiados seguem a linha de que são feitos; quem segura um fio da muralha não é atacado."},
    )},
    {"se": {"marca": "bento_contado_a_dalia"}, "efeitos": (
        {"tipo": "elenco", "id": "dalia", "nota": "pediu para ir na patrulha: quer ver com os próprios olhos o que o irmão soltou"},
    )},
    {"se": {"marca": "bento_entregue"}, "efeitos": (
        {"tipo": "nota", "texto": "Bento está preso na Casa do Fuso, e a Tecelã-Mor mandou duas tecelãs junto com a patrulha para vigiar o protagonista."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "novelo_desenrolado", "descricao": "O Novelo Errante foi desenrolado sem ser destruído.", "inimigoSuperado": "novelo_errante",
     "reputacao": {"desfiados": 1}},
    {"id": "novelo_destruido", "descricao": "O Novelo Errante foi destruído.", "inimigoCaido": "novelo_errante",
     "reputacao": {"guarda_muralha": 1, "desfiados": -1}},
    {"id": "fio_com_urraca", "descricao": "O fio de nome foi entregue à Tecelã-Mor.", "grupoExclusivo": "fio",
     "objeto": ("fio_de_nome", ("Urraca Fiandeira",)), "texto": r"\b(entreg\w*|lev\w*)\b.{0,40}\b(urraca|tecela\w*|casa do fuso)\b",
     "reputacao": {"tecelas": 1}, "relacoes": {"urraca": 1}},
    {"id": "fio_com_dalia", "descricao": "O fio de nome foi entregue a Dália.", "grupoExclusivo": "fio",
     "objeto": ("fio_de_nome", ("Dália Cardoso",)), "texto": r"\b(entreg\w*|d(ei|ou))\b.{0,40}\b(dalia|guarda)\b",
     "relacoes": {"dalia": 1}},
    {"id": "fio_devolvido", "descricao": "O fio de nome foi devolvido aos Desfiados.", "grupoExclusivo": "fio",
     "texto": r"\b(devolv\w*|solt\w*|d(ei|ou))\b.{0,40}\b(desfiad\w*|vulto\w*|planicie)\b",
     "reputacao": {"desfiados": 1}},
    {"id": "fio_com_protagonista", "descricao": "Você guardou o fio de nome.", "grupoExclusivo": "fio",
     "objeto": ("fio_de_nome", ("protagonista",)), "texto": r"\b(guard\w*|fic\w* com|lev\w* comigo)\b"},
    {"id": "sargento_exposto", "descricao": "O sargento foi descoberto conversando com o pai desfiado.", "atorRevelado": "sargento"},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="urdume-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: Teodoro, que lembra",
    place="Portão de Fora de Urdume",
    objective=(
        "Ao anoitecer, um Desfiado para no Portão de Fora e diz, com voz de linha esticada, que se chama Teodoro Linho e mora na Rua da Cardadeira, número nove. A Guarda quer queimá-lo. Bata na porta da casa nove."
    ),
    beats=(
        "Ao anoitecer, um Desfiado para diante do Portão de Fora e fala, com voz de linha esticada: diz que se chama Teodoro Linho e que mora na Rua da Cardadeira, número nove.",
        "A Guarda quer queimá-lo; os moradores da rua dizem que a casa nove está vazia há anos. Uma escrivã do Livro dos Anos corre para o portão com o livro debaixo do braço e o aperta contra o corpo quando alguém diz o nome Teodoro.",
        "A casa nove existe, com a mesa posta para um homem que não volta. Na parede, o retrato de Teodoro, com a mesma maneira de inclinar a cabeça que o vulto tem.",
        "A Sentinela de Fio-Duro, um boneco de muralha que as Tecelãs acordam para afastar os Desfiados, avança contra o portão e contra quem estiver ao lado de Teodoro. Pode ser enfrentada, desligada pelas Tecelãs ou enganada.",
        "O protagonista decide o destino de Teodoro: deixá-lo entrar em Urdume, mandá-lo de volta à planície ou entregá-lo à Guarda.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=6,
    final_enemy=("sentinela_fio_duro", "Sentinela de Fio-Duro", 52, 15),
    final_enemy_stats=(("ataque", 6), ("dado", 10), ("qtdDados", 1), ("danoMod", 4), ("tipoDano", "cortante")),
    markers=(
        ("teodoroOuvido", "Teodoro Linho ouvido no portão", "narrativo"),
        ("escrivaIdentificada", "Quem apaga os nomes do Livro dos Anos descoberto", "narrativo"),
        ("sentinelaSuperada", "Sentinela de Fio-Duro superada", "inimigo"),
        ("destinoDeTeodoro", "Destino de Teodoro decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "escriva",
            "perfil": "comerciante",
            "nomePublico": "escrivã de óculos rachados",
            "referencia": "escrivã do Livro dos Anos",
            "nomeReal": "escrivã que apaga os nomes de quem desfiou",
            "identidade": "raspa do Livro dos Anos o nome de cada morador cuja fileira se desfaz, a mando da Tecelã-Mor, para que ninguém ligue os Desfiados às famílias",
            "segredo": "guarda as raspas de tinta num vidro, com os nomes ainda legíveis, porque não teve coragem de jogar fora",
            "termos": ["apaga os nomes", "raspa o rol"],
            "locais": ["portao", "rol", "arquivo", "rua"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "escrivaIdentificada",
            "pistas": [
                {"id": "raspas", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "No bolso da escrivã, um vidro com raspas de tinta: dá para ler pedaços de nomes, e um deles é 'Linho'."},
                {"id": "folha", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "A folha do Livro dos Anos que a escrivã abre tem um buraco fino, raspado, bem onde deveria estar a Rua da Cardadeira."},
                {"id": "medo", "metodo": "conversar", "cd": 14, "peso": 1,
                 "texto": "A escrivã diz que nunca ouviu falar de Teodoro Linho e, sem querer, acerta o número da casa."},
                {"id": "lixo", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "No lixo da Casa do Fuso, papéis com raspas de tinta e a lista das fileiras desfeitas no ano."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III no Portão de Fora de Urdume, ao anoitecer, com um Desfiado parado diante dele dizendo o próprio "
        "nome. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "novelo_desenrolado"}, "efeitos": (
        {"tipo": "pista", "texto": "Desenrolado, o Novelo deixou um caminho na planície: os Desfiados soltos seguem você até o portão, sem atacar."},
    )},
    {"se": {"marca": "novelo_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "sentinela_fio_duro", "vida": 4, "ataque": 0,
         "nota": "Com o Novelo destruído, as Tecelãs confiam na força: a Sentinela de Fio-Duro foi reforçada."},
    )},
    {"se": {"marca": "fio_com_protagonista"}, "efeitos": (
        {"tipo": "pista", "texto": "O nome bordado no fio que você guardou é 'Teodoro Linho'."},
    )},
    {"se": {"marca": "fio_com_dalia"}, "efeitos": (
        {"tipo": "elenco", "id": "dalia", "nota": "veio ao portão com o fio de nome enrolado no pulso"},
    )},
    {"se": {"marca": "fio_com_urraca"}, "efeitos": (
        {"tipo": "elenco", "id": "urraca", "nota": "chegou ao portão antes de todos, com o fio de nome guardado na manga"},
    )},
)

MARCAS_ATO_3 = (
    {"id": "teodoro_acolhido", "descricao": "Teodoro Linho entrou em Urdume.", "grupoExclusivo": "teodoro",
     "texto": r"\b(acolh\w*|abr\w* o portao|deix\w* entrar|entr\w* comigo|lev\w* (para )?(casa|dentro))\b",
     "reputacao": {"desfiados": 2, "guarda_muralha": -1}, "relacoes": {"teodoro": 2}},
    {"id": "teodoro_mandado_embora", "descricao": "Teodoro Linho foi mandado de volta à planície.", "grupoExclusivo": "teodoro",
     "texto": r"\b(mand\w* (de volta|embora)|afast\w*|volt\w* (para|a) planicie|fech\w* o portao)\b",
     "relacoes": {"teodoro": -1}},
    {"id": "teodoro_entregue", "descricao": "Teodoro Linho foi entregue à Guarda.", "grupoExclusivo": "teodoro",
     "texto": r"\b(entreg\w*|lev\w*)\b.{0,40}\b(guarda|rufino|capitao)\b",
     "reputacao": {"guarda_muralha": 1, "desfiados": -2}, "relacoes": {"teodoro": -3, "rufino": 1}},
    {"id": "sentinela_desligada", "descricao": "A Sentinela de Fio-Duro foi superada sem ser destruída.", "inimigoSuperado": "sentinela_fio_duro"},
    {"id": "sentinela_destruida", "descricao": "A Sentinela de Fio-Duro foi destruída.", "inimigoCaido": "sentinela_fio_duro",
     "reputacao": {"tecelas": -1}},
    {"id": "escriva_exposta", "descricao": "A escrivã foi pega apagando os nomes do Livro dos Anos.", "atorRevelado": "escriva",
     "reputacao": {"tecelas": -1}},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="urdume-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: A Adega do Novelo",
    place="Adega do Novelo, sob a Casa do Fuso de Urdume",
    objective=(
        "Sob a Casa do Fuso, a Adega do Novelo guarda carretéis de linha morna, cada um com um nome. Desça com a fiandeira de olhos costurados. Ela anda no escuro melhor que qualquer um na luz."
    ),
    beats=(
        "A Adega do Novelo fica sob a Casa do Fuso, atrás de uma porta que só abre por dentro. Lá embaixo, carretéis do tamanho de barris guardam linha morna, cada um com uma etiqueta de nome.",
        "Uma fiandeira velha, de olhos costurados, cuida dos carretéis e sabe o caminho no escuro. Ela parece saber de onde vêm as cartas da mesa da Tecelã-Mor e, quando passa por elas, vira o rosto, como se ainda pudesse lê-las.",
        "O Livro dos Anos está aberto sobre a mesa: cada morador, o ano que deu e o ano que pagou a mais. Ao lado, cartas com datas que ainda não chegaram, assinadas apenas com 'A.', ensinam a amarrar os três anéis num nó só.",
        "A Guardiã do Livro, um fuso enorme que gira sozinho e enrola quem chega perto, protege o livro. Pode ser enfrentada, parada com a palavra das tecelãs ou contornada pelos corredores de carretéis.",
        "O protagonista decide o destino do Livro dos Anos: revelar à cidade, entregar à Guarda, guardar consigo ou queimar o livro.",
    ),
    span="cerca de 12 turnos",
    recommended_level=7,
    final_enemy=("guardia_do_livro", "Guardiã do Livro", 60, 15),
    final_enemy_stats=(("ataque", 7), ("dado", 8), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "contundente")),
    markers=(
        ("adegaAlcancada", "A Adega do Novelo alcançada", "narrativo"),
        ("cartasIdentificadas", "De onde vêm as cartas assinadas A. descoberto", "narrativo"),
        ("guardiaSuperada", "Guardiã do Livro superada", "inimigo"),
        ("destinoDoRol", "Destino do Livro dos Anos decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "total")),
    atores=(
        {
            "id": "fiandeira",
            "perfil": "civil",
            "nomePublico": "fiandeira velha de olhos costurados",
            "referencia": "fiandeira velha",
            "nomeReal": "fiandeira que recebe as cartas de A.",
            "identidade": "é quem acha as cartas assinadas A. todo mês, dentro de um carretel vazio que ninguém pôs ali, e as leva à Tecelã-Mor sem ler",
            "segredo": "costurou os próprios olhos para não ler as cartas, porque a primeira que leu falava da morte dela, e acertou o dia",
            "termos": ["recebe as cartas", "carretel vazio"],
            "locais": ["adega", "carreteis", "corredor", "mesa"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "cartasIdentificadas",
            "pistas": [
                {"id": "carretel", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "Num canto da adega há um carretel vazio, sem etiqueta, com o miolo oco do tamanho de uma carta dobrada."},
                {"id": "olhos", "metodo": "observar", "cd": 14, "peso": 1,
                 "texto": "Os pontos nos olhos da fiandeira são novos por cima de pontos velhos: ela os refaz sempre que afrouxam."},
                {"id": "data", "metodo": "conversar", "cd": 15, "peso": 1,
                 "texto": "A fiandeira diz que só leu uma carta na vida e que 'ela sabia o dia de hoje antes de hoje'."},
                {"id": "mesa", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "As cartas da mesa têm todas a mesma dobra e cheiro de linha morna, como se tivessem saído de um carretel."},
            ],
        },
    ),
    objetos=(
        {"id": "rol", "nome": "o Livro dos Anos", "termos": ["livro dos anos", "livro", "rol"], "local": "mesa da adega", "portador": ""},
    ),
    abertura=(
        "Abra o Ato IV diante da porta da Adega do Novelo, sob a Casa do Fuso, com o cheiro de linha morna subindo pelas "
        "frestas. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "teodoro_acolhido"}, "efeitos": (
        {"tipo": "elenco", "id": "teodoro", "nota": "desceu junto: lembra do caminho da adega, onde deu o primeiro ano"},
        {"tipo": "pista", "texto": "Teodoro sabe: a Guardiã do Livro não enxerga quem está feito de linha da muralha."},
    )},
    {"se": {"marca": "escriva_exposta"}, "efeitos": (
        {"tipo": "pista", "texto": "A escrivã desmascarada contou a senha da porta da adega: 'o fio volta ao fuso'."},
    )},
    {"se": {"marca": "teodoro_entregue"}, "efeitos": (
        {"tipo": "nota", "texto": "Teodoro foi queimado pela Guarda. Os Desfiados da planície pararam de olhar para a cidade e começaram a rondar a muralha."},
    )},
    {"se": {"marca": "sentinela_destruida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "guardia_do_livro", "vida": 4, "ataque": 1,
         "nota": "As Tecelãs perderam a Sentinela e reforçaram a Guardiã do Livro com linha nova."},
    )},
    {"se": {"relacao": ("bento", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "bento", "nota": "abriu a porta da adega por dentro, com o carretel escuro no bolso"},
    )},
)

MARCAS_ATO_4 = (
    {"id": "rol_revelado", "descricao": "O Livro dos Anos foi revelado à cidade.", "grupoExclusivo": "rol",
     "texto": r"\b(revel\w*|mostr\w*|le\w* em voz alta|public\w*|cont\w*)\b.{0,40}\b(cidade|moradores|praca|todos)\b",
     "reputacao": {"tecelas": -2, "desfiados": 1}, "relacoes": {"urraca": -2, "dalia": 1}},
    {"id": "rol_com_guarda", "descricao": "O Livro dos Anos foi entregue à Guarda da Muralha.", "grupoExclusivo": "rol",
     "objeto": ("rol", ("Rufino Ameia", "Dália Cardoso")), "texto": r"\b(entreg\w*|lev\w*)\b.{0,40}\b(guarda|rufino|capitao)\b",
     "reputacao": {"guarda_muralha": 1}, "relacoes": {"rufino": 1}},
    {"id": "rol_queimado", "descricao": "O Livro dos Anos foi queimado.", "grupoExclusivo": "rol",
     "texto": r"\b(queim\w*|destr[uo]\w*|rasg\w*)\b", "reputacao": {"tecelas": -1}, "relacoes": {"urraca": -1}},
    {"id": "rol_com_protagonista", "descricao": "Você guardou o Livro dos Anos.", "grupoExclusivo": "rol",
     "objeto": ("rol", ("protagonista",)), "texto": r"\b(guard\w*|fic\w* com|lev\w* comigo)\b"},
    {"id": "guardia_parada", "descricao": "A Guardiã do Livro foi superada sem ser destruída.", "inimigoSuperado": "guardia_do_livro"},
    {"id": "guardia_destruida", "descricao": "A Guardiã do Livro foi destruída.", "inimigoCaido": "guardia_do_livro"},
    {"id": "fiandeira_exposta", "descricao": "A fiandeira contou de onde vêm as cartas assinadas A.", "atorRevelado": "fiandeira"},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="urdume-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: A noite da Laçada",
    place="Anel do meio da muralha de Urdume",
    objective=(
        "Na noite da Laçada Maior, os três anéis de Urdume se puxam como laços de sapato, e os portões estão trancados por fora. Suba ao anel do meio, onde fica o laço principal. Lá em cima, as Tecelãs já começaram a cantar."
    ),
    beats=(
        "A lua mais longa do ano sobe sobre a Planície Cardada. As Tecelãs do Fuso cantam no alto da muralha, e os três anéis começam a se puxar uns para os outros, como laços de um sapato.",
        "Os portões estão trancados por fora e a Guarda não deixa ninguém sair. O Capitão Rufino Ameia diz que é para proteger a cidade e, enquanto fala, ajeita por baixo da farda um cinto que ninguém vê.",
        "Bento Cardoso tenta, no meio da confusão, puxar de volta os anos da irmã antes que o nó feche. Se conseguir, Dália envelhece de volta para a idade certa; se errar, a fileira inteira dela vira Desfiada.",
        "No anel do meio, o Tear de Guerra, uma máquina de tecer com braços de lança que as Tecelãs usam para puxar a muralha, guarda o laço principal. Pode ser enfrentado, emperrado ou desmontado por quem entende de tear.",
        "O protagonista decide o destino da Laçada: cortar o laço, adiar a Laçada com um acordo com as Tecelãs ou deixar que ela se complete.",
    ),
    span="cerca de 12 turnos",
    recommended_level=7,
    final_enemy=("tear_de_guerra", "Tear de Guerra", 66, 16),
    final_enemy_stats=(("ataque", 7), ("dado", 10), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "perfurante")),
    markers=(
        ("lacadaVista", "A Laçada Maior começou", "narrativo"),
        ("capitaoIdentificado", "Quem fechou os portões descoberto", "narrativo"),
        ("tearSuperado", "Tear de Guerra superado", "inimigo"),
        ("destinoDaLacada", "Destino da Laçada decidido", "final"),
    ),
    marcos_extras=(
        ("lacadaVista", {"pericia": "percepcao"}),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "rufino",
            "perfil": "guarda",
            "nomePublico": "Capitão Rufino Ameia",
            "referencia": "capitão Rufino",
            "nomeReal": "capitão pago em anos para fechar os portões",
            "identidade": "recebeu da Tecelã-Mor cinco anos tirados do Livro dos Anos, fiados num cinto, para trancar os portões na noite da Laçada e não deixar ninguém fugir do nó",
            "segredo": "usa por baixo da farda um cinto de linha morna que o deixou mais moço do que era no começo do ano",
            "termos": ["pago em anos", "fechou os portoes"],
            "locais": ["portao", "muralha", "quartel", "anel do meio"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "capitaoIdentificado",
            "pistas": [
                {"id": "cinto", "metodo": "observar", "cd": 14, "peso": 1,
                 "texto": "Por baixo da farda do capitão aparece a ponta de um cinto de linha morna, igual à dos carretéis da adega."},
                {"id": "ordem", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "No quartel, a ordem de trancar os portões tem o selo das Tecelãs, não o da Guarda, e foi assinada antes da lua subir."},
                {"id": "rosto", "metodo": "conversar", "cd": 15, "peso": 1,
                 "texto": "Os soldados velhos comentam que o capitão 'remoçou' neste ano, e ele muda de assunto quando ouve."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V no anel do meio da muralha de Urdume, na noite da Laçada Maior, com as Tecelãs cantando lá em "
        "cima e os portões trancados. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "rol_revelado"}, "efeitos": (
        {"tipo": "nota", "texto": "A cidade sabe do Livro dos Anos: moradores sobem na muralha para impedir as Tecelãs, e a Guarda não sabe de que lado ficar."},
    )},
    {"se": {"marca": "rol_com_protagonista"}, "efeitos": (
        {"tipo": "pista", "texto": "No Livro dos Anos que você guardou está escrito quantos anos o Capitão Rufino recebeu, e em que dia."},
    )},
    {"se": {"marca": "rol_com_guarda"}, "efeitos": (
        {"tipo": "nota", "texto": "O Livro dos Anos foi entregue à Guarda e sumiu do quartel na mesma noite: alguém lá dentro trabalha para as Tecelãs."},
    )},
    {"se": {"relacao": ("dalia", ">=", 1)}, "efeitos": (
        {"tipo": "elenco", "id": "dalia", "nota": "abandonou o posto no portão para procurar o irmão na muralha"},
    )},
    {"se": {"marca": "guardia_destruida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "tear_de_guerra", "vida": 4, "ataque": 1,
         "nota": "Sem a Guardiã do Livro, as Tecelãs puseram toda a linha que sobrou no Tear de Guerra."},
    )},
)

MARCAS_ATO_5 = (
    {"id": "lacada_cortada", "descricao": "O laço da Laçada Maior foi cortado.", "grupoExclusivo": "lacada",
     "texto": r"\b(cort\w*|desat\w*|rompo|rompi|romper|sabot\w*|emperr\w*)\b",
     "reputacao": {"tecelas": -2, "desfiados": 1}, "relacoes": {"urraca": -2}},
    {"id": "lacada_adiada", "descricao": "A Laçada foi adiada por um acordo com as Tecelãs.", "grupoExclusivo": "lacada",
     "texto": r"\b(adi\w*|acordo|negoci\w*|suspend\w*|tregua)\b", "reputacao": {"tecelas": 1}, "relacoes": {"urraca": 1}},
    {"id": "lacada_completa", "descricao": "A Laçada Maior se completou.", "grupoExclusivo": "lacada",
     "texto": r"\b(deix\w* (que )?(se )?complet\w*|complet\w*|termin\w*|ajud\w* as tecelas)\b",
     "reputacao": {"tecelas": 2, "desfiados": -2}, "relacoes": {"urraca": 2, "dalia": -2}},
    {"id": "dalia_aliada", "descricao": "Dália Cardoso ficou ao seu lado.", "elencoAcompanha": "dalia",
     "relacoes": {"dalia": 1}},
    {"id": "tear_emperrado", "descricao": "O Tear de Guerra foi superado sem ser destruído.", "inimigoSuperado": "tear_de_guerra"},
    {"id": "tear_destruido", "descricao": "O Tear de Guerra foi destruído.", "inimigoCaido": "tear_de_guerra"},
    {"id": "rufino_exposto", "descricao": "O Capitão Rufino foi pego com o cinto de anos.", "atorRevelado": "rufino",
     "reputacao": {"guarda_muralha": -1}, "relacoes": {"rufino": -2}},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="urdume-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: O nó sem masmorra",
    place="Praça do Fuso, no centro de Urdume",
    objective=(
        "No centro de Urdume, os três anéis formam um nó do tamanho de uma igreja, e por dentro dele se veem, de relance, outros mundos. A Tecelã-Mor está enrolada no meio. Puxe o fio certo."
    ),
    beats=(
        "Os três anéis de muralha estão puxados até a Praça do Fuso, no centro da cidade, e formam um nó do tamanho de uma igreja. Por dentro dele se vê, de relance, outros mundos: uma torre de vidro, um relógio, um céu pintado.",
        "Tudo o que você fez volta aqui: quem você acolheu, o que fez com o Livro dos Anos e com a Laçada. Os aliados e os rivais chegam à praça pelas mesmas ruas.",
        "Urraca Fiandeira está enrolada no nó, Enovelada, e fala com a voz das cartas. Ela pode ser enfrentada, convencida de que o nó não protege ninguém ou desamarrada dele, e fica mais perigosa a cada fileira que se desfez em violência.",
        "O nó só aceita uma decisão. A vitória cobra um preço de qualquer jeito: sem muralhas, Urdume fica aberta à planície; com elas, os Desfiados continuam do lado de fora.",
        "Ao encerrar o ato, narre a cena final: entre os fios do nó, uma carta nova, dobrada como as outras e assinada 'A.': 'A segunda também falhou. A terceira já tem coroa.'",
    ),
    span="cerca de 12 a 15 turnos",
    recommended_level=8,
    final_enemy=("urraca_enovelada", "Urraca Enovelada", 72, 16),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "necrotico"),
                       ("resistencias", ("contundente",))),
    markers=(
        ("noAlcancado", "O nó da Praça do Fuso alcançado", "narrativo"),
        ("urracaSuperada", "Urraca Enovelada superada", "inimigo"),
        ("destinoDasMuralhas", "Destino das muralhas de Urdume decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    abertura=(
        "Abra o Ato VI nas ruas que levam à Praça do Fuso, com os três anéis de muralha puxados até o centro da cidade e "
        "um nó do tamanho de uma igreja batendo como um coração. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "Urraca Enovelada fica mais forte: "
ENTRADA_ATO_6 = (
    {"se": {"marca": "novelo_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "urraca_enovelada", "vida": 6, "ataque": 1, "nota": _ESCALA + "a linha do Novelo destruído voltou para o nó."},)},
    {"se": {"marca": "teodoro_entregue"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "urraca_enovelada", "vida": 6, "ataque": 0, "nota": _ESCALA + "a linha de Teodoro, queimado, foi tecida no nó."},)},
    {"se": {"marca": "lacada_completa"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "urraca_enovelada", "vida": 8, "ataque": 1, "nota": _ESCALA + "a Laçada se completou e os três anéis já são dela."},)},
    # Fio da Saga 1: o Nó destruído deixou o Véu frouxo; o nó novo prende melhor.
    {"se": {"outraSaga": (_CICATRIZ, "no_destruido")}, "efeitos": (
        {"tipo": "escalar", "inimigo": "urraca_enovelada", "vida": 6, "ataque": 0,
         "nota": _ESCALA + "o Nó Primordial que o protagonista destruiu deixou o Véu frouxo, e o nó de Urdume prende mais fácil."},)},
    {"se": {"outraSaga": (_CICATRIZ, "no_estabilizado")}, "efeitos": (
        {"tipo": "pista", "texto": "Você já reforçou um Bastidor: o nó de Urdume tem três pontos de apoio, e soltar um deles afrouxa os outros."},
    )},
    # Poupar muda o final: quem acolheu Teodoro e não deixou a Laçada se completar pode desamarrar sem luta.
    {"se": {"todas": ({"marca": "teodoro_acolhido"}, {"nenhuma": ({"marca": "lacada_completa"},)})}, "efeitos": (
        {"tipo": "nota", "texto": "Teodoro chama Urraca pelo nome de menina: ela hesita, e pode ser desamarrada do nó sem luta (Persuasão)."},
        {"tipo": "elenco", "id": "teodoro", "nota": "entrou na praça de mãos dadas com os moradores que lembram dele"},
    )},
    {"se": {"marca": "dalia_aliada"}, "efeitos": (
        {"tipo": "elenco", "id": "dalia", "nota": "segura a rua da praça com o que restou da Guarda"},
    )},
    {"se": {"relacao": ("bento", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "bento", "nota": "trouxe o carretel escuro: sabe desfazer um ponto do nó por dentro"},
    )},
    {"se": {"marca": "lacada_adiada"}, "efeitos": (
        {"tipo": "nota", "texto": "As Tecelãs vieram cobrar o acordo: querem as muralhas de pé, com a dízima de sempre."},
    )},
)

MARCAS_ATO_6 = (
    {"id": "muralhas_desfeitas", "descricao": "As muralhas foram desfeitas e os anos devolvidos aos moradores.", "grupoExclusivo": "muralhas",
     "texto": r"\b(desf\w*|desmanch\w*|devolv\w* os anos|solt\w* os anos|derrub\w*)\b",
     "reputacao": {"desfiados": 3, "tecelas": -2}, "relacoes": {"teodoro": 2}},
    {"id": "muralhas_justas", "descricao": "As muralhas ficaram de pé, com uma dízima justa.", "grupoExclusivo": "muralhas",
     "texto": r"\b(mant\w*|reergu\w*|dizima justa|um ano so|refa\w*|reconstru\w*)\b",
     "reputacao": {"guarda_muralha": 1, "tecelas": 1}, "relacoes": {"dalia": 1}},
    {"id": "muralhas_com_tecelas", "descricao": "O nó ficou com as Tecelãs do Fuso.", "grupoExclusivo": "muralhas",
     "texto": r"\b(entreg\w*|d(ei|ou)|deix\w*)\b.{0,40}\b(tecela\w*|urraca|casa do fuso)\b",
     "reputacao": {"tecelas": 2, "desfiados": -3}, "relacoes": {"urraca": 2}},
    {"id": "urraca_desamarrada", "descricao": "Urraca foi superada sem ser destruída.", "inimigoSuperado": "urraca_enovelada"},
    {"id": "urraca_destruida", "descricao": "Urraca foi destruída junto do nó.", "inimigoCaido": "urraca_enovelada"},
)

URDUME = Saga(
    id=SAGA_ID,
    arco_origem=("A14", "A15"),
    titulo=_TITULO,
    genero="Mistério e fantasia de cerco",
    premissa=(
        "No meio de uma planície de lã cinza, a cidade de Urdume vive atrás de três anéis de muralha tecida, e lá "
        "fora vagam vultos de linha solta que desmancham o que tocam. Uma fileira se desfez por dentro, e quem a puxou "
        "é um menino que só queria devolver os anos da irmã. Você vai descobrir de que as muralhas são feitas e quem, "
        "do lado de fora, lembra o próprio nome."
    ),
    lore=LORE,
    atos=(
        Ato(1, "A fileira que desfiou", "Apresentar Urdume e as muralhas tecidas.",
            "Uma fileira da muralha de dentro se desfez durante a noite, e a Guarda culpa os vultos da planície.",
            "As muralhas de Urdume se desfazem por dentro, e alguém da cidade puxou o fio.",
            "A Guarda da Muralha dobra as patrulhas na Planície Cardada.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1, elenco=("dalia",)),
        Ato(2, "A Planície Cardada", "Sair da muralha e ver os Desfiados de perto.",
            "A patrulha sai pela planície de lã, e os vultos andam sempre em direção à cidade.",
            "Os Desfiados não atacam: tocam. E carregam coisas de Urdume.",
            "Um fio com nome bordado passa de mão em mão em Urdume.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2),
        Ato(3, "Teodoro, que lembra", "Fazer o inimigo virar gente.",
            "Um vulto da planície para no portão e diz o próprio nome e o endereço.",
            "Os Desfiados são moradores de Urdume, e alguém apaga os nomes deles do Livro dos Anos.",
            "Moradores de Urdume começam a deixar comida do lado de fora do portão.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3),
        Ato(4, "A Adega do Novelo", "Achar a verdade escondida sob a cidade.",
            "Sob a Casa do Fuso, carretéis do tamanho de barris guardam linha morna com etiqueta de nome.",
            "As muralhas são tecidas com anos de vida, e cartas assinadas A. ensinam a amarrá-las num nó.",
            "A Casa do Fuso tranca a adega, e as Tecelãs começam a ensaiar um canto que ninguém conhece.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4),
        Ato(5, "A noite da Laçada", "Mostrar o preço da solução que protege.",
            "Na lua mais longa do ano, os três anéis de muralha começam a se puxar uns para os outros.",
            "A Laçada Maior faria de Urdume uma porta entre os mundos, e a Guarda foi paga para trancar todos dentro.",
            "Os portões de Urdume ficam trancados, e a planície inteira fica em silêncio.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5, elenco=("bento",)),
        Ato(6, "O nó sem masmorra", "Clímax e decisão moral.",
            "No centro da cidade, os três anéis viraram um nó que bate como um coração.",
            "Quem assina A. tentou fazer uma segunda ruptura sem masmorra, usando uma cidade inteira.",
            "Urdume sente o destino das muralhas: a planície muda de cor, e uma carta nova fala de uma coroa.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="C",
    rank="B",
)
