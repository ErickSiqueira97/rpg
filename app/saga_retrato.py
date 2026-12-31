"""Saga 3 — A Cidade Sem Retrato (Aquarela). Fase 1 do plano de conteúdo.

Fontes misturadas (só esqueleto e tropos, docs/referencias): a utopia em que o poder apaga quem você
era, as ilhas suspensas com um falso deus que ouve tudo e a cidade de cima e de baixo com duas irmãs
em lados opostos. A tinta tira memória, não sanidade; o deus falso é um homem comum que guarda as
lembranças roubadas.

Regras que atravessam a saga (app/engine/sagas_motor.py):
- ``tintaNaPele`` (0 a 3): cada dose de tinta de poder dá vantagem num teste e apaga uma lembrança;
  com 3, quebrar os potes no fim deixa de ser possível (a marca tem ``bloqueadaSe``);
- ouvidos pintados: numa zona ouvida, um plano dito em voz alta chega ao Ouvinte (``planosOuvidos``),
  a menos que o herói cubra os ouvidos da parede.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "cidade-sem-retrato"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- Vitrália é uma cidade de vidro colorido em ilhas que flutuam sobre a Aquarela, presas por um anel de vidro, a Moldura do Céu. Lá em cima, as tintas de poder dão força, voz e talento, mas cada dose apaga uma lembrança de quem a pessoa era.
- A tinta é moída na Borra, o bairro de baixo, onde fica o que sobra no fundo dos potes. Os moídos de pigmento entraram em greve: lá em cima ninguém lembra de onde a tinta vem.
- As lembranças apagadas não somem: escorrem para o Ateliê do Ouvinte, onde viram retratos. Quem tem os retratos sabe tudo o que as pessoas esqueceram.
- O Ouvinte, que Vitrália trata como um deus, é Tancredo Gesso, um restaurador comum. Ele pintou ouvidos nas paredes da cidade e ouve tudo o que se diz perto deles. Ele não é cruel: acredita que uma cidade sem lembranças ruins é uma cidade feliz.
- Íris Vernis, a irmã de cima, é a pintora preferida do Ateliê. Ela pinta os ouvidos sem saber para que servem. Sépia Vernis, a irmã de baixo, lidera a greve da Borra e quer derrubar a ponte de vidro que liga os dois bairros, mesmo com gente em cima.
- Dona Guache vende na Borra um pigmento barato adulterado que apaga mais do que devia. Ela não sabe que trabalha para o Ateliê.
- Se os potes forem quebrados, as lembranças voltam e o poder acaba, mas a Moldura do Céu, feita de tinta, começa a ceder: Vitrália desce devagar. Se a tinta for dividida, todos têm poder e todos esquecem. Se a ordem do Ouvinte for mantida, Vitrália fica no céu e a Borra embaixo.
"""

ELENCO = (
    ("iris", {"nome": "Íris Vernis", "papel": "pintora do Ateliê do Ouvinte", "grupo": "galeria_alta"}),
    ("sepia", {"nome": "Sépia Vernis", "papel": "líder da greve da Borra", "grupo": "greve_borra"}),
    ("guache", {"nome": "Dona Guache", "papel": "vendedora de pigmento da Borra", "grupo": "greve_borra"}),
    ("tancredo", {"nome": "Tancredo Gesso", "papel": "restaurador do Ateliê do Ouvinte", "grupo": "atelie_ouvinte"}),
)

GRUPOS = (
    ("galeria_alta", "Galeria Alta"),
    ("greve_borra", "Greve da Borra"),
    ("atelie_ouvinte", "Ateliê do Ouvinte"),
)

_TITULO = "A Cidade Sem Retrato"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="retrato-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: A moedora sem nome",
    place="A Borra, sob Vitrália, na Aquarela",
    objective=(
        "Na Borra, uma moedora de pigmento acordou sem saber o próprio nome, com as mãos tingidas de um azul que não sai. Esse azul é vendido barato em algum canto da praça. Ache quem vende e resolva o que fazer com o estoque antes que mais alguém esqueça quem é."
    ),
    beats=(
        "Na Borra, o bairro de baixo de Vitrália, os moinhos de pigmento estão parados pela greve. Uma moedora acordou sem lembrar o próprio nome, com as mãos manchadas de um azul que não sai.",
        "Sépia Vernis, que lidera a greve, pede ajuda: é a terceira pessoa esta semana. Lá em cima, nas ilhas de vidro, ninguém lembra de onde a tinta vem.",
        "Dona Guache vende pigmento barato numa barraca da praça dos moinhos. Quem compra dela fica mais forte por um dia e esquece alguma coisa. As mãos dela têm o mesmo azul, e ela muda de assunto quando perguntam quem traz a mercadoria.",
        "Os potes vazios da barraca têm um selo de moldura que só o Ateliê do Ouvinte usa. Entre as ilhas e a Borra, o elevador de tinta sobe e desce sem parar.",
        "O protagonista decide o destino do pigmento adulterado: entregar à greve, denunciar à Galeria Alta, destruir o estoque ou guardar uma amostra.",
    ),
    span="cerca de 8 a 10 turnos",
    recommended_level=1,
    markers=(
        ("moedoraOuvida", "A moedora sem nome ouvida", "narrativo"),
        ("pigmentoRastreado", "A origem do pigmento descoberta", "narrativo"),
        ("destinoDoPigmento", "Destino do pigmento adulterado decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "guache",
            "perfil": "comerciante",
            "nomePublico": "Dona Guache",
            "referencia": "Dona Guache",
            "nomeReal": "Dona Guache, que vende pigmento adulterado",
            "identidade": "compra pigmento já misturado de um entregador de luvas brancas e revende barato; não sabe que a mistura apaga mais do que devia nem que vem do Ateliê do Ouvinte",
            "segredo": "guarda debaixo da barraca os potes vazios com o selo de moldura do Ateliê",
            "termos": ["pigmento adulterado", "selo do atelie"],
            "locais": ["barraca", "praca dos moinhos", "borra"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "pigmentoRastreado",
            "pistas": [
                {"id": "selo", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "Debaixo da barraca de Dona Guache, potes vazios com um selo de moldura que só o Ateliê do Ouvinte usa."},
                {"id": "maos", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "As mãos de Dona Guache estão manchadas do mesmo azul que não sai das mãos da moedora."},
                {"id": "entregador", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Pressionada, Dona Guache fala de um entregador de luvas brancas que desce no elevador de tinta toda manhã."},
                {"id": "fila", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Na fila da barraca, um homem pergunta a outro qual é o nome dele, e os dois riem sem saber responder."},
            ],
        },
    ),
    objetos=(
        {"id": "pote_pigmento", "nome": "pote de pigmento adulterado", "termos": ["pote", "pigmento"], "local": "barraca", "portador": ""},
    ),
    abertura=(
        "Abra o Ato I na Borra, com os moinhos de pigmento parados pela greve e a moedora sem nome sentada na praça. "
        "Mostre Sépia Vernis pedindo ajuda. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

MARCAS_ATO_1 = (
    {"id": "pigmento_com_greve", "descricao": "O pigmento adulterado foi entregue à greve da Borra.", "grupoExclusivo": "pigmento",
     "objeto": ("pote_pigmento", ("Sépia Vernis",)), "texto": r"\b(entreg\w*|lev\w*|d(ei|ou))\b.{0,40}\b(sepia|greve|grevistas)\b",
     "reputacao": {"greve_borra": 1}, "relacoes": {"sepia": 1}},
    {"id": "pigmento_denunciado", "descricao": "O pigmento adulterado foi denunciado à Galeria Alta.", "grupoExclusivo": "pigmento",
     "texto": r"\b(denunci\w*|lev\w*|entreg\w*)\b.{0,40}\b(galeria|vitralia|guarda)\b",
     "reputacao": {"galeria_alta": 1, "greve_borra": -1}, "relacoes": {"sepia": -1}},
    {"id": "pigmento_destruido", "descricao": "O estoque de pigmento adulterado foi destruído.", "grupoExclusivo": "pigmento",
     "texto": r"\b(destr[uo]\w*|quebr\w*|derram\w*|joguei fora|jogo fora|queim\w*)\b", "reputacao": {"greve_borra": 1}},
    {"id": "pigmento_guardado", "descricao": "Você guardou uma amostra do pigmento.", "grupoExclusivo": "pigmento",
     "objeto": ("pote_pigmento", ("protagonista",)), "texto": r"\b(guard\w*|fic\w* com|lev\w* comigo)\b"},
    {"id": "guache_exposta", "descricao": "Dona Guache foi exposta: o pigmento dela vem do Ateliê do Ouvinte.",
     "atorRevelado": "guache", "relacoes": {"guache": -1}, "reputacao": {"atelie_ouvinte": -1}},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="retrato-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: O elevador de tinta",
    place="O elevador de tinta, entre a Borra e Vitrália",
    objective=(
        "Só chega a Vitrália quem tem passe, e o elevador de tinta é revistado do chão ao teto. Alguém da greve vai na mesma gaiola, disfarçado. Ache essa pessoa antes dos guardas: se ela chega lá em cima, e de que jeito, fica por sua conta."
    ),
    beats=(
        "O elevador de tinta é uma gaiola de vidro que sobe por um tubo de pigmento. Só sobe quem tem passe da Galeria Alta, e os guardas revistam tudo.",
        "Na gaiola, um guarda do elevador olha demais para as mãos dos passageiros e não tira as luvas nem para conferir os passes.",
        "Na metade da subida, potes de tinta de poder são oferecidos aos passageiros como boas-vindas: uma dose dá força para a subida e leva uma lembrança.",
        "No portão de Vitrália, o Guardião de Vitral, uma estátua de vidro colorido que reconhece quem é de cima, barra a passagem. Pode ser enfrentado, enganado com um passe ou contornado pela casa de máquinas.",
        "O protagonista decide o destino do grevista disfarçado: ajudá-lo a passar, entregá-lo à Galeria Alta ou usá-lo como guia.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=2,
    final_enemy=("guardiao_vitral", "Guardião de Vitral", 18, 13),
    markers=(
        ("subidaIniciada", "Subida pelo elevador de tinta iniciada", "narrativo"),
        ("grevistaIdentificado", "O grevista disfarçado descoberto", "narrativo"),
        ("guardiaoSuperado", "Guardião de Vitral superado", "inimigo"),
        ("destinoDoGrevista", "Destino do grevista disfarçado decidido", "final"),
    ),
    marcos_extras=(
        ("subidaIniciada", {"pericia": "atletismo"}),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "nenhuma")),
    atores=(
        {
            "id": "grevista",
            "perfil": "guarda",
            "nomePublico": "Guarda do elevador",
            "referencia": "guarda do elevador",
            "nomeReal": "grevista da Borra disfarçado de guarda",
            "identidade": "é um moedor da Borra que roubou uma farda para subir e descobrir para onde vão as lembranças; Sépia o mandou",
            "segredo": "as mãos dele, por baixo das luvas, estão manchadas de pigmento até o pulso",
            "termos": ["grevista disfarcado", "moedor da borra"],
            "locais": ["elevador", "gaiola", "subida", "portao"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "grevistaIdentificado",
            "pistas": [
                {"id": "luvas", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Pela costura da luva do guarda, aparece uma mancha de pigmento azul que só sai das mãos de quem mói tinta."},
                {"id": "farda", "metodo": "investigar", "cd": 13, "peso": 1,
                 "texto": "A farda do guarda é larga demais e tem outro nome bordado por dentro da gola."},
                {"id": "senha", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Quando você fala da greve, o guarda responde com a saudação dos moinhos e se arrepende."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II na base do elevador de tinta, na fila para subir a Vitrália, com guardas revistando os passageiros. "
        "Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "pigmento_com_greve"}, "efeitos": (
        {"tipo": "pista", "texto": "Sépia contou: um dos guardas do elevador é dos nossos; ele responde à saudação dos moinhos."},
    )},
    {"se": {"marca": "pigmento_denunciado"}, "efeitos": (
        {"tipo": "nota", "texto": "A Galeria Alta deu um passe ao protagonista pela denúncia: os guardas o deixam subir sem revista."},
    )},
    {"se": {"marca": "guache_exposta"}, "efeitos": (
        {"tipo": "pista", "texto": "O entregador de luvas brancas de Dona Guache sobe no elevador toda manhã: ele trabalha no Ateliê."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "grevista_ajudado", "descricao": "Você ajudou o grevista disfarçado a passar.", "grupoExclusivo": "grevista",
     "texto": r"\b(ajud\w*|acobert\w*|proteg\w*|deix\w* passar|guia)\b", "reputacao": {"greve_borra": 1}, "relacoes": {"sepia": 1}},
    {"id": "grevista_entregue", "descricao": "O grevista disfarçado foi entregue à Galeria Alta.", "grupoExclusivo": "grevista",
     "texto": r"\b(entreg\w*|denunci\w*|prend\w*)\b", "reputacao": {"galeria_alta": 1, "greve_borra": -2}, "relacoes": {"sepia": -2}},
    {"id": "guardiao_poupado", "descricao": "O Guardião de Vitral foi superado sem ser quebrado.", "inimigoSuperado": "guardiao_vitral"},
    {"id": "guardiao_quebrado", "descricao": "O Guardião de Vitral foi quebrado.", "inimigoCaido": "guardiao_vitral",
     "reputacao": {"galeria_alta": -1}},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="retrato-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: As paredes ouvem",
    place="Vitrália, a cidade de vidro",
    objective=(
        "Em Vitrália, quem fala demais recebe visita à noite. Entre as flores pintadas nas paredes há ouvidos pequenos e bonitos, e ninguém comenta. Entenda para que eles servem antes de dizer qualquer plano em voz alta. Depois, o que acontece com eles é escolha sua."
    ),
    beats=(
        "Vitrália brilha como um vitral ao sol. Todos ali parecem felizes e ninguém lembra de nada triste. Nas paredes, entre as flores pintadas, há ouvidos pintados, pequenos e bonitos.",
        "Íris Vernis, a pintora preferida do Ateliê do Ouvinte, abre a porta do próprio ateliê para você. Fala dos ouvidos como quem fala de flores e não entende por que alguém teria medo deles.",
        "Quem fala de planos perto de um ouvido pintado recebe uma visita no dia seguinte. Cobrir os ouvidos com tinta cala aquela parede; os moradores fingem não ver.",
        "Nos canais de tinta, o Borrão Faminto, uma mancha viva feita das lembranças que a cidade apagou, ataca quem ainda lembra demais. Pode ser enfrentado, saciado com uma lembrança ou despistado.",
        "O protagonista decide o destino dos ouvidos pintados: cobri-los, contar a Íris para que servem ou usá-los para mandar um plano falso ao Ouvinte.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=3,
    final_enemy=("borrao_faminto", "Borrão Faminto", 26, 13),
    markers=(
        ("vitraliaPercorrida", "Vitrália percorrida", "narrativo"),
        ("ouvidosDescobertos", "O que são os ouvidos pintados descoberto", "narrativo"),
        ("borraoSuperado", "Borrão Faminto superado", "inimigo"),
        ("destinoDosOuvidos", "Destino dos ouvidos pintados decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "iris",
            "perfil": "civil",
            "nomePublico": "Íris Vernis",
            "referencia": "Íris Vernis",
            "nomeReal": "Íris Vernis, que pinta os ouvidos sem saber",
            "identidade": "pinta os ouvidos nas paredes por encomenda do Ateliê, achando que são enfeites; já bebeu tanta tinta que esqueceu que tem uma irmã na Borra",
            "segredo": "guarda um retrato de duas meninas de mãos dadas e não sabe quem é a outra",
            "termos": ["pinta os ouvidos", "esqueceu a irma"],
            "locais": ["atelie de iris", "vitralia", "galeria"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "ouvidosDescobertos",
            "pistas": [
                {"id": "encomenda", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "No ateliê de Íris, encomendas do Ateliê do Ouvinte pedem 'ouvidos' em endereços de quem reclamou da tinta."},
                {"id": "retrato", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Na parede de Íris, o retrato de duas meninas de mãos dadas; a outra menina tem o rosto de Sépia Vernis."},
                {"id": "irma", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Perguntada sobre a família, Íris diz que sempre foi sozinha e esfrega a mão como quem procura outra."},
                {"id": "parede", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Um ouvido pintado na esquina gira devagar na direção de quem fala mais alto."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III no portão de Vitrália, com a cidade de vidro brilhando e os ouvidos pintados entre as flores das "
        "paredes. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "grevista_ajudado"}, "efeitos": (
        {"tipo": "pista", "texto": "O grevista que subiu com você avisa: em Vitrália, não diga planos perto das flores pintadas."},
    )},
    {"se": {"marca": "grevista_entregue"}, "efeitos": (
        {"tipo": "nota", "texto": "A Galeria Alta confia no protagonista e o apresenta a Íris Vernis como amigo da cidade."},
    )},
    {"se": {"marca": "guardiao_quebrado"}, "efeitos": (
        {"tipo": "nota", "texto": "O Guardião de Vitral quebrado deixou um rombo no portão: Vitrália está desconfiada de quem veio de baixo."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "ouvidos_cobertos", "descricao": "Os ouvidos pintados foram cobertos.", "grupoExclusivo": "ouvidos",
     "mundo": ("ouvidosCobertos", True), "reputacao": {"atelie_ouvinte": -1}},
    {"id": "iris_avisada", "descricao": "Íris Vernis soube para que servem os ouvidos que ela pinta.", "grupoExclusivo": "ouvidos",
     "texto": r"\b(cont\w*|avis\w*|mostr\w*|expliq\w*|revel\w*)\b.{0,40}\b(iris)\b", "relacoes": {"iris": 2}},
    {"id": "ouvidos_usados", "descricao": "Você usou os ouvidos para mandar um plano falso ao Ouvinte.", "grupoExclusivo": "ouvidos",
     "texto": r"\b(engan\w*|plano falso|mentir\w*|ment\w* para|falso)\b", "reputacao": {"atelie_ouvinte": -1}},
    {"id": "borrao_saciado", "descricao": "O Borrão Faminto foi superado sem ser destruído.", "inimigoSuperado": "borrao_faminto"},
    {"id": "borrao_destruido", "descricao": "O Borrão Faminto foi destruído.", "inimigoCaido": "borrao_faminto"},
    {"id": "iris_reconhecida", "descricao": "Você descobriu que Íris pinta os ouvidos e esqueceu a irmã.",
     "atorRevelado": "iris", "relacoes": {"iris": 1}},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="retrato-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: A greve",
    place="A Borra e a ponte de vidro",
    objective=(
        "A greve da Borra virou barricada, e todos os olhos lá embaixo estão na ponte de vidro, por onde a tinta sobe e a comida desce. Saiba o que a greve prepara para ela. Gente de cima e de baixo atravessa a ponte o dia inteiro sem desconfiar de nada."
    ),
    beats=(
        "A ponte de vidro liga a Borra a Vitrália por cima dos moinhos. Por ela passa a tinta para cima e a comida para baixo. Na Borra, a greve virou barricada.",
        "Sépia Vernis recebe você atrás da barricada, entre barris empilhados. Quando alguém fala da ponte, ela olha para o relógio do outro lado.",
        "Na ponte, gente de cima e de baixo atravessa sem saber do plano: carregadores, crianças da Borra, pintores de Vitrália.",
        "Não há chefe para derrotar: a vitória vem por negociação, sabotagem do plano ou fuga com quem estiver na ponte. Nada obriga a lutar.",
        "O protagonista decide o destino da ponte de vidro: salvá-la, deixar que caia ou negociar uma trégua entre as duas cidades sobre ela.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=4,
    markers=(
        ("grevePercorrida", "A barricada da greve percorrida", "narrativo"),
        ("planoDescoberto", "O plano da greve para a ponte descoberto", "narrativo"),
        ("destinoDaPonte", "Destino da ponte de vidro decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "sepia",
            "perfil": "civil",
            "nomePublico": "Sépia Vernis",
            "referencia": "Sépia Vernis",
            "nomeReal": "Sépia Vernis, que planeja derrubar a ponte",
            "identidade": "planeja derrubar a ponte de vidro na hora da troca de turno, com gente em cima, para que Vitrália não possa mais fingir que a Borra não existe; a irmã dela costuma atravessar nessa hora",
            "segredo": "as cargas de pigmento explosivo estão escondidas nos barris da barricada",
            "termos": ["derrubar a ponte", "cargas na ponte"],
            "locais": ["barricada", "borra", "pilar da ponte", "ponte de vidro"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "planoDescoberto",
            "pistas": [
                {"id": "barris", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "Os barris da barricada não têm pigmento comum: têm pó de tinta que estoura quando molhado."},
                {"id": "horario", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Sépia olha para o relógio da ponte toda vez que alguém fala da troca de turno."},
                {"id": "irma", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Perguntada sobre a irmã, Sépia diz que Íris 'escolheu o lado de cima' e não olha nos olhos."},
                {"id": "pilar", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "No pilar da ponte, marcas frescas de corda e manchas de pó colorido."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV na barricada da Borra, com a ponte de vidro brilhando lá em cima e Sépia Vernis à frente dos "
        "grevistas. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "iris_avisada"}, "efeitos": (
        {"tipo": "elenco", "id": "iris", "nota": "desceu à Borra pela primeira vez em anos, com o retrato das duas meninas"},
        {"tipo": "pista", "texto": "Íris lembra de pedaços: a irmã sempre escondia as coisas perigosas nos barris."},
    )},
    {"se": {"marca": "ouvidos_usados"}, "efeitos": (
        {"tipo": "nota", "texto": "O plano falso que o protagonista mandou ao Ouvinte funcionou: os guardas de Vitrália estão no lado errado da cidade."},
    )},
    {"se": {"contador": ("planosOuvidos", ">=", 1)}, "efeitos": (
        {"tipo": "nota", "texto": "O Ouvinte ouviu o protagonista em Vitrália e mandou guardas à ponte antes dele chegar."},
    )},
    {"se": {"relacao": ("sepia", "<=", -1)}, "efeitos": (
        {"tipo": "nota", "texto": "Sépia não confia no protagonista e mente sobre o plano: as pistas pesam mais."},
    )},
)

MARCAS_ATO_4 = (
    {"id": "ponte_salva", "descricao": "A ponte de vidro foi salva e ninguém caiu.", "grupoExclusivo": "ponte",
     "texto": r"\b(salv\w*|segur\w*|impedi\w*|desarm\w*|molh\w* os barris|esvazi\w*|tir\w* (as )?cargas)\b",
     "reputacao": {"galeria_alta": 1}, "relacoes": {"iris": 1, "sepia": -1}},
    {"id": "tregua_na_ponte", "descricao": "As duas cidades fizeram uma trégua na ponte de vidro.", "grupoExclusivo": "ponte",
     "texto": r"\b(tregua|negoci\w*|acordo|convenc\w*|reun\w*)\b",
     "reputacao": {"greve_borra": 1, "galeria_alta": 1}, "relacoes": {"sepia": 1, "iris": 1}},
    {"id": "ponte_caida", "descricao": "A ponte de vidro caiu.", "grupoExclusivo": "ponte",
     "texto": r"\b(derrub\w*|caiu|cair|explod\w*|deix\w* cair)\b",
     "reputacao": {"greve_borra": 1, "galeria_alta": -2}, "relacoes": {"iris": -2, "sepia": 1}},
    {"id": "sepia_desmascarada", "descricao": "O plano de Sépia para a ponte foi descoberto.", "atorRevelado": "sepia"},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="retrato-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: O ateliê do Ouvinte",
    place="O Ateliê do Ouvinte, no alto de Vitrália",
    objective=(
        "No Ateliê do Ouvinte, cada retrato pendurado é uma lembrança que alguém de Vitrália perdeu. A cidade chama de deus quem escuta tudo. Vá até o fim da galeria e olhe o rosto dele. Se Vitrália vai saber quem ele é, isso depende do que você contar."
    ),
    beats=(
        "O Ateliê do Ouvinte é uma galeria sem fim de retratos pendurados. Cada retrato é uma lembrança que alguém de Vitrália esqueceu. Alguns mostram o seu rosto.",
        "Tancredo Gesso, o restaurador do Ateliê, serve chá e tem paciência para qualquer pergunta. Às vezes responde a uma frase dita baixinho do outro lado da sala.",
        "Nas paredes do Ateliê, os ouvidos pintados são maiores e vivos. Uma moldura de bolso, presa a uma corrente, oferece a quem a usa a cara de qualquer retrato da galeria.",
        "No fundo da galeria, o Retrato Vivo sai da moldura e fecha a passagem: é você, pintado com tudo o que você já esqueceu. Pode ser enfrentado, convencido (ele sabe o que você sabe) ou trancado de volta.",
        "O protagonista decide o destino de Tancredo: expor o homem por trás do Ouvinte à cidade ou poupá-lo em segredo, em troca das lembranças.",
    ),
    span="cerca de 12 turnos",
    recommended_level=4,
    final_enemy=("retrato_vivo", "Retrato Vivo", 34, 14),
    markers=(
        ("atelieInvadido", "O Ateliê do Ouvinte alcançado", "narrativo"),
        ("ouvinteDesmascarado", "Quem é o Ouvinte descoberto", "narrativo"),
        ("retratoSuperado", "Retrato Vivo superado", "inimigo"),
        ("destinoDeTancredo", "Destino de Tancredo decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "tancredo",
            "perfil": "civil",
            "nomePublico": "Tancredo Gesso",
            "referencia": "Tancredo Gesso",
            "nomeReal": "Tancredo Gesso, o homem por trás do Ouvinte",
            "identidade": "é o Ouvinte: pintou os ouvidos de Vitrália e guarda as lembranças roubadas como retratos, porque acredita que uma cidade sem lembranças ruins é feliz",
            "segredo": "o primeiro retrato da galeria é dele mesmo, criança, chorando; foi a primeira lembrança que ele apagou",
            "termos": ["ouvinte", "homem por tras do ouvinte"],
            "locais": ["atelie", "sala do cha", "galeria de retratos", "fundo da galeria"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "ouvinteDesmascarado",
            "pistas": [
                {"id": "primeiro", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "O primeiro retrato da galeria mostra um menino chorando, com o mesmo sinal no queixo de Tancredo."},
                {"id": "ouvido", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "Tancredo responde a uma frase dita baixinho do outro lado da sala, que ninguém mais ouviu."},
                {"id": "cha", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Tancredo sabe detalhes da viagem de você que só foram ditos perto de paredes pintadas."},
                {"id": "pinceis", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Os pincéis de Tancredo têm a mesma tinta dos ouvidos pintados da cidade."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V na porta do Ateliê do Ouvinte, com a galeria de retratos sem fim e Tancredo Gesso servindo chá. "
        "Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "ponte_salva"}, "efeitos": (
        {"tipo": "elenco", "id": "iris", "nota": "abriu a porta dos fundos do Ateliê para o protagonista"},
    )},
    {"se": {"marca": "tregua_na_ponte"}, "efeitos": (
        {"tipo": "elenco", "id": "sepia", "nota": "subiu a Vitrália com a trégua no bolso e quer ver o Ouvinte de perto"},
    )},
    {"se": {"marca": "ponte_caida"}, "efeitos": (
        {"tipo": "nota", "texto": "Com a ponte caída, Vitrália está de luto e com medo: os guardas do Ateliê atacam qualquer um que venha de baixo."},
    )},
    {"se": {"contador": ("planosOuvidos", ">=", 2)}, "efeitos": (
        {"tipo": "nota", "texto": "O Ouvinte ouviu planos demais do protagonista: Tancredo o espera e sabe por qual porta ele vai entrar."},
    )},
)

MARCAS_ATO_5 = (
    {"id": "tancredo_exposto", "descricao": "Tancredo Gesso foi exposto à cidade como o Ouvinte.", "grupoExclusivo": "tancredo",
     "texto": r"\b(expo\w*|denunci\w*|mostr\w*|revel\w*|cont\w*)\b.{0,40}\b(cidade|vitralia|todos|galeria|borra)\b",
     "reputacao": {"atelie_ouvinte": -2, "galeria_alta": 1, "greve_borra": 1}, "relacoes": {"tancredo": -2}},
    {"id": "tancredo_poupado", "descricao": "Tancredo foi poupado em segredo, em troca das lembranças.", "grupoExclusivo": "tancredo",
     "texto": r"\b(poup\w*|segredo|acordo|troca|perdo\w*|deix\w*)\b",
     "reputacao": {"atelie_ouvinte": 1}, "relacoes": {"tancredo": 2}},
    {"id": "retrato_convencido", "descricao": "O Retrato Vivo foi superado sem ser destruído.", "inimigoSuperado": "retrato_vivo"},
    {"id": "retrato_destruido", "descricao": "O Retrato Vivo foi destruído.", "inimigoCaido": "retrato_vivo"},
    {"id": "ouvinte_revelado", "descricao": "Você descobriu que o Ouvinte é Tancredo Gesso.", "atorRevelado": "tancredo"},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="retrato-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: A moldura do céu",
    place="A Moldura do Céu, o anel de vidro que segura Vitrália",
    objective=(
        "No alto da Moldura do Céu, o anel de vidro que segura Vitrália no ar, os potes de tinta de poder brilham como janelas acesas. O Ouvinte espera lá em cima e pode cair pela força ou pela conversa. Quebrar, dividir ou guardar a tinta: toda saída cobra um preço da cidade."
    ),
    beats=(
        "A Moldura do Céu é um anel de vidro que segura as ilhas de Vitrália. No alto dela, os potes de tinta de poder brilham como janelas acesas.",
        "A saga inteira cobra a conta na Moldura: as lembranças que você perdeu, os planos ditos perto das paredes, quem você salvou e quem expôs. As irmãs Vernis chegam ou não, conforme o que você escolheu.",
        "O Ouvinte, agora vestido com todas as lembranças da cidade, fala com a voz de alguém de quem você já não se lembra. Pode ser enfrentado, convencido a devolver as lembranças ou contido.",
        "Cada escolha tem preço: quebrar os potes devolve as lembranças e faz Vitrália descer; dividir a tinta dá poder a todos e faz todos esquecerem; manter a ordem deixa a Borra embaixo.",
        "O protagonista decide o destino dos potes de tinta: quebrá-los, dividir a tinta com a Borra ou manter a ordem do Ouvinte.",
    ),
    span="cerca de 12 a 15 turnos",
    recommended_level=5,
    final_enemy=("ouvinte", "o Ouvinte", 45, 15),
    markers=(
        ("molduraAlcancada", "A Moldura do Céu alcançada", "narrativo"),
        ("ouvinteSuperado", "O Ouvinte superado", "inimigo"),
        ("destinoDaTinta", "Destino dos potes de tinta decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "nenhuma")),
    abertura=(
        "Abra o Ato VI na subida à Moldura do Céu, com os potes de tinta brilhando lá em cima e Vitrália inteira em "
        "silêncio. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "O Ouvinte fica mais forte: "
ENTRADA_ATO_6 = (
    # O chefe escala por tinta na pele e por plano ouvido (com teto no motor).
    {"se": {"contador": ("tintaNaPele", ">=", 1)}, "efeitos": (
        {"tipo": "escalar", "inimigo": "ouvinte", "vida": 5, "ataque": 0, "nota": _ESCALA + "ele guarda uma lembrança do protagonista."},)},
    {"se": {"contador": ("tintaNaPele", ">=", 2)}, "efeitos": (
        {"tipo": "escalar", "inimigo": "ouvinte", "vida": 5, "ataque": 1, "nota": _ESCALA + "ele guarda duas lembranças do protagonista."},)},
    {"se": {"contador": ("tintaNaPele", ">=", 3)}, "efeitos": (
        {"tipo": "escalar", "inimigo": "ouvinte", "vida": 5, "ataque": 1,
         "nota": _ESCALA + "com três lembranças do protagonista, ele sabe quem o protagonista era. Quebrar os potes não está mais ao alcance."},)},
    {"se": {"contador": ("planosOuvidos", ">=", 1)}, "efeitos": (
        {"tipo": "escalar", "inimigo": "ouvinte", "vida": 5, "ataque": 0, "nota": _ESCALA + "ele ouviu os planos do protagonista."},)},
    {"se": {"contador": ("planosOuvidos", ">=", 3)}, "efeitos": (
        {"tipo": "escalar", "inimigo": "ouvinte", "vida": 5, "ataque": 1, "nota": _ESCALA + "ele sabe cada passo que o protagonista pensou dar."},)},
    {"se": {"marca": "tancredo_exposto"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "ouvinte", "vida": 5, "ataque": 1, "nota": _ESCALA + "exposto, ele não tem mais nada a perder."},)},
    # Com as duas irmãs do lado do protagonista, ele pode ser convencido sem luta.
    {"se": {"todas": ({"relacao": ("iris", ">=", 1)}, {"relacao": ("sepia", ">=", 1)})}, "efeitos": (
        {"tipo": "elenco", "id": "iris", "nota": "subiu à Moldura de mãos dadas com a irmã"},
        {"tipo": "elenco", "id": "sepia", "nota": "subiu à Moldura de mãos dadas com a irmã"},
        {"tipo": "nota", "texto": "Com as irmãs Vernis juntas, o Ouvinte vê a lembrança que ele mais quis apagar: ele pode ser convencido a devolver as lembranças (Persuasão)."},
    )},
    {"se": {"marca": "tancredo_poupado"}, "efeitos": (
        {"tipo": "pista", "texto": "Tancredo, poupado, deixou um bilhete: 'o primeiro retrato é o meu; mostre-o a mim e eu paro'."},
    )},
)

MARCAS_ATO_6 = (
    {"id": "potes_quebrados", "descricao": "Os potes de tinta foram quebrados e as lembranças voltaram.", "grupoExclusivo": "tinta",
     "texto": r"\b(quebr\w*|destr[uo]\w*|estilha\w*|derram\w*)\b", "bloqueadaSe": {"contador": ("tintaNaPele", ">=", 3)},
     "reputacao": {"greve_borra": 1, "atelie_ouvinte": -3}},
    {"id": "tinta_dividida", "descricao": "A tinta foi dividida com a Borra: todos têm poder e todos esquecem.", "grupoExclusivo": "tinta",
     "texto": r"\b(divid\w*|reparti\w*|compartilh\w*|d(ei|ou))\b.{0,40}\b(borra|todos|greve|cidade)\b",
     "reputacao": {"greve_borra": 2, "galeria_alta": -1}},
    {"id": "ordem_mantida", "descricao": "A ordem do Ouvinte foi mantida: Vitrália no céu, a Borra embaixo.", "grupoExclusivo": "tinta",
     "texto": r"\b(mant\w*|deix\w* como|guard\w*|preserv\w*)\b", "reputacao": {"galeria_alta": 2, "greve_borra": -2}},
    {"id": "ouvinte_convencido", "descricao": "O Ouvinte foi superado sem ser destruído.", "inimigoSuperado": "ouvinte"},
    {"id": "ouvinte_destruido", "descricao": "O Ouvinte foi destruído.", "inimigoCaido": "ouvinte"},
)

_OUVIDA = (("zonaOuvida", True),)
_TINTA = (("tintaDisponivel", True),)

RETRATO = Saga(
    id=SAGA_ID,
    arco_origem=("A13", "A37", "J16"),
    titulo=_TITULO,
    genero="Mistério e fantasia de cores",
    premissa=(
        "Sobre a Aquarela flutua Vitrália, uma cidade de vidro onde tintas dão poder, mas cada gole apaga uma lembrança "
        "de quem você era. Embaixo, na Borra, quem mói o pigmento está em greve. E as paredes de Vitrália têm ouvidos "
        "pintados: o Ouvinte, que a cidade trata como um deus, escuta tudo o que se diz."
    ),
    lore=LORE,
    atos=(
        Ato(1, "A moedora sem nome", "Apresentar a Aquarela e o preço da tinta.",
            "Uma moedora de pigmento acordou sem lembrar o próprio nome.",
            "A tinta de poder apaga lembranças, e alguém lá em cima vende mais do que devia.",
            "A greve da Borra ganha mais gente: ninguém quer moer o pigmento que apaga.",
            ATO_1, marcas=MARCAS_ATO_1, elenco=("sepia",)),
        Ato(2, "O elevador de tinta", "Subir à cidade de vidro.",
            "Só sobe a Vitrália quem tem passe, e alguém na gaiola não é quem diz ser.",
            "A greve tem gente dentro de Vitrália, e a tinta é oferecida a quem sobe.",
            "O elevador de tinta passa a ser vigiado pelos dois lados.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2, mundo=_TINTA),
        Ato(3, "As paredes ouvem", "Mostrar o olho, ou o ouvido, de quem manda.",
            "Em Vitrália, quem fala demais é visitado à noite.",
            "As paredes de Vitrália ouvem, e quem pinta os ouvidos não sabe para que servem.",
            "Moradores de Vitrália começam a cobrir as flores pintadas das paredes.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3, elenco=("iris",), mundo=_OUVIDA + _TINTA),
        Ato(4, "A greve", "Pôr as duas cidades frente a frente.",
            "A greve chegou ao limite, e a ponte de vidro é o alvo.",
            "As duas irmãs Vernis estão em lados opostos, e nenhum lado é inocente.",
            "O que acontece na ponte de vidro muda o caminho da tinta entre as duas cidades.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4, mundo=_TINTA),
        Ato(5, "O ateliê do Ouvinte", "Dar rosto ao deus falso.",
            "No alto de Vitrália, uma galeria de retratos guarda o que a cidade esqueceu.",
            "O Ouvinte é um homem comum que guarda as lembranças roubadas como retratos.",
            "Vitrália fica sabendo, ou não, quem é o Ouvinte.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5, mundo=_OUVIDA + _TINTA),
        Ato(6, "A moldura do céu", "Clímax e decisão moral.",
            "No anel de vidro que segura a cidade, os potes de tinta brilham como janelas acesas.",
            "A Moldura do Céu é feita de tinta: o poder da cidade é o que a mantém no alto.",
            "Vitrália e a Borra vivem com o destino dos potes de tinta.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="E",
    rank="C",
)
