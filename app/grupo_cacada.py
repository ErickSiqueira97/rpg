"""Campanha em grupo "A Caçada do Cervo de Vidro" (Fase C5). Rank B, 2 noites, na Aquarela.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
a caçada a um monstro grande, com rastreio, preparo e o grupo dividido pelo terreno; e a caçada ao espírito da
floresta, cuja cabeça vale ouro para quem vive de explorar a terra e cuja morte espalha a ruína. Teste do disfarce:
não há guilda de caçadores com armas gigantes, nem deus-cervo de floresta japonesa, nem lobos falantes. É um cervo
de vidro numa terra pintada, e quem o quer é um mercador que já bebeu a cor de tudo o que tinha.
(Diferente do contrato "A caçada do Rasgo", da Fase C2: aqui não há caçada selvagem nem criança perseguida.)
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.missions import MissionScript

_PREMISSA = (
    "Na Aquarela, as colinas pintadas que escorrem cor com a chuva, um Cervo de Vidro anda pelos bosques. Por onde ele "
    "passa, a tinta volta a firmar e as casas param de desbotar. Um mercador de cores oferece uma fortuna pelo chifre "
    "dele. Segredo até as pistas: o mercador é Ossian Verniz, que bebe cor para não envelhecer e já desbotou "
    "por dentro, e quem guia o grupo trabalha para ele. Se o chifre for cortado, a Aquarela inteira perde a cor."
)

CACADA_1 = MissionScript(
    id="grupo-cacada-1",
    kind="missao",
    title="A Caçada do Cervo de Vidro · Noite I: O rastro de tinta",
    place="Colinas da Aquarela, à beira do Bosque Borrado",
    objective=(
        "Seguir o rastro do Cervo de Vidro pelas colinas pintadas, descobrir para quem a guia trabalha e decidir "
        "o destino do filhote de vidro."
    ),
    beats=(
        _PREMISSA + " O grupo parte com Benedita Carvão, a guia que conhece cada trilha da Aquarela. O rastro do Cervo é tinta fresca no chão: some com a chuva.",
        "As frentes acontecem ao mesmo tempo: o Bosque Borrado, o Rio de Tinta, as Ruínas do Ateliê e a Clareira Branca. Cada uma guarda uma parte do rastro, e só juntas elas apontam para onde o Cervo dorme.",
        "Benedita Carvão anda à frente e apaga sem querer parte das pegadas (NPC com segredo). Ela confere a cor das próprias unhas a cada hora.",
        "Na Clareira Branca, a Matilha Borrada, cães de aguada que perderam a forma, cerca um filhote de vidro escondido no mato. A Loba de Aguada que comanda a matilha pode ser enfrentada, espantada com cor viva ou atraída para longe.",
        "O desfecho é uma decisão de grupo sobre o destino do filhote de vidro: devolvê-lo ao Cervo, levá-lo como isca, entregá-lo ao mercador ou escondê-lo de todos. O grupo pode discordar e a cena mostra isso.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=9,
    final_enemy=("loba_aguada", "Loba de Aguada", 56, 16),
    final_enemy_stats=(("ataque", 8), ("dado", 8), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "perfurante")),
    markers=(
        ("guiaDescoberta", "Para quem a guia trabalha descoberto", "narrativo"),
        ("lobaSuperada", "Loba de Aguada superada", "inimigo"),
        ("destinoDoFilhote", "Destino do filhote de vidro decidido", "final"),
    ),
    ambiente=(("luz", "fim de tarde, chuva fina"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "benedita",
            "perfil": "civil",
            "nomePublico": "Benedita Carvão, a guia",
            "referencia": "Benedita",
            "nomeReal": "Benedita Carvão, a batedora do mercador",
            "identidade": "trabalha para Ossian Verniz, o mercador de cores: ele paga a tinta que segura a cor da irmã dela, que desbota um pouco por dia, e em troca ela leva os caçadores até o Cervo",
            "segredo": "a mão esquerda dela é cinza até o pulso, escondida numa luva de couro: ela provou a tinta do mercador uma vez",
            "termos": ["batedora do mercador", "ossian verniz", "mao cinza"],
            "locais": ["bosque", "rio", "ruinas", "clareira"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "guiaDescoberta",
            "pistas": [
                {"id": "luva", "metodo": "observar", "cd": 15, "peso": 1,
                 "texto": "Benedita nunca tira a luva da mão esquerda, nem para beber água do rio."},
                {"id": "pegadas", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "As pegadas apagadas são as que levam para longe da clareira: alguém quer que o grupo chegue lá na hora certa."},
                {"id": "irma", "metodo": "conversar", "cd": 16, "peso": 2,
                 "texto": "Perguntada sobre a irmã, Benedita diz 'o senhor Verniz cuida dela enquanto eu trabalho' e muda de assunto."},
                {"id": "ruinas", "metodo": "arredores", "cd": 15, "peso": 1,
                 "texto": "Nas Ruínas do Ateliê, um recibo molhado com o selo de um mercador de cores: 'pago pela trilha até o Cervo'."},
            ],
        },
    ),
    abertura=("Abra a caçada à beira do Bosque Borrado, com chuva fina e o rastro de tinta fresca do Cervo no chão. "
              "Apresente cada herói pelo nome, apresente Benedita Carvão e peça que escolham a frente de cada um."),
)

CACADA_2 = MissionScript(
    id="grupo-cacada-2",
    kind="missao",
    title="A Caçada do Cervo de Vidro · Noite II: O mercador desbotado",
    place="Vale do Cervo, na Aquarela",
    objective=(
        "Os caçadores de aluguel do mercador cercam o Cervo. Segurar as frentes, alcançar Ossian Verniz antes que ele "
        "corte o chifre e decidir o destino do Cervo de Vidro."
    ),
    beats=(
        _PREMISSA + " Noite seguinte: o mercador chegou com a sua companhia de caçadores de aluguel, e as colinas desbotam por onde eles passam.",
        "As frentes acontecem ao mesmo tempo: a Colina das Redes, o Rio de Tinta, o Ateliê em Ruínas e o Vale do Cervo, onde o Cervo de Vidro está cercado.",
        "A cada rodada o mercador apita e mais um caçador de aluguel desce das colinas. Quem pinta, canta ou acende cor viva atrapalha as redes deles.",
        "No Vale do Cervo, Ossian Verniz, o Mercador Desbotado, cinza da cabeça aos pés por baixo da casaca colorida, quer o chifre para beber a cor de uma terra inteira. Pode ser enfrentado, enganado com um chifre falso ou convencido a soltar a irmã de Benedita.",
        "O desfecho é uma decisão de grupo sobre o destino do Cervo de Vidro: deixá-lo livre, tirar o chifre para o mercador, trocar o chifre pela cor da irmã de Benedita ou levá-lo para proteger Véspera.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=10,
    final_enemy=("mercador_desbotado", "Ossian Verniz, o Mercador Desbotado", 52, 17),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "necrotico")),
    markers=(
        ("redesCortadas", "As redes dos caçadores cortadas numa frente", "narrativo"),
        ("mercadorSuperado", "Mercador Desbotado superado", "inimigo"),
        ("destinoDoCervo", "Destino do Cervo de Vidro decidido", "final"),
    ),
    marcos_extras=(
        ("redesCortadas", {"pericia": "atletismo"}),
    ),
    ambiente=(("luz", "noite, colinas desbotando"), ("ruido", "apitos e redes")),
    abertura=("Abra a segunda noite com a cor sumindo das colinas e apitos de caçadores de aluguel por todo lado. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

_CACADOR_DE_ALUGUEL = {"nome": "Caçador de aluguel", "vida": 16, "ca": 15, "ataque": 7, "dado": 6, "danoMod": 3,
                       "tipoDano": "perfurante", "chamada": "um caçador de aluguel",
                       "anuncio": "O mercador apita: um caçador de aluguel desce das colinas {onde}."}

CACADA = CampanhaGrupo(
    id="grupo-cacada-cervo",
    arco_origem=("J12",),
    title="A Caçada do Cervo de Vidro",
    place="Aquarela",
    objective="Um cervo de vidro que devolve a cor e um mercador que quer bebê-la. Cheguem ao Cervo primeiro.",
    span="2 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=9,
    rank_minimo="B",
    minimo=2,
    recompensa_item="apito_de_vidro",
    resumo_atos=("O rastro de tinta", "O mercador desbotado"),
    atos=(
        AtoGrupo(CACADA_1, frentes=(("bosque", "Bosque Borrado"), ("rio", "Rio de Tinta"),
                                    ("ruinas", "Ruínas do Ateliê"), ("clareira", "Clareira Branca")),
                 final_frente="clareira",
                 inimigos_frente=tuple(
                     {"frente": f, "id": f"cao_borrado_{f}", "nome": "Cão borrado", "vida": 18, "ca": 14,
                      "ataque": 6, "dado": 6, "danoMod": 3, "tipoDano": "perfurante"} for f in ("bosque", "rio"))),
        AtoGrupo(CACADA_2, frentes=(("colina", "Colina das Redes"), ("rio", "Rio de Tinta"),
                                    ("atelie", "Ateliê em Ruínas"), ("vale", "Vale do Cervo")),
                 final_frente="vale", final_invocador=True, invocado=_CACADOR_DE_ALUGUEL),
    ),
)
