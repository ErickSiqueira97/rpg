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
from app.guilda import RANKS, estado as estado_guilda, rank_por_nivel
from app.missions import MissionScript
from app.validar_historias import faixa_de_ca, faixa_de_vida

PREFIXO = "rotina-"
POR_DIA = 3
LIMITE_PAGO_DIA = 3
CAMPO_DIA = "rotinaDia"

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

# Lugares e quem aparece em cada um. Os textos usam as formas com artigo para concordar em gênero.
# porModelo: textos que só um molde usa (por id do molde); entram nos campos só do molde dono.
LUGARES = (
    {"id": "vespera", "lugar": "Arredores de Véspera", "em": "nos arredores de Véspera", "por": "pelos arredores de Véspera",
     "de": "dos arredores de Véspera", "praga": "ratos-de-lanterna", "aPraga": "os ratos-de-lanterna",
     "inimigos": {"praga": "Rato-Rei de Lanterna", "escolta": "Salteadores da Estrada Velha",
                  "achado": "Sentinela de Pedra Rachada", "recado": "Cobrador de Capuz Cinza"},
     "porModelo": {"recado": _PERSEGUIDORES_DO_RECADO["vespera"]}},
    {"id": "metronomo", "lugar": "Engrenagens do Metrônomo", "em": "nas engrenagens do Metrônomo",
     "por": "pelas engrenagens do Metrônomo", "de": "das engrenagens do Metrônomo", "praga": "traças-de-engrenagem",
     "aPraga": "as traças-de-engrenagem",
     "inimigos": {"praga": "Traça-Mãe de Engrenagem", "escolta": "Bando dos Ponteiros Soltos",
                  "achado": "Autômato de Corda Partida", "recado": "Relojoeiro Renegado"},
     "porModelo": {"recado": _PERSEGUIDORES_DO_RECADO["metronomo"]}},
    {"id": "aquarela", "lugar": "Ladeiras da Aquarela", "em": "nas ladeiras da Aquarela", "por": "pelas ladeiras da Aquarela",
     "de": "das ladeiras da Aquarela", "praga": "coelhos-de-tinta", "aPraga": "os coelhos-de-tinta",
     "inimigos": {"praga": "Lebre Borrada", "escolta": "Borradores da Ladeira",
                  "achado": "Gárgula de Guache", "recado": "Pintor sem Rosto"},
     "porModelo": {"recado": _PERSEGUIDORES_DO_RECADO["aquarela"]}},
    {"id": "cinzario", "lugar": "Ruínas de Cinzário", "em": "nas ruínas de Cinzário", "por": "pelas ruínas de Cinzário",
     "de": "das ruínas de Cinzário", "praga": "besouros-de-brasa", "aPraga": "os besouros-de-brasa",
     "inimigos": {"praga": "Besouro-Fornalha", "escolta": "Saqueadores do Rescaldo",
                  "achado": "Vigia de Carvão", "recado": "Arquivista Chamuscado"},
     "porModelo": {"recado": _PERSEGUIDORES_DO_RECADO["cinzario"]}},
    {"id": "avesso", "lugar": "Galerias do Avesso", "em": "nas galerias do Avesso", "por": "pelas galerias do Avesso",
     "de": "das galerias do Avesso", "praga": "aranhas-de-avesso", "aPraga": "as aranhas-de-avesso",
     "inimigos": {"praga": "Tecelã do Avesso", "escolta": "Bando da Corda Torta",
                  "achado": "Eco da Galeria Funda", "recado": "Sombra que Sobe"},
     "porModelo": {"recado": _PERSEGUIDORES_DO_RECADO["avesso"]}},
)


def _modelos():
    """Cada modelo: (id, título, objetivo, cenas, marcos, pendentes do mapa[, extras]). Os textos evitam concordar
    com o nome do inimigo (que pode ser masculino, feminino ou um bando).

    extras (opcional): campos do MissionScript além dos textos (atores, ambiente, pontos, caca...), com os mesmos
    {campos} dos textos, mais os de LUGARES[*]["porModelo"][id] e {inimigoId}. Ver _extras."""
    return (
        ("praga", "Praga de {praga}",
         "Achar de onde vêm {aPraga} que andam {em}, enfrentar o maior da praga e decidir o destino do ninho.",
         ("Um morador {de} mostra o estrago: {aPraga} roeram o que havia de mais útil e voltam toda noite.",
          "Rastros e restos levam até a origem da praga; um teste de busca ou de conhecimento acha o ninho.",
          "No ninho, a ninhada tem guarda: {inimigo}. Dá para enfrentar, afugentar ou atrair para longe com astúcia.",
          "Superado o maior da praga, resta o ninho: queimar, selar a entrada ou levar os ovos para a Guilda estudar."),
         (("origemAchada", "Origem da praga encontrada", "narrativo"),
          ("pragaVencida", "Maior da praga superado", "inimigo"),
          ("destinoDoNinho", "Destino do ninho decidido", "final")),
         ("Seguir os rastros", "Enfrentar o maior da praga", "Decidir o destino do ninho")),
        ("escolta", "Escolta {por}",
         "Levar um carregador da Guilda e sua carga {por}, passar pela emboscada e decidir o destino da carga.",
         ("Na saída, o carregador da Guilda pede pressa: a carga vale mais do que ele pode dizer.",
          "Há dois caminhos {por}; ler o terreno ou ouvir os moradores mostra o mais seguro.",
          "No trecho mais estreito vem a emboscada: {inimigo}. Dá para lutar, enganar, subornar ou dar a volta.",
          "Na chegada, o carregador hesita: entregar a carga ao destinatário, devolvê-la à Guilda ou abri-la."),
         (("rotaEscolhida", "Rota segura escolhida", "narrativo"),
          ("emboscadaVencida", "Emboscada superada", "inimigo"),
          ("destinoDaCarga", "Destino da carga decidido", "final")),
         ("Escolher a rota", "Passar pela emboscada", "Decidir o destino da carga")),
        ("achado", "O relicário perdido {em}",
         "Encontrar o relicário que um explorador perdeu {em}, passar por quem o guarda e decidir o destino do relicário.",
         ("Na Guilda, a irmã do explorador conta onde ele foi visto pela última vez e o que o relicário guarda.",
          "Marcas, objetos largados e um morador desconfiado levam ao lugar onde o relicário caiu.",
          "O lugar tem guarda e ninguém passa: {inimigo}. Dá para lutar, convencer ou contornar.",
          "Com o relicário na mão: devolver à família, entregar à Guilda ou ficar com ele."),
         (("pistaSeguida", "Pista do relicário seguida", "narrativo"),
          ("guardiaoVencido", "Guardião do relicário superado", "inimigo"),
          ("destinoDoRelicario", "Destino do relicário decidido", "final")),
         ("Seguir a pista", "Passar pelo guardião", "Decidir o destino do relicário")),
        # Recado: furtividade (ambiente + percepção do perseguidor). O perseguidor é ator vigilante do motor; o
        # ambiente do lugar mexe na percepção passiva dele e na furtividade do herói. Destinatário e marcos iguais.
        ("recado", "Recado lacrado {em}",
         "Levar um recado lacrado da Guilda {por}, despistar quem vem na cola dele, achar o destinatário e decidir o "
         "destino do recado.",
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
         ("Achar o destinatário", "Escapar do perseguidor", "Decidir o destino do recado"),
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
    campos.update({**(lugar.get("porModelo") or {}).get(mid, {}), "inimigoId": inimigo_id})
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
    "Seguir o rastro de {inimigo} {em}, enfrentar a criatura e decidir o destino do covil.",
    ("Na Guilda, um morador {de} conta o que viu: {inimigo} anda por perto e ninguém sai depois do escuro.",
     "Pegadas, restos e marcas levam ao covil; um teste de rastreio ou de conhecimento diz o que esperar.",
     "No covil está {inimigo}. Dá para enfrentar, atrair para uma armadilha ou espantar com astúcia.",
     "Superada a criatura, resta o covil: queimar, selar a entrada ou deixar como está e avisar a Guilda."),
    (("rastroAchado", "Rastro da criatura encontrado", "narrativo"),
     ("criaturaVencida", "Criatura da caçada superada", "inimigo"),
     ("destinoDoCovil", "Destino do covil decidido", "final")),
    ("Seguir o rastro", "Enfrentar a criatura", "Decidir o destino do covil"),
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
    )


CACADAS: dict[str, MissionScript] = {
    s.id: s for s in (_montar_cacada(cid, c) for cid, c in cacada.criaturas().items()) if s is not None
}
ROTINAS.update(CACADAS)


def eh_rotina(roteiro_id: str | None) -> bool:
    return str(roteiro_id or "").startswith(PREFIXO)


def mapa(roteiro_id: str) -> dict | None:
    """Mapa simples do contrato, no mesmo formato de data/mapas/missao-*.json."""
    script = ROTINAS.get(roteiro_id)
    if script is None:
        return None
    modelo = next(m for m in (*MODELOS, MODELO_CACADA) if roteiro_id.startswith(f"{PREFIXO}{m[0]}-"))
    pontos = ((380, 470), (640, 310), (860, 170))
    return {
        "id": f"missao-{roteiro_id}", "roteiroId": roteiro_id, "lugar": script.place,
        "coord": {"largura": 1000, "altura": 700},
        "entrada": {"id": "entrada", "titulo": "Balcão da Guilda", "subtitulo": script.place, "x": 120, "y": 580},
        "objetivos": [{"marco": marco[0], "subtitulo": script.place, "x": x, "y": y, "pendente": pendente}
                      for marco, (x, y), pendente in zip(script.markers, pontos, modelo[5])],
    }


def rank_do_heroi(sheet: dict | None) -> str:
    """Rank da Guilda, se já tem; senão, o rank que o nível dele alcança."""
    rank = estado_guilda(sheet or {})["rank"]
    return rank if rank in RANKS else rank_por_nivel(int((sheet or {}).get("nivel") or 1))


def oferta_do_dia(personagem_id: str, sheet: dict | None, dia: str) -> list[MissionScript]:
    """Os 3 contratos de rotina de hoje para este herói, no rank dele, com modelos diferentes."""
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
