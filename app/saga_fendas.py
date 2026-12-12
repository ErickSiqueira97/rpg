"""Saga 9 — As Fendas do Chamado (Fase 4 do mapeamento das Referências). Rank D, níveis 3 a 6.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
o caçador mais fraco que passa a receber tarefas de uma voz e sobe sozinho, com a masmorra dupla e o arquiteto
que prepara um sucessor (arco A27); e os portais para outro plano que se fecham tirando a pedra do centro, com
guildas que têm missões e corrupção próprias (arco J04). Teste do disfarce: não há janela de sistema, nem
níveis na tela, nem templo de estátuas com regras, nem pedra de sigilo. Aqui a fenda é um ponto solto da
costura do Véu, fecha-se desfazendo o nó que a segura, a "voz" é uma caçadora costurada no fundo da Garganta do Poço, e o
rank é um carimbo de tinta que não pega na mão do protagonista.

Serve ao pronto Ascendente Solitário (Chamado do Poço e Pastor de Sombras), sem regra nova: a saga só usa o
que já existe. Fio com a Saga 1: o que o personagem fez com o Nó no fundo do Poço muda a entrada do Ato 1.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "fendas-do-chamado"
_CICATRIZ = "cicatriz-do-multiverso"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- Depois da Cicatriz, abrem-se fendas pequenas pelo Relento de Véspera: pontos soltos da costura do Véu. Cada fenda fica aberta por um nó no centro dela; desfazer o nó fecha a fenda. Um nó inteiro vale dinheiro: a Casa Remate compra nós para fazer lampiões que não apagam.
- O rank da Guilda é o da Balança de Aferição, na ficha do herói, e o protagonista tem o dele (pelo menos D). O carimbo é outra coisa: no Posto do Relento, quem quer contrato de fenda pesa numa balança de latão e recebe o próprio rank carimbado na palma com tinta de fenda, e só quem tem o carimbo pega contrato de fenda. Na mão do protagonista o carimbo não pega: a tinta escorre. No Posto ele fica 'sem carimbo', e o Relento passa a chamá-lo de 'o sem rank' por isso. Nunca diga que ele não tem rank na Guilda; 'sem rank' aqui é sempre o apelido de quem não segura o carimbo.
- O protagonista escuta o Chamado do Poço: uma voz sem rosto que dá três tarefas por dia. É Vigília. Ela também abre para ele, de vez em quando, fendas que só ele vê (as fendas mudas), para treiná-lo.
- Vigília é Inês Vigília, a primeira caçadora sem rank. Há quarenta anos, antes de a Guilda abrir o Posto do Relento e vender contrato de fenda, ela se costurou no fundo da Garganta do Poço como nó para segurar a fenda grande debaixo de Véspera. O corpo dela está atrás da segunda porta do Guardião. Ela está cansada e treina alguém para segurar a chave quando ela soltar; não conta isso até o Ato 6, porque tem vergonha de pedir.
- A Garganta do Poço é um braço do Poço do Avesso que desce dos porões de Véspera e desvia antes do Nó Primordial: o fundo dela é outro lugar, longe do Bastidor da Saga 1. Lá ficam o Guardião e a fenda grande.
- As Sentinelas de Pedra-Poço e o Guardião das Duas Portas foram feitos por Vigília com a pedra da Pedreira Velha. Elas caçam quem tem carimbo de fenda, porque foi a Guilda que, por lucro, deixou de fechar fendas e passou a vendê-las.
- A primeira porta do Guardião devolve o que as fendas levaram, sem um dia a mais no rosto. A segunda porta guarda o corpo de Vigília e a Fome Sem Medida, a coisa do outro lado que promete um rank que nenhuma balança mede.
- Jonas Bifronte, caçador de rank C querido no Relento, fez pacto com a Fome: ganha passos curtos pelas fendas e, em troca, abre fendas e vende os lugares para quem paga contrato (a escrivã Celeste Rol registra as fendas antes de abrirem). Ele quer a chave das duas portas para soltar a Fome e ganhar o rank prometido.
- Brígida Tenaz, rank B, escutou o Chamado aos quinze anos, por três dias, e parou de responder de medo. A Guilda carimbou a mão dela por cima, e a voz calou. Sob o carimbo há uma cicatriz em forma de tarefa riscada.
- A Guilda do Arremate existe há gerações (ver O Avesso da Costura). A Casa Remate é a família mais antiga da Guilda e tem assento nela desde a fundação; o que mais se esconde nessa fundação é segredo de outra saga: nunca fale do Conselho do Arremate aqui.
- Otávio Remate, herdeiro da Casa Remate, também é sem carimbo: a Casa Remate pintou o carimbo C na mão dele e esconde isso. Ele é o espelho do protagonista que a família não deixou ser.
- Nenhum final é limpo: abrir a segunda porta devolve Vigília e os presos e solta a Fome pelas fendas do Relento; fechar as duas portas para as fendas e deixa Vigília sozinha para sempre; levar a chave divide a vigília, e o Chamado nunca mais deixa o protagonista em paz.
"""

ELENCO = (
    ("brigida", {"nome": "Brígida Tenaz", "papel": "caçadora de rank B da Guilda do Arremate, mentora", "grupo": "guilda"}),
    ("otavio", {"nome": "Otávio Remate", "papel": "herdeiro da Casa Remate, rival", "grupo": "remate"}),
    ("vigilia", {"nome": "Vigília", "papel": "a voz das tarefas do Chamado do Poço", "grupo": "relento"}),
    ("jonas", {"nome": "Jonas Bifronte", "papel": "caçador de rank C do Relento", "grupo": "guilda"}),
)

GRUPOS = (
    ("guilda", "a Guilda do Arremate"),
    ("remate", "a Casa Remate"),
    ("relento", "os moradores do Relento"),
)

_TITULO = "As Fendas do Chamado"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="fendas-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: O caçador sem rank",
    place="Posto do Relento da Guilda do Arremate, em Véspera",
    objective=(
        "A Guilda do Arremate manda o protagonista fechar uma fenda pequena num porão do Relento, e só ele vê uma "
        "segunda fenda lá dentro. Descubra quem registra as fendas antes de elas abrirem e decida o destino da fenda muda."
    ),
    beats=(
        "No Posto do Relento, a Guilda do Arremate pesa cada caçador numa balança de latão e carimba na palma da mão o rank que a Balança de Aferição deu, para liberar os contratos de fenda. Na mão do protagonista o carimbo não pega: a tinta escorre. O escrivão anota 'sem carimbo' ao lado do rank dele e entrega o contrato mais barato do dia.",
        "O contrato é fechar uma fenda pequena no porão de uma padaria. No caminho, uma voz sem rosto fala dentro da cabeça do protagonista e dá três tarefas para o dia, como quem lê de uma lista.",
        "No livro de fendas do posto, a fenda da padaria foi registrada um dia antes de abrir. A escrivã do posto guarda o livro com cuidado demais (NPC com segredo).",
        "No porão, um Rastejador de Fenda sai pela abertura e come o que cai do outro lado. Pode ser enfrentado, afastado com luz forte ou atraído para longe com pão.",
        "Atrás da fenda fechada há outra, que só o protagonista vê. Ele decide o destino da fenda muda: contar à Guilda, fechá-la sozinho, ou deixá-la aberta e seguir o que a voz manda.",
    ),
    span="cerca de 10 turnos",
    recommended_level=3,
    final_enemy=("rastejador_de_fenda", "Rastejador de Fenda", 20, 12),
    final_enemy_stats=(("ataque", 4), ("dado", 6), ("qtdDados", 1), ("danoMod", 2), ("tipoDano", "perfurante")),
    markers=(
        ("postoConhecido", "O Posto do Relento conhecido", "narrativo"),
        ("escrivaIdentificada", "Quem registra as fendas antes da hora descoberto", "narrativo"),
        ("rastejadorSuperado", "Rastejador de Fenda superado", "inimigo"),
        ("destinoDaFendaMuda", "Destino da fenda muda decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "escriva",
            "perfil": "civil",
            "nomePublico": "escrivã do posto de dedos manchados",
            "referencia": "escrivã do posto",
            "nomeReal": "Celeste Rol, escrivã paga para registrar fendas antes da hora",
            "identidade": "recebe bilhetes com o lugar das próximas fendas e registra cada uma antes de abrir, para que o contrato saia para quem pagou",
            "segredo": "guarda no bolso do avental bilhetes lacrados com um selo de duas caras",
            "termos": ["registra antes da hora", "selo de duas caras"],
            "locais": ["posto", "balcao", "livro de fendas", "arquivo do posto"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "escrivaIdentificada",
            "pistas": [
                {"id": "livro", "metodo": "investigar", "cd": 12, "peso": 2,
                 "texto": "No livro de fendas, a da padaria foi registrada ontem, com a mesma tinta de hoje e a letra da escrivã."},
                {"id": "selo", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Do avental da escrivã escapa a ponta de um bilhete lacrado com um selo de duas caras."},
                {"id": "contrato", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Perguntada de quem pegou o contrato da padaria antes, a escrivã diz 'ninguém' rápido demais."},
                {"id": "arquivo", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "No arquivo do posto, três fendas do mês passado aparecem registradas um dia antes de abrir."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I no Posto do Relento, com a fila de caçadores diante da balança de latão e o carimbo de fenda que não "
        "pega na mão do protagonista. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = (
    {"se": {"outraSaga": (_CICATRIZ, "no_destruido")}, "efeitos": (
        {"tipo": "nota", "texto": "Desde que o Nó caiu no fundo do Poço, as fendas pequenas se multiplicam pelo Relento, e a Guilda do Arremate vende o fechamento de cada uma como contrato."},
    )},
    {"se": {"outraSaga": (_CICATRIZ, "no_estabilizado")}, "efeitos": (
        {"tipo": "pista", "texto": "O Nó estabilizado ainda segura o Poço: as fendas do Relento abrem sempre na mesma distância dele, como pontos soltos de uma costura só."},
    )},
)

MARCAS_ATO_1 = (
    {"id": "fenda_contada_a_guilda", "descricao": "A fenda muda foi contada à Guilda do Arremate.", "grupoExclusivo": "fenda_muda",
     "texto": r"\b(cont\w*|avis\w*|report\w*|relat\w*|entreg\w*)\b.{0,40}\b(guilda|posto|escriv\w*)\b",
     "reputacao": {"guilda": 1}, "relacoes": {"brigida": 1}},
    {"id": "fenda_fechada_sozinho", "descricao": "O protagonista fechou a fenda muda sozinho.", "grupoExclusivo": "fenda_muda",
     "texto": r"\b(fech\w*|desf\w*|costur\w*)\b.{0,40}\b(sozinh\w*|eu mesm\w*|sem ninguem)\b",
     "reputacao": {"relento": 1}, "relacoes": {"vigilia": 1}},
    {"id": "fenda_seguida", "descricao": "O protagonista deixou a fenda muda aberta e seguiu a voz.", "grupoExclusivo": "fenda_muda",
     "texto": r"\b(deix\w*|segu\w*|obedec\w*)\b.{0,40}\b(aberta|voz|tarefa\w*)\b",
     "reputacao": {"guilda": -1}, "relacoes": {"vigilia": 2}},
    {"id": "rastejador_afastado", "descricao": "O Rastejador de Fenda foi superado sem ser morto.", "inimigoSuperado": "rastejador_de_fenda"},
    {"id": "rastejador_morto", "descricao": "O Rastejador de Fenda foi morto.", "inimigoCaido": "rastejador_de_fenda"},
    {"id": "escriva_desmascarada", "descricao": "A escrivã do posto foi pega registrando fendas antes da hora.", "atorRevelado": "escriva"},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="fendas-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: A rua que late",
    place="Rua das Soleiras, no Relento de Véspera",
    objective=(
        "Uma fenda abriu no meio da Rua das Soleiras, e a Guilda manda Brígida Tenaz e o protagonista contê-la. "
        "Descubra o que o herdeiro da Casa Remate esconde e decida o destino do nó da fenda."
    ),
    beats=(
        "Na Rua das Soleiras, cada porta virou uma soleira para outro lugar. Brígida Tenaz, caçadora de rank B com um arco mais alto que ela, comanda a contenção e não esconde que acha um erro mandar um sem rank.",
        "Os Cães de Limiar guardam as soleiras e latem para todo caçador com carimbo na mão. Para o protagonista eles não latem: abaixam a cabeça. Brígida repara.",
        "Otávio Remate, herdeiro da Casa Remate, a família mais antiga da Guilda do Arremate, chega com escolta e reclama a fenda para a Casa Remate. É rank C no papel e luta como quem tem medo de ser visto lutando (NPC com segredo).",
        "No meio da rua, o maior dos Cães de Limiar guarda o nó da fenda, o ponto que a segura aberta. Pode ser enfrentado, acalmado por quem não tem carimbo, ou contornado pelos telhados.",
        "O protagonista decide o destino do nó da fenda: entregar à Guilda, dar a Otávio e à Casa Remate, ou desfazer o nó ali mesmo, sem lucro para ninguém.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=4,
    final_enemy=("cao_de_limiar", "Cão de Limiar", 30, 13),
    final_enemy_stats=(("ataque", 5), ("dado", 8), ("qtdDados", 1), ("danoMod", 3), ("tipoDano", "perfurante"),
                       ("resistencias", ("necrotico",))),
    markers=(
        ("ruaContida", "A Rua das Soleiras contida", "narrativo"),
        ("maoDeOtavioVista", "O que Otávio Remate esconde descoberto", "narrativo"),
        ("caoSuperado", "Cão de Limiar superado", "inimigo"),
        ("destinoDoNoDaFenda", "Destino do nó da fenda decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "otavio",
            "perfil": "guarda",
            "nomePublico": "Otávio Remate, herdeiro de capa bordada",
            "referencia": "herdeiro da Casa Remate",
            "nomeReal": "Otávio, que também é sem rank",
            "identidade": "o carimbo nunca pegou na mão dele; a Casa Remate pintou um rank C por cima e esconde isso para não perder o assento na Guilda",
            "segredo": "a luva da mão direita nunca sai, e por baixo dela o carimbo C é tinta de pintor, que borra com suor",
            "termos": ["sem rank", "carimbo pintado"],
            "locais": ["rua das soleiras", "escolta", "soleira do meio", "telhado"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "maoDeOtavioVista",
            "pistas": [
                {"id": "luva", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "A luva de Otávio escorrega numa briga: o carimbo C da palma está borrado como tinta de pintor."},
                {"id": "caes", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Os Cães de Limiar latem para a escolta inteira e ficam quietos diante de Otávio."},
                {"id": "escolta", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Um homem da escolta resmunga que o herdeiro 'nunca subiu na balança na frente de ninguém'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II na Rua das Soleiras, com as portas abrindo para lugares que não são casas e Brígida Tenaz "
        "dando ordens com o arco na mão. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "fenda_contada_a_guilda"}, "efeitos": (
        {"tipo": "nota", "texto": "A Guilda anotou o relato da fenda muda e mandou Brígida Tenaz vigiar o sem rank de perto."},
    )},
    {"se": {"marca": "fenda_seguida"}, "efeitos": (
        {"tipo": "pista", "texto": "A voz do Chamado deu uma tarefa nova ao amanhecer: 'Acalme o maior cão sem tocar nele.'"},
    )},
    {"se": {"marca": "escriva_desmascarada"}, "efeitos": (
        {"tipo": "pista", "texto": "Os bilhetes da escrivã tinham a Rua das Soleiras escrita três dias antes, com o selo de duas caras."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "no_com_guilda", "descricao": "O nó da fenda foi entregue à Guilda do Arremate.", "grupoExclusivo": "no_da_fenda",
     "texto": r"\b(entreg\w*|lev\w*|dar|dou|dei|devolv\w*)\b.{0,40}\b(guilda|brigida|posto)\b",
     "reputacao": {"guilda": 1}, "relacoes": {"brigida": 1, "otavio": -1}},
    {"id": "no_com_remate", "descricao": "O nó da fenda foi dado a Otávio e à Casa Remate.", "grupoExclusivo": "no_da_fenda",
     "texto": r"\b(entreg\w*|dar|dou|dei|vend\w*)\b.{0,40}\b(otavio|remate|herdeiro)\b",
     "reputacao": {"remate": 2, "guilda": -1}, "relacoes": {"otavio": 2}},
    {"id": "no_desfeito", "descricao": "O nó da fenda foi desfeito ali mesmo, sem lucro para ninguém.", "grupoExclusivo": "no_da_fenda",
     "texto": r"\b(desf\w*|desat\w*|fech\w*|solt\w*)\b",
     "reputacao": {"relento": 2, "remate": -1}, "relacoes": {"vigilia": 1}},
    {"id": "cao_acalmado", "descricao": "O Cão de Limiar foi superado sem ser morto.", "inimigoSuperado": "cao_de_limiar",
     "reputacao": {"relento": 1}},
    {"id": "cao_morto", "descricao": "O Cão de Limiar foi morto.", "inimigoCaido": "cao_de_limiar"},
    {"id": "otavio_descoberto", "descricao": "O protagonista descobriu que Otávio também é sem rank.", "atorRevelado": "otavio"},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="fendas-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: A prova de rank",
    place="Campo de Prova da Guilda, nos campos do Relento",
    objective=(
        "A Guilda do Arremate abre uma fenda de prova para medir o protagonista outra vez, e Otávio Remate entra na "
        "mesma fenda para tirar a vaga dele. Descubra o que a examinadora esconde e decida o destino do rank."
    ),
    beats=(
        "No Campo de Prova, a Guilda do Arremate mantém uma fenda domada, cercada de estacas de latão, onde mede quem pede rank. Os examinadores anotam tudo e não ajudam ninguém.",
        "Otávio Remate entra na mesma prova, com a Casa Remate assistindo da arquibancada. Só um dos dois vai sair com o rank, e ele sabe disso.",
        "Brígida Tenaz é a examinadora. Ela pergunta sobre a voz que dá tarefas antes que o protagonista conte qualquer coisa, e esconde a palma da mão direita (NPC com segredo).",
        "No fundo da fenda de prova, Otávio barra o caminho e exige um duelo pelo nó. Pode ser enfrentado, vencido pela palavra diante da Casa Remate, ou deixado para trás por uma fenda muda que só o protagonista vê.",
        "O protagonista decide o destino do rank: aceitar o carimbo da Guilda, recusar e seguir sem rank, ou contar à Guilda que escuta o Chamado.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=4,
    final_enemy=("otavio_remate", "Otávio Remate", 34, 15),
    final_enemy_stats=(("ataque", 5), ("dado", 8), ("qtdDados", 1), ("danoMod", 3), ("tipoDano", "cortante")),
    markers=(
        ("provaComecada", "A prova de rank começada", "narrativo"),
        ("palmaDeBrigidaVista", "O que a examinadora esconde na palma descoberto", "narrativo"),
        ("otavioSuperado", "Otávio Remate superado", "inimigo"),
        ("destinoDoRank", "Destino do rank e do carimbo decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "nenhuma")),
    atores=(
        {
            "id": "brigida",
            "perfil": "guarda",
            "nomePublico": "Brígida Tenaz, a examinadora",
            "referencia": "examinadora Brígida",
            "nomeReal": "Brígida, que já escutou o Chamado",
            "identidade": "aos quinze anos escutou o Chamado por três dias e parou de responder de medo; a Guilda carimbou a mão dela por cima, e a voz calou",
            "segredo": "sob o carimbo de fenda B, na palma direita, há uma cicatriz em forma de tarefa riscada",
            "termos": ["ja escutou o chamado", "cicatriz na palma"],
            "locais": ["campo de prova", "arquibancada", "estacas de latao", "mesa da examinadora"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "palmaDeBrigidaVista",
            "pistas": [
                {"id": "palma", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "Na palma direita de Brígida, por baixo do carimbo B, uma cicatriz fina em forma de lista com três linhas riscadas."},
                {"id": "pergunta", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Brígida pergunta 'quantas tarefas ela te deu hoje?' e só depois percebe que disse 'ela'."},
                {"id": "olhar", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Quando o protagonista para no meio da prova para escutar alguma coisa, Brígida fecha a mão direita sem querer."},
                {"id": "ficha", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Na mesa da examinadora, a ficha antiga de Brígida diz 'sem rank' riscado e 'B' escrito por cima, em outra tinta."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III no Campo de Prova, com as estacas de latão em volta da fenda domada, a Casa Remate na arquibancada "
        "e Brígida Tenaz chamando os nomes. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "no_com_remate"}, "efeitos": (
        {"tipo": "elenco", "id": "otavio", "nota": "cumprimenta o protagonista antes da prova, devendo o nó, e mesmo assim vai lutar pela vaga"},
    )},
    {"se": {"marca": "no_com_guilda"}, "efeitos": (
        {"tipo": "nota", "texto": "Com o nó entregue, a Guilda acelerou a prova do sem rank, e a Casa Remate exigiu que Otávio fosse medido junto."},
    )},
    {"se": {"marca": "cao_morto"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "otavio_remate", "vida": 4, "ataque": 0,
         "nota": "A Casa Remate comprou a carne do Cão de Limiar morto e deu de beber o sangue a Otávio antes da prova."},
    )},
    {"se": {"marca": "otavio_descoberto"}, "efeitos": (
        {"tipo": "pista", "texto": "Otávio sabe que o protagonista viu a mão dele: na prova, ele luta para perder sem que a família perceba."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "rank_recusado", "descricao": "O protagonista recusou o carimbo e seguiu sem rank.", "grupoExclusivo": "rank",
     "texto": r"\b(recus\w*|rejeit\w*|nao aceit\w*)\b|\b(sig\w*|segu\w*|continu\w*|fic\w*) sem (rank|carimbo)\b",
     "reputacao": {"guilda": -1, "relento": 1}, "relacoes": {"vigilia": 1}},
    {"id": "chamado_revelado", "descricao": "O protagonista contou à Guilda que escuta o Chamado.", "grupoExclusivo": "rank",
     "texto": r"\b(cont\w*|revel\w*|confess\w*)\b.{0,40}\b(chamado|voz|tarefa\w*)\b",
     "reputacao": {"guilda": 1}, "relacoes": {"brigida": 2, "vigilia": -1}},
    {"id": "rank_aceito", "descricao": "O protagonista aceitou o carimbo de fenda do Posto do Relento.", "grupoExclusivo": "rank",
     "texto": r"\b(aceit\w*|receb\w*|tom\w*)\b.{0,40}\b(carimbo|rank)\b",
     "reputacao": {"guilda": 2}, "relacoes": {"brigida": 1, "vigilia": -1}},
    {"id": "otavio_poupado", "descricao": "Otávio Remate foi superado sem ser derrubado.", "inimigoSuperado": "otavio_remate",
     "reputacao": {"remate": 1}, "relacoes": {"otavio": 1}},
    {"id": "otavio_derrubado", "descricao": "Otávio Remate caiu na prova, diante da família.", "inimigoCaido": "otavio_remate",
     "reputacao": {"remate": -2}, "relacoes": {"otavio": -2}},
    {"id": "brigida_revelada", "descricao": "Brígida contou que já escutou o Chamado.", "atorRevelado": "brigida",
     "relacoes": {"brigida": 1}},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="fendas-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: A pedreira que acorda",
    place="Pedreira Velha do Poço, na borda de Véspera",
    objective=(
        "Uma fenda ficou aberta tempo demais na Pedreira Velha, e as Sentinelas de Pedra-Poço acordaram. Descubra quem "
        "abre as fendas de propósito e decida o destino das sentinelas."
    ),
    beats=(
        "A Pedreira Velha do Poço é um buraco de pedra cinzenta de onde se tirou o chão de Véspera nos primeiros anos da cidade. Uma fenda está aberta lá há nove dias, e os contratos para fechá-la sumiram do livro.",
        "As Sentinelas de Pedra-Poço, estátuas de guardas sem rosto, acordaram e caçam quem tem carimbo de fenda na mão. Em cada uma há uma marca de costura antiga, parecida com a da Guilda, só que mais velha.",
        "Jonas Bifronte, caçador de rank C muito querido no Relento, chega para ajudar com um sorriso e uma espada curta. Ele aparece sempre onde a fenda está, antes da Guilda (NPC com segredo).",
        "No centro da pedreira, a maior das sentinelas guarda a fenda. Pode ser enfrentada, quebrada com golpe pesado, ou acalmada por quem não tem carimbo.",
        "O protagonista decide o destino das sentinelas: desligá-las de vez, deixá-las de guarda na pedreira, ou levar uma para a Guilda estudar.",
    ),
    span="cerca de 12 turnos",
    recommended_level=5,
    final_enemy=("sentinela_pedra_poco", "Sentinela de Pedra-Poço", 42, 16),
    final_enemy_stats=(("ataque", 6), ("dado", 10), ("qtdDados", 1), ("danoMod", 3), ("tipoDano", "contundente"),
                       ("resistencias", ("perfurante", "cortante"))),
    markers=(
        ("pedreiraAlcancada", "A Pedreira Velha do Poço alcançada", "narrativo"),
        ("abridorIdentificado", "Quem abre as fendas de propósito descoberto", "narrativo"),
        ("sentinelaSuperada", "Sentinela de Pedra-Poço superada", "inimigo"),
        ("destinoDasSentinelas", "Destino das Sentinelas de Pedra-Poço decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "jonas",
            "perfil": "contrabandista",
            "nomePublico": "Jonas Bifronte, o caçador cortês",
            "referencia": "caçador cortês",
            "nomeReal": "Jonas Bifronte, que abre fendas de propósito",
            "identidade": "fez pacto com o que mora atrás de uma porta no fundo da Garganta do Poço: ganha passos curtos pelas fendas e, em troca, abre fendas e vende os lugares para quem paga contrato",
            "segredo": "a espada curta dele tem duas guardas, e a de trás está suja de pó de fenda",
            "termos": ["abre fendas", "pacto da porta"],
            "locais": ["pedreira", "borda da pedreira", "fenda velha", "barraca de jonas"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "abridorIdentificado",
            "pistas": [
                {"id": "espada", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "A espada curta de Jonas tem duas guardas, uma de cada lado, e a de trás está cinzenta de pó de fenda."},
                {"id": "passo", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "Jonas some atrás de uma pedra e aparece do outro lado da pedreira sem ter passado pelo meio."},
                {"id": "contratos", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Jonas sabe de cor os contratos que sumiram do livro, até o valor de cada um."},
                {"id": "bilhete", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Na barraca de Jonas, um lacre partido com o selo de duas caras, igual ao dos bilhetes da escrivã."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV na borda da Pedreira Velha do Poço, com a fenda aberta há nove dias no fundo e uma sentinela de "
        "pedra virando a cabeça devagar. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "rank_recusado"}, "efeitos": (
        {"tipo": "pista", "texto": "As sentinelas só caçam quem tem carimbo: sem rank, o protagonista passa por elas como se fosse da pedra."},
    )},
    {"se": {"marca": "rank_aceito"}, "efeitos": (
        {"tipo": "nota", "texto": "O carimbo novo na mão do protagonista chama as sentinelas como chama qualquer caçador da Guilda."},
    )},
    {"se": {"marca": "otavio_poupado"}, "efeitos": (
        {"tipo": "elenco", "id": "otavio", "nota": "chegou à pedreira sem escolta, de luva tirada, para pagar a dívida da prova"},
    )},
    {"se": {"marca": "otavio_derrubado"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "sentinela_pedra_poco", "vida": 4, "ataque": 0,
         "nota": "A Casa Remate tirou os guardas da pedreira por raiva da prova, e a fenda ficou aberta mais um dia."},
    )},
    {"se": {"relacao": ("brigida", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "brigida", "nota": "veio sem avisar a Guilda, de arco armado, porque a pedreira lembra a voz dos quinze anos"},
    )},
)

MARCAS_ATO_4 = (
    {"id": "sentinelas_desligadas", "descricao": "As Sentinelas de Pedra-Poço foram desligadas de vez.", "grupoExclusivo": "sentinelas",
     "texto": r"\b(deslig\w*|apag\w*|quebr\w*|destru\w*)\b",
     "reputacao": {"guilda": 1}, "relacoes": {"vigilia": -1}},
    {"id": "sentinela_com_guilda", "descricao": "Uma sentinela foi levada à Guilda para estudo.", "grupoExclusivo": "sentinelas",
     "texto": r"\b(lev\w*|entreg\w*)\b.{0,40}\b(guilda|estud\w*)\b",
     "reputacao": {"guilda": 2, "relento": -1}},
    {"id": "sentinelas_de_guarda", "descricao": "As sentinelas ficaram de guarda na pedreira.", "grupoExclusivo": "sentinelas",
     "texto": r"\b(deix\w*|mant\w*)\b.{0,40}\b(guarda|vigia\w*|pedreira)\b",
     "reputacao": {"relento": 1}, "relacoes": {"vigilia": 1}},
    {"id": "sentinela_acalmada", "descricao": "A Sentinela de Pedra-Poço foi superada sem ser quebrada.", "inimigoSuperado": "sentinela_pedra_poco"},
    {"id": "sentinela_quebrada", "descricao": "A Sentinela de Pedra-Poço foi quebrada.", "inimigoCaido": "sentinela_pedra_poco"},
    {"id": "jonas_desmascarado", "descricao": "Jonas Bifronte foi pego abrindo fendas de propósito.", "atorRevelado": "jonas",
     "relacoes": {"jonas": -1}},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="fendas-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: As duas caras",
    place="Feira das Fendas, nos porões de Véspera",
    objective=(
        "Nos porões de Véspera, uma feira vende nós de fenda e lugares de fendas que ainda não abriram. Descubra quem é "
        "a voz do Chamado e decida o destino de Jonas Bifronte."
    ),
    beats=(
        "A Feira das Fendas funciona nos porões de Véspera, de lanterna baixa: vende nós de fenda para lampiões, mapas de fendas que ainda não abriram e carimbos de rank pintados.",
        "Jonas Bifronte comanda a feira com a cara que ninguém vê no Relento. Ele dá passos curtos pelas fendas e aparece às costas de quem o procura.",
        "Uma mulher de capuz cinzento anda pela feira e sabe as tarefas do dia do protagonista antes de ele contar. Ela não faz sombra na parede (NPC com segredo).",
        "No fundo da feira, Jonas Bifronte espera com a espada curta e uma oferta: metade do pacto dele em troca da chave das duas portas. Pode ser enfrentado, convencido a largar o pacto, ou encurralado longe das fendas, onde ele não dá passos.",
        "O protagonista decide o destino de Jonas Bifronte: entregá-lo à Guilda, poupá-lo em troca do que ele sabe da segunda porta, ou deixá-lo fugir pela fenda.",
    ),
    span="cerca de 12 turnos",
    recommended_level=5,
    final_enemy=("jonas_bifronte", "Jonas Bifronte", 46, 15),
    final_enemy_stats=(("ataque", 6), ("dado", 6), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "perfurante")),
    markers=(
        ("feiraEncontrada", "A Feira das Fendas encontrada", "narrativo"),
        ("vozIdentificada", "Quem é a voz do Chamado descoberto", "narrativo"),
        ("jonasSuperado", "Jonas Bifronte superado", "inimigo"),
        ("destinoDeJonas", "Destino de Jonas Bifronte e do pacto decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "total"), ("ruido", "alto")),
    atores=(
        {
            "id": "vigilia",
            "perfil": "civil",
            "nomePublico": "mulher de capuz cinzento",
            "referencia": "mulher de capuz",
            "nomeReal": "Vigília, a voz do Chamado do Poço",
            "identidade": "é Inês Vigília, a primeira caçadora sem rank, que há quarenta anos se costurou no fundo da Garganta do Poço para segurar a fenda grande debaixo de Véspera; o Chamado é a voz dela treinando alguém",
            "segredo": "o capuz está vazio por dentro, e a costura do forro é a mesma das sentinelas da pedreira",
            "termos": ["voz do chamado", "primeira sem rank"],
            "locais": ["feira", "barraca de lampioes", "corredor dos poroes", "escada da feira"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "vozIdentificada",
            "pistas": [
                {"id": "capuz", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "Por baixo do capuz cinzento não há rosto, só o forro, costurado com o mesmo ponto das sentinelas da pedreira."},
                {"id": "tarefas", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "A mulher de capuz diz as três tarefas do dia do protagonista, na ordem, com a mesma voz da cabeça dele."},
                {"id": "sombra", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "Debaixo dos lampiões da feira, a mulher de capuz é a única que não faz sombra na parede."},
                {"id": "nome", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "Num mapa velho vendido na feira, a fenda grande debaixo de Véspera tem um nome escrito à mão: 'Inês, a que ficou'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V na escada da Feira das Fendas, com os lampiões de nó acesos nos porões de Véspera e o cheiro de pó "
        "de fenda. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "sentinela_com_guilda"}, "efeitos": (
        {"tipo": "pista", "texto": "A sentinela levada à Guilda tinha, por dentro, o mesmo ponto de costura de um capuz visto nos porões de Véspera."},
    )},
    {"se": {"marca": "sentinelas_desligadas"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "jonas_bifronte", "vida": 4, "ataque": 1,
         "nota": "Sem as sentinelas, a pedreira virou porta aberta para Jonas, que trouxe de lá pó de fenda para os passos."},
    )},
    {"se": {"marca": "fenda_seguida"}, "efeitos": (
        {"tipo": "elenco", "id": "vigilia", "nota": "a voz do Chamado fala mais perto agora, como se estivesse na mesma sala"},
    )},
    {"se": {"relacao": ("otavio", ">=", 1)}, "efeitos": (
        {"tipo": "elenco", "id": "otavio", "nota": "trouxe a lista dos clientes da Casa Remate que compram carimbos pintados na feira, com o nome do pai no alto"},
    )},
)

MARCAS_ATO_5 = (
    {"id": "jonas_com_guilda", "descricao": "Jonas Bifronte foi entregue à Guilda do Arremate.", "grupoExclusivo": "jonas",
     "texto": r"\b(entreg\w*|lev\w*|prend\w*)\b.{0,40}\b(guilda|brigida|posto)\b",
     "reputacao": {"guilda": 2}, "relacoes": {"jonas": -2, "brigida": 1}},
    {"id": "jonas_poupado", "descricao": "Jonas Bifronte foi poupado em troca do que sabe da segunda porta.", "grupoExclusivo": "jonas",
     "texto": r"\b(poup\w*|troca|acordo)\b",
     "reputacao": {"guilda": -1}, "relacoes": {"jonas": 1}},
    {"id": "jonas_fugiu", "descricao": "Jonas Bifronte foi deixado fugir pela fenda.", "grupoExclusivo": "jonas",
     "texto": r"\b(fug\w*|solt\w*|deix\w* (ele )?ir)\b",
     "reputacao": {"relento": -1}, "relacoes": {"jonas": 2}},
    {"id": "jonas_rendido", "descricao": "Jonas Bifronte foi superado sem morrer.", "inimigoSuperado": "jonas_bifronte"},
    {"id": "jonas_morto", "descricao": "Jonas Bifronte morreu na Feira das Fendas.", "inimigoCaido": "jonas_bifronte",
     "reputacao": {"guilda": -1}},
    {"id": "vigilia_revelada", "descricao": "O protagonista viu quem é a voz do Chamado.", "atorRevelado": "vigilia",
     "relacoes": {"vigilia": 1}},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="fendas-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: O Guardião das Duas Portas",
    place="Garganta do Poço, debaixo de Véspera",
    objective=(
        "No fundo da Garganta do Poço, o Guardião das Duas Portas segura a fenda grande debaixo de Véspera. Descubra o que fica "
        "preso atrás da segunda porta e decida o destino da segunda porta."
    ),
    beats=(
        "A Garganta do Poço abre debaixo de Véspera numa escada que desce subindo e se afasta do caminho do Nó. No fundo há um salão de pedra costurada e um corpo do tamanho de uma casa, com duas portas no peito.",
        "A primeira porta devolve: por ela saem, um de cada vez, caçadores que as fendas levaram, sem um dia a mais no rosto. A segunda porta não abre para ninguém.",
        "Um velho caçador que a primeira porta devolveu, Tomé Cardo, carrega no peito metade de uma chave com duas palhetas e chama a voz do Chamado de 'Inês'. A voz, de dentro do Guardião, diz pela primeira vez que está cansada.",
        "O Guardião das Duas Portas acorda quando a segunda porta range. Pode ser enfrentado, convencido pela voz de Vigília a abrir caminho, ou parado com a chave das duas portas.",
        "O protagonista decide o destino da segunda porta: abri-la e devolver Vigília e os presos, soltando junto o que mora lá; fechar as duas portas para sempre, com Vigília sozinha lá dentro; ou levar a chave e dividir a vigília com ela.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=6,
    final_enemy=("guardiao_duas_portas", "Guardião das Duas Portas", 56, 16),
    final_enemy_stats=(("ataque", 7), ("dado", 8), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "necrotico"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("pocoDescido", "O fundo da Garganta do Poço alcançado", "narrativo"),
        ("segundaPortaEntendida", "O que fica preso atrás da segunda porta descoberto", "narrativo"),
        ("guardiaoSuperado", "Guardião das Duas Portas superado", "inimigo"),
        ("destinoDaSegundaPorta", "Destino da segunda porta do Guardião decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "parcial")),
    abertura=(
        "Abra o Ato VI na escada da Garganta do Poço, que desce subindo, com o Guardião das Duas Portas de olhos fechados no "
        "fundo e a primeira porta se abrindo para devolver alguém. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "O Guardião das Duas Portas chega mais forte: "

ENTRADA_ATO_6 = (
    {"se": {"marca": "jonas_fugiu"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "guardiao_duas_portas", "vida": 6, "ataque": 1,
         "nota": _ESCALA + "Jonas fugiu pela fenda até o fundo da Garganta do Poço e deu o resto do pacto à segunda porta."},)},
    {"se": {"marca": "jonas_morto"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "guardiao_duas_portas", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "o pacto de Jonas, sem dono, voltou para trás da segunda porta."},)},
    {"se": {"marca": "sentinela_quebrada"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "guardiao_duas_portas", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "a pedra da sentinela quebrada voltou para o corpo dele."},)},
    {"se": {"marca": "jonas_poupado"}, "efeitos": (
        {"tipo": "pista", "texto": "Jonas contou o que sabe: a segunda porta só abre com as duas metades da chave, e a outra metade voltou pela primeira porta, no peito de alguém."},
    )},
    {"se": {"marca": "jonas_com_guilda"}, "efeitos": (
        {"tipo": "elenco", "id": "brigida", "nota": "desce a escada do Poço com a Guilda atrás dela, de arco armado, esperando o sinal do protagonista"},
    )},
    # Sem carimbo e sem pacto solto, o Guardião reconhece um dos seus: a luta pode acabar na palavra.
    {"se": {"todas": ({"marca": "rank_recusado"}, {"nenhuma": ({"marca": "jonas_fugiu"},)})}, "efeitos": (
        {"tipo": "nota", "texto": "O Guardião não ataca primeiro quem não tem carimbo: falado com calma, com a voz de Vigília junto, ele abre caminho sem luta (Persuasão)."},
        {"tipo": "elenco", "id": "vigilia", "nota": "fala de dentro do Guardião, com o rosto costurado na madeira da segunda porta"},
    )},
    {"se": {"relacao": ("otavio", ">=", 1)}, "efeitos": (
        {"tipo": "elenco", "id": "otavio", "nota": "segura a escada para quem volta pela primeira porta, de mão nua, sem carimbo pintado"},
    )},
)

MARCAS_ATO_6 = (
    {"id": "chave_levada", "descricao": "O protagonista levou a chave e dividiu a vigília com Vigília.", "grupoExclusivo": "segunda_porta",
     "texto": r"\b(lev\w* a chave|divid\w*|revez\w*|junto com ela)\b",
     "reputacao": {"guilda": -1, "relento": 1}, "relacoes": {"vigilia": 3}},
    {"id": "portas_fechadas", "descricao": "As duas portas foram fechadas para sempre, com Vigília lá dentro.", "grupoExclusivo": "segunda_porta",
     "texto": r"\b(fech\w*|sel\w*|lacr\w*|tranc\w*)\b",
     "reputacao": {"guilda": 2}, "relacoes": {"vigilia": -2}},
    {"id": "porta_aberta", "descricao": "A segunda porta foi aberta: Vigília e os presos voltaram, e o que mora lá saiu junto.", "grupoExclusivo": "segunda_porta",
     "texto": r"\b(abr\w*|solt\w*|liber\w*|devolv\w*)\b",
     "reputacao": {"relento": -1}, "relacoes": {"vigilia": 2, "brigida": 1}},
    {"id": "guardiao_convencido", "descricao": "O Guardião das Duas Portas foi superado sem ser derrubado.", "inimigoSuperado": "guardiao_duas_portas"},
    {"id": "guardiao_derrubado", "descricao": "O Guardião das Duas Portas foi derrubado.", "inimigoCaido": "guardiao_duas_portas",
     "relacoes": {"vigilia": -1}},
)

FENDAS = Saga(
    id=SAGA_ID,
    arco_origem=("A27", "J04"),
    titulo=_TITULO,
    genero="Caçada de fendas e ascensão",
    premissa=(
        "No Relento de Véspera abrem-se fendas pequenas, e a Guilda do Arremate vende o fechamento de cada uma por rank. "
        "Na sua mão o carimbo de fenda não pega, e no Posto você vira 'o sem rank'. Uma voz sem rosto passa a dar tarefas todos os dias. Você fecha "
        "fendas que só você vê e vai decidir o que fazer com a voz quando ela, enfim, mostrar o rosto."
    ),
    lore=LORE,
    atos=(
        Ato(1, "O caçador sem rank", "Apresentar o Relento, a Guilda e o Chamado.",
            "O carimbo de fenda não pega na sua mão, e uma voz passa a dar tarefas.",
            "Alguém registra as fendas antes de elas abrirem, e só você vê algumas delas.",
            "A Guilda do Arremate anota um caçador sem rank no livro, e as fendas do Relento abrem mais perto dele.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1),
        Ato(2, "A rua que late", "Dar ao protagonista uma mentora e um rival.",
            "Uma rua inteira vira soleira para outros lugares, e os cães de lá não latem para você.",
            "O herdeiro da Casa Remate também é sem rank, e a família pinta o carimbo na mão dele.",
            "A Rua das Soleiras é fechada, e a Casa Remate passa a querer o sem rank por perto.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2, elenco=("brigida",)),
        Ato(3, "A prova de rank", "Pôr o rank em jogo.",
            "A Guilda quer medir você de novo, e o herdeiro rival entra na mesma prova.",
            "A examinadora já escutou o Chamado, e a Guilda calou a voz com um carimbo.",
            "O Campo de Prova fecha por um dia, e o Relento inteiro fala do sem rank.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3, elenco=("brigida",)),
        Ato(4, "A pedreira que acorda", "Revelar quem abre as fendas.",
            "Estátuas sem rosto acordaram numa pedreira e caçam quem tem carimbo.",
            "Um caçador querido abre fendas de propósito, por um pacto com o fundo da Garganta do Poço.",
            "A Pedreira Velha fica em silêncio, e os contratos de fenda caem pela metade no Relento.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4),
        Ato(5, "As duas caras", "Mostrar o rosto da voz.",
            "Uma feira nos porões vende fendas que ainda não abriram, e uma mulher de capuz sabe as suas tarefas.",
            "A voz do Chamado é a primeira caçadora sem rank, costurada no fundo da Garganta do Poço.",
            "A Feira das Fendas fecha, e a escada da Garganta do Poço aparece onde não havia escada.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5, elenco=("brigida",)),
        Ato(6, "O Guardião das Duas Portas", "Clímax e decisão moral.",
            "No fundo da Garganta do Poço, um corpo do tamanho de uma casa tem duas portas no peito.",
            "Atrás da segunda porta estão o corpo de Vigília e a coisa que prometeu rank a Jonas.",
            "O Relento sente o destino da segunda porta, e o Chamado do dia seguinte muda de voz ou de silêncio.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="D",
)
