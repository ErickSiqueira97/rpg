"""Pacote de missões comprado (19/12/2026): cartas adaptadas uma a uma, com números do motor.

Missão 01 do pacote "+75 Missões Prontas para RPG": "A Cripta de Khorval". A carta original entra só como
esqueleto (gancho, marcos, reviravolta); texto, nomes e números são do Multiverso. Assets do pacote
(mapa e banner) registrados em LICENSES-ASSETS.md, com a ressalva de licença do pacote.
"""

from __future__ import annotations

from app.missions import CATALOG, MissionScript

CRIPTA = MissionScript(
    id="cripta-de-khorval",
    kind="missao",
    title="A Cripta de Khorval",
    place="Pedrasul, a vila de mineração de ferro",
    objective=(
        "Descobrir a origem dos tremores sob Pedrasul, achar os mineiros sumidos e decidir o destino "
        "do Martelo de Khorval."
    ),
    beats=(
        "Pedrasul, vila de mineração de ferro, treme há três noites. Três mineiros sumiram perto do velho moinho, "
        "e o prefeito Aldrik Voss contrata a Guilda: quer a causa do tremor e os homens de volta, ou a notícia deles.",
        "A fonte do tremor está embaixo da vila: conversando com os mineiros e examinando o moinho, o protagonista "
        "acha a entrada da cripta sob as pedras de moer. Descer forçando a passagem é possível, mas custa recurso e faz barulho.",
        "Na câmara das três estátuas, Brum, o fantasma do ferreiro de Khorval, oferece ajuda se o herói respeitar o "
        "jazigo: ele sabe o que dorme na câmara do coração. Aceitar o trato ou saquear o túmulo é escolha do herói, e "
        "a cripta lembra. Brum guarda um segredo sobre o próprio Khorval (NPC com segredo).",
        "Na câmara do coração, a Aranhapétrea, a besta de pedra que os tremores acordaram, defende o jazigo de Khorval. "
        "Só se chega a ela depois de achar a entrada e passar pelas três estátuas.",
        "Com a besta superada, o Martelo de Khorval aparece entre os escombros do jazigo. O destino dele é do herói: "
        "entregar ao prefeito Aldrik Voss, que paga a recompensa da Guilda, entregar aos mineiros de Pedrasul, que o "
        "querem como símbolo da vila (a Guilda desaprova), ou ficar com o Martelo.",
    ),
    span="cerca de 12 a 15 turnos",
    recommended_level=2,
    rank_minimo="D",
    rank="D",  # o nível 2 daria E; a missão é de rank D (re-ranqueamento de 20/12)
    final_enemy=("aranhapetrea", "Aranhapétrea", 18, 13),
    final_enemy_stats=(("ataque", 4), ("dado", 8), ("qtdDados", 1), ("danoMod", 2), ("tipoDano", "perfurante"),
                       ("resistencias", ("veneno",))),
    markers=(
        ("fonteDoTremor", "A fonte do tremor descoberta", "narrativo"),
        ("tresEstatuas", "O enigma das três estátuas resolvido", "narrativo"),
        ("aranhaSuperada", "Aranhapétrea superada", "inimigo"),
        ("destinoDoMartelo", "Destino do Martelo de Khorval decidido", "final"),
    ),
    marcos_extras=(
        ("destinoDoMartelo", {
            "opcoes": ("Entregar o Martelo ao prefeito Aldrik Voss", "Entregar o Martelo aos mineiros de Pedrasul",
                       "Ficar com o Martelo de Khorval"),
            "como": "diga o que o protagonista faz com o Martelo de Khorval",
        }),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "brum",
            "perfil": "civil",
            "nomePublico": "Brum, o fantasma do ferreiro",
            "referencia": "fantasma",
            "identidade": "é o espírito de Brum, o ferreiro que serviu a Khorval e morreu selando a cripta com ele",
            "segredo": "Khorval forjou a própria prisão: a cripta é um selo contra um mal maior sob a montanha, "
                       "e as três estátuas são as fechaduras; quebrar o selo por ganância acorda o que dorme embaixo",
            "termos": ["selo", "prisao de khorval", "tres estatuas"],
            "locais": ["cripta", "camara das estatuas", "jazigo"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "tresEstatuas",
            "pistas": [
                {"id": "inscricao", "metodo": "investigar", "cd": 12, "peso": 2,
                 "texto": "Na base da estátua do meio, uma inscrição de ferreiro: 'Quem desce por ouro acorda a pedra; "
                          "quem desce por gente, a pedra escuta.'"},
                {"id": "respeito", "metodo": "conversar", "cd": 12, "peso": 1,
                 "texto": "Brum observa as mãos do herói o tempo todo, como quem mede se elas vêm para roubar ou para ajudar."},
                {"id": "ferramentas", "metodo": "observar", "cd": 11, "peso": 1,
                 "texto": "As ferramentas de pedra ao redor do jazigo estão alinhadas como numa bigorna: alguém ainda cuida deste lugar."},
                {"id": "selo", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "As três estátuas formam um triângulo exato em volta do jazigo, e o chão entre elas tem sulcos de "
                          "algo que foi arrastado para dentro, não para fora."},
            ],
        },
    ),
    abertura=(
        "Abra a missão em Pedrasul, de manhã, com o prefeito Aldrik Voss esperando na porta do velho moinho e os "
        "mineiros olhando de longe, em silêncio. Um tremor curto passa pelo chão enquanto ele fala. Não decida a "
        "ação do protagonista."
    ),
)

MISSOES_PACOTE: tuple[MissionScript, ...] = (CRIPTA,)

for _missao in MISSOES_PACOTE:
    CATALOG[_missao.id] = _missao
