"""Fase C10 (arcos restantes das Referências): campanhas em grupo novas, um arco por PR.

Fontes (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
- A Caravana do Sono Lento: o veículo longo cheio de passageiros que um inimigo prende em sonhos, com cada herói
  preso no próprio sonho até acordar; e o assalto em camadas de sonho, cada camada mais funda e com o tempo mais
  lento, para tirar uma coisa da cabeça de alguém.
Teste do disfarce: não há trem, espadachim de brinco, pião que gira nem arquiteto de sonhos contratado. É uma
caravana de carroças na estrada do Relento, e quem faz dormir é uma tecelã que guarda o próprio luto nas camadas.
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.missions import MissionScript

_PREMISSA_SONO = (
    "A Caravana Lenta cruza a estrada do Relento em doze carroças cobertas, sempre à noite. Desde a última lua, os "
    "passageiros dormem ao partir e acordam do outro lado sem uma lembrança. O grupo embarca para descobrir por quê. "
    "Segredo até as pistas: a tecelã Morgana Fiandeira, que faz os cobertores da caravana, costura neles fios de sono "
    "para guardar, nas camadas dos sonhos dos passageiros, a última tarde que passou com a filha."
)

SONO_1 = MissionScript(
    id="grupo-sono-1",
    kind="missao",
    title="A Caravana do Sono Lento · Noite I: O primeiro sono",
    place="Caravana Lenta, na estrada do Relento",
    objective="Ficar acordado na caravana, descobrir quem faz os passageiros dormirem e decidir o destino dos cobertores.",
    beats=(
        _PREMISSA_SONO + " O grupo sobe na caravana ao anoitecer. Os passageiros bocejam antes da primeira curva.",
        "As frentes acontecem ao mesmo tempo: a Carroça dos Cobertores, a Boleia do Cocheiro, a Carroça dos Passageiros e a Carroça do Fundo, onde os sonhos de todos se encontram.",
        "Quem dorme cai num sonho próprio e só acorda se outro herói o chamar pelo nome ou se achar uma porta no sonho.",
        "A tecelã de dedos enrolados em fio sabe por que todos dormem (NPC com segredo).",
        "Na Carroça do Fundo, o Guardião do Primeiro Sono, um gigante feito de cobertores costurados, guarda a passagem para o sonho mais fundo. Pode ser enfrentado, desfeito puxando o fio certo ou embalado até dormir ele mesmo.",
        "O desfecho é uma decisão de grupo sobre o destino dos cobertores: queimá-los e acordar todo mundo de uma vez, desfazer os fios um por um, guardar um cobertor para entrar nos sonhos de novo ou deixar a tecelã decidir.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=10,
    final_enemy=("guardiao_primeiro_sono", "Guardião do Primeiro Sono", 58, 16),
    final_enemy_stats=(("ataque", 7), ("dado", 8), ("qtdDados", 2), ("danoMod", 4), ("tipoDano", "contundente"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("tecelaDescoberta", "Quem faz os passageiros dormirem descoberto", "narrativo"),
        ("primeiroSonoSuperado", "Guardião do Primeiro Sono superado", "inimigo"),
        ("destinoDosCobertores", "Destino dos cobertores da caravana decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "tecela",
            "perfil": "comerciante",
            "nomePublico": "a tecelã de dedos enrolados em fio",
            "referencia": "tecelã",
            "nomeReal": "Morgana Fiandeira, que costura fios de sono nos cobertores",
            "identidade": "faz os cobertores da Caravana Lenta e costura neles fios de sono; guarda nas camadas dos sonhos dos passageiros a última tarde que passou com a filha",
            "segredo": "cada passageiro esquece uma lembrança porque a tecelã troca essa lembrança por um pedaço da tarde da filha",
            "termos": ["fios de sono", "tarde da filha", "cobertores"],
            "locais": ["cobertores", "boleia", "passageiros", "fundo"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "tecelaDescoberta",
            "pistas": [
                {"id": "fio", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "Na barra de cada cobertor há um fio cinza que brilha fraco no escuro e termina num nó igual em todos."},
                {"id": "dedos", "metodo": "observar", "cd": 14, "peso": 1,
                 "texto": "A tecelã é a única passageira que nunca boceja, e os dedos dela estão enrolados no mesmo fio cinza."},
                {"id": "filha", "metodo": "conversar", "cd": 15, "peso": 2,
                 "texto": "Perguntada sobre a família, a tecelã diz 'ela adorava viajar à noite' e para de costurar."},
                {"id": "lembranca", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "Os passageiros que acordaram em viagens anteriores contam, cada um, um sonho com a mesma menina de chapéu de palha."},
            ],
        },
    ),
    abertura=("Abra a primeira noite na partida da Caravana Lenta, com as doze carroças acendendo as lanternas e os "
              "passageiros bocejando. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

SONO_2 = MissionScript(
    id="grupo-sono-2",
    kind="missao",
    title="A Caravana do Sono Lento · Noite II: As camadas fundas",
    place="Sonho fundo da Caravana Lenta",
    objective="Descer pelas camadas do sonho até a tarde guardada, enfrentar a Senhora do Sono Fundo e decidir o destino da tarde guardada.",
    beats=(
        _PREMISSA_SONO + " Segunda noite: o grupo dorme de propósito para descer ao sonho que todos os passageiros dividem. Em cada camada o tempo anda mais devagar; quem cai numa camada funda demais pode não voltar.",
        "As frentes acontecem ao mesmo tempo: a Camada da Estrada, a Camada da Vila, a Camada do Quarto e a Tarde Guardada, a camada mais funda.",
        "A cada rodada a Senhora do Sono Fundo chama um sonâmbulo, um passageiro preso que anda dormindo. Quem segura a Camada da Estrada mantém aberto o caminho de volta.",
        "Na Tarde Guardada, a filha da tecelã brinca num campo de trigo que nunca escurece e pergunta aos heróis se eles vieram buscá-la. O grupo pode discordar e a cena mostra isso.",
        "A Senhora do Sono Fundo é o luto da tecelã que ganhou forma no sonho. Pode ser enfrentada, acalmada contando a ela o que a filha diria, ou deixada para trás se o grupo acordar todos antes.",
        "O desfecho é uma decisão de grupo sobre o destino da tarde guardada: desfazê-la e devolver as lembranças dos passageiros, deixar a tecelã ficar nela para sempre, levar a tarde para um único cobertor que só ela usa, ou contar tudo aos passageiros e deixar que decidam.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=11,
    final_enemy=("senhora_sono_fundo", "Senhora do Sono Fundo", 50, 15),
    final_enemy_stats=(("ataque", 7), ("dado", 10), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "psiquico")),
    markers=(
        ("tardeAlcancada", "A tarde guardada alcançada", "narrativo"),
        ("senhoraDoSonoSuperada", "Senhora do Sono Fundo superada", "inimigo"),
        ("destinoDaTarde", "Destino da tarde guardada decidido", "final"),
    ),
    ambiente=(("luz", "nevoa"), ("ruido", "baixo")),
    abertura=("Abra a segunda noite com o grupo deitado nas carroças, os olhos pesando e a primeira camada do sonho "
              "se abrindo: a mesma estrada, mas com as lanternas paradas no ar. Apresente cada herói pelo nome e "
              "peça que escolham a frente de cada um."),
)

_SONAMBULO = {"nome": "Sonâmbulo", "vida": 14, "ca": 13, "ataque": 5, "dado": 6, "danoMod": 2, "tipoDano": "contundente",
              "chamada": "um sonâmbulo", "anuncio": "A Senhora estala os dedos: um sonâmbulo se levanta {onde}."}
_COCHEIRO_SONHO = {"nome": "Cocheiro do Sonho", "vida": 22, "ca": 14, "ataque": 6, "dado": 8, "danoMod": 3,
                   "tipoDano": "cortante"}

SONO = CampanhaGrupo(
    id="grupo-caravana-sono-lento",
    title="A Caravana do Sono Lento",
    place="Relento",
    objective="Uma caravana onde todos dormem e acordam sem uma lembrança. Fiquem acordados, desçam ao sonho e tragam de volta o que foi levado.",
    span="2 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=10,
    rank_minimo="B",
    minimo=2,
    recompensa_item="cobertor_do_despertar",
    resumo_atos=("O primeiro sono", "As camadas fundas"),
    atos=(
        AtoGrupo(SONO_1, frentes=(("cobertores", "Carroça dos Cobertores"), ("boleia", "Boleia do Cocheiro"),
                                  ("passageiros", "Carroça dos Passageiros"), ("fundo", "Carroça do Fundo")),
                 final_frente="fundo",
                 inimigos_frente=tuple({**_COCHEIRO_SONHO, "frente": f, "id": f"cocheiro_sonho_{f}"}
                                       for f in ("boleia", "passageiros"))),
        AtoGrupo(SONO_2, frentes=(("estrada", "Camada da Estrada"), ("vila", "Camada da Vila"),
                                  ("quarto", "Camada do Quarto"), ("tarde", "Tarde Guardada")),
                 final_frente="tarde", final_invocador=True, invocado=_SONAMBULO,
                 inimigos_frente=tuple({**_COCHEIRO_SONHO, "frente": f, "id": f"cocheiro_sonho_{f}"}
                                       for f in ("estrada", "vila"))),
    ),
)

GRUPO_C10: tuple[CampanhaGrupo, ...] = (SONO,)
