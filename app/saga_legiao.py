"""Saga 15 — A Legião que Ninguém Conta (Plano de melhoria de 15/12, item 1c). Rank S, níveis 17 a 20.

Saga nova, sem peça planejada no mapeamento: sai de duas obras que rendem arco (Fase 5 do mapeamento; os nomes
delas ficam só em docs/referencias/mapeamento.json, em obras_par). Da primeira: uma república anuncia uma guerra sem
mortos contra máquinas autônomas, mas as máquinas dela são pilotadas por gente que a república tirou da conta dos
cidadãos; a oficial que fala com eles por rádio nunca os viu; o piloto principal ouve os mortos dentro das máquinas
inimigas, e um deles é o irmão. Da segunda: a infiltração solitária numa fábrica onde se constrói um gigante que anda
e atira, com um engenheiro preso lá dentro, e a descoberta de que quem encomendou o gigante é o próprio lado do herói.
Teste do disfarce: não há república de cor, nem robôs-aranha de nome em inglês, nem caixa de papelão, nem codec, nem
cobra, nem ogiva. Aqui a guerra é no Metrônomo, os excluídos são os Sem-Hora, e o gigante dispara a hora parada.

Fio com outras sagas: o que o personagem fez com o Mecanismo-Mãe em A Colmeia de Bronze muda o Ato 4.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "legiao-que-ninguem-conta"
_COLMEIA = "colmeia-de-bronze"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- A República do Compasso, no Metrônomo, está há nove anos em guerra contra a Legião de Bronze, máquinas de guerra que saíram sozinhas de uma fundição antiga e não param de se consertar. A República anuncia todo dia que a guerra não mata ninguém: as Aranhas de Guerra dela seriam pilotadas por cérebros de corda.
- A verdade: as Aranhas são pilotadas pelos Sem-Hora, gente do Setor Oitenta cujas famílias vieram de fora do Metrônomo. A República tirou deles a hora de cidadão, e quem não tem hora não conta: quando morre, não entra no registro. Os Sem-Hora morrem às dezenas, e a capital nunca soube.
- A Legião de Bronze guarda a mente dos pilotos mortos dentro das máquinas. O Pastor de Bronze, a máquina que comanda a Legião, tem a mente de Teo Ceifa, o primeiro piloto Sem-Hora a morrer, irmão mais velho do Capitão Nico Ceifa. Nico ouve as vozes dos mortos nas máquinas inimigas.
- A Legião não quer a capital: quer que os mortos dela sejam contados e enterrados. A guerra continua porque a República nunca admitiu que eles morreram.
- A Tenente Vera Liga fala com os pilotos pelo tubo de voz e nunca os viu. Descobriu os registros falsos e guarda uma lista escondida com os nomes dos mortos.
- O Coronel Brás Compasso mandou construir na Fundição Primeira o Andarilho de Ferro, um gigante que anda e dispara a hora parada: o que ela acerta para no tempo para sempre. O alvo não é a Legião: é o Setor Oitenta. Sem os Sem-Hora, diz ele, acaba a guerra e acaba o problema. Ele põe a culpa da fábrica na Legião.
- Nenhum final é limpo: julgar o Coronel em público abre a ferida da República inteira; devolver a hora aos Sem-Hora e abrir os registros acaba a guerra, mas a capital descobre nove anos de mortos e se volta contra quem sabia; deixar a República cair entrega o Metrônomo a uma Legião que só sabe lembrar.
"""

ELENCO = (
    ("nico", {"nome": "Capitão Nico Ceifa", "papel": "piloto Sem-Hora que ouve os mortos", "grupo": "semhora"}),
    ("vera", {"nome": "Tenente Vera Liga", "papel": "oficial do tubo de voz", "grupo": "republica"}),
    ("bras", {"nome": "Coronel Brás Compasso", "papel": "comandante da guerra", "grupo": "republica"}),
    ("teo", {"nome": "Teo Ceifa", "papel": "o primeiro Sem-Hora morto, irmão de Nico", "grupo": "legiao"}),
)

GRUPOS = (
    ("semhora", "os Sem-Hora do Setor Oitenta"),
    ("republica", "a República do Compasso"),
    ("legiao", "a Legião de Bronze"),
)

_TITULO = "A Legião que Ninguém Conta"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="legiao-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: Os que não contam",
    place="Linha do Setor Oitenta, no front do Metrônomo",
    objective=(
        "Na Linha do Setor Oitenta, os cartazes juram que a guerra não mata ninguém, mas quem desce das Aranhas é gente. Uma Aranha da Legião rompe a trincheira. Fique perto do Capitão Nico Ceifa quando ele falar com ela."
    ),
    beats=(
        "A Linha do Setor Oitenta é uma trincheira de engrenagens paradas na borda do Metrônomo. As Aranhas de Guerra da República, máquinas de oito pernas, esperam em fila. Os cartazes da capital dizem: 'A guerra que não mata ninguém'.",
        "Os pilotos que descem das Aranhas não são cérebros de corda: são gente, de uniforme sem número, do Setor Oitenta. Chamam a si mesmos de Sem-Hora.",
        "O Capitão Nico Ceifa, que comanda a linha, encosta a cabeça nas máquinas inimigas abatidas e responde baixinho, como quem conversa. Depois enfia a mão no bolso do peito e só a tira quando alguém chama.",
        "Uma Aranha da Legião, de bronze velho e pernas de foice, rompe a trincheira. Pode ser enfrentada, travada nas pernas com cabo de aço, ou deixada passar quando Nico a chama pelo nome de alguém.",
        "Depois da luta, o protagonista acha uma lata com plaquetas de pilotos mortos que nenhum registro conta. Decide o destino dos nomes da linha: registrar os nomes dos mortos um por um, obedecer a ordem de não contar ninguém, ou levar as plaquetas para a capital ver.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=17,
    final_enemy=("aranha_da_legiao", "Aranha da Legião", 150, 20),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "cortante"),
                       ("resistencias", ("perfurante",))),
    markers=(
        ("linhaAlcancada", "A Linha do Setor Oitenta alcançada", "narrativo"),
        ("vozesDoCapitao", "O que o capitão ouve nas máquinas descoberto", "narrativo"),
        ("aranhaSuperada", "Aranha da Legião superada", "inimigo"),
        ("destinoDosNomes", "Destino dos nomes da linha decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "nico",
            "perfil": "guarda",
            "nomePublico": "Capitão Nico Ceifa, que comanda a linha",
            "referencia": "Capitão Nico",
            "nomeReal": "Nico, que ouve os mortos na Legião",
            "identidade": "ouve as vozes dos pilotos Sem-Hora mortos dentro das máquinas da Legião, e uma delas, a mais forte, é a do irmão mais velho dele, Teo, o primeiro a morrer",
            "segredo": "carrega no bolso a plaqueta de piloto do irmão, arrancada de uma Aranha da Legião, com o nome Teo Ceifa",
            "termos": ["vozes dos mortos", "irmao na legiao"],
            "locais": ["trincheira de engrenagens", "linha do setor oitenta", "abrigo dos pilotos", "fila das aranhas"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "vozesDoCapitao",
            "pistas": [
                {"id": "plaqueta", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "No bolso de Nico, uma plaqueta de piloto Sem-Hora arrancada de uma máquina inimiga, com o nome 'Teo Ceifa'."},
                {"id": "conversa", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "Nico encosta a testa no bronze das máquinas abatidas e espera, como quem escuta uma resposta, antes de seguir."},
                {"id": "nomes", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "Nico diz que 'elas falam com a voz de quem morreu aqui', e pergunta se você também ouve."},
                {"id": "pernas", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Nas pernas da Aranha da Legião, riscos feitos a ponta de faca, como os que os Sem-Hora fazem nas próprias Aranhas: nomes."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I na trincheira de engrenagens da Linha do Setor Oitenta, com as Aranhas de Guerra em fila, o cartaz "
        "da guerra que não mata ninguém e o barulho de bronze da Legião chegando. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = ()

MARCAS_ATO_1 = (
    {"id": "nomes_registrados", "descricao": "Você registrou os nomes dos mortos um por um.", "grupoExclusivo": "nomes",
     "texto": r"\b(registr\w*|anot\w*|um por um)\b",
     "reputacao": {"semhora": 2}, "relacoes": {"nico": 2}},
    {"id": "plaquetas_para_a_capital", "descricao": "Você levou as plaquetas para a capital.", "grupoExclusivo": "nomes",
     "texto": r"\b(lev\w*|mostr\w*)\b.{0,40}\b(capital|plaquetas)\b",
     "reputacao": {"semhora": 1, "republica": -1}, "relacoes": {"nico": 1, "bras": -1}},
    {"id": "ordem_obedecida", "descricao": "Você obedeceu a ordem de não contar ninguém.", "grupoExclusivo": "nomes",
     "texto": r"\b(obedec\w*|ordem|n[aã]o cont\w*)\b",
     "reputacao": {"republica": 1, "semhora": -2}, "relacoes": {"nico": -2, "bras": 1}},
    {"id": "aranha_travada", "descricao": "A Aranha da Legião foi superada sem ser destruída.", "inimigoSuperado": "aranha_da_legiao",
     "relacoes": {"nico": 1}},
    {"id": "aranha_destruida", "descricao": "A Aranha da Legião foi destruída.", "inimigoCaido": "aranha_da_legiao"},
    {"id": "nico_revelado", "descricao": "Nico contou que ouve os mortos na Legião, e que um deles é o irmão.", "atorRevelado": "nico",
     "relacoes": {"nico": 1}},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="legiao-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: A voz no tubo",
    place="Posto do Tubo de Voz, na capital do Metrônomo",
    objective=(
        "No Posto do Tubo de Voz, a Tenente Vera Liga chama cada piloto pelo nome e guarda uma pasta trancada debaixo da mesa. Um Caçador de Bronze sobe pelos tubos até ela. Feche as válvulas, ou escute a voz que ele repete."
    ),
    beats=(
        "O Posto do Tubo de Voz é uma sala redonda na capital do Metrônomo, cheia de tubos de latão que descem até o front. Por eles, a Tenente Vera Liga dá ordens a pilotos que nunca viu.",
        "Na capital, ninguém fala da guerra: as ruas têm música, relógios novos e cartazes da guerra que não mata ninguém.",
        "Vera Liga responde a cada piloto pelo nome, coisa que nenhum outro oficial faz, e guarda uma pasta trancada debaixo da mesa. Quando alguém se aproxima, ela empurra a pasta com o pé para mais fundo.",
        "Um Caçador de Bronze, máquina leve da Legião feita para entrar onde as Aranhas não cabem, sobe pelos tubos até o posto. Pode ser enfrentado, preso nos tubos fechando as válvulas, ou ouvido, porque ele repete uma voz de piloto morto.",
        "O protagonista decide o destino da lista da tenente: publicar a lista na capital, guardar a lista escondida até a hora certa, ou entregar a lista ao Coronel.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=18,
    final_enemy=("cacador_de_bronze", "Caçador de Bronze", 156, 20),
    final_enemy_stats=(("ataque", 11), ("dado", 8), ("qtdDados", 3), ("danoMod", 6), ("tipoDano", "perfurante"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("postoAlcancado", "O Posto do Tubo de Voz alcançado", "narrativo"),
        ("listaDaTenente", "O que a tenente esconde descoberto", "narrativo"),
        ("cacadorSuperado", "Caçador de Bronze superado", "inimigo"),
        ("destinoDaLista", "Destino da lista da tenente decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "baixo")),
    atores=(
        {
            "id": "vera",
            "perfil": "guarda",
            "nomePublico": "Tenente Vera Liga, do tubo de voz",
            "referencia": "Tenente Vera",
            "nomeReal": "Vera, que guarda a lista dos mortos",
            "identidade": "descobriu que a República apaga os pilotos mortos do registro e guarda escondida uma lista com o nome de cada Sem-Hora que morreu desde que ela chegou ao posto",
            "segredo": "a pasta trancada debaixo da mesa tem trezentos e doze nomes, cada um com a data e a última frase que o piloto disse no tubo",
            "termos": ["lista escondida", "guerra sem mortos"],
            "locais": ["mesa da tenente", "posto do tubo de voz", "sala dos tubos", "corredor do posto"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "listaDaTenente",
            "pistas": [
                {"id": "pasta", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "Na pasta debaixo da mesa de Vera, trezentos e doze nomes, cada um com uma data e uma frase curta, a última dita no tubo."},
                {"id": "nomes", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "Vera escreve um nome num papel toda vez que um tubo para de responder, e guarda o papel sem mostrar a ninguém."},
                {"id": "guerra", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "Vera diz 'a guerra que não mata ninguém' com a voz de quem repete uma piada que não tem graça."},
                {"id": "registro", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "No quadro de registro do posto, a coluna 'baixas' está em branco há nove anos, e alguém riscou a lápis: 'mentira'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II no Posto do Tubo de Voz, com os tubos de latão chiando, a Tenente Vera Liga respondendo a um piloto "
        "pelo nome e um barulho de bronze subindo por dentro dos canos. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "plaquetas_para_a_capital"}, "efeitos": (
        {"tipo": "nota", "texto": "As plaquetas que o protagonista trouxe já correm de mão em mão na capital, e o Coronel mandou recolher."},
    )},
    {"se": {"marca": "nomes_registrados"}, "efeitos": (
        {"tipo": "elenco", "id": "nico", "nota": "mandou pelo tubo um recado para a tenente: o protagonista anota os nomes, como ela"},
    )},
    {"se": {"marca": "aranha_destruida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "cacador_de_bronze", "vida": 4, "ataque": 0,
         "nota": "A Legião sentiu a Aranha destruída e mandou o Caçador mais longe do que nunca."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "lista_entregue", "descricao": "A lista foi entregue ao Coronel.", "grupoExclusivo": "lista",
     "texto": r"\b(entreg\w*)\b",
     "reputacao": {"republica": 1, "semhora": -2}, "relacoes": {"vera": -3, "bras": 2}},
    {"id": "lista_guardada", "descricao": "A lista ficou guardada até a hora certa.", "grupoExclusivo": "lista",
     "texto": r"\b(guard\w*|escond\w*)\b",
     "reputacao": {"semhora": 1}, "relacoes": {"vera": 1}},
    {"id": "lista_publicada", "descricao": "A lista foi publicada na capital.", "grupoExclusivo": "lista",
     "texto": r"\b(public\w*|espalh\w*|mostr\w*)\b",
     "reputacao": {"semhora": 2, "republica": -2}, "relacoes": {"vera": 2, "bras": -2}},
    {"id": "cacador_preso", "descricao": "O Caçador de Bronze foi superado sem ser destruído.", "inimigoSuperado": "cacador_de_bronze"},
    {"id": "cacador_destruido", "descricao": "O Caçador de Bronze foi destruído.", "inimigoCaido": "cacador_de_bronze"},
    {"id": "vera_revelada", "descricao": "Vera mostrou a lista dos mortos que a República apagou.", "atorRevelado": "vera",
     "relacoes": {"vera": 1}},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="legiao-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: A fundição",
    place="Fundição Primeira, nas engrenagens do fundo do Metrônomo",
    objective=(
        "A República jura que a Legião constrói uma arma na Fundição Primeira e manda você entrar sem companhia, sem ser visto. Lentes giram em cada corredor. Numa oficina trancada, alguém acorrentado pede ajuda baixinho."
    ),
    beats=(
        "A Fundição Primeira fica no fundo do Metrônomo, entre engrenagens do tamanho de casas. Dela saíram as primeiras máquinas da Legião. Agora, dizem, a Legião constrói lá dentro uma arma que pode acabar com a guerra.",
        "Você entra sem companhia, por um duto de fumaça, com ordens de não ser visto. Os corredores são vigiados por lentes que giram.",
        "Numa oficina trancada, um engenheiro magro, de óculos remendados, trabalha acorrentado à bancada e pede ajuda baixinho. Quando se curva, cobre o peito com o braço, como quem protege o forro do jaleco.",
        "O Vigia de Lentes, uma máquina alta de olhos de vidro que vê no escuro, guarda o corredor principal. Pode ser enfrentado, enganado pela fumaça dos fornos, ou desviado por um caminho que o engenheiro conhece.",
        "O protagonista decide o destino do engenheiro preso: tirar o engenheiro da fundição agora, deixar o engenheiro lá dentro para sabotar a arma, ou entregar o engenheiro ao Coronel.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=18,
    final_enemy=("vigia_de_lentes", "Vigia de Lentes", 162, 21),
    final_enemy_stats=(("ataque", 11), ("dado", 12), ("qtdDados", 2), ("danoMod", 6), ("tipoDano", "eletrico"),
                       ("resistencias", ("eletrico",))),
    markers=(
        ("fundicaoAlcancada", "A Fundição Primeira alcançada", "narrativo"),
        ("quemEncomendou", "Quem encomendou a arma da fundição descoberto", "narrativo"),
        ("vigiaSuperado", "Vigia de Lentes superado", "inimigo"),
        ("destinoDoEngenheiro", "Destino do engenheiro preso decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "total"), ("ruido", "alto")),
    atores=(
        {
            "id": "engenheiro",
            "perfil": "civil",
            "nomePublico": "engenheiro de óculos remendados",
            "referencia": "engenheiro preso",
            "nomeReal": "Doutor Otávio Rebarba, que desenhou o Andarilho",
            "identidade": "desenhou o Andarilho de Ferro sob encomenda da própria República; foi o Coronel Brás Compasso quem pagou, e a Legião só tomou a fundição depois",
            "segredo": "tem costurada no forro do jaleco a primeira folha do projeto, com o selo da República do Compasso e a assinatura do Coronel",
            "termos": ["andarilho da republica", "coronel pagou"],
            "locais": ["oficina trancada", "fundicao primeira", "duto de fumaca", "corredor das lentes"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "quemEncomendou",
            "pistas": [
                {"id": "projeto", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "No forro do jaleco do engenheiro, a primeira folha de um projeto de gigante que anda, com o selo da República e a assinatura do Coronel."},
                {"id": "correntes", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "As correntes do engenheiro são de aço da República, com o número de série do arsenal da capital."},
                {"id": "medo", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "O engenheiro pergunta se 'o Coronel sabe que você está aqui', e empalidece quando a resposta é sim."},
                {"id": "caixas", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "Nas caixas de peças da oficina, etiquetas de entrega: 'Fundição Primeira, a pedido do Gabinete do Coronel'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III dentro do duto de fumaça da Fundição Primeira, com o calor dos fornos, as engrenagens do tamanho "
        "de casas lá embaixo e as lentes que giram nos corredores. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "lista_publicada"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "vigia_de_lentes", "vida": 4, "ataque": 1,
         "nota": "Com a lista publicada, o Coronel mandou reforçar a fundição: o Vigia de Lentes ganhou mais olhos."},
    )},
    {"se": {"marca": "vera_revelada"}, "efeitos": (
        {"tipo": "pista", "texto": "Vera contou que o Gabinete do Coronel manda peças para a fundição toda semana, e que ninguém pergunta por quê."},
        {"tipo": "elenco", "id": "vera", "nota": "guia o protagonista pelo tubo de voz, de longe, pela primeira vez falando com alguém que ela vai ver"},
    )},
    {"se": {"marca": "lista_entregue"}, "efeitos": (
        {"tipo": "nota", "texto": "O Coronel recebeu a lista e mandou dizer que o protagonista é 'de confiança': a fundição o espera."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "engenheiro_entregue", "descricao": "O engenheiro foi entregue ao Coronel.", "grupoExclusivo": "engenheiro",
     "texto": r"\b(entreg\w*)\b",
     "reputacao": {"republica": 1}, "relacoes": {"bras": 1}},
    {"id": "engenheiro_sabota", "descricao": "O engenheiro ficou na fundição para sabotar a arma.", "grupoExclusivo": "engenheiro",
     "texto": r"\b(sabot\w*|deix\w*)\b",
     "reputacao": {"semhora": 1}},
    {"id": "engenheiro_resgatado", "descricao": "O engenheiro foi tirado da fundição.", "grupoExclusivo": "engenheiro",
     "texto": r"\b(tir\w*|resgat\w*|lev\w*)\b",
     "reputacao": {"semhora": 1, "republica": -1}},
    {"id": "vigia_enganado", "descricao": "O Vigia de Lentes foi superado sem ser destruído.", "inimigoSuperado": "vigia_de_lentes"},
    {"id": "vigia_destruido", "descricao": "O Vigia de Lentes foi destruído.", "inimigoCaido": "vigia_de_lentes"},
    {"id": "engenheiro_contou", "descricao": "O engenheiro contou que foi o Coronel quem encomendou o Andarilho.", "atorRevelado": "engenheiro",
     "relacoes": {"bras": -1}},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="legiao-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: O Pastor de Bronze",
    place="Câmara das Vozes, no coração da Legião, no Metrônomo",
    objective=(
        "No coração da Legião, centenas de caixas de vidro murmuram nas paredes da Câmara das Vozes, e o Pastor de Bronze guarda a mais brilhante no peito. Diga um nome em voz alta. A caixa mais antiga sempre responde."
    ),
    beats=(
        "A Câmara das Vozes é uma cúpula de bronze no meio das ruínas da Legião, no Metrônomo. Nas paredes, centenas de caixas de vidro com uma luz fraca dentro de cada uma. De todas sai um murmúrio, como gente falando baixo.",
        "No meio da cúpula, o Pastor de Bronze, uma máquina de pé, alta, com uma única caixa de vidro no peito, mais brilhante que as outras.",
        "Uma das caixas de vidro, a mais antiga, fala mais alto que as outras e responde quando alguém pergunta alguma coisa. A luz dela fica mais forte quando um piloto Sem-Hora chega perto.",
        "O Pastor de Bronze ergue os braços e as máquinas da câmara acordam. Pode ser enfrentado, desligado pela caixa do peito, ou ouvido, se alguém disser os nomes das caixas em voz alta.",
        "O protagonista decide o destino do Pastor de Bronze: libertar as vozes das caixas, desligar o Pastor de vez, ou fazer uma trégua com a Legião.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=19,
    final_enemy=("pastor_de_bronze", "Pastor de Bronze", 168, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 2), ("danoMod", 7), ("tipoDano", "trovao"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("camaraAlcancada", "A Câmara das Vozes alcançada", "narrativo"),
        ("motivoDaLegiao", "Por que a Legião não para de lutar descoberto", "narrativo"),
        ("pastorSuperado", "Pastor de Bronze superado", "inimigo"),
        ("destinoDoPastor", "Destino do Pastor de Bronze decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "baixo")),
    atores=(
        {
            "id": "caixa_antiga",
            "perfil": "civil",
            "nomePublico": "a caixa de vidro mais antiga",
            "referencia": "caixa mais antiga",
            "nomeReal": "a voz de Rosa Trilho, a primeira piloto Sem-Hora a ter nome registrado pela Legião",
            "identidade": "sabe que a Legião guarda a mente de cada piloto Sem-Hora morto; a Legião luta porque a República nunca admitiu que eles morreram e nunca os deixou ser enterrados",
            "segredo": "cada caixa tem, gravado no vidro, um nome e uma data; a primeira, ao lado dela, diz 'Teo Ceifa'",
            "termos": ["legiao guarda os mortos", "nunca enterrados"],
            "locais": ["parede das caixas", "camara das vozes", "cupula de bronze", "pe do pastor"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "motivoDaLegiao",
            "pistas": [
                {"id": "nomes", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "Em cada caixa de vidro, gravado, um nome e uma data. A primeira de todas diz 'Teo Ceifa'."},
                {"id": "murmurio", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "O murmúrio das caixas repete as mesmas frases curtas da lista da tenente: as últimas palavras ditas no tubo."},
                {"id": "pedido", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "A caixa mais antiga diz: 'Não queremos a cidade. Queremos que alguém diga que a gente morreu'."},
                {"id": "chao", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "No chão da câmara, plaquetas de piloto arrumadas em fileiras, como um cemitério, cada uma com uma flor de latão."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV na entrada da Câmara das Vozes, com o murmúrio de centenas de caixas de vidro nas paredes e o "
        "Pastor de Bronze de pé no meio da cúpula. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "nico_revelado"}, "efeitos": (
        {"tipo": "elenco", "id": "nico", "nota": "entrou na câmara ao lado do protagonista e já sabe qual caixa é a do irmão"},
    )},
    {"se": {"marca": "engenheiro_resgatado"}, "efeitos": (
        {"tipo": "pista", "texto": "O engenheiro contou que o Pastor obedece a quem disser os nomes das caixas em voz alta, porque foi assim que ele o desenhou."},
    )},
    {"se": {"marca": "ordem_obedecida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "pastor_de_bronze", "vida": 6, "ataque": 1,
         "nota": "A Legião lembra de quem obedeceu a ordem de não contar: o Pastor não espera ouvir nada do protagonista."},
    )},
    {"se": {"outraSaga": (_COLMEIA, "mecanismo_destruido")}, "efeitos": (
        {"tipo": "pista", "texto": "Você já desligou um Mecanismo-Mãe na Colmeia de Bronze: reconhece no Pastor a mesma caixa de comando, e onde ela fica."},
    )},
    {"se": {"outraSaga": (_COLMEIA, "mecanismo_com_herdeira")}, "efeitos": (
        {"tipo": "nota", "texto": "A herdeira da Colmeia de Bronze mandou um inseto de bronze ao protagonista: as máquinas do Metrônomo também lembram de quem as ouviu."},
    )},
)

MARCAS_ATO_4 = (
    {"id": "pastor_desligado", "descricao": "O Pastor de Bronze foi desligado de vez.", "grupoExclusivo": "pastor",
     "texto": r"\b(deslig\w*|apag\w*)\b",
     "reputacao": {"republica": 1, "legiao": -2}, "relacoes": {"teo": -3, "nico": -2}},
    {"id": "tregua_com_a_legiao", "descricao": "Você fez uma trégua com a Legião.", "grupoExclusivo": "pastor",
     "texto": r"\b(tr[eé]gua|acord\w*|paz)\b",
     "reputacao": {"legiao": 2, "semhora": 1}, "relacoes": {"teo": 2, "nico": 1}},
    {"id": "vozes_libertadas", "descricao": "As vozes das caixas foram libertadas.", "grupoExclusivo": "pastor",
     "texto": r"\b(libert\w*|solt\w*)\b",
     "reputacao": {"semhora": 2, "legiao": 1}, "relacoes": {"teo": 1, "nico": 2}},
    {"id": "pastor_ouvido", "descricao": "O Pastor de Bronze foi superado sem ser destruído.", "inimigoSuperado": "pastor_de_bronze",
     "relacoes": {"teo": 1}},
    {"id": "pastor_destruido", "descricao": "O Pastor de Bronze foi destruído.", "inimigoCaido": "pastor_de_bronze",
     "relacoes": {"nico": -3, "teo": -3}},
    {"id": "caixa_contou", "descricao": "A caixa mais antiga contou que a Legião luta para que os mortos sejam contados.", "atorRevelado": "caixa_antiga"},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="legiao-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: O Andarilho de Ferro",
    place="Hangar do Andarilho, na Fundição Primeira, no Metrônomo",
    objective=(
        "No hangar da Fundição Primeira, o Andarilho de Ferro carrega no ombro o canhão da hora parada, e uma sargento impecável esconde a folha do alvo. Tome a folha dela. O gigante já anda para a saída."
    ),
    beats=(
        "O Hangar do Andarilho é a maior sala da Fundição Primeira. No meio, o Andarilho de Ferro: um gigante de duas pernas, do tamanho de uma torre, com um canhão no ombro que brilha de um jeito que dói nos olhos.",
        "O canhão dispara a hora parada: o que ela acerta para no tempo para sempre, como uma fotografia. O Andarilho já está andando para a saída.",
        "Uma sargento da República, de uniforme impecável, cuida dos cálculos do disparo numa mesa de mapas e não deixa ninguém ver a folha do alvo. Quando a olham, ela dobra a folha em quatro e a prende debaixo do mapa, com a mão espalmada.",
        "O Andarilho de Ferro pisa no hangar e mira. Pode ser enfrentado, parado nas juntas dos joelhos, ou desarmado por dentro, se alguém subir até a cabine.",
        "O protagonista decide o destino do canhão do Andarilho: destruir o canhão, virar o canhão contra a própria fundição, ou tomar o Andarilho para os Sem-Hora.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=19,
    final_enemy=("andarilho_de_ferro", "Andarilho de Ferro", 176, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 12), ("qtdDados", 2), ("danoMod", 7), ("tipoDano", "contundente"),
                       ("resistencias", ("cortante", "perfurante"))),
    markers=(
        ("hangarAlcancado", "O Hangar do Andarilho alcançado", "narrativo"),
        ("alvoDoCanhao", "Qual é o alvo do canhão descoberto", "narrativo"),
        ("andarilhoSuperado", "Andarilho de Ferro superado", "inimigo"),
        ("destinoDoCanhao", "Destino do canhão do Andarilho decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "sargento",
            "perfil": "guarda",
            "nomePublico": "sargento de uniforme impecável",
            "referencia": "sargento dos cálculos",
            "nomeReal": "Sargento Lúcia Fresa, que fez a conta do disparo",
            "identidade": "fez os cálculos do primeiro disparo do Andarilho e sabe que o alvo não é a Legião, é o Setor Oitenta: o Coronel quer parar no tempo os Sem-Hora para acabar com a guerra e com o problema",
            "segredo": "a folha do alvo tem o mapa do Setor Oitenta com um círculo vermelho e, embaixo, a letra do Coronel: 'fim dos Sem-Hora'",
            "termos": ["alvo e o setor oitenta", "fim dos sem-hora"],
            "locais": ["mesa de mapas", "hangar do andarilho", "cabine do andarilho", "juntas dos joelhos"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "alvoDoCanhao",
            "pistas": [
                {"id": "folha", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "Na mesa de mapas, a folha do alvo: o Setor Oitenta com um círculo vermelho, e a letra do Coronel: 'fim dos Sem-Hora'."},
                {"id": "mira", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "O canhão do Andarilho não aponta para as ruínas da Legião: aponta para o lado da linha do front onde ficam os abrigos dos pilotos."},
                {"id": "conta", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "A sargento diz que 'a conta é simples: sem piloto, sem guerra', e não consegue olhar para você."},
                {"id": "ordem", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "No quadro do hangar, a ordem do dia: 'disparo único, ao meio-dia, sobre o setor marcado; nenhum registro'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V no Hangar do Andarilho, com o gigante de ferro dando o primeiro passo, o canhão do ombro brilhando "
        "e uma sargento fazendo contas numa mesa de mapas. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "engenheiro_sabota"}, "efeitos": (
        {"tipo": "nota", "texto": "O engenheiro sabotou as juntas dos joelhos do Andarilho: o gigante manca da perna esquerda."},
    )},
    {"se": {"marca": "tregua_com_a_legiao"}, "efeitos": (
        {"tipo": "elenco", "id": "teo", "nota": "mandou duas Aranhas da Legião para segurar as portas do hangar, ao lado do protagonista"},
    )},
    {"se": {"marca": "engenheiro_entregue"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "andarilho_de_ferro", "vida": 6, "ataque": 1,
         "nota": "Com o engenheiro de volta, o Coronel mandou acabar o Andarilho mais depressa e sem as falhas que ele tinha."},
    )},
    {"se": {"marca": "lista_guardada"}, "efeitos": (
        {"tipo": "pista", "texto": "Vera guardou a lista: com ela e a folha do alvo juntas, a capital teria a prova inteira."},
    )},
)

MARCAS_ATO_5 = (
    {"id": "andarilho_tomado", "descricao": "O Andarilho foi tomado para os Sem-Hora.", "grupoExclusivo": "canhao",
     "texto": r"\b(tom\w*|pilot\w*)\b",
     "reputacao": {"semhora": 2, "republica": -2}, "relacoes": {"nico": 2, "bras": -2}},
    {"id": "canhao_contra_a_fundicao", "descricao": "O canhão foi virado contra a própria fundição.", "grupoExclusivo": "canhao",
     "texto": r"\b(vir\w*|apont\w*)\b.{0,40}\b(fundi\w*|contra)\b",
     "reputacao": {"legiao": -1}, "relacoes": {"bras": -1}},
    {"id": "canhao_destruido", "descricao": "O canhão do Andarilho foi destruído.", "grupoExclusivo": "canhao",
     "texto": r"\b(destru\w*|quebr\w*)\b",
     "reputacao": {"semhora": 1}, "relacoes": {"vera": 1}},
    {"id": "andarilho_parado", "descricao": "O Andarilho de Ferro foi superado sem ser destruído.", "inimigoSuperado": "andarilho_de_ferro"},
    {"id": "andarilho_destruido", "descricao": "O Andarilho de Ferro foi destruído.", "inimigoCaido": "andarilho_de_ferro"},
    {"id": "sargento_contou", "descricao": "A sargento contou que o alvo do canhão é o Setor Oitenta.", "atorRevelado": "sargento",
     "relacoes": {"bras": -1}},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="legiao-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: A hora parada",
    place="Gabinete do Coronel, na Torre do Compasso, no Metrônomo",
    objective=(
        "No alto da Torre do Compasso, de onde se vê a capital cheia de música, o Coronel Brás Compasso espera dentro da armadura de corda que nunca usou na guerra. Ele carregou sozinho a conta dos mortos. Leve os nomes até ele."
    ),
    beats=(
        "O Gabinete do Coronel fica no alto da Torre do Compasso, de onde se vê a capital inteira do Metrônomo, cheia de música e relógios novos. Na parede, o cartaz original: 'A guerra que não mata ninguém'.",
        "O Coronel Brás Compasso explica, sem gritar: a capital não aguentaria saber dos mortos; ele carregou a conta sozinho por nove anos; o Andarilho acabaria com tudo de uma vez, e ninguém teria de saber.",
        "Quem veio junto espera o que você vai fazer. Se Nico e Vera estiverem ali, os dois se veem pela primeira vez, depois de nove anos falando pelo tubo.",
        "O Coronel veste a armadura de corda e para o tempo à volta dele aos pedaços, com o que sobrou da hora parada. Pode ser enfrentado, convencido com a lista e os nomes, ou desarmado quando a corda da armadura, que ninguém testou, acabar.",
        "O protagonista decide o destino da República do Compasso: levar o Coronel a julgamento diante da capital, devolver a hora aos Sem-Hora e abrir os registros, ou deixar a República cair e a Legião decidir.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=20,
    final_enemy=("coronel_bras_compasso", "Coronel Brás Compasso", 188, 22),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 3), ("danoMod", 6), ("tipoDano", "energia"),
                       ("resistencias", ("energia", "contundente"))),
    markers=(
        ("gabineteAlcancado", "O Gabinete do Coronel alcançado", "narrativo"),
        ("contaDoCoronel", "A conta do Coronel sobre a guerra ouvida", "narrativo"),
        ("coronelSuperado", "Coronel Brás Compasso superado", "inimigo"),
        ("destinoDaRepublica", "Destino da República do Compasso decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    abertura=(
        "Abra o Ato VI no Gabinete do Coronel, no alto da Torre do Compasso, com a capital cheia de música lá embaixo, o "
        "cartaz da guerra que não mata ninguém na parede e o Coronel apertando a corda da armadura. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "O Coronel chega mais forte: "

ENTRADA_ATO_6 = (
    {"se": {"marca": "lista_entregue"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "coronel_bras_compasso", "vida": 6, "ataque": 1,
         "nota": _ESCALA + "queimou a lista da tenente e não há mais prova escrita de nada."},)},
    {"se": {"marca": "pastor_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "coronel_bras_compasso", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "com o Pastor destruído, ele diz à capital que a guerra acabou por mérito dele."},)},
    {"se": {"marca": "andarilho_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "coronel_bras_compasso", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "ele tirou do Andarilho destruído o último cristal da hora parada e o pôs na armadura."},)},
    # Quem publicou ou guardou a lista e ouviu a sargento tem a prova inteira na mão.
    {"se": {"todas": ({"marca": "sargento_contou"}, {"nenhuma": ({"marca": "lista_entregue"},)})}, "efeitos": (
        {"tipo": "nota", "texto": "Com a lista dos mortos e a folha do alvo juntas, o Coronel pode largar a armadura sem luta (Persuasão)."},
        {"tipo": "elenco", "id": "vera", "nota": "chegou ao gabinete com a pasta dos trezentos e doze nomes debaixo do braço"},
    )},
    {"se": {"marca": "vozes_libertadas"}, "efeitos": (
        {"tipo": "elenco", "id": "nico", "nota": "chegou ao gabinete ouvindo, pela primeira vez em nove anos, silêncio nas máquinas"},
    )},
)

MARCAS_ATO_6 = (
    {"id": "republica_cai", "descricao": "A República caiu, e a Legião decidiu.", "grupoExclusivo": "republica",
     "texto": r"\b(cair|caia|legi[aã]o decid\w*)\b",
     "reputacao": {"legiao": 2, "republica": -3}, "relacoes": {"teo": 2, "vera": -1}},
    {"id": "coronel_julgado", "descricao": "O Coronel foi levado a julgamento diante da capital.", "grupoExclusivo": "republica",
     "texto": r"\b(julg\w*|tribunal)\b",
     "reputacao": {"republica": 1, "semhora": 1}, "relacoes": {"vera": 1, "bras": -2}},
    {"id": "hora_devolvida", "descricao": "Os Sem-Hora receberam a hora de volta, e os registros foram abertos.", "grupoExclusivo": "republica",
     "texto": r"\b(devolv\w*|registros|abr\w*)\b",
     "reputacao": {"semhora": 3, "republica": -1}, "relacoes": {"nico": 2, "vera": 2}},
    {"id": "coronel_desarmado", "descricao": "O Coronel foi superado sem cair.", "inimigoSuperado": "coronel_bras_compasso"},
    {"id": "coronel_caido", "descricao": "O Coronel caiu da Torre do Compasso.", "inimigoCaido": "coronel_bras_compasso",
     "reputacao": {"republica": -1}},
)

LEGIAO = Saga(
    id=SAGA_ID,
    arco_origem=(),
    titulo=_TITULO,
    genero="Guerra sem mortos, infiltração e os nomes que ninguém registrou",
    premissa=(
        "No Metrônomo, a República do Compasso anuncia todo dia que a guerra contra a Legião de Bronze não mata ninguém. "
        "Na linha do front, os pilotos que descem das máquinas não têm número no uniforme. Você vai decidir o que fazer "
        "com a República quando souber quem a guerra mata."
    ),
    lore=LORE,
    atos=(
        Ato(1, "Os que não contam", "Apresentar a guerra, os Sem-Hora e o capitão.",
            "Na linha onde ninguém morre, uma máquina da Legião rompe o front.",
            "Os pilotos são gente, e o capitão ouve os mortos dentro das máquinas inimigas.",
            "Uma lata de plaquetas sem registro começa a passar de mão em mão no Setor Oitenta.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1),
        Ato(2, "A voz no tubo", "Levar a guerra para a capital.",
            "Uma máquina da Legião sobe pelos tubos até o posto da tenente.",
            "A República apaga os mortos do registro, e a tenente guarda os nomes.",
            "A capital ouve, pela primeira vez, o barulho de bronze da Legião dentro dos canos.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2, elenco=("vera",)),
        Ato(3, "A fundição", "Infiltrar e virar a culpa do avesso.",
            "Você entra sem companhia na fundição onde a Legião faria uma arma.",
            "Quem encomendou a arma foi o Coronel da República.",
            "A Fundição Primeira apaga um forno, e o Metrônomo inteiro ouve o silêncio.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3),
        Ato(4, "O Pastor de Bronze", "Mostrar o que a Legião quer.",
            "No coração da Legião, centenas de caixas de vidro murmuram.",
            "A Legião guarda os mortos e luta para que alguém admita que eles morreram.",
            "As máquinas da Legião param por uma hora inteira, todas viradas para a capital.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4),
        Ato(5, "O Andarilho de Ferro", "Pôr o Setor Oitenta na mira.",
            "O gigante de ferro acorda com o canhão da hora parada carregado.",
            "O alvo do canhão é o Setor Oitenta.",
            "Ao meio-dia, todo o Metrônomo olha para o céu esperando um disparo.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5),
        Ato(6, "A hora parada", "Clímax e decisão moral.",
            "No alto da Torre do Compasso, o Coronel veste a armadura que nunca usou.",
            "O Coronel carregou a conta sozinho, e achou que isso o tornava inocente.",
            "O Metrônomo sente o destino da República: por um instante, todos os relógios param.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="S",
)
