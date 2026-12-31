"""Saga 5 — A Coroa de Ferrugem (Fase C4 do plano de 08/12). Rank B, níveis 8 a 11.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
o bando de mercenários com uma líder ambiciosa, a subida, a queda e a traição que sacrifica o bando pela
ambição; e as casas nobres disputando o trono enquanto uma ameaça antiga desce do norte. Teste do disfarce: não
há trono de lâminas, nem muralha de gelo, nem eclipse demoníaco. O trono é uma coroa que enferruja quem a usa,
e o inverno do norte vem do futuro: a neve é a cinza de um mundo que já acabou.

Fio da Saga 1 e da Saga 4: a carta de Urdume dizia "A terceira já tem coroa". Quem assina "A." oferece a coroa
à capitã em troca da Companhia inteira. O que o personagem fez em Urdume e no Nó muda a entrada de alguns atos.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "coroa-de-ferrugem"
_CICATRIZ = "cicatriz-do-multiverso"
_URDUME = "cerco-de-urdume"
_HERDEIROS = "herdeiros-do-inverno-parado"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- O Gume é um reino de vales de ferro, dividido entre duas casas: a Casa Morgado (o duque Gaspar Morgado, rico e covarde) e a Casa Varanda (a rainha-viúva Leonor Varanda, sem herdeiro e sem exército). O trono está vago desde que o último rei enferrujou.
- A Coroa de Ferrugem caiu do céu numa cratera depois que o Nó Primordial foi mexido. Quem a usa manda no ferro do reino inteiro (portões, armas, armaduras), mas enferruja por dentro, um pouco por dia, até virar estátua.
- A Companhia do Fio Rubro é um bando de mercenários de todas as terras. A capitã, Isolda Rubra, nasceu numa vala e quer ser rainha. Os soldados a amam e morreriam por ela.
- Do norte desce o Inverno sem Data: uma neve cinza que traz pedaços de calendários, sinos e brinquedos de um mundo que já acabou. Por onde passa, o ferro trinca e o tempo fica confuso. Brunilde, a vidente do Norte, lê a neve e sabe que é cinza do futuro.
- Cartas assinadas "A." chegam a Isolda dentro das moedas do pagamento. Elas prometem: se ela fundir a Companhia inteira no ferro da coroa, na noite do eclipse rubro, a coroa não a enferrujará e o Inverno vai parar. É mentira: a coroa ficaria com cem almas dentro e viraria uma porta para o futuro sem fim, a terceira tentativa sem dungeon.
- Cosme Arnela, sargento veterano e amigo de Isolda desde a vala, achou uma das cartas e não sabe se a denuncia ou se a salva.
- Nenhum final é limpo: quebrar a coroa deixa o reino sem rei no meio do Inverno; dar a coroa a uma casa mantém a guerra; deixar Isolda reinar custa a Companhia.
"""

ELENCO = (
    ("isolda", {"nome": "Isolda Rubra", "papel": "capitã da Companhia do Fio Rubro", "grupo": "companhia"}),
    ("cosme", {"nome": "Cosme Arnela", "papel": "sargento veterano da Companhia", "grupo": "companhia"}),
    ("gaspar", {"nome": "Gaspar Morgado", "papel": "duque da Casa Morgado", "grupo": "casa_morgado"}),
    ("leonor", {"nome": "Leonor Varanda", "papel": "rainha-viúva da Casa Varanda", "grupo": "casa_varanda"}),
    ("brunilde", {"nome": "Brunilde", "papel": "vidente do Norte", "grupo": "norte"}),
)

GRUPOS = (
    ("companhia", "Companhia do Fio Rubro"),
    ("casa_morgado", "Casa Morgado"),
    ("casa_varanda", "Casa Varanda"),
    ("norte", "o Povo do Norte"),
)

_TITULO = "A Coroa de Ferrugem"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="ferrugem-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: A Companhia do Fio Rubro",
    place="Acampamento da Companhia do Fio Rubro, no Gume",
    objective=(
        "Na véspera da batalha, a Companhia do Fio Rubro descobre que o inimigo conhece o plano, e você acaba de entrar para ela. Moedas com um 'A.' riscado correm pelo acampamento. Vigie a tenda do mapa esta noite."
    ),
    beats=(
        "Você chega ao acampamento da Companhia do Fio Rubro, no Gume, reino de vales de ferro. A capitã Isolda Rubra recruta qualquer um que saiba segurar uma arma e pagar a própria bebida.",
        "Na véspera da batalha pela Casa Morgado, Isolda descobre que o inimigo conhece o plano. O sargento Cosme Arnela desconfia de todo mundo, menos da capitã.",
        "No acampamento, um porta-estandarte jovem e simpático passa as noites perto da tenda do mapa e não deixa ninguém dobrar o estandarte além dele.",
        "Pelo acampamento correm moedas estrangeiras com um 'A.' riscado na borda. Ninguém sabe quem paga com elas.",
        "O protagonista decide o destino do porta-estandarte: expor a Isolda, poupar e usá-lo para mandar um plano falso, ou entregá-lo ao duque Gaspar Morgado.",
    ),
    span="cerca de 10 turnos",
    recommended_level=8,
    markers=(
        ("acampamentoConhecido", "Acampamento da Companhia conhecido", "narrativo"),
        ("espiaoIdentificado", "Quem passa os planos descoberto", "narrativo"),
        ("destinoDoEstandarte", "Destino do porta-estandarte decidido", "final"),
    ),
    marcos_extras=(
        ("acampamentoConhecido", {"pericia": "investigacao"}),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "estandarte",
            "perfil": "contrabandista",
            "nomePublico": "porta-estandarte de sorriso fácil",
            "referencia": "porta-estandarte",
            "nomeReal": "porta-estandarte espião da Casa Varanda",
            "identidade": "é sobrinho da rainha-viúva Leonor Varanda e entrou na Companhia para passar os planos de batalha à casa dela, que não tem exército",
            "segredo": "esconde no forro do estandarte cópias do mapa de batalha, bordadas com linha da cor do pano",
            "termos": ["passa os planos", "espiao da varanda"],
            "locais": ["acampamento", "tenda do mapa", "estandarte", "fogueira"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "espiaoIdentificado",
            "pistas": [
                {"id": "forro", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "No forro do estandarte da Companhia, pontos de bordado formam o mesmo desenho do mapa de batalha."},
                {"id": "maos", "metodo": "observar", "cd": 14, "peso": 1,
                 "texto": "As mãos do porta-estandarte são lisas demais para um soldado, e ele segura a caneca como quem foi criado em palácio."},
                {"id": "tia", "metodo": "conversar", "cd": 15, "peso": 1,
                 "texto": "Perguntado de onde vem, o porta-estandarte fala de 'uma tia que fica na varanda olhando a estrada' e muda de assunto."},
                {"id": "corvo", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "Atrás da tenda do mapa há penas de pombo-correio e um pouco de alpiste, onde ninguém cria pombos."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I no acampamento da Companhia do Fio Rubro, ao entardecer, na véspera de uma batalha pela Casa "
        "Morgado. Mostre Isolda Rubra recrutando e Cosme Arnela desconfiado. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = (
    {"se": {"outraSaga": (_URDUME, "muralhas_desfeitas")}, "efeitos": (
        {"tipo": "nota", "texto": "Na Companhia há um soldado que foi Desfiado em Urdume e voltou a ser gente quando o protagonista desfez as muralhas: ele o reconhece e o defende."},
    )},
    {"se": {"outraSaga": (_URDUME, "urraca_desamarrada")}, "efeitos": (
        {"tipo": "pista", "texto": "Você reconhece a dobra das cartas de Urdume nas moedas riscadas com 'A.': quem paga é o mesmo que escrevia à Tecelã-Mor."},
    )},
)

MARCAS_ATO_1 = (
    {"id": "estandarte_exposto_a_isolda", "descricao": "O porta-estandarte foi exposto a Isolda.", "grupoExclusivo": "estandarte",
     "texto": r"\b(expo\w*|denunci\w*|cont\w*|revel\w*|mostr\w*|entreg\w*)\b.{0,40}\b(isolda|capita|companhia)\b",
     "reputacao": {"companhia": 1, "casa_varanda": -1}, "relacoes": {"isolda": 1}},
    {"id": "estandarte_usado", "descricao": "O porta-estandarte foi poupado e usado para mandar um plano falso.", "grupoExclusivo": "estandarte",
     "texto": r"\b(plano falso|us\w* (o|ele)|engan\w*|poup\w*|deix\w*)\b",
     "reputacao": {"casa_varanda": 1}, "relacoes": {"cosme": 1}},
    {"id": "estandarte_com_morgado", "descricao": "O porta-estandarte foi entregue ao duque Gaspar Morgado.", "grupoExclusivo": "estandarte",
     "texto": r"\b(entreg\w*|lev\w*)\b.{0,40}\b(gaspar|duque|morgado)\b",
     "reputacao": {"casa_morgado": 1, "casa_varanda": -2}, "relacoes": {"gaspar": 1}},
    {"id": "estandarte_desmascarado", "descricao": "O porta-estandarte foi reconhecido como espião da Casa Varanda.", "atorRevelado": "estandarte"},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="ferrugem-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: O cerco de Pedralva",
    place="Castelo de Pedralva, no Gume",
    objective=(
        "A Companhia cerca Pedralva, e um mensageiro do castelo oferece abrir o portão por um preço. Lá dentro há só ferreiros, velhos e crianças. Antes de pagar, saiba quem ganha com a queda do próprio castelo."
    ),
    beats=(
        "O castelo de Pedralva fica no alto de um vale de ferro, com uma cidade agarrada à muralha. A Companhia cerca o vale por ordem do duque Gaspar Morgado, que paga em ouro e assiste de longe.",
        "Um mensageiro sai do castelo com a bandeira branca e oferece abrir o portão por um preço. O intendente de Pedralva parece querer a queda do próprio castelo e, quando alguém fala do velho rei, bate o pé no chão como quem confere alguma coisa dentro da bota.",
        "Dentro dos muros, a cidade não tem soldados: só ferreiros, velhos e crianças. Isolda quer o castelo; Cosme pergunta o que fazer com a gente.",
        "No portão, o Cavaleiro de Lingote, uma armadura vazia cheia de ferro derretido que a Casa Varanda acorda para defender os muros, barra a entrada. Pode ser enfrentado, esfriado ou contornado pelo caminho do intendente.",
        "O protagonista decide o destino da cidade de Pedralva: deixar a Companhia saquear, poupar a cidade e tomar só o castelo, ou entregar tudo ao duque Gaspar.",
    ),
    span="cerca de 12 turnos",
    recommended_level=9,
    final_enemy=("cavaleiro_de_lingote", "Cavaleiro de Lingote", 76, 16),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "contundente"),
                       ("resistencias", ("perfurante",))),
    markers=(
        ("cercoArmado", "Cerco de Pedralva armado", "narrativo"),
        ("intendenteIdentificado", "Quem abre o portão por dentro descoberto", "narrativo"),
        ("cavaleiroSuperado", "Cavaleiro de Lingote superado", "inimigo"),
        ("destinoDePedralva", "Destino da cidade de Pedralva decidido", "final"),
    ),
    marcos_extras=(
        ("cercoArmado", {"pericia": "persuasao"}),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "intendente",
            "perfil": "comerciante",
            "nomePublico": "intendente de Pedralva de luvas de couro",
            "referencia": "intendente de Pedralva",
            "nomeReal": "intendente que vende o próprio castelo",
            "identidade": "é irmão bastardo do falecido rei e quer que Pedralva caia para a rainha-viúva ficar sem nada e ele poder reclamar a coroa",
            "segredo": "guarda uma carta com o selo do velho rei que o reconhece como filho, escondida na sola da bota",
            "termos": ["abre o portao", "irmao do rei"],
            "locais": ["portao", "muralha", "castelo", "tenda"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "intendenteIdentificado",
            "pistas": [
                {"id": "selo", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "Na sola da bota do intendente há um papel dobrado com o selo do velho rei do Gume."},
                {"id": "rosto", "metodo": "observar", "cd": 15, "peso": 1,
                 "texto": "O intendente tem o mesmo queixo dos retratos do velho rei que ainda pendem nas tavernas do vale."},
                {"id": "preco", "metodo": "conversar", "cd": 15, "peso": 1,
                 "texto": "O preço do intendente não é ouro: ele quer 'só o que a rainha não vai mais ter', e sorri."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II diante do castelo de Pedralva, com a Companhia cercando o vale e um mensageiro de bandeira branca "
        "descendo do portão. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "estandarte_usado"}, "efeitos": (
        {"tipo": "pista", "texto": "O plano falso funcionou: a Casa Varanda pôs os poucos guardas no lado errado do muro."},
    )},
    {"se": {"marca": "estandarte_exposto_a_isolda"}, "efeitos": (
        {"tipo": "elenco", "id": "isolda", "nota": "confia no protagonista e quer ele ao lado dela no portão"},
    )},
    {"se": {"marca": "estandarte_com_morgado"}, "efeitos": (
        {"tipo": "elenco", "id": "gaspar", "nota": "veio assistir ao cerco de perto, com o porta-estandarte acorrentado no carro"},
    )},
)

MARCAS_ATO_2 = (
    {"id": "cavaleiro_esfriado", "descricao": "O Cavaleiro de Lingote foi superado sem ser destruído.", "inimigoSuperado": "cavaleiro_de_lingote"},
    {"id": "cavaleiro_destruido", "descricao": "O Cavaleiro de Lingote foi destruído.", "inimigoCaido": "cavaleiro_de_lingote",
     "reputacao": {"casa_varanda": -1}},
    {"id": "pedralva_saqueada", "descricao": "A Companhia saqueou a cidade de Pedralva.", "grupoExclusivo": "pedralva",
     "texto": r"\b(saque\w*|pilh\w*|deix\w* (a companhia )?saque\w*)\b",
     "reputacao": {"companhia": 1, "casa_varanda": -2}, "relacoes": {"cosme": -1, "isolda": 1}},
    {"id": "pedralva_poupada", "descricao": "A cidade de Pedralva foi poupada; só o castelo foi tomado.", "grupoExclusivo": "pedralva",
     "texto": r"\b(poup\w*|proteg\w*|so o castelo|deix\w* a cidade)\b",
     "reputacao": {"casa_varanda": 1}, "relacoes": {"cosme": 2, "leonor": 1}},
    {"id": "pedralva_com_morgado", "descricao": "Pedralva foi entregue ao duque Gaspar Morgado.", "grupoExclusivo": "pedralva",
     "texto": r"\b(entreg\w*|d(ei|ou))\b.{0,40}\b(gaspar|duque|morgado)\b",
     "reputacao": {"casa_morgado": 2, "casa_varanda": -1}, "relacoes": {"gaspar": 1, "isolda": -1}},
    {"id": "intendente_exposto", "descricao": "O intendente foi reconhecido como irmão bastardo do velho rei.", "atorRevelado": "intendente"},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="ferrugem-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: A coroa que enferruja",
    place="Cratera do Rei, no coração do Gume",
    objective=(
        "Uma coroa de ferro vermelho caiu numa cratera no coração do Gume, e as duas casas e a Companhia correm atrás dela. Quem a toca manda no ferro do vale e fica com manchas que não saem. Chegue primeiro ao fundo."
    ),
    beats=(
        "No coração do Gume, uma cratera fumega onde caiu uma coroa de ferro vermelho. Em volta dela, a terra virou ferrugem, e as árvores têm cascas de metal.",
        "As duas casas mandam gente; a Companhia chega primeiro. Um ferreiro velho mora na beira da cratera e diz que já viu essa coroa antes. Ele trabalha só com a mão direita; o braço esquerdo fica enrolado em pano até o cotovelo.",
        "Quem toca a coroa sente o ferro do vale inteiro obedecer: portões abrem, espadas tremem. Mas a mão que a tocou fica com manchas de ferrugem que não saem.",
        "No fundo da cratera, o Vulto de Ferrugem, o que sobrou do último rei que usou a coroa, se levanta para guardá-la. Pode ser enfrentado, acalmado com o nome dele ou enganado.",
        "O protagonista decide o destino da Coroa de Ferrugem: entregar a Isolda, ao duque Gaspar, à rainha-viúva Leonor, ou escondê-la.",
    ),
    span="cerca de 12 turnos",
    recommended_level=9,
    final_enemy=("vulto_de_ferrugem", "Vulto de Ferrugem", 82, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 8), ("qtdDados", 3), ("danoMod", 4), ("tipoDano", "necrotico")),
    markers=(
        ("crateraAlcancada", "A Cratera do Rei alcançada", "narrativo"),
        ("ferreiroIdentificado", "O que a coroa faz com quem a usa descoberto", "narrativo"),
        ("vultoSuperado", "Vulto de Ferrugem superado", "inimigo"),
        ("destinoDaCoroa", "Destino da Coroa de Ferrugem decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "ferreiro",
            "perfil": "civil",
            "nomePublico": "ferreiro velho da beira da cratera",
            "referencia": "ferreiro velho",
            "nomeReal": "ferreiro que viu o rei enferrujar",
            "identidade": "foi o ferreiro do último rei e viu a coroa transformá-lo em estátua em um ano; fugiu com a coroa e a jogou num poço, e agora ela voltou do céu",
            "segredo": "guarda o braço esquerdo enrolado em pano: do cotovelo para baixo, é ferro maciço, de quando tentou tirar a coroa da cabeça do rei",
            "termos": ["viu o rei enferrujar", "ferreiro do rei"],
            "locais": ["cratera", "forja", "beira da cratera", "fundo"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "ferreiroIdentificado",
            "pistas": [
                {"id": "braco", "metodo": "observar", "cd": 15, "peso": 1,
                 "texto": "O braço esquerdo do ferreiro, enrolado em pano, faz um barulho de metal quando bate na mesa."},
                {"id": "molde", "metodo": "investigar", "cd": 16, "peso": 2,
                 "texto": "Na forja do ferreiro há um molde de cera com o formato exato da coroa, e o nome do último rei gravado por dentro."},
                {"id": "ano", "metodo": "conversar", "cd": 16, "peso": 1,
                 "texto": "O ferreiro conta que o último rei 'ficou duro como um portão em um ano', e pede que ninguém a ponha na cabeça."},
                {"id": "arvores", "metodo": "arredores", "cd": 15, "peso": 1,
                 "texto": "As árvores com casca de ferro formam um círculo perfeito: quanto mais perto da coroa, mais metal e menos árvore."},
            ],
        },
    ),
    objetos=(
        {"id": "coroa_ferrugem", "nome": "Coroa de Ferrugem", "termos": ["coroa", "coroa de ferrugem"], "local": "fundo da cratera", "portador": ""},
    ),
    abertura=(
        "Abra o Ato III na beira da Cratera do Rei, com a terra virada ferrugem e as bandeiras das duas casas aparecendo "
        "no horizonte. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "pedralva_poupada"}, "efeitos": (
        {"tipo": "pista", "texto": "Os ferreiros de Pedralva, poupados, contaram o nome do último rei: chamá-lo acalma o que sobrou dele."},
    )},
    {"se": {"marca": "pedralva_saqueada"}, "efeitos": (
        {"tipo": "nota", "texto": "O saque de Pedralva correu o Gume: o povo do vale esconde comida e caminhos da Companhia."},
    )},
    {"se": {"marca": "cavaleiro_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "vulto_de_ferrugem", "vida": 4, "ataque": 0,
         "nota": "O ferro derretido do Cavaleiro de Lingote escorreu para a cratera: o Vulto de Ferrugem está mais pesado."},
    )},
    {"se": {"marca": "intendente_exposto"}, "efeitos": (
        {"tipo": "elenco", "id": "leonor", "nota": "soube pelo protagonista do irmão bastardo e veio à cratera em pessoa, sem escolta"},
    )},
)

MARCAS_ATO_3 = (
    {"id": "coroa_com_isolda", "descricao": "A Coroa de Ferrugem foi entregue a Isolda.", "grupoExclusivo": "coroa",
     "objeto": ("coroa_ferrugem", ("Isolda Rubra",)), "texto": r"\b(entreg\w*|d(ei|ou))\b.{0,40}\b(isolda|capita)\b",
     "reputacao": {"companhia": 2}, "relacoes": {"isolda": 2}},
    {"id": "coroa_com_gaspar", "descricao": "A Coroa de Ferrugem foi entregue ao duque Gaspar.", "grupoExclusivo": "coroa",
     "objeto": ("coroa_ferrugem", ("Gaspar Morgado",)), "texto": r"\b(entreg\w*|d(ei|ou))\b.{0,40}\b(gaspar|duque|morgado)\b",
     "reputacao": {"casa_morgado": 2, "companhia": -1}, "relacoes": {"gaspar": 2, "isolda": -2}},
    {"id": "coroa_com_leonor", "descricao": "A Coroa de Ferrugem foi entregue à rainha-viúva Leonor.", "grupoExclusivo": "coroa",
     "objeto": ("coroa_ferrugem", ("Leonor Varanda",)), "texto": r"\b(entreg\w*|d(ei|ou))\b.{0,40}\b(leonor|rainha|varanda)\b",
     "reputacao": {"casa_varanda": 2, "companhia": -1}, "relacoes": {"leonor": 2, "isolda": -2}},
    {"id": "coroa_escondida", "descricao": "Você escondeu a Coroa de Ferrugem.", "grupoExclusivo": "coroa",
     "objeto": ("coroa_ferrugem", ("protagonista",)), "texto": r"\b(escond\w*|guard\w*|enterr\w*|fic\w* com)\b",
     "relacoes": {"cosme": 1}},
    {"id": "vulto_acalmado", "descricao": "O Vulto de Ferrugem foi superado sem ser destruído.", "inimigoSuperado": "vulto_de_ferrugem"},
    {"id": "vulto_destruido", "descricao": "O Vulto de Ferrugem foi destruído.", "inimigoCaido": "vulto_de_ferrugem"},
    {"id": "ferreiro_ouvido", "descricao": "O ferreiro contou o que a coroa fez com o último rei.", "atorRevelado": "ferreiro"},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="ferrugem-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: O Inverno sem Data",
    place="Passo da Geada, no norte do Gume",
    objective=(
        "No Passo da Geada cai uma neve cinza que traz calendários de datas que ainda não chegaram, e o Povo do Norte desce fugindo dela. As casas do Gume os querem de volta nas montanhas. Leia a neve com a vidente deles."
    ),
    beats=(
        "No Passo da Geada, ao norte do Gume, cai uma neve cinza e morna. Nela vêm pedaços de calendários, sinos pequenos e brinquedos de um lugar que ninguém conhece. O ferro trinca onde ela pousa.",
        "O Povo do Norte desceu das montanhas fugindo da neve. Brunilde, a vidente deles, lê os flocos como quem lê cartas e guarda um deles fechado na mão, sem deixar derreter.",
        "Os calendários da neve têm datas que ainda não chegaram, e um deles tem o nome de uma cidade que você conhece. As casas do Gume querem os nortistas de volta para as montanhas.",
        "Na boca do passo, o Cavaleiro de Geada Futura, um guerreiro de armadura trincada que veio junto com a neve e não sabe em que ano está, ataca quem chega perto. Pode ser enfrentado, convencido do ano certo ou contornado.",
        "O protagonista decide o destino da trégua com o Povo do Norte: fazer trégua e abrigar os nortistas, mandá-los de volta às montanhas, ou levar o aviso da neve às casas e à Companhia.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=10,
    final_enemy=("cavaleiro_geada_futura", "Cavaleiro de Geada Futura", 90, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "frio"),
                       ("resistencias", ("frio",))),
    markers=(
        ("passoAlcancado", "O Passo da Geada alcançado", "narrativo"),
        ("videnteIdentificada", "De onde vem o Inverno sem Data descoberto", "narrativo"),
        ("geadaSuperada", "Cavaleiro de Geada Futura superado", "inimigo"),
        ("destinoDaTregua", "Destino da trégua com o Norte decidido", "final"),
    ),
    ambiente=(("luz", "nevoa"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "brunilde",
            "perfil": "civil",
            "nomePublico": "vidente do Norte de capa de peles",
            "referencia": "vidente do Norte",
            "nomeReal": "Brunilde, que sabe que a neve vem do futuro",
            "identidade": "lê nos flocos que a neve é a cinza de um mundo que ainda vai acabar, e que alguém abriu uma passagem para empurrar esse fim para o Gume",
            "segredo": "carrega um floco que não derrete, com a mesma letra 'A.' das moedas da Companhia",
            "termos": ["neve do futuro", "le a neve"],
            "locais": ["passo", "acampamento do norte", "fogueira", "boca do passo"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "videnteIdentificada",
            "pistas": [
                {"id": "floco", "metodo": "investigar", "cd": 16, "peso": 2,
                 "texto": "Num saquinho da vidente, um floco cinza que não derrete, com um 'A.' marcado por dentro como numa moeda."},
                {"id": "calendario", "metodo": "arredores", "cd": 15, "peso": 1,
                 "texto": "Os calendários da neve têm datas que ainda não chegaram, e o último dia de todos eles é o mesmo."},
                {"id": "olhos", "metodo": "observar", "cd": 15, "peso": 1,
                 "texto": "A vidente olha a neve como quem lê de trás para frente, mexendo os lábios no sentido contrário."},
                {"id": "fim", "metodo": "conversar", "cd": 16, "peso": 1,
                 "texto": "A vidente diz que a neve 'é o que sobra de amanhã' e pergunta se você já viu um mundo acabar."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV no Passo da Geada, com a neve cinza caindo morna e o Povo do Norte descendo das montanhas. "
        "Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "coroa_escondida"}, "efeitos": (
        {"tipo": "pista", "texto": "A coroa escondida esquenta quando a neve cinza cai perto dela: as duas coisas vêm do mesmo lugar."},
    )},
    {"se": {"marca": "coroa_com_isolda"}, "efeitos": (
        {"tipo": "nota", "texto": "Isolda usa a coroa por baixo do elmo. A Companhia anda mais rápido e mais calada, e o ferro do passo se abre para ela."},
    )},
    {"se": {"marca": "vulto_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "cavaleiro_geada_futura", "vida": 4, "ataque": 1,
         "nota": "Com o Vulto destruído, a cratera esfriou e a neve chegou mais depressa: o Cavaleiro de Geada Futura veio mais inteiro."},
    )},
    {"se": {"outraSaga": (_CICATRIZ, "no_alterado")}, "efeitos": (
        {"tipo": "pista", "texto": "Você alterou o Nó Primordial: reconhece na neve o mesmo desenho de fio que mudou no Nó."},
    )},
    # Fio com Os Herdeiros do Inverno Parado: o Vale Parado foi o primeiro sopro desta neve.
    {"se": {"outraSaga": (_HERDEIROS, "brasa_devolvida")}, "efeitos": (
        {"tipo": "pista", "texto": "Você já viu esta neve cinza no Vale Parado: perto de fogo de forja ela vira só água e cinza, e os sinos dentro dela calam."},
    )},
    {"se": {"outraSaga": (_HERDEIROS, "brasa_dividida")}, "efeitos": (
        {"tipo": "nota", "texto": "A Regente do Vale Parado mandou, pela metade da Brasa que guardou, um recado ao protagonista: o inverno que desce o Passo é o mesmo que a parou."},
    )},
    {"se": {"outraSaga": (_HERDEIROS, "brasa_com_albina")}, "efeitos": (
        {"tipo": "escalar", "inimigo": "cavaleiro_geada_futura", "vida": 4, "ataque": 0,
         "nota": "Com o Forno Velho reaceso, os dois vales se ligaram, e a neve cinza achou um caminho mais curto até o Passo."},
    )},
)

MARCAS_ATO_4 = (
    {"id": "tregua_com_norte", "descricao": "Você fez trégua com o Povo do Norte e os abrigou.", "grupoExclusivo": "tregua",
     "texto": r"\b(tregua|abrig\w*|acolh\w*|proteg\w*|alianca)\b",
     "reputacao": {"norte": 2, "casa_morgado": -1}, "relacoes": {"brunilde": 2}},
    {"id": "norte_mandado_de_volta", "descricao": "O Povo do Norte foi mandado de volta às montanhas.", "grupoExclusivo": "tregua",
     "texto": r"\b(mand\w* (de volta|embora)|expuls\w*|volt\w* (as|para as) montanhas)\b",
     "reputacao": {"norte": -2, "casa_morgado": 1}, "relacoes": {"brunilde": -2}},
    {"id": "aviso_levado", "descricao": "O aviso da neve foi levado às casas e à Companhia.", "grupoExclusivo": "tregua",
     "texto": r"\b(lev\w* o aviso|avis\w*|cont\w* as casas|alert\w*)\b",
     "reputacao": {"norte": 1, "casa_varanda": 1}, "relacoes": {"brunilde": 1, "cosme": 1}},
    {"id": "geada_convencida", "descricao": "O Cavaleiro de Geada Futura foi superado sem ser destruído.", "inimigoSuperado": "cavaleiro_geada_futura"},
    {"id": "geada_destruida", "descricao": "O Cavaleiro de Geada Futura foi destruído.", "inimigoCaido": "cavaleiro_geada_futura"},
    {"id": "brunilde_revelada", "descricao": "Brunilde contou que a neve é a cinza de um mundo que vai acabar.", "atorRevelado": "brunilde"},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="ferrugem-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: O banquete das casas",
    place="Salão das Bigornas, na capital do Gume",
    objective=(
        "No Salão das Bigornas, as duas casas e a Companhia dividem o reino com vinho bom demais e guardas armados demais. Isolda brinda e promete que ninguém vai ficar para trás. Cosme não bebe; sente-se ao lado dele."
    ),
    beats=(
        "No Salão das Bigornas, na capital do Gume, as duas casas e a Companhia do Fio Rubro sentam à mesma mesa para dividir o reino antes que a neve chegue. O vinho é bom demais e os guardas estão armados demais.",
        "Isolda faz um brinde à Companhia e promete que 'ninguém vai ficar para trás'. Cosme Arnela não bebe e não tira os olhos dela. Passa a noite com a mão no cabo da adaga, sem sacar.",
        "No meio do banquete, um copo envenenado derruba um conviva. Cada casa acusa a outra, e as portas se fecham sozinhas: o ferro do salão obedece a alguém.",
        "O Carrasco da Ferrugem, um executor de armadura vermelha que obedece à coroa, entra no salão para cumprir uma sentença que ninguém deu em voz alta. Pode ser enfrentado, desarmado ou desviado para outra porta.",
        "O protagonista decide o destino do pacto de Isolda: denunciar o pacto às casas, guardar o segredo e falar com ela a sós, ou ajudar a capitã a cumpri-lo.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=10,
    final_enemy=("carrasco_da_ferrugem", "Carrasco da Ferrugem", 96, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 12), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "cortante")),
    markers=(
        ("banqueteAberto", "O banquete das casas começou", "narrativo"),
        ("pactoDescoberto", "O pacto de Isolda descoberto", "narrativo"),
        ("carrascoSuperado", "Carrasco da Ferrugem superado", "inimigo"),
        ("destinoDoPacto", "Destino do pacto de Isolda decidido", "final"),
    ),
    marcos_extras=(
        ("banqueteAberto", {"pericia": "persuasao"}),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "cosme",
            "perfil": "guarda",
            "nomePublico": "sargento Cosme Arnela",
            "referencia": "sargento Cosme",
            "nomeReal": "Cosme, que achou a carta do pacto",
            "identidade": "achou dentro de uma moeda a carta assinada A. que promete a Isolda a coroa sem ferrugem em troca da Companhia fundida no ferro, e não sabe se a denuncia ou se a salva",
            "segredo": "traz a carta dobrada dentro do cabo da adaga, e já a leu tantas vezes que o papel está mole",
            "termos": ["carta do pacto", "companhia fundida"],
            "locais": ["salao", "mesa", "cozinha", "porta das bigornas"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "pactoDescoberto",
            "pistas": [
                {"id": "adaga", "metodo": "investigar", "cd": 16, "peso": 2,
                 "texto": "O cabo da adaga de Cosme é oco: dentro, uma carta mole de tão lida, assinada apenas com 'A.'."},
                {"id": "copo", "metodo": "observar", "cd": 15, "peso": 1,
                 "texto": "Cosme não bebeu nada a noite inteira e senta sempre de costas para a parede, de frente para Isolda."},
                {"id": "vala", "metodo": "conversar", "cd": 16, "peso": 1,
                 "texto": "Cosme conta que tirou Isolda de uma vala quando ela tinha sete anos, e que 'quem sai da vala não volta para ela, nem que leve todo mundo junto'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V no Salão das Bigornas, com as duas casas e a Companhia à mesma mesa e Isolda erguendo o copo "
        "para um brinde. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "tregua_com_norte"}, "efeitos": (
        {"tipo": "elenco", "id": "brunilde", "nota": "entrou no banquete pela cozinha, com um floco que não derrete na mão"},
    )},
    {"se": {"marca": "aviso_levado"}, "efeitos": (
        {"tipo": "nota", "texto": "As casas leram o aviso da neve: chegam ao banquete com medo e dispostas a ceder."},
    )},
    {"se": {"relacao": ("cosme", ">=", 2)}, "efeitos": (
        {"tipo": "pista", "texto": "Cosme confia em você: no começo da noite, ele mostra o cabo da adaga e diz 'aqui dentro está o que ela vai fazer'."},
    )},
    {"se": {"marca": "coroa_com_gaspar"}, "efeitos": (
        {"tipo": "elenco", "id": "gaspar", "nota": "chegou com a coroa no colo, as mãos já manchadas de ferrugem"},
    )},
    {"se": {"marca": "geada_destruida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "carrasco_da_ferrugem", "vida": 4, "ataque": 1,
         "nota": "Sem o Cavaleiro de Geada, a neve chegou à capital: o Carrasco da Ferrugem veste agora uma crosta de gelo."},
    )},
)

MARCAS_ATO_5 = (
    {"id": "pacto_denunciado", "descricao": "O pacto de Isolda foi denunciado às casas.", "grupoExclusivo": "pacto",
     "texto": r"\b(denunci\w*|revel\w*|expo\w*|mostr\w*)\b.{0,40}\b(casas|gaspar|leonor|todos|mesa)\b",
     "reputacao": {"companhia": -2, "casa_morgado": 1, "casa_varanda": 1}, "relacoes": {"isolda": -3, "cosme": 1}},
    {"id": "pacto_conversado", "descricao": "Você guardou o segredo e falou com Isolda a sós.", "grupoExclusivo": "pacto",
     "texto": r"\b(convers\w*|fal\w* com (ela|isolda)|a sos|guard\w* (o )?segredo)\b",
     "relacoes": {"isolda": 1, "cosme": 2}},
    {"id": "pacto_ajudado", "descricao": "Você ajudou Isolda a cumprir o pacto.", "grupoExclusivo": "pacto",
     "texto": r"\b(ajud\w*|cumpr\w*|apoi\w*)\b.{0,40}\b(isolda|capita|pacto)\b",
     "reputacao": {"companhia": -1}, "relacoes": {"isolda": 2, "cosme": -3}},
    {"id": "carrasco_desarmado", "descricao": "O Carrasco da Ferrugem foi superado sem ser destruído.", "inimigoSuperado": "carrasco_da_ferrugem"},
    {"id": "carrasco_destruido", "descricao": "O Carrasco da Ferrugem foi destruído.", "inimigoCaido": "carrasco_da_ferrugem"},
    {"id": "cosme_aliado", "descricao": "Cosme Arnela ficou ao seu lado.", "elencoAcompanha": "cosme",
     "relacoes": {"cosme": 1}},
    {"id": "carta_do_pacto_achada", "descricao": "A carta do pacto, assinada A., foi achada com Cosme.", "atorRevelado": "cosme"},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="ferrugem-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: O eclipse rubro",
    place="Forja do Trono, sob a capital do Gume",
    objective=(
        "Na noite do eclipse rubro, o ferro das armaduras puxa a Companhia inteira para a Forja do Trono. Marche junto até Isolda, que espera lá embaixo com a coroa na cabeça. Quando a lua clarear, já vai ser tarde."
    ),
    beats=(
        "Na noite do eclipse rubro, a lua fica da cor de ferrugem. A Companhia do Fio Rubro marcha para a Forja do Trono, sob a capital, sem saber por quê; o ferro das armaduras os puxa como ímã.",
        "Tudo o que você fez volta aqui: a quem deu a coroa, o que fez com o Norte e com o pacto. Os aliados e os rivais chegam à forja pelas mesmas escadas.",
        "Isolda está no meio da forja com a coroa na cabeça, Enferrujada até o peito, e fala com a voz das cartas. Ela pode ser enfrentada, convencida a tirar a coroa ou contida, e fica mais perigosa a cada soldado que já virou ferro.",
        "A forja só aceita uma decisão. A vitória cobra um preço de qualquer jeito: sem a coroa, o Gume fica sem rei no meio do Inverno; com ela, alguém vai enferrujar.",
        "Ao encerrar o ato, narre a cena final: no fundo do cadinho, uma moeda nova com um 'A.' riscado na borda e, do outro lado, uma frase: 'A terceira tinha coroa. A quarta terá um herdeiro.'",
    ),
    span="cerca de 14 a 16 turnos",
    recommended_level=11,
    final_enemy=("isolda_enferrujada", "Isolda Enferrujada", 104, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 3), ("danoMod", 5), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante", "perfurante"))),
    markers=(
        ("forjaAlcancada", "A Forja do Trono alcançada", "narrativo"),
        ("isoldaSuperada", "Isolda Enferrujada superada", "inimigo"),
        ("destinoFinalDaCoroa", "Destino final da Coroa de Ferrugem decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=(
        "Abra o Ato VI na escada que desce à Forja do Trono, na noite do eclipse rubro, com a Companhia marchando "
        "puxada pelo próprio ferro. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "Isolda Enferrujada fica mais forte: "
ENTRADA_ATO_6 = (
    {"se": {"marca": "pedralva_saqueada"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "isolda_enferrujada", "vida": 6, "ataque": 1, "nota": _ESCALA + "o ferro saqueado de Pedralva foi fundido na forja."},)},
    {"se": {"marca": "coroa_com_isolda"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "isolda_enferrujada", "vida": 8, "ataque": 1, "nota": _ESCALA + "ela usa a coroa desde a cratera."},)},
    {"se": {"marca": "pacto_ajudado"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "isolda_enferrujada", "vida": 8, "ataque": 1, "nota": _ESCALA + "o protagonista ajudou o pacto e metade da Companhia já é ferro."},)},
    {"se": {"marca": "carrasco_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "isolda_enferrujada", "vida": 6, "ataque": 0, "nota": _ESCALA + "a armadura do Carrasco destruído voltou para ela."},)},
    {"se": {"outraSaga": (_URDUME, "muralhas_com_tecelas")}, "efeitos": (
        {"tipo": "escalar", "inimigo": "isolda_enferrujada", "vida": 6, "ataque": 0,
         "nota": _ESCALA + "as Tecelãs de Urdume, que ficaram com o nó, mandaram linha de anos para a forja."},)},
    # Poupar muda o final: quem conversou com ela e poupou Pedralva pode convencê-la a tirar a coroa.
    {"se": {"todas": ({"marca": "pacto_conversado"}, {"marca": "pedralva_poupada"})}, "efeitos": (
        {"tipo": "nota", "texto": "Isolda lembra da conversa a sós e de Pedralva poupada: ela pode ser convencida a tirar a coroa sem luta (Persuasão)."},
        {"tipo": "pista", "texto": "Cosme sabe a frase que tirou Isolda da vala: dita de novo, ela solta a coroa por um instante."},
    )},
    {"se": {"marca": "cosme_aliado"}, "efeitos": (
        {"tipo": "elenco", "id": "cosme", "nota": "segura a escada com os soldados que ainda não viraram ferro"},
    )},
    {"se": {"marca": "tregua_com_norte"}, "efeitos": (
        {"tipo": "elenco", "id": "brunilde", "nota": "trouxe o Povo do Norte até a porta da forja: a neve parou de cair enquanto ela canta"},
    )},
)

MARCAS_ATO_6 = (
    {"id": "coroa_quebrada", "descricao": "A Coroa de Ferrugem foi quebrada, e o Gume ficou sem rei.", "grupoExclusivo": "coroa_final",
     "texto": r"\b(quebr\w*|destr[uo]\w*|derret\w*|parto|parti|esmag\w*)\b",
     "reputacao": {"companhia": 2, "norte": 1, "casa_morgado": -1, "casa_varanda": -1}, "relacoes": {"cosme": 2}},
    {"id": "coroa_com_o_norte", "descricao": "A Coroa de Ferrugem foi entregue ao Povo do Norte, para ser levada de volta à neve.", "grupoExclusivo": "coroa_final",
     "texto": r"\b(entreg\w*|d(ei|ou)|lev\w*)\b.{0,40}\b(norte|brunilde|neve)\b",
     "reputacao": {"norte": 2}, "relacoes": {"brunilde": 2}},
    {"id": "coroa_a_uma_casa", "descricao": "A Coroa de Ferrugem foi entregue a uma das casas.", "grupoExclusivo": "coroa_final",
     "texto": r"\b(entreg\w*|d(ei|ou))\b.{0,40}\b(gaspar|duque|morgado|leonor|rainha|varanda|casa)\b",
     "reputacao": {"companhia": -2}, "relacoes": {"isolda": -2}},
    {"id": "isolda_rainha", "descricao": "Isolda ficou com a coroa e reina sobre o Gume.", "grupoExclusivo": "coroa_final",
     "texto": r"\b(deix\w* (que )?(isolda|ela) (reine|reinar|fique)|coro\w* isolda|isolda rainha)\b",
     "reputacao": {"companhia": -3, "casa_morgado": -2, "casa_varanda": -2}, "relacoes": {"isolda": 3, "cosme": -3}},
    {"id": "isolda_salva", "descricao": "Isolda foi superada sem ser destruída.", "inimigoSuperado": "isolda_enferrujada"},
    {"id": "isolda_destruida", "descricao": "Isolda foi destruída junto com a coroa.", "inimigoCaido": "isolda_enferrujada"},
)

FERRUGEM = Saga(
    id=SAGA_ID,
    arco_origem=("A24", "L06"),
    titulo=_TITULO,
    genero="Guerra e fantasia sombria",
    premissa=(
        "No Gume, reino de vales de ferro, duas casas disputam um trono vago, e uma companhia de mercenários sobe "
        "atrás de uma capitã que nasceu numa vala e quer ser rainha. Uma coroa cai do céu e enferruja quem a usa, e do "
        "norte desce uma neve cinza com datas que ainda não chegaram. Você vai lutar pela Companhia e descobrir quanto "
        "ela custa."
    ),
    lore=LORE,
    atos=(
        Ato(1, "A Companhia do Fio Rubro", "Apresentar o Gume e criar vínculo com a Companhia.",
            "Na véspera de uma batalha, a Companhia descobre que o inimigo conhece o plano.",
            "Há um espião na Companhia, e alguém paga com moedas riscadas com 'A.'.",
            "A Companhia do Fio Rubro vence pela Casa Morgado e o nome dela corre o Gume.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1, elenco=("isolda", "cosme")),
        Ato(2, "O cerco de Pedralva", "Mostrar a subida e o preço da guerra.",
            "A Companhia cerca um castelo cuja cidade só tem ferreiros, velhos e crianças.",
            "As casas usam a Companhia, e há quem queira a coroa por trás de todas elas.",
            "O castelo de Pedralva muda de dono, e a rainha-viúva fica sem nada.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2),
        Ato(3, "A coroa que enferruja", "Pôr o poder na mesa.",
            "Uma coroa de ferro vermelho caiu do céu numa cratera, e todos correm atrás dela.",
            "A Coroa de Ferrugem manda no ferro do reino e enferruja quem a usa.",
            "A Coroa de Ferrugem muda de mãos, e o ferro do Gume obedece a alguém.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3),
        Ato(4, "O Inverno sem Data", "Trazer a ameaça antiga que ninguém quer ver.",
            "Do norte desce uma neve cinza e morna com pedaços de calendários de outro tempo.",
            "A neve é a cinza de um mundo que ainda vai acabar, empurrada para o Gume por quem assina 'A.'.",
            "O Inverno sem Data passa do Passo da Geada e chega aos vales do Gume.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4),
        Ato(5, "O banquete das casas", "Revelar a traição.",
            "As casas e a Companhia sentam à mesma mesa, e o vinho é bom demais.",
            "Isolda fez um pacto: a Companhia inteira fundida na coroa, em troca de reinar sem enferrujar.",
            "O banquete termina em sangue, e as casas do Gume fecham os portões umas para as outras.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5, elenco=("isolda",)),
        Ato(6, "O eclipse rubro", "Clímax e decisão moral.",
            "Na noite do eclipse rubro, a Companhia marcha para a forja puxada pelo próprio ferro.",
            "Quem assina 'A.' fez a terceira tentativa com uma coroa e cem almas, e já fala de um herdeiro.",
            "O Gume sente o destino da Coroa de Ferrugem: o Inverno para nos vales, e uma moeda nova fala de um herdeiro.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="B",
    rank="A",
)
