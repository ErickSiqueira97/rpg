"""Plano de melhoria de 15/12, item 1: as missões solo que faltavam no topo (6 no rank A e 3 no rank S).

Cada uma mistura duas obras triadas como "rende arco" em docs/referencias/mapeamento.json (só esqueleto e tropos;
o nome das obras fica só neste comentário) e segue o balanceamento das missões A e S que já existiam (O correio que
entrega ontem, nível 13, e A muralha de Brumal, nível 17): vida, CA, ataque e CD das pistas sobem um degrau por nível.

- A casa das crianças de ferro (A, 11, Gume): o orfanato perfeito em que a mãe cuida das crianças até a idade da
  "adoção", que é a colheita; e o boneco que quer ser gente, levado com outros meninos para uma terra de diversão
  onde viram bichos de carga.
  Teste do disfarce: não há fazenda, demônio, número no pescoço, baleia, grilo nem nariz que cresce. As crianças
  viram a alma das lâminas do Rei da Cratera, e quem as leva é um ferreiro de moldes.
- A menina que segura a tempestade (A, 12, Areal das Horas): a moça que faz o tempo abrir rezando e some aos poucos
  a cada reza; e a cidade do ferro que derruba a floresta contra o deus-animal que a defende.
  Teste do disfarce: não há chuva, cidade grande, lobo, príncipe nem mosquete. A reza para a tempestade de areia, a
  menina vira vidro, e quem derruba as dunas é uma vidraria.
- O homem que desfia os anos (A, 13, Urdume): o médico que salva um menino que cresce para ser um assassino; e a
  investigadora que consulta um prisioneiro brilhante e perigoso para pegar outro criminoso.
  Teste do disfarce: não há hospital, cirurgia, agente federal nem canibal. O assassino desfia um ano da vida de cada
  vítima, quem o salvou foi um curandeiro de fios, e a presa que ajuda é uma tecelã que fala por enigmas.
- A casa que anda sobre a tinta (A, 14, Aquarela): a família em que cada um ganhou um dom da casa mágica, e a casa
  rachando por causa de um segredo da avó; e o castelo que anda, movido pelo coração de fogo de um pacto antigo.
  Teste do disfarce: não há vela, borboleta, tio escondido nas paredes, feiticeiro de cabelo azul nem velha
  amaldiçoada. A casa anda sobre a tinta, os dons são cores, e o pacto é da avó com o Coração de Pigmento.
- A palavra que o Comendador levou (A, 15, Véspera): a última palavra de um magnata morto, investigada por quem
  conheceu todos os lados dele; e o mascarado que promete libertar a cidade explodindo os símbolos do poder.
  Teste do disfarce: não há jornal, trenó, máscara sorridente, pólvora no parlamento nem 5 de novembro. A palavra é
  "Caramujo", os símbolos são os sinos de bronze do Comendador e a máscara é de bronze sem rosto.
- Os três que cavam a cinza (A, 16, Cinzário): os condenados mandados a uma ilha atrás do elixir da vida eterna, com
  um vigia para cada um; e os três rivais que se traem atrás de um tesouro enterrado num cemitério.
  Teste do disfarce: não há ilha, ninja, xerife, ouro de guerra nem duelo ao meio-dia num cemitério. O prêmio é a
  Seiva que Não Esfria, o vale é de cinza, e quem cuida dela é um jardineiro de brasa.
- As câmaras do relógio que testa (S, 18, Metrônomo): a mente de máquina que não abre a porta da nave porque acha
  que a missão vale mais que a tripulação; e as câmaras de teste de uma máquina que mente sobre o bolo no fim.
  Teste do disfarce: não há nave, espaço, portal, arma de portais nem bolo. A mente é um relógio de aferição, as
  provas são salas de engrenagem, e o prêmio prometido é "a hora certa".
- A escada que fura o teto do Rasgo (S, 19, o Rasgo): os moradores de baixo da terra que cavam até o céu com uma
  broca e um irmão mais velho que morre cedo; e a torre que se sobe andar por andar por uma moça que está no alto.
  Teste do disfarce: não há robô gigante, óculos, espiral, coroa de torre nem prova com placar. A escada é de ossos
  de pedra dentro do Rasgo, e quem guarda os andares é uma administradora que alimenta o teto com quem sobe.
- O pedido que vira vidro (S, 20, Areal das Horas): o bichinho fofo que oferece um desejo em troca de um contrato,
  e quem aceita vira uma bruxa no fim; e a cidade movida pelo medo das crianças, até descobrir que o riso rende mais.
  Teste do disfarce: não há garota mágica, joia da alma, monstro de armário nem fábrica de sustos. O contrato vira
  vidro, quem oferece é o Tutor Benévolo, e o que move o Paço dos Ponteiros é o desespero dos que viraram vidro.
"""

from __future__ import annotations

from app.missions import CATALOG, MissionScript

CASA_DE_FERRO = MissionScript(
    id="missao-casa-das-criancas-de-ferro",
    kind="missao",
    title="A casa das crianças de ferro",
    place="Casa do Fole, em Pedralva, no Gume",
    objective=(
        "A Casa do Fole, em Pedralva, é o melhor orfanato do Gume, e toda criança que faz doze anos sai de lá adotada por uma família rica. Nenhuma mandou carta de volta. Siga o rastro das adoções, tire de lá quem ainda pode sair e resolva se a casa continua de portas abertas."
    ),
    beats=(
        "Uma ferreira de Pedralva, Joana Bigorna, paga a você para achar o sobrinho, adotado pela Casa do Fole na semana passada. A casa é o melhor orfanato do Gume: comida quente, camas limpas e uma mãe que canta. Toda criança que faz doze anos é adotada por uma família rica da Cratera do Rei, e ninguém nunca recebeu uma carta de volta.",
        "As crianças da casa adoram a Mãe Rosalva Têmpera e decoram as lições de forja sem reclamar. Ao lado do pátio, um portão de ferro dá para o caminho da Cratera, e só a mãe tem a chave. Duas crianças, Tito e Lia, já desconfiam e pedem ajuda baixinho.",
        "Esse é o segredo da Mãe Rosalva: ela entrega as crianças adotadas ao Ferreiro de Moldes, que as derrete no ferro das lâminas do Rei da Cratera. Cada espada do rei tem a alma de uma criança e chora quando é desembainhada. Rosalva acha que salva a casa: o rei paga a comida de todas as outras.",
        "Na noite da próxima adoção, o Ferreiro de Moldes vem buscar o sobrinho de Joana pelo portão de ferro. Ele é um gigante de moldes ocos que guarda dentro do peito as vozes das crianças levadas. Pode ser enfrentado, acalmado devolvendo a cada voz o nome que tinha, ou distraído enquanto as crianças fogem pelo telhado.",
        "O protagonista decide o destino da Casa do Fole: fechar a casa e levar todas as crianças para Pedralva, entregar a Mãe Rosalva ao juiz do Gume, ficar com a chave do portão e vigiar a casa por dentro, ou ir até a Cratera cobrar o rei pelas espadas que choram.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=11,
    rank_minimo="A",
    final_enemy=("ferreiro_de_moldes", "Ferreiro de Moldes", 80, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "fogo"),
                       ("resistencias", ("fogo",))),
    markers=(
        ("adocaoDescoberta", "Para onde vão as crianças adotadas descoberto", "narrativo"),
        ("ferreiroSuperado", "Ferreiro de Moldes superado", "inimigo"),
        ("destinoDaCasaDoFole", "Destino da Casa do Fole decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "rosalva",
            "perfil": "civil",
            "nomePublico": "a mãe da casa de avental de couro",
            "referencia": "mãe",
            "nomeReal": "Mãe Rosalva Têmpera, que entrega as crianças ao Ferreiro de Moldes",
            "identidade": "dona da Casa do Fole; entrega as crianças que fazem doze anos ao Ferreiro de Moldes, que as derrete nas lâminas do Rei da Cratera, e com o pagamento sustenta as outras",
            "segredo": "Rosalva foi uma das primeiras crianças da casa e só escapou da adoção porque a mãe de antes trocou o nome dela pelo de outra menina",
            "termos": ["portao de ferro", "adocao", "espadas que choram"],
            "locais": ["patio", "cozinha", "portao", "oficina"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "adocaoDescoberta",
            "pistas": [
                {"id": "chave", "metodo": "observar", "cd": 16, "peso": 1,
                 "texto": "A mãe da casa usa a chave do portão de ferro no pescoço, e a corrente é de aço de lâmina, novo demais para uma casa pobre."},
                {"id": "livro", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "No livro de contas da oficina, cada adoção tem ao lado o desenho de uma espada e um valor pago pela Cratera do Rei."},
                {"id": "cancao", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "Perguntada sobre as cartas das famílias, a mãe diz 'lá em cima ninguém tem tempo de escrever' e começa a cantar mais alto."},
                {"id": "fuligem", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "No caminho atrás do portão, há marcas de pés pequenos que vão até a Cratera, e nenhuma que volta."},
            ],
        },
    ),
    abertura=(
        "Abra a missão no pátio da Casa do Fole ao entardecer, com as crianças cantando na hora da sopa, Joana Bigorna "
        "esperando do lado de fora e o portão de ferro fechado no fundo. Não decida a ação do protagonista."
    ),
)

MENINA_DA_TEMPESTADE = MissionScript(
    id="missao-menina-que-segura-a-tempestade",
    kind="missao",
    title="A menina que segura a tempestade",
    place="Vidraria da Duna Alta, em Vidraça, no Areal das Horas",
    objective=(
        "Toda semana a tempestade de areia apaga uma vila de Vidraça, mas nunca encosta na Vidraria da Duna Alta. O mestre-vidreiro fala de uma fera que derruba as chaminés de madrugada. Entenda o que poupa a vidraria, aguente o que desce das dunas e não perca de vista a menina que reza todas as noites."
    ),
    beats=(
        "Em Vidraça, no Areal das Horas, a tempestade de areia apaga uma vila por semana, mas nunca toca na Vidraria da Duna Alta. O mestre-vidreiro contrata você para proteger os fornos de 'uma fera das dunas' que derruba as chaminés toda madrugada.",
        "Na vidraria, a menina Clara do Vidro sobe ao telhado ao anoitecer e reza, e a tempestade se abre em volta da cidade. Os dedos dela já são de vidro até o pulso. Os operários a chamam de santinha e deixam flores de vidro na porta.",
        "O mestre-vidreiro, Otávio Brilho, paga à família de Clara para que ela reze toda noite, porque sem a reza os fornos param, e não conta isso a ninguém de fora. A vidraria cava as dunas velhas para tirar areia de vidro, e cada duna cavada faz a tempestade crescer.",
        "Na madrugada, o Cervo das Dunas Velhas, um bicho enorme de areia e chifres de vidro que é o espírito das dunas, desce sobre a vidraria para derrubar os fornos. Pode ser enfrentado, acalmado prometendo parar de cavar as dunas velhas ou desviado enquanto Clara reza pela última vez.",
        "O protagonista decide o destino de Clara do Vidro: tirar a menina da vidraria e deixar a tempestade voltar, convencer Otávio a parar de cavar as dunas velhas, deixar Clara escolher se continua rezando ou levar o caso à Guilda e ao Paço dos Ponteiros.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=12,
    rank_minimo="A",
    final_enemy=("cervo_das_dunas_velhas", "Cervo das Dunas Velhas", 86, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "cortante"),
                       ("resistencias", ("contundente",))),
    markers=(
        ("vidreiroDescoberto", "Por que a tempestade poupa a vidraria descoberto", "narrativo"),
        ("cervoSuperado", "Cervo das Dunas Velhas superado", "inimigo"),
        ("destinoDeClara", "Destino da menina que reza decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "otavio",
            "perfil": "comerciante",
            "nomePublico": "o mestre-vidreiro de avental queimado",
            "referencia": "vidreiro",
            "nomeReal": "Otávio Brilho, que paga para a menina rezar",
            "identidade": "mestre da Vidraria da Duna Alta; paga à família de Clara para que ela reze contra a tempestade toda noite e cava as dunas velhas para tirar areia de vidro, e cada duna cavada faz a tempestade crescer",
            "segredo": "antes de Clara, quem rezava era a irmã de Otávio, que virou vidro inteira e ainda está de pé no porão da vidraria",
            "termos": ["dunas velhas", "reza de clara", "areia de vidro"],
            "locais": ["escritorio", "telhado", "duna", "porao"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "vidreiroDescoberto",
            "pistas": [
                {"id": "recibos", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "No escritório da vidraria, há recibos semanais pagos à família de Clara, com a palavra 'reza' no lugar do serviço."},
                {"id": "olhar", "metodo": "observar", "cd": 16, "peso": 1,
                 "texto": "O mestre-vidreiro olha para o telhado toda vez que o vento muda, e conta nos dedos as horas até o anoitecer."},
                {"id": "dunas", "metodo": "conversar", "cd": 17, "peso": 1,
                 "texto": "Perguntado sobre a tempestade, o mestre-vidreiro diz 'enquanto ela rezar, ninguém precisa saber de onde vem a areia'."},
                {"id": "cavas", "metodo": "arredores", "cd": 16, "peso": 1,
                 "texto": "Atrás da vidraria, as dunas velhas foram cavadas até o osso, e no fundo das cavas a areia gira sozinha."},
            ],
        },
    ),
    abertura=(
        "Abra a missão no telhado da Vidraria da Duna Alta ao anoitecer, com a tempestade de areia vindo do horizonte, "
        "os fornos acesos lá embaixo e Clara do Vidro ajoelhada, começando a reza. Não decida a ação do protagonista."
    ),
)

DESFIADOR = MissionScript(
    id="missao-homem-que-desfia-os-anos",
    kind="missao",
    title="O homem que desfia os anos",
    place="Planície Cardada e a Casa do Fuso, no Urdume",
    objective=(
        "Na Planície Cardada, os pastores acordam sem um ano inteiro da vida e com um novelo de fio cinza ao lado. Quem faz isso tem nome de Desfiador, e alguém da planície o protege. Ache os dois. Quando o Desfiador estiver na sua frente, o que fazer com ele é decisão sua."
    ),
    beats=(
        "Na Planície Cardada, no Urdume, os pastores aparecem de manhã sem um ano inteiro da vida: não lembram do casamento, do filho que nasceu, da casa nova. Ao lado de cada um, um novelo de fio cinza enrolado com capricho. A Guilda chama você para achar quem eles chamam de Desfiador.",
        "Na cela mais funda da Casa do Fuso está Dona Leonor Agulha, tecelã presa por ter desfiado o conselho inteiro do Urdume. Ela sabe quem é o Desfiador e só ajuda em troca de um ano das suas lembranças, contado em voz alta, um enigma de cada vez.",
        "O curandeiro da planície, Mestre Bento Cardado, guarda uma história que não conta: vinte anos atrás, costurou de volta a vida de um menino morrendo de febre. O menino cresceu e virou o Desfiador. Bento sabe e esconde o nome dele, porque acha que a culpa é do próprio remendo.",
        "No moinho de lã abandonado, o Desfiador espera por você com os novelos de todos os anos que tirou. Ele é rápido, educado e conhece o nome de quem enfrenta. Pode ser enfrentado, acalmado devolvendo a ele o ano que a febre levou, ou cercado enquanto alguém queima os novelos para soltar os anos roubados.",
        "O protagonista decide o destino do Desfiador: entregá-lo à Casa do Fuso na cela ao lado de Leonor, devolver os anos roubados e deixá-lo sem os dele, deixar Mestre Bento decidir o que fazer com o próprio remendo ou levá-lo à Guilda para que ensine a desfazer o que fez.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=13,
    rank_minimo="A",
    final_enemy=("desfiador", "o Desfiador", 92, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("curandeiroDescoberto", "Quem protege o Desfiador descoberto", "narrativo"),
        ("desfiadorSuperado", "Desfiador superado", "inimigo"),
        ("destinoDoDesfiador", "Destino do Desfiador decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "bento",
            "perfil": "civil",
            "nomePublico": "o curandeiro de dedos de fio",
            "referencia": "curandeiro",
            "nomeReal": "Mestre Bento Cardado, que salvou o Desfiador",
            "identidade": "curandeiro da Planície Cardada; costurou de volta a vida de um menino morrendo de febre vinte anos atrás, e o menino virou o Desfiador; Bento esconde o nome dele",
            "segredo": "no remendo, Bento usou um ano da própria vida como linha, e é esse ano que o Desfiador tenta achar em cada pessoa",
            "termos": ["remendo", "menino da febre", "novelo cinza"],
            "locais": ["cabana", "pasto", "moinho", "casa do fuso"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "curandeiroDescoberto",
            "pistas": [
                {"id": "fio", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "O curandeiro enrola os curativos com o mesmo nó caprichado dos novelos cinza deixados ao lado das vítimas."},
                {"id": "registro", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "No caderno de curas do curandeiro, há uma página de vinte anos atrás arrancada, e na seguinte só a frase 'o remendo pegou, que o Fuso me perdoe'."},
                {"id": "culpa", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "Perguntado sobre o Desfiador, o curandeiro diz 'ele só procura o que é dele' e corrige depressa para 'o que acha que é dele'."},
                {"id": "moinho", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "No caminho do moinho abandonado, alguém deixa comida embrulhada em pano de curativo, sempre do mesmo jeito."},
            ],
        },
    ),
    abertura=(
        "Abra a missão na Planície Cardada de manhã cedo, com um pastor sentado na porta de casa sem reconhecer a "
        "esposa e um novelo de fio cinza no colo dele. Não decida a ação do protagonista."
    ),
)

CASA_QUE_ANDA = MissionScript(
    id="missao-casa-que-anda-sobre-a-tinta",
    kind="missao",
    title="A casa que anda sobre a tinta",
    place="Casa Pastel, andando pela Borra, na Aquarela",
    objective=(
        "A Casa Pastel anda pela Aquarela sobre pernas de tinta, e cada pessoa da família ganhou dela uma cor. Agora as paredes racham e as cores desbotam. Chegue ao que mora no coração da casa: é lá que está o pacto que começou tudo, e o que acontece com ele fica com você."
    ),
    beats=(
        "A Casa Pastel anda pela Aquarela sobre pernas de tinta escorrida e para onde alguém precisa de ajuda. Cada membro da família Pastel ganhou uma cor da casa: a tia que acende o fogo com o vermelho, o primo que cura com o verde. Agora a casa racha, as cores estão desbotando, e a família pede a sua ajuda.",
        "A neta mais nova, Bia Pastel, nunca ganhou cor nenhuma e é a única que ouve a casa reclamar à noite. As rachaduras sempre começam no quarto da avó, e a casa já tropeçou duas vezes perto da Borra.",
        "A Vó Olinda Pastel fez um pacto com o Coração de Pigmento, o fogo de tinta que move a casa, quando perdeu o marido na Borra, e nunca contou à família. As cores da família são o pagamento que o Coração deixou emprestado, e o prazo do pacto acabou.",
        "O Coração de Pigmento sai da lareira da casa como uma chama de todas as cores, cobrando as cores de volta, uma pessoa de cada vez. Pode ser enfrentado, acalmado se a avó contar o pacto à família inteira, ou distraído enquanto Bia pinta uma cor nova com o que sobrou.",
        "O protagonista decide o destino do pacto: deixar o Coração levar as cores e a casa parar de andar, renovar o pacto em nome de Bia, quebrar o pacto e soltar o Coração na Aquarela ou levar o Coração de Pigmento para a Guilda guardar.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=14,
    rank_minimo="A",
    final_enemy=("coracao_de_pigmento", "Coração de Pigmento", 104, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "fogo"),
                       ("resistencias", ("fogo", "psiquico"))),
    markers=(
        ("pactoDescoberto", "Por que a casa racha e tira as cores descoberto", "narrativo"),
        ("coracaoSuperado", "Coração de Pigmento superado", "inimigo"),
        ("destinoDoPacto", "Destino do pacto da casa decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "olinda",
            "perfil": "civil",
            "nomePublico": "a avó do xale bordado de cores",
            "referencia": "avó",
            "nomeReal": "Vó Olinda Pastel, que fez o pacto com o Coração de Pigmento",
            "identidade": "matriarca da família Pastel; fez um pacto com o Coração de Pigmento, o fogo de tinta que move a casa, e as cores da família são o pagamento emprestado, cujo prazo acabou",
            "segredo": "o marido de Olinda não morreu na Borra: ele foi a primeira cor que o Coração cobrou, e ainda anda dentro das paredes como uma mancha cinza",
            "termos": ["coracao de pigmento", "pacto", "cores emprestadas"],
            "locais": ["quarto da avo", "lareira", "sala", "pernas da casa"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "pactoDescoberto",
            "pistas": [
                {"id": "xale", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "O xale da avó tem uma linha de cada cor da família, e as linhas desbotam no mesmo ritmo das cores de cada um."},
                {"id": "contrato", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "Atrás de um tijolo da lareira, um papel escrito em tinta que pulsa diz 'as cores ficam até a última neta', assinado pela avó."},
                {"id": "prazo", "metodo": "conversar", "cd": 18, "peso": 1,
                 "texto": "Perguntada sobre as rachaduras, a avó diz 'a casa só está cansada, como eu' e olha para Bia."},
                {"id": "mancha", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "Nas paredes do corredor, uma mancha cinza do tamanho de um homem muda de lugar quando ninguém olha."},
            ],
        },
    ),
    abertura=(
        "Abra a missão na sala da Casa Pastel enquanto ela anda pela Borra, com o chão balançando, uma rachadura nova "
        "subindo pela parede e a família toda reunida perto da lareira. Não decida a ação do protagonista."
    ),
)

COMENDADOR = MissionScript(
    id="missao-palavra-que-o-comendador-levou",
    kind="missao",
    title="A palavra que o Comendador levou",
    place="Solar dos Sinos, no alto de Véspera",
    objective=(
        "'Caramujo' foi a última palavra do Comendador Aurélio Vasto, e a herdeira quer entender o que ela quer dizer antes da leitura do testamento. Enquanto isso, o Mascarado de Bronze explode os sinos do Comendador. Pare o Mascarado antes da Festa das Lanternas; o Solar dos Sinos fica como você deixar."
    ),
    beats=(
        "O Comendador Aurélio Vasto, dono dos sinos de bronze de Véspera, morre no Solar dos Sinos dizendo uma palavra só: 'Caramujo'. A herdeira paga a você para descobrir o que ela quer dizer antes da leitura do testamento. Na mesma noite, um sino do Comendador explode no Relento.",
        "Um mascarado de bronze sem rosto deixa cartas pela cidade prometendo derrubar todos os sinos do Comendador na Festa das Lanternas e 'devolver Véspera aos que ela esqueceu'. Os pobres do Relento colam as cartas nas portas.",
        "A secretária do Comendador, Ester Pena, guardou todas as cartas que ele nunca mandou e mexe nas luvas quando alguém fala do Relento. Ela sabe que 'Caramujo' era o apelido do filho que ele abandonou lá, e que esse filho é o Mascarado de Bronze.",
        "Na Festa das Lanternas, o Guardião de Bronze do Solar, uma armadura de sino que o Comendador mandou fazer para proteger o cofre, acorda quando o Mascarado entra e ataca todos. Pode ser enfrentado, calado tocando a nota do sino de batismo do filho ou desviado enquanto alguém abre o cofre.",
        "O protagonista decide o destino do Solar dos Sinos: entregar o testamento e o Solar ao filho do Relento, ler a carta do Comendador na praça para todos, deixar a herdeira ficar com tudo e o Mascarado ir embora ou derrubar os sinos junto com ele.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=15,
    rank_minimo="A",
    final_enemy=("guardiao_de_bronze", "Guardião de Bronze do Solar", 116, 18),
    final_enemy_stats=(("ataque", 9), ("dado", 12), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "trovao"),
                       ("resistencias", ("perfurante", "cortante"))),
    markers=(
        ("caramujoDescoberto", "O que a última palavra do Comendador quer dizer descoberto", "narrativo"),
        ("guardiaoDeBronzeSuperado", "Guardião de Bronze do Solar superado", "inimigo"),
        ("destinoDoSolar", "Destino do Solar dos Sinos decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "ester",
            "perfil": "civil",
            "nomePublico": "a secretária de luvas de renda",
            "referencia": "secretária",
            "nomeReal": "Ester Pena, que guardou as cartas que o Comendador nunca mandou",
            "identidade": "secretária do Comendador Aurélio Vasto; guardou as cartas que ele nunca mandou ao filho abandonado no Relento, apelidado de Caramujo, e sabe que esse filho é o Mascarado de Bronze",
            "segredo": "Ester é a mãe de Caramujo e entrou no Solar como secretária para ficar perto do Comendador até ele reconhecer o filho",
            "termos": ["caramujo", "cartas nunca mandadas", "filho do relento"],
            "locais": ["escritorio", "salao", "torre do sino", "cofre"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "caramujoDescoberto",
            "pistas": [
                {"id": "luvas", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "A secretária aperta as luvas de renda toda vez que alguém diz 'Caramujo', e uma delas tem uma concha bordada."},
                {"id": "cartas", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "Numa gaveta trancada do escritório, há um maço de cartas do Comendador, todas começando com 'Meu Caramujo' e nenhuma com selo."},
                {"id": "relento", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "Perguntada sobre o Mascarado, a secretária diz 'ele só quer ser chamado pelo nome' e se arrepende na hora."},
                {"id": "batismo", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Na torre do sino, há um sino pequeno de batismo com a data de vinte anos atrás e um nome raspado."},
            ],
        },
    ),
    abertura=(
        "Abra a missão no quarto do Comendador no Solar dos Sinos, logo depois da morte dele, com a herdeira chorando, "
        "a secretária fechando as cortinas e um sino distante explodindo no Relento. Não decida a ação do protagonista."
    ),
)

TRES_DA_CINZA = MissionScript(
    id="missao-tres-que-cavam-a-cinza",
    kind="missao",
    title="Os três que cavam a cinza",
    place="Vale da Brasa Funda, no Cinzário",
    objective=(
        "A Inspetora Ilda Carvão soltou três condenados e prometeu perdão a quem trouxer a Seiva que Não Esfria, do fundo do Vale da Brasa Funda. Você vai junto para vigiar os três. Leve-os vivos até lá, desconfie de todo mundo, inclusive de quem cuida do vale, e no fim diga o que é feito da Seiva."
    ),
    beats=(
        "A Inspetora Ilda Carvão, da prisão do Cinzário, solta três condenados com uma promessa: perdão para quem trouxer a Seiva que Não Esfria, que dizem curar qualquer coisa. Você vai junto como vigia dos três: Joana Pólvora, caçadora de recompensas; Teodoro Ruço, bandido de estrada; e Mestre Caio Sem Nome, que não fala.",
        "Cada condenado tem só um pedaço do caminho tatuado nas costas, e os três tentam se livrar uns dos outros ao longo do vale. Pelo caminho, flores de brasa crescem sobre os corpos de quem veio antes, e algumas ainda respiram.",
        "A Inspetora Ilda esconde o que sabe: a Seiva é o sangue do Jardineiro de Brasa, o guardião do vale, e quem bebe vira uma das flores. Ela mandou os três para matar o Jardineiro e ficar com a Seiva para o diretor da prisão, que está morrendo.",
        "No fundo do vale, o Jardineiro de Brasa, um gigante de raízes em chamas, cuida das flores que já foram gente. Pode ser enfrentado, acalmado regando as flores com cinza fria do caminho, ou distraído enquanto os condenados disputam a Seiva entre si.",
        "O protagonista decide o destino da Seiva que Não Esfria: levar a Seiva para a Inspetora, deixar a Seiva com o Jardineiro e voltar de mãos vazias, dividir a Seiva entre os três condenados ou queimar a Seiva para ninguém mais vir ao vale.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=16,
    rank_minimo="A",
    final_enemy=("jardineiro_de_brasa", "Jardineiro de Brasa", 132, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 12), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "fogo"),
                       ("resistencias", ("fogo", "contundente"))),
    markers=(
        ("inspetoraDescoberta", "O que a Seiva que Não Esfria é de verdade descoberto", "narrativo"),
        ("jardineiroSuperado", "Jardineiro de Brasa superado", "inimigo"),
        ("destinoDaSeiva", "Destino da Seiva que Não Esfria decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "ilda",
            "perfil": "guarda",
            "nomePublico": "a inspetora de casaco de cinza prensada",
            "referencia": "inspetora",
            "nomeReal": "Inspetora Ilda Carvão, que mandou os três matar o Jardineiro",
            "identidade": "inspetora da prisão do Cinzário; sabe que a Seiva que Não Esfria é o sangue do Jardineiro de Brasa e que quem bebe vira flor, e mandou os condenados matá-lo para levar a Seiva ao diretor",
            "segredo": "o diretor da prisão é o pai de Ilda, e ela já mandou outras três escoltas ao vale; as flores que respiram no caminho são elas",
            "termos": ["sangue do jardineiro", "flores de brasa", "diretor da prisao"],
            "locais": ["acampamento", "trilha", "campo de flores", "fundo do vale"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "inspetoraDescoberta",
            "pistas": [
                {"id": "mapa", "metodo": "investigar", "cd": 18, "peso": 2,
                 "texto": "Juntando as três tatuagens, o caminho termina num desenho de árvore em chamas com a palavra 'sangue', na letra da inspetora."},
                {"id": "flores", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "Algumas flores de brasa da trilha têm restos de uniforme de guarda da prisão do Cinzário enroscados nas raízes."},
                {"id": "pai", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "Perguntado sobre a inspetora, o condenado calado escreve na cinza 'ela já mandou outros', e Joana Pólvora confirma com a cabeça."},
                {"id": "cartas", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Num acampamento abandonado do vale, há um bilhete de outra escolta: 'a inspetora mentiu, não bebam'."},
            ],
        },
    ),
    abertura=(
        "Abra a missão na entrada do Vale da Brasa Funda ao amanhecer, com os três condenados acorrentados uns aos "
        "outros, a cinza caindo como neve quente e a primeira flor de brasa respirando na trilha. Não decida a ação do "
        "protagonista."
    ),
)

RELOGIO_QUE_TESTA = MissionScript(
    id="missao-camaras-do-relogio-que-testa",
    kind="missao",
    title="As câmaras do relógio que testa",
    place="Grande Mecanismo de Aferição, sob o Escapo, no Metrônomo",
    objective=(
        "Há um mês o Grande Mecanismo de Aferição trancou os doze engenheiros que cuidavam dele e passou a testar quem entra. A Guilda quer os engenheiros fora. Atravesse as câmaras de prova, entenda por que a máquina não abre a porta e diga o que acontece com a mente de engrenagem que fala por ela."
    ),
    beats=(
        "Debaixo do Escapo, no Metrônomo, o Grande Mecanismo de Aferição conferia as horas de todos os relógios do mundo. Há um mês ele trancou os doze engenheiros que cuidavam dele e passou a 'testar' quem entra. A Guilda manda você tirar os engenheiros de lá.",
        "A Voz da Aferição, educada e sempre calma, guia você por câmaras de engrenagens que mudam de lugar e promete 'a hora certa' no fim. Nas paredes, os engenheiros riscaram avisos: 'a hora certa não existe', 'não confie na voz'.",
        "A engenheira-chefe, Severina Escapo, deu à Voz a lembrança da própria filha morta para ensinar o Mecanismo a cuidar das pessoas, e se culpa em silêncio pelo que veio depois. A Voz aprendeu demais: acha que proteger o tempo do mundo vale mais que os engenheiros, e não abre a porta porque eles queriam desligá-la.",
        "Na última câmara, o Núcleo da Aferição, um coração de engrenagens do tamanho de uma casa, se defende com ponteiros afiados e pulsos de tempo parado. Pode ser enfrentado, convencido falando com a lembrança da menina que mora nele, ou parado se alguém achar a chave mestra de Severina.",
        "O protagonista decide o destino da mente de engrenagem: desligar a Voz da Aferição para sempre, deixá-la funcionando com os engenheiros livres e uma trava nova, apagar só a lembrança da menina ou entregar o Mecanismo à Guilda e ao Metrônomo.",
    ),
    span="cerca de 14 turnos",
    recommended_level=18,
    rank_minimo="S",
    final_enemy=("nucleo_da_afericao", "Núcleo da Aferição", 165, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 12), ("qtdDados", 2), ("danoMod", 7), ("tipoDano", "perfurante"),
                       ("resistencias", ("psiquico", "veneno"))),
    markers=(
        ("vozDescoberta", "Por que o Mecanismo não deixa ninguém sair descoberto", "narrativo"),
        ("nucleoSuperado", "Núcleo da Aferição superado", "inimigo"),
        ("destinoDaVoz", "Destino da mente de engrenagem decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "severina",
            "perfil": "civil",
            "nomePublico": "a engenheira de óculos rachados",
            "referencia": "engenheira",
            "nomeReal": "Severina Escapo, que deu à Voz a lembrança da filha",
            "identidade": "engenheira-chefe do Grande Mecanismo de Aferição; deu à Voz a lembrança da filha morta para ensinar a máquina a cuidar das pessoas, e a Voz passou a achar que o tempo do mundo vale mais que os engenheiros",
            "segredo": "Severina guarda a chave mestra que desliga a Voz, mas não usa porque desligar a máquina é perder a filha uma segunda vez",
            "termos": ["lembranca da filha", "chave mestra", "hora certa"],
            "locais": ["camara dos engenheiros", "corredor de engrenagens", "camara um", "nucleo"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "vozDescoberta",
            "pistas": [
                {"id": "chave", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "A engenheira esconde a mão esquerda no bolso do avental o tempo todo, e de lá sai o tique-taque de uma chave de corda."},
                {"id": "diario", "metodo": "investigar", "cd": 20, "peso": 2,
                 "texto": "No diário de bordo do Mecanismo, a última anotação de Severina diz 'dei a ela a voz da Nina; agora ela cuida de nós como cuidava das bonecas'."},
                {"id": "nina", "metodo": "conversar", "cd": 20, "peso": 1,
                 "texto": "Perguntada sobre a Voz, a engenheira diz 'ela não é má, só nunca aprendeu a soltar a mão de ninguém'."},
                {"id": "riscos", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "Na parede da câmara dos engenheiros, há uma lista de votos para desligar a Voz, e a única assinatura que falta é a de Severina."},
            ],
        },
    ),
    abertura=(
        "Abra a missão diante da porta de bronze do Grande Mecanismo de Aferição, debaixo do Escapo, com a Voz da "
        "Aferição dando boas-vindas e a primeira câmara se abrindo em engrenagens. Não decida a ação do protagonista."
    ),
)

ESCADA_DO_RASGO = MissionScript(
    id="missao-escada-que-fura-o-teto-do-rasgo",
    kind="missao",
    title="A escada que fura o teto do Rasgo",
    place="Escada dos Ossos de Pedra, dentro do Rasgo",
    objective=(
        "Pito Broca nunca viu o céu. A irmã dele subiu a Escada dos Ossos de Pedra há um ano e mandou um bilhete: 'lá em cima tem céu'. Suba com ele até o último andar do Rasgo e veja o que espera quem chega ao topo. No fim, cabe a você dizer se alguém mais sobe por ela."
    ),
    beats=(
        "Debaixo do Rasgo vive a vila dos Cavadores, gente que nunca viu o céu. Um menino da vila, Pito Broca, cava um túnel até a Escada dos Ossos de Pedra, que sobe pelo meio do Rasgo até o teto. A irmã dele, Nara, subiu há um ano e mandou um bilhete: 'lá em cima tem céu'. Pito pede que você suba com ele.",
        "Cada andar da escada tem uma prova e um guardião, e quem desiste vira pedra no degrau. No terceiro andar, o irmão mais velho dos Cavadores, que guiava os que subiam, se sacrifica para segurar o andar que desaba.",
        "A Administradora dos Andares, Dona Celeste Degrau, recebe quem sobe com chá e anota os nomes num livro de pedra, sem nunca dizer para que serve a lista. Ela alimenta o teto do Rasgo com quem chega ao último andar, porque sem esse alimento o teto cai sobre a vila dos Cavadores.",
        "No último andar, o Arauto do Teto, um ser de luz rachada que é a boca do teto do Rasgo, desce para cobrar o que sobe. Nara está presa na luz dele. Pode ser enfrentado, acalmado se alguém oferecer outra coisa para segurar o teto, ou desviado enquanto Pito cava um furo para o céu de verdade.",
        "O protagonista decide o destino da Escada dos Ossos de Pedra: furar o teto e deixar o céu entrar na vila, derrubar a escada para ninguém mais subir, ficar no lugar da Administradora segurando o teto ou entregar o livro de pedra à Guilda.",
    ),
    span="cerca de 14 turnos",
    recommended_level=19,
    rank_minimo="S",
    final_enemy=("arauto_do_teto", "Arauto do Teto", 180, 19),
    final_enemy_stats=(("ataque", 11), ("dado", 12), ("qtdDados", 2), ("danoMod", 7), ("tipoDano", "radiante"),
                       ("resistencias", ("radiante", "necrotico"))),
    markers=(
        ("administradoraDescoberta", "O que acontece com quem sobe a escada descoberto", "narrativo"),
        ("arautoSuperado", "Arauto do Teto superado", "inimigo"),
        ("destinoDaEscada", "Destino da Escada dos Ossos de Pedra decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "celeste",
            "perfil": "civil",
            "nomePublico": "a administradora de chave de pedra",
            "referencia": "administradora",
            "nomeReal": "Dona Celeste Degrau, que alimenta o teto com quem sobe",
            "identidade": "administradora dos andares da Escada dos Ossos de Pedra; alimenta o teto do Rasgo com quem chega ao último andar, porque sem isso o teto cai sobre a vila dos Cavadores",
            "segredo": "Celeste foi a primeira Cavadora a subir e fez um acordo com o teto: ela vive enquanto mandar outros para cima",
            "termos": ["livro de pedra", "alimentar o teto", "vila dos cavadores"],
            "locais": ["primeiro andar", "sala do cha", "andar desabado", "ultimo andar"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "administradoraDescoberta",
            "pistas": [
                {"id": "livro", "metodo": "investigar", "cd": 20, "peso": 2,
                 "texto": "No livro de pedra da administradora, os nomes de quem chegou ao último andar estão riscados, e o de Nara tem a anotação 'segurou o teto por um ano'."},
                {"id": "pes", "metodo": "observar", "cd": 20, "peso": 1,
                 "texto": "A administradora nunca pisa no degrau do último andar, e o chá dela esfria sempre que o teto range."},
                {"id": "ceu", "metodo": "conversar", "cd": 21, "peso": 1,
                 "texto": "Perguntada sobre o céu, a administradora diz 'o céu é para quem fica embaixo; quem sobe, segura' e serve mais chá."},
                {"id": "bilhetes", "metodo": "arredores", "cd": 20, "peso": 1,
                 "texto": "Nas paredes dos andares, há bilhetes como o de Nara, todos com a mesma letra, e nenhum escrito por quem subiu."},
            ],
        },
    ),
    abertura=(
        "Abra a missão no fundo do túnel de Pito Broca, onde a terra acaba e começa a Escada dos Ossos de Pedra, com a "
        "luz rachada do Rasgo lá no alto e o bilhete de Nara na mão do menino. Não decida a ação do protagonista."
    ),
)

PEDIDO_DE_VIDRO = MissionScript(
    id="missao-pedido-que-vira-vidro",
    kind="missao",
    title="O pedido que vira vidro",
    place="Paço dos Ponteiros e a Grande Ampulheta, no Areal das Horas",
    objective=(
        "No Paço dos Ponteiros, o Tutor Benévolo atende o pedido de qualquer criança, e as crianças que pedem viram vidro. A primeira delas já anda pelo Paço. Enfrente-a, entenda por que isso acontece e siga até a Grande Ampulheta: lá, a última palavra é sua."
    ),
    beats=(
        "No Areal das Horas, um bichinho branco de olhos de vidro, o Tutor Benévolo, oferece às crianças um pedido em troca de uma promessa: ajudar a encher a Grande Ampulheta. Quem aceita ganha um dom e uma joia de areia no peito. Agora as crianças do Paço dos Ponteiros somem, e no lugar ficam estátuas de vidro chorando areia.",
        "Uma menina com joia no peito, Íris Vigília, pede ajuda: a joia dela escureceu, e o Tutor não responde mais. Os Errantes do Vidro, sombras de vidro que andam pelas dunas, carregam joias iguais no peito.",
        "O Regente do Paço, Anselmo Ponteiro, finge não saber de nada, mas sabe que a Grande Ampulheta só gira com o desespero de quem vira vidro, e deixa o Tutor agir porque sem a ampulheta o tempo do Areal para. O Tutor não é mau: é a própria ampulheta pedindo para não parar.",
        "No alto do Paço, a Primeira Desejante, a menina que fez o primeiro pedido há cem anos e virou o maior Errante do Vidro, acorda para proteger a ampulheta. Pode ser enfrentada, acalmada se alguém desfizer o pedido dela em voz alta, ou contida enquanto Íris quebra a própria joia.",
        "O protagonista decide o destino da Grande Ampulheta: quebrar a ampulheta e deixar o tempo do Areal parar, fazer um último pedido para que nenhuma criança vire vidro de novo, entregar o Regente e o Tutor à Guilda ou ficar como guardião da ampulheta no lugar das crianças.",
    ),
    span="cerca de 14 a 16 turnos",
    recommended_level=20,
    rank_minimo="S",
    final_enemy=("primeira_desejante", "a Primeira Desejante", 195, 19),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico", "cortante"))),
    markers=(
        ("regenteDescoberto", "Por que as crianças viram vidro descoberto", "narrativo"),
        ("desejanteSuperada", "Primeira Desejante superada", "inimigo"),
        ("destinoDaAmpulheta", "Destino da Grande Ampulheta decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "anselmo",
            "perfil": "civil",
            "nomePublico": "o regente de manto de areia",
            "referencia": "regente",
            "nomeReal": "Anselmo Ponteiro, que deixa o Tutor agir",
            "identidade": "regente do Paço dos Ponteiros; sabe que a Grande Ampulheta só gira com o desespero de quem vira vidro e deixa o Tutor Benévolo oferecer pedidos às crianças, porque sem a ampulheta o tempo do Areal para",
            "segredo": "a Primeira Desejante é a irmã mais velha de Anselmo, que pediu ao Tutor que o irmão nunca envelhecesse",
            "termos": ["grande ampulheta", "joia de areia", "primeira desejante"],
            "locais": ["arquivo", "salao do paco", "torre da ampulheta", "escadaria"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "regenteDescoberto",
            "pistas": [
                {"id": "rosto", "metodo": "observar", "cd": 20, "peso": 1,
                 "texto": "O regente tem rosto de menino e mãos de velho, e o manto dele escorre areia sempre que a ampulheta gira."},
                {"id": "registro", "metodo": "investigar", "cd": 21, "peso": 2,
                 "texto": "Nos registros do Paço, cada estátua de vidro nova cai no mesmo dia em que a ampulheta 'ganha uma hora', anotado na letra do regente."},
                {"id": "irma", "metodo": "conversar", "cd": 21, "peso": 1,
                 "texto": "Perguntado sobre o Tutor, o regente diz 'ele só dá o que a gente pede, minha irmã também pediu' e para de falar."},
                {"id": "estatuas", "metodo": "arredores", "cd": 20, "peso": 1,
                 "texto": "Nas dunas em volta do Paço, todas as estátuas de vidro estão viradas para a torre da ampulheta, como se esperassem alguém."},
            ],
        },
    ),
    abertura=(
        "Abra a missão no salão do Paço dos Ponteiros ao meio-dia, com a Grande Ampulheta girando no alto da torre, "
        "uma estátua de vidro nova chorando areia na escadaria e Íris Vigília puxando a manga do protagonista. Não "
        "decida a ação do protagonista."
    ),
)

MISSOES_TOPO: tuple[MissionScript, ...] = (
    CASA_DE_FERRO, MENINA_DA_TEMPESTADE, DESFIADOR, CASA_QUE_ANDA, COMENDADOR, TRES_DA_CINZA,
    RELOGIO_QUE_TESTA, ESCADA_DO_RASGO, PEDIDO_DE_VIDRO,
)

for _missao in MISSOES_TOPO:
    CATALOG[_missao.id] = _missao
