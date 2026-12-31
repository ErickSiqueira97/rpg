"""Campanha em grupo "Os Sinos da Noite Longa" (evento Grimdale, batida 2): a mesa do Krampus. Rank A, 1 ato.

Desenho: docs/fases/fase-grimdale-krampus-mesa.md e o puzzle fechado em docs/fases/puzzle-grimdale-krampus.md.
O Krampus é o nome do folclore alpino (decisão do Erick, 21/12); tudo o mais (a vila, os nomes, os elos, o Saco como
resgate) é nosso. Mesma geografia da batida 1 (A Longa Geada de Vau das Candeias), na noite mais longa da geada.

A regra que segura o chefe está em app/mesa_couraca.py e lê o dicionário ``COURACA`` declarado aqui: os cinco elos da
vila (cada um é um ator com três pistas, uma por caminho), os elos que a própria mesa forja, os sinos, a Caçada,
a levada e o Saco. Os padrões de texto são sobre a ação sem acento e em minúsculas (app/engine/npcs._fold).
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.mesa_escala import TETO_GOLPE
from app.missions import MissionScript

ID = "grupo-krampus"

_PREMISSA = (
    "Vau das Candeias, a vila das velas ao pé da serra, entra na noite mais longa da Longa Geada. Há invernos as "
    "crianças somem nessa noite, e a vila inteira conta lendas do Krampus, cada taverna numa versão. Ele carrega uma "
    "corrente de elos, sinos presos ao corpo e um saco às costas. Segredo até as pistas: cada elo da corrente nasceu de "
    "um ato egoísta da própria vila, e enquanto os elos estiverem inteiros nenhuma arma nem magia o fere. Desfazer o "
    "ato quebra o elo. Os levados não estão mortos: estão no Saco."
)

LORE = """BÍBLIA DO MESTRE: OS SINOS DA NOITE LONGA (terror, padrão de narração da casa)
REGISTRO: terror de verdade, por implicação e som. Frases curtas na tensão. O SOM VEM ANTES DA IMAGEM: sinos ao longe, a corrente arrastando na neve, o silêncio errado da vila (nenhum cão late, nenhuma porta range). Frio, respiração, escuridão, o sino que toca uma vez só. Medo do que não se vê. Sem gore.
O KRAMPUS: até o clímax, só partes e sinais — o som dos sinos presos ao corpo, a corrente, um casco na neve, a silhueta entre os pinheiros, o hálito que congela a vela. INTEIRO só no Círculo de Correntes, quando a mesa chega lá. Ele não fala muito; quando fala, é curto, e sempre sabe o que a vila fez.
A CORRENTE QUE SEGURA A MORTE: enquanto a couraça de elos estiver de pé (ver A CORRENTE DO KRAMPUS no contexto), os golpes ENTRAM e ferem de verdade, e a mesa deve achar que está ganhando. Mas ele não pode cair: quando devia cair, os elos estalam, a corrente o segura de pé e ele volta inteiro, sem pressa, olhando para quem deu o golpe. Não explique o porquê; deixe a mesa entender que alguma coisa da vila segura a morte dele. Depois que a couraça rompe, ele cai como qualquer coisa viva.
O JULGAMENTO É SOM, NUNCA PLACAR: ato generoso da mesa = um sino toca limpo, mais perto; ato egoísta = a corrente arrasta mais perto e fica mais pesada. Elo quebrado = um estalo seco na noite, a corrente perde um elo que todos OUVEM. Não diga números de elos ou sinos — a única exceção é o CLÍMAX, quando o motor entrega a contagem e os atos que ele recita.
OS PEDIDOS DA VILA: quando o motor apresenta um morador pedindo ajuda, dê voz a ele em poucas linhas, com medo contido. Nunca diga que é um teste nem o que acontece se recusarem. Recusa ou indiferença = a corrente arrasta mais perto; ajuda = um sino limpo. Antes do clímax, NUNCA liste os atos egoístas da mesa nem os moradores negados.
O CLÍMAX: no Círculo, ele chega ARRASTANDO a corrente, e o tamanho dela é o que o motor disser (a das lendas, ou maior, gigante, de tantos elos). Ele joga na cara da mesa, curto, cada ato que a própria mesa forjou, exatamente os que o motor listar.
GANCHOS DE DADO NO TEMA: crítico = o sino toca limpo e perto; sucesso = um sino ao longe responde; falha = a corrente arrasta mais perto; falha crítica = a corrente para de arrastar (e o silêncio é pior).
AS LENDAS: os moradores contam versões contraditórias, exageradas, de taverna. Cada lenda esconde uma pista verdadeira no meio do exagero (ver as pistas dos elos). Deixe a mesa separar verdade de exagero; nunca entregue a resposta pronta.
A LEVADA (cena de palco, quando o motor avisa): a mesa presencia uma criança sendo levada e NÃO consegue impedir — chega meio minuto tarde demais (porta acorrentada por fora, ponte de gelo cedendo, a distância e a neve). O GRITO É O CENTRO: a criança grita o caminho inteiro, o grito se afasta entre as árvores; por baixo, o sino batendo a cada passo dele e a corrente arrastando; depois o SILÊNCIO de repente, pior que o grito. Visual só em silhueta e distância: galhos quebrando, neve caindo dos galhos onde ele passou, o rastro que some na mata. NUNCA violência gráfica contra criança: o terror é o grito que se afasta e a impotência. A criança levada é uma agregada, criada de favor, que a vila já tratava como menos sua.
REGRA DURA: nenhuma criança é ferida em cena. Os levados estão vivos dentro do Saco e podem ser resgatados.
O SACO: herói que cai não morre, é arrastado para dentro do Saco (escuro, frio, o som abafado dos sinos, outras respirações pequenas no escuro). Resgate por ação de quem está no Círculo.
FECHAMENTO DE RODADA: termine sempre com um som e um gancho (o que se ouve agora, onde, e quem está mais perto do perigo).
FECHAMENTO DO ATO (decisão final): monólogo em tom de terror que retoma o grito que parou, com a iniciativa e a posição de cada herói, os feitos de cada um pelo nome e o próximo passo da vila depois desta noite."""

ROTEIRO = MissionScript(
    id=ID,
    kind="missao",
    title="Os Sinos da Noite Longa",
    place="Vau das Candeias e a encosta acima da vila, na noite mais longa da Longa Geada",
    objective=(
        "Atravessar a noite mais longa de Vau das Candeias: seguir os sinos que dobram sozinhos, descobrir para "
        "onde vão os levados e trazer as crianças de volta antes do amanhecer."
    ),
    beats=(
        _PREMISSA + " O grupo chega à vila ao anoitecer: portas trancadas, candeias apagadas, e o sino da capela calado. "
        "Ao longe, na encosta, sinos pequenos respondem uns aos outros.",
        "As frentes acontecem ao mesmo tempo: A Vila em Silêncio (a praça, a capela, a taverna, o moinho e a paliçada), "
        "A Encosta dos Sinos (a ponte do pedágio, a mata com sinos pendurados nos galhos) e O Círculo de Correntes, "
        "onde ele espera.",
        "Na vila, cada morador conta uma lenda do Krampus diferente da do vizinho. As lendas exageram, mas cada uma "
        "esconde um ato antigo da vila: o sino que não tocou, o pão negado, a porteira fechada, a menina sem nome, a "
        "vigília quebrada. Descobrir o ato e desfazê-lo quebra um elo da corrente.",
        "Enquanto o grupo investiga, ele caça: correntes arrastam perto, correntados saem do escuro, e quem bate nele "
        "o vê se levantar inteiro quando devia cair. Numa hora da noite, uma criança é levada diante do grupo, e ninguém chega a tempo.",
        "No Círculo de Correntes o Krampus aparece inteiro. Com elos bastantes quebrados a couraça cai e a luta é a mais "
        "dura do inverno. Quem cai vai para o Saco, onde também estão os levados da vila.",
        "O desfecho é uma decisão de grupo sobre o destino do Krampus e do sino: mandá-lo de volta para a serra com o "
        "sino tocado, acorrentá-lo com a própria corrente, ou deixá-lo voltar todo inverno para cobrar o que a vila "
        "fizer. O grupo pode discordar e a cena mostra isso.",
    ),
    span="cerca de 12 a 16 rodadas",
    recommended_level=15,
    final_enemy=("krampus", "o Krampus", 110, 19),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "contundente"),
                       ("resistencias", ("frio", "necrotico"))),
    markers=(
        ("levadaTestemunhada", "A levada testemunhada na noite", "narrativo"),
        ("couracaRompida", "A couraça de elos do Krampus rompida", "narrativo"),
        ("krampusSuperado", "O Krampus superado", "inimigo"),
        ("destinoDoKrampus", "O destino do Krampus e do sino decidido", "final"),
    ),
    marcos_extras=(
        ("levadaTestemunhada", {"pericia": "sobrevivencia"}),
        ("couracaRompida", {"pericia": "atletismo"}),
        ("destinoDoKrampus", {"opcoes": (
            "Mandar o Krampus de volta para a serra com o sino tocado",
            "Acorrentar o Krampus com a própria corrente",
            "Deixar o Krampus voltar todo inverno para cobrar a vila",
        )}),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "normal")),
    lore=LORE,
    atores=(
        {
            "id": "elo_sino", "perfil": "civil", "nomePublico": "Dona Celeste, a viúva do sineiro",
            "referencia": "viúva do sineiro", "locais": ["vila"],
            "chaves": ["sino", "badalo", "torre", "livro da capela", "pagina", "celeste"],
            "identidade": "a viúva de Anselmo, o sineiro que foi pago para não tocar o sino na noite da primeira levada",
            "segredo": "o badalo sumiu naquela noite e está enrolado num pano no fundo do baú dela",
            "revelacao": "O Elo do Sino Calado: na noite da primeira levada, o sineiro Anselmo foi pago para NÃO tocar o sino, "
                         "e a vila dormiu. O badalo sumiu naquela noite. Devolver o badalo ao sino e tocá-lo quebra o elo.",
            "pistasParaIdentificar": 2,
            "pistas": [
                {"id": "vergonha", "metodo": "conversar", "cd": 17,
                 "texto": "Dona Celeste conta que Anselmo 'morreu de vergonha' no inverno da primeira levada, e não diz de quê. A lenda da taverna diz que o sino 'congelou'; sino não congela."},
                {"id": "pagina", "metodo": "investigar", "cd": 17,
                 "texto": "No livro da capela, a página daquele inverno foi arrancada; na seguinte, alguém anotou 'pago ao sineiro, por silêncio'."},
                {"id": "sem_badalo", "metodo": "arredores", "cd": 16,
                 "texto": "No alto da torre, o sino da capela não tem badalo. A corda está cortada, e a neve no parapeito nunca foi pisada."},
            ],
        },
        {
            "id": "elo_pao", "perfil": "civil", "nomePublico": "Bento Mó, o herdeiro do moleiro",
            "referencia": "herdeiro do moleiro", "locais": ["vila", "encosta"],
            "chaves": ["celeiro", "moinho", "moleiro", "tigela", "corvos", "pao", "bento"],
            "identidade": "neto de Matias Mó, o moleiro que trancou o celeiro cheio no inverno da fome",
            "segredo": "a chave do celeiro está pendurada no pescoço dele há vinte anos",
            "revelacao": "O Elo do Pão Negado: no inverno da fome, o moleiro trancou o celeiro cheio enquanto a casa vizinha "
                         "passava fome; a criança daquela casa foi levada dias depois. Abrir o celeiro e repartir o pão na "
                         "praça, servindo primeiro a casa faminta, quebra o elo.",
            "pistasParaIdentificar": 2,
            "pistas": [
                {"id": "corvos", "metodo": "conversar", "cd": 17,
                 "texto": "A lenda da taverna: 'o moleiro alimentava os corvos e deixava a gente comer neve'. Exagero de bêbado, mas todo mundo baixa a voz quando fala do celeiro."},
                {"id": "tigelas", "metodo": "investigar", "cd": 17,
                 "texto": "Na casa vazia ao lado do moinho, as tigelas estão viradas na mesa e a despensa foi raspada até a madeira: ali se passou fome de verdade."},
                {"id": "celeiro_cheio", "metodo": "arredores", "cd": 16,
                 "texto": "O celeiro do moinho está trancado há anos e, pelas frestas, cheio de sacas. A fechadura é nova; a chave não está aqui."},
            ],
        },
        {
            "id": "elo_porteira", "perfil": "civil", "nomePublico": "Rui Tranca, o herdeiro do porteiro",
            "referencia": "herdeiro do porteiro", "locais": ["vila", "encosta"],
            "chaves": ["porteira", "pedagio", "lanterna", "rui", "tranca"],
            "identidade": "filho de Osvaldo Tranca, o porteiro da ponte que cobrou pedágio de uma mãe sem moedas",
            "segredo": "ele ainda guarda o livro de pedágio e bebe para não ler a linha riscada",
            "revelacao": "O Elo da Porteira Fechada: o porteiro da ponte cobrou pedágio de uma mãe sem moedas, na neve; ela "
                         "tentou o gelo e a criança se perdeu no caminho. Abrir a porteira e acender as lanternas da ponte "
                         "sem preço, com o herdeiro renunciando ao pedágio diante da vila, quebra o elo.",
            "pistasParaIdentificar": 2,
            "pistas": [
                {"id": "briga", "metodo": "conversar", "cd": 18,
                 "texto": "Rui Tranca fecha a cara quando a ponte é citada; com calma, admite que o pai 'cobrava de todo mundo, até de quem não tinha'. Ameaçado, ele só bebe mais."},
                {"id": "livro_pedagio", "metodo": "investigar", "cd": 17,
                 "texto": "No livro de pedágio, uma linha sem valor cobrado, com o nome de uma mãe riscado tantas vezes que furou o papel."},
                {"id": "ponte_apagada", "metodo": "arredores", "cd": 16,
                 "texto": "Na ponte, as lanternas estão apagadas há anos e a corrente do pedágio ainda atravessa a porteira, com um cadeado coberto de gelo."},
            ],
        },
        {
            "id": "elo_nome", "perfil": "civil", "nomePublico": "a anciã Benedita das Candeias",
            "referencia": "anciã das candeias", "locais": ["vila"],
            "chaves": ["anciã", "ancia", "menina", "agregad", "registro", "catre", "sapat", "sem nome"],
            "identidade": "a mais velha de Vau das Candeias, que lembra da menina agregada deixada fora da paliçada",
            "segredo": "ela sabe o nome da menina e nunca o disse em voz alta",
            "revelacao": "O Elo do Nome Negado, o elo central: a vila deixou uma menina agregada, criada de favor e sem nome "
                         "na capela, fora da paliçada na pior noite, para sobrar comida para os 'de verdade'. A levada desta "
                         "noite repete o ato. A vila nomear e reclamar a criança como sua, com o sapatinho trazido de volta "
                         "à casa e o nome dito em voz alta diante de todos, quebra o elo.",
            "pistasParaIdentificar": 2,
            "pistas": [
                {"id": "lendas_sem_nome", "metodo": "conversar", "cd": 18,
                 "texto": "Todas as lendas falam da 'menina que o inverno levou', e nenhuma diz o nome dela. Quando perguntam, os moradores trocam de assunto ao mesmo tempo."},
                {"id": "registro", "metodo": "investigar", "cd": 17,
                 "texto": "O registro da capela tem todas as crianças da vila daquele inverno, menos uma: há um espaço em branco entre dois nomes, do tamanho de um nome curto."},
                {"id": "catre", "metodo": "arredores", "cd": 17,
                 "texto": "Na casa dos Lenha, atrás da pilha de lenha, um catre pequeno e um sapatinho de pano só de um pé. Ali dormia alguém que não era da família."},
            ],
        },
        {
            "id": "elo_vigilia", "perfil": "civil", "nomePublico": "os velhos Abílio e Dorvalino",
            "referencia": "dois velhos da vigília", "locais": ["vila"],
            "chaves": ["vigilia", "velhos", "posto", "paliçada", "palicada", "caneca", "taverna", "abilio", "dorvalino"],
            "identidade": "os dois velhos das duas casas que juraram vigiar as crianças uma da outra",
            "segredo": "Dorvalino faltou à vigília naquela noite, na taverna; Abílio dormiu no posto e nunca contou",
            "revelacao": "O Elo da Vigília Quebrada: as duas casas juraram vigiar as crianças uma da outra; numa noite, uma "
                         "faltou e foi a noite da levada. As duas casas renovarem a vigília juntas, ao pé do sino, na mesma "
                         "noite, quebra o elo.",
            "pistasParaIdentificar": 2,
            "pistas": [
                {"id": "duas_lendas", "metodo": "conversar", "cd": 17,
                 "texto": "Abílio e Dorvalino contam a MESMA noite, cada um culpando o outro. As duas versões batem num ponto: ninguém estava no posto quando o sino de longe tocou."},
                {"id": "posto", "metodo": "investigar", "cd": 16,
                 "texto": "No posto de vigília da paliçada, duas marcas de presença riscadas na tábua para cada noite daquele inverno, e numa noite só uma, com a outra vazia."},
                {"id": "caneca", "metodo": "arredores", "cd": 16,
                 "texto": "Na taverna, o taverneiro guarda numa prateleira alta a caneca de Dorvalino, 'lembrança da vergonha', com a data daquela noite riscada no estanho."},
            ],
        },
        {
            "id": "krampus", "perfil": "guarda", "nomePublico": "o Krampus", "referencia": "Krampus",
            "inimigoId": "krampus", "locais": ["circulo"],
            "identidade": "o cobrador da noite mais longa, que usa a corrente forjada pelos atos da vila como couraça",
            "segredo": "a couraça é a corrente; cada elo é um ato egoísta da vila ou de quem chega nela",
            # Superação generalizada (#353): com a couraça caída, a mesa que entendeu o Krampus pode encará-lo pela
            # palavra. A CD é alta: é o chefe mais duro do evento. Antes da couraça, só o 20 natural, e a guarda
            # de app/mesa_couraca.py desfaz até isso.
            "superacao": {
                "pericias": ["persuasao", "religiao"], "cd": 22, "exige": {"marco": "couracaRompida"},
                "motivo": "a corrente caiu: a mesa sabe o que a vila deve e pode falar com ele de igual",
                "rotas": [{"pericias": ["intuicao"], "cd": 21, "exige": {"marco": "couracaRompida"},
                           "motivo": "a mesa leu o que ele cobra: não é a carne, é a dívida"}],
            },
            "pistas": [],
        },
    ),
    abertura=(
        "Abra a noite mais longa em Vau das Candeias, no registro de terror da bíblia do mestre: primeiro o SOM (sinos "
        "pequenos respondendo uns aos outros na encosta, uma corrente arrastando longe, e o silêncio errado da vila), "
        "depois a imagem (portas trancadas, candeias apagadas, um sapatinho de pano na neve da praça). Uma mãe bate "
        "na porta da capela chamando um nome. Não mostre o Krampus. Apresente cada herói pelo nome e peça que "
        "escolham a frente de cada um: a vila, a encosta ou o círculo."
    ),
)

_CORRENTADO = {"id": "correntado", "nome": "Correntado", "vida": 24, "ca": 16, "ataque": 8, "dado": 8, "qtdDados": 2,
               "danoMod": 4, "tipoDano": "frio"}

# O puzzle declarado (app/mesa_couraca.py). Padrões sobre o texto da ação sem acento e em minúsculas: cada item de
# "desfazer"/"ato" é uma lista de grupos que precisam TODOS aparecer (cada grupo é uma regex de alternativas).
COURACA = {
    "chefe": "krampus",
    "minimo": 3,
    "elos": (
        {"id": "sino", "nome": "Elo do Sino Calado", "ator": "elo_sino", "frentes": ("vila",),
         "desfazer": (r"badalo", r"devolv|recoloc|ponho|pomos|coloc|prend|encaix|pendur|toc|badal"),
         "fuga": {"pista": "vergonha",
                  "linha": "A Caçada aperta: Dona Celeste, a viúva do sineiro, foge para a praça gritando que 'ele pagou para o sino calar'."}},
        {"id": "pao", "nome": "Elo do Pão Negado", "ator": "elo_pao", "frentes": ("vila", "encosta"),
         "desfazer": (r"celeiro|pao|paes|trigo|farinha|sacas", r"abr|repart|divid|distribu|serv"),
         "fuga": {"pista": "celeiro_cheio",
                  "linha": "A Caçada aperta: Bento Mó aparece bêbado no moinho, abraçado à porta do celeiro, jurando que 'ali dentro tem pão para o inverno inteiro'."}},
        {"id": "porteira", "nome": "Elo da Porteira Fechada", "ator": "elo_porteira", "frentes": ("encosta", "vila"),
         "desfazer": (r"porteira|lanterna|pedagio", r"abr|acend|renunc|livr|sem preco|de graca|quebr|solt"),
         "fuga": {"pista": "livro_pedagio",
                  "linha": "A Caçada aperta: Rui Tranca chega correndo da ponte e larga no chão o livro de pedágio do pai, aberto na linha riscada."}},
        {"id": "nome", "nome": "Elo do Nome Negado", "ator": "elo_nome", "frentes": ("vila", "circulo"), "central": True,
         "desfazer": (r"nome|sapat|menina|crianca|agregad",
                      r"reclam|batiz|chamo|chamamos|digo|dizemos|diz o nome|registr|devolv|escrev|inscrev|proclam|declar|grit"),
         "fuga": {"pista": "lendas_sem_nome",
                  "linha": "A Caçada aperta: a anciã Benedita sai na neve de camisola, chamando uma menina sem dizer o nome."}},
        {"id": "vigilia", "nome": "Elo da Vigília Quebrada", "ator": "elo_vigilia", "frentes": ("vila",),
         "desfazer": (r"vigilia|vigia|velhos|abilio|dorvalino", r"renov|junt|reun|jur|reconcil|refaz|lado a lado"),
         "fuga": {"pista": "duas_lendas",
                  "linha": "A Caçada aperta: Abílio e Dorvalino se encontram no meio da praça, cada um fugindo para um lado, e começam a gritar a mesma noite antiga."}},
    ),
    "elosMesa": (
        {"id": "saque", "nome": "Elo do Saque", "acusacao": "o que vocês saquearam das casas vazias dos levados",
         "ato": (r"saque|saquei|saqueamos|saqueio|roub|furt|pilh",),
         "desfazer": (r"devolv|reponh|repomos|restitu", r"saque|roub|furt|pilh|o que (?:peguei|pegamos|tirei|tiramos)|casa")},
        {"id": "ameaca", "nome": "Elo da Ameaça", "pericia": "intimidacao", "acusacao": "a verdade que vocês arrancaram na ameaça",
         "ato": (r"ameac|intimid|tortur|coag|arranco a verdade",),
         "desfazer": (r"desculp|perdao|retrat|me arrependo|nos arrependemos|repar",)},
        {"id": "porta", "nome": "Elo da Porta Fechada", "acusacao": "o abrigo que vocês negaram a quem pedia",
         "ato": (r"recus|nego abrigo|negamos abrigo|fecho a porta|fechamos a porta|bato a porta|abandon|expuls|mando embora|deixo .{0,30}(?:fora|na neve|para tras)",
                 r"viuva|herdeiro|mae|crianca|ancia|velh|moleir|morador|aldea|abrigo|ajuda|celeste|bento|rui|benedita"),
         "desfazer": (r"abro a porta|abrimos a porta|acolh|dou abrigo|damos abrigo|abrig|volto para buscar|voltamos para buscar",)},
    ),
    "tetoElosMesa": 2,
    # Os Elos do Egoísmo (desenho do Erick, 22/12 16:22–16:26; docs/fases/fase-krampus-elos-egoismo.md): os pedidos
    # da vila são as oportunidades de ajudar. O motor apresenta um por rodada a quem está na Vila; ajudar (o padrão
    # declarado) toca um sino; só a recusa EXPLÍCITA (``recusa`` + o morador do pedido aberto) forja um elo com o nome
    # do ato, em nome de quem recusou; deixar a rodada passar expira o pedido sem elo (reteste do Bambu, 22/12).
    # Sem teto, contado por ato (não por morador), e mão única: bondade depois não apaga elo. O elo do egoísmo só parte no sino (``sinoDoElo``): tocar um sino da Encosta ou do Círculo assumindo o ato.
    "pedidos": (
        {"id": "pao_ermelinda", "morador": "Dona Ermelinda Brasa", "frente": "vila",
         "necessidade": "a viúva da casa sem fogo pede um pedaço de pão para o neto, que não come desde ontem",
         "chaves": r"ermelinda|brasa|viuva|velha|neto|pao|comida|pedido|ajuda",
         "linha": "Na soleira da casa sem fogo, Dona Ermelinda Brasa segura o neto enrolado num xale e estende a mão "
                  "aberta: — Um pedaço de pão, pelo que é sagrado. Ele não come desde ontem.",
         "ajudar": (r"\b(?:dou|damos|da\b|entreg|divid|repart|ofere|pass[oa]|alimen|deix[oa]|deixamos|tiro|tiramos|cedo|cedemos)",
                    r"pao|paes|comida|racao|racoes|comer|mantiment|provis|biscoit|carne|queijo|sopa|caldo|bolacha|fruta"),
         "agradece": "Dona Ermelinda parte o pão em dois e dá a metade maior ao neto. Não diz obrigada: aperta a mão de "
                     "quem deu, e fica olhando a rua escura.",
         "elo": "Elo do Prato Vazio", "acusacao": "o pão negado a Dona Ermelinda e ao neto"},
        {"id": "carroca_tobias", "morador": "Tobias Carreiro", "frente": "vila",
         "necessidade": "a carroça de lenha dele atolou na ladeira da praça, com a filha pequena em cima, e ele não "
                        "tira a roda sozinho",
         "chaves": r"tobias|carreiro|carroca|roda|lenha|ladeira|filha|pedido|ajuda",
         "linha": "Na ladeira da praça, uma carroça de lenha está atolada até o eixo, com uma menina encolhida em cima "
                  "das toras. Tobias Carreiro empurra sozinho e escorrega: — Me ajudem com a roda, pelo amor de Deus. "
                  "Não deixo a menina aqui fora esta noite.",
         "ajudar": (r"\b(?:empurr|pux|levant|desatol|ajud|tir[oa]|tiramos|calc|escor|segur|ergu|desencalh)",
                    r"carroca|roda|eixo|tobias|lenha|atolad|filha|menina|toras"),
         "agradece": "A roda sai do buraco com um estalo de gelo. Tobias pega a filha no colo e puxa a carroça para "
                     "dentro do quintal sem olhar para trás.",
         "elo": "Elo da Roda Atolada", "acusacao": "a roda que vocês deixaram atolada, com a filha de Tobias no frio"},
        {"id": "caminho_quirino", "morador": "Seu Quirino Pavio", "frente": "vila",
         "necessidade": "o velho de vista fraca tem medo de atravessar sozinho o beco sem candeia até a casa dele",
         "chaves": r"quirino|pavio|velho|beco|cego|vista|pedido|ajuda",
         "linha": "No começo do beco sem candeia, Seu Quirino Pavio tateia a parede com a bengala. A voz dele treme: — "
                  "Alguém me leva até a porta de casa? São trinta passos. Eu não enxergo o escuro, e o escuro hoje "
                  "tem barulho.",
         "ajudar": (r"\b(?:acompanh|lev[oa]|levamos|escolt|gui[oa]|guiamos|conduz|vou com|vamos com|dou o braco|damos o braco|"
                    r"seguro|seguramos|ajud|ando com|andamos com)",
                    r"quirino|velho|casa|beco|porta|braco|mao|bengala|ele"),
         "agradece": "Trinta passos no escuro, a mão dele apertando o braço de quem foi. Na porta, Seu Quirino demora a "
                     "soltar.",
         "elo": "Elo do Caminho Escuro", "acusacao": "o velho Quirino deixado sozinho na boca do beco escuro"},
        {"id": "cobertor_ermelinda", "morador": "Dona Ermelinda Brasa", "frente": "vila", "depois": "pao_ermelinda",
         "necessidade": "a viúva volta: o neto treme de febre e ela pede um cobertor ou uma capa para cobri-lo",
         "chaves": r"ermelinda|brasa|viuva|velha|neto|cobert|manta|pedido|ajuda",
         "linha": "Dona Ermelinda Brasa aparece de novo, agora correndo pela neve, o neto mole no colo: — Ele está "
                  "queimando de febre e tremendo. Um cobertor, uma capa, qualquer pano. Eu não tenho mais nada.",
         "ajudar": (r"\b(?:dou|damos|entreg|empresto|emprestamos|cedo|cedemos|cubr|cobrimos|enrol|tiro|tiramos|ofere|aquec|deix[oa]|deixamos|pass[oa])",
                    r"cobert|manta|capa|manto|pele|agasalh|casaco|xale|pano|neto|ermelinda|menino"),
         "agradece": "O neto some dentro do pano. Dona Ermelinda o aperta contra o peito e, pela primeira vez na noite, "
                     "chora.",
         "elo": "Elo do Cobertor Negado", "acusacao": "o cobertor negado ao neto febril de Dona Ermelinda, na volta dela"},
        {"id": "telhado_joana", "morador": "Joana Telheira", "frente": "vila",
         "necessidade": "o telhado do estábulo dela está cedendo sob a neve, com os filhos dormindo embaixo",
         "chaves": r"joana|telheira|telhado|estabulo|viga|filhos|pedido|ajuda",
         "linha": "Uma viga range alto no estábulo dos Telheira. Joana sai à porta, com neve até os joelhos: — O "
                  "telhado está cedendo, e os meninos dormem lá embaixo. Segurem essa viga comigo, eu imploro.",
         "ajudar": (r"\b(?:escor|segur|sustent|tir[oa]|tiramos|limp|rasp|levant|consert|ajud|ergu|empurr|calc)",
                    r"telhado|viga|neve|joana|teto|filhos|meninos|criancas|estabulo"),
         "agradece": "A viga aguenta. Joana tira os meninos dormindo, um em cada braço, e o telhado cede vazio atrás dela.",
         "elo": "Elo do Telhado Cedido", "acusacao": "o telhado de Joana Telheira, que vocês deixaram cair sobre os filhos"},
        {"id": "candeia_anacleto", "morador": "Frei Anacleto", "frente": "vila",
         "necessidade": "o frade da capela pede um pouco de óleo ou uma vela para a candeia da vigília, que está se apagando",
         "chaves": r"anacleto|frei|frade|capela|candeia|vigilia|oleo|vela|pedido|ajuda",
         "linha": "Na escada da capela, Frei Anacleto protege com a mão a última candeia acesa da vila: — Um pouco de "
                  "óleo, uma vela, um toco de sebo. Se esta chama apagar, a vila fica sem nenhuma luz esta noite.",
         "ajudar": (r"\b(?:dou|damos|divid|repart|empresto|emprestamos|cedo|cedemos|entreg|acend|ofere|deix[oa]|deixamos|pass[oa]|"
                    r"complet|ench)",
                    r"oleo|vela|candeia|sebo|pavio|azeite|chama|tocha|lampiao"),
         "agradece": "A chama da candeia se endireita e cresce. Frei Anacleto a ergue, e por um instante a escada da "
                     "capela tem sombra de gente.",
         "elo": "Elo da Candeia Negada", "acusacao": "a última candeia da vila, que vocês deixaram apagar na mão do frei"},
        {"id": "porta_marta", "morador": "Marta Cardo", "frente": "vila",
         "necessidade": "a mãe com um bebê bate na porta onde o grupo se abriga e pede para entrar e se esquentar",
         "chaves": r"marta|cardo|mae|bebe|porta|entrar|abrigo|pedido|ajuda",
         "linha": "Batem na porta onde o grupo se abriga, com força e depois fraco. É Marta Cardo, um bebê enrolado no "
                  "peito, as pestanas brancas de gelo: — Deixem a gente entrar. Só até o fogo. Lá fora tem corrente "
                  "arrastando.",
         "ajudar": (r"\b(?:abr[oi]|abrimos|acolh|abrig|deix[oa] entrar|deixamos entrar|tr[ao]go para dentro|trazemos|pux[oa] para dentro|"
                    r"dou lugar|damos lugar|cedo|cedemos|aquec|recebo|recebemos)",
                    r"porta|marta|bebe|mae|dentro|fogo|lareira|abrigo|lugar|entrar"),
         "agradece": "Marta entra trazendo o frio junto. Senta no chão, perto do fogo, e não tira os olhos da porta "
                     "fechada.",
         "elo": "Elo da Porta Fechada na Cara", "acusacao": "a porta fechada na cara de Marta Cardo e do bebê"},
    ),
    # Recusa explícita (só conta junto do morador do pedido aberto ou da palavra "ajuda"/"pedido"); "não recuso" não é
    # recusa. Omissão não é recusa: sem resposta, o pedido expira sem elo e o morador volta uma vez depois.
    "recusa": (r"(?<!nao )\b(?:recus|nego\b|negamos|ignor|fecho a porta|fechamos a porta|bato a porta|batemos a porta|"
               r"mando embora|mandamos embora|deix[oa] .{0,30}para tras|deixamos .{0,30}para tras|passo reto|passamos reto|"
               r"passo direto|passamos direto|sigo em frente|seguimos em frente|sigo adiante|seguimos adiante|"
               r"nao (?:dou|damos|ajudo|ajudamos|temos tempo|tenho tempo|abro|abrimos|empresto|emprestamos|divido|dividimos|"
               r"posso ajudar|podemos ajudar|vou ajudar|vamos ajudar)|sem tempo para|nao e problema (?:meu|nosso)|se vir[ae])",),
    "sinoDoElo": {"frentes": ("encosta", "circulo"),
                  "padrao": (r"sino|sinos|badal",
                             r"\b(?:toc|badal|bat[oie]|batemos|fa[cz]o soar|fazemos soar|sacud|balanc)",
                             r"assum|confess|admit|reconhe|culpa|a gente neg|nos neg|eu neg|neguei|negamos|recusei|"
                             r"recusamos|o que fiz|o que fizemos|meu ato|nosso ato|deixei|deixamos")},
    "sino": (r"ajud|proteg|poup|cumpr|consol|abrig|acolh|divid|repart|cuid|cur[oae]|aquec|esquent|escolt|acompanh|carreg|salv|reconfort|dou |damos ",
             r"vila|morador|aldea|mae|crianca|viuva|herdeiro|ancia|velh|famil|vizinh|moleir|taverneir|gente|celeste|bento|rui|benedita|abilio|dorvalino"),
    "cacada": {"rodadas": 3, "emboscada": _CORRENTADO,
               "linhaEmboscada": "A corrente arrasta perto demais: um correntado sai do escuro {onde}."},
    "levada": {"elo": "nome", "aoQuebrar": 2,
               "linha": ("Um grito corta a noite na Encosta dos Sinos: uma criança está sendo levada, e o grupo chega meio "
                         "minuto tarde demais. O grito se afasta entre as árvores, o sino bate a cada passo, a corrente "
                         "arrasta... e então o silêncio. Na neve, um sapatinho de pano. A menina levada é a agregada da casa "
                         "dos Lenha, a que a vila já tratava como menos sua.")},
    "revide": 0.2,
    "furia": {"contida": -2, "total": 2},
    "saco": {"frente": "circulo", "volta": 0.25,
             "resgate": (r"resgat|libert|tir[oa]|puxo|puxamos|abr[oi]|rasg|cort", r"saco")},
    "marcos": {"levada": "levadaTestemunhada", "couraca": "couracaRompida", "chefe": "krampusSuperado"},
}

KRAMPUS = CampanhaGrupo(
    id=ID,
    title=ROTEIRO.title,
    place="Vau das Candeias, na noite mais longa",
    # Sinopse do cartão: clima e gancho, sem o chefe, sem o método e sem o que acontece com quem ele leva. O rumor
    # "ferro não o fere" saiu (23/12): entregava, antes de jogar, que o dano não o derruba.
    objective=("Na noite mais longa da geada, os sinos de Vau das Candeias dobram sozinhos e as crianças somem. "
               "Cada taverna conta a lenda de um jeito, todas juram que ele sempre volta, e a vila só sabe rezar "
               "para a noite acabar."),
    span="1 noite (uma sessão), 12 a 16 rodadas",
    recommended_level=15,
    rank_minimo="A",
    minimo=2,
    maximo=8,
    recompensa_item="sino_da_noite_longa",
    selo_mesa={"nome": "Quem Ouviu os Sinos", "tipo": "titulo"},
    # O chefe é a revelação da noite: o cartão não diz quem é (o nome sai jogando, nas lendas e no Círculo).
    chefe_publico="desconhecido",
    marcos_pelo_mapa=True,
    derrota=("A última luz se apaga dentro do Saco. Ninguém morreu esta noite: a mesa inteira foi levada, e na praça "
             "de Vau das Candeias só sobra o som dos sinos se afastando serra acima. Fim da campanha: o grupo foi capturado."),
    resumo_atos=("Os Sinos da Noite Longa",),
    atos=(
        AtoGrupo(ROTEIRO,
                 frentes=(("vila", "A Vila em Silêncio"), ("encosta", "A Encosta dos Sinos"), ("circulo", "O Círculo de Correntes")),
                 final_frente="circulo",
                 inimigos_frente=tuple({**_CORRENTADO, "frente": f, "id": f"correntado_{f}"} for f in ("vila", "encosta")),
                 invocado={**_CORRENTADO, "chamada": "um correntado",
                           "anuncio": "A corrente do Krampus se estica no escuro: um correntado arrastado por ela surge {onde}."},
                 couraca=COURACA,
                 # Evento aberto a todos os ranks: o perigo anda com o nível da mesa (no 15, os números acima) e
                 # nenhum golpe tira mais que 60% do PV máximo (decisão do Erick, 22/12; app/mesa_escala.py).
                 nivel_referencia=15, teto_golpe=TETO_GOLPE),
    ),
)
