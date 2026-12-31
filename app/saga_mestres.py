"""Saga 11 — Os Quatro Mestres Antes do Ocaso (Plano de melhoria de 15/12, item 1c). Rank B, níveis 8 a 11.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
o herói que precisa aprender com mestres de quatro elementos, em quatro terras, antes de um prazo marcado no céu,
com um companheiro de viagem que não é quem diz (arco A36); e a sequência de templos em que cada um, vencido, dá a
ferramenta que abre o próximo, até a porta final que o vilão também quer abrir (arco J01). Teste do disfarce: não há
dobra de elementos, nem nação do fogo, nem cometa, nem espada no pedestal, nem princesa, nem triângulo dourado. Aqui
os mestres ensinam golpes que já existem no jogo, as torres são de quatro mundos do multiverso, a chave é um molho de
quatro dentes, e o Ocaso é um pôr do sol que os quatro mundos vão ver ao mesmo tempo.

Fio com outras sagas: o que o personagem fez com a Brasa em Os Herdeiros do Inverno Parado muda a Torre da Brasa
(Ato 2), e o que ele fez com o Areal em O Herdeiro da Areia Lenta muda a Torre da Pedra (Ato 4).
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "quatro-mestres-antes-do-ocaso"
_HERDEIROS = "herdeiros-do-inverno-parado"
_AREAL = "herdeiro-da-areia-lenta"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- Uma vez a cada mil anos, o sol dos quatro mundos (Relento, Cinzário, Metrônomo e Areal das Horas) se põe na mesma hora. É o Ocaso. Da última vez, o sol demorou um ano para voltar, e os quatro mundos quase morreram no escuro.
- Há quarenta anos, cinco mestres ergueram quatro torres no mesmo dia, uma em cada mundo, para segurar o sol na hora do próximo Ocaso: Celina Ventania (vento, Relento), Bento Fuligem (brasa, Cinzário), Severo Catraca (relâmpago, Metrônomo), Dulce Vidrada (pedra, Areal das Horas) e Sabino, o quinto, o mais jovem, que estudava as horas.
- Cada torre guarda um dente de uma chave. Os quatro dentes, juntos num molho, abrem a Porta do Ocaso, no fundo do Areal das Horas. Do outro lado da porta fica o lugar onde o sol se põe. Quem abre a porta com os quatro mestres ao lado pode empurrar o sol de volta para o céu. É para isso que as torres existem.
- Sabino perdeu a fé no plano. Fez as contas e acha que os quatro mestres, já velhos, não aguentam empurrar o sol. Quer abrir a porta sozinho e parar o tempo um instante antes do Ocaso: os quatro mundos ficariam para sempre no fim de tarde, sem noite e sem amanhã. Ele se chama agora Sabino Ocaso.
- Sabino não pode vencer as torres: os guardiões o conhecem. Por isso precisa que outra pessoa junte os dentes. Mandou a própria filha, Joana Pavio, seguir o herói como aprendiz de viagem e contar os dentes.
- Bento Fuligem já fez um pacto com Sabino: entregou o dente verdadeiro em troca de as chaminés do Cinzário nunca apagarem. O dente que ficou na Torre da Brasa é falso, e Bento sabe fazer outro, verdadeiro, se quiser.
- Nenhum final é limpo: empurrar o sol com os mestres pode matar um deles de cansaço; parar o tempo com Sabino salva todos do escuro, mas ninguém mais envelhece, nasce ou acaba nada; trancar a porta para sempre deixa o Ocaso vir, e os quatro mundos passam um ano no escuro, sabendo se virar sozinhos.
"""

ELENCO = (
    ("joana", {"nome": "Joana Pavio", "papel": "aprendiz que acompanha o protagonista", "grupo": "ocaso"}),
    ("celina", {"nome": "Celina Ventania", "papel": "mestra do vento, no Relento", "grupo": "mestres"}),
    ("bento", {"nome": "Bento Fuligem", "papel": "mestre da brasa, no Cinzário", "grupo": "mestres"}),
    ("severo", {"nome": "Severo Catraca", "papel": "mestre do relâmpago, no Metrônomo", "grupo": "mestres"}),
    ("dulce", {"nome": "Dulce Vidrada", "papel": "mestra da pedra, no Areal das Horas", "grupo": "mestres"}),
    ("sabino", {"nome": "Sabino Ocaso", "papel": "o quinto mestre, que quer parar o tempo", "grupo": "ocaso"}),
)

GRUPOS = (
    ("mestres", "os Quatro Mestres"),
    ("torres", "o povo das torres"),
    ("ocaso", "a Vigília do Ocaso"),
)

_TITULO = "Os Quatro Mestres Antes do Ocaso"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="mestres-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: A torre do vento",
    place="Torre do Vento, nas colinas do Relento",
    objective=(
        "Faltam poucos dias para o Ocaso, a tarde em que o sol dos quatro mundos se põe na mesma hora. A Torre do Vento, nas colinas do Relento, só abre a escada a quem Celina Ventania aceitar, e ela fala do Ocaso como de uma coisa que já viu de perto. Ganhe a confiança dela, suba a torre e pense bem em quem deve ficar sabendo do que vem aí."
    ),
    beats=(
        "A Torre do Vento é uma torre fina de pedra clara nas colinas do Relento, cercada de cata-ventos que giram mesmo sem vento. Os velhos da vila dizem que faltam poucos dias para o Ocaso, quando o sol dos quatro mundos se põe na mesma hora.",
        "Joana Pavio, uma aprendiz de viagem sem mestre, pede para seguir você pelas torres e anota tudo num caderno de capa preta.",
        "Celina Ventania, a mestra do vento, recebe você no terraço dos cata-ventos e fala do Ocaso como quem já perdeu alguém para ele. Quando a pergunta chega perto de quem foi, ela olha os cata-ventos e não responde.",
        "Na escada da torre, a Sentinela de Torre, uma armadura sem dono que troca de arma a cada andar, barra a subida. Pode ser enfrentada, desligada pela trava de vento nas costas, ou vencida na prova de Celina sem sacar arma.",
        "Com o primeiro dente da chave na mão, o protagonista decide o destino do aviso do Ocaso: espalhar o aviso pelo Relento inteiro, guardar segredo para não causar pânico, ou levar Celina junto para avisar os outros mestres.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=8,
    final_enemy=("sentinela_de_torre", "Sentinela de Torre", 72, 16),
    final_enemy_stats=(("ataque", 7), ("dado", 8), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("torreDoVentoAlcancada", "A Torre do Vento alcançada", "narrativo"),
        ("passadoDaMestra", "O que a mestra do vento esconde descoberto", "narrativo"),
        ("sentinelaSuperada", "Sentinela de Torre superada", "inimigo"),
        ("destinoDoAviso", "Destino do aviso do Ocaso decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "baixo")),
    atores=(
        {
            "id": "celina",
            "perfil": "guarda",
            "nomePublico": "Celina Ventania, a mestra do vento",
            "referencia": "mestra Celina",
            "nomeReal": "Celina, que ensinou o quinto mestre",
            "identidade": "foi mestra de Sabino, o quinto mestre que ajudou a erguer as torres; sabe que o Ocaso tem um nome de gente e que o aluno dela quer parar o tempo",
            "segredo": "guarda no peito um cata-vento de lata que Sabino fez para ela quando era menino, com o nome dele riscado",
            "termos": ["quinto mestre", "aluno dela"],
            "locais": ["terraco dos cata-ventos", "torre do vento", "escada da torre", "vila do relento"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "passadoDaMestra",
            "pistas": [
                {"id": "catavento", "metodo": "investigar", "cd": 16, "peso": 2,
                 "texto": "No peito de Celina, um cata-vento de lata pequeno, feito por mão de criança, com um nome riscado por cima."},
                {"id": "quinto", "metodo": "observar", "cd": 15, "peso": 1,
                 "texto": "No terraço há cinco banquinhos de pedra em roda. Celina nunca deixa ninguém sentar no quinto."},
                {"id": "ocaso", "metodo": "conversar", "cd": 16, "peso": 1,
                 "texto": "Perguntada do Ocaso, Celina diz 'ele' em vez de 'isso', e corrige depressa."},
                {"id": "parede", "metodo": "arredores", "cd": 15, "peso": 1,
                 "texto": "Na parede da torre, cinco nomes gravados no dia em que ela foi erguida; o quinto foi raspado a faca."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I no pé da Torre do Vento, com os cata-ventos girando sem vento, o sol do Relento baixo demais para "
        "a hora e Joana Pavio de caderno aberto ao lado. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = ()

MARCAS_ATO_1 = (
    {"id": "aviso_espalhado", "descricao": "Você espalhou o aviso do Ocaso pelo Relento.", "grupoExclusivo": "aviso",
     "texto": r"\b(espalh\w*|avis\w* (o|a|todo|toda)|anunci\w*)\b",
     "reputacao": {"torres": 1}, "relacoes": {"celina": -1}},
    {"id": "celina_junto", "descricao": "Celina foi junto avisar os outros mestres.", "grupoExclusivo": "aviso",
     "texto": r"\b(lev\w*|traz\w*|cham\w*)\b.{0,40}\b(celina|mestra|ela)\b",
     "reputacao": {"mestres": 1}, "relacoes": {"celina": 2}},
    {"id": "aviso_guardado", "descricao": "Você guardou segredo sobre o Ocaso.", "grupoExclusivo": "aviso",
     "texto": r"\b(segred\w*|cal\w*|guard\w*)\b",
     "reputacao": {"torres": -1}, "relacoes": {"celina": 1, "joana": 1}},
    {"id": "sentinela_desligada", "descricao": "A Sentinela de Torre foi superada sem ser quebrada.", "inimigoSuperado": "sentinela_de_torre",
     "relacoes": {"celina": 1}},
    {"id": "sentinela_quebrada", "descricao": "A Sentinela de Torre foi quebrada.", "inimigoCaido": "sentinela_de_torre"},
    {"id": "celina_revelada", "descricao": "Celina contou que o Ocaso tem nome: Sabino, o aluno dela.", "atorRevelado": "celina",
     "relacoes": {"celina": 1}},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="mestres-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: A torre da brasa",
    place="Torre da Brasa, sobre as chaminés do Cinzário",
    objective=(
        "A porta da Torre da Brasa, no Cinzário, abre com o primeiro dente. Lá em cima, Bento Fuligem serve pão quente e entrega o segundo dente antes de qualquer prova, ainda morno. Mestre nenhum entrega um dente assim. Ache o verdadeiro, e depois veja o que Bento merece."
    ),
    beats=(
        "A Torre da Brasa é um cilindro de tijolo preto que sai do meio das chaminés do Cinzário. A porta tem uma fechadura com o formato do primeiro dente, e abre com um estalo quente.",
        "Lá em cima, Bento Fuligem, o mestre da brasa, recebe você com pão quente e entrega o segundo dente antes de qualquer prova. O dente ainda está morno.",
        "Bento conta dos tempos em que os cinco mestres comiam juntos no alto da torre e muda de assunto toda vez que Joana anota alguma coisa no caderno.",
        "Das chaminés sobe a Serpente de Fuligem, fumaça que lembra a forma de um bicho que morreu queimado, e enrola a torre. Pode ser enfrentada, abafada fechando as chaminés uma a uma, ou levada para o alto pelo vento que Celina ensinou.",
        "O protagonista decide o destino de Bento Fuligem: perdoá-lo se ele forjar um dente verdadeiro, denunciá-lo aos outros mestres, ou deixar Bento manter o acordo que fez.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=9,
    final_enemy=("serpente_de_fuligem", "Serpente de Fuligem", 80, 16),
    final_enemy_stats=(("ataque", 7), ("dado", 8), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "fogo")),
    markers=(
        ("torreDaBrasaAlcancada", "A Torre da Brasa alcançada", "narrativo"),
        ("denteVerdadeiro", "O que o mestre da brasa fez com o dente verdadeiro descoberto", "narrativo"),
        ("serpenteSuperada", "Serpente de Fuligem superada", "inimigo"),
        ("destinoDeBento", "Destino de Bento Fuligem decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "bento",
            "perfil": "contrabandista",
            "nomePublico": "Bento Fuligem, o mestre da brasa",
            "referencia": "mestre Bento",
            "nomeReal": "Bento, que vendeu o dente verdadeiro",
            "identidade": "entregou o dente verdadeiro da Torre da Brasa a Sabino em troca de as chaminés do Cinzário nunca apagarem; o dente que deu ao protagonista é falso, de ferro pintado",
            "segredo": "tem no avental a marca de um molde de dente ainda fresco: sabe forjar outro verdadeiro, se quiser",
            "termos": ["dente falso", "acordo com sabino"],
            "locais": ["torre da brasa", "forja do alto", "chamines", "patio de cinzas"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "denteVerdadeiro",
            "pistas": [
                {"id": "molde", "metodo": "investigar", "cd": 16, "peso": 2,
                 "texto": "No avental de Bento, a marca quente de um molde com o formato exato do segundo dente."},
                {"id": "morno", "metodo": "observar", "cd": 16, "peso": 1,
                 "texto": "O primeiro dente, de Celina, é frio como pedra velha. O segundo está morno, como se tivesse saído da forja ontem."},
                {"id": "chamines", "metodo": "conversar", "cd": 16, "peso": 1,
                 "texto": "Bento diz que as chaminés do Cinzário 'não vão apagar nunca, isso está acertado', e engole o pão sem mastigar."},
                {"id": "forja", "metodo": "arredores", "cd": 15, "peso": 1,
                 "texto": "Na forja do alto, limalha de ferro com tinta cor de bronze: alguém pintou ferro comum para parecer coisa antiga."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II na porta da Torre da Brasa, com as chaminés do Cinzário soltando fumaça em volta e o primeiro "
        "dente estalando quente na fechadura. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "celina_junto"}, "efeitos": (
        {"tipo": "elenco", "id": "celina", "nota": "subiu a Torre da Brasa ao lado do protagonista e olha Bento como quem conhece todas as manhas dele"},
    )},
    {"se": {"marca": "aviso_espalhado"}, "efeitos": (
        {"tipo": "nota", "texto": "O aviso do Ocaso chegou ao Cinzário antes do protagonista: o povo das chaminés está na porta da torre pedindo notícia."},
    )},
    {"se": {"marca": "sentinela_quebrada"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "serpente_de_fuligem", "vida": 4, "ataque": 0,
         "nota": "As torres conversam pelas pedras: a Torre da Brasa soube da sentinela quebrada e soltou a serpente mais cedo."},
    )},
    {"se": {"outraSaga": (_HERDEIROS, "brasa_devolvida")}, "efeitos": (
        {"tipo": "pista", "texto": "Você devolveu a Brasa à Forja-Mãe do Gume: reconhece fogo de verdade e percebe que o segundo dente nunca viu brasa antiga."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "bento_denunciado", "descricao": "Bento foi denunciado aos outros mestres.", "grupoExclusivo": "bento",
     "texto": r"\b(denunci\w*|acus\w*|expo\w*)\b",
     "reputacao": {"mestres": 1, "torres": -1}, "relacoes": {"bento": -2}},
    {"id": "bento_com_acordo", "descricao": "Bento manteve o acordo que fez.", "grupoExclusivo": "bento",
     "texto": r"\b(deix\w*|mant\w*)\b.{0,40}\b(acordo|bento|pacto)\b",
     "reputacao": {"torres": 1, "ocaso": 1}, "relacoes": {"bento": 1}},
    {"id": "bento_perdoado", "descricao": "Bento foi perdoado e forjou um dente verdadeiro.", "grupoExclusivo": "bento",
     "texto": r"\b(perdo\w*|forj\w*|refaz\w*|verdadeir\w*)\b",
     "reputacao": {"mestres": 1}, "relacoes": {"bento": 2}},
    {"id": "serpente_abafada", "descricao": "A Serpente de Fuligem foi superada sem ser desfeita.", "inimigoSuperado": "serpente_de_fuligem"},
    {"id": "serpente_desfeita", "descricao": "A Serpente de Fuligem foi desfeita.", "inimigoCaido": "serpente_de_fuligem"},
    {"id": "bento_revelado", "descricao": "Bento contou que entregou o dente verdadeiro a Sabino.", "atorRevelado": "bento",
     "relacoes": {"bento": 1, "sabino": -1}},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="mestres-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: A torre do relâmpago",
    place="Torre do Relâmpago, no alto das engrenagens do Metrônomo",
    objective=(
        "Na Torre do Relâmpago, no alto do Metrônomo, as calhandras de corda mergulham em quem chega atrasado. Severo Catraca ficou quase cego e não dá corda em mais nada, mas elas continuam cantando a hora. Chegue ao alto na hora certa e procure a mão que gira a chave. Na descida, Joana Pavio vai querer saber se ainda segue com você."
    ),
    beats=(
        "A Torre do Relâmpago é uma agulha de ferro no alto das engrenagens do Metrônomo, coberta de para-raios. A cada hora cheia, um raio cai na ponta e a torre inteira toca como um sino.",
        "Severo Catraca, o mestre do relâmpago, quase cego, reconhece você pelo barulho dos passos. Diz que só entrega o terceiro dente a quem chegar ao alto na hora certa.",
        "Joana Pavio sobe na frente e conhece os atalhos da torre sem nunca ter vindo. As calhandras passam por ela sem atacar, e ela finge não reparar.",
        "Na sala das cordas, a maior das Calhandras de Corda, um pássaro de latão do tamanho de um homem, canta a hora e mergulha em quem está atrasado. Pode ser enfrentada, desligada parando a chave de corda, ou enganada adiantando o relógio da torre.",
        "O protagonista decide o destino de Joana Pavio: mantê-la no grupo mesmo assim, mandá-la embora de volta ao pai, ou deixá-la presa na torre com Severo.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=9,
    final_enemy=("calhandra_de_corda", "Calhandra de Corda", 86, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 8), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "perfurante"),
                       ("resistencias", ("eletrico",))),
    markers=(
        ("torreDoRelampagoAlcancada", "A Torre do Relâmpago alcançada", "narrativo"),
        ("cordaDescoberta", "Quem dá corda nas calhandras descoberto", "narrativo"),
        ("calhandraSuperada", "Calhandra de Corda superada", "inimigo"),
        ("destinoDeJoana", "Destino de Joana Pavio decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "joana",
            "perfil": "contrabandista",
            "nomePublico": "Joana Pavio, a aprendiz de caderno preto",
            "referencia": "aprendiz Joana",
            "nomeReal": "Joana, filha de Sabino Ocaso",
            "identidade": "é filha de Sabino Ocaso; o pai a mandou seguir o protagonista para contar os dentes, e é ela quem dá corda nas calhandras desde que Severo ficou cego",
            "segredo": "tem no pescoço uma chave de corda de latão igual à das calhandras, e o caderno preto conta os dentes um a um",
            "termos": ["filha de sabino", "corda nas calhandras"],
            "locais": ["sala das cordas", "torre do relampago", "oficina de severo", "telhado dos para-raios"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "cordaDescoberta",
            "pistas": [
                {"id": "chave", "metodo": "investigar", "cd": 16, "peso": 2,
                 "texto": "No pescoço de Joana, por baixo da gola, uma chave de corda de latão do mesmo feitio das calhandras."},
                {"id": "caderno", "metodo": "observar", "cd": 16, "peso": 1,
                 "texto": "No caderno preto de Joana, uma página só com quatro quadradinhos; dois estão pintados."},
                {"id": "pai", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "Joana fala de 'meu pai' e de 'o quinto mestre' na mesma frase, e para de falar de repente."},
                {"id": "calhandras", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "As calhandras mergulham em todos que passam atrasados na escada, menos em Joana, que sempre passa atrasada."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III na base da Torre do Relâmpago, com as engrenagens do Metrônomo girando em volta, um raio caindo "
        "na ponta da agulha e Severo Catraca de ouvido atento na porta. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "bento_perdoado"}, "efeitos": (
        {"tipo": "elenco", "id": "bento", "nota": "veio do Cinzário com o dente verdadeiro recém-forjado, ainda quente, e quer ver Severo de novo"},
    )},
    {"se": {"marca": "bento_denunciado"}, "efeitos": (
        {"tipo": "nota", "texto": "Severo já sabe do dente falso: recebe o protagonista dizendo que, se um mestre mente, os outros também podem mentir."},
    )},
    {"se": {"marca": "bento_com_acordo"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "calhandra_de_corda", "vida": 4, "ataque": 1,
         "nota": "Com o acordo de Bento mantido, Sabino sabe que o protagonista sobe com um dente falso e mandou dar mais corda na calhandra."},
    )},
    {"se": {"marca": "celina_revelada"}, "efeitos": (
        {"tipo": "pista", "texto": "Celina contou que Sabino tem uma filha da idade de Joana, que nunca saiu do lado dele."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "joana_presa", "descricao": "Joana ficou presa na torre com Severo.", "grupoExclusivo": "joana",
     "texto": r"\b(pres\w*|prend\w*|tranc\w*)\b",
     "reputacao": {"mestres": 1, "ocaso": -1}, "relacoes": {"joana": -2, "severo": 1}},
    {"id": "joana_mandada_embora", "descricao": "Joana foi mandada embora, de volta ao pai.", "grupoExclusivo": "joana",
     "texto": r"\b(mand\w*|embora|vai embora|expuls\w*)\b",
     "reputacao": {"ocaso": -1}, "relacoes": {"joana": -1}},
    {"id": "joana_mantida", "descricao": "Joana continuou no grupo, mesmo sendo filha de Sabino.", "grupoExclusivo": "joana",
     "texto": r"\b(mant\w*|fic\w*|continu\w*|junt\w*)\b",
     "reputacao": {"ocaso": 1}, "relacoes": {"joana": 3, "sabino": 1}},
    {"id": "calhandra_parada", "descricao": "A Calhandra de Corda foi superada sem ser destruída.", "inimigoSuperado": "calhandra_de_corda",
     "relacoes": {"severo": 1}},
    {"id": "calhandra_destruida", "descricao": "A Calhandra de Corda foi destruída.", "inimigoCaido": "calhandra_de_corda",
     "relacoes": {"severo": -1}},
    {"id": "joana_revelada", "descricao": "Joana contou que é filha de Sabino e dá corda nas calhandras.", "atorRevelado": "joana"},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="mestres-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: A torre da pedra",
    place="Torre da Pedra, nas dunas de vidro do Areal das Horas",
    objective=(
        "No meio das dunas de vidro do Areal das Horas, a Torre da Pedra guarda o quarto dente, e Dulce Vidrada não pretende entregá-lo: para ela, três já são perigo demais para uma pessoa só. Entenda o que os quatro dentes abrem juntos. Com eles à vista, falta saber se viram um molho só ou voltam para as torres."
    ),
    beats=(
        "A Torre da Pedra é um bloco de arenito no meio das dunas de vidro do Areal das Horas. Em volta, a areia escorre para cima, como numa ampulheta virada.",
        "Dulce Vidrada, a mestra da pedra, espera na porta com uma maça apoiada no ombro. Diz que três dentes já são perigo demais para uma pessoa só.",
        "No jardim de pedra, Dulce mostra estátuas de gente que tentou subir sem ser chamada. Ela trata a chave como uma arma e mede você como quem mede um ladrão.",
        "Da duna de vidro se levanta o Colosso de Areia Vidrada, um gigante de areia derretida que guarda a escada. Pode ser enfrentado, desfeito com um som alto que racha o vidro, ou acalmado pela palavra de Dulce.",
        "Com os quatro dentes à vista, o protagonista decide o destino do molho das quatro torres: juntar os dentes num molho e levar, deixar o molho com Dulce, ou espalhar os dentes de novo pelas quatro torres.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=10,
    final_enemy=("colosso_areia_vidrada", "Colosso de Areia Vidrada", 92, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "contundente"),
                       ("resistencias", ("perfurante",))),
    markers=(
        ("torreDaPedraAlcancada", "A Torre da Pedra alcançada", "narrativo"),
        ("portaDescoberta", "O que os quatro dentes abrem descoberto", "narrativo"),
        ("colossoSuperado", "Colosso de Areia Vidrada superado", "inimigo"),
        ("destinoDoMolho", "Destino do molho das quatro torres decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "nenhuma")),
    atores=(
        {
            "id": "dulce",
            "perfil": "guarda",
            "nomePublico": "Dulce Vidrada, a mestra da pedra",
            "referencia": "mestra Dulce",
            "nomeReal": "Dulce, que sabe para que servem os dentes",
            "identidade": "sabe que os quatro dentes, juntos, abrem a Porta do Ocaso, no fundo do Areal; e que Sabino não pode vencer as torres, por isso precisa que alguém junte os dentes por ele",
            "segredo": "tem desenhado na palma, a carvão, o contorno de uma fechadura de quatro dentes e um sol do outro lado",
            "termos": ["porta do ocaso", "quatro dentes abrem"],
            "locais": ["jardim de pedra", "torre da pedra", "duna de vidro", "sala da ampulheta"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "portaDescoberta",
            "pistas": [
                {"id": "palma", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "Na palma de Dulce, a carvão, o desenho de uma fechadura de quatro dentes com um sol do outro lado."},
                {"id": "estatuas", "metodo": "observar", "cd": 16, "peso": 1,
                 "texto": "Todas as estátuas do jardim olham para o mesmo ponto do horizonte, o fundo do Areal, onde o sol se põe."},
                {"id": "arma", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "Dulce diz que a chave 'não protege nada, ela abre', e pergunta quem pediu a você para juntar os dentes."},
                {"id": "ampulheta", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "Na sala da ampulheta, a areia cai para cima e para no meio: uma marca na parede diz 'a porta fica onde o sol deita'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV nas dunas de vidro do Areal das Horas, com a areia escorrendo para cima em volta da Torre da Pedra "
        "e Dulce Vidrada de maça no ombro na porta. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "joana_mantida"}, "efeitos": (
        {"tipo": "elenco", "id": "joana", "nota": "segue o protagonista de caderno fechado, dizendo que não vai mais contar nada ao pai"},
    )},
    {"se": {"marca": "joana_mandada_embora"}, "efeitos": (
        {"tipo": "nota", "texto": "Joana voltou ao pai com três quadradinhos pintados no caderno: Sabino sabe que só falta um dente."},
    )},
    {"se": {"marca": "calhandra_destruida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "colosso_areia_vidrada", "vida": 4, "ataque": 0,
         "nota": "As torres conversam pelas pedras: a Torre da Pedra soube da calhandra destruída e endureceu o vidro do colosso."},
    )},
    {"se": {"outraSaga": (_AREAL, "ampulheta_quebrada")}, "efeitos": (
        {"tipo": "pista", "texto": "Você quebrou a Grande Ampulheta: sabe que a areia que sobe aponta para onde o sol vai se pôr."},
    )},
    {"se": {"outraSaga": (_AREAL, "ampulheta_virada")}, "efeitos": (
        {"tipo": "nota", "texto": "O Areal recomeçado lembra de quem virou a Grande Ampulheta: Dulce recebe o protagonista sem a maça no ombro."},
    )},
)

MARCAS_ATO_4 = (
    {"id": "dentes_espalhados", "descricao": "Os dentes foram espalhados de novo pelas quatro torres.", "grupoExclusivo": "molho",
     "texto": r"\b(espalh\w*|devolv\w*|separ\w*)\b",
     "reputacao": {"torres": 1, "ocaso": -1}, "relacoes": {"dulce": 1}},
    {"id": "molho_com_dulce", "descricao": "O molho das quatro torres ficou com Dulce.", "grupoExclusivo": "molho",
     "texto": r"\b(deix\w*|entreg\w*|fic\w*)\b.{0,40}\b(dulce|mestra|ela)\b",
     "reputacao": {"mestres": 1}, "relacoes": {"dulce": 2}},
    {"id": "molho_juntado", "descricao": "Você juntou os quatro dentes num molho e levou.", "grupoExclusivo": "molho",
     "texto": r"\b(junt\w*|lev\w*|molho)\b",
     "reputacao": {"ocaso": 1}, "relacoes": {"dulce": -1}},
    {"id": "colosso_acalmado", "descricao": "O Colosso de Areia Vidrada foi superado sem ser desfeito.", "inimigoSuperado": "colosso_areia_vidrada",
     "relacoes": {"dulce": 1}},
    {"id": "colosso_desfeito", "descricao": "O Colosso de Areia Vidrada foi desfeito.", "inimigoCaido": "colosso_areia_vidrada"},
    {"id": "dulce_revelada", "descricao": "Dulce contou que os quatro dentes abrem a Porta do Ocaso.", "atorRevelado": "dulce",
     "relacoes": {"dulce": 1}},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="mestres-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: A vigília do ocaso",
    place="Mirante da Vigília, no fundo do Areal das Horas",
    objective=(
        "Do Mirante da Vigília se vê a Porta do Ocaso, uma porta de bronze sozinha no meio da areia, e uma sombra do tamanho de um vale andando à frente do sol. A sineira toca a cada minuto que a luz desce. Confirme se o Ocaso vem mesmo e escolha quem desce com você até a porta."
    ),
    beats=(
        "O Mirante da Vigília é um terraço de pedra no fundo do Areal das Horas. Lá embaixo, entre duas dunas, fica a Porta do Ocaso: uma porta de bronze sozinha no meio da areia, sem parede em volta. O sol já está baixo nos quatro mundos.",
        "Um recado de Sabino Ocaso espera no mirante, preso com uma pedra: ele propõe que você lhe entregue os dentes e fique ao lado dele quando o tempo parar, para ninguém morrer no escuro.",
        "A sineira da Vigília toca o sino do mirante a cada minuto que o sol desce. Diz que já viu um Ocaso, coisa impossível para alguém da idade dela, e não explica como.",
        "Da porta sobe a Penumbra Andante, uma sombra do tamanho de um vale que anda adiante do sol e apaga o que toca. Pode ser enfrentada, afastada com luz forte, ou contornada pelas escadas do mirante enquanto a sineira toca.",
        "O protagonista decide o destino da Vigília: chamar os quatro mestres para a porta, descer sozinho até Sabino, ou aceitar a proposta de Sabino e parar o tempo com ele.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=10,
    final_enemy=("penumbra_andante", "Penumbra Andante", 98, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "necrotico"),
                       ("resistencias", ("radiante", "necrotico"))),
    markers=(
        ("miranteAlcancado", "O Mirante da Vigília alcançado", "narrativo"),
        ("ocasoConfirmado", "A verdade sobre o Ocaso descoberta", "narrativo"),
        ("penumbraSuperada", "Penumbra Andante superada", "inimigo"),
        ("destinoDaVigilia", "Destino da Vigília do Ocaso decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "sineira",
            "perfil": "civil",
            "nomePublico": "a sineira da Vigília",
            "referencia": "sineira da Vigília",
            "nomeReal": "Romana Sineira, que viu o último Ocaso",
            "identidade": "viveu o último Ocaso, há mil anos, e ficou presa no tempo do mirante desde então; sabe que o Ocaso é verdade e que só os quatro mestres juntos na porta podem empurrar o sol",
            "segredo": "o sino dela tem gravada a data do último Ocaso, de mil anos atrás, e o nome dela embaixo, como sineira daquele dia",
            "termos": ["ocaso e verdade", "quatro mestres juntos"],
            "locais": ["mirante da vigilia", "torre do sino", "escadas do mirante", "porta do ocaso"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "ocasoConfirmado",
            "pistas": [
                {"id": "sino", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "Na boca do sino, uma data de mil anos atrás e embaixo, gravado, 'Romana, sineira deste dia'."},
                {"id": "sombra", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "A sombra da sineira não acompanha o sol: fica parada no chão do mirante, sempre comprida, como no fim de uma tarde."},
                {"id": "mestres", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "A sineira diz que da outra vez 'faltou gente na porta', e pergunta quantos mestres você trouxe."},
                {"id": "porta", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "Na porta de bronze lá embaixo, quatro fechaduras e cinco marcas de mão; a quinta está riscada por dentro."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V no Mirante da Vigília, com o sol baixo nos quatro mundos, a Porta do Ocaso sozinha na areia lá "
        "embaixo e o sino da Vigília tocando. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "molho_juntado"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "penumbra_andante", "vida": 4, "ataque": 1,
         "nota": "Com os quatro dentes juntos num molho, a porta sente a chave chegando e a sombra cresce para recebê-la."},
    )},
    {"se": {"marca": "molho_com_dulce"}, "efeitos": (
        {"tipo": "elenco", "id": "dulce", "nota": "trouxe o molho até o mirante e não o solta de jeito nenhum"},
    )},
    {"se": {"marca": "dentes_espalhados"}, "efeitos": (
        {"tipo": "nota", "texto": "Com os dentes de volta às torres, Sabino não tem chave nenhuma: cada mestre vai ter de trazer o seu até a porta."},
    )},
    {"se": {"relacao": ("joana", ">=", 3)}, "efeitos": (
        {"tipo": "pista", "texto": "Joana contou o que o pai não diz: ele não quer mandar em nada, só não quer que ninguém fique no escuro."},
    )},
)

MARCAS_ATO_5 = (
    {"id": "vigilia_com_sabino", "descricao": "Você aceitou a proposta de Sabino.", "grupoExclusivo": "vigilia",
     "texto": r"\b(aceit\w*|proposta|parar o tempo)\b",
     "reputacao": {"ocaso": 2, "mestres": -2}, "relacoes": {"sabino": 2}},
    {"id": "vigilia_sozinho", "descricao": "Você desceu sozinho até Sabino.", "grupoExclusivo": "vigilia",
     "texto": r"\b(sozinh\w*|desc\w* (eu )?so)\b",
     "reputacao": {"ocaso": 1}, "relacoes": {"sabino": 1}},
    {"id": "vigilia_dos_mestres", "descricao": "Os quatro mestres foram chamados para a porta.", "grupoExclusivo": "vigilia",
     "texto": r"\b(cham\w*|convoc\w*|reun\w*)\b",
     "reputacao": {"mestres": 2}, "relacoes": {"celina": 1, "dulce": 1}},
    {"id": "penumbra_afastada", "descricao": "A Penumbra Andante foi superada sem ser desfeita.", "inimigoSuperado": "penumbra_andante"},
    {"id": "penumbra_desfeita", "descricao": "A Penumbra Andante foi desfeita.", "inimigoCaido": "penumbra_andante"},
    {"id": "sineira_contou", "descricao": "A sineira contou que viu o último Ocaso e que ele é verdade.", "atorRevelado": "sineira"},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="mestres-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: Antes do Ocaso",
    place="Porta do Ocaso, no fundo do Areal das Horas",
    objective=(
        "Na Porta do Ocaso, Sabino, o quinto mestre, espera a última luz com a espada na mão para parar o tempo. Antes que o sol se deite, vença Sabino ou faça ele baixar a espada. Depois disso, a porta abre ou fecha pela sua mão."
    ),
    beats=(
        "A Porta do Ocaso é uma porta de bronze sozinha no meio da areia. Do outro lado dela não se vê o Areal, mas um céu vermelho onde o sol dos quatro mundos está deitando. Falta pouco.",
        "Sabino Ocaso, o quinto mestre, espera de espada longa na mão. Conta a conta que fez: os quatro mestres estão velhos e não aguentam empurrar o sol; parar o tempo um instante antes é o único jeito de ninguém ficar no escuro.",
        "Os mestres que vieram até a porta esperam o que você vai fazer. Se Joana estiver ali, ela olha o pai como quem também tem uma conta para mostrar.",
        "Sabino ergue a espada e o tempo em volta da porta começa a parar. Pode ser enfrentado, convencido de que os mestres e o herói juntos bastam, ou atrasado até a última luz enquanto se conversa.",
        "O protagonista decide o destino do Ocaso: abrir a porta e empurrar o sol com os mestres, parar o tempo com Sabino, ou trancar a porta para sempre e deixar o Ocaso vir.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=11,
    final_enemy=("sabino_ocaso", "Sabino Ocaso", 106, 18),
    final_enemy_stats=(("ataque", 9), ("dado", 8), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("portaAlcancada", "A Porta do Ocaso alcançada", "narrativo"),
        ("contaDeSabino", "A conta de Sabino sobre o Ocaso ouvida", "narrativo"),
        ("sabinoSuperado", "Sabino Ocaso superado", "inimigo"),
        ("destinoDoOcaso", "Destino do Ocaso decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "nenhuma")),
    abertura=(
        "Abra o Ato VI diante da Porta do Ocaso, com o céu vermelho do outro lado, o sol dos quatro mundos quase deitado "
        "e Sabino de espada na mão. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "Sabino chega mais forte: "

ENTRADA_ATO_6 = (
    {"se": {"marca": "vigilia_sozinho"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "sabino_ocaso", "vida": 6, "ataque": 1,
         "nota": _ESCALA + "o protagonista desceu sozinho, e ninguém segura o tempo do outro lado enquanto ele luta."},)},
    {"se": {"marca": "penumbra_desfeita"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "sabino_ocaso", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "a sombra desfeita voltou para ele, e agora anda colada aos pés dele."},)},
    {"se": {"marca": "joana_presa"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "sabino_ocaso", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "a filha ficou presa na Torre do Relâmpago, e ele não tem mais nada a perder."},)},
    # Quem manteve Joana por perto e chamou os mestres pode acabar a luta na palavra.
    {"se": {"todas": ({"marca": "joana_mantida"}, {"marca": "vigilia_dos_mestres"})}, "efeitos": (
        {"tipo": "nota", "texto": "Com Joana ao lado e os mestres na porta, Sabino pode largar a espada sem luta (Persuasão)."},
        {"tipo": "elenco", "id": "joana", "nota": "abre o caderno preto e mostra ao pai a conta dela: cinco mestres e mais um bastam"},
    )},
    {"se": {"marca": "vigilia_dos_mestres"}, "efeitos": (
        {"tipo": "elenco", "id": "celina", "nota": "chegou à porta com os outros mestres, de bordão na mão, e chama Sabino pelo nome de menino"},
    )},
    {"se": {"marca": "bento_perdoado"}, "efeitos": (
        {"tipo": "elenco", "id": "bento", "nota": "segura o dente verdadeiro que forjou e diz a Sabino que o acordo acabou"},
    )},
)

MARCAS_ATO_6 = (
    {"id": "ocaso_parado", "descricao": "O tempo parou com Sabino, um instante antes do Ocaso.", "grupoExclusivo": "ocaso",
     "texto": r"\b(par\w* o tempo|congel\w*|com sabino)\b",
     "reputacao": {"ocaso": 2, "mestres": -2}, "relacoes": {"sabino": 3, "celina": -2}},
    {"id": "ocaso_trancado", "descricao": "A porta foi trancada para sempre, e o Ocaso veio.", "grupoExclusivo": "ocaso",
     "texto": r"\b(tranc\w*|sel\w*|lacr\w*)\b",
     "reputacao": {"torres": 1, "ocaso": -1}, "relacoes": {"dulce": 1, "sabino": -1}},
    {"id": "sol_empurrado", "descricao": "A porta foi aberta, e o sol foi empurrado de volta com os mestres.", "grupoExclusivo": "ocaso",
     "texto": r"\b(empurr\w*|abr\w*)\b",
     "reputacao": {"mestres": 2, "torres": 1}, "relacoes": {"celina": 2, "sabino": -1}},
    {"id": "sabino_poupado", "descricao": "Sabino foi superado sem cair.", "inimigoSuperado": "sabino_ocaso",
     "relacoes": {"joana": 1}},
    {"id": "sabino_caido", "descricao": "Sabino caiu diante da Porta do Ocaso.", "inimigoCaido": "sabino_ocaso",
     "relacoes": {"joana": -3, "celina": -1}},
)

MESTRES = Saga(
    id=SAGA_ID,
    arco_origem=("A36", "J01"),
    titulo=_TITULO,
    genero="Jornada de aprendizado e corrida contra o prazo",
    premissa=(
        "Faltam poucos dias para o Ocaso, quando o sol dos quatro mundos se põe na mesma hora. Quatro mestres guardam "
        "quatro torres no Relento, no Cinzário, no Metrônomo e no Areal das Horas, e cada torre vencida dá o dente que "
        "abre a próxima. Você vai decidir o que fazer com a chave quando descobrir o que ela abre."
    ),
    lore=LORE,
    atos=(
        Ato(1, "A torre do vento", "Apresentar o prazo, a mestra do vento e a aprendiz.",
            "A Torre do Vento só abre a quem a mestra aceitar, e o Ocaso está perto.",
            "O Ocaso tem um nome de gente: Sabino, o quinto mestre.",
            "Os cata-ventos do Relento param por um instante, todos virados para o fundo do Areal.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1, elenco=("joana",)),
        Ato(2, "A torre da brasa", "Pôr um mestre em dúvida.",
            "O mestre da brasa entrega o segundo dente rápido demais.",
            "Um dos mestres fez um acordo com Sabino, e um dos dentes era falso.",
            "As chaminés do Cinzário soltam fumaça para o lado errado, todas na direção do Areal.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2, elenco=("joana",)),
        Ato(3, "A torre do relâmpago", "Revelar quem anda ao lado do protagonista.",
            "Alguém dá corda nas calhandras da Torre do Relâmpago desde que o mestre ficou cego.",
            "A aprendiz que acompanha você é filha de Sabino.",
            "O raio da hora cheia falha pela primeira vez em quarenta anos no Metrônomo.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3, elenco=("joana",)),
        Ato(4, "A torre da pedra", "Virar a busca do avesso.",
            "A mestra da pedra se recusa a entregar o quarto dente.",
            "Os quatro dentes abrem a Porta do Ocaso, e Sabino precisa que alguém os junte por ele.",
            "A areia do Areal das Horas para de subir e fica suspensa no ar.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4),
        Ato(5, "A vigília do ocaso", "Mostrar que o prazo é verdade.",
            "Do mirante se vê a Porta do Ocaso, e uma sombra anda adiante do sol.",
            "O Ocaso é verdade, e só os quatro mestres juntos na porta podem empurrar o sol.",
            "Nos quatro mundos, as sombras ficam compridas e param de mexer.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5),
        Ato(6, "Antes do Ocaso", "Clímax e decisão moral.",
            "Na Porta do Ocaso, o quinto mestre espera a última luz.",
            "Sabino não queria mandar em nada: só não queria que ninguém ficasse no escuro.",
            "Os quatro mundos sentem o destino do Ocaso ao mesmo tempo, na mesma hora.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="B",
    rank="A",
)
