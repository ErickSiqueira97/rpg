"""Saga 12 — A Companhia que Bebe a Terra (Plano de melhoria de 15/12, item 1c). Rank A, níveis 11 a 14.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
a corporação que bombeia a vida do chão e deixa a terra morta, um bando que a sabota e um aliado que lembra de uma
vida que não viveu, até descobrir que é uma cópia feita pela própria corporação (arco J02); e o último verão de um
bando de foras da lei, o líder que sempre promete "só mais um serviço" e acaba vendendo os seus para se salvar
(arco J15). Teste do disfarce: não há reator, nem cidade em pratos, nem soldado de elite de cabelo claro, nem espada
enorme, nem cavalo, nem faroeste, nem cidade grande de crime. Aqui a terra é o Cinzário, a vida bombeada é a seiva,
o bando é de carvoeiros e o eco do herói sai de um tanque.

Fio com outras sagas: o acordo que Bento Fuligem fez em Os Quatro Mestres Antes do Ocaso (as chaminés do Cinzário
que nunca apagam) era pago com seiva da Companhia, e o que o personagem decidiu sobre ele muda o Ato 1.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "companhia-que-bebe-a-terra"
_MESTRES = "quatro-mestres-antes-do-ocaso"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- O Cinzário nem sempre foi cinza. Embaixo dele corre a seiva, a vida da terra. Há cinquenta anos a Companhia da Seiva, do Diretor Hilário Fornalha, bombeia essa seiva com bombas do tamanho de casas e a vende aos outros mundos como combustível. Onde a bomba bebe, a terra vira cinza.
- O Bando do Carvoeiro, de Dutra Carvoeiro, rouba trens e explode bombas da Companhia há quinze anos. É o último verão do bando: a Companhia comprou a lei, e Dutra repete que só falta mais um serviço para todos se aposentarem.
- Elói Rescaldo, o mais forte do bando, lembra de uma infância numa aldeia verde que nunca existiu. Ele é um Segundo: a Companhia faz trabalhadores de seiva em tanques e põe neles a memória de um morto. O Elói verdadeiro morreu na mina de Carvoal há vinte anos. Este Elói é o terceiro Segundo feito dele, e fugiu. Corre seiva nas veias dele, não sangue.
- Os mineiros que ficam tempo demais perto das bombas viram Mineiros Cinzentos: voltam ao turno sozinhos, mesmo mortos, porque a seiva no ar os chama.
- Marta Brasido quer sair do bando. Tem um filho trabalhando na mina de Carvoal e pagou o capataz com dinheiro do bando para tirá-lo de lá.
- Dutra vendeu o bando: em troca de perdão para si, prometeu entregar Elói ao Diretor, porque a Companhia quer a memória do Elói verdadeiro, a única que sabe onde fica o veio mais fundo da seiva.
- O Diretor guarda essa memória numa medalha de bronze, a Medalha de Memória Alheia, tirada do Elói verdadeiro quando ele morreu.
- A maior bomba é a Draga-Mãe, do tamanho de um bairro. Nenhum final é limpo: parar a Draga de uma vez afunda o chão do Cinzário e mata quem mora em cima; desligá-la devagar leva um ano, e a Companhia tem um ano para se reerguer; virá-la ao contrário devolve a seiva à terra, mas consome todos os Segundos, Elói junto.
"""

ELENCO = (
    ("eloi", {"nome": "Elói Rescaldo", "papel": "o mais forte do bando, que lembra de uma vida que não viveu", "grupo": "bando"}),
    ("dutra", {"nome": "Dutra Carvoeiro", "papel": "líder do bando", "grupo": "bando"}),
    ("marta", {"nome": "Marta Brasido", "papel": "atiradora do bando, que quer sair", "grupo": "bando"}),
    ("hilario", {"nome": "Diretor Hilário Fornalha", "papel": "diretor da Companhia da Seiva", "grupo": "companhia"}),
)

GRUPOS = (
    ("bando", "o Bando do Carvoeiro"),
    ("mineiros", "os mineiros do Cinzário"),
    ("companhia", "a Companhia da Seiva"),
)

_TITULO = "A Companhia que Bebe a Terra"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="seiva-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: Mais um serviço",
    place="Estação do Ramal Cinza, no Cinzário",
    objective=(
        "Na Estação do Ramal Cinza, o Bando do Carvoeiro quer explodir uma Bomba de Seiva no último serviço antes de se aposentar. Arme a carga com eles. Elói, o mais forte, lembra de uma aldeia verde que ninguém viu."
    ),
    beats=(
        "A Estação do Ramal Cinza é uma plataforma de ferro no meio de um campo de cinza. No fim dela, uma Bomba de Seiva do tamanho de uma casa bebe a terra com um barulho de coração cansado. Em volta, até onde se vê, o chão é cinza.",
        "Dutra Carvoeiro, o líder do bando, explica o plano em cima de um caixote: é o último serviço antes de todos se aposentarem. Os carvoeiros riem; já ouviram isso antes.",
        "Elói Rescaldo, o mais forte do bando, fala de uma aldeia verde onde cresceu, com rio e pomar. Ninguém no Cinzário nunca viu uma aldeia verde. Quando sua, ele coça atrás da orelha e puxa o cabelo para cobrir o lugar.",
        "Quando a carga é armada, a Bomba de Seiva acorda: braços de ferro, mangueiras e um bico que bebe tudo o que toca. Pode ser enfrentada, desligada pela válvula do alto, ou afogada na própria seiva fechando a saída do tanque.",
        "O protagonista decide o destino da bomba da estação: explodir a bomba como o bando quer, desligar a bomba devagar para a terra em volta não afundar, ou roubar a seiva do tanque para vender.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=11,
    final_enemy=("bomba_de_seiva", "Bomba de Seiva", 98, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "contundente"),
                       ("resistencias", ("perfurante",))),
    markers=(
        ("estacaoAlcancada", "A Estação do Ramal Cinza alcançada", "narrativo"),
        ("memoriaDeEloi", "O que há de errado com Elói descoberto", "narrativo"),
        ("bombaSuperada", "Bomba de Seiva superada", "inimigo"),
        ("destinoDaBomba", "Destino da bomba da estação decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "eloi",
            "perfil": "guarda",
            "nomePublico": "Elói Rescaldo, o mais forte do bando",
            "referencia": "Elói do bando",
            "nomeReal": "Elói, que lembra de uma vida que não viveu",
            "identidade": "lembra de uma infância numa aldeia verde que nunca existiu; no corte do pescoço dele escorre seiva em vez de sangue, e ele não sabe por quê",
            "segredo": "tem atrás da orelha um número pequeno, gravado a ferro, igual aos números pintados nos tanques da Companhia",
            "termos": ["vida que nao viveu", "seiva em vez de sangue"],
            "locais": ["plataforma da estacao", "estacao do ramal cinza", "caixa d'agua", "vagao parado"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "memoriaDeEloi",
            "pistas": [
                {"id": "corte", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "Num corte velho no pescoço de Elói escorre um fio verde e grosso, que cheira a terra molhada."},
                {"id": "numero", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "Atrás da orelha de Elói, um número pequeno gravado a ferro: 3. Os tanques da Companhia têm números pintados do mesmo jeito."},
                {"id": "aldeia", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "Elói descreve o pomar da aldeia dele com detalhe, mas não sabe dizer o nome da própria mãe."},
                {"id": "bomba", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "Toda vez que a Bomba de Seiva bate, Elói pisca junto, no mesmo ritmo, sem perceber."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I na plataforma da Estação do Ramal Cinza, ao entardecer, com a Bomba de Seiva batendo no fim dos "
        "trilhos e Dutra Carvoeiro em cima de um caixote explicando o último serviço. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = (
    {"se": {"outraSaga": (_MESTRES, "bento_com_acordo")}, "efeitos": (
        {"tipo": "pista", "texto": "Você deixou Bento Fuligem manter o acordo das chaminés: reconhece no cheiro da seiva a fumaça que nunca apaga na Torre da Brasa."},
    )},
    {"se": {"outraSaga": (_MESTRES, "bento_perdoado")}, "efeitos": (
        {"tipo": "nota", "texto": "Desde que Bento Fuligem rompeu o acordo, as chaminés do Cinzário falham, e a Companhia bombeia mais fundo para compensar."},
    )},
)

MARCAS_ATO_1 = (
    {"id": "seiva_roubada", "descricao": "Você roubou a seiva do tanque para vender.", "grupoExclusivo": "bomba",
     "texto": r"\b(roub\w*|vend\w*)\b",
     "reputacao": {"bando": 1, "mineiros": -1}, "relacoes": {"dutra": 1}},
    {"id": "bomba_desligada", "descricao": "A bomba da estação foi desligada devagar.", "grupoExclusivo": "bomba",
     "texto": r"\b(deslig\w*|devagar|aos poucos)\b",
     "reputacao": {"mineiros": 1, "bando": -1}, "relacoes": {"eloi": 1, "dutra": -1}},
    {"id": "bomba_explodida", "descricao": "A bomba da estação foi explodida, como o bando queria.", "grupoExclusivo": "bomba",
     "texto": r"\b(explod\w*|detona\w*|arrebent\w*)\b",
     "reputacao": {"bando": 2, "companhia": -1}, "relacoes": {"dutra": 2}},
    {"id": "bomba_contida", "descricao": "A Bomba de Seiva foi superada sem ser destruída.", "inimigoSuperado": "bomba_de_seiva"},
    {"id": "bomba_destruida", "descricao": "A Bomba de Seiva foi destruída na luta.", "inimigoCaido": "bomba_de_seiva"},
    {"id": "eloi_revelado", "descricao": "Elói contou que tem seiva nas veias e memória de uma aldeia que não existe.", "atorRevelado": "eloi",
     "relacoes": {"eloi": 2}},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="seiva-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: Os mineiros cinzentos",
    place="Vila de Carvoal, nas minas do Cinzário",
    objective=(
        "O bando se esconde em Carvoal, onde o apito do turno toca de hora em hora e mineiros mortos descem sozinhos para a mina. Marta Brasido some toda noite rua abaixo. Vá atrás dela sem que ela veja."
    ),
    beats=(
        "A Vila de Carvoal é uma rua de casas de tábua na boca de uma mina, perto de três bombas da Companhia. O apito do turno toca de hora em hora, mesmo quando não há ninguém para trabalhar.",
        "À noite, homens cinzentos de picareta no ombro saem das casas e descem para a mina em fila. São os Mineiros Cinzentos, que ficaram tempo demais perto das bombas.",
        "Marta Brasido, a melhor atiradora do bando, desce a rua toda noite até o escritório do capataz e volta antes de amanhecer. Ao voltar, bate a mão no bolso do colete, como quem confere que ainda está ali.",
        "Na boca da mina, o maior dos Mineiros Cinzentos, um capataz morto que ainda grita ordens, barra a entrada. Pode ser enfrentado, mandado para casa com o apito de fim de turno, ou afastado com a luz das lanternas de óleo.",
        "O protagonista decide o destino dos mineiros de Carvoal: tirar os mineiros vivos da vila agora, deixar a vila como está para não chamar a Companhia, ou fechar a mina com fogo para os mortos pararem de descer.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=12,
    final_enemy=("mineiro_cinzento", "Mineiro Cinzento", 104, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 8), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "necrotico"),
                       ("resistencias", ("necrotico",))),
    markers=(
        ("carvoalAlcancada", "A Vila de Carvoal alcançada", "narrativo"),
        ("escolhaDeMarta", "O que Marta esconde do bando descoberto", "narrativo"),
        ("mineiroSuperado", "Mineiro Cinzento superado", "inimigo"),
        ("destinoDosMineiros", "Destino dos mineiros de Carvoal decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "marta",
            "perfil": "contrabandista",
            "nomePublico": "Marta Brasido, a atiradora do bando",
            "referencia": "atiradora Marta",
            "nomeReal": "Marta, que pagou o capataz com o dinheiro do bando",
            "identidade": "tem um filho trabalhando na mina de Carvoal e pagou o capataz com o dinheiro do bando para tirá-lo de lá antes que ele vire cinzento; quer sair do bando com o menino",
            "segredo": "guarda no colete um recibo do capataz, com o valor exato que sumiu do cofre do bando",
            "termos": ["filho na mina", "dinheiro do bando"],
            "locais": ["escritorio do capataz", "vila de carvoal", "boca da mina", "rua das tabuas"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "escolhaDeMarta",
            "pistas": [
                {"id": "recibo", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "No colete de Marta, um recibo assinado pelo capataz de Carvoal, com o mesmo valor que sumiu do cofre do bando."},
                {"id": "menino", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "Quando a fila de mineiros passa, Marta procura um rosto pequeno entre eles e respira quando não acha."},
                {"id": "sair", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "Marta pergunta, como quem não quer nada, quanto custa uma passagem de trem para fora do Cinzário."},
                {"id": "capataz", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "Na porta do escritório do capataz, marcas de bota do tamanho das de Marta, de ontem e de anteontem."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II na rua de tábuas da Vila de Carvoal, à noite, com o apito do turno tocando sem ninguém e a fila "
        "de mineiros cinzentos descendo para a mina. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "eloi_revelado"}, "efeitos": (
        {"tipo": "elenco", "id": "eloi", "nota": "anda colado ao protagonista e evita chegar perto das bombas, com medo do que sente quando elas batem"},
    )},
    {"se": {"marca": "bomba_explodida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "mineiro_cinzento", "vida": 4, "ataque": 0,
         "nota": "A explosão no Ramal Cinza soltou seiva no ar, e os mineiros mortos de Carvoal ficaram mais fortes."},
    )},
    {"se": {"marca": "bomba_desligada"}, "efeitos": (
        {"tipo": "nota", "texto": "A notícia da bomba desligada devagar chegou antes do bando: os mineiros vivos de Carvoal abrem a porta para o protagonista."},
    )},
    {"se": {"marca": "seiva_roubada"}, "efeitos": (
        {"tipo": "elenco", "id": "dutra", "nota": "contou o dinheiro da seiva roubada duas vezes e já fala no próximo serviço"},
    )},
)

MARCAS_ATO_2 = (
    {"id": "mina_queimada", "descricao": "A mina de Carvoal foi fechada com fogo.", "grupoExclusivo": "mineiros",
     "texto": r"\b(fog\w*|queim\w*|incendi\w*)\b",
     "reputacao": {"mineiros": -1, "companhia": -1}, "relacoes": {"marta": -1}},
    {"id": "vila_deixada", "descricao": "A vila ficou como estava, para não chamar a Companhia.", "grupoExclusivo": "mineiros",
     "texto": r"\b(deix\w*|como est\w*|sil[eê]nci\w*)\b",
     "reputacao": {"mineiros": -1}, "relacoes": {"dutra": 1}},
    {"id": "mineiros_tirados", "descricao": "Os mineiros vivos foram tirados da vila.", "grupoExclusivo": "mineiros",
     "texto": r"\b(tir\w*|resgat\w*|lev\w*)\b",
     "reputacao": {"mineiros": 2}, "relacoes": {"marta": 2}},
    {"id": "mineiro_mandado_pra_casa", "descricao": "O Mineiro Cinzento foi superado sem ser desfeito.", "inimigoSuperado": "mineiro_cinzento",
     "reputacao": {"mineiros": 1}},
    {"id": "mineiro_desfeito", "descricao": "O Mineiro Cinzento foi desfeito.", "inimigoCaido": "mineiro_cinzento"},
    {"id": "marta_revelada", "descricao": "Marta contou do filho na mina e do dinheiro do bando.", "atorRevelado": "marta",
     "relacoes": {"marta": 1}},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="seiva-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: O trem da Companhia",
    place="Ferrovia da Seiva, nos campos de cinza do Cinzário",
    objective=(
        "O trem blindado da Companhia passa uma vez por semana, de janelas pintadas de preto, e Dutra quer os tanques dele. Pule no trem em movimento com o bando. A maquinista só pede que ninguém abra o vagão do meio."
    ),
    beats=(
        "A Ferrovia da Seiva corta os campos de cinza do Cinzário em linha reta. O trem blindado da Companhia passa uma vez por semana, com tanques fechados e janelas pintadas de preto.",
        "O bando sobe no trem em movimento. Dutra quer os tanques de seiva, 'o serviço que aposenta todo mundo'.",
        "A maquinista do trem, de luvas de couro até o cotovelo, não parece surpresa com o assalto e pede só que ninguém abra o vagão do meio. Quando alguém se aproxima dele, ela fecha a mão enluvada como quem amassa um papel.",
        "No teto dos vagões corre o Cão de Fornalha, cão de guarda da Companhia alimentado com carvão vivo, de boca acesa. Pode ser enfrentado, jogado do trem numa curva, ou distraído com a pá de carvão da locomotiva.",
        "O protagonista decide o destino do trem da Companhia: descarrilar o trem inteiro, soltar o vagão do meio e deixar o resto seguir, ou deixar o trem seguir escondido nele até a Companhia.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=12,
    final_enemy=("cao_de_fornalha", "Cão de Fornalha", 110, 18),
    final_enemy_stats=(("ataque", 9), ("dado", 8), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "fogo")),
    markers=(
        ("tremAlcancado", "O trem da Companhia alcançado", "narrativo"),
        ("cargaDescoberta", "O que o trem leva de verdade descoberto", "narrativo"),
        ("caoSuperado", "Cão de Fornalha superado", "inimigo"),
        ("destinoDoTrem", "Destino do trem da Companhia decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "nenhuma"), ("ruido", "alto")),
    atores=(
        {
            "id": "maquinista",
            "perfil": "civil",
            "nomePublico": "a maquinista de luvas compridas",
            "referencia": "maquinista do trem",
            "nomeReal": "Quitéria Trilho, que sabe dos Segundos",
            "identidade": "sabe que o vagão do meio não leva seiva, mas Segundos dormindo em tanques, cópias de gente morta feitas pela Companhia; um deles tem o rosto de Elói",
            "segredo": "tem a lista de carga do vagão do meio dobrada na luva: números de tanque e nomes de mortos, e o número 4 com o nome Elói Rescaldo",
            "termos": ["segundos nos tanques", "outro eloi"],
            "locais": ["cabine da locomotiva", "ferrovia da seiva", "vagao do meio", "teto dos vagoes"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "cargaDescoberta",
            "pistas": [
                {"id": "lista", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "Na luva da maquinista, uma lista de carga: números de tanque e nomes de gente, e na linha 4, 'Elói Rescaldo'."},
                {"id": "vagao", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "O vagão do meio tem respiradouros, como se o que vai dentro precisasse de ar."},
                {"id": "pedido", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "A maquinista diz que já carregou 'gente que dorme' antes e que não quer carregar mais."},
                {"id": "batida", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "Encostando a orelha na parede do vagão do meio, ouve-se uma batida lenta, no mesmo ritmo das bombas."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III com o bando correndo ao lado do trem blindado da Companhia nos campos de cinza, a locomotiva "
        "soltando fumaça e o Cão de Fornalha latindo fogo no teto. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "marta_revelada"}, "efeitos": (
        {"tipo": "elenco", "id": "marta", "nota": "subiu no trem pensando no filho: este é o último serviço dela, de verdade"},
    )},
    {"se": {"marca": "mineiros_tirados"}, "efeitos": (
        {"tipo": "pista", "texto": "Um mineiro tirado de Carvoal contou que a Companhia leva 'gente que dorme' no trem da semana."},
    )},
    {"se": {"marca": "mina_queimada"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "cao_de_fornalha", "vida": 4, "ataque": 1,
         "nota": "A Companhia soube do fogo em Carvoal e alimentou o Cão de Fornalha com o carvão da mina queimada."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "trem_descarrilado", "descricao": "O trem da Companhia foi descarrilado inteiro.", "grupoExclusivo": "trem",
     "texto": r"\b(descarril\w*|tomb\w*|virar o trem)\b",
     "reputacao": {"bando": 1, "companhia": -2}, "relacoes": {"dutra": 1}},
    {"id": "vagao_solto", "descricao": "O vagão do meio foi solto, e o resto do trem seguiu.", "grupoExclusivo": "trem",
     "texto": r"\b(solt\w*|desengat\w*|separ\w*)\b",
     "reputacao": {"mineiros": 1}, "relacoes": {"eloi": 2, "dutra": -1}},
    {"id": "trem_seguido", "descricao": "Você seguiu escondido no trem até a Companhia.", "grupoExclusivo": "trem",
     "texto": r"\b(escond\w*|segu\w*)\b",
     "reputacao": {"companhia": 1}, "relacoes": {"eloi": 1}},
    {"id": "cao_jogado_do_trem", "descricao": "O Cão de Fornalha foi superado sem morrer.", "inimigoSuperado": "cao_de_fornalha"},
    {"id": "cao_morto", "descricao": "O Cão de Fornalha morreu no teto do trem.", "inimigoCaido": "cao_de_fornalha"},
    {"id": "maquinista_contou", "descricao": "A maquinista contou que o trem leva Segundos, e um deles é Elói.", "atorRevelado": "maquinista",
     "relacoes": {"eloi": 1}},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="seiva-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: A traição do Carvoeiro",
    place="Acampamento do bando no Morro do Fole, no Cinzário",
    objective=(
        "Antes de o dinheiro sair do baú, as lanternas da Companhia cercam o Morro do Fole: alguém do bando entregou o acampamento. Proteja o baú. O carvoeiro novo cutuca a fogueira e não levanta os olhos."
    ),
    beats=(
        "O Morro do Fole é um morro de escória com cavernas de forno velho, onde o bando acampa há quinze anos. Hoje é dia de dividir o dinheiro do último serviço.",
        "Antes de o dinheiro sair do baú, as lanternas da Companhia acendem em volta do morro. Alguém disse onde o bando estava.",
        "Um carvoeiro novo, que entrou no bando este ano e só faz cuidar da fogueira, viu Dutra descer o morro sozinho três noites atrás. Ele cutuca a fogueira com um graveto e não olha para Dutra nenhuma vez.",
        "Dutra Carvoeiro saca a besta pesada e diz que vai abrir caminho. Pode ser enfrentado, convencido pelo que ainda resta do bando, ou desarmado quando a corda da besta, que ele nunca troca, arrebentar.",
        "O protagonista decide o destino de Dutra Carvoeiro: perdoar o líder, expulsá-lo do bando, ou entregá-lo à justiça dos mineiros.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=13,
    final_enemy=("dutra_carvoeiro", "Dutra Carvoeiro", 116, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "perfurante")),
    markers=(
        ("acampamentoAlcancado", "O acampamento do Morro do Fole alcançado", "narrativo"),
        ("traidorDescoberto", "Quem entregou o acampamento descoberto", "narrativo"),
        ("dutraSuperado", "Dutra Carvoeiro superado", "inimigo"),
        ("destinoDeDutra", "Destino de Dutra Carvoeiro decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "carvoeiro_novo",
            "perfil": "civil",
            "nomePublico": "carvoeiro novo que cuida da fogueira",
            "referencia": "carvoeiro da fogueira",
            "nomeReal": "Tonho Faísca, que viu Dutra com a Companhia",
            "identidade": "viu Dutra descer o morro sozinho três noites atrás e apertar a mão de um homem de casaco da Companhia; Dutra vendeu Elói ao Diretor em troca de perdão para si",
            "segredo": "achou na fogueira um papel meio queimado com o selo da Companhia: 'perdão ao portador, em troca do Segundo número 3'",
            "termos": ["dutra vendeu", "segundo numero 3"],
            "locais": ["fogueira do bando", "morro do fole", "caverna do bau", "trilha de escoria"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "traidorDescoberto",
            "pistas": [
                {"id": "papel", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "Na cinza da fogueira, um papel meio queimado com o selo da Companhia: 'perdão ao portador, em troca do Segundo número 3'."},
                {"id": "olhar", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "O carvoeiro da fogueira olha para Dutra e desvia na hora, toda vez que as lanternas da Companhia piscam lá embaixo."},
                {"id": "noite", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "O carvoeiro novo diz que 'o chefe saiu para caçar' três noites atrás, e que voltou sem bicho nenhum."},
                {"id": "trilha", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "Na trilha de escória, pegadas de bota de Dutra descendo e, no pé do morro, marcas de cavalo ferrado da Companhia."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV no acampamento do Morro do Fole, com o baú do dinheiro aberto, a fogueira acesa e as lanternas "
        "da Companhia acendendo uma a uma em volta do morro. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "maquinista_contou"}, "efeitos": (
        {"tipo": "pista", "texto": "A lista do trem tinha o número 4 com o nome de Elói: se há um quarto, o Elói do bando é o terceiro, e alguém sabe disso."},
    )},
    {"se": {"marca": "vagao_solto"}, "efeitos": (
        {"tipo": "elenco", "id": "eloi", "nota": "viu o próprio rosto dormindo num tanque do vagão solto e não dorme desde então"},
    )},
    {"se": {"marca": "trem_descarrilado"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "dutra_carvoeiro", "vida": 4, "ataque": 0,
         "nota": "Com o trem descarrilado, a Companhia pagou a Dutra adiantado, e ele trocou a besta velha por uma nova."},
    )},
    {"se": {"relacao": ("dutra", ">=", 3)}, "efeitos": (
        {"tipo": "elenco", "id": "dutra", "nota": "olha para o protagonista como quem pede para não ser obrigado a escolher"},
    )},
)

MARCAS_ATO_4 = (
    {"id": "dutra_entregue", "descricao": "Dutra foi entregue à justiça dos mineiros.", "grupoExclusivo": "dutra",
     "texto": r"\b(entreg\w*|julg\w*|justi\w*)\b",
     "reputacao": {"mineiros": 2, "bando": -1}, "relacoes": {"dutra": -3, "marta": 1}},
    {"id": "dutra_expulso", "descricao": "Dutra foi expulso do bando.", "grupoExclusivo": "dutra",
     "texto": r"\b(expuls\w*|bani\w*|mand\w* embora)\b",
     "reputacao": {"bando": 1}, "relacoes": {"dutra": -1, "eloi": 1}},
    {"id": "dutra_perdoado", "descricao": "Dutra foi perdoado e continua líder do bando.", "grupoExclusivo": "dutra",
     "texto": r"\b(perdo\w*|desculp\w*)\b",
     "reputacao": {"bando": 1, "mineiros": -1}, "relacoes": {"dutra": 2, "eloi": -1}},
    {"id": "dutra_desarmado", "descricao": "Dutra foi superado sem cair.", "inimigoSuperado": "dutra_carvoeiro"},
    {"id": "dutra_caido", "descricao": "Dutra caiu no Morro do Fole.", "inimigoCaido": "dutra_carvoeiro",
     "reputacao": {"bando": -2}, "relacoes": {"marta": -1}},
    {"id": "tonho_contou", "descricao": "O carvoeiro novo contou que Dutra vendeu Elói à Companhia.", "atorRevelado": "carvoeiro_novo",
     "relacoes": {"eloi": 1, "dutra": -1}},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="seiva-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: O Segundo Elói",
    place="Sala dos Tanques, embaixo da sede da Companhia, no Cinzário",
    objective=(
        "Entre com Elói na Sala dos Tanques, embaixo da sede da Companhia, onde cada tanque de seiva guarda alguém dormindo. O de número 4 está aberto e vazio. Quem saiu dali tem o rosto de Elói."
    ),
    beats=(
        "A Sala dos Tanques é um porão do tamanho de uma igreja, embaixo da sede da Companhia. Fileiras de tanques de vidro cheios de seiva verde, e dentro de cada um alguém dormindo, de olhos fechados.",
        "No meio da sala, um tanque aberto e vazio, com o número 4. Pegadas molhadas saem dele.",
        "Uma enfermeira da Companhia mede a seiva dos tanques com uma régua de latão e chama cada Segundo pelo nome do morto que ele copia. Quando vê Elói, leva a mão ao bolso do avental e a deixa lá.",
        "O Segundo Elói, número 4, tem o rosto, a voz e o golpe de Elói, e diz que é ele o verdadeiro. Pode ser enfrentado, convencido pelo próprio Elói, ou devolvido ao sono fechando a válvula do tanque dele.",
        "O protagonista decide o destino dos tanques: despertar todos os Segundos, desligar os tanques de uma vez, ou deixar os Segundos dormindo.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=13,
    final_enemy=("segundo_eloi", "O Segundo Elói", 122, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 12), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "cortante")),
    markers=(
        ("salaDosTanquesAlcancada", "A Sala dos Tanques alcançada", "narrativo"),
        ("eloiVerdadeiro", "Quem foi o Elói verdadeiro descoberto", "narrativo"),
        ("segundoSuperado", "O Segundo Elói superado", "inimigo"),
        ("destinoDosTanques", "Destino dos tanques de Segundos decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "baixo")),
    atores=(
        {
            "id": "enfermeira",
            "perfil": "civil",
            "nomePublico": "enfermeira da régua de latão",
            "referencia": "enfermeira dos tanques",
            "nomeReal": "Irene Mangueira, que conheceu o Elói verdadeiro",
            "identidade": "foi noiva do Elói verdadeiro, mineiro morto na mina de Carvoal há vinte anos; o Diretor tirou dele a memória e a guarda numa medalha de bronze, e ela cuida dos Segundos para ficar perto do que sobrou dele",
            "segredo": "carrega no bolso um retrato do Elói verdadeiro numa aldeia verde, com rio e pomar, a mesma que o Elói do bando descreve",
            "termos": ["eloi verdadeiro", "medalha de bronze"],
            "locais": ["mesa da enfermeira", "sala dos tanques", "corredor de vidro", "tanque aberto"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "eloiVerdadeiro",
            "pistas": [
                {"id": "retrato", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "No bolso da enfermeira, um retrato velho: um rapaz com o rosto de Elói, numa aldeia verde, com rio e pomar."},
                {"id": "nome", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "A enfermeira chama todos os Segundos pelo nome do morto, menos os de Elói: esses ela chama de 'meu bem'."},
                {"id": "medalha", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "A enfermeira diz que 'o Diretor guarda o resto dele no peito, numa medalha', e se arrepende de ter dito."},
                {"id": "ficha", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "Na mesa da enfermeira, a ficha do tanque 1: 'Elói Rescaldo, mineiro, morto em Carvoal. Memória retirada: veio fundo'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V na escada que desce para a Sala dos Tanques, com as fileiras de vidro verde brilhando no escuro e "
        "o tanque número 4 aberto e vazio no meio da sala. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "tonho_contou"}, "efeitos": (
        {"tipo": "elenco", "id": "eloi", "nota": "desceu para os tanques sabendo que foi vendido, decidido a ver de onde veio"},
    )},
    {"se": {"marca": "dutra_perdoado"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "segundo_eloi", "vida": 6, "ataque": 1,
         "nota": "Dutra, perdoado, mandou avisar a Companhia que o bando descia: o Segundo Elói estava acordado e esperando."},
    )},
    {"se": {"marca": "dutra_entregue"}, "efeitos": (
        {"tipo": "nota", "texto": "Os mineiros que julgaram Dutra mostraram ao protagonista a entrada de serviço da sede, por onde passam os tanques."},
    )},
    {"se": {"marca": "marta_revelada"}, "efeitos": (
        {"tipo": "elenco", "id": "marta", "nota": "cobre a escada de arco na mão: prometeu que este é o último serviço, e quer que seja"},
    )},
)

MARCAS_ATO_5 = (
    {"id": "segundos_despertos", "descricao": "Todos os Segundos foram despertados.", "grupoExclusivo": "tanques",
     "texto": r"\b(despert\w*|acord\w*)\b",
     "reputacao": {"companhia": -2}, "relacoes": {"eloi": 2}},
    {"id": "tanques_desligados", "descricao": "Os tanques foram desligados de uma vez.", "grupoExclusivo": "tanques",
     "texto": r"\b(deslig\w*|apag\w*|esvazi\w*)\b",
     "reputacao": {"companhia": -1, "mineiros": 1}, "relacoes": {"eloi": -2}},
    {"id": "segundos_dormindo", "descricao": "Os Segundos ficaram dormindo.", "grupoExclusivo": "tanques",
     "texto": r"\b(deix\w*|dorm\w*)\b",
     "reputacao": {"companhia": 1}},
    {"id": "segundo_devolvido_ao_sono", "descricao": "O Segundo Elói foi superado sem morrer.", "inimigoSuperado": "segundo_eloi",
     "relacoes": {"eloi": 1}},
    {"id": "segundo_morto", "descricao": "O Segundo Elói morreu na Sala dos Tanques.", "inimigoCaido": "segundo_eloi",
     "relacoes": {"eloi": -1}},
    {"id": "enfermeira_contou", "descricao": "A enfermeira contou quem foi o Elói verdadeiro e onde está a memória dele.", "atorRevelado": "enfermeira"},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="seiva-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: A Draga-Mãe",
    place="Draga-Mãe, no coração da Companhia, no Cinzário",
    objective=(
        "A Draga-Mãe bebe o veio mais fundo da seiva, e cada batida dela faz o Cinzário tremer. Leve o bando até a ponte de comando. Elói não tira os olhos da medalha no peito do Diretor."
    ),
    beats=(
        "A Draga-Mãe é uma bomba do tamanho de um bairro, de ferro preto, com chaminés e mangueiras que descem até o fundo do Cinzário. Cada batida dela faz o chão inteiro tremer.",
        "Na ponte de comando, o Diretor Hilário Fornalha, de casaco limpo e medalha de bronze no peito, fala de números: quantos mundos a seiva aquece, quantos morreriam de frio sem ela.",
        "Elói olha a medalha do Diretor e lembra do pomar. Marta e o que sobrou do bando esperam o que você vai fazer.",
        "A Draga-Mãe solta os braços de ferro para proteger o próprio coração. Pode ser enfrentada, desacelerada válvula a válvula, ou parada pelo Diretor, se ele for convencido.",
        "O protagonista decide o destino da Draga-Mãe: parar a Draga de uma vez, desligar a Draga devagar ao longo de um ano, ou virar a Draga ao contrário para devolver a seiva à terra.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=14,
    final_enemy=("draga_mae", "Draga-Mãe", 128, 19),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 3), ("danoMod", 5), ("tipoDano", "contundente"),
                       ("resistencias", ("cortante", "perfurante"))),
    markers=(
        ("dragaAlcancada", "A Draga-Mãe alcançada", "narrativo"),
        ("contaDoDiretor", "A conta do Diretor sobre a seiva ouvida", "narrativo"),
        ("dragaSuperada", "Draga-Mãe superada", "inimigo"),
        ("destinoDaDraga", "Destino da Draga-Mãe decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=(
        "Abra o Ato VI na passarela da Draga-Mãe, com o chão tremendo a cada batida, as mangueiras descendo para o "
        "escuro e o Diretor Hilário Fornalha na ponte de comando. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "A Draga-Mãe chega mais forte: "

ENTRADA_ATO_6 = (
    {"se": {"marca": "segundos_dormindo"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "draga_mae", "vida": 6, "ataque": 1,
         "nota": _ESCALA + "os Segundos que ficaram dormindo trabalham nas válvulas para ela."},)},
    {"se": {"marca": "segundo_morto"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "draga_mae", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "a seiva do Segundo morto voltou para ela pelos canos."},)},
    {"se": {"marca": "dutra_caido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "draga_mae", "vida": 4, "ataque": 0,
         "nota": _ESCALA + "o bando sem Dutra se dispersou, e ninguém segura as válvulas de fora."},)},
    # Quem acordou os Segundos e ouviu a enfermeira pode acabar a luta na palavra.
    {"se": {"todas": ({"marca": "segundos_despertos"}, {"marca": "enfermeira_contou"})}, "efeitos": (
        {"tipo": "nota", "texto": "Com os Segundos acordados na porta e a verdade do Elói verdadeiro dita, o Diretor pode parar a Draga sem luta (Persuasão)."},
        {"tipo": "elenco", "id": "eloi", "nota": "pede ao Diretor a medalha de bronze, com a voz do homem que morreu em Carvoal"},
    )},
    {"se": {"marca": "mineiros_tirados"}, "efeitos": (
        {"tipo": "elenco", "id": "marta", "nota": "trouxe os mineiros tirados de Carvoal para segurar as válvulas de fora, o filho entre eles"},
    )},
)

MARCAS_ATO_6 = (
    {"id": "draga_virada", "descricao": "A Draga foi virada ao contrário, e a seiva voltou à terra.", "grupoExclusivo": "draga",
     "texto": r"\b(vir\w* .{0,20}contr[aá]rio|devolv\w*|invert\w*)\b",
     "reputacao": {"mineiros": 2, "companhia": -2}, "relacoes": {"eloi": 3}},
    {"id": "draga_devagar", "descricao": "A Draga foi desligada devagar, ao longo de um ano.", "grupoExclusivo": "draga",
     "texto": r"\b(devagar|aos poucos|deslig\w*)\b",
     "reputacao": {"mineiros": 1, "companhia": 1}, "relacoes": {"hilario": 1, "marta": 1}},
    {"id": "draga_parada", "descricao": "A Draga foi parada de uma vez, e o chão afundou.", "grupoExclusivo": "draga",
     "texto": r"\b(par\w* .{0,20}de uma vez|destru\w*|explod\w*)\b",
     "reputacao": {"bando": 2, "mineiros": -2, "companhia": -2}, "relacoes": {"marta": -1}},
    {"id": "draga_desacelerada", "descricao": "A Draga-Mãe foi superada sem ser destruída.", "inimigoSuperado": "draga_mae"},
    {"id": "draga_arrebentada", "descricao": "A Draga-Mãe foi arrebentada na luta.", "inimigoCaido": "draga_mae",
     "reputacao": {"mineiros": -1}},
)

SEIVA = Saga(
    id=SAGA_ID,
    arco_origem=("J02", "J15"),
    titulo=_TITULO,
    genero="Foras da lei contra a companhia, e um aliado que não sabe quem é",
    premissa=(
        "No Cinzário, a Companhia da Seiva bombeia a vida da terra e deixa cinza no lugar. O Bando do Carvoeiro vive "
        "o último verão: o líder jura que falta só mais um serviço, e o homem mais forte do bando lembra de uma aldeia "
        "verde que nunca existiu. Você vai decidir o que fazer com a maior bomba da Companhia quando chegar até ela."
    ),
    lore=LORE,
    atos=(
        Ato(1, "Mais um serviço", "Apresentar o bando, a Companhia e o homem que lembra demais.",
            "O bando vai explodir uma bomba da Companhia, e Elói lembra de coisas que não viveu.",
            "Corre seiva nas veias de Elói, não sangue.",
            "A Estação do Ramal Cinza para por um dia, e o Cinzário inteiro ouve que o bando voltou.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1, elenco=("eloi", "dutra")),
        Ato(2, "Os mineiros cinzentos", "Mostrar o preço da seiva.",
            "Na vila onde o bando se esconde, os mineiros mortos voltam ao turno sozinhos.",
            "Marta quer sair do bando e pagou para salvar o filho com o dinheiro de todos.",
            "O apito de Carvoal cala por uma noite, ou toca mais alto que nunca.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2, elenco=("eloi",)),
        Ato(3, "O trem da Companhia", "Virar o assalto em revelação.",
            "O bando assalta o trem blindado da Companhia.",
            "O trem leva cópias de gente morta dormindo em tanques, e uma tem o rosto de Elói.",
            "A Ferrovia da Seiva fica uma semana sem trem, e a Companhia põe preço na cabeça do bando.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3, elenco=("eloi", "dutra")),
        Ato(4, "A traição do Carvoeiro", "Pôr o bando contra o líder.",
            "A Companhia acha o acampamento no dia de dividir o dinheiro.",
            "Dutra vendeu Elói à Companhia em troca de perdão para si.",
            "O Morro do Fole fica vazio, e o Bando do Carvoeiro deixa de ser o que era.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4, elenco=("eloi",)),
        Ato(5, "O Segundo Elói", "Encarar a origem do aliado.",
            "Embaixo da Companhia, um tanque aberto e pegadas molhadas com o rosto de Elói.",
            "O Elói verdadeiro morreu na mina, e a memória dele está numa medalha no peito do Diretor.",
            "As luzes verdes da sede da Companhia piscam a noite toda, e o Cinzário sente o chão bater mais fraco.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5, elenco=("eloi",)),
        Ato(6, "A Draga-Mãe", "Clímax e decisão moral.",
            "A maior bomba da Companhia bebe o veio mais fundo, e o Diretor espera na ponte.",
            "A seiva que a Companhia vende aquece outros mundos; não há jeito de parar sem que alguém pague.",
            "O Cinzário sente o destino da Draga-Mãe no chão, e a cinza muda de cor por um dia.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6, elenco=("eloi", "hilario")),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="A",
)
