"""Contratos da Guilda do Arremate (Guilda, Fase 2b): 9 missões curtas, de E até A.

Cada contrato é uma missão curta no formato das que já existem (roteiro, 3 marcos, inimigo final e mapa em
data/mapas/missao-<id>.json). A diferença está nos campos da Guilda:
- rank_minimo: o rank do contrato. A trava vale para todo herói, inclusive o antigo (contrato=True).
- O XP não fica no roteiro: vem da tabela por rank do motor (app/progressao.py, quando existir), nunca
  de um valor fixo aqui.
- final_enemy_stats: a ficha do chefe à altura do rank (ataque, dados e tipo de dano). Vida e CA ficam
  dentro da faixa do nível recomendado (app/validar_historias.py); o resto do perigo está no dano.

Fase C2 (plano de 08/12): mais 5 contratos, 2 B, 2 A e 1 S, para o trecho do nível 8 ao 18 não depender só da
rotina e para o rank S ser alcançável (ele pede 2 missões A diferentes e 1 chefe A). O contrato S só abre para
quem já é S: é o fim de jogo, não o degrau. Cada um mistura duas fontes de docs/referencias e passa no teste do
disfarce (o nome da fonte fica só neste comentário):
- O lote sem mundo: leilão clandestino com trupe de ladrões + contrato de caçador com dilema.
- O caderno de cinzas: livro que apaga quem é escrito nele, com o herói caçando o autor + o mesmo dilema.
- Cartas ao ontem: correio que muda o passado + a noite que se repete.
- A estalagem dos sem-nome: casa que toma o nome de quem entra + contrato com dilema.
- A caçada do Rasgo: caçada espectral atrás de uma criança + escolta de quem não confia no herói.

Plano de 15/12, item 6: mais 1 contrato C, do último arco de referência sem uso que cabe no jogo de hoje.
- O pedágio da Vila Seca: tirano local que cobra a vila + a filha disfarçada para proteger o pai.
"""

from __future__ import annotations

from app.missions import CATALOG, MissionScript

_ENTREGA = ("Quitéria Alinhavo entrega o contrato no balcão da Guilda do Arremate e diz o que a Balança de "
            "Aferição vai conferir na volta.")


def _abertura(texto: str) -> str:
    return (f"Abra o contrato agora. {texto} Mostre o lugar e quem pediu ajuda. Não decida a ação do protagonista "
            "e não comece o combate.")


HORTO = MissionScript(
    id="contrato-horto-borrado",
    kind="missao",
    title="Os coelhos-de-tinta do Horto Borrado",
    place="Horto Borrado, Aquarela",
    objective="Descobrir o que está fazendo os coelhos-de-tinta devorarem o Horto Borrado e decidir o destino do ninho.",
    beats=(
        _ENTREGA + " O pedido é de Dalva Gamboge, horticultora de Aquarela: os canteiros de cor estão sendo roídos.",
        "No Horto Borrado, as flores perderam a cor em faixas. Coelhos feitos de tinta escorrida saltam entre os "
        "canteiros e deixam pegadas que mancham a terra.",
        "A causa é uma bica de tinta crua, que vazou de um cano rachado e engordou a ninhada. Achar a rachadura anda "
        "por pistas do motor: as pegadas, os canteiros roídos, os próprios coelhos e Dalva, que sabe do encanamento "
        "velho, tem vergonha do descuido e só conta se alguém pedir com jeito. Não conte a origem antes de o motor "
        "liberar as pistas.",
        "A Lebre Borrão, a maior da ninhada, guarda a bica, e os coelhos são a vigia dela. Quem chega escondido entre "
        "os canteiros a pega desprevenida; cor fresca derramada longe distrai a ninhada e abre caminho. Quem faz "
        "barulho ouve os coelhos assobiarem, e a Lebre responde de dentro do cano e ataca. Ela pode ser vencida ou, "
        "com muita sorte, afugentada com água limpa. Escondido ou não, a questão com ela se resolve cara a cara.",
        "Com a Lebre superada, falta decidir o ninho: lacrar a bica e deixar a ninhada sumir, mudar o ninho para o "
        "riacho de cor fora do horto ou entregar a ninhada aos aquarelistas para estudo.",
    ),
    span="cerca de 8 a 12 turnos",
    recommended_level=2,
    rank_minimo="E",
    contrato=True,
    final_enemy=("lebre_borrao", "Lebre Borrão", 18, 12),
    final_enemy_stats=(("ataque", 3), ("dado", 6), ("danoMod", 1), ("tipoDano", "perfurante")),
    markers=(
        ("bicaAchada", "Bica de tinta crua achada", "narrativo"),
        ("lebreSuperada", "Lebre Borrão superada", "inimigo"),
        ("destinoDoNinho", "Destino do ninho decidido", "final"),
    ),
    marcos_extras=(
        ("destinoDoNinho", {
            "opcoes": ("Lacrar a bica e deixar a ninhada sumir", "Mudar o ninho para o riacho de cor fora do horto",
                       "Entregar a ninhada aos aquarelistas para estudo"),
            "como": "diga o que o protagonista faz com o ninho",
        }),
    ),
    # A dica de Dalva diz "pedir": conversa comum não rola teste (app/engine/testes.py), e sem teste não há pista.
    # Dois pontos quaisquer somam o peso que acha a bica: quem segue só os rumos chega lá.
    pontos=(
        {"id": "pegadas", "rotulo": "As pegadas de tinta", "onde": "canteiros", "ator": "ninhada",
         "entrega": "As pegadas engrossam na direção do muro baixo, onde a terra está encharcada de cor.",
         "alimenta": "bicaAchada", "metodos": ["arredores"], "pistas": ["pegadas"], "equivalentes": [],
         "dica": "Vale olhar as pegadas de tinta no chão, entre os canteiros."},
        {"id": "canteiros", "rotulo": "Os canteiros roídos em faixa", "onde": "canteiros", "ator": "ninhada",
         "entrega": "A faixa sem cor é reta e acompanha algo enterrado sob os canteiros.",
         "alimenta": "bicaAchada", "metodos": ["investigar"], "pistas": ["faixa"], "equivalentes": [],
         "dica": "Vale examinar de perto os canteiros roídos em faixa."},
        {"id": "dalva", "rotulo": "Dalva Gamboge: uma conversa", "onde": "portão do horto", "ator": "ninhada",
         "entrega": "Dalva sabe por onde passa o encanamento velho e o que mudou nele.",
         "alimenta": "bicaAchada", "metodos": ["conversar"], "pistas": ["encanamento"], "equivalentes": [],
         "dica": "Vale pedir a Dalva Gamboge que conte o que passa por baixo do horto."},
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "ninhada",
            # Perfil de bicho que espreita, muda de lugar e salta: as reações visíveis dele não falam em arma.
            "perfil": "assassino",
            "coragem": 4,
            "percepcao": 2,
            "descricao": ("ninhada de coelhos de tinta que vigia a bica: são bichos, não falam (numa conversa, quem "
                          "responde é Dalva); erguem as orelhas, espiam entre as folhas e assobiam para chamar a Lebre"),
            "nomePublico": "Ninhada de tinta",
            "referencia": "ninhada de tinta",
            "nomeReal": "Cria da bica rachada",
            "identidade": "é a cria de uma bica de tinta crua, que vazou de um cano rachado junto ao muro baixo do horto",
            "segredo": "os coelhos bebem na rachadura do cano, e é lá que a Lebre Borrão faz guarda",
            "locais": ["horto", "canteiro", "cano", "ninho"],
            # Sem inimigoId: a Lebre mantém nome e ficha, e vencê-la não revela a bica. Como aliado, é ela (a mesma
            # do final_enemy, pelo id) que a ninhada chama quando o barulho a deixa hostil.
            "aliado": {"id": "lebre_borrao", "nome": "Lebre Borrão"},
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "bicaAchada",
            "pistas": [
                {"id": "pegadas", "metodo": "arredores", "cd": 11, "peso": 2,
                 "texto": "As pegadas de tinta engrossam na direção do muro baixo. Lá a terra está encharcada de cor, e "
                          "nenhuma pegada seca."},
                {"id": "faixa", "metodo": "investigar", "cd": 12, "peso": 1,
                 "texto": "A faixa roída é reta demais para bicho: acompanha um cano enterrado sob os canteiros."},
                {"id": "encanamento", "metodo": "conversar", "cd": 12, "peso": 2,
                 "texto": "Dalva conta que o cano velho da tinta crua passa rente ao muro baixo, e que a pressão caiu na "
                          "semana em que os coelhos apareceram."},
                {"id": "focinhos", "metodo": "observar", "cd": 11, "peso": 1,
                 "texto": "Os coelhos têm o focinho molhado de tinta crua, sem mistura: não é cor de flor, é cor de cano."},
                {"id": "bebedouro", "metodo": "seguir", "cd": 13, "peso": 2,
                 "texto": "Seguindo os coelhos sem ser visto, você os vê beber em fila num cano rachado, aos pés da "
                          "Lebre Borrão."},
            ],
        },
    ),
    abertura=_abertura("O herói chega ao Horto Borrado com o contrato de Dalva Gamboge na mão."),
)

FEIRA = MissionScript(
    id="contrato-feira-horas-vagas",
    kind="missao",
    title="Entrega na Feira das Horas Vagas",
    place="Feira das Horas Vagas, Metrônomo",
    objective="Levar o relógio de bolso lacrado de Teodoro Ponteiro até a Feira das Horas Vagas e decidir a quem entregá-lo.",
    beats=(
        _ENTREGA + " Teodoro Ponteiro, relojoeiro idoso, precisa que um relógio lacrado chegue à feira antes do "
        "sino das seis.",
        "O caminho passa pelo Viaduto das Engrenagens, onde o tempo anda mais devagar. Quem corre demais lá dentro "
        "chega atrasado.",
        "Na feira, duas pessoas dizem ser o destinatário: Lina Corda, neta de Teodoro, e um homem de luvas cinza que "
        "conhece o lacre bem demais. Quem ele é fica a cargo do motor: descobrir quem mente pede examinar o lacre, "
        "pôr os dois frente a frente numa conversa e ler quem hesita, observar o homem de luvas ou segui-lo entre as barracas sem ser "
        "visto. Cada pista vem de um teste; só a soma delas desmascara.",
        "O Ladrão de Minutos, ladrão de feira com um apito que congela os relógios, tenta tomar a encomenda. Sem "
        "saber quem ele é, resta o confronto direto. Desmascarado diante dos feirantes, ele foge pela multidão até o "
        "Viaduto das Engrenagens e fica encurralado; quem o seguiu sem ser visto ataca de surpresa. Pode ser vencido "
        "ou rendido na luta.",
        "Com o ladrão superado, falta decidir o relógio: entregar a Lina, devolver a Teodoro com a história ou "
        "abrir o lacre para ver o que vale tanto.",
    ),
    span="cerca de 8 a 12 turnos",
    recommended_level=2,
    rank_minimo="E",
    contrato=True,
    final_enemy=("ladrao_minutos", "Ladrão de Minutos", 16, 13),
    final_enemy_stats=(("ataque", 3), ("dado", 6), ("danoMod", 1), ("tipoDano", "cortante")),
    markers=(
        ("destinatarioCerto", "Destinatário verdadeiro descoberto", "narrativo"),
        ("ladraoSuperado", "Ladrão de Minutos superado", "inimigo"),
        ("destinoDoRelogio", "Destino do relógio decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=_abertura("O herói sai do balcão com o relógio lacrado de Teodoro Ponteiro."),
    # Mecânica declarada (docs/fases/fase-contratos-lote1.md): ATORES/PISTAS, no molde do livro-do-sal. O homem de
    # luvas é o Ladrão disfarçado; só a soma das pistas (peso 3) o desmascara e marca destinatarioCerto.
    pontos=(
        {"id": "lacre", "rotulo": "O lacre do relógio", "onde": "barracas da feira", "ator": "homem_luvas",
         "entrega": "A marca verdadeira de Teodoro no lacre, que o homem de luvas descreveu errado.",
         "alimenta": "destinatarioCerto", "metodos": ["investigar"], "pistas": ["lacre"], "equivalentes": ["apito"],
         "dica": "Vale examinar de perto o lacre do relógio e comparar com o que cada um descreveu."},
        {"id": "frente", "rotulo": "Lina e o homem de luvas, frente a frente", "onde": "barracas da feira",
         "ator": "homem_luvas", "entrega": "O apelido do relógio, que Lina sabe e o homem de luvas não.",
         "alimenta": "destinatarioCerto", "metodos": ["conversar"], "pistas": ["apelido"], "equivalentes": [],
         "dica": "Vale perguntar aos dois algo que só alguém da família de Teodoro saberia."},
        {"id": "homem", "rotulo": "O homem de luvas cinza", "onde": "barracas da feira", "ator": "homem_luvas",
         "entrega": "O jeito do homem de luvas: olha para as saídas e guarda um apito de latão no bolso.",
         "alimenta": "destinatarioCerto", "metodos": ["observar", "seguir"], "pistas": ["saidas", "apito"],
         "equivalentes": [], "dica": "Vale observar o homem de luvas cinza, ou segui-lo de longe pela feira."},
        {"id": "barraca", "rotulo": "A barraca onde ele esperava", "onde": "barracas da feira", "ator": "homem_luvas",
         "entrega": "Marcas de quem passou horas vigiando a estrada do Viaduto, atrás da barraca.",
         "alimenta": "destinatarioCerto", "metodos": ["arredores"], "pistas": ["vigia"], "equivalentes": [],
         "dica": "Vale olhar em volta da barraca onde o homem de luvas esperava."},
    ),
    atores=(
        {
            "id": "homem_luvas",
            "perfil": "contrabandista",
            "descricao": "finge ser o destinatário, evita chamar atenção, mente sobre o relógio e foge pela multidão "
                         "quando desmascarado",
            "nomePublico": "Homem de luvas cinza",
            "referencia": "homem de luvas cinza",
            "identidade": "é o Ladrão de Minutos disfarçado de destinatário, que vigiou a oficina de Teodoro",
            "segredo": "viu o relógio de longe, nunca o lacre de perto, e leva no bolso o apito que congela os relógios",
            "locais": ["barraca", "feira"],
            "inimigoId": "ladrao_minutos",
            "rotaFuga": "pela multidão da feira, rumo ao Viaduto das Engrenagens",
            "destinoFuga": ["viaduto"],
            "rastroFuga": "Relógios parados por um instante marcam o caminho dele pela multidão, até o Viaduto das "
                          "Engrenagens.",
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "destinatarioCerto",
            "pistas": [
                {"id": "saidas", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "O homem de luvas cinza olha mais para as saídas da feira do que para o relógio que diz esperar."},
                {"id": "apelido", "metodo": "conversar", "cd": 12, "peso": 1,
                 "texto": "Perguntados pelo apelido do relógio, Lina responde na hora, \"o Velho Teimoso\"; o homem de "
                          "luvas desconversa."},
                {"id": "vigia", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Atrás da barraca onde ele esperava, cascas de amendoim e um banquinho virado para a estrada "
                          "do Viaduto: alguém vigiou o caminho por horas."},
                {"id": "lacre", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "De perto, o lacre traz a marca de Teodoro, um ponteiro torto; o homem de luvas descreveu um "
                          "ponteiro reto."},
                {"id": "apito", "metodo": "seguir", "cd": 13, "peso": 2,
                 "texto": "Seguindo-o sem ser visto entre as barracas, você o vê soprar de leve um apito de latão: o "
                          "relógio de uma barraca para por um instante."},
            ],
        },
    ),
)

NINHO = MissionScript(
    id="contrato-ninho-raso",
    kind="missao",
    title="O ninho raso do Avesso",
    place="Ninho Raso, Salinas do Relento",
    objective="Descer ao Ninho Raso, uma masmorra pequena que abriu nas Salinas do Relento, e decidir o que fazer com o núcleo dela.",
    beats=(
        _ENTREGA + " Uma masmorra rasa abriu ao lado do Poço do Avesso. Ninguém se feriu ainda, mas ela cresce "
        "um palmo por noite.",
        "Na entrada, os degraus descem e o corpo sente que sobe. Bichos de sal cristalizado guardam os corredores e "
        "fogem da luz.",
        "No meio do ninho, uma rachadura pulsa. Entender por que a masmorra cresce anda por pistas do motor: os "
        "cristais das paredes, a rachadura e o caminho dos bichos de sal. Não conte a causa nem o compasso da "
        "rachadura antes de o motor liberar as pistas.",
        "A Matriarca de Sal Torto, uma criatura de cristal do tamanho de um cavalo, defende o núcleo, e os bichos são "
        "a vigia dela. Quem cruza a penumbra pelo teto de cristal sem ser visto a pega desprevenida; luz acesa "
        "denuncia quem chega, e barulho repetido faz os bichos chamarem a Matriarca. Ela pode ser vencida ou, com "
        "muita sorte, acalmada no mesmo ritmo da rachadura: só ofereça essa saída a quem já tem a pista do ritmo. "
        "Se a tentativa falha, ela ataca. Escondido ou não, a questão com ela se resolve cara a cara.",
        "Com a Matriarca superada, falta decidir o núcleo: quebrar e fechar a masmorra, lacrar para a Ordem do "
        "Limiar estudar ou levar um fragmento para a Guilda.",
    ),
    span="cerca de 10 a 14 turnos",
    recommended_level=3,
    rank_minimo="D",
    contrato=True,
    final_enemy=("matriarca_sal_torto", "Matriarca de Sal Torto", 30, 13),
    final_enemy_stats=(("ataque", 4), ("dado", 8), ("danoMod", 2), ("tipoDano", "perfurante")),
    markers=(
        ("causaDoNinho", "Causa do crescimento descoberta", "narrativo"),
        ("matriarcaSuperada", "Matriarca de Sal Torto superada", "inimigo"),
        ("destinoDoNucleo", "Destino do núcleo decidido", "final"),
    ),
    marcos_extras=(
        # Vira dica na tela só depois da causa (app/desfecho.py), e quem tem a causa tem o ritmo (ver as pistas).
        ("matriarcaSuperada", {
            "como": ("lute com ela ou, com o ritmo da rachadura descoberto, tente acalmá-la com Atuação ou Persuasão: só um "
                     "20 natural consegue, e se falhar ela ataca"),
        }),
        ("destinoDoNucleo", {
            "opcoes": ("Quebrar e fechar a masmorra", "Lacrar para a Ordem do Limiar estudar",
                       "Levar um fragmento para a Guilda"),
            "como": "diga o que o protagonista faz com o núcleo",
        }),
    ),
    # A dica dos bichos diz "sem ser visto": só andar atrás deles é ação comum, que não rola teste
    # (app/engine/testes.py), e sem teste não há pista.
    pontos=(
        {"id": "cristais", "rotulo": "Os cristais das paredes", "onde": "boca do ninho", "ator": "bichos_de_sal",
         "entrega": "Os cristais crescem em anéis, um por noite, e o mais novo ainda está úmido.",
         "alimenta": "causaDoNinho", "metodos": ["investigar"], "pistas": ["aneis"], "equivalentes": [],
         "dica": "Vale examinar de perto os cristais de sal das paredes."},
        {"id": "rachadura", "rotulo": "A rachadura que pulsa", "onde": "rachadura", "ator": "bichos_de_sal",
         "entrega": "A rachadura pulsa num compasso certo, e o núcleo responde a ele.",
         "alimenta": "causaDoNinho", "metodos": ["observar"], "pistas": ["ritmo"], "equivalentes": ["descarga"],
         "dica": "Vale observar a rachadura com calma, de ouvido colado na parede."},
        {"id": "bichos", "rotulo": "Os bichos de sal: para onde vão", "onde": "corredores", "ator": "bichos_de_sal",
         "entrega": "Os bichos carregam sal para o meio do ninho e voltam vazios.",
         "alimenta": "causaDoNinho", "metodos": ["seguir", "arredores"], "pistas": ["descarga", "trilha"],
         "equivalentes": [], "dica": "Vale seguir um bicho de sal carregado, sem ser visto."},
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "bichos_de_sal",
            # Perfil que espreita, muda de lugar e salta: as reações visíveis dele não falam em arma.
            "perfil": "assassino",
            "coragem": 4,
            "descricao": ("bando de bichos de sal cristalizado que vigia os corredores: são bichos, não falam; fogem da "
                          "luz, somem nas frestas, carregam sal nas costas e estalam para chamar a Matriarca"),
            "nomePublico": "Bando de bichos de sal",
            "referencia": "bando de bichos de sal",
            "nomeReal": "Cortejo do núcleo",
            "identidade": ("é o cortejo que alimenta o núcleo: a masmorra cresce porque o núcleo pulsa no ritmo da "
                           "rachadura e os bichos levam sal novo para ela"),
            "segredo": ("o compasso da rachadura é de duas batidas curtas e uma longa; na longa o núcleo engole o sal, e o "
                        "mesmo compasso acalma a Matriarca"),
            "locais": ["ninho", "corredor", "rachadura", "cristal", "nucleo"],
            # Sem inimigoId: a Matriarca mantém nome e ficha, e vencê-la não entrega a causa. Como aliada, é ela (a
            # mesma do final_enemy, pelo id) que os bichos chamam quando o barulho os deixa hostis.
            "aliado": {"id": "matriarca_sal_torto", "nome": "Matriarca de Sal Torto"},
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "causaDoNinho",
            # Só "ritmo" e "descarga" contam o compasso, e sem uma delas o peso para em 2: causa descoberta é ritmo
            # descoberto. "trilha" vem logo depois de "aneis" para o crítico de uma não fechar a causa sozinho.
            "pistas": [
                {"id": "aneis", "metodo": "investigar", "cd": 12, "peso": 1,
                 "texto": "Os cristais crescem em anéis, como tronco de árvore: um anel por noite, de um palmo. O mais novo "
                          "ainda está úmido, feito de sal que não é desta parede."},
                {"id": "trilha", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Riscos de sal fresco marcam o chão dos corredores. Os que vão para o meio do ninho são fundos, de "
                          "bicho carregado; os que voltam mal arranham a pedra."},
                {"id": "ritmo", "metodo": "observar", "cd": 13, "peso": 2,
                 "texto": "A rachadura pulsa num compasso certo: duas batidas curtas e uma longa. Na longa, algo lá no fundo "
                          "responde igual, e as paredes estalam."},
                {"id": "descarga", "metodo": "seguir", "cd": 14, "peso": 2,
                 "texto": "Seguindo os bichos sem ser visto, você os vê despejar sal novo na rachadura, no compasso dela: "
                          "duas batidas curtas e uma longa. Na longa, o sal some e a parede avança um dedo."},
            ],
        },
    ),
    abertura=_abertura("O herói chega à boca do Ninho Raso, nas Salinas do Relento."),
)

ESTRADA = MissionScript(
    id="contrato-estrada-de-brasa",
    kind="missao",
    title="Os salteadores da Estrada de Brasa",
    place="Estrada de Brasa, Cinzário",
    objective="Acabar com os assaltos na Estrada de Brasa e decidir o destino do bando de salteadores.",
    beats=(
        _ENTREGA + " Vesta Rescaldo, bibliotecária de Cinzário, manda dizer que as caravanas de livros estão "
        "sendo roubadas na Estrada de Brasa.",
        "A estrada atravessa um campo de cinza quente. As carroças queimadas mostram que os salteadores só levam "
        "livros e deixam o resto. Do alto do campo de cinza, Brasão Varreira e o bando vigiam quem mexe nas "
        "carroças.",
        "O esconderijo fica num arquivo desabado. Por que o bando quer livros é do motor: interrogar um carroceiro, "
        "examinar os volumes abandonados ou seguir as pegadas de cinza. O depoimento do carroceiro sozinho só "
        "levanta suspeita; a prova pede uma segunda evidência.",
        "Brasão Varreira, chefe do bando, defende o arquivo com uma corrente em brasa. Pode ser vencido; com o "
        "motivo descoberto, também convencido ou cercado com ajuda dos carroceiros, que só se arriscam se souberem "
        "o motivo e entram na luta quando chamados. Sem o motivo, resta o confronto. Apertado, ele foge pelo campo "
        "de cinza até o arquivo e deixa rastro.",
        "Com Brasão superado, falta decidir o bando: entregar à guarda de Cinzário, deixar que troquem trabalho "
        "por comida na biblioteca de Vesta ou expulsá-los da estrada.",
    ),
    span="cerca de 10 a 14 turnos",
    recommended_level=4,
    rank_minimo="D",
    contrato=True,
    final_enemy=("brasao_varreira", "Brasão Varreira", 38, 14),
    final_enemy_stats=(("ataque", 5), ("dado", 8), ("danoMod", 3), ("tipoDano", "fogo")),
    markers=(
        ("motivoDoBando", "Motivo dos assaltos descoberto", "narrativo"),
        ("brasaoSuperado", "Brasão Varreira superado", "inimigo"),
        ("destinoDoBando", "Destino do bando decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    abertura=_abertura("O herói chega à primeira carroça queimada da Estrada de Brasa."),
    # Mecânica declarada (docs/fases/fase-contratos-lote2.md): ATORES/PISTAS + ALIADOS. O segredo do Brasão é o
    # motivo, não o nome: só a soma das pistas (peso 3, duas evidências) o prova e marca motivoDoBando. Com o motivo,
    # convencer vale CD (superacao) e os carroceiros entram na luta (aliadoDoHeroi); o carroceiro é testemunha.
    pontos=(
        {"id": "carroceiro", "rotulo": "O carroceiro da primeira carroça", "onde": "primeira carroça queimada",
         "ator": "brasao", "entrega": "O que o carroceiro viu dos salteadores: magros, só atrás de livros, perguntando "
         "onde se troca livro velho.", "alimenta": "motivoDoBando", "metodos": ["conversar"], "pistas": ["depoimento"],
         "equivalentes": [], "dica": "Vale interrogar o carroceiro sobre o que os salteadores levaram e disseram."},
        {"id": "volumes", "rotulo": "Os volumes abandonados", "onde": "primeira carroça queimada", "ator": "brasao",
         "entrega": "Os preços de troca riscados a carvão nos livros que o bando deixou cair.",
         "alimenta": "motivoDoBando", "metodos": ["investigar"], "pistas": ["volumes"], "equivalentes": [],
         "dica": "Vale examinar de perto os volumes largados na beira da estrada."},
        {"id": "pegadas", "rotulo": "As pegadas de cinza", "onde": "campo de cinza quente", "ator": "brasao",
         "entrega": "O rastro do bando até o arquivo, passando pelo acampamento sem comida.",
         "alimenta": "motivoDoBando", "metodos": ["arredores"], "pistas": ["pegadas"], "equivalentes": [],
         "dica": "Vale ler as pegadas de cinza no chão e ver por onde o bando passa."},
    ),
    atores=(
        {
            "id": "brasao",
            "perfil": "contrabandista",
            "descricao": "chefe de um bando faminto: vigia a estrada de longe, esconde o que leva, foge para o arquivo "
                         "quando apertado e luta quando encurralado",
            "coragem": 3, "hostilidade": 2, "percepcao": 3,
            "nomePublico": "Brasão Varreira",
            "nomeReal": "Brasão Varreira",
            "referencia": "o chefe dos salteadores",
            "identidade": "é o chefe do bando de salteadores da Estrada de Brasa",
            "segredo": "o bando passa fome: rouba só livros para trocar por comida com um receptador do Cinzário",
            "termos": ["livros por comida"],
            "revelacao": "As pistas se encaixam: o bando de Brasão passa fome e rouba livros para trocar por comida.",
            "locais": ["carroca", "estrada", "cinza", "arquivo"],
            "inimigoId": "brasao_varreira",
            "rotaFuga": "pelo campo de cinza, rumo ao arquivo desabado",
            "destinoFuga": ["arquivo"],
            "rastroFuga": "Pegadas de cinza ainda quente saem da estrada e seguem até o arquivo desabado.",
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "motivoDoBando",
            "pistas": [
                # O depoimento sozinho (peso 2) é suspeita; qualquer segunda evidência fecha o motivo.
                {"id": "depoimento", "metodo": "conversar", "cd": 13, "peso": 2,
                 "testemunha": {"nome": "o carroceiro", "chave": "carroceir"},
                 "texto": "O carroceiro conta que os salteadores eram magros demais, mal aguentavam os caixotes de "
                          "livros, deixaram o pão e a prata, e um deles perguntou onde se troca livro velho no Cinzário."},
                {"id": "volumes", "metodo": "investigar", "cd": 12, "peso": 2,
                 "texto": "Nos volumes largados na beira da estrada, cada livro tem um preço riscado a carvão na guarda, "
                          "como nas bancas de troca do Cinzário: um saco de farinha, meio queijo, três pães."},
                {"id": "pegadas", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "As pegadas de cinza vão até o arquivo desabado e passam por um acampamento com panelas "
                          "raspadas até o fundo e nenhuma comida."},
            ],
            "superacao": {
                "pericias": ["persuasao"], "cd": 14,
                "motivo": "o motivo descoberto (a fome do bando) dá matéria à conversa",
                "linha": "Brasão Varreira ouve a proposta de comida em troca de trabalho, não de livros, baixa a "
                         "corrente em brasa e deixa de ser obstáculo.",
            },
            "aliadoDoHeroi": {
                "nome": "Carroceiros da estrada", "icone": "🛞",
                "chamado": r"\bcarroceir\w*\b.*\b(ajud\w*|cerc\w*|cerqu\w*|venham|agora)\b|"
                           r"\b(chamo|chamar|grito|peco ajuda|pedir ajuda|sinal|assobio)\b.*\bcarroceir\w*",
                "ataque": 4, "dado": 6, "danoMod": 1, "tipoDano": "contundente", "rodadas": 3,
                "chega": "Os carroceiros fecham o cerco com forcados e lanternas: Brasão Varreira fica sem rota de "
                         "fuga pelo campo de cinza.",
                "recusa": "Os carroceiros balançam a cabeça: ninguém enfrenta o bando sem saber por que eles atacam.",
                "espera": "Os carroceiros aceitam ajudar e esperam o seu sinal: chame-os quando a luta começar.",
            },
        },
    ),
)

CONTRAPESO = MissionScript(
    id="contrato-masmorra-contrapeso",
    kind="missao",
    title="A masmorra do Contrapeso",
    place="Masmorra do Contrapeso, Metrônomo",
    objective="Atravessar a masmorra do Contrapeso, que está parando os relógios do bairro, e decidir o que fazer com o pêndulo mestre.",
    beats=(
        _ENTREGA + " No Metrônomo, um bairro inteiro perde uma hora por dia desde que a masmorra do Contrapeso "
        "abriu debaixo da torre do sino.",
        "Lá dentro, salas que giram como engrenagens e corredores que só ficam abertos enquanto o pêndulo vai. "
        "Quem para no lugar errado é empurrado de volta à entrada.",
        "Para chegar ao fundo é preciso entender o ritmo, e quem o sabia era o relojoeiro que mantinha a masmorra, "
        "desaparecido e preso numa das salas que giram. O ritmo é do motor: examinar as marcas de manutenção dele, "
        "medir o vai e vem do pêndulo, ler as pegadas de graxa em volta da base, seguir o som do contrapeso ou "
        "falar com ele pela fresta. Cada pista vem de um teste; só a soma delas entrega o ritmo.",
        "Depois das salas, a galeria do pêndulo, onde o Autômato do Contrapeso, guardião de bronze, patrulha no "
        "compasso. Atravessá-la é furtividade contra os sentidos dele, que o barulho das engrenagens e a meia-luz "
        "atrapalham: despercebido, o herói chega pelas costas dele; percebido, o Autômato vem em alerta. Só quem "
        "entendeu o ritmo o engana com o ritmo falso ou o trava com uma peça na roda de escape; sem o ritmo, resta "
        "passar no escuro e o confronto direto.",
        "Com o Autômato superado, falta decidir o pêndulo mestre: parar de vez e fechar a masmorra, devolver ao "
        "bairro a hora roubada ou entregar o pêndulo ao Cobrador de Horas, que oferece pagar bem.",
    ),
    span="cerca de 12 a 15 turnos",
    recommended_level=6,
    rank_minimo="C",
    contrato=True,
    final_enemy=("automato_contrapeso", "Autômato do Contrapeso", 55, 15),
    final_enemy_stats=(("ataque", 6), ("dado", 10), ("danoMod", 3), ("tipoDano", "contundente"),
                       ("resistencias", ("perfurante",))),
    markers=(
        ("ritmoEntendido", "Ritmo da masmorra entendido", "narrativo"),
        ("galeriaAtravessada", "Galeria do pêndulo atravessada", "narrativo"),
        ("automatoSuperado", "Autômato do Contrapeso superado", "inimigo"),
        ("destinoDoPendulo", "Destino do pêndulo mestre decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=_abertura("O herói desce a escada sob a torre do sino, até a porta da masmorra do Contrapeso."),
    # Mecânica declarada (docs/fases/fase-contratos-contrapeso.md): INVESTIGAÇÃO + FURTIVIDADE. O relojoeiro preso
    # guarda o ritmo: só a soma das pistas (peso 4) marca ritmoEntendido. A galeria é furtividade contra a percepção
    # do Autômato (travessia: só o motor marca galeriaAtravessada) e o ritmo é o que abre o preparo do encontro
    # (distrair com o ritmo falso, travar pela roda de escape).
    pontos=(
        {"id": "marcas", "rotulo": "As marcas de manutenção do relojoeiro", "onde": "salas que giram",
         "ator": "relojoeiro", "entrega": "O ciclo do pêndulo riscado a buril nas engrenagens e a roda de escape "
         "marcada de vermelho.", "alimenta": "ritmoEntendido", "metodos": ["investigar"], "pistas": ["marcas"],
         "equivalentes": [], "dica": "Vale examinar de perto as marcas de manutenção nas engrenagens das salas."},
        {"id": "vaievem", "rotulo": "O vai e vem do pêndulo", "onde": "salas que giram", "ator": "relojoeiro",
         "entrega": "O compasso em que os corredores abrem e fecham.", "alimenta": "ritmoEntendido",
         "metodos": ["observar"], "pistas": ["vaievem"], "equivalentes": [],
         "dica": "Vale medir com calma o vai e vem do pêndulo e contar as batidas."},
        {"id": "graxa", "rotulo": "As pegadas de graxa em volta da base", "onde": "salas que giram",
         "ator": "relojoeiro", "entrega": "Onde o relojoeiro ficou preso.", "alimenta": "ritmoEntendido",
         "metodos": ["arredores"], "pistas": ["graxa"], "equivalentes": [],
         "dica": "Vale olhar o chão em volta da base do pêndulo."},
        {"id": "som", "rotulo": "O som do contrapeso", "onde": "salas que giram", "ator": "relojoeiro",
         "entrega": "A oficina do relojoeiro, com o compasso escrito na parede.", "alimenta": "ritmoEntendido",
         "metodos": ["seguir"], "pistas": ["som"], "equivalentes": [],
         "dica": "Vale seguir o som do contrapeso pelos dutos, escutando até onde ele nasce."},
        {"id": "fresta", "rotulo": "O relojoeiro preso", "onde": "salas que giram", "ator": "relojoeiro",
         "entrega": "As batidas contadas pelo próprio relojoeiro.", "alimenta": "ritmoEntendido",
         "metodos": ["conversar"], "pistas": ["batidas"], "equivalentes": [],
         "dica": "Vale convencer o relojoeiro preso, pela fresta da sala que gira, a contar o ritmo."},
        {"id": "galeria", "rotulo": "A galeria do pêndulo", "onde": "galeria do pêndulo", "ator": "automato",
         "entrega": "A passagem até o Autômato.", "alimenta": "galeriaAtravessada", "metodos": ["furtivo"],
         "pistas": [], "equivalentes": [],
         "dica": "Vale atravessar a galeria em silêncio enquanto o Autômato patrulha; com o ritmo, dá para "
                 "distraí-lo com o ritmo falso ou travá-lo pela roda de escape."},
    ),
    atores=(
        # O Autômato vem primeiro: na galeria, a ação sem nome é com ele (o relojoeiro fica nas salas).
        {
            "id": "automato",
            "perfil": "guarda",
            "descricao": "guardião de bronze que patrulha a galeria no compasso do pêndulo: vai conferir o que foge "
                         "do ritmo, protege a passagem e ataca quem encontra",
            "percepcao": 6,  # constructo de guarda do nível 6: passiva 16, 9 na galeria (meia-luz −5, barulho −2)
            "nomePublico": "Autômato do Contrapeso",
            "nomeReal": "Autômato do Contrapeso",
            "referencia": "o Autômato do Contrapeso",
            "identidade": "é o guardião de bronze do pêndulo mestre",
            "segredo": "anda no compasso do pêndulo: só se engana com o ritmo e só trava pela roda de escape",
            "locais": ["galeria", "sala do automato"],
            "inimigoId": "automato_contrapeso",
            "travessia": {
                "marco": "galeriaAtravessada",
                "despercebida": "Você atravessa a galeria no intervalo das batidas: o Autômato segue a ronda sem "
                                "saber que você está atrás dele.",
                "porPouco": "Você atravessa a galeria, mas um passo seu sai do compasso: o Autômato vira a cabeça "
                            "e não acha de onde veio.",
                "percebida": "Você atravessa a galeria, mas o Autômato percebe: para a ronda e vem conferir, em "
                             "alerta.",
                "forca": "Você atravessa a galeria lutando com o Autômato.",
            },
            "preparo": {
                "exige": "ritmoEntendido",
                "distrair": "O Autômato não se vira para barulho fora do compasso: sem entender o ritmo, nada o "
                            "distrai.",
                "travar": {
                    "padrao": r"\b(trav\w*|emperr\w*|calc[oa]\w*|enfio|encaixo|prendo|meto)\b.{0,60}"
                              r"\b(engrenage\w*|roda|escape|catraca|mecanismo)\b",
                    "cd": 14, "condicao": "impedido", "rodadas": 2,
                    "linha": "A peça entra na roda de escape certa e o Autômato trava no meio do passo: impedido "
                             "por 2 rodadas (quem o ataca tem vantagem).",
                    "falha": "A peça escorrega da roda de escape com um estalo que ecoa pela galeria.",
                    "semSegredo": "Sem saber qual engrenagem move o Autômato, a peça entra na roda errada e é "
                                  "cuspida com um estalo.",
                },
            },
        },
        {
            "id": "relojoeiro",
            "perfil": "civil",
            "descricao": "relojoeiro que mantinha a masmorra, preso numa sala que gira; fala do ritmo pela fresta e "
                         "confia em quem entende de engrenagem",
            "nomePublico": "Relojoeiro desaparecido",
            "referencia": "o relojoeiro desaparecido",
            "nomeReal": "Mestre Abílio Balancim",
            "identidade": "é Mestre Abílio Balancim, que acertava o pêndulo mestre e deu corda ao Autômato",
            "segredo": "o ritmo da masmorra (oito batidas abertas, uma fechada) e a engrenagem que trava o "
                       "Autômato: a roda de escape",
            "locais": ["salas que giram", "sala que gira", "oficina"],
            "pistasParaIdentificar": 4,
            "marcoAoIdentificar": "ritmoEntendido",
            "pistas": [
                {"id": "graxa", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Em volta da base do pêndulo, pegadas de graxa de relojoeiro param de repente no meio "
                          "de uma sala que gira: ele ficou preso lá dentro."},
                {"id": "vaievem", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "Medindo o vai e vem, você vê os corredores abrirem e fecharem no compasso do pêndulo: "
                          "a cada nove batidas, uma passa fechada."},
                {"id": "batidas", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "O relojoeiro, pela fresta da sala que gira, ensina a contar o vai e vem: oito batidas "
                          "abertas, uma fechada."},
                {"id": "marcas", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "Nas engrenagens das salas, as marcas de manutenção a buril contam o ciclo, oito riscos "
                          "longos e um curto, e só uma roda está marcada de vermelho: a roda de escape."},
                {"id": "som", "metodo": "seguir", "cd": 14, "peso": 2,
                 "texto": "Seguindo o som do contrapeso pelos dutos, você chega à oficina do relojoeiro: na parede, "
                          "o compasso escrito a giz e a roda de escape desenhada com um X, \"aqui o Autômato para\"."},
            ],
        },
    ),
)

VALE = MissionScript(
    id="contrato-vale-desbotado",
    kind="missao",
    title="A fera do Vale Desbotado",
    place="Vale Desbotado, Aquarela",
    objective="Caçar a fera que está desbotando o Vale de Aquarela e decidir o destino do que ela carrega.",
    beats=(
        _ENTREGA + " Os aquarelistas do Vale pedem ajuda: um rebanho inteiro ficou cinza numa noite, e as aldeias "
        "estão perdendo a cor de casa em casa.",
        "O Vale está pela metade: de um lado, cores vivas; do outro, tudo em cinza. Animais e plantas desbotados "
        "ficam lentos e tristes.",
        "As trilhas levam a uma gruta. Descobrir o que a fera quer pede ouvir os aquarelistas, examinar o que ficou "
        "cinza ou seguir o rastro de cor que some.",
        "A Corça Desbotada, enorme e silenciosa, carrega no peito a cor roubada. Pode ser vencida, acalmada com uma "
        "cor que ela não tem ou encurralada no fundo da gruta.",
        "Com a Corça superada, falta decidir a cor roubada: devolver às aldeias, deixar com a Corça para ela não "
        "morrer de fome ou levar à Guilda como prova.",
    ),
    span="cerca de 12 a 15 turnos",
    recommended_level=7,
    rank_minimo="C",
    contrato=True,
    final_enemy=("corca_desbotada", "Corça Desbotada", 65, 15),
    final_enemy_stats=(("ataque", 6), ("dado", 8), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "necrotico")),
    markers=(
        ("vontadeDaFera", "O que a fera quer descoberto", "narrativo"),
        ("corcaSuperada", "Corça Desbotada superada", "inimigo"),
        ("destinoDaCor", "Destino da cor roubada decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    abertura=_abertura("O herói chega à linha onde o Vale Desbotado perde a cor."),
)

POCO = MissionScript(
    id="contrato-poco-segundo",
    kind="missao",
    title="O fundo do Poço Segundo",
    place="Poço Segundo, Avesso",
    objective="Descer ao fundo do Poço Segundo, a masmorra profunda que nasceu ao lado do Poço do Avesso, e decidir o que fazer com o coração dela.",
    beats=(
        _ENTREGA + " A Ordem do Limiar perdeu contato com uma equipe de três batedores no Poço Segundo. O contrato "
        "é de rank B: o fundo já matou gente.",
        "O Poço desce em espiral, com andares que se repetem com uma diferença de cada vez. Os batedores deixaram "
        "marcas de giz que mudam de lugar.",
        "Achar o caminho certo pede comparar os andares repetidos, ler as marcas de giz ou encontrar um dos "
        "batedores, perdido e confuso, que lembra parte do caminho.",
        "No fundo, o Guardião do Segundo Fundo, um eco gigante do primeiro explorador que morreu ali, defende o "
        "coração da masmorra. Pode ser vencido, convencido de que já morreu ou contornado pela espiral invertida.",
        "Com o Guardião superado, falta decidir o coração do Poço: quebrar e fechar a masmorra para sempre, lacrar "
        "para a Ordem ou deixar aberto, porque ele está segurando o Poço do Avesso no lugar.",
    ),
    span="cerca de 12 a 16 turnos",
    recommended_level=9,
    rank_minimo="B",
    contrato=True,
    final_enemy=("guardiao_segundo_fundo", "Guardião do Segundo Fundo", 90, 16),
    final_enemy_stats=(("ataque", 7), ("dado", 10), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "psiquico"),
                       ("resistencias", ("necrotico",))),
    markers=(
        ("caminhoDoFundo", "Caminho do fundo encontrado", "narrativo"),
        ("guardiaoFundoSuperado", "Guardião do Segundo Fundo superado", "inimigo"),
        ("destinoDoCoracao", "Destino do coração do Poço decidido", "final"),
    ),
    ambiente=(("luz", "escuro"), ("cobertura", "parcial")),
    abertura=_abertura("O herói está na borda do Poço Segundo, onde a corda dos batedores desce e some."),
)

TORRES = MissionScript(
    id="contrato-torres-de-cinza",
    kind="missao",
    title="O cerco às Torres de Cinza",
    place="Torres de Cinza, Cinzário",
    objective="Quebrar o cerco às Torres de Cinza, a última cidade de pé em Cinzário, e decidir o destino de quem o comanda.",
    beats=(
        _ENTREGA + " As Torres de Cinza, onde vivem os sobreviventes de Cinzário, estão cercadas há nove dias. O "
        "contrato é de rank B: a cidade inteira depende dele.",
        "Os sitiantes são cinzentos que andam em fila, sem cansar. Eles não atacam os muros: esperam que a comida "
        "acabe lá dentro.",
        "Para quebrar o cerco é preciso descobrir quem os comanda: espiar o acampamento, interrogar um cinzento "
        "que ainda lembra o próprio nome ou ler os registros da cidade sobre o primeiro cerco.",
        "O Marechal de Fuligem, comandante dos cinzentos, um antigo defensor das Torres que nunca aceitou a queda, "
        "comanda de uma torre de vigia. Pode ser vencido, convencido de que a guerra acabou ou isolado da tropa.",
        "Com o Marechal superado, falta decidir o destino dele: entregar à justiça das Torres, deixar que lidere "
        "os cinzentos na reconstrução ou deixá-lo descansar de vez.",
    ),
    span="cerca de 12 a 16 turnos",
    recommended_level=10,
    rank_minimo="B",
    contrato=True,
    final_enemy=("marechal_fuligem", "Marechal de Fuligem", 100, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "cortante")),
    markers=(
        ("comandoDescoberto", "Quem comanda o cerco descoberto", "narrativo"),
        ("marechalSuperado", "Marechal de Fuligem superado", "inimigo"),
        ("destinoDoMarechal", "Destino do Marechal decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    abertura=_abertura("O herói chega à colina de onde se vê o cerco às Torres de Cinza."),
)

FENDA = MissionScript(
    id="contrato-fenda-rubra",
    kind="missao",
    title="A ninhada da Fenda Rubra",
    place="Fenda Rubra, no Rasgo",
    objective="Entrar na Fenda Rubra, onde um dragão jovem fez ninho num rasgo do Véu, e decidir o destino da ninhada.",
    beats=(
        _ENTREGA + " A Fenda Rubra é um rasgo do Véu que não fechou. Um dragão jovem fez ninho lá dentro, e as "
        "aldeias perto da Fenda já perderam três celeiros para o fogo. Contrato de rank A.",
        "O caminho até o ninho é de pedra quente e ar que treme. O chão guarda ossos de quem tentou antes e as "
        "marcas do fogo mostram onde o dragão gosta de pousar.",
        "Antes do ninho, é preciso entender o dragão: ler as marcas de fogo, ouvir os aldeões que o viram nascer "
        "ou achar a casca do ovo, que mostra que ele veio de outro mundo pelo rasgo.",
        "A Rubra, dragoa jovem de escamas cor de brasa, defende a ninhada com fogo e garras. Pode ser vencida, "
        "convencida a voltar pelo rasgo com os filhotes ou atraída para longe do ninho.",
        "Com a Rubra superada, falta decidir a ninhada: devolver os ovos pelo rasgo antes que ele feche, entregar "
        "à Ordem do Limiar ou deixá-los onde estão, sob a guarda da Guilda.",
    ),
    span="cerca de 14 a 18 turnos",
    recommended_level=13,
    rank_minimo="A",
    contrato=True,
    final_enemy=("rubra", "Rubra, a dragoa jovem", 130, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 3), ("danoMod", 6), ("tipoDano", "fogo"),
                       ("resistencias", ("fogo",))),
    markers=(
        ("origemDoDragao", "Origem do dragão descoberta", "narrativo"),
        ("rubraSuperada", "Rubra superada", "inimigo"),
        ("destinoDaNinhada", "Destino da ninhada decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    abertura=_abertura("O herói chega à borda da Fenda Rubra, onde o ar treme de calor."),
)

LOTE = MissionScript(
    id="contrato-lote-sem-mundo",
    arco_origem=("A03", "L07"),
    kind="missao",
    title="O lote sem mundo",
    place="Casa de Lances, Metrônomo",
    objective="Proteger o lote principal do leilão da Casa de Lances, descobrir de que mundo ele veio e decidir com quem ele fica.",
    beats=(
        _ENTREGA + " A Casa de Lances do Metrônomo leiloa esta noite coisas que caíram de outros mundos. O lote "
        "principal é uma caixa de corda que ninguém consegue abrir, e uma trupe de ladrões jurou levá-la. Contrato de rank B.",
        "No salão de lances, os compradores chegam mascarados. Os relógios das paredes andam um pouco mais devagar "
        "perto da caixa, e o leiloeiro evita tocar nela.",
        "Antes do lance final, é preciso saber o que é a caixa: ouvir o tique dela de perto, achar o registro de "
        "quem a trouxe ou arrancar de um ladrão infiltrado o que a trupe sabe.",
        "Vesna Martelo-Frio, líder da trupe, invade o salão com o martelo de lances na mão. Pode ser vencida, "
        "convencida de que a caixa não vale o preço ou enganada com um lote falso.",
        "Com Vesna superada, falta decidir a caixa: devolvê-la ao mundo de onde veio, deixá-la com quem der o "
        "maior lance ou entregá-la à Guilda para estudo.",
    ),
    span="cerca de 12 a 16 turnos",
    recommended_level=8,
    rank_minimo="B",
    contrato=True,
    final_enemy=("vesna_martelo_frio", "Vesna Martelo-Frio", 80, 16),
    final_enemy_stats=(("ataque", 7), ("dado", 8), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "contundente")),
    markers=(
        ("origemDoLote", "Origem da caixa descoberta", "narrativo"),
        ("vesnaSuperada", "Vesna Martelo-Frio superada", "inimigo"),
        ("destinoDoLote", "Destino da caixa decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=_abertura("O herói entra no salão da Casa de Lances, minutos antes do leilão começar."),
)

CADERNO = MissionScript(
    id="contrato-caderno-de-cinzas",
    arco_origem=("A19", "L07"),
    kind="missao",
    title="O caderno de cinzas",
    place="Arquivo Queimado, Cinzário",
    objective="Descobrir quem está apagando os moradores do Cinzário com um caderno de cinzas e decidir o destino do caderno.",
    beats=(
        _ENTREGA + " No Cinzário, gente some de um dia para o outro, e quem fica não lembra que ela existiu. Só a "
        "Guilda guarda os nomes no livro de contratos. Contrato de rank B.",
        "No Arquivo Queimado, as estantes estão cobertas de cinza fina. Em algumas páginas há nomes escritos com "
        "carvão, e cada nome bate com alguém que sumiu.",
        "Para achar o autor é preciso seguir a pista: comparar a letra dos nomes, descobrir quem ainda lembra dos "
        "sumidos ou armar uma isca com um nome falso no livro da Guilda.",
        "O Escriba Sem Sombra, um arquivista que perdeu a própria sombra para o caderno, escreve no alto do "
        "Arquivo. Pode ser vencido, convencido a largar o carvão ou impedido de terminar o próximo nome.",
        "Com o Escriba superado, falta decidir o caderno: queimá-lo de vez, guardá-lo trancado na Guilda ou usar "
        "a última página para tentar trazer alguém de volta, sem saber o preço.",
    ),
    span="cerca de 12 a 16 turnos",
    recommended_level=10,
    rank_minimo="B",
    contrato=True,
    final_enemy=("escriba_sem_sombra", "Escriba Sem Sombra", 100, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "necrotico"),
                       ("resistencias", ("necrotico",))),
    markers=(
        ("autorDescoberto", "Autor dos nomes descoberto", "narrativo"),
        ("escribaSuperado", "Escriba Sem Sombra superado", "inimigo"),
        ("destinoDoCaderno", "Destino do caderno decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "total")),
    abertura=_abertura("O herói empurra a porta do Arquivo Queimado, e a cinza das estantes sobe no ar parado."),
)

CARTAS = MissionScript(
    id="contrato-cartas-ao-ontem",
    arco_origem=("A29", "A31"),
    kind="missao",
    title="Cartas ao ontem",
    place="Correio das Horas Tortas, Metrônomo",
    objective="Descobrir quem manda cartas para o dia anterior pelo Correio das Horas Tortas e decidir o que fazer com a última carta.",
    beats=(
        _ENTREGA + " No bairro do Correio das Horas Tortas, as coisas mudam de um dia para o outro: uma ponte que "
        "nunca existiu, uma loja que sempre foi outra. Alguém manda cartas para ontem. Contrato de rank A.",
        "O correio funciona à noite. Cada carta posta sai com o carimbo do dia anterior, e quem lê as cartas "
        "antigas percebe que a mesma noite já se repetiu outras vezes.",
        "Para achar quem escreve é preciso ler as mudanças: comparar o bairro com um mapa antigo, achar uma carta "
        "que ainda não foi entregue ou passar a noite no correio e ver quem chega.",
        "O Postilhão das Horas Tortas, carteiro de bronze que entrega as cartas, defende a mala com a pressa de "
        "quem já viveu esta noite. Pode ser vencido, convencido de que a última carta não deve sair ou atrasado "
        "até o correio fechar.",
        "Com o Postilhão superado, falta decidir a última carta: entregá-la e aceitar o que ela muda, rasgá-la e "
        "deixar o bairro como está ou escrever outra no lugar dela.",
    ),
    span="cerca de 14 a 18 turnos",
    recommended_level=12,
    rank_minimo="A",
    contrato=True,
    final_enemy=("postilhao_horas_tortas", "Postilhão das Horas Tortas", 120, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 10), ("qtdDados", 3), ("danoMod", 5), ("tipoDano", "contundente"),
                       ("resistencias", ("perfurante",))),
    markers=(
        ("remetenteDescoberto", "Quem escreve as cartas descoberto", "narrativo"),
        ("postilhaoSuperado", "Postilhão das Horas Tortas superado", "inimigo"),
        ("destinoDaCarta", "Destino da última carta decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    abertura=_abertura("O herói chega à porta do Correio das Horas Tortas no fim da tarde, antes da primeira mala sair."),
)

ESTALAGEM = MissionScript(
    id="contrato-estalagem-sem-nome",
    arco_origem=("L07", "L17"),
    kind="missao",
    title="A estalagem dos sem-nome",
    place="Estalagem das Mil Chaves, Aquarela",
    objective="Recuperar os nomes de quem se perdeu na Estalagem das Mil Chaves e decidir o destino da estalagem.",
    beats=(
        _ENTREGA + " Viajantes entram na Estalagem das Mil Chaves, na estrada da Aquarela, e não saem. Os poucos "
        "que voltam não sabem dizer como se chamam. Contrato de rank A.",
        "Na estalagem, cada hóspede recebe uma chave e um serviço. Quem aceita a chave começa a esquecer o próprio "
        "nome, e o nome aparece pintado numa porta do corredor.",
        "Para recuperar os nomes é preciso entender a regra da casa: trabalhar sem aceitar a chave, achar a porta "
        "com o nome de um hóspede ou fazer um hóspede lembrar de quem era.",
        "A Estalajadeira de Mil Chaves, dona da casa, guarda o molho de chaves e cobra a dívida de quem entra. "
        "Pode ser vencida, convencida a perdoar as dívidas ou enganada com uma chave que não é dela.",
        "Com a Estalajadeira superada, falta decidir a estalagem: fechar as portas e devolver todos os nomes, "
        "manter a casa aberta com regras justas ou ficar com o molho de chaves.",
    ),
    span="cerca de 14 a 18 turnos",
    recommended_level=15,
    rank_minimo="A",
    contrato=True,
    final_enemy=("estalajadeira_mil_chaves", "Estalajadeira de Mil Chaves", 150, 18),
    final_enemy_stats=(("ataque", 11), ("dado", 12), ("qtdDados", 3), ("danoMod", 6), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("regraDaCasa", "Regra da estalagem entendida", "narrativo"),
        ("estalajadeiraSuperada", "Estalajadeira de Mil Chaves superada", "inimigo"),
        ("destinoDaEstalagem", "Destino da estalagem decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "total")),
    abertura=_abertura("O herói para diante da Estalagem das Mil Chaves, onde a tinta das paredes ainda escorre."),
)

CACADA = MissionScript(
    id="contrato-cacada-do-rasgo",
    arco_origem=("L07",),
    kind="missao",
    title="A caçada do Rasgo",
    place="Trilha das Costuras, no Rasgo",
    objective="Levar Ilka, a criança com uma costura aberta no peito, até o outro lado do Rasgo antes que a Caçada Pálida a alcance.",
    beats=(
        _ENTREGA + " A Caçada Pálida, cavaleiros de névoa que atravessam os mundos, voltou ao Rasgo. Eles caçam "
        "Ilka, uma criança com uma costura aberta no peito por onde entra luz de outro mundo. É o único contrato de rank S.",
        "Ilka não confia no herói e foge quando pode. Pelo caminho, a Trilha das Costuras muda de lugar a cada "
        "travessia, e o som das trompas da Caçada chega mais perto.",
        "Para seguir em frente é preciso ganhar a confiança de Ilka: descobrir por que ela foge, entender o que a "
        "costura faz ou atravessar uma passagem que só ela enxerga.",
        "O Mestre da Caçada Pálida, cavaleiro de armadura gelada, alcança os dois na última ponte do Rasgo. Pode "
        "ser vencido, convencido a deixar Ilka escolher o caminho dela ou despistado por uma costura falsa.",
        "Com o Mestre superado, falta decidir o destino de Ilka: fechar a costura e deixá-la viver no Multiverso, "
        "levá-la ao mundo de onde a luz vem ou entregá-la à Guilda, que promete protegê-la.",
    ),
    span="cerca de 16 a 20 turnos",
    recommended_level=18,
    rank_minimo="S",
    contrato=True,
    final_enemy=("mestre_cacada_palida", "Mestre da Caçada Pálida", 180, 19),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 4), ("danoMod", 8), ("tipoDano", "frio"),
                       ("resistencias", ("frio", "necrotico"))),
    markers=(
        ("confiancaDeIlka", "Confiança de Ilka conquistada", "narrativo"),
        ("mestreSuperado", "Mestre da Caçada Pálida superado", "inimigo"),
        ("destinoDeIlka", "Destino de Ilka decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=_abertura("O herói encontra Ilka encolhida na entrada da Trilha das Costuras, enquanto trompas soam longe."),
)

PEDAGIO = MissionScript(
    id="contrato-pedagio-da-vila-seca",
    arco_origem=("A10",),
    kind="missao",
    title="O pedágio da Vila Seca",
    place="Vila Seca, Gume",
    objective="Descobrir para onde vai o ferro que o Senhor Bráulio cobra da Vila Seca e decidir o destino do pedágio.",
    beats=(
        _ENTREGA + " A Vila Seca, na serra do Gume, paga pedágio em ferro ao Senhor Bráulio Pedágio desde que ele "
        "tomou a única ponte da estrada. A vila já derreteu panelas e enxadas para pagar, e o ferro some. "
        "Contrato de rank C.",
        "Rosália Tento, escriturária da vila, acompanha o herói com o caderno de cobranças e conhece cada capanga "
        "pelo nome. O que ela sabe do pedágio fica a cargo do motor: as pistas vêm dos recibos, dos mastins de "
        "ferro, do rastro das carroças, de uma conversa com ela ou de segui-la de longe. A soma das pistas mostra "
        "só o que ela faz, não por quê; não conte o motivo dela antes de o motor confirmar.",
        "O ferro some no casarão da ponte, vigiado por um capataz de chapéu de couro e pelos mastins. O que o "
        "casarão esconde no porão também é do motor: entrar pelos fundos sem ser visto, seguir o capataz, "
        "distraí-lo, interrogá-lo ou examinar os fundos. Visto, o capataz fica alerta e, hostil, chama os "
        "capangas de Bráulio.",
        "Bráulio Pedágio defende a ponte com o machado grande e a pele dura como ferro batido. Pode ser vencido "
        "ou desafiado diante da vila inteira. Se a vila parar de pagar, os capangas largam a cancela e ele luta "
        "sozinho; senão, quem guarda o casarão chama os capangas para a luta.",
        "Com Bráulio superado, falta decidir o pedágio: derrubar a cancela e abrir a ponte para todos, deixar a "
        "vila cobrar o pedágio para refazer o que derreteu ou entregar a ponte e os recibos à Guilda.",
    ),
    span="cerca de 12 a 15 turnos",
    recommended_level=6,
    rank_minimo="C",
    contrato=True,
    final_enemy=("braulio_pedagio", "Bráulio Pedágio", 60, 15),
    final_enemy_stats=(("ataque", 6), ("dado", 12), ("danoMod", 3), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("ferroRastreado", "Destino do ferro do pedágio descoberto", "narrativo"),
        ("paiLocalizado", "Segredo do porão do casarão descoberto", "narrativo"),
        ("braulioSuperado", "Bráulio Pedágio superado", "inimigo"),
        ("destinoDoPedagio", "Destino do pedágio decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    abertura=_abertura("O herói chega à cancela da ponte da Vila Seca, onde uma fila de moradores espera para "
                       "pagar em ferro."),
    # Mecânica declarada (docs/fases/fase-contratos-pedagio.md): INVESTIGAÇÃO com testemunha comprometida +
    # INFILTRAÇÃO. Rosália em duas camadas (campo `coacao` de app/engine/npcs.py): as pistas dela revelam a
    # colaboração (ferroRastreado); a coerção só com a pista `noite` ou com o porão (paiLocalizado), achado
    # pelo capataz do casarão (furtividade/seguir, interrogatório, distração ou exame dos fundos).
    pontos=(
        {"id": "recibos", "rotulo": "Os recibos do pedágio", "onde": "cancela da ponte", "ator": "rosalia",
         "entrega": "Os recibos de Bráulio têm a letra miúda do caderno de Rosália.",
         "alimenta": "ferroRastreado", "metodos": ["investigar"], "pistas": ["recibos"], "equivalentes": [],
         "dica": "Vale examinar de perto os recibos que Bráulio assina e comparar com o caderno de cobranças."},
        {"id": "mastins", "rotulo": "Os mastins de ferro", "onde": "cancela da ponte", "ator": "rosalia",
         "entrega": "Os mastins de Bráulio tratam Rosália como gente da casa.",
         "alimenta": "ferroRastreado", "metodos": ["observar"], "pistas": ["mastins"], "equivalentes": [],
         "dica": "Vale observar como os mastins de ferro reagem a quem passa pela cancela."},
        {"id": "carrocas", "rotulo": "O rastro das carroças de ferro", "onde": "rua das carroças", "ator": "rosalia",
         "entrega": "As carroças de ferro vão para o casarão da ponte, na hora que o caderno de Rosália marca.",
         "alimenta": "ferroRastreado", "metodos": ["arredores"], "pistas": ["carrocas"], "equivalentes": [],
         "dica": "Vale olhar os sulcos das rodas na rua das carroças e para onde eles vão."},
        {"id": "rosalia", "rotulo": "Rosália, a escriturária", "onde": "vila", "ator": "rosalia",
         "entrega": "O jeito de Rosália quando o assunto é o casarão, e aonde ela vai à noite.",
         "alimenta": "ferroRastreado", "metodos": ["conversar", "seguir"], "pistas": ["silencio", "noite"],
         "equivalentes": [], "dica": "Vale conversar com Rosália sobre o casarão, ou segui-la de longe à noite."},
        {"id": "capataz", "rotulo": "O capataz de chapéu de couro", "onde": "casarão da ponte", "ator": "capataz",
         "entrega": "O caminho do capataz até o porão, e o que ele leva para lá.",
         "alimenta": "paiLocalizado", "metodos": ["seguir", "observar", "conversar"],
         "pistas": ["porao", "chave", "bebida"], "equivalentes": [],
         "dica": "Vale seguir o capataz sem ser visto, observar o que ele carrega ou puxar conversa com ele."},
        {"id": "fundos", "rotulo": "Os fundos do casarão", "onde": "casarão da ponte", "ator": "capataz",
         "entrega": "A grade rente ao chão nos fundos do casarão, e a hora em que os mastins comem.",
         "alimenta": "paiLocalizado", "metodos": ["investigar", "arredores"], "pistas": ["grade", "troca"],
         "equivalentes": [], "dica": "Vale examinar os fundos do casarão, longe da porta da frente."},
    ),
    atores=(
        {
            # Primeiro na lista: no casarão, a ação sem nome mira quem guarda o lugar, não quem acompanha o herói.
            "id": "capataz",
            "perfil": "guarda",
            "hostilidade": 4,  # sozinho com os mastins no casarão: suspeita alta vira luta, com os capangas
            "percepcao": 3,  # os mastins farejam junto: passiva 13, 18 procurando
            "descricao": "vigia o casarão com os mastins, desce à cozinha duas vezes por dia com pão e água, confere "
                         "barulhos e chama os capangas de Bráulio quando vê um intruso",
            "nomePublico": "Capataz de chapéu de couro",
            "referencia": "capataz",
            "nomeReal": "o carcereiro do porão do casarão",
            "identidade": "é o carcereiro de Anselmo Tento, pai de Rosália, preso no porão do casarão para obrigá-la "
                          "a escrever os recibos de Bráulio",
            "segredo": "o porão fica sob a cozinha; a grade de respiro dá para os fundos, rente ao chão",
            "termos": ["Anselmo"],
            "locais": ["casarao", "porao", "fundos", "cozinha"],
            "inimigoId": "capangas_braulio",
            "aliado": {"id": "capangas_braulio", "nome": "Capangas de Bráulio", "vida": 14, "ca": 13, "ataque": 4,
                       "dado": 6, "danoMod": 2, "tipoDano": "contundente"},
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "paiLocalizado",
            "pistas": [
                {"id": "chave", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "O capataz leva no cinto uma chave grande que não abre nenhuma porta da frente, e desce à "
                          "cozinha com pão e uma caneca d'água."},
                {"id": "troca", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "Ao meio-dia os mastins comem nos fundos e o capataz sobe para a cancela: os fundos ficam "
                          "sem vigia por um bom tempo."},
                {"id": "bebida", "metodo": "conversar", "cd": 14, "peso": 2,
                 "texto": "Solto na conversa, o capataz ri: \"o velho lá de baixo é a coleira da escriturária; "
                          "enquanto ele come, ela escreve\"."},
                {"id": "grade", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "Nos fundos, uma grade de respiro rente ao chão dá para um porão sob a cozinha. Lá dentro, "
                          "uma caneca de lata e alguém que tosse baixinho."},
                {"id": "porao", "metodo": "seguir", "cd": 14, "peso": 3,
                 "texto": "Seguindo o capataz sem ser visto pela porta dos fundos, você o vê descer ao porão sob a "
                          "cozinha. Acorrentado lá embaixo, um velho magro pergunta pela filha: é Anselmo Tento, o "
                          "pai de Rosália."},
            ],
        },
        {
            "id": "rosalia",
            # Contrabandista: desconversa com meias-verdades e, acusada, foge (evasivo só tem "fugir"; o civil
            # sorteava entre fugir e pedir ajuda, e a fuga para o casarão é a consequência declarada).
            "perfil": "contrabandista",
            "percepcao": 1,
            "descricao": "acompanha o herói com o caderno de cobranças, ajuda no que pode, desconversa sobre o "
                         "casarão e foge para lá se for acusada",
            "nomePublico": "Rosália, a escriturária",
            "referencia": "Rosália",
            "nomeReal": "Rosália Tento, informante às escondidas",
            "identidade": "trabalha para Bráulio às escondidas: escreve os recibos dele e marca no caderno a hora "
                          "das carroças de ferro que levam o pedágio para o casarão da ponte",
            "segredo": "a letra dos recibos é a dela, e ela sabe para onde vai cada carroça de ferro",
            "termos": ["informante"],
            "locais": ["cancela", "vila", "carroca", "rua"],
            "rotaFuga": "pela ponte, para dentro do casarão de Bráulio",
            "destinoFuga": ["casarao"],
            "rastroFuga": "Pegadas leves e uma folha caída do caderno de cobranças levam pela ponte até o casarão "
                          "de Bráulio.",
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "ferroRastreado",
            "coacao": {
                "marco": "paiLocalizado",
                "pistas": ["noite"],
                "coercao": "o pai dela, Anselmo Tento, está preso no porão do casarão; ela trabalha para Bráulio "
                           "para que ele continue vivo",
                "avisa": "capataz",
                "aviso": "Do outro lado da ponte, os mastins do casarão latem e as tochas da cancela se acendem.",
                "aliada": "Rosália desaba: o pai está preso no porão do casarão, e cada recibo é o preço da vida "
                          "dele. Daqui em diante, ela está do seu lado.",
                "notaAliada": "conta o que sabe do casarão, guia o herói pela vila e não foge nem o trai",
                "entrega": {"ator": "capataz", "pista": "troca"},
                "vila": {"ator": "capataz", "flag": "vilaParouDePagar",
                         "texto": "Rosália corre a vila com a notícia do porão: ninguém paga o pedágio hoje. Sem o "
                                  "ferro, os capangas de Bráulio largam a cancela.",
                         "nota": "A vila parou de pagar: Bráulio está sem capangas e pode ser desafiado diante da "
                                 "vila inteira."},
            },
            "pistas": [
                {"id": "mastins", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Os mastins de ferro de Bráulio, que rosnam para a vila inteira, abanam o rabo para Rosália "
                          "como para gente da casa."},
                {"id": "silencio", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Quando o assunto é o casarão, Rosália fecha o caderno, muda de assunto e jura que só faz "
                          "as contas da vila."},
                {"id": "recibos", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "Os recibos que Bráulio assina têm a mesma letra miúda do caderno de cobranças: é Rosália "
                          "quem os escreve."},
                {"id": "carrocas", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "Os sulcos das carroças de ferro vão da vila ao casarão da ponte, e o caderno de Rosália "
                          "marca a hora exata de cada uma."},
                {"id": "noite", "metodo": "seguir", "cd": 15, "peso": 1,
                 "texto": "Seguindo Rosália de longe à noite, você a vê ajoelhar nos fundos do casarão e passar pão "
                          "por uma grade rente ao chão. Uma voz de velho responde lá de baixo: \"filha\"."},
            ],
        },
    ),
)

CONTRATOS: tuple[MissionScript, ...] = (HORTO, FEIRA, NINHO, ESTRADA, CONTRAPESO, VALE, PEDAGIO, POCO, TORRES, FENDA,
                                        LOTE, CADERNO, CARTAS, ESTALAGEM, CACADA)

for _contrato in CONTRATOS:
    CATALOG[_contrato.id] = _contrato
