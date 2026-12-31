"""Saga 16 — A Descida das Sete Cobranças (plano de 15/12, segunda rodada, item 3). Rank S, níveis 17 a 20.

Peça planejada no mapeamento como S+ (plan-saga-descida-das-cobrancas). Com o ok da Sasa em 15/12, entrou como
rank S, dentro do teto atual do jogo, sem a Ascensão. Arcos A26 e L00 (docs/referencias; o nome das obras fica só
no mapeamento): a descida em camadas por um poço sem fundo conhecido, onde descer é fácil e cada camada cobra um
preço de quem tenta subir; e o artefato que precisa voltar ao lugar escuro onde foi feito, levado por um grupo que
se desfaz no caminho, com um companheiro que quer o artefato para si. Teste do disfarce: não há apito, nem anel, nem
montanha de fogo, nem orfanato, nem robô de menino, nem povo pequeno. Aqui o poço é o Poço do Avesso, o artefato é a
Bússola que Mente (de A Cicatriz do Multiverso), e quem cobra é o próprio poço.

Fio com outras sagas: o que o personagem fez com o Véu em O Avesso da Costura muda o Ato 5.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "descida-das-sete-cobrancas"
_AVESSO = "avesso-da-costura"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- O Poço do Avesso é um buraco sem fundo conhecido no meio do Avesso, descendo em sete camadas. Descer não custa nada. Subir de uma camada para a de cima custa uma cobrança: o poço tira de quem sobe uma coisa que ele tem (o calor das mãos, uma lembrança, a voz por um tempo, o nome). Quem sobe sem pagar começa a virar do avesso.
- A Bússola que Mente, que o protagonista trouxe do fim de A Cicatriz do Multiverso (ou que chega a ele no Ato 1), nasceu no fundo do Poço. Ela não aponta para o norte: aponta para o que quem a segura mais quer. O segredo: ela foi feita pela Boca do Fundo como isca. O que a pessoa mais quer está sempre mais abaixo, então a Bússola leva quem a segura até o fundo, e cada pessoa que chega lá alimenta a Boca.
- Ilídia Abaixo, a guardiã da sexta camada, não guarda o fundo para impedir que desçam: guarda para impedir que a Boca suba. Enquanto a Bússola estiver longe do fundo, a Boca fica com fome e cava para cima uma camada a cada geração. Devolver a Bússola e selar o fundo a faz dormir por cem anos; destruir a Bússola no fundo a deixa sem isca para sempre, mas acorda tudo o que ela comeu; subir com a Bússola e pagar todas as cobranças é possível, e quem fizer isso volta à borda sem quase nada de si.
- A Irmã Doroteia Funda, guia dos romeiros, já desceu até a quarta camada e voltou: pagou com o calor das mãos e não sente mais nada do que toca. Gil Escarpa carrega a corda e quer a Bússola porque, nas mãos dele, ela aponta para a irmã, Rosa Escarpa, que desceu há dez anos. Paulino Desvão subiu da sexta camada sem pagar e está virando do avesso devagar. Rosa vive na quinta camada, mudada, e sabe para que a Bússola foi feita.
- Nenhum final é limpo: selar o fundo deixa o problema para quem vier daqui a cem anos; destruir a Bússola liberta os Ecos Invertidos que a Boca guardava; subir com ela custa ao protagonista quase tudo o que ele lembra.
"""

ELENCO = (
    ("doroteia", {"nome": "Irmã Doroteia Funda", "papel": "guia dos romeiros do Poço", "grupo": "romeiros"}),
    ("gil", {"nome": "Gil Escarpa", "papel": "companheiro que carrega a corda", "grupo": "romeiros"}),
    ("paulino", {"nome": "Paulino Desvão", "papel": "o homem que subiu sem pagar", "grupo": "romeiros"}),
    ("rosa", {"nome": "Rosa Escarpa", "papel": "a irmã de Gil, que desceu há dez anos", "grupo": "fundo"}),
    ("ilidia", {"nome": "Ilídia Abaixo", "papel": "guardiã da sexta camada", "grupo": "fundo"}),
)

GRUPOS = (
    ("romeiros", "os romeiros do Poço do Avesso"),
    ("fundo", "os que vivem nas camadas de baixo"),
)

_TITULO = "A Descida das Sete Cobranças"
_PISTA_CD = 19

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="descida-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: A borda que não cobra",
    place="Borda do Poço do Avesso, no Avesso",
    objective=(
        "Na Borda do Poço do Avesso, a Bússola que Mente aponta para baixo pela primeira vez, e uma Larva de Camada come a beira de pedra. Salve a beira, e a guia dos romeiros desce com você. Ela nunca tira as luvas."
    ),
    beats=(
        "A Borda do Poço do Avesso é um círculo de pedra virada ao contrário em volta de um buraco tão largo que a outra margem some na névoa lilás. Romeiros acampam ali, esperando coragem para descer.",
        "A Bússola que Mente, no seu bolso, para de girar e aponta para baixo, firme, pela primeira vez.",
        "A Irmã Doroteia Funda, guia dos romeiros, só desce de luvas, e nunca tira as luvas nem para comer. Quando alguém pergunta como ela voltou da quarta camada, ela esfrega as mãos como quem tenta esquentá-las.",
        "Uma Larva de Camada, branca e do tamanho de uma carroça, come a beira de pedra até ela ceder. Pode ser enfrentada, queimada com o óleo das lanternas dos romeiros, ou atraída para o buraco que ela mesma abriu.",
        "Com a beira firme de novo, Gil Escarpa estende a corda dos romeiros. O protagonista decide o destino da corda da borda: cortar a corda para ninguém seguir, levar a corda para baixo, ou amarrar a corda e deixar o caminho de volta.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=17,
    final_enemy=("larva_de_camada", "Larva de Camada", 150, 20),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "acido"),
                       ("resistencias", ("acido",))),
    markers=(
        ("bordaAlcancada", "A Borda do Poço do Avesso alcançada", "narrativo"),
        ("pagamentoDaGuia", "O que a guia pagou para voltar descoberto", "narrativo"),
        ("larvaSuperada", "Larva de Camada superada", "inimigo"),
        ("destinoDaCorda", "Destino da corda da borda decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "doroteia",
            "perfil": "guia",
            "nomePublico": "Irmã Doroteia Funda, guia dos romeiros",
            "referencia": "Irmã Doroteia",
            "nomeReal": "Doroteia, que pagou a quarta camada",
            "identidade": "já desceu até a quarta camada do Poço e voltou; para subir, pagou com o calor das mãos e não sente mais nada do que toca",
            "segredo": "as mãos dela, debaixo das luvas, estão cinzentas e frias como pedra, e ela sabe que subir da quinta camada custa uma lembrança inteira",
            "termos": ["calor das maos", "quarta camada"],
            "locais": ["borda do poco", "acampamento dos romeiros", "beira de pedra", "escada de cordas"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "pagamentoDaGuia",
            "pistas": [
                {"id": "luvas", "metodo": "investigar", "cd": _PISTA_CD, "peso": 2,
                 "texto": "Debaixo das luvas de Doroteia, mãos cinzentas e frias como pedra, que não sentem a brasa da fogueira."},
                {"id": "comida", "metodo": "observar", "cd": _PISTA_CD, "peso": 1,
                 "texto": "Doroteia segura a caneca quente sem soprar nem trocar de mão, e não percebe quando o caldo derrama."},
                {"id": "conta", "metodo": "conversar", "cd": _PISTA_CD, "peso": 1,
                 "texto": "Doroteia diz que 'o Poço não cobra para descer; cobra para subir, e cobra do jeito dele'."},
                {"id": "marcas", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Na beira de pedra, riscos de romeiros contando camadas: muitos riscos até três, poucos até quatro, nenhum depois."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I na Borda do Poço do Avesso, com a névoa lilás subindo do buraco, os romeiros acampados, a Bússola "
        "que Mente apontando firme para baixo e a pedra da beira estalando. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = ()

MARCAS_ATO_1 = (
    {"id": "corda_cortada", "descricao": "Você cortou a corda da borda para ninguém seguir.", "grupoExclusivo": "corda",
     "texto": r"\bcort\w*\b",
     "reputacao": {"romeiros": -1}, "relacoes": {"gil": -1}},
    {"id": "corda_levada", "descricao": "Você levou a corda da borda para baixo.", "grupoExclusivo": "corda",
     "texto": r"\blev\w*\b.{0,30}\bcorda\b",
     "relacoes": {"gil": 1}},
    {"id": "corda_amarrada", "descricao": "Você amarrou a corda e deixou o caminho de volta.", "grupoExclusivo": "corda",
     "texto": r"\b(amarr\w*|deix\w*)\b",
     "reputacao": {"romeiros": 2}, "relacoes": {"doroteia": 1}},
    {"id": "larva_atraida", "descricao": "A Larva de Camada foi superada sem morrer.", "inimigoSuperado": "larva_de_camada"},
    {"id": "larva_morta", "descricao": "A Larva de Camada morreu na borda.", "inimigoCaido": "larva_de_camada"},
    {"id": "doroteia_revelada", "descricao": "Doroteia contou que pagou a quarta camada com o calor das mãos.", "atorRevelado": "doroteia",
     "relacoes": {"doroteia": 1}},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="descida-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: A mata dos fôlegos",
    place="Mata dos Fôlegos, na segunda camada do Poço do Avesso",
    objective=(
        "Na Mata dos Fôlegos, as árvores respiram de cabeça para baixo, e um Coletor de Fôlego recolhe o ar de quem passa. Gil Escarpa pede para segurar a Bússola por um instante. Nas mãos dele, a agulha aponta para outro lugar."
    ),
    beats=(
        "A Mata dos Fôlegos cresce nas paredes da segunda camada, de cabeça para baixo: os troncos saem da pedra e as copas apontam para o fundo. As árvores enchem e esvaziam devagar, como peitos.",
        "O ar ali é ralo. Cada romeiro carrega um saquinho de couro cheio de fôlego da borda e respira dele aos poucos.",
        "Gil Escarpa pede para segurar a Bússola por um instante, e quando a recebe fica parado olhando a agulha, como quem reconhece alguém. Depois leva a mão livre ao peito, por cima da camisa, onde guarda um papel dobrado.",
        "Um Coletor de Fôlego, alto e magro, com uma fileira de bocas nas costas, recolhe o ar dos saquinhos e dos pulmões de quem passa. Pode ser enfrentado, enganado com saquinhos vazios, ou seguido até onde guarda o que recolhe.",
        "No ninho do Coletor, centenas de bolhas de fôlego presas em resina. O protagonista decide o destino dos fôlegos recolhidos: soltar os fôlegos presos, guardar os fôlegos num frasco para a subida, ou deixar os fôlegos com o Coletor.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=18,
    final_enemy=("coletor_de_folego", "Coletor de Fôlego", 156, 20),
    final_enemy_stats=(("ataque", 11), ("dado", 8), ("qtdDados", 3), ("danoMod", 6), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("mataAlcancada", "A Mata dos Fôlegos alcançada", "narrativo"),
        ("bussolaDeGil", "Para onde a Bússola aponta nas mãos de Gil descoberto", "narrativo"),
        ("coletorSuperado", "Coletor de Fôlego superado", "inimigo"),
        ("destinoDosFolegos", "Destino dos fôlegos recolhidos decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "densa")),
    atores=(
        {
            "id": "gil",
            "perfil": "aliado",
            "nomePublico": "Gil Escarpa, que carrega a corda",
            "referencia": "Gil",
            "nomeReal": "Gil, que procura a irmã no fundo",
            "identidade": "nas mãos dele, a Bússola aponta para a irmã, Rosa Escarpa, que desceu há dez anos e nunca subiu; ele não quer devolver a Bússola, quer usá-la para achar Rosa",
            "segredo": "guarda no peito uma carta de Rosa, escrita antes de descer, que termina com 'se a agulha um dia apontar para mim, não venha'",
            "termos": ["irma no fundo", "rosa escarpa"],
            "locais": ["mata dos folegos", "trilha das copas", "ninho do coletor", "tronco oco"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "bussolaDeGil",
            "pistas": [
                {"id": "carta", "metodo": "investigar", "cd": _PISTA_CD, "peso": 2,
                 "texto": "No peito de Gil, uma carta assinada por Rosa Escarpa: 'se a agulha um dia apontar para mim, não venha'."},
                {"id": "agulha", "metodo": "observar", "cd": _PISTA_CD, "peso": 1,
                 "texto": "Nas mãos de Gil, a agulha da Bússola não aponta para baixo: aponta para um lado da parede, e treme."},
                {"id": "nome", "metodo": "conversar", "cd": _PISTA_CD, "peso": 1,
                 "texto": "Gil pergunta se a Bússola 'aponta para gente também', e muda de assunto antes da resposta."},
                {"id": "riscos", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Num tronco oco, um nome riscado há anos com a ponta de uma faca: 'Rosa, segunda camada, ainda descendo'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II na Mata dos Fôlegos, com as árvores de cabeça para baixo respirando, o ar ralo, os saquinhos de "
        "couro dos romeiros e Gil Escarpa estendendo a mão para a Bússola. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "corda_cortada"}, "efeitos": (
        {"tipo": "nota", "texto": "Sem a corda da borda, os romeiros que ficaram em cima não podem descer atrás, nem jogar nada para baixo."},
    )},
    {"se": {"marca": "corda_levada"}, "efeitos": (
        {"tipo": "elenco", "id": "gil", "nota": "desceu com a corda enrolada no ombro, agradecido ao protagonista por não a deixar para trás"},
    )},
    {"se": {"marca": "larva_morta"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "coletor_de_folego", "vida": 4, "ataque": 0,
         "nota": "O Poço sentiu a Larva morta na borda e mandou o Coletor mais faminto do que nunca."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "folegos_soltos", "descricao": "Você soltou os fôlegos presos no ninho.", "grupoExclusivo": "folegos",
     "texto": r"\bsolt\w*\b",
     "reputacao": {"romeiros": 1, "fundo": 1}, "relacoes": {"gil": 1}},
    {"id": "folegos_guardados", "descricao": "Você guardou os fôlegos num frasco para a subida.", "grupoExclusivo": "folegos",
     "texto": r"\b(guard\w*|frasco)\b",
     "reputacao": {"romeiros": 1}},
    {"id": "folegos_deixados", "descricao": "Você deixou os fôlegos com o Coletor.", "grupoExclusivo": "folegos",
     "texto": r"\bdeix\w*\b",
     "reputacao": {"fundo": 1, "romeiros": -1}},
    {"id": "coletor_enganado", "descricao": "O Coletor de Fôlego foi superado sem morrer.", "inimigoSuperado": "coletor_de_folego"},
    {"id": "coletor_morto", "descricao": "O Coletor de Fôlego morreu na mata.", "inimigoCaido": "coletor_de_folego"},
    {"id": "gil_revelado", "descricao": "Gil contou que a Bússola aponta para a irmã dele.", "atorRevelado": "gil",
     "relacoes": {"gil": 1}},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="descida-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: O homem que subiu",
    place="Vila dos Que Subiram, na terceira camada do Poço do Avesso",
    objective=(
        "Aceite o mapa de Paulino Desvão, que sabe de cor o preço de cada subida, e passe a noite na Vila dos Que Subiram, onde um Eco Invertido ronda as casas. Ninguém ali sabe o que Paulino pagou para voltar."
    ),
    beats=(
        "A Vila dos Que Subiram é um punhado de casas de pedra presas na parede da terceira camada, com escadas de corda entre as janelas. Quem mora ali desceu e não teve coragem de seguir nem de pagar para voltar.",
        "Paulino Desvão recebe os romeiros com mapa desenhado à mão de todas as camadas até a sexta. Sabe o preço de cada subida de cor.",
        "Paulino veste roupas do avesso, com as costuras para fora, e de vez em quando a voz dele sai de trás, como se viesse das costas. Ele nunca desabotoa a camisa e, sem perceber, conta alguma coisa nos dedos.",
        "Um Eco Invertido, alguém virado do avesso com o rosto para dentro, ronda as casas pedindo para subir. Pode ser enfrentado, guiado para longe com a voz de Paulino, ou levado à luz da única lanterna de luz branca da vila.",
        "Paulino pede para descer junto. O protagonista decide o destino de Paulino: pagar a cobrança de Paulino com algo seu, levar Paulino junto para o fundo, ou deixar Paulino na vila.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=18,
    final_enemy=("eco_invertido", "Eco Invertido", 162, 21),
    final_enemy_stats=(("ataque", 11), ("dado", 12), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "necrotico"),
                       ("resistencias", ("necrotico", "frio"))),
    markers=(
        ("vilaAlcancada", "A Vila dos Que Subiram alcançada", "narrativo"),
        ("subidaDePaulino", "O que aconteceu com o homem que subiu descoberto", "narrativo"),
        ("ecoSuperado", "Eco Invertido superado", "inimigo"),
        ("destinoDePaulino", "Destino de Paulino decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "paulino",
            "perfil": "aliado",
            "nomePublico": "Paulino Desvão, o homem do mapa",
            "referencia": "Paulino",
            "nomeReal": "Paulino, que subiu sem pagar",
            "identidade": "subiu da sexta camada sem pagar a cobrança, e por isso está virando do avesso devagar; os Ecos Invertidos são os que fizeram o mesmo e terminaram de virar",
            "segredo": "debaixo da camisa do avesso, o peito de Paulino já está virado para dentro, e ele conta os dias que faltam até virar Eco",
            "termos": ["subiu sem pagar", "virando do avesso"],
            "locais": ["vila dos que subiram", "casa de paulino", "escadas de corda", "lanterna branca"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "subidaDePaulino",
            "pistas": [
                {"id": "peito", "metodo": "investigar", "cd": _PISTA_CD, "peso": 2,
                 "texto": "Debaixo da camisa de Paulino, o peito afundado para dentro, com a pele do avesso, como a dos Ecos."},
                {"id": "voz", "metodo": "observar", "cd": _PISTA_CD, "peso": 1,
                 "texto": "Quando Paulino se cansa, a voz dele sai das costas, e ele vira o corpo para a voz voltar para a frente."},
                {"id": "preco", "metodo": "conversar", "cd": _PISTA_CD, "peso": 1,
                 "texto": "Paulino sabe o preço de cada subida até a sexta, menos o da sexta para a quinta: 'esse eu não paguei'."},
                {"id": "calendario", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Na parede da casa de Paulino, um calendário riscado dia a dia, com uma data marcada mais à frente: 'Eco'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III na Vila dos Que Subiram, com as casas de pedra presas na parede, as escadas de corda balançando e "
        "Paulino Desvão abrindo o mapa das camadas sobre a mesa. Ao longe, alguém pede para subir. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "folegos_guardados"}, "efeitos": (
        {"tipo": "pista", "texto": "O frasco de fôlegos guardado na mata pode acalmar um Eco Invertido por um instante."},
    )},
    {"se": {"marca": "gil_revelado"}, "efeitos": (
        {"tipo": "elenco", "id": "gil", "nota": "pergunta a Paulino, antes de tudo, se ele viu uma mulher chamada Rosa lá embaixo"},
    )},
    {"se": {"marca": "corda_amarrada"}, "efeitos": (
        {"tipo": "nota", "texto": "A corda amarrada na borda chega até a vila: os moradores dizem que é a primeira em anos."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "paulino_pago", "descricao": "Você pagou a cobrança de Paulino com algo seu.", "grupoExclusivo": "paulino",
     "texto": r"\bpag\w*\b",
     "reputacao": {"romeiros": 2}, "relacoes": {"paulino": 3}},
    {"id": "paulino_levado", "descricao": "Você levou Paulino junto para o fundo.", "grupoExclusivo": "paulino",
     "texto": r"\blev\w*\b.{0,30}\bpaulino\b",
     "relacoes": {"paulino": 1}},
    {"id": "paulino_deixado", "descricao": "Você deixou Paulino na vila.", "grupoExclusivo": "paulino",
     "texto": r"\bdeix\w*\b",
     "relacoes": {"paulino": -1}},
    {"id": "eco_guiado", "descricao": "O Eco Invertido foi superado sem ser destruído.", "inimigoSuperado": "eco_invertido",
     "relacoes": {"paulino": 1}},
    {"id": "eco_destruido", "descricao": "O Eco Invertido foi destruído.", "inimigoCaido": "eco_invertido"},
    {"id": "paulino_revelado", "descricao": "Paulino contou que subiu sem pagar e está virando do avesso.", "atorRevelado": "paulino",
     "relacoes": {"paulino": 1}},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="descida-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: A agulha que mente",
    place="Bosque do Verso, na quinta camada do Poço do Avesso",
    objective=(
        "No Bosque do Verso, uma mulher de cabelo branco reconhece a Bússola antes de reconhecer o irmão. Ela sabe para que a Bússola foi feita. Abra caminho até ela entre as raízes que puxam para baixo."
    ),
    beats=(
        "O Bosque do Verso fica na quinta camada: as árvores crescem em pares, uma para cima e outra igual para baixo, como num espelho, e a luz lilás vem do chão.",
        "A Bússola que Mente esquenta no seu bolso. A agulha gira cada vez mais rápido, sempre para baixo, mesmo quando você olha para cima.",
        "Rosa Escarpa vive ali, de cabelo branco e olhos sem cor, cuidando das raízes. Ela reconhece a Bússola antes de reconhecer o irmão e, ao vê-la, fecha a mão sobre um cordão que leva no pescoço.",
        "Uma Raiz que Puxa, um emaranhado vivo do tamanho de uma casa, arrasta para o fundo tudo o que segura. Pode ser enfrentada, cortada pelas raízes velhas que Rosa aponta, ou acalmada quando a Bússola sai de perto.",
        "Rosa conta para que a Bússola foi feita. O protagonista decide o destino da Bússola que Mente: quebrar a agulha da Bússola, dar a Bússola a Rosa, ou seguir a Bússola até o fundo.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=19,
    final_enemy=("raiz_que_puxa", "Raiz que Puxa", 168, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 2), ("danoMod", 7), ("tipoDano", "contundente"),
                       ("resistencias", ("contundente",))),
    markers=(
        ("bosqueAlcancado", "O Bosque do Verso alcançado", "narrativo"),
        ("verdadeDaBussola", "Para que a Bússola foi feita descoberto", "narrativo"),
        ("raizSuperada", "Raiz que Puxa superada", "inimigo"),
        ("destinoDaAgulha", "Destino da Bússola que Mente decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "densa")),
    atores=(
        {
            "id": "rosa",
            "perfil": "aliado",
            "nomePublico": "mulher de cabelo branco que cuida das raízes",
            "referencia": "mulher das raízes",
            "nomeReal": "Rosa Escarpa, a irmã de Gil",
            "identidade": "sabe que a Bússola foi feita pela Boca do Fundo como isca: aponta para o que a pessoa mais quer porque o que ela mais quer fica sempre mais abaixo, e quem chega ao fundo alimenta a Boca",
            "segredo": "seguiu uma Bússola igual há dez anos e só parou na quinta camada porque a agulha quebrou na queda; guarda a agulha quebrada num cordão",
            "termos": ["feita para descer", "alimentar a boca"],
            "locais": ["bosque do verso", "casa de raizes", "arvores espelhadas", "poco de luz"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "verdadeDaBussola",
            "pistas": [
                {"id": "cordao", "metodo": "investigar", "cd": _PISTA_CD, "peso": 2,
                 "texto": "No cordão de Rosa, uma agulha de bússola quebrada ao meio, igual à da Bússola que Mente."},
                {"id": "raizes", "metodo": "observar", "cd": _PISTA_CD, "peso": 1,
                 "texto": "As raízes do bosque se viram devagar para a Bússola, como plantas para o sol, e puxam para baixo."},
                {"id": "isca", "metodo": "conversar", "cd": _PISTA_CD, "peso": 1,
                 "texto": "Rosa diz que 'o que você mais quer mora sempre um pouco mais abaixo; foi assim que ela me trouxe'."},
                {"id": "ossos", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Entre as raízes, bússolas velhas e enferrujadas, dezenas, todas com a agulha apontando para o mesmo lugar: o fundo."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV no Bosque do Verso, com as árvores espelhadas, a luz lilás vindo do chão, a Bússola esquentando no "
        "bolso e uma mulher de cabelo branco erguendo os olhos das raízes. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "paulino_levado"}, "efeitos": (
        {"tipo": "elenco", "id": "paulino", "nota": "desceu junto, com o mapa, e avisa que daqui para baixo o desenho dele é só lembrança"},
    )},
    {"se": {"marca": "paulino_pago"}, "efeitos": (
        {"tipo": "nota", "texto": "Paulino parou de virar do avesso: a voz dele voltou para a frente de vez, e ele desenhou de memória o caminho até a sexta camada."},
    )},
    {"se": {"marca": "eco_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "raiz_que_puxa", "vida": 4, "ataque": 0,
         "nota": "A Raiz sentiu o Eco destruído e puxa com mais força, como quem cobra a perda."},
    )},
)

MARCAS_ATO_4 = (
    {"id": "agulha_quebrada", "descricao": "Você quebrou a agulha da Bússola.", "grupoExclusivo": "agulha",
     "texto": r"\bquebr\w*\b",
     "reputacao": {"fundo": 1}, "relacoes": {"rosa": 2}},
    {"id": "bussola_com_rosa", "descricao": "Você deu a Bússola a Rosa.", "grupoExclusivo": "agulha",
     "texto": r"\b(d[aeo]\w*|entreg\w*)\b.{0,30}\brosa\b",
     "relacoes": {"rosa": 1, "gil": 1}},
    {"id": "bussola_seguida", "descricao": "Você seguiu a Bússola até o fundo.", "grupoExclusivo": "agulha",
     "texto": r"\bsegu\w*\b",
     "relacoes": {"rosa": -1}},
    {"id": "raiz_acalmada", "descricao": "A Raiz que Puxa foi superada sem morrer.", "inimigoSuperado": "raiz_que_puxa",
     "relacoes": {"rosa": 1}},
    {"id": "raiz_morta", "descricao": "A Raiz que Puxa morreu no bosque.", "inimigoCaido": "raiz_que_puxa"},
    {"id": "rosa_revelada", "descricao": "Rosa contou que a Bússola é a isca da Boca do Fundo.", "atorRevelado": "rosa",
     "relacoes": {"rosa": 1, "gil": 1}},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="descida-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: A sexta cobrança",
    place="Degrau das Cobranças, na sexta camada do Poço do Avesso",
    objective=(
        "No Degrau das Cobranças, cada degrau guarda o que alguém deixou: um sapato, uma trança, um nome. A guardiã de pedra preta barra a descida, nunca a subida. Ela não luta do lado que parece."
    ),
    beats=(
        "O Degrau das Cobranças é uma escadaria larga de pedra preta que desce para o escuro da sexta camada. Em cada degrau, uma coisa deixada por alguém: um sapato, um retrato, uma trança, um nome escrito num papel.",
        "Daqui para baixo não há volta sem pagar caro. O ar pesa, e a Bússola que Mente puxa o bolso para baixo como se fosse de chumbo.",
        "Ilídia Abaixo, a guardiã da sexta camada, de armadura de pedra preta, não deixa ninguém descer, mas também não impede ninguém de subir. As pedras da armadura dela têm poeira nova, e ela vira o rosto para o fundo a cada estalo que sobe de lá.",
        "O Cobrador da Sexta, um gigante feito dos objetos deixados nos degraus, exige o preço de quem passa. Pode ser enfrentado, pago com algo que valha, ou enganado com uma coisa que parece valer.",
        "Ilídia mostra o que espera no fundo. O protagonista decide o destino da cobrança da sexta camada: pagar a cobrança com uma lembrança minha, fazer Ilídia pagar no meu lugar, ou recusar a cobrança e descer assim mesmo.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=19,
    final_enemy=("cobrador_da_sexta", "Cobrador da Sexta", 176, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 12), ("qtdDados", 2), ("danoMod", 7), ("tipoDano", "contundente"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("degrauAlcancado", "O Degrau das Cobranças alcançado", "narrativo"),
        ("guardaDeIlidia", "O que a guardiã guarda de verdade descoberto", "narrativo"),
        ("cobradorSuperado", "Cobrador da Sexta superado", "inimigo"),
        ("destinoDaCobranca", "Destino da cobrança da sexta camada decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "parcial"), ("ruido", "baixo")),
    atores=(
        {
            "id": "ilidia",
            "perfil": "guarda",
            "nomePublico": "guardiã de armadura de pedra preta",
            "referencia": "guardiã da sexta",
            "nomeReal": "Ilídia Abaixo, que segura a Boca",
            "identidade": "não guarda o fundo para impedir que desçam: guarda para impedir que a Boca suba; enquanto a Bússola estiver longe do fundo, a Boca cava para cima uma camada a cada geração",
            "segredo": "a armadura dela é feita das pedras da sétima camada, que ela arranca toda noite para tapar o buraco que a Boca abre de baixo para cima",
            "termos": ["isca da boca", "a boca sobe"],
            "locais": ["degrau das cobrancas", "escadaria preta", "posto da guardia", "buraco tapado"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "guardaDeIlidia",
            "pistas": [
                {"id": "pedras", "metodo": "investigar", "cd": _PISTA_CD, "peso": 2,
                 "texto": "No fim da escadaria, um buraco tapado com pedras pretas recém-arrancadas, iguais às da armadura de Ilídia, e marcas de algo empurrando de baixo."},
                {"id": "costas", "metodo": "observar", "cd": _PISTA_CD, "peso": 1,
                 "texto": "Ilídia nunca dá as costas para o fundo, nem quando conversa; fica de frente para o escuro, de lança baixa."},
                {"id": "subir", "metodo": "conversar", "cd": _PISTA_CD, "peso": 1,
                 "texto": "Ilídia diz que 'quem sobe não me preocupa; o que me preocupa é o que vem subindo atrás da isca'."},
                {"id": "degraus", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Os degraus mais de baixo são novos: alguém os construiu por cima dos antigos, como se o fundo estivesse subindo."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V no Degrau das Cobranças, com a escadaria preta descendo para o escuro, os objetos deixados em cada "
        "degrau, a Bússola pesando como chumbo e uma guardiã de pedra preta de frente para o fundo. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "bussola_com_rosa"}, "efeitos": (
        {"tipo": "elenco", "id": "rosa", "nota": "desceu com a Bússola na mão, ao lado de Gil, para devolvê-la ela mesma"},
    )},
    {"se": {"marca": "agulha_quebrada"}, "efeitos": (
        {"tipo": "nota", "texto": "Com a agulha quebrada, a Bússola não puxa mais ninguém, mas a Boca do Fundo sentiu a isca calar e está cavando mais depressa."},
    )},
    {"se": {"outraSaga": (_AVESSO, "veu_descosturado")}, "efeitos": (
        {"tipo": "nota", "texto": "Com o Véu descosturado em O Avesso da Costura, as camadas do Poço se tocam: o fundo está mais perto do que deveria."},
    )},
    {"se": {"outraSaga": (_AVESSO, "veu_arrematado")}, "efeitos": (
        {"tipo": "pista", "texto": "O Véu arrematado em O Avesso da Costura segura as bordas das camadas: o buraco que a Boca abre fecha um pouco a cada noite."},
    )},
)

MARCAS_ATO_5 = (
    {"id": "cobranca_paga", "descricao": "Você pagou a cobrança da sexta camada com uma lembrança.", "grupoExclusivo": "cobranca",
     "texto": r"\bpag\w*\b.{0,30}\b(lembran\w*|minha)\b",
     "reputacao": {"fundo": 2}, "relacoes": {"ilidia": 2}},
    {"id": "ilidia_pagou", "descricao": "Você fez Ilídia pagar no seu lugar.", "grupoExclusivo": "cobranca",
     "texto": r"\bilidia\b",
     "reputacao": {"fundo": -2}, "relacoes": {"ilidia": -2}},
    {"id": "cobranca_recusada", "descricao": "Você recusou a cobrança e desceu assim mesmo.", "grupoExclusivo": "cobranca",
     "texto": r"\brecus\w*\b",
     "reputacao": {"fundo": -1}},
    {"id": "cobrador_enganado", "descricao": "O Cobrador da Sexta foi superado sem ser destruído.", "inimigoSuperado": "cobrador_da_sexta"},
    {"id": "cobrador_destruido", "descricao": "O Cobrador da Sexta foi destruído.", "inimigoCaido": "cobrador_da_sexta"},
    {"id": "ilidia_revelada", "descricao": "Ilídia contou que segura a Boca do Fundo, que sobe atrás da isca.", "atorRevelado": "ilidia",
     "relacoes": {"ilidia": 1}},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="descida-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: A Boca do Fundo",
    place="Fundo do Poço do Avesso, na sétima camada, no Avesso",
    objective=(
        "No Fundo do Poço do Avesso, bússolas sem conta apontam para a garganta da Boca, que se abre para receber a sua de volta. Segure firme a corrente. A Boca tem a fome de cem anos."
    ),
    beats=(
        "O Fundo do Poço do Avesso não tem chão: é uma garganta de pedra lilás que respira, com camadas de dentes que se abrem e fecham devagar. Em volta, bússolas sem conta, todas apontando para o meio.",
        "A Bússola que Mente salta no bolso, quente, e aponta para o meio da garganta com tanta força que a corrente range.",
        "Quem desceu junto espera o que você vai fazer. Se Rosa e Gil estiverem ali, olham juntos para cima pela primeira vez em dez anos.",
        "A Boca do Fundo se abre, com a fome de cem anos, e o ar inteiro do fundo puxa para dentro. Pode ser enfrentada, acalmada com a Bússola erguida longe dela, ou fechada pelas pedras de Ilídia, se Ilídia estiver ali.",
        "O protagonista decide o destino da Bússola que Mente: devolver a Bússola à Boca e selar o fundo, destruir a Bússola no fundo, ou subir com a Bússola e pagar todas as cobranças da volta.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=20,
    final_enemy=("boca_do_fundo", "A Boca do Fundo", 188, 22),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 3), ("danoMod", 6), ("tipoDano", "necrotico"),
                       ("resistencias", ("necrotico", "psiquico"))),
    markers=(
        ("fundoAlcancado", "O Fundo do Poço do Avesso alcançado", "narrativo"),
        ("fomeDaBoca", "A fome da Boca do Fundo compreendida", "narrativo"),
        ("bocaSuperada", "A Boca do Fundo superada", "inimigo"),
        ("destinoDaBussola", "Destino da Bússola que Mente no fundo decidido", "final"),
    ),
    marcos_extras=(
        ("fomeDaBoca", {"pericia": "investigacao"}),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "parcial")),
    abertura=(
        "Abra o Ato VI no Fundo do Poço do Avesso, com a garganta de pedra lilás respirando, as bússolas sem conta "
        "apontando para o meio e a Bússola que Mente saltando no bolso do protagonista. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "A Boca do Fundo está mais forte: "

ENTRADA_ATO_6 = (
    {"se": {"marca": "cobranca_recusada"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "boca_do_fundo", "vida": 6, "ataque": 1,
         "nota": _ESCALA + "o protagonista desceu sem pagar, e o Poço inteiro cobra dele agora, de uma vez."},)},
    {"se": {"marca": "cobrador_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "boca_do_fundo", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "os objetos do Cobrador destruído rolaram escada abaixo, e ela os engoliu."},)},
    {"se": {"marca": "bussola_seguida"}, "efeitos": (
        {"tipo": "nota", "texto": "Seguindo a agulha, o protagonista chegou ao fundo pelo caminho que a Boca quis: direto na frente dela."},
    )},
    # Quem ouviu Ilídia e não quebrou a agulha chega com a isca inteira e a guardiã: a Boca pode ser selada sem luta.
    {"se": {"todas": ({"marca": "ilidia_revelada"}, {"nenhuma": ({"marca": "ilidia_pagou"},)})}, "efeitos": (
        {"tipo": "nota", "texto": "Com Ilídia ao lado e a Bússola erguida, a Boca pode ser acalmada e selada sem luta (Persuasão)."},
        {"tipo": "elenco", "id": "ilidia", "nota": "desceu ao fundo pela primeira vez, com as pedras da armadura prontas para fechar a garganta"},
    )},
    {"se": {"marca": "folegos_soltos"}, "efeitos": (
        {"tipo": "pista", "texto": "Os fôlegos soltos na Mata subiram para a borda: lá em cima, os romeiros respiram ar bom pela primeira vez em anos."},
    )},
)

MARCAS_ATO_6 = (
    {"id": "fundo_selado", "descricao": "A Bússola voltou à Boca, e o fundo foi selado por cem anos.", "grupoExclusivo": "bussola",
     "texto": r"\b(devolv\w*|sel\w*)\b",
     "reputacao": {"fundo": 2, "romeiros": 1}, "relacoes": {"ilidia": 2}},
    {"id": "bussola_destruida", "descricao": "A Bússola foi destruída no fundo, e os Ecos guardados pela Boca acordaram.", "grupoExclusivo": "bussola",
     "texto": r"\bdestru\w*\b.{0,30}\bbussola\b",
     "reputacao": {"fundo": -1, "romeiros": 2}, "relacoes": {"rosa": 1, "paulino": 1}},
    {"id": "bussola_subiu", "descricao": "Você subiu com a Bússola e pagou todas as cobranças da volta.", "grupoExclusivo": "bussola",
     "texto": r"\bsub\w*\b",
     "reputacao": {"romeiros": 1}, "relacoes": {"gil": 1, "doroteia": 1}},
    {"id": "boca_acalmada", "descricao": "A Boca do Fundo foi superada sem morrer.", "inimigoSuperado": "boca_do_fundo"},
    {"id": "boca_ferida", "descricao": "A Boca do Fundo caiu, ferida, no escuro da sétima camada.", "inimigoCaido": "boca_do_fundo",
     "reputacao": {"fundo": -1}},
)

DESCIDA = Saga(
    id=SAGA_ID,
    arco_origem=("A26", "L00"),
    titulo=_TITULO,
    genero="Descida em camadas, um artefato que precisa voltar e o preço de subir",
    premissa=(
        "No meio do Avesso, o Poço desce em sete camadas. Descer não custa nada; cada camada cobra um preço de quem tenta "
        "subir. A Bússola que Mente aponta firme para baixo pela primeira vez. Você vai decidir o que fazer com ela quando "
        "souber para que foi feita."
    ),
    lore=LORE,
    atos=(
        Ato(1, "A borda que não cobra", "Apresentar o Poço, a cobrança e a guia.",
            "Na borda do Poço do Avesso, uma larva come a beira de pedra.",
            "Subir cobra de cada um um preço, e a guia já pagou o dela.",
            "Os romeiros da borda ouvem a Bússola zumbir, apontando para baixo.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1),
        Ato(2, "A mata dos fôlegos", "Mostrar o companheiro que quer a Bússola.",
            "Na mata que respira, uma criatura recolhe o ar de quem passa.",
            "Nas mãos de Gil, a Bússola aponta para a irmã dele.",
            "Uma rajada de ar bom sobe do Poço e chega à borda por uma noite.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2, elenco=("gil",)),
        Ato(3, "O homem que subiu", "Mostrar o preço de não pagar.",
            "Na vila presa na parede, um homem sabe o preço de cada subida.",
            "Quem sobe sem pagar vira do avesso, devagar.",
            "Na Vila dos Que Subiram, uma lanterna branca se acende de novo.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3, elenco=("paulino",)),
        Ato(4, "A agulha que mente", "Virar a Bússola do avesso.",
            "No bosque espelhado, a irmã de Gil reconhece a Bússola.",
            "A Bússola é a isca da Boca do Fundo.",
            "Todas as bússolas do Avesso param ao mesmo tempo, por um instante.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4, elenco=("rosa",)),
        Ato(5, "A sexta cobrança", "Mostrar o que sobe do fundo.",
            "Na escadaria preta, a guardiã barra o caminho para baixo.",
            "A guardiã segura a Boca, que sobe atrás da isca.",
            "O Avesso inteiro sente o chão tremer de baixo para cima.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5, elenco=("ilidia",)),
        Ato(6, "A Boca do Fundo", "Clímax e decisão moral.",
            "No fundo do Poço, a Boca se abre para receber a Bússola.",
            "A Boca não odeia ninguém: tem fome, e a fome dela cava para cima.",
            "O Poço do Avesso sente o destino da Bússola: por uma noite, ninguém paga para subir.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="S",
)
