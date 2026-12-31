"""Campanha em grupo "O Cerco do Bastião Cinzento" (Fase C5). Rank A, 3 noites, na fronteira do Cinzário.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
a defesa de uma fortaleza em menor número até o socorro chegar ao amanhecer, com uma fraqueza no muro vendida
por alguém de dentro; e o bando de defensores contratados por uma aldeia pobre, cada um com um motivo para ficar.
Teste do disfarce: não há abismo com muralha famosa, nem sete samurais, nem orcs. É um forte de pedra cinza na
borda do Cinzário, uma horda de cinza que marcha atrás de um estandarte, e uma cisterna esquecida.
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.missions import MissionScript

_PREMISSA = (
    "Na borda do Cinzário, o mundo de cinza que vaza pelos rasgos, o Bastião Cinzento é o último forte antes das "
    "aldeias de Véspera. A Horda de Cinza marcha para lá atrás de um estandarte de pano queimado: quem o segura manda "
    "em todos os mortos de cinza. O socorro da cidade só chega ao terceiro amanhecer. Segredo até as pistas: alguém "
    "da aldeia vendeu à horda o mapa da cisterna velha, que passa por baixo do muro."
)

_FRENTES = (("muralha", "Muralha Norte"), ("portao", "Portão do Bastião"), ("aldeia", "Aldeia de Pedra Cinza"),
            ("cisterna", "Cisterna Velha"))

BASTIAO_1 = MissionScript(
    id="grupo-bastiao-1",
    kind="missao",
    title="O Cerco do Bastião Cinzento · Noite I: Os que ficaram",
    place="Bastião Cinzento e a aldeia de Pedra Cinza, na borda do Cinzário",
    objective=(
        "Preparar o Bastião Cinzento para o cerco, juntar os aldeões que ficam para lutar, descobrir quem vendeu o "
        "forte e decidir o destino do mapa da cisterna."
    ),
    beats=(
        _PREMISSA + " O grupo chega ao forte no fim da tarde. A guarnição tem doze soldados cansados e uma aldeia inteira com medo.",
        "As frentes acontecem ao mesmo tempo: a Muralha Norte (consertar e armar), o Portão do Bastião (escorar), a Aldeia de Pedra Cinza (convencer quem fica e quem foge) e a Cisterna Velha (que ninguém lembra de vigiar).",
        "O ferreiro da aldeia trabalha a noite toda e não olha ninguém nos olhos (NPC com segredo). A filha dele sumiu há uma semana.",
        "Os batedores da Horda de Cinza testam as defesas antes do cerco. O Batedor de Cinza que os comanda, montado num cavalo de brasa, aparece na cisterna. Pode ser enfrentado, emboscado ou deixado escapar com uma informação falsa.",
        "O desfecho é uma decisão de grupo sobre o destino do mapa da cisterna: queimá-lo, devolvê-lo falso para a horda cair numa armadilha, usá-lo para fechar a cisterna ou entregá-lo ao comandante do forte com o nome de quem o vendeu.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=13,
    final_enemy=("batedor_cinza", "Batedor de Cinza", 70, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "cortante")),
    markers=(
        ("vendaDescoberta", "Quem vendeu o forte descoberto", "narrativo"),
        ("batedorSuperado", "Batedor de Cinza superado", "inimigo"),
        ("destinoDoMapa", "Destino do mapa da cisterna decidido", "final"),
    ),
    ambiente=(("luz", "fim de tarde, céu de cinza"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "ferreiro",
            "perfil": "comerciante",
            "nomePublico": "o ferreiro da aldeia",
            "referencia": "ferreiro",
            "nomeReal": "Anselmo Forja, o ferreiro que vendeu o mapa",
            "identidade": "vendeu à Horda de Cinza o mapa da cisterna velha em troca da filha, levada por batedores uma semana antes",
            "segredo": "guarda, enrolado num pano, o recibo da troca escrito com cinza: 'a menina volta quando o muro cair'",
            "termos": ["mapa da cisterna", "anselmo forja", "venda do forte"],
            "locais": ["aldeia", "muralha", "cisterna"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "vendaDescoberta",
            "pistas": [
                {"id": "olhos", "metodo": "observar", "cd": 17, "peso": 1,
                 "texto": "O ferreiro bate o ferro sem olhar para ele, olhando o tempo todo para a cisterna."},
                {"id": "recibo", "metodo": "investigar", "cd": 17, "peso": 2,
                 "texto": "Na forja, enrolado num pano, um papel escrito com cinza: 'a menina volta quando o muro cair'."},
                {"id": "filha", "metodo": "conversar", "cd": 18, "peso": 2,
                 "texto": "Perguntado sobre a filha, o ferreiro diz 'ela vai voltar, me prometeram' e larga o martelo."},
                {"id": "cisterna", "metodo": "arredores", "cd": 17, "peso": 1,
                 "texto": "Na Cisterna Velha, a grade do fundo foi serrada por dentro, com ferramenta boa, de ferreiro."},
            ],
        },
    ),
    abertura=("Abra a primeira noite no Bastião Cinzento, com o céu de cinza no horizonte e a aldeia dividida entre ficar "
              "e fugir. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

BASTIAO_2 = MissionScript(
    id="grupo-bastiao-2",
    kind="missao",
    title="O Cerco do Bastião Cinzento · Noite II: A brecha",
    place="Bastião Cinzento sob o cerco, na borda do Cinzário",
    objective="Segurar o primeiro assalto da Horda de Cinza, fechar a brecha no muro e decidir o destino dos prisioneiros da horda.",
    beats=(
        _PREMISSA + " Segunda noite: a horda chega. Escadas de cinza sobem a muralha e um Aríete Vivo, feito de mortos de cinza grudados, avança contra o portão.",
        "As frentes acontecem ao mesmo tempo: a Muralha Norte, o Portão do Bastião, a Aldeia de Pedra Cinza e a Cisterna Velha. O que o grupo decidiu sobre o mapa muda onde a horda bate mais forte.",
        "Atrás da horda vêm os prisioneiros que ela levou das aldeias, presos por correntes de brasa. Entre eles está a filha do ferreiro.",
        "No Portão do Bastião, o Aríete Vivo bate até o portão ceder. Pode ser enfrentado, queimado com óleo das muralhas ou desmanchado separando os mortos que o formam.",
        "O desfecho é uma decisão de grupo sobre o destino dos prisioneiros: sair do forte para resgatá-los, trocá-los por tempo, abrir a cisterna para eles entrarem ou deixá-los até o amanhecer.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=13,
    final_enemy=("ariete_vivo", "Aríete Vivo", 80, 17),
    final_enemy_stats=(("ataque", 9), ("dado", 12), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "contundente")),
    markers=(
        ("muroFechado", "A brecha no muro fechada", "narrativo"),
        ("arieteSuperado", "Aríete Vivo superado", "inimigo"),
        ("destinoDosPrisioneiros", "Destino dos prisioneiros decidido", "final"),
    ),
    marcos_extras=(
        ("muroFechado", {"pericia": "atletismo"}),
    ),
    ambiente=(("luz", "noite, fogo nas muralhas"), ("ruido", "tambores e o aríete")),
    abertura=("Abra a segunda noite com os tambores da Horda de Cinza e as primeiras escadas batendo na muralha. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

BASTIAO_3 = MissionScript(
    id="grupo-bastiao-3",
    kind="missao",
    title="O Cerco do Bastião Cinzento · Noite III: Até o amanhecer",
    place="Bastião Cinzento na última noite do cerco, na borda do Cinzário",
    objective=(
        "Segurar o Bastião até o terceiro amanhecer, chegar ao Alferes Queimado e decidir o destino do estandarte "
        "da horda."
    ),
    beats=(
        _PREMISSA + " Terceira noite: o socorro chega ao amanhecer, se ainda houver forte. A horda inteira sobe, e o Alferes Queimado vem na frente com o estandarte de pano queimado.",
        "As frentes acontecem ao mesmo tempo: a Muralha Norte, o Portão do Bastião, a Aldeia de Pedra Cinza e o Pátio do Estandarte, onde o Alferes finca o pano.",
        "A cada rodada o estandarte levanta mais um soldado de cinza de onde alguém caiu. Os aldeões que ficaram seguram o que podem.",
        "No Pátio do Estandarte, o Alferes Queimado, o porta-estandarte morto de armadura derretida, defende o pano. Pode ser enfrentado, separado do estandarte ou convencido de que a guerra dele já acabou há cem anos.",
        "O desfecho é uma decisão de grupo sobre o destino do estandarte: queimá-lo até o fim, enterrá-lo no forte, levá-lo para a cidade ou segurá-lo e mandar a horda voltar para o Cinzário.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=14,
    final_enemy=("alferes_queimado", "Alferes Queimado", 66, 18),
    final_enemy_stats=(("ataque", 10), ("dado", 10), ("qtdDados", 2), ("danoMod", 5), ("tipoDano", "necrotico")),
    markers=(
        ("amanhecerAlcancado", "O forte de pé até o amanhecer", "narrativo"),
        ("alferesSuperado", "Alferes Queimado superado", "inimigo"),
        ("destinoDoEstandarte", "Destino do estandarte da horda decidido", "final"),
    ),
    marcos_extras=(
        ("amanhecerAlcancado", {"pericia": "atletismo"}),
    ),
    ambiente=(("luz", "madrugada, fogo e cinza"), ("ruido", "a horda inteira")),
    abertura=("Abra a terceira noite com a horda inteira subindo a encosta e o Alferes Queimado na frente, com o "
              "estandarte de pano queimado. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

_SOLDADO_DE_CINZA = {"nome": "Soldado de cinza", "vida": 20, "ca": 16, "ataque": 8, "dado": 8, "danoMod": 4,
                     "tipoDano": "cortante", "chamada": "um soldado de cinza",
                     "anuncio": "O estandarte tremula: um soldado de cinza se levanta {onde}."}

_ESCADA = {"nome": "Escalador de cinza", "vida": 22, "ca": 15, "ataque": 8, "dado": 8, "danoMod": 3, "tipoDano": "cortante"}

BASTIAO = CampanhaGrupo(
    id="grupo-cerco-bastiao",
    arco_origem=("L01",),
    title="O Cerco do Bastião Cinzento",
    place="Cinzário",
    objective="Três noites, um forte cinzento e uma horda de cinza atrás de um estandarte. Segurem até o socorro.",
    span="3 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=13,
    rank_minimo="A",
    minimo=2,
    recompensa_item="flamula_bastiao",
    resumo_atos=("Os que ficaram", "A brecha", "Até o amanhecer"),
    atos=(
        AtoGrupo(BASTIAO_1, frentes=_FRENTES, final_frente="cisterna",
                 inimigos_frente=({"frente": "muralha", "id": "batedor_muralha", "nome": "Batedor da horda", "vida": 20,
                                   "ca": 15, "ataque": 7, "dado": 8, "danoMod": 3, "tipoDano": "perfurante"},)),
        AtoGrupo(BASTIAO_2, frentes=_FRENTES, final_frente="portao",
                 inimigos_frente=tuple({**_ESCADA, "frente": f, "id": f"escalador_{f}"} for f in ("muralha", "cisterna"))),
        AtoGrupo(BASTIAO_3, frentes=_FRENTES[:3] + (("patio", "Pátio do Estandarte"),), final_frente="patio",
                 final_invocador=True, invocado=_SOLDADO_DE_CINZA,
                 inimigos_frente=({**_ESCADA, "frente": "muralha", "id": "escalador_final"},)),
    ),
)
