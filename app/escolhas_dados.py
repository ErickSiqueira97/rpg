"""Fase 2, item 17: a escolha consequente de cada missão solo do catálogo (decisão 1 do plano: escrita à mão).

Cada missão tem uma escolha oferecida logo no começo (item 18: até o 3º turno), antes do clímax. As duas saídas
têm peso: o motor aplica o efeito, grava no Diário e a tela de recompensas devolve o eco ("Porque você…").

Campo da escolha ``pessoas`` (cartão 159, anti-spoiler): quem a pergunta e os chips nomeiam. A tela só mostra a
escolha depois que a narração apresentou cada um (app/escolhas.revelada); o narrador a recebe antes, para montar a
cena. NPC cadastrado da missão (ator) que o texto cite já entra sozinho na mesma régua.

Campo da escolha ``encontro`` (cartão 394): quem a escolha põe em cena sem ser nomeado em ``pessoas`` (o guarda do cais,
a estalajadeira; ator da missão, pelo nome público). Feita a escolha, em qualquer saída, ``pessoas`` e ``encontro``
entram na lista de NPCs (app/escolhas.conhecer). Toda escolha declara um dos dois; ``encontro: ()`` diz, de propósito,
que ela não põe ninguém em cena (um bicho, uma carta).

Campos de cada opção:
- rotulo: o chip da tela (curto); texto: o que o chip escreve no campo.
- palavras: trechos (sem acento, minúsculos) que reconhecem a escolha no texto livre do jogador.
- diario: o fato que vai ao Diário; eco: a linha da tela de recompensas, depois de "Porque você ".
- efeito: o que o motor muda. pista (texto que entra nas pistas), chefe (fração da vida do chefe que ele perde
  antes da luta; reduzirVidaMax reduz também o máximo, sem indicar ferimento; negativa, a fração que ele ganha: chega mais forte, inteiro), vida (PV gastos agora, nunca abaixo de 1), runas (Runas a mais na conclusão, no máximo 15) e
  pistaDoAtor ((ator, pista): a pista de um NPC da missão, com o peso dela no marco dele; app/engine/npcs.py).

Nada de poder à venda: o efeito vem da escolha jogada, e as Runas são as mesmas que a missão já paga.
"""

from __future__ import annotations

from app import dados_missoes as _dados_missoes


def _op(id_: str, rotulo: str, texto: str, palavras: tuple[str, ...], diario: str, eco: str, **efeito) -> dict:
    return {"id": id_, "rotulo": rotulo, "texto": texto, "palavras": palavras, "diario": diario, "eco": eco,
            "efeito": efeito}


ESCOLHAS: dict[str, dict] = {
    "farol-de-vespera": {"encontro": ("Guarda do cais",), "pergunta": "Um dos guardas do cais escorregou na névoa e está preso entre as pedras. Socorrê-lo ou seguir o símbolo enquanto ele ainda brilha no poste?", "opcoes": (
        _op("socorrer", "Socorrer o guarda", "Desço nas pedras e socorro o guarda preso.", ("socorr", "ajudo o guarda", "salvo o guarda", "tiro o guarda"),
            "Socorreu o guarda preso nas pedras do cais.", "socorreu o guarda do cais, a guarda de Véspera mandou um agradecimento em Runas.", vida=2, runas=10),
        _op("seguir", "Seguir o símbolo", "Deixo o guarda para os colegas e sigo o símbolo do poste.", ("sigo o simbolo", "seguir o simbolo", "sigo o poste", "deixo o guarda"),
            "Seguiu o símbolo do poste e deixou o guarda para os colegas.", "seguiu o símbolo a tempo, achou a escada de serviço e pegou o Guardião desprevenido.",
            pista="O símbolo do poste aponta a escada de serviço do farol.", chefe=0.15),
    )},
    "livro-do-sal": {"pessoas": ("Tico", "Odete"), "pergunta": "Tico, o aprendiz, implora que você não conte à mestra Odete que ele deixou o cofre aberto. Proteger o menino ou contar a verdade?", "opcoes": (
        _op("proteger", "Proteger Tico", "Prometo a Tico que não conto nada à mestra Odete.", ("protejo o tico", "prometo a tico", "nao conto", "guardo o segredo do tico"),
            "Guardou o segredo de Tico.", "protegeu Tico, ele te contou por onde o homem de capa fugiu.",
            pista="Tico viu o homem de capa encerada sair pelo cais dos salgadores."),
        _op("contar", "Contar a Odete", "Conto à mestra Odete que Tico deixou o cofre aberto.", ("conto a odete", "conto a mestra", "conto a verdade", "denuncio o tico"),
            "Contou a Odete que Tico deixou o cofre aberto.", "contou a verdade a Odete, a Guilda do Sal pagou um extra pela honestidade.", runas=12),
    )},
    "contrato-horto-borrado": {"encontro": ("Velha jardineira",), "pergunta": "A bica de tinta crua também alimenta a única horta de uma velha jardineira. Fechar a bica agora ou deixá-la correr até o fim do contrato?", "opcoes": (
        _op("fechar", "Fechar a bica agora", "Fecho a bica de tinta crua agora, mesmo com a horta da jardineira.", ("fecho a bica", "fechar a bica", "tapo a bica", "tampo o cano"),
            "Fechou a bica e secou a horta da jardineira.", "fechou a bica cedo, a Lebre Borrão chegou magra e fraca.", chefe=0.2),
        _op("deixar", "Poupar a horta", "Deixo a bica correr e aviso a jardineira para colher antes.", ("deixo a bica", "poupo a horta", "aviso a jardineira", "colher antes"),
            "Poupou a horta da jardineira até a colheita.", "poupou a horta, a jardineira dividiu a colheita e as Runas da venda.", runas=10),
    )},
    "contrato-feira-horas-vagas": {"encontro": ("Vendedor do viaduto",), "pergunta": "No Viaduto das Engrenagens, um vendedor oferece um atalho pelo meio das engrenagens, onde o tempo corre torto. Pegar o atalho ou ir pelo caminho longo?", "opcoes": (
        _op("atalho", "Pegar o atalho", "Pego o atalho pelo meio das engrenagens.", ("pego o atalho", "atalho", "pelo meio das engrenagens"),
            "Cortou caminho pelas engrenagens e perdeu fôlego no tempo torto.", "cortou pelas engrenagens, chegou antes do Ladrão de Minutos montar a armadilha.",
            vida=2, chefe=0.15, reduzirVidaMax=True),
        _op("longo", "Ir pelo caminho longo", "Vou pelo caminho longo, com calma, e observo quem me segue.", ("caminho longo", "vou com calma", "observo quem me segue"),
            "Foi pelo caminho longo e viu o homem de luvas cinza seguindo.", "foi pelo caminho longo, descobriu quem te seguia antes da feira.",
            pista="Um homem de luvas cinza seguiu você pelo viaduto inteiro."),
    )},
    "contrato-ninho-raso": {"encontro": (), "pergunta": "Um bicho de sal pequeno, ferido, bloqueia um corredor lateral. Quebrá-lo para passar ou contornar pelos degraus que sobem?", "opcoes": (
        _op("quebrar", "Quebrar o bicho", "Quebro o bicho de sal ferido e passo pelo corredor.", ("quebro o bicho", "quebrar o bicho", "esmago"),
            "Quebrou o bicho de sal ferido no corredor lateral.", "abriu o corredor lateral, chegou à Matriarca por trás.", chefe=0.15),
        _op("poupar", "Poupar e contornar", "Deixo o bicho de sal em paz e contorno pelos degraus.", ("deixo o bicho", "poupo o bicho", "contorno", "em paz"),
            "Poupou o bicho de sal e contornou pelos degraus.", "poupou o bicho de sal, ele te seguiu e mostrou onde a rachadura pulsa.",
            pista="O bicho de sal poupado leva até a rachadura que pulsa."),
    )},
    "contrato-estrada-de-brasa": {"encontro": ("Carroceiro queimado", "Filha do carroceiro"), "pergunta": "Um carroceiro queimado pede que você leve a filha dele até a vila antes de caçar o bando. Escoltar a menina ou seguir o rastro ainda quente?", "opcoes": (
        _op("escoltar", "Escoltar a menina", "Levo a filha do carroceiro até a vila primeiro.", ("levo a filha", "escolto a menina", "levo a menina", "escoltar"),
            "Escoltou a filha do carroceiro até a vila.", "escoltou a menina, o carroceiro pagou a viagem em Runas.", runas=10),
        _op("rastro", "Seguir o rastro", "Sigo o rastro do bando enquanto ainda está quente.", ("sigo o rastro", "rastro quente", "persigo o bando"),
            "Seguiu o rastro quente do bando.", "seguiu o rastro quente, achou o arquivo desabado antes de o bando trancar a porta.",
            pista="O rastro do bando termina num arquivo desabado.", chefe=0.1),
    )},
    "contrato-masmorra-contrapeso": {"encontro": ("Relojoeiro desaparecido",), "pergunta": "Um relojoeiro antigo está preso numa sala que gira. Parar o pêndulo da sala para soltá-lo, mesmo arriscando o ritmo, ou deixá-lo e seguir?", "opcoes": (
        _op("soltar", "Soltar o relojoeiro", "Paro o pêndulo da sala e solto o relojoeiro.", ("solto o relojoeiro", "paro o pendulo", "libero o relojoeiro"),
            "Soltou o relojoeiro preso na sala giratória.", "soltou o relojoeiro, ele te ensinou a medir o vai e vem.",
            vida=2, pistaDoAtor=("relojoeiro", "batidas")),
        _op("seguir", "Seguir em frente", "Deixo o relojoeiro e sigo pelo corredor aberto.", ("deixo o relojoeiro", "sigo pelo corredor", "sigo em frente"),
            "Deixou o relojoeiro e seguiu no ritmo.", "seguiu sem parar o ritmo, o Autômato ainda não tinha dado corda.", chefe=0.15),
    )},
    "contrato-vale-desbotado": {"encontro": (), "pergunta": "Uma raposa desbotada, quase cinza, segue você pela trilha. Devolver a ela um pouco da sua tinta ou espantá-la para não denunciar sua chegada?", "opcoes": (
        _op("devolver", "Dar cor à raposa", "Passo um pouco da minha tinta na raposa desbotada.", ("dou cor", "devolvo a cor", "passo um pouco da minha tinta", "tinta na raposa"),
            "Devolveu um pouco de cor à raposa desbotada.", "deu cor à raposa, ela te levou pela trilha certa da gruta.",
            pista="A raposa colorida conhece a trilha que leva à gruta pelo lado das cores vivas."),
        _op("espantar", "Espantar a raposa", "Espanto a raposa para ela não denunciar minha chegada.", ("espanto a raposa", "espantar", "enxoto"),
            "Espantou a raposa para chegar em silêncio.", "chegou em silêncio, a Corça não te viu se aproximar.", chefe=0.15),
    )},
    "contrato-pedagio-da-vila-seca": {"pessoas": ("Rosália", "Bráulio"), "pergunta": "Rosália, a escriturária, pede que você queime a página com o nome do irmão dela, que deve o pedágio. Queimar a página ou guardar o caderno inteiro como prova?", "opcoes": (
        _op("queimar", "Queimar a página", "Queimo a página com o nome do irmão de Rosália.", ("queimo a pagina", "queimar a pagina", "arranco a pagina"),
            "Queimou a página do irmão de Rosália.", "queimou a página, Rosália te contou o caminho das carroças de ferro.",
            pista="As carroças de ferro saem da vila à meia-noite pela ponte do casarão."),
        _op("guardar", "Guardar como prova", "Guardo o caderno inteiro como prova contra Bráulio.", ("guardo o caderno", "como prova", "fico com o caderno"),
            "Guardou o caderno inteiro como prova.", "guardou o caderno, a Guilda pagou um extra pela prova completa.", runas=12),
    )},
    "contrato-poco-segundo": {"encontro": ("Batedor ferido",), "pergunta": "Um batedor ferido pede que você o leve de volta ao primeiro andar. Carregá-lo para cima ou deixá-lo com água e seguir descendo?", "opcoes": (
        _op("carregar", "Levar o batedor", "Carrego o batedor ferido de volta ao primeiro andar.", ("carrego o batedor", "levo o batedor", "subo com ele"),
            "Carregou o batedor ferido de volta.", "salvou o batedor, os outros batedores te deram o mapa de giz deles.",
            vida=3, pista="O mapa de giz dos batedores marca o andar que se repete diferente."),
        _op("descer", "Seguir descendo", "Deixo água com o batedor e sigo descendo.", ("deixo agua", "sigo descendo", "continuo descendo"),
            "Deixou o batedor com água e seguiu descendo.", "desceu sem perder tempo, chegou ao Guardião antes do coração bater forte.", chefe=0.15),
    )},
    "contrato-torres-de-cinza": {"encontro": ("Cinzento que lembra o nome",), "pergunta": "Um cinzento que ainda lembra o próprio nome pede para fugir com você. Levá-lo junto ou deixá-lo na fila para não chamar atenção?", "opcoes": (
        _op("levar", "Levar o cinzento", "Levo o cinzento que lembra o nome comigo.", ("levo o cinzento", "fuja comigo", "trago o cinzento"),
            "Levou junto o cinzento que lembrava o nome.", "salvou o cinzento, ele mostrou a tenda do Marechal.",
            pista="O cinzento que lembra o nome sabe qual tenda é a do Marechal."),
        _op("deixar", "Deixar na fila", "Deixo o cinzento na fila e sigo escondido.", ("deixo o cinzento", "deixo na fila", "sigo escondido"),
            "Deixou o cinzento na fila e seguiu escondido.", "passou despercebido, o Marechal não teve tempo de fechar a guarda.", chefe=0.15),
    )},
    "contrato-fenda-rubra": {"encontro": ("Aldeões da fenda",), "pergunta": "Os aldeões oferecem uma ovelha para você usar de isca e afastar a dragoa do ninho. Aceitar a isca ou entrar sem ela?", "opcoes": (
        _op("isca", "Usar a isca", "Aceito a ovelha e uso como isca para afastar a dragoa.", ("aceito a ovelha", "uso a isca", "uso como isca", "como isca"),
            "Usou a ovelha dos aldeões como isca.", "afastou a dragoa com a isca, ela voltou ao ninho cansada.", chefe=0.2),
        _op("sem_isca", "Entrar sem isca", "Recuso a ovelha e entro no ninho sem isca.", ("recuso a ovelha", "sem isca", "devolvo a ovelha"),
            "Recusou a ovelha e entrou sem isca.", "devolveu a ovelha, os aldeões juntaram Runas para a Guilda.", runas=12),
    )},
    "contrato-lote-sem-mundo": {"encontro": ("Comprador mascarado",), "pergunta": "Um comprador mascarado oferece uma bolsa para você sair do salão por dez minutos. Aceitar e vigiar de longe ou recusar e ficar ao lado da caixa?", "opcoes": (
        _op("vigiar", "Fingir que aceita", "Finjo aceitar a bolsa e vigio o salão de longe.", ("finjo aceitar", "vigio de longe", "aceito a bolsa"),
            "Fingiu aceitar o suborno e vigiou de longe.", "vigiou de longe, viu Vesna trocar de máscara.",
            pista="Vesna Martelo-Frio usa duas máscaras: a de comprador e a de leiloeira."),
        _op("ficar", "Ficar com a caixa", "Recuso a bolsa e fico ao lado da caixa.", ("recuso a bolsa", "fico ao lado", "fico com a caixa"),
            "Recusou o suborno e ficou com a caixa.", "ficou com a caixa, a Casa de Lances pagou um bônus pela guarda.", runas=12),
    )},
    "contrato-caderno-de-cinzas": {"encontro": (), "pergunta": "Uma página tem o nome de uma criança ainda viva, escrito pela metade. Apagar o nome agora, gastando sua força, ou guardar a página como pista?", "opcoes": (
        _op("apagar", "Apagar o nome", "Apago o nome da criança da página de cinzas.", ("apago o nome", "apagar o nome", "risco o nome"),
            "Apagou o nome da criança do caderno.", "salvou a criança do caderno, a família dela te pagou em Runas.", vida=2, runas=10),
        _op("guardar", "Guardar a página", "Guardo a página como pista para achar o autor.", ("guardo a pagina", "como pista", "levo a pagina"),
            "Guardou a página com o nome pela metade.", "guardou a página, a letra levou ao Escriba antes do próximo nome.",
            pista="A letra da página bate com a dos recibos do Arquivo Queimado."),
    )},
    "contrato-cartas-ao-ontem": {"encontro": (), "pergunta": "Uma carta antiga, ainda lacrada, é de uma mãe para o filho que morreu ontem. Postá-la para o dia anterior ou abri-la para ler a mudança?", "opcoes": (
        _op("postar", "Postar a carta", "Posto a carta da mãe para o dia anterior.", ("posto a carta", "postar a carta", "mando a carta"),
            "Postou a carta da mãe para o dia anterior.", "postou a carta, o filho da vizinha amanheceu vivo e a rua inteira te agradeceu.", runas=10),
        _op("abrir", "Abrir a carta", "Abro a carta lacrada para ler o que muda.", ("abro a carta", "abrir a carta", "leio a carta"),
            "Abriu a carta e leu a mudança.", "leu a carta, descobriu o horário em que o Postilhão carimba.",
            pista="O Postilhão carimba às três da manhã, quando o sino torto toca sozinho."),
    )},
    "contrato-estalagem-sem-nome": {"encontro": ("Estalajadeira",), "pergunta": "A estalajadeira oferece uma chave de ouro: um quarto de descanso de verdade, mas com o risco de esquecer. Aceitar a chave ou trabalhar a noite sem ela?", "opcoes": (
        _op("aceitar", "Aceitar a chave", "Aceito a chave de ouro e descanso no quarto.", ("aceito a chave", "chave de ouro", "durmo no quarto"),
            "Aceitou a chave de ouro e quase esqueceu o próprio nome.", "aceitou a chave e lembrou a tempo, o quarto mostrou a porta sem número.",
            vida=2, pista="O quarto da chave de ouro tem uma porta sem número atrás do espelho."),
        _op("recusar", "Trabalhar sem chave", "Recuso a chave e trabalho a noite toda sem ela.", ("recuso a chave", "sem a chave", "trabalho a noite"),
            "Recusou a chave e trabalhou a noite toda.", "trabalhou sem aceitar a chave, os hóspedes juntaram gorjetas para você.", runas=10),
    )},
    "contrato-cacada-do-rasgo": {"pessoas": ("Ilka",), "pergunta": "Ilka pede para parar e enterrar o pássaro que ela carrega morto desde o começo. Parar com ela, mesmo com a Caçada perto, ou apertar o passo?", "opcoes": (
        _op("enterrar", "Parar e enterrar", "Paro com Ilka para enterrar o pássaro dela.", ("enterro o passaro", "paro com ilka", "enterrar o passaro"),
            "Parou para Ilka enterrar o pássaro.", "parou com Ilka, ela confiou em você e contou o que a costura guarda.",
            vida=2, pista="A costura de Ilka guarda um pedaço do Véu que a Caçada quer de volta."),
        _op("apressar", "Apertar o passo", "Digo a Ilka que não dá tempo e aperto o passo.", ("aperto o passo", "nao da tempo", "seguimos rapido"),
            "Apertou o passo sem parar para o pássaro.", "apertou o passo, a Caçada chegou cansada da corrida.", chefe=0.15),
    )},
    "missao-urna-da-companhia": {"pessoas": ("Bento",), "pergunta": "Na ponte que o anão Bento escorou, uma tábua solta pode ser trocada pelas cinzas da urna como oferenda, como os antigos faziam. Deixar um punhado de cinzas ou seguir com a urna intacta?", "opcoes": (
        _op("oferenda", "Deixar a oferenda", "Deixo um punhado das cinzas na ponte, como os antigos faziam.", ("punhado das cinzas", "deixo a oferenda", "oferenda"),
            "Deixou um punhado das cinzas de Celeste na ponte de Bento.", "honrou a ponte de Bento, Joaquim viu e começou a confiar em você.",
            pista="Joaquim chorou na ponte: a avó dizia que voltaria a cada marco da companhia."),
        _op("intacta", "Manter a urna intacta", "Sigo com a urna intacta, como manda o testamento.", ("urna intacta", "como manda o testamento", "nao abro a urna"),
            "Seguiu com a urna intacta, como manda o testamento.", "seguiu o testamento à risca, o cartório de Véspera pagou a taxa da escolta.", runas=10),
    )},
    "missao-familia-de-rufino": {"pessoas": ("Rufino", "a vizinha mais velha"), "pergunta": "A vizinha mais velha diz que só fala longe de Rufino. Despistar Rufino para ouvir a vizinha ou ficar com ele, que paga a busca?", "opcoes": (
        _op("despistar", "Ouvir a vizinha", "Despisto Rufino e vou ouvir a vizinha sozinho.", ("despisto rufino", "ouvir a vizinha", "falo com a vizinha sozinho"),
            "Despistou Rufino para ouvir a vizinha.", "ouviu a vizinha longe de Rufino, soube do braço enfaixado de Clara antes de todos.",
            pista="A vizinha viu Clara fugir com o braço machucado, de madrugada, com Odete."),
        _op("ficar", "Ficar com Rufino", "Fico com Rufino e sigo a busca com ele.", ("fico com rufino", "sigo com rufino", "com ele"),
            "Ficou com Rufino durante a busca.", "ficou com Rufino, ele pagou adiantado e confiou na sua palavra.", runas=10),
    )},
    "missao-hora-que-se-repete": {"pessoas": ("Íris",), "pergunta": "Na segunda volta da hora, um menino cai da escada da praça, e você sabe que vai cair de novo. Segurar o menino ou usar a volta para seguir a relojoeira?", "opcoes": (
        _op("segurar", "Segurar o menino", "Corro para a praça e seguro o menino antes da queda.", ("seguro o menino", "salvo o menino", "pego o menino"),
            "Segurou o menino antes da queda.", "salvou o menino, a mãe dele te pagou em Runas quando a hora voltou a andar.", runas=10),
        _op("seguir", "Seguir a relojoeira", "Uso a volta para seguir a relojoeira Íris.", ("sigo a relojoeira", "seguir a relojoeira", "seguir a iris", "sigo a iris"),
            "Usou a volta para seguir a relojoeira Íris.", "seguiu Íris, viu onde ela esconde a chave do relógio.",
            pista="Íris esconde uma chave de corda no forro do avental."),
    )},
    "travessia-livro-de-contas": {"pessoas": ("Vasco", "Benedita"), "pergunta": "Um marinheiro jovem confessa que ajudou a esconder as caixas de Vasco por dinheiro. Entregá-lo à Capitã Benedita ou acobertá-lo em troca do que ele sabe?", "opcoes": (
        _op("entregar", "Entregá-lo à Capitã", "Levo o marinheiro à Capitã Benedita.", ("levo o marinheiro", "entrego o marinheiro", "conto a capita"),
            "Entregou o marinheiro jovem à Capitã.", "entregou o marinheiro, a Capitã dobrou sua parte na travessia.", runas=12),
        _op("acobertar", "Acobertar o marinheiro", "Acoberto o marinheiro em troca do que ele sabe de Vasco.", ("acoberto", "em troca do que ele sabe", "nao conto a capita"),
            "Acobertou o marinheiro em troca de informação.", "acobertou o marinheiro, ele mostrou o fundo falso das caixas de Vasco.",
            pista="As caixas de Vasco têm fundo falso, abertas pela quina de baixo."),
    )},
    "travessia-fruto-que-nao-apodrece": {"encontro": ("Tripulante",), "pergunta": "Na tempestade, a caixa dos frutos escorrega para o mar junto com um tripulante. Salvar o tripulante ou a caixa?", "opcoes": (
        _op("tripulante", "Salvar o tripulante", "Pulo para segurar o tripulante e deixo a caixa ir.", ("salvo o tripulante", "seguro o tripulante", "deixo a caixa"),
            "Salvou o tripulante e quase perdeu a caixa (a tripulação a pescou depois, com dois frutos a menos).", "salvou o tripulante, a tripulação inteira lutou ao seu lado contra o Colecionador.", chefe=0.2),
        _op("caixa", "Salvar a caixa", "Seguro a caixa dos frutos antes que caia no mar.", ("seguro a caixa", "salvo a caixa", "pego a caixa"),
            "Salvou a caixa, e a tripulação resgatou o tripulante com uma corda, ferido.", "salvou a caixa inteira, o diário da dona revelou o segredo do Colecionador.",
            pista="O Colecionador já comeu um fruto e precisa de outro para não virar pó."),
    )},
    "travessia-imediato-partido": {"pessoas": ("Bertoldo",), "pergunta": "Os saqueadores pedem metade do remédio de ferrugem para os relojoeiros de Bertoldo. Dar a metade ou guardar tudo para as Docas?", "opcoes": (
        _op("dar", "Dar a metade", "Dou metade do remédio de ferrugem aos saqueadores.", ("dou metade", "dou o remedio", "divido o remedio"),
            "Deu metade do remédio aos saqueadores de Bertoldo.", "dividiu o remédio, metade dos saqueadores largou Bertoldo antes da luta.", chefe=0.2),
        _op("guardar", "Guardar tudo", "Guardo o remédio inteiro para as Docas do Metrônomo.", ("guardo o remedio", "guardo tudo", "nao dou"),
            "Guardou o remédio inteiro para as Docas.", "guardou o remédio, as Docas pagaram a carga completa.", runas=12),
    )},
    "missao-estalagem-nomes-riscados": {"pessoas": ("Graça", "o criado sem nome"), "pergunta": "Um criado sem nome reconhece a voz de Graça e pede que você não conte a ela quem ele é. Contar a Graça ou respeitar o pedido dele?", "opcoes": (
        _op("contar", "Contar a Graça", "Conto a Graça quem o criado é de verdade.", ("conto a graca", "conto que o criado", "aviso a graca"),
            "Contou a Graça quem era o criado sem nome.", "contou a Graça, ela ficou ao seu lado e pagou a busca inteira.", runas=10),
        _op("respeitar", "Respeitar o pedido", "Respeito o pedido do criado e fico calado.", ("respeito o pedido", "fico calado", "nao conto"),
            "Respeitou o pedido do criado sem nome.", "guardou o segredo do criado, ele te mostrou onde Elói guarda o livro à noite.",
            pista="Elói tranca o livro de hóspedes no forno frio da cozinha à noite."),
    )},
    "missao-correio-que-entrega-ontem": {"encontro": ("o agente do correio de luvas pretas",), "pergunta": "Silvano oferece mandar uma carta sua para o dia de ontem. Escrever a carta ou recusar e examinar a caixa velha?", "opcoes": (
        _op("escrever", "Escrever a carta", "Escrevo uma carta para mim mesmo, no dia de ontem.", ("escrevo uma carta", "escrever a carta", "mando uma carta"),
            "Escreveu uma carta para o dia de ontem e acordou um pouco mais cansado.", "escreveu para o ontem, você chegou avisado e o Mastim errou o bote.",
            vida=2, chefe=0.15),
        _op("examinar", "Examinar a caixa velha", "Recuso a carta e examino a caixa velha dos fundos.", ("examino a caixa", "recuso a carta", "olho a caixa velha"),
            "Recusou a carta e examinou a caixa velha.", "examinou a caixa, achou o carimbo que a fera vem comer.",
            pista="A caixa velha tem um carimbo de ferro mordido: a fera vem atrás dele."),
    )},
    "missao-exame-dos-cartografos": {"encontro": ("Outro candidato",), "pergunta": "Na segunda etapa, outro candidato pede para copiar o seu mapa. Dividir o mapa ou guardá-lo para você?", "opcoes": (
        _op("dividir", "Dividir o mapa", "Divido o meu mapa com o outro candidato.", ("divido o meu mapa", "divido o mapa", "dividir o mapa", "empresto o mapa"),
            "Dividiu o mapa com outro candidato.", "dividiu o mapa, o outro candidato te contou quem a examinadora reprova.",
            pista="Mestra Íngrid só reprova quem desenha o que ainda não existe."),
        _op("guardar", "Guardar o mapa", "Guardo o mapa só para mim.", ("guardo o mapa", "so para mim", "nao divido"),
            "Guardou o mapa só para si.", "guardou o mapa, passou na etapa com nota alta e uma bolsa da Casa.", runas=10),
    )},
    "missao-torneio-da-taca-rachada": {"pessoas": ("Barão",), "pergunta": "Antes da sua luta, um eco que perdeu ontem pede ajuda para fugir da arena. Ajudar o eco ou aproveitar o banquete do Barão?", "opcoes": (
        _op("ajudar", "Ajudar o eco a fugir", "Ajudo o eco derrotado a fugir da arena.", ("ajudo o eco", "eco a fugir", "solto o eco"),
            "Ajudou um eco derrotado a fugir.", "ajudou o eco, ele contou o que o Barão faz com quem perde.",
            pista="Os ecos que perdem viram areia da arena: o Barão os varre para baixo da taça."),
        _op("banquete", "Ir ao banquete", "Vou ao banquete do Barão e como bem antes da luta.", ("vou ao banquete", "banquete", "como bem"),
            "Foi ao banquete do Barão antes da luta.", "comeu bem no banquete, entrou na arena descansado.", chefe=0.1, runas=5),
    )},
    "missao-muralha-de-brumal": {"encontro": ("Família de pastores",), "pergunta": "Uma família de pastores pede para entrar na cidade antes do anoitecer. Abrir o portão para eles ou mantê-lo fechado como manda o conselho?", "opcoes": (
        _op("abrir", "Abrir o portão", "Abro o portão para a família de pastores.", ("abro o portao", "deixo entrar", "abrir o portao"),
            "Abriu o portão para os pastores.", "abriu o portão, os pastores contaram que os gigantes nunca tocam quem fica fora.",
            pista="Os gigantes passam pelos pastores sem tocar: eles só vêm atrás de quem está dentro do muro."),
        _op("fechar", "Manter fechado", "Mantenho o portão fechado, como manda o conselho.", ("mantenho o portao", "portao fechado", "como manda o conselho"),
            "Manteve o portão fechado.", "obedeceu o conselho, a conselheira Vitória te pagou a vigília.", runas=10),
    )},
    "missao-casa-das-criancas-de-ferro": {"pessoas": ("Joana Bigorna", "Mãe Rosalva"), "pergunta": "Uma criança da casa pede para você levar um bilhete escondido à Joana Bigorna. Levar o bilhete agora ou ficar e vigiar a Mãe Rosalva?", "opcoes": (
        _op("bilhete", "Levar o bilhete", "Levo o bilhete da criança até a Joana Bigorna.", ("levo o bilhete", "bilhete", "entrego a joana"),
            "Levou o bilhete da criança à Joana.", "levou o bilhete, Joana juntou os ferreiros e eles cercaram a forja contigo.", chefe=0.2),
        _op("vigiar", "Vigiar a Mãe Rosalva", "Fico na casa e vigio a Mãe Rosalva à noite.", ("vigio a mae", "fico na casa", "vigiar a rosalva"),
            "Ficou na casa vigiando a Mãe Rosalva.", "vigiou a Mãe Rosalva, viu para onde ela leva as crianças.",
            pista="A Mãe Rosalva leva as crianças pela porta do fole, atrás da forja grande."),
    )},
    "missao-menina-que-segura-a-tempestade": {"pessoas": ("Clara",), "pergunta": "Clara pede para descer do telhado uma noite só, para ver a mãe. Ficar no lugar dela, segurando a tempestade, ou deixar a reza continuar?", "opcoes": (
        _op("ficar", "Ficar no lugar de Clara", "Fico no telhado no lugar de Clara por uma noite.", ("fico no lugar", "no lugar de clara", "seguro a tempestade"),
            "Segurou a tempestade no lugar de Clara por uma noite.", "deu uma noite a Clara, a família dela te pagou com o pouco que tinha.",
            vida=3, runas=10),
        _op("continuar", "Deixar a reza seguir", "Peço a Clara que continue a reza e vou falar com o vidreiro.", ("continue a reza", "falo com o vidreiro", "reza seguir"),
            "Deixou a reza seguir e foi falar com o vidreiro.", "falou com o vidreiro, soube quanto ele paga pela reza.",
            pista="Otávio Brilho paga a família de Clara em vidro, não em comida."),
    )},
    "missao-homem-que-desfia-os-anos": {"pessoas": ("Leonor",), "pergunta": "Dona Leonor, na cela, oferece desfiar um ano seu para mostrar como o Desfiador trabalha. Aceitar o preço ou recusar?", "opcoes": (
        _op("aceitar", "Aceitar o ano", "Aceito que Leonor desfie um ano meu para eu ver.", ("aceito", "desfie um ano", "pago o ano"),
            "Deixou Leonor desfiar um ano da sua vida.", "pagou um ano a Leonor, ela mostrou o fio que o Desfiador puxa.",
            vida=3, pista="O Desfiador puxa os anos pelo fio da sombra: quem anda de costas para a luz não perde nada."),
        _op("recusar", "Recusar o preço", "Recuso a oferta de Leonor e sigo procurando quem protege o Desfiador.", ("recuso", "sigo atras do curandeiro", "nao aceito"),
            "Recusou a oferta de Leonor.", "recusou Leonor, os pastores da planície te pagaram pela coragem.", runas=10),
    )},
    "missao-casa-que-anda-sobre-a-tinta": {"pessoas": ("Bia",), "pergunta": "Bia, a neta sem cor, pede para dormir no quarto da casa onde a rachadura fala. Levar Bia com você ou ir sozinho?", "opcoes": (
        _op("levar", "Levar Bia", "Levo Bia comigo até o quarto da rachadura.", ("levo bia", "bia comigo", "com a bia"),
            "Levou Bia até o quarto da rachadura.", "levou Bia, ela entendeu o que a casa reclama.",
            pista="A casa reclama do pacto: quer a cor de volta para a família, não mais para ela."),
        _op("sozinho", "Ir sozinho", "Peço a Bia que fique e vou sozinho ao quarto.", ("vou sozinho", "fique aqui", "sozinho"),
            "Foi sozinho ao quarto da rachadura.", "foi sozinho e chegou ao coração da casa antes de ela acordar.", chefe=0.15),
    )},
    "missao-palavra-que-o-comendador-levou": {"pessoas": ("o sineiro velho",), "pergunta": "Um sineiro velho pede para tocar os sinos hoje, para assustar o Mascarado. Deixar o sineiro tocar ou mandar silenciar os sinos para ouvir a cidade?", "opcoes": (
        _op("tocar", "Deixar os sinos tocarem", "Deixo o sineiro tocar os sinos hoje.", ("deixo o sineiro", "tocar os sinos", "toque os sinos"),
            "Deixou o sineiro tocar os sinos.", "deixou os sinos tocarem, a cidade se juntou à vigília e pagou o sineiro e você.", runas=10),
        _op("silenciar", "Silenciar os sinos", "Mando silenciar os sinos para ouvir a cidade.", ("silencio os sinos", "silenciar os sinos", "calo os sinos"),
            "Mandou silenciar os sinos para ouvir a cidade.", "silenciou os sinos, ouviu o bronze ranger no porão do Solar.",
            pista="No silêncio, um bronze range no porão do Solar dos Sinos."),
    )},
    "missao-tres-que-cavam-a-cinza": {"encontro": ("Condenado fujão",), "pergunta": "Um dos condenados é pego tentando fugir com o mapa do outro. Amarrar o fujão ou deixá-lo ir com a parte dele?", "opcoes": (
        _op("amarrar", "Amarrar o fujão", "Amarro o condenado fujão e seguimos os três.", ("amarro", "amarrar o fujao", "prendo o fujao"),
            "Amarrou o condenado que tentou fugir.", "manteve os três juntos, os pedaços do mapa levaram direto à Seiva.",
            pista="Os três pedaços do mapa juntos marcam um atalho pelo leito da brasa velha."),
        _op("deixar", "Deixar ir", "Deixo o condenado ir embora com a parte dele.", ("deixo ir", "deixo o condenado", "pode ir"),
            "Deixou um condenado ir embora.", "deixou o condenado ir, ele voltou com a Inspetora atrás dele e ela pagou o resgate.", runas=10),
    )},
    "missao-camaras-do-relogio-que-testa": {"pessoas": ("Aferição",), "pergunta": "A Voz da Aferição pede que você conte uma lembrança boa para ela guardar. Contar a lembrança ou mentir para não dar nada a ela?", "opcoes": (
        _op("contar", "Contar a lembrança", "Conto uma lembrança boa à Voz da Aferição.", ("conto uma lembranca", "conto a lembranca", "dou a lembranca"),
            "Contou uma lembrança boa à Voz.", "deu uma lembrança à Voz, ela abriu uma câmara a menos para você.", chefe=0.15),
        _op("mentir", "Mentir para a Voz", "Invento uma lembrança falsa para a Voz.", ("invento", "minto", "mentir"),
            "Mentiu para a Voz da Aferição.", "mentiu para a Voz, ela tropeçou e mostrou de quem é a lembrança que ela guarda.",
            pista="A Voz guarda a lembrança da filha da engenheira Severina."),
    )},
    "missao-escada-que-fura-o-teto-do-rasgo": {"pessoas": ("Cavador",), "pergunta": "No terceiro andar, um Cavador virando pedra estende a mão. Segurar a mão dele, arriscando virar pedra junto, ou subir sem olhar?", "opcoes": (
        _op("segurar", "Segurar a mão", "Seguro a mão do Cavador que está virando pedra.", ("seguro a mao", "pego a mao", "seguro o cavador"),
            "Segurou a mão do Cavador e sentiu a pedra subir pelo braço.", "segurou o Cavador, ele desceu vivo e Pito te deu as Runas da família.", vida=3, runas=12),
        _op("subir", "Subir sem olhar", "Subo sem olhar para trás.", ("subo sem olhar", "sem olhar", "continuo subindo"),
            "Subiu sem olhar para o Cavador.", "subiu sem olhar, viu no degrau seguinte o nome dele já escrito no livro da Administradora.",
            pista="O livro de pedra da Administradora tem o nome de quem vai virar pedra antes da prova."),
    )},
    "missao-pedido-que-vira-vidro": {"pessoas": ("Tutor Benévolo",), "pergunta": "O Tutor Benévolo oferece um pedido também a você. Recusar na frente das crianças ou fingir que aceita para ver o contrato?", "opcoes": (
        _op("recusar", "Recusar o pedido", "Recuso o pedido do Tutor na frente das crianças.", ("recuso o pedido", "recuso", "nao quero"),
            "Recusou o pedido do Tutor na frente das crianças.", "recusou o Tutor em voz alta, três crianças desistiram do pedido e a Primeira Desejante ficou mais fraca.", chefe=0.2),
        _op("fingir", "Fingir que aceita", "Finjo aceitar para ler o contrato do Tutor.", ("finjo aceitar", "leio o contrato", "fingir"),
            "Fingiu aceitar o pedido para ler o contrato.", "leu o contrato do Tutor, achou a cláusula da Grande Ampulheta.",
            pista="O contrato do Tutor diz que cada vidro vira um grão da Grande Ampulheta."),
    )},
    "cripta-de-khorval": {"encontro": ("Mineiros de Pedrasul",), "pergunta": "Os mineiros de Pedrasul mal falam dos sumidos, de medo. Ganhar a confiança da vila antes de descer ou forçar a entrada da cripta por conta própria?", "opcoes": (
        _op("ouvir", "Ouvir os mineiros", "Fico na vila e ouço os mineiros antes de descer.", ("ouco os mineiros", "ouvir os mineiros", "falo com os mineiros", "converso com a vila"),
            "Ouviu os mineiros de Pedrasul antes de descer à cripta.", "ouviu os mineiros, desceu sabendo onde o chão da cripta é firme.",
            pista="Os mineiros marcam os trechos firmes do chão da cripta: quem desce avisado não acorda a pedra à toa."),
        _op("forcar", "Forçar a entrada", "Forço a passagem sob o moinho por conta própria.", ("forco a passagem", "forcar a entrada", "desco sozinho", "arrombo a entrada"),
            "Forçou a passagem sob o velho moinho sem avisar a vila.", "forçou a passagem, o estrondo acordou a Aranhapétrea no meio do sono e ela perdeu o prumo.", vida=2, chefe=0.15),
    )},
}

# Missões geradas pelo importador (scripts/gerar_missao.py): a escolha mora no data/missoes/<id>.json.
ESCOLHAS.update(_dados_missoes.escolhas())


# Rotina, molde da escolta (docs/fases/fase-rotina-escolta.md): o marco rotaEscolhida é esta escolha. A rota curta
# enfrenta a emboscada inteira, mas a pressa paga Runas e dá uma pista do trecho estreito; a rota longa encontra a
# emboscada pela metade, ao custo do desgaste da volta e sem o bônus. Uma escolha por contrato (5 lugares × 6 ranks),
# montada do texto-molde abaixo. Os nomes de bando variam em gênero e número: o sujeito é sempre "a emboscada de".
# Por rank: (Runas da rota curta, fração da vida da emboscada que a rota longa tira, PV gastos na rota longa).
_ESCOLTA_POR_RANK = {"E": (5, 0.2, 2), "D": (8, 0.2, 3), "C": (10, 0.2, 4), "B": (12, 0.2, 6), "A": (15, 0.2, 8),
                     "S": (15, 0.2, 10)}
_ESCOLTA_PERGUNTA = ("O carregador aponta os dois caminhos {por}: o atalho pelo trecho estreito, território de {bando}, "
                     "ou a volta longa e segura, que cansa e atrasa a entrega. Qual rota a escolta pega?")
_ESCOLTA_CURTA = ("curta", "Rota curta, pelo atalho", "Pego a rota curta, pelo atalho do trecho estreito.",
                  ("rota curta", "atalho", "trecho estreito", "caminho curto"),
                  "Pegou a rota curta pelo trecho estreito {de}.",
                  "pegou a rota curta, chegou cedo e o destinatário pagou a pressa em Runas, mas a emboscada de "
                  "{bando} esperava inteira no atalho.",
                  "No trecho estreito {de}, a emboscada de {bando} sai do alto das pedras: quem chega cedo vê o "
                  "bando antes de ser visto.")
_ESCOLTA_LONGA = ("longa", "Rota longa, pela volta", "Pego a rota longa, dando a volta segura.",
                  ("rota longa", "volta longa", "volta segura", "caminho longo", "dando a volta"),
                  "Pegou a rota longa e segura {por} e sentiu o desgaste da volta.",
                  "pegou a volta longa, a emboscada de {bando} se cansou de esperar e chegou pela metade, mas a "
                  "caminhada custou fôlego e a gorjeta da pressa.")


def _escolhas_da_escolta() -> dict[str, dict]:
    from app.rotina import LUGARES, PREFIXO

    saida = {}
    for lugar in LUGARES:
        campos = {**{k: v for k, v in lugar.items() if isinstance(v, str)}, "bando": lugar["inimigos"]["escolta"]}
        cid, crot, ctex, cpal, cdia, ceco, cpista = _ESCOLTA_CURTA
        lid, lrot, ltex, lpal, ldia, leco = _ESCOLTA_LONGA
        for rank, (runas, chefe, vida) in _ESCOLTA_POR_RANK.items():
            saida[f"{PREFIXO}escolta-{lugar['id']}-{rank.lower()}"] = {
                # Quem avança na rota sem dizer qual (teste vencido mirando o marco) segue a volta segura.
                "marco": "rotaEscolhida", "padrao": lid, "encontro": ("Carregador da Guilda",),
                "pergunta": _ESCOLTA_PERGUNTA.format(**campos), "opcoes": (
                    _op(cid, crot, ctex, cpal, cdia.format(**campos), ceco.format(**campos),
                        pista=cpista.format(**campos), runas=runas),
                    _op(lid, lrot, ltex, lpal, ldia.format(**campos), leco.format(**campos), chefe=chefe, vida=vida, reduzirVidaMax=True),
                )}
    return saida


ESCOLHAS.update(_escolhas_da_escolta())
