"""Fase C6 (Referências, Fase 2): 2 campanhas em grupo novas.

Fontes (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
- O Resgate da Ré: a invasão do tribunal da cidade para salvar uma condenada, em que o juiz-chefe tramou tudo; e a
  companheira que se entregou para salvar o grupo, resgatada antes que o portão da prisão feche.
- A Escadaria das Doze Horas: as doze casas com um guardião cada, que o grupo precisa vencer antes da meia-noite;
  e o chefe de raide que muda de regra a cada terço da vida.
Teste do disfarce: não há ceifadores de quimono, nem governo mundial, nem cavaleiros de armadura de constelação.
Distintas das campanhas da Fase C5 (o leilão, a caçada e o cerco) e dos contratos da Fase C2.
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.missions import MissionScript

# --------------------------------------------------------------------------- O Resgate da Ré
_PREMISSA_RE = (
    "Em Véspera, a Cidadela do Juízo julga quem quebra as leis da cidade. Iolanda Brasa, a ferreira que ensinou o "
    "grupo a consertar as próprias armas, entregou-se à guarda no lugar dos heróis, acusada de um incêndio que ninguém "
    "do grupo causou. Ela será levada pela Porta Sem Volta ao fim da segunda noite. Segredo até as pistas: o "
    "Juiz-Mor Salústio Pena pôs fogo no armazém para queimar os próprios livros de contas."
)

RE_1 = MissionScript(
    id="grupo-re-1",
    kind="missao",
    title="O Resgate da Ré · Noite I: A cidadela fechada",
    place="Cidadela do Juízo, no alto de Véspera",
    objective="Entrar na Cidadela do Juízo, descobrir quem pôs fogo no armazém e escolher com quem ficam os livros de contas.",
    beats=(
        _PREMISSA_RE + " O grupo chega aos muros da Cidadela à noite. A guarda dobrou e os sinos de alarme estão prontos.",
        "As frentes acontecem ao mesmo tempo: o Muro dos Escrivães, o Arquivo Selado, o Pátio das Sentenças e as Celas de Baixo, onde Iolanda está presa.",
        "Um escrivão do tribunal copiou os livros de contas antes do incêndio e anda com medo (NPC com segredo).",
        "Nas Celas de Baixo, o Carcereiro de Ferro, um gigante com chaves no lugar dos dedos, guarda a passagem. Pode ser enfrentado, enganado com uma ordem falsa ou distraído enquanto alguém pega uma chave.",
        "O desfecho é uma decisão de grupo sobre o destino dos livros de contas: levá-los ao povo da praça, entregá-los ao conselho da cidade, usá-los para chantagear o Juiz-Mor ou queimá-los de vez.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=4,
    final_enemy=("carcereiro_ferro", "Carcereiro de Ferro", 24, 14),
    final_enemy_stats=(("ataque", 4), ("dado", 8), ("qtdDados", 1), ("danoMod", 2), ("tipoDano", "contundente")),
    markers=(
        ("incendioDescoberto", "Quem pôs fogo no armazém descoberto", "narrativo"),
        ("carcereiroSuperado", "Carcereiro de Ferro superado", "inimigo"),
        ("destinoDosLivros", "Destino dos livros de contas decidido", "final"),
    ),
    ambiente=(("luz", "noite, tochas nos muros"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "escrivao_tribunal",
            "perfil": "civil",
            "nomePublico": "o escrivão de dedos sujos de tinta",
            "referencia": "escrivão",
            "nomeReal": "Nestor Penugem, que copiou os livros do Juiz-Mor",
            "identidade": "copiou os livros de contas do Juiz-Mor Salústio Pena na véspera do incêndio e sabe que o fogo foi para apagar o desvio do dinheiro das obras",
            "segredo": "a cópia está costurada no forro da toga dele",
            "termos": ["livros de contas", "nestor penugem", "desvio das obras"],
            "locais": ["muro", "arquivo", "patio", "celas"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "incendioDescoberto",
            "pistas": [
                {"id": "toga", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "O escrivão segura a toga fechada contra o peito, e o forro faz barulho de papel."},
                {"id": "cinzas", "metodo": "investigar", "cd": 12, "peso": 2,
                 "texto": "No Arquivo Selado, a estante dos livros de contas está vazia, e o pó tem marca de livros tirados antes do fogo."},
                {"id": "medo", "metodo": "conversar", "cd": 13, "peso": 2,
                 "texto": "O escrivão pergunta baixinho se 'quem guarda uma cópia também é cúmplice' e olha para a torre do Juiz-Mor."},
                {"id": "oleo", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "No Pátio das Sentenças, um barril de óleo com o selo da casa do Juiz-Mor, pela metade."},
            ],
        },
    ),
    abertura=("Abra a primeira noite diante dos muros da Cidadela do Juízo, com a guarda dobrada e a cela de Iolanda "
              "iluminada lá embaixo. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

RE_2 = MissionScript(
    id="grupo-re-2",
    kind="missao",
    title="O Resgate da Ré · Noite II: A Porta Sem Volta",
    place="Cidadela do Juízo, diante da Porta Sem Volta",
    objective="Chegar a Iolanda antes que a Porta Sem Volta feche, enfrentar o Juiz-Mor e julgá-lo.",
    beats=(
        _PREMISSA_RE + " Segunda noite: a Cidadela sabe que o grupo entrou. Iolanda está sendo levada pela ponte até a Porta Sem Volta, que fecha ao último toque do sino.",
        "As frentes acontecem ao mesmo tempo: a Ponte das Correntes, a Torre do Sino, o Salão do Tribunal e a Porta Sem Volta.",
        "A cada rodada o Juiz-Mor bate o martelo e chama mais um meirinho. Quem segura a Torre do Sino ganha tempo para os outros.",
        "Iolanda grita da ponte que os heróis devem ir embora: ela se entregou para que eles vivessem. O grupo pode discordar e a cena mostra isso.",
        "No Salão do Tribunal, o Juiz-Mor Salústio Pena, de toga e martelo, julga os heróis ali mesmo. Pode ser enfrentado, desmascarado diante dos meirinhos com os livros de contas ou convencido a confessar.",
        "O desfecho é uma decisão de grupo sobre o destino do Juiz-Mor: entregá-lo ao povo, julgá-lo no próprio tribunal, deixá-lo fugir em troca de Iolanda ou mandá-lo pela Porta Sem Volta.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=5,
    final_enemy=("juiz_mor", "Juiz-Mor Salústio Pena", 22, 13),
    final_enemy_stats=(("ataque", 4), ("dado", 6), ("qtdDados", 2), ("danoMod", 2), ("tipoDano", "psiquico")),
    markers=(
        ("iolandaAlcancada", "Iolanda alcançada na ponte", "narrativo"),
        ("juizSuperado", "Juiz-Mor superado", "inimigo"),
        ("destinoDoJuiz", "Destino do Juiz-Mor decidido", "final"),
    ),
    ambiente=(("luz", "noite, tochas e o sino"), ("ruido", "o sino e as correntes")),
    abertura=("Abra a segunda noite com o sino da Cidadela começando a contar e Iolanda sendo levada pela ponte. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

_MEIRINHO = {"nome": "Meirinho", "vida": 8, "ca": 12, "ataque": 3, "dado": 6, "danoMod": 1, "tipoDano": "contundente",
             "chamada": "um meirinho", "anuncio": "O martelo bate: um meirinho entra correndo {onde}."}
_GUARDA_CIDADELA = {"nome": "Guarda da Cidadela", "vida": 9, "ca": 13, "ataque": 3, "dado": 6, "danoMod": 1,
                    "tipoDano": "cortante"}

RESGATE = CampanhaGrupo(
    id="grupo-resgate-da-re",
    arco_origem=("A04", "A11"),
    title="O Resgate da Ré",
    place="Véspera",
    objective="Uma amiga se entregou no lugar de vocês, por um crime que ninguém cometeu. Tirem-na da Cidadela antes da porta fechar.",
    span="2 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=4,
    rank_minimo="D",
    minimo=2,
    recompensa_item="martelo_absolvido",
    resumo_atos=("A cidadela fechada", "A Porta Sem Volta"),
    atos=(
        AtoGrupo(RE_1, frentes=(("muro", "Muro dos Escrivães"), ("arquivo", "Arquivo Selado"),
                                ("patio", "Pátio das Sentenças"), ("celas", "Celas de Baixo")),
                 final_frente="celas",
                 inimigos_frente=tuple({**_GUARDA_CIDADELA, "frente": f, "id": f"guarda_cidadela_{f}"} for f in ("muro", "patio"))),
        AtoGrupo(RE_2, frentes=(("ponte", "Ponte das Correntes"), ("sino", "Torre do Sino"),
                                ("salao", "Salão do Tribunal"), ("porta", "Porta Sem Volta")),
                 final_frente="salao", final_invocador=True, invocado=_MEIRINHO,
                 inimigos_frente=({**_GUARDA_CIDADELA, "frente": "ponte", "id": "guarda_cidadela_ponte"},)),
    ),
)

# --------------------------------------------------------------------------- A Escadaria das Doze Horas
_PREMISSA_HORAS = (
    "No fundo do Poço do Avesso, uma escadaria de doze patamares sobe ao contrário, do teto para o chão. Em cada "
    "patamar um guardião marca uma hora. À meia-noite, a Senhora da Última Hora fecha a escadaria com tudo o que "
    "estiver dentro, e com ela a passagem que liga o Avesso a Véspera. Segredo até as pistas: os guardiões são "
    "heróis antigos que subiram antes e não chegaram a tempo."
)

HORAS_1 = MissionScript(
    id="grupo-horas-1",
    kind="missao",
    title="A Escadaria das Doze Horas · Noite I: Da primeira à sexta hora",
    place="Escadaria das Doze Horas, no Poço do Avesso",
    objective="Subir os seis primeiros patamares antes que o ponteiro chegue à sexta hora, descobrir quem são os guardiões e resolver o que será do guardião da sexta hora.",
    beats=(
        _PREMISSA_HORAS + " O grupo chega ao primeiro patamar quando o ponteiro gigante marca a primeira hora.",
        "As frentes acontecem ao mesmo tempo: os patamares sobem em pares, e cada herói enfrenta um guardião diferente. Só quando um patamar é vencido o seguinte se abre.",
        "Uma velha zeladora da escadaria limpa os degraus entre um patamar e outro e conhece o nome de cada guardião (NPC com segredo).",
        "No sexto patamar, o Guardião da Sexta Hora, um herói antigo de armadura parada no tempo, espera de espada baixa. Pode ser enfrentado, lembrado de quem era ou deixado para trás com um pedaço de tempo.",
        "O desfecho é uma decisão de grupo sobre o destino do guardião da sexta hora: libertá-lo da escadaria, levá-lo junto para cima, deixá-lo guardando o patamar ou tomar o lugar dele por uma hora.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=17,
    final_enemy=("guardiao_sexta_hora", "Guardião da Sexta Hora", 120, 20),
    final_enemy_stats=(("ataque", 11), ("dado", 10), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "cortante")),
    markers=(
        ("guardioesNomeados", "Quem são os guardiões descoberto", "narrativo"),
        ("sextaHoraSuperada", "Guardião da Sexta Hora superado", "inimigo"),
        ("destinoDoGuardiao", "Destino do guardião da sexta hora decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "o tique-taque do ponteiro")),
    atores=(
        {
            "id": "zeladora",
            "perfil": "civil",
            "nomePublico": "a zeladora da escadaria",
            "referencia": "zeladora",
            "nomeReal": "Benvinda, a última que subiu e desistiu",
            "identidade": "subiu a escadaria com a companhia dela há sessenta anos, parou no quinto patamar e viu os amigos virarem guardiões; desde então limpa os degraus e sabe o nome de cada um",
            "segredo": "o Guardião da Sexta Hora é Aurélio Tenaz, o noivo dela",
            "termos": ["guardioes antigos", "aurelio tenaz", "noivo da zeladora"],
            "locais": ["patamar", "escada", "ponteiro"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "guardioesNomeados",
            "pistas": [
                {"id": "nomes", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "Debaixo de cada patamar, um nome riscado à mão com a mesma letra, e uma data de sessenta anos atrás."},
                {"id": "pano", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "A zeladora limpa o sexto degrau com mais cuidado que os outros, e deixa ali uma flor seca."},
                {"id": "companhia", "metodo": "conversar", "cd": 19, "peso": 2,
                 "texto": "Perguntada sobre a escadaria, a zeladora diz 'nós éramos seis, e só eu cheguei tarde' e para de varrer."},
                {"id": "armaduras", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "As armaduras dos guardiões têm o mesmo brasão gasto, o de uma companhia de Véspera que ninguém lembra mais."},
            ],
        },
    ),
    abertura=("Abra a primeira noite no primeiro patamar da Escadaria das Doze Horas, com o ponteiro gigante marcando "
              "a primeira hora. Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

HORAS_2 = MissionScript(
    id="grupo-horas-2",
    kind="missao",
    title="A Escadaria das Doze Horas · Noite II: Até a meia-noite",
    place="Escadaria das Doze Horas, perto da meia-noite",
    objective="Chegar ao décimo segundo patamar antes da meia-noite, enfrentar a Senhora da Última Hora e escolher o futuro da escadaria.",
    beats=(
        _PREMISSA_HORAS + " Segunda noite: o ponteiro marca a sétima hora, e os seis últimos patamares se abrem todos ao mesmo tempo.",
        "As frentes acontecem ao mesmo tempo: a Sétima e a Oitava Hora, a Nona e a Décima, a Décima Primeira e o Patamar da Meia-Noite.",
        "A cada rodada a Senhora da Última Hora vira uma ampulheta de ponteiros e mais um eco de guardião sobe a escada atrás do grupo.",
        "A Senhora muda de rosto conforme perde força: primeiro zomba do grupo com a voz de cada guardião, depois fala com os heróis um por um, no fim pede que alguém fique no lugar dela. Quem divide bem as frentes chega inteiro ao último patamar.",
        "No Patamar da Meia-Noite, a Senhora da Última Hora espera com o último ponteiro na mão. Pode ser enfrentada, convencida a deixar a escadaria aberta ou enganada com uma hora a mais.",
        "O desfecho é uma decisão de grupo sobre o destino da escadaria: fechá-la para sempre com os guardiões livres, deixá-la aberta como caminho entre o Avesso e Véspera, ou um dos heróis ficar como décimo terceiro guardião.",
    ),
    span="cerca de 12 rodadas",
    recommended_level=18,
    final_enemy=("senhora_ultima_hora", "Senhora da Última Hora", 110, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 12), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico", "necrotico"))),
    markers=(
        ("meiaNoiteAlcancada", "O último patamar alcançado antes da meia-noite", "narrativo"),
        ("senhoraSuperada", "Senhora da Última Hora superada", "inimigo"),
        ("destinoDaEscadaria", "Destino da escadaria decidido", "final"),
    ),
    # Cartão 410: as saídas do próprio roteiro, que o passo da decisão não lista no formato que o desfecho lê.
    marcos_extras=(("destinoDaEscadaria", {"opcoes": (
        "Fechar a escadaria para sempre com os guardiões livres",
        "Deixar a escadaria aberta entre o Avesso e Véspera",
        "Deixar um de nós como décimo terceiro guardião",
    )}),),
    ambiente=(("luz", "penumbra"), ("ruido", "doze badaladas")),
    abertura=("Abra a segunda noite com o ponteiro na sétima hora e os seis últimos patamares se abrindo de uma vez. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

_ECO_GUARDIAO = {"nome": "Eco de guardião", "vida": 30, "ca": 18, "ataque": 10, "dado": 10, "danoMod": 5,
                 "tipoDano": "cortante", "chamada": "um eco de guardião",
                 "anuncio": "A ampulheta vira: um eco de guardião sobe a escada {onde}."}
_GUARDIAO_HORA = {"nome": "Guardião de hora", "vida": 40, "ca": 18, "ataque": 10, "dado": 10, "danoMod": 5,
                  "tipoDano": "cortante"}

HORAS = CampanhaGrupo(
    id="grupo-escadaria-doze-horas",
    arco_origem=("A22", "J13"),
    title="A Escadaria das Doze Horas",
    place="Poço do Avesso",
    objective="Doze patamares, doze guardiões e uma meia-noite que fecha tudo. Subam antes do último ponteiro.",
    span="2 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=17,
    rank_minimo="S",
    minimo=2,
    recompensa_item="ponteiro_da_meia_noite",
    resumo_atos=("Da primeira à sexta hora", "Até a meia-noite"),
    atos=(
        AtoGrupo(HORAS_1, frentes=(("hora12", "Primeira e Segunda Hora"), ("hora34", "Terceira e Quarta Hora"),
                                   ("hora5", "Quinta Hora"), ("hora6", "Sexta Hora")),
                 final_frente="hora6",
                 inimigos_frente=tuple({**_GUARDIAO_HORA, "frente": f, "id": f"guardiao_hora_{f}"}
                                       for f in ("hora12", "hora34", "hora5"))),
        AtoGrupo(HORAS_2, frentes=(("hora78", "Sétima e Oitava Hora"), ("hora910", "Nona e Décima Hora"),
                                   ("hora11", "Décima Primeira Hora"), ("meianoite", "Patamar da Meia-Noite")),
                 final_frente="meianoite", final_invocador=True, invocado=_ECO_GUARDIAO,
                 inimigos_frente=tuple({**_GUARDIAO_HORA, "frente": f, "id": f"guardiao_hora_{f}"}
                                       for f in ("hora78", "hora910", "hora11"))),
    ),
)
