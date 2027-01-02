"""Contratos de rotina da Guilda do Arremate (plano de progressão, fase 3).

Contratos curtos montados pelo servidor a partir de modelos (praga, escolta, achado perdido, recado), em cinco
lugares do Multiverso e nos seis ranks. Servem para o herói sempre ter o que fazer quando acaba o conteúdo
escrito da faixa dele.

- O quadro oferece 3 por dia a cada herói, sorteados com semente fixa (herói + dia): o servidor sempre sabe o
  que foi oferecido, e só o que está no quadro de hoje pode ser aceito.
- Pagam metade do XP e das Runas do rank (app.progressao, tipo "rotina"), sem o freio de repetição, e só os
  3 primeiros concluídos no dia pagam alguma coisa.
- Não contam como feito da Guilda: só contratos escritos e sagas sobem rank.

Os números do inimigo final saem das faixas do validador de histórias para o nível do rank.
"""

from __future__ import annotations

import hashlib

from app import cacada
from app.guilda import RANKS, estado as estado_guilda, rank_por_nivel, sob_portao
from app.missions import MissionScript
from app.validar_historias import faixa_de_ca, faixa_de_vida

PREFIXO = "rotina-"
POR_DIA = 3
LIMITE_PAGO_DIA = 3
CAMPO_DIA = "rotinaDia"
# Cartão 452: o corte pelo limite aparece na conclusão (solo e mesa), na voz do jogo. O Chamado do Poço ainda paga.
AVISO_SEM_PAGAMENTO = (f"A Guilda paga só {LIMITE_PAGO_DIA} contratos de rotina por dia a cada herói, e os seus de hoje "
                       "já foram pagos. Este foi cumprido, mas não rendeu XP nem Runas do contrato. Amanhã o balcão "
                       "volta a pagar.")

# Nível de cada rank para montar o contrato (meio da faixa do rank).
NIVEL_DO_RANK = {"E": 1, "D": 3, "C": 6, "B": 9, "A": 13, "S": 18}

# Recado (mandato do Erick, 20/12: toda missão tem mecânica): furtividade. O perseguidor é um ator vigilante do motor
# de NPCs (app/engine/npcs.py) e cada lugar declara o ambiente (luz, cobertura, ruído, terreno: as chaves de
# npcs.ambiente). O motor compara a percepção passiva dele com a furtividade do herói enquanto ele procura o
# destinatário e atravessa o trecho. O nome do perseguidor (LUGARES[*]["inimigos"]["recado"]) é a identidade secreta.
# percepcao: modificador do rank E (o _extras soma o degrau do rank). Os caçadores (perfil assassino) emboscam; os que
# fogem (contrabandista) usam rotaFuga, destinoFuga e rastroFuga. Ver docs/fases/fase-rotina-recado.md.
_PERSEGUIDORES_DO_RECADO = {
    "vespera": {
        "trecho": "a feira da estrada velha", "doTrecho": "da feira da estrada velha", "trechoChave": "feira",
        "refugio": "o moinho do córrego", "noRefugio": "no moinho do córrego", "refugioChave": "moinho",
        "umPerseguidor": "um homem de capuz cinza com uma mula carregada",
        "perseguidorPublico": "Homem de capuz cinza", "perseguidorRef": "homem de capuz cinza",
        "perfil": "contrabandista", "termo": "cobrador", "percepcao": 3, "distancia": "perto",
        "luz": "claro", "cobertura": "parcial", "ruido": "normal", "terreno": "normal",
        "comoVigia": "Na estrada aberta ele enxerga longe, mas as barracas, as carroças e as sebes da feira dão onde se "
                     "esconder.",
        "confronto": "Despercebido, o herói chega ao confronto em vantagem (ataque surpresa); ameaçado, ele foge pelo "
                     "milharal e deixa rastro até o celeiro velho, onde não tem mais para onde correr.",
        "descricao": "segue o recado de longe pela estrada, finge ser só mais um tropeiro, esconde a carga da mula quando "
                     "desconfia e foge pelo milharal quando ameaçado",
        "identidade": "é o Cobrador de Capuz Cinza, que cobra as dívidas de um agiota da estrada velha",
        "segredo": "o recado da Guilda quita a dívida do destinatário com o agiota e põe a casa dele sob a proteção da "
                   "Guilda; o cobrador quer o recado para queimá-lo antes que chegue",
        "pistaObservar": "O homem de capuz cinza para na barraca ao lado toda vez que você para, e nunca compra nada.",
        "pistaArredores": "Na poeira da estrada, os cascos da mula dele aparecem sempre por cima das suas pegadas, desde "
                          "a porta da Guilda.",
        "pistaSeguir": "Seguindo-o sem ser visto, você o vê mostrar um papel de dívida a um feirante, perguntar pelo "
                       "morador que se mudou e tomar o caminho do moinho do córrego.",
        "rotaFuga": "pelo milharal à beira da estrada", "fugaDestino": "celeiro",
        "rastroFuga": "Cascos de mula e pegadas fundas cortam o milharal até o celeiro velho de porta caída.",
    },
    "metronomo": {
        "trecho": "a passarela dos ponteiros", "doTrecho": "da passarela dos ponteiros", "trechoChave": "passarela",
        "refugio": "a torre do carrilhão", "noRefugio": "na torre do carrilhão", "refugioChave": "carrilhão",
        "umPerseguidor": "um vulto de avental de couro",
        "perseguidorPublico": "Vulto de avental de couro", "perseguidorRef": "vulto de avental de couro",
        "perfil": "assassino", "termo": "renegado", "percepcao": 6, "distancia": "perto",
        "luz": "penumbra", "cobertura": "densa", "ruido": "alto", "terreno": "dificil",
        "comoVigia": "Entre as engrenagens a luz é pouca e o barulho cobre os passos, mas ele conhece cada eixo e, quando "
                     "desconfia, escuta através do tique-taque.",
        "confronto": "Despercebido, o herói chega ao confronto em vantagem (ataque surpresa); percebido demais, é ele quem "
                     "embosca entre os eixos e ataca primeiro.",
        "descricao": "caça em silêncio pelos eixos, escuta através do tique-taque, muda de posição quando desconfia e "
                     "embosca quem o percebeu tarde",
        "identidade": "é o Relojoeiro Renegado, expulso da oficina do Metrônomo, que sabotou a engrenagem-mestra",
        "segredo": "o recado chama o destinatário para consertar a engrenagem-mestra, e o conserto mostraria a "
                   "sabotagem; o renegado quer o recado para saber quem a Guilda chamou e calá-lo antes",
        "pistaObservar": "O vulto de avental de couro aparece sempre dois eixos atrás de você e para quando você para, "
                         "fora do compasso das engrenagens.",
        "pistaArredores": "Na graxa da passarela, pegadas de bota fina e riscos de uma chave de corda no corrimão "
                          "acompanham o seu caminho.",
        "pistaSeguir": "Seguindo-o sem ser visto entre os eixos, você o vê conferir uma lista de nomes da oficina e "
                       "subir para a torre do carrilhão.",
        "rotaFuga": "pelos eixos do relógio", "fugaDestino": "eixos",
        "rastroFuga": "Pingos de graxa fresca sobem pelos eixos do relógio.",
    },
    "aquarela": {
        "trecho": "o largo dos cavaletes", "doTrecho": "do largo dos cavaletes", "trechoChave": "cavalete",
        "refugio": "a casa azul do alto da ladeira", "noRefugio": "na casa azul do alto da ladeira",
        "refugioChave": "casa azul",
        "umPerseguidor": "uma figura de chapéu de palha que pinta do alto da ladeira",
        "perseguidorPublico": "Figura de chapéu de palha", "perseguidorRef": "figura de chapéu de palha",
        "perfil": "assassino", "termo": "sem rosto", "percepcao": 4, "distancia": "longe",
        "luz": "claro", "cobertura": "nenhuma", "ruido": "normal", "terreno": "normal",
        "comoVigia": "As ladeiras são abertas e o sol bate em tudo, sem onde se esconder; a vantagem do herói é a "
                     "distância, porque a figura vigia de longe, por cima do cavalete.",
        "confronto": "Despercebido, o herói chega ao confronto em vantagem (ataque surpresa); percebida demais, a figura "
                     "desce a ladeira por onde ninguém olha e ataca primeiro.",
        "descricao": "vigia as ladeiras de longe por cima do cavalete, pinta quem passa, muda de lugar quando desconfia e "
                     "desce por onde ninguém olha para emboscar",
        "identidade": "é o Pintor sem Rosto, que pinta retratos de quem espiona e os vende a quem paga",
        "segredo": "já pintou o retrato do destinatário; na Aquarela, quem tem o retrato e o nome verdadeiro de alguém "
                   "manda nele, e o nome está no recado lacrado",
        "pistaObservar": "Lá no alto, a figura de chapéu de palha vira o cavalete na sua direção toda vez que você muda "
                         "de rua.",
        "pistaArredores": "Respingos de tinta fresca no calçamento marcam o mesmo caminho que você fez desde a Guilda, "
                          "um pouco atrás dos seus passos.",
        "pistaSeguir": "Seguindo a figura de longe, por trás dos varais, você a vê comparar um retrato meio pintado com "
                       "os moradores e subir para a casa azul do alto da ladeira.",
        "rotaFuga": "pelos telhados da ladeira", "fugaDestino": "telhados",
        "rastroFuga": "Pinceladas frescas nas telhas sobem pelos telhados da ladeira.",
    },
    "cinzario": {
        "trecho": "o arquivo desabado", "doTrecho": "do arquivo desabado", "trechoChave": "arquivo",
        "refugio": "a capela de cinza", "noRefugio": "na capela de cinza", "refugioChave": "capela",
        "umPerseguidor": "um vulto de luvas queimadas carregando caixotes de papel",
        "perseguidorPublico": "Vulto de luvas queimadas", "perseguidorRef": "vulto de luvas queimadas",
        "perfil": "contrabandista", "termo": "arquivista", "percepcao": 5, "distancia": "perto",
        "luz": "penumbra", "cobertura": "densa", "ruido": "normal", "terreno": "dificil",
        "comoVigia": "A fumaça que ainda sobe das ruínas deixa tudo em meia-luz e os escombros dão onde se esconder, "
                     "mas ele conhece cada estante caída.",
        "confronto": "Despercebido, o herói chega ao confronto em vantagem (ataque surpresa); ameaçado, ele foge pelas "
                     "estantes caídas e deixa rastro até a cripta, onde não tem mais para onde correr.",
        "descricao": "segue o recado pelas ruínas carregando os papéis que salvou do fogo, cobre os caixotes quando "
                     "desconfia e foge pelas estantes caídas quando ameaçado",
        "identidade": "é o Arquivista Chamuscado, que salvou papéis do incêndio e acha que todo documento de Cinzário é "
                      "dele",
        "segredo": "o recado é a cópia da escritura que prova que o destinatário herdou o arquivo; o vulto quer queimá-lo "
                   "para continuar dono dos papéis",
        "pistaObservar": "O vulto de luvas queimadas mexe nos caixotes sempre a poucos passos de você e nunca olha para o "
                         "que está fazendo.",
        "pistaArredores": "Na cinza do chão, marcas de caixotes arrastados acompanham o seu caminho desde a entrada das "
                          "ruínas.",
        "pistaSeguir": "Seguindo-o pelos escombros sem ser visto, você o vê folhear um registro de moradores, rasgar uma "
                       "página e seguir para a capela de cinza.",
        "rotaFuga": "pelas estantes caídas do arquivo", "fugaDestino": "cripta",
        "rastroFuga": "Folhas chamuscadas caídas marcam o caminho pelas estantes até a escada da cripta.",
    },
    "avesso": {
        "trecho": "a escada torta", "doTrecho": "da escada torta", "trechoChave": "escada",
        "refugio": "o poço invertido", "noRefugio": "no poço invertido", "refugioChave": "poço",
        "umPerseguidor": "uma silhueta comprida demais que anda pelas paredes",
        "perseguidorPublico": "Silhueta comprida demais", "perseguidorRef": "silhueta comprida",
        "perfil": "assassino", "termo": "Sombra que Sobe", "percepcao": 7, "distancia": "perto",
        "luz": "escuro", "cobertura": "parcial", "ruido": "normal", "terreno": "normal",
        "comoVigia": "Nas galerias a escuridão é quase total e cobre o herói, mas o escuro é a casa de quem segue, e o "
                     "eco leva longe qualquer passo.",
        "confronto": "Despercebido, o herói chega ao confronto em vantagem (ataque surpresa); percebida demais, a "
                     "silhueta sobe pelas paredes e cai de cima, atacando primeiro.",
        "descricao": "anda pelas paredes e pelo teto das galerias, segue o eco dos passos, muda de lugar quando desconfia "
                     "e cai de cima sobre quem a percebeu tarde",
        "identidade": "é a Sombra que Sobe, o que restou de um mensageiro que caiu no Avesso e nunca entregou o próprio "
                      "recado",
        "segredo": "quer o recado para entregá-lo no lugar do herói e, assim, se soltar do Avesso; o destinatário é o "
                   "mesmo a quem ela deixou de entregar o recado dela",
        "pistaObservar": "Uma silhueta comprida demais se estica pela parede atrás de você; ela não acompanha a luz, "
                         "acompanha os seus passos.",
        "pistaArredores": "No pó da parede, marcas de mãos sobem até o teto e seguem o seu caminho por cima, desde a "
                          "entrada da galeria.",
        "pistaSeguir": "Indo atrás do eco, rente à parede e sem fazer barulho, você vê a silhueta parar diante de uma "
                       "porta sem número e descer para o poço invertido.",
        "rotaFuga": "parede acima, pelo teto da galeria", "fugaDestino": "teto",
        "rastroFuga": "Marcas de mãos sobem a parede e somem no teto da galeria.",
    },
}

# Praga (mandato do Erick, 20/12: toda missão tem mecânica): rastros de caça (app/caca.py). Cada lugar tem os
# sinais da praga no caminho até a origem e o que o ninho aberto mostra depois do maior da praga; o molde (MODELO
# "praga", extras) monta o campo caca com eles. Os textos não nomeiam a espécie: quem a nomeia é o bestiário, quando o motor a registra.
_RASTROS_DA_PRAGA = {
    "vespera": {
        "sinaisDaPraga": "pegadas miúdas em fila e fios de cera de lanterna pelo chão",
        "tipoSinais": "pegadas",
        "pistaSinais": "Na poeira do celeiro, pegadinhas miúdas em fila e um fio de cera derretida: {aPraga} passaram "
                       "arrastando pavio aceso, todos na mesma direção.",
        "tipoNinho": "marca",
        "pistaNinho": "No fundo do ninho, entre tocos de vela roídos, a ninhada dorme enrolada em pavios; cada filhote "
                       "tem na ponta da cauda a mesma chama miúda que deixava cera pelo caminho.",
    },
    "metronomo": {
        "sinaisDaPraga": "correias roídas e um pó de latão que brilha no chão",
        "tipoSinais": "marca",
        "pistaSinais": "As correias das engrenagens estão roídas em renda fina e um pó de latão brilha no chão: "
                       "{aPraga} comeram o couro e deixaram o metal.",
        "tipoNinho": "marca",
        "pistaNinho": "Dentro do ninho, os casulos estão presos às engrenagens com fios de latão mastigado; dos que se "
                       "abriram saíram {praga} ainda moles, de asas cor de cobre.",
    },
    "aquarela": {
        "sinaisDaPraga": "pegadas de tinta fresca e hortas que perderam a cor",
        "tipoSinais": "pegadas",
        "pistaSinais": "Pegadas de tinta fresca, em pares compridos, cruzam a ladeira, e as hortas em volta perderam a "
                       "cor onde {aPraga} morderam.",
        "tipoNinho": "pegadas",
        "pistaNinho": "A toca está forrada de tinta seca em camadas, uma cor por noite, e os filhotes deixaram "
                       "pegadinhas de todas elas no barro da entrada.",
    },
    "cinzario": {
        "sinaisDaPraga": "vigas furadas de borda chamuscada e cascas pretas ainda mornas",
        "tipoSinais": "marca",
        "pistaSinais": "Nas vigas que sobraram há buracos redondos de borda chamuscada e uma casca preta ainda morna: "
                       "{aPraga} furaram a madeira queimada por dentro.",
        "tipoNinho": "marca",
        "pistaNinho": "O ninho é uma câmara de cinza quente cheia de ovos que brilham como brasa; as cascas abertas são "
                       "iguais às que {aPraga} largavam pelas vigas.",
    },
    "avesso": {
        "sinaisDaPraga": "teias costuradas do avesso e casulos vazios nas paredes",
        "tipoSinais": "marca",
        "pistaSinais": "Fios de teia costurados de dentro para fora prendem as pedras da galeria; os casulos vazios "
                       "mostram por onde {aPraga} passaram.",
        "tipoNinho": "som",
        "pistaNinho": "Com a guardiã fora do caminho, a teia do ninho ainda vibra: os casulos pendurados batem uns nos "
                       "outros num tique miúdo, e dá para ouvir {aPraga} novas se mexendo lá dentro.",
    },
}

# Achado (mandato do Erick, 20/12: toda missão tem mecânica): o guardião do relicário é um ator do motor de NPCs
# (app/engine/npcs.py), com identidade, segredo e 4 pistas. Estes são os textos dele em cada lugar; o molde
# (MODELO "achado", extras) monta o ator com eles. O nome do guardião (LUGARES[*]["inimigos"]["achado"]) é a
# identidade secreta: até o motor revelar, ele aparece pela aparência.
_GUARDIOES_DO_ACHADO = {
    "vespera": {
        "sitio": "a pedreira abandonada", "doSitio": "da pedreira abandonada", "sitioChave": "pedreira",
        "umGuardiao": "uma estátua rachada que se move", "guardiaoPublico": "Estátua rachada da pedreira",
        "guardiaoRef": "estátua rachada", "perfil": "guarda", "termo": "sentinela", "luz": "claro", "cobertura": "parcial",
        "identidade": "é a Sentinela de Pedra Rachada, posta pelos canteiros antigos para vigiar a pedreira, e guarda o "
                      "relicário desde que o explorador entrou sem permissão",
        "segredo": "o relicário não ficou na trilha: rolou para a fenda sob o bloco marcado com um martelo; a Sentinela o "
                   "guarda porque o explorador quebrou o selo dos canteiros ao entrar, e cede a quem recolocar a cunha de "
                   "ferro no selo",
        "pistaObservar": "A estátua rachada não tira os olhos de um bloco marcado com um martelo, no fundo da pedreira.",
        "pistaInvestigar": "Na entrada, o selo de pedra dos antigos canteiros está partido; a cunha de ferro que o travava "
                           "foi largada ao lado, com a marca de bota do explorador.",
        "pistaConversar": "Quando você fala do explorador, a estátua range uma única frase gasta: \"selo quebrado, "
                          "passagem fechada\".",
        "pistaSeguir": "Seguindo-a de longe na ronda, você a vê parar sobre a fenda sob o bloco marcado e varrer o pó "
                       "para esconder um brilho de metal.",
        "rotaFuga": "por trás dos blocos empilhados", "fugaDestino": "blocos",
        "rastroFuga": "Lascas de pedra recém-caídas marcam o caminho por trás dos blocos empilhados da pedreira.",
    },
    "metronomo": {
        "sitio": "a sala do pêndulo parado", "doSitio": "da sala do pêndulo parado", "sitioChave": "pendulo",
        "umGuardiao": "um boneco de latão que anda aos trancos", "guardiaoPublico": "Boneco de latão da sala do pêndulo",
        "guardiaoRef": "boneco de latão", "perfil": "contrabandista", "termo": "autômato", "luz": "penumbra",
        "cobertura": "parcial",
        "identidade": "é o Autômato de Corda Partida, o zelador das engrenagens, que perdeu a corda e guardou o relicário "
                      "como se fosse uma peça sua",
        "segredo": "o relicário está encaixado no peito do autômato, no lugar da mola que partiu, e é ele que o faz andar; "
                   "o autômato o esconde por medo de parar de vez, e cede a quem lhe der corda nova pela chave do pêndulo",
        "pistaObservar": "O boneco de latão anda aos trancos e, a cada passo, uma luz fraca pisca por uma fresta no peito "
                         "dele.",
        "pistaInvestigar": "Entre as peças largadas perto do pêndulo há uma mola partida ao meio e um elo da corrente do "
                           "relicário, preso numa engrenagem.",
        "pistaConversar": "Perguntado sobre o explorador, o boneco acelera o tique-taque, repete \"peça nova, peça "
                          "minha\" e cobre o peito com as mãos.",
        "pistaSeguir": "Seguindo-o pelos eixos, você o vê abrir uma portinhola no peito e conferir, com cuidado de dono, o "
                       "relicário encaixado no lugar da mola.",
        "rotaFuga": "pelos eixos das engrenagens", "fugaDestino": "eixos",
        "rastroFuga": "Pingos de óleo fresco seguem pelos eixos das engrenagens, para cima.",
    },
    "aquarela": {
        "sitio": "o mirante das tintas", "doSitio": "do mirante das tintas", "sitioChave": "mirante",
        "umGuardiao": "uma figura de tinta empoleirada na balaustrada", "guardiaoPublico": "Figura de tinta do mirante",
        "guardiaoRef": "figura de tinta", "perfil": "comerciante", "termo": "gárgula", "luz": "claro",
        "cobertura": "parcial",
        "identidade": "é a Gárgula de Guache, que se pinta e repinta no mirante e cobra pedágio de quem passa",
        "segredo": "o relicário caiu na lata de tinta fresca aos pés da gárgula e ela o pintou por cima, como se fosse "
                   "parte da balaustrada; ela o guarda como a peça mais rara da coleção, e cede em troca de uma cor que "
                   "ainda não tem",
        "pistaObservar": "A figura de tinta retoca sempre o mesmo ponto da balaustrada, onde a camada de cor está mais "
                         "grossa e tem a forma de uma caixinha.",
        "pistaInvestigar": "Na lata de tinta aos pés da balaustrada, o pincel sai com um fio de corrente dourada preso nas "
                           "cerdas.",
        "pistaConversar": "Ela pechincha antes de você pedir qualquer coisa: diz que tudo no mirante tem preço e pergunta, "
                          "com fome nos olhos, que cores você traz.",
        "pistaSeguir": "Seguindo-a de longe ao entardecer, você a vê raspar a tinta da balaustrada com a unha, olhar o "
                       "brilho de metal por baixo e pintar tudo de novo.",
        "rotaFuga": "pelos telhados da ladeira", "fugaDestino": "telhados",
        "rastroFuga": "Respingos de tinta fresca sobem pelos telhados da ladeira.",
    },
    "cinzario": {
        "sitio": "o portão queimado", "doSitio": "do portão queimado", "sitioChave": "portao",
        "umGuardiao": "um vulto de carvão que faz a ronda", "guardiaoPublico": "Vulto de carvão do portão",
        "guardiaoRef": "vulto de carvão", "perfil": "guarda", "termo": "Vigia de Carvão", "luz": "penumbra",
        "cobertura": "parcial",
        "identidade": "é o Vigia de Carvão, o último guarda do rescaldo, que ainda cumpre a ronda do portão depois do "
                      "incêndio",
        "segredo": "o relicário não caiu no portão: o vigia o tomou do explorador e o guarda sob as tábuas da guarita; "
                   "ele acha que o explorador era um saqueador, e cede a quem provar que ele tinha licença da Guilda",
        "pistaObservar": "O vulto de carvão volta para a guarita depois de cada ronda e fica de costas para a porta, como "
                         "quem guarda alguma coisa lá dentro.",
        "pistaInvestigar": "Na cinza da entrada há marcas de luta até a guarita e o selo de licença da Guilda, partido, "
                           "de um explorador.",
        "pistaConversar": "Perguntado sobre o explorador, o vulto rosna \"saqueador\" e diz que ninguém leva nada do "
                          "rescaldo sem licença.",
        "pistaSeguir": "Seguindo-o na troca de ronda, você o vê esconder um relicário embrulhado em pano chamuscado sob "
                       "as tábuas da guarita.",
        "rotaFuga": "pelos escombros atrás da guarita", "fugaDestino": "escombros",
        "rastroFuga": "Pegadas de cinza seguem pelos escombros atrás da guarita.",
    },
    "avesso": {
        "sitio": "a câmara dos ecos", "doSitio": "da câmara dos ecos", "sitioChave": "camara",
        "umGuardiao": "uma voz sem dono que repete quem fala", "guardiaoPublico": "Voz sem dono da câmara",
        "guardiaoRef": "voz sem dono", "perfil": "assassino", "termo": "Eco da Galeria Funda", "luz": "escuro",
        "cobertura": "parcial",
        "identidade": "é o Eco da Galeria Funda, o que sobrou da voz de quem se perdeu no Avesso, e imita os vivos para "
                      "atraí-los",
        "segredo": "o relicário está aberto no fundo da câmara, onde o explorador o largou ao fugir; a música dele prende "
                   "o eco ali, que por isso o guarda, e o eco cede se a música calar",
        "pistaObservar": "A voz sem dono repete as suas palavras com um atraso pequeno e, entre uma frase e outra, se ouve "
                         "baixinho uma caixinha de música no fundo da câmara.",
        "pistaInvestigar": "Nas paredes da câmara, riscos de unha repetem a mesma frase: \"não responda a ela\"; logo "
                           "abaixo, a alça partida de um relicário.",
        "pistaConversar": "Quando você responde, a voz muda e passa a falar como o explorador, pedindo que você venha "
                          "buscá-lo lá no fundo.",
        "pistaSeguir": "Indo atrás do som, rente à parede, você acha o relicário aberto no fundo da câmara, tocando a "
                       "música que a voz canta junto.",
        "rotaFuga": "para dentro das paredes da câmara", "fugaDestino": "paredes",
        "rastroFuga": "A voz se afasta para dentro das paredes; o som some atrás das pedras.",
    },
}

# Lugares e quem aparece em cada um. Os textos usam as formas com artigo para concordar em gênero.
# porModelo: textos que só um molde usa (por id do molde); entram nos campos só do molde dono.
LUGARES = (
    {"id": "vespera", "lugar": "Arredores de Véspera", "em": "nos arredores de Véspera", "por": "pelos arredores de Véspera",
     "de": "dos arredores de Véspera", "praga": "ratos-de-lanterna", "aPraga": "os ratos-de-lanterna",
     "inimigos": {"praga": "Rato-Rei de Lanterna", "escolta": "Salteadores da Estrada Velha",
                  "achado": "Sentinela de Pedra Rachada", "recado": "Cobrador de Capuz Cinza"},
     "porModelo": {"praga": _RASTROS_DA_PRAGA["vespera"], "achado": _GUARDIOES_DO_ACHADO["vespera"], "recado": _PERSEGUIDORES_DO_RECADO["vespera"]}},
    {"id": "metronomo", "lugar": "Engrenagens do Metrônomo", "em": "nas engrenagens do Metrônomo",
     "por": "pelas engrenagens do Metrônomo", "de": "das engrenagens do Metrônomo", "praga": "traças-de-engrenagem",
     "aPraga": "as traças-de-engrenagem",
     "inimigos": {"praga": "Traça-Mãe de Engrenagem", "escolta": "Bando dos Ponteiros Soltos",
                  "achado": "Autômato de Corda Partida", "recado": "Relojoeiro Renegado"},
     "porModelo": {"praga": _RASTROS_DA_PRAGA["metronomo"], "achado": _GUARDIOES_DO_ACHADO["metronomo"], "recado": _PERSEGUIDORES_DO_RECADO["metronomo"]}},
    {"id": "aquarela", "lugar": "Ladeiras da Aquarela", "em": "nas ladeiras da Aquarela", "por": "pelas ladeiras da Aquarela",
     "de": "das ladeiras da Aquarela", "praga": "coelhos-de-tinta", "aPraga": "os coelhos-de-tinta",
     "inimigos": {"praga": "Lebre Borrada", "escolta": "Borradores da Ladeira",
                  "achado": "Gárgula de Guache", "recado": "Pintor sem Rosto"},
     "porModelo": {"praga": _RASTROS_DA_PRAGA["aquarela"], "achado": _GUARDIOES_DO_ACHADO["aquarela"], "recado": _PERSEGUIDORES_DO_RECADO["aquarela"]}},
    {"id": "cinzario", "lugar": "Ruínas de Cinzário", "em": "nas ruínas de Cinzário", "por": "pelas ruínas de Cinzário",
     "de": "das ruínas de Cinzário", "praga": "besouros-de-brasa", "aPraga": "os besouros-de-brasa",
     "inimigos": {"praga": "Besouro-Fornalha", "escolta": "Saqueadores do Rescaldo",
                  "achado": "Vigia de Carvão", "recado": "Arquivista Chamuscado"},
     "porModelo": {"praga": _RASTROS_DA_PRAGA["cinzario"], "achado": _GUARDIOES_DO_ACHADO["cinzario"], "recado": _PERSEGUIDORES_DO_RECADO["cinzario"]}},
    {"id": "avesso", "lugar": "Galerias do Avesso", "em": "nas galerias do Avesso", "por": "pelas galerias do Avesso",
     "de": "das galerias do Avesso", "praga": "aranhas-de-avesso", "aPraga": "as aranhas-de-avesso",
     "inimigos": {"praga": "Tecelã do Avesso", "escolta": "Bando da Corda Torta",
                  "achado": "Eco da Galeria Funda", "recado": "Sombra que Sobe"},
     "porModelo": {"praga": _RASTROS_DA_PRAGA["avesso"], "achado": _GUARDIOES_DO_ACHADO["avesso"], "recado": _PERSEGUIDORES_DO_RECADO["avesso"]}},
)


def _modelos():
    """Cada modelo: (id, título, objetivo, cenas, marcos, pendentes do mapa[, extras]). Os textos evitam concordar
    com o nome do inimigo (que pode ser masculino, feminino ou um bando).

    extras (opcional): campos do MissionScript além dos textos (atores, ambiente, pontos, caca...), com os mesmos
    {campos} dos textos, mais os de LUGARES[*]["porModelo"][id] e {inimigoId}. Ver _extras."""
    return (
        # Praga: caça com rastros (app/caca.py). A espécie é o inimigo final da instância (a espécie comum do
        # bestiário); perceber os sinais (marco origemAchada) a registra como avistada no bestiário e no Diário antes
        # do confronto do ninho. O ninho aberto (marco pragaVencida) é a segunda chance de quem não leu os sinais.
        # O mapa da rotina não dá nome próprio aos pontos, então a pista vale quando o marco dela está cumprido.
        # O motor registra uma vez por espécie e confere as pistas em ordem: a do ninho vem primeiro para o texto
        # dela valer lá (antes de a praga ser superada ela não está no lugar). A espécie é a comum do lugar (a mesma ficha
        # do inimigo de todos os ranks): é o id que o bestiário grava como avistada e devolve como "conhecida".
        ("praga", "Praga de {praga}",
         "Seguir os rastros que {aPraga} deixam {em} até o ninho, enfrentar o maior da praga e resolver o que será do "
         "ninho.",
         ("Um morador {de} mostra o estrago: {aPraga} roeram o que havia de mais útil e voltam toda noite.",
          "O caminho até a origem é o rastro: {sinaisDaPraga}. Um caçador atento pode "
          "reconhecer a espécie pelos sinais e consultar o bestiário antes de chegar ao ninho.",
          "No ninho, onde o rastro termina, a ninhada tem guarda: {inimigo}. Dá para enfrentar, afugentar ou atrair "
          "para longe com astúcia.",
          "Superado o maior da praga, resta o ninho, que mostra a ninhada a quem ainda não tinha lido os sinais: "
          "queimar, selar a entrada ou levar os ovos para a Guilda estudar."),
         (("origemAchada", "Origem da praga encontrada", "narrativo"),
          ("pragaVencida", "Maior da praga superado", "inimigo"),
          ("destinoDoNinho", "Destino do ninho decidido", "final")),
         ("Seguir os rastros", "Enfrentar o maior da praga", "Resolver o que será do ninho"),
         {"caca": (
             {"especie": "rotina_praga_{id}", "efeito": "avistada",
              "pista": {"tipo": "{tipoNinho}", "onde": "pragaVencida", "condicao": "apos_marco:origemAchada",
                        "texto": "{pistaNinho}"}},
             {"especie": "rotina_praga_{id}", "efeito": "avistada",
              "pista": {"tipo": "{tipoSinais}", "onde": "origemAchada", "condicao": "qualquer",
                        "texto": "{pistaSinais}"}},
         )}),
        ("escolta", "Escolta {por}",
         "Levar um carregador da Guilda e sua carga {por}, passar pela emboscada e escolher a quem vai a carga.",
         ("Na saída, o carregador da Guilda pede pressa: a carga vale mais do que ele pode dizer.",
          "Há dois caminhos {por}: o atalho pelo trecho estreito, rápido e exposto, e a volta longa, segura e "
          "cansativa; ler o terreno ou ouvir os moradores mostra o preço de cada um.",
          "No trecho mais estreito vem a emboscada: {inimigo}. Dá para lutar, enganar, subornar ou dar a volta.",
          "Na chegada, o carregador hesita: entregar a carga ao destinatário, devolvê-la à Guilda ou abri-la."),
         (("rotaEscolhida", "Rota escolhida", "narrativo"),
          ("emboscadaVencida", "Emboscada superada", "inimigo"),
          ("destinoDaCarga", "Destino da carga decidido", "final")),
         ("Escolher a rota", "Passar pela emboscada", "Escolher a quem vai a carga")),
        # Achado: investigação (sistema de atores e pistas, como o livro-do-sal). O guardião é ator do motor; juntar
        # as pistas identifica quem ele é e o que sabe do relicário (marco pistaSeguida) antes do confronto.
        ("achado", "O relicário perdido {em}",
         "Encontrar o relicário que um explorador perdeu {em}, descobrir quem o guarda e o que o faz ceder, passar "
         "pelo guardião e escolher com quem fica o relicário.",
         ("Na Guilda, a irmã do explorador conta o que o relicário guarda e que ele foi visto pela última vez a "
          "caminho {doSitio}.",
          "Marcas, objetos largados e um morador desconfiado levam até {sitio}, onde o rastro do explorador some.",
          "Quem vigia {sitio} é {umGuardiao}, e ninguém passa. Quem é de verdade e o que sabe do relicário ficam a "
          "cargo do motor: observar, examinar o lugar, puxar conversa ou seguir de longe junta as pistas. Enfrentar "
          "de cara é o atalho caro: dá para lutar, convencer ou contornar sem saber o que faz o guardião ceder.",
          "Com o relicário na mão: devolver à família, entregar à Guilda ou ficar com ele."),
         (("pistaSeguida", "Pista do relicário seguida", "narrativo"),
          ("guardiaoVencido", "Guardião do relicário superado", "inimigo"),
          ("destinoDoRelicario", "Destino do relicário decidido", "final")),
         ("Seguir a pista", "Passar pelo guardião", "Escolher com quem fica o relicário"),
         {"ambiente": (("luz", "{luz}"), ("cobertura", "{cobertura}")),
          "atores": ({
              "id": "guardiao_relicario", "perfil": "{perfil}", "nomePublico": "{guardiaoPublico}",
              "referencia": "{guardiaoRef}", "identidade": "{identidade}", "segredo": "{segredo}",
              "termos": ["{termo}"], "locais": ["{sitioChave}"], "inimigoId": "{inimigoId}",
              "rotaFuga": "{rotaFuga}", "destinoFuga": ["{fugaDestino}"], "rastroFuga": "{rastroFuga}",
              # Pesos 1+2+1+2 = 6 para 3: qualquer par com investigar ou seguir identifica.
              "pistasParaIdentificar": 3, "marcoAoIdentificar": "pistaSeguida",
              # CD do rank E (a do livro-do-sal); _montar soma o degrau do rank (_degrau_de_cd).
              "pistas": [
                  {"id": "jeito", "metodo": "observar", "cd": 12, "peso": 1, "texto": "{pistaObservar}"},
                  {"id": "vestigio", "metodo": "investigar", "cd": 13, "peso": 2, "texto": "{pistaInvestigar}"},
                  {"id": "fala", "metodo": "conversar", "cd": 13, "peso": 1, "texto": "{pistaConversar}"},
                  {"id": "esconderijo", "metodo": "seguir", "cd": 13, "peso": 2, "texto": "{pistaSeguir}"},
              ],
          },)}),
        # Recado: furtividade (ambiente + percepção do perseguidor). O perseguidor é ator vigilante do motor; o
        # ambiente do lugar mexe na percepção passiva dele e na furtividade do herói. Destinatário e marcos iguais.
        ("recado", "Recado lacrado {em}",
         "Levar um recado lacrado da Guilda {por}, despistar quem vem na cola dele, achar o destinatário e escolher o que "
         "fazer com o recado.",
         ("Quitéria Alinhavo entrega o recado lacrado e um nome: quem deve recebê-lo {em}. E avisa baixo: tem gente de "
          "olho em quem sai da Guilda com lacre.",
          "O destinatário mudou de endereço; a última notícia dele vem {doTrecho}. Perguntar, observar e seguir rastros "
          "ali mostra que ele se escondeu {noRefugio}.",
          "Desde a Guilda, {umPerseguidor} vem na cola do recado. {comoVigia} Quem é e o quanto já percebeu ficam a "
          "cargo do motor, que mede a percepção de quem segue contra a furtividade do herói. Procurar o destinatário e "
          "atravessar {trecho} sem ser notado é o caminho: esgueirar-se, aproveitar o que o lugar dá para se "
          "esconder, distrair, ou seguir quem segue, que também caça o destinatário. Ser percebido sobe o estado de quem segue, de desconfiado a alerta e "
          "a hostil, e o encontro endurece. {confronto} Dá para lutar, despistar de vez ou convencer a desistir.",
          "Diante do destinatário, a escolha: entregar o recado lacrado, lê-lo antes ou devolvê-lo à Guilda."),
         (("destinatarioAchado", "Destinatário do recado encontrado", "narrativo"),
          ("perseguidorVencido", "Perseguidor do recado superado", "inimigo"),
          ("destinoDoRecado", "Destino do recado decidido", "final")),
         ("Achar o destinatário", "Escapar do perseguidor", "Escolher o que fazer com o recado"),
         {"ambiente": (("luz", "{luz}"), ("cobertura", "{cobertura}"), ("ruido", "{ruido}"), ("terreno", "{terreno}")),
          "atores": ({
              "id": "perseguidor_recado", "perfil": "{perfil}", "descricao": "{descricao}",
              # CD das pistas e percepção do rank E; _extras soma o degrau do rank (_degrau_de_cd).
              "percepcao": "{percepcao}", "distancia": "{distancia}",
              "nomePublico": "{perseguidorPublico}", "referencia": "{perseguidorRef}",
              "identidade": "{identidade}", "segredo": "{segredo}", "termos": ["{termo}"],
              "locais": ["{trechoChave}", "{refugioChave}"], "inimigoId": "{inimigoId}",
              "rotaFuga": "{rotaFuga}", "destinoFuga": ["{fugaDestino}"], "rastroFuga": "{rastroFuga}",
              # Pesos 1+1+2 = 4 para 3: seguir sem ser visto com mais uma pista identifica; olhar sozinho não.
              "pistasParaIdentificar": 3,
              "pistas": [
                  {"id": "sombra", "metodo": "observar", "cd": 12, "peso": 1, "texto": "{pistaObservar}"},
                  {"id": "rastro", "metodo": "arredores", "cd": 12, "peso": 1, "texto": "{pistaArredores}"},
                  {"id": "caminho", "metodo": "seguir", "cd": 13, "peso": 2, "texto": "{pistaSeguir}"},
              ],
          },)}),
    )


MODELOS = _modelos()


def _inimigo(nivel: int) -> tuple[int, int]:
    vmin, vmax = faixa_de_vida(nivel)
    cmin, cmax = faixa_de_ca(nivel)
    return (vmin + vmax) // 2, (cmin + cmax) // 2


def _degrau_de_cd(nivel: int) -> int:
    """Quanto a CD das pistas sobe no rank: o bônus de proficiência do nível menos o do nível 1 (E e D +0, C +1,
    B +2, A +3, S +4). O herói sobe no mesmo passo, então a chance contra a pista fica parecida em todo rank."""
    return (max(1, nivel) - 1) // 4


def _resolver(valor, campos: dict):
    """Extras do molde (atores, ambiente, pontos...) com os campos da instância: .format em toda string, cópia nova
    de cada dict, lista e tupla (nada é compartilhado entre instâncias); número e booleano passam direto."""
    if isinstance(valor, str):
        return valor.format(**campos)
    if isinstance(valor, dict):
        return {k: _resolver(v, campos) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return type(valor)(_resolver(v, campos) for v in valor)
    return valor


def _extras(modelo, campos: dict, nivel: int) -> dict:
    """O 7º item opcional do molde: campos extras do MissionScript. A CD escrita nas pistas dos atores é a do rank E;
    aqui ela sobe com o rank (_degrau_de_cd). Molde sem extras: {} (monta como sempre)."""
    if len(modelo) < 7 or not modelo[6]:
        return {}
    extras = _resolver(dict(modelo[6]), campos)
    for ator in extras.get("atores") or ():
        for pista in ator.get("pistas") or ():
            pista["cd"] = int(pista["cd"]) + _degrau_de_cd(nivel)
        # Percepção do ator (o modificador da percepção passiva, npcs._perfil): também a do rank E, sobe no mesmo
        # degrau. Só para quem a declara (o perseguidor do recado); os outros usam a do perfil.
        if "percepcao" in ator:
            ator["percepcao"] = int(ator["percepcao"]) + _degrau_de_cd(nivel)
    return extras


def _montar(modelo, lugar: dict, rank: str) -> MissionScript:
    mid, titulo, objetivo, cenas, marcos, _pendentes = modelo[:6]
    nome_inimigo = lugar["inimigos"][mid]
    campos = {**{k: v for k, v in lugar.items() if isinstance(v, str)}, "inimigo": nome_inimigo}
    nivel = NIVEL_DO_RANK[rank]
    vida, ca = _inimigo(nivel)
    inimigo_id = f"rotina_{mid}_{lugar['id']}_{rank.lower()}"
    # Textos só deste molde (LUGARES[*]["porModelo"]) e o id do inimigo final, para os extras ligarem o ator a ele.
    # Os textos do molde podem usar os campos do lugar ({praga}, {aPraga}...): passam por um .format antes.
    proprios = (lugar.get("porModelo") or {}).get(mid, {})
    campos.update({**{k: v.format(**campos) if isinstance(v, str) else v for k, v in proprios.items()},
                   "inimigoId": inimigo_id})
    return MissionScript(
        id=f"{PREFIXO}{mid}-{lugar['id']}-{rank.lower()}",
        kind="missao",
        title=f"Rotina {rank}: {titulo.format(**campos)}",
        place=lugar["lugar"],
        objective=objetivo.format(**campos),
        beats=tuple(c.format(**campos) for c in cenas),
        span="cerca de 6 a 10 turnos",
        recommended_level=nivel,
        final_enemy=(inimigo_id, nome_inimigo, vida, ca),
        markers=marcos,
        **_extras(modelo, campos, nivel),
    )


ROTINAS: dict[str, MissionScript] = {
    s.id: s for s in (_montar(m, l, r) for r in RANKS for m in MODELOS for l in LUGARES)
}

# SRD 5.2.1, Etapa 3: a Caçada, quinto modelo, com as criaturas do SRD (app/cacada.py). Um contrato por criatura,
# no rank e no lugar dela. Os 4 modelos de cima não mudam.
MODELO_CACADA = (
    "caca", "Caçada {em}",
    "Seguir os rastros de {inimigo} {em} até o covil, enfrentar a criatura e escolher o que fica do covil.",
    ("Na Guilda, um morador {de} conta o que viu: {inimigo} anda por perto e ninguém sai depois do escuro. "
     "A Guilda paga pelo rastro, não pelo boato.",
     "Rastrear é o contrato: os sinais frescos {em} dizem por onde a criatura passou e quando. Olho bom lê sozinho; "
     "quem não lê investiga, com um teste de rastreio, sobrevivência ou conhecimento, até achar a trilha.",
     "Achada a trilha, o rastro esquenta perto do covil e a criatura já não é surpresa: {inimigo}. Quem leu os "
     "sinais escolhe o terreno: enfrentar, atrair para uma armadilha ou espantar com astúcia.",
     "Superada a criatura, resta o covil: queimar, selar a entrada ou deixar como está e avisar a Guilda."),
    (("rastroAchado", "Rastro da criatura encontrado", "narrativo"),
     ("criaturaVencida", "Criatura da caçada superada", "inimigo"),
     ("destinoDoCovil", "Destino do covil decidido", "final")),
    ("Seguir o rastro", "Enfrentar a criatura", "Escolher o que fica do covil"),
)

# A mecânica da caçada (app/caca.py): a própria criatura do contrato em duas pistas no marco do rastro. Os textos
# não nomeiam a criatura: a pista é o sinal. (frescor dos sinais, sinais perto do covil) por tipo de criatura.
SINAIS_POR_TIPO = {
    "besta": ("O cheiro de bicho ainda está no ar e a terra revirada não secou.",
              "Pelos presos nos galhos, ossos roídos e o cheiro forte de toca: o covil está a poucos passos."),
    "monstruosidade": ("Nada que ande por aqui deixa marca assim, e estas são de hoje.",
                       "As marcas se amontoam, umas por cima das outras, e o silêncio em volta é de bicho que caça: "
                       "o covil está logo adiante."),
    "humanoide": ("Cinza ainda morna de uma fogueira pequena e passos de quem pisa com cuidado.",
                  "Restos de comida, uma trilha de vigia batida e um abrigo mal escondido: o acampamento está logo "
                  "ali."),
    "aberracao": ("O ar em volta parece torto, como se o lugar lembrasse de algo que não devia, e a sensação é recente.",
                  "As sombras não batem com as coisas e um zumbido baixo cresce a cada passo: o covil está logo "
                  "adiante."),
}
MARCO_DO_RASTRO = "rastroAchado"


def _pistas_da_cacada(cid: str, c: dict, lugar: dict) -> tuple[dict, ...]:
    """Rastros em dois tempos, da criatura do contrato. A ordem importa: o motor percebe a espécie uma vez e pula a
    que já viu, e os sinais frescos continuam valendo depois do marco; com o rastro que esquenta antes, cada tempo
    tem o seu texto (antes do marco, os frescos; depois, se ela ainda não foi avistada, o que esquenta)."""
    fresco, quente = SINAIS_POR_TIPO.get(str(c.get("tipo") or ""), SINAIS_POR_TIPO["besta"])
    especie = cacada.inimigo_id(cid)
    sinal = str(c.get("pista") or f"Pegadas e restos {lugar['em']}.").strip()
    return (
        {"especie": especie, "pista": {"onde": MARCO_DO_RASTRO, "tipo": "rastro",
                                       "condicao": f"apos_marco:{MARCO_DO_RASTRO}",
                                       "texto": f"Perto do covil, {lugar['em']}, os sinais ficam inequívocos. {quente}"}},
        {"especie": especie, "pista": {"onde": MARCO_DO_RASTRO, "tipo": "pegadas", "condicao": "qualquer",
                                       "texto": f"{sinal} {fresco}"}},
    )


def _montar_cacada(cid: str, c: dict) -> MissionScript | None:
    lugar = next((item for item in LUGARES if item["id"] == c.get("lugar")), None)
    if lugar is None or c.get("rank") not in RANKS:
        return None
    mid, titulo, objetivo, cenas, marcos, _pendentes = MODELO_CACADA
    campos = {**{k: v for k, v in lugar.items() if isinstance(v, str)}, "inimigo": c["nome"]}
    return MissionScript(
        id=f"{PREFIXO}{mid}-{lugar['id']}-{c['rank'].lower()}-{cid}",
        kind="missao",
        title=f"Rotina {c['rank']}: {titulo.format(**campos)} ({c['nome']})",
        place=lugar["lugar"],
        objective=objetivo.format(**campos),
        beats=tuple(cena.format(**campos) for cena in cenas),
        span="cerca de 6 a 10 turnos",
        recommended_level=int(c.get("nivel") or NIVEL_DO_RANK[c["rank"]]),
        final_enemy=(cacada.inimigo_id(cid), c["nome"], int(c["vida"]), int(c["ca"])),
        final_enemy_stats=cacada.ficha_de_luta(c),
        markers=marcos,
        caca=_pistas_da_cacada(cid, c, lugar),
        marcos_extras=((MARCO_DO_RASTRO, {"pericia": "sobrevivencia"}),),
    )


CACADAS: dict[str, MissionScript] = {
    s.id: s for s in (_montar_cacada(cid, c) for cid, c in cacada.criaturas().items()) if s is not None
}
ROTINAS.update(CACADAS)


# O lugar de cada objetivo no mapa do contrato, por molde, na ordem dos marcos (relato do Bambu, 23/12). Antes os 3
# objetivos tinham como lugar a região inteira ("Arredores de Véspera"), que o motor nunca trata como ponto do mapa
# (app.mapas.ponto_do_local): o herói ficava no Balcão da Guilda o contrato inteiro, o marco do lugar nunca valia
# (desfecho.marco_da_acao), nem a pista de rastro do marco (caca._no_lugar), e nenhuma rotina chegava a pagar.
# Cada nome tem ao menos uma palavra que só ele tem no mapa (app.mapas._chaves_dos_pontos), para "vou até ..." levar
# a ele. Os {campos} são os do lugar e os do molde (porModelo); {Sitio}, {Trecho} e {Refugio} são os de porModelo sem
# o artigo, com maiúscula. O achado e o recado põem o 1º objetivo no lugar do ator (npcs.em_cena lê o local).
LUGARES_DO_MAPA = {
    "praga": ("Rastros da praga", "Boca do ninho", "Fundo do ninho"),
    "escolta": ("Encruzilhada", "Passagem da emboscada", "Ponto de entrega"),
    "achado": ("{Sitio}", "Passagem fechada", "Esconderijo do relicário"),
    "recado": ("{Trecho}", "Tocaia", "{Refugio}"),
    "caca": ("Trilha fresca", "Terreno da caçada", "Covil"),
}
# Apelidos dos objetivos (data/mapas: "apelidos"), na ordem dos marcos: o que o jogador diz para ir até lá.
APELIDOS_DO_MAPA = {
    "praga": (("rastro", "sinais"), (), ()),
    "caca": (("rastro", "rastros", "pegadas"), (), ()),
}


def _sem_artigo(texto: str) -> str:
    """ "a feira da estrada velha" → "Feira da estrada velha"."""
    for artigo in ("a ", "o ", "as ", "os "):
        if texto.startswith(artigo):
            texto = texto[len(artigo):]
            break
    return texto[:1].upper() + texto[1:]


def _lugares_dos_objetivos(mid: str, lugar_id: str) -> tuple[str, ...]:
    lugar = next(item for item in LUGARES if item["id"] == lugar_id)
    proprios = (lugar.get("porModelo") or {}).get(mid, {})
    campos = {**{k: v for k, v in lugar.items() if isinstance(v, str)},
              **{k: v for k, v in proprios.items() if isinstance(v, str)}}
    for chave in ("sitio", "trecho", "refugio"):
        if chave in proprios:
            campos[chave.capitalize()] = _sem_artigo(proprios[chave])
    return tuple(nome.format(**campos) for nome in LUGARES_DO_MAPA[mid])


def eh_rotina(roteiro_id: str | None) -> bool:
    return str(roteiro_id or "").startswith(PREFIXO)


def mapa(roteiro_id: str) -> dict | None:
    """Mapa simples do contrato, no mesmo formato de data/mapas/missao-*.json."""
    script = ROTINAS.get(roteiro_id)
    if script is None:
        return None
    modelo = next(m for m in (*MODELOS, MODELO_CACADA) if roteiro_id.startswith(f"{PREFIXO}{m[0]}-"))
    pontos = ((380, 470), (640, 310), (860, 170))
    lugares = _lugares_dos_objetivos(modelo[0], roteiro_id.split("-")[2])
    apelidos = APELIDOS_DO_MAPA.get(modelo[0], ((), (), ()))
    return {
        "id": f"missao-{roteiro_id}", "roteiroId": roteiro_id, "lugar": script.place,
        "coord": {"largura": 1000, "altura": 700},
        "entrada": {"id": "entrada", "titulo": "Balcão da Guilda", "subtitulo": script.place, "x": 120, "y": 580},
        "objetivos": [{"marco": marco[0], "subtitulo": lugar, "x": x, "y": y, "pendente": pendente,
                       **({"apelidos": list(apelido)} if apelido else {})}
                      for marco, (x, y), pendente, lugar, apelido
                      in zip(script.markers, pontos, modelo[5], lugares, apelidos)],
    }


def rank_do_heroi(sheet: dict | None) -> str:
    """Rank da Guilda, se já tem; senão, o rank que o nível dele alcança."""
    rank = estado_guilda(sheet or {})["rank"]
    return rank if rank in RANKS else rank_por_nivel(int((sheet or {}).get("nivel") or 1))


def oferta_do_dia(personagem_id: str, sheet: dict | None, dia: str) -> list[MissionScript]:
    """Os 3 contratos de rotina de hoje para este herói, no rank dele, com modelos diferentes.

    Herói sob o portão do jogador novo (criado na Guilda, sem rank) não recebe rotina: o quadro dele fica vazio, e
    isso fecha a lista, o início solo e a mesa (os três conferem a oferta do dia)."""
    if sob_portao(sheet):
        return []
    rank = rank_do_heroi(sheet)
    semente = int(hashlib.sha256(f"{personagem_id}|{dia}".encode()).hexdigest(), 16)
    # A Caçada entra no sorteio só quando há criatura do SRD no rank do herói e até o nível dele.
    nivel = int((sheet or {}).get("nivel") or 1)
    cacadas = [s for s in CACADAS.values() if s.id.split("-")[3] == rank.lower() and s.recommended_level <= nivel]
    modelos = list(MODELOS) + ([MODELO_CACADA] if cacadas else [])
    escolhidos = []
    for _ in range(min(POR_DIA, len(modelos))):
        modelo = modelos.pop(semente % len(modelos))
        semente //= 7
        lugar = LUGARES[semente % len(LUGARES)]
        semente //= 7
        if modelo is MODELO_CACADA:
            daqui = [s for s in cacadas if s.id.split("-")[2] == lugar["id"]] or cacadas
            escolhidos.append(daqui[semente % len(daqui)])
            semente //= 7
            continue
        escolhidos.append(ROTINAS[f"{PREFIXO}{modelo[0]}-{lugar['id']}-{rank.lower()}"])
    return escolhidos


def pagas_hoje(sheet: dict | None, dia: str) -> int:
    registro = (sheet or {}).get(CAMPO_DIA)
    if not isinstance(registro, dict) or registro.get("dia") != dia:
        return 0
    return int(registro.get("pagas") or 0)


def restantes_hoje(sheet: dict | None, dia: str) -> int:
    return max(0, LIMITE_PAGO_DIA - pagas_hoje(sheet, dia))


def marcar_paga(sheet: dict, dia: str) -> dict:
    atualizado = dict(sheet)
    atualizado[CAMPO_DIA] = {"dia": dia, "pagas": pagas_hoje(sheet, dia) + 1}
    return atualizado
