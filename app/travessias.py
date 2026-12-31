"""Fase C8: travessias no Corvo-Marinho, o navio como sistema fora da campanha em grupo (app/engine/viagem.py).

Depois do naufrágio da campanha em grupo, a Capitã Benedita Brisa reergueu o Corvo-Marinho e faz a rota entre
Véspera, o Relento, Cinzário e o Metrônomo. Cada travessia é uma missão solo: os dias de viagem e os encontros do
caminho são do motor, a tripulação ajuda no que sabe e, na chegada, a história termina em terra.

Fontes misturadas (só esqueleto e tropos; nenhum nome de obra no jogo):
- O livro de contas do contrabando: o navio que carrega mais do que diz o manifesto; e o escrivão honesto obrigado
  a escolher entre o patrão e a lei.
- O fruto que não apodrece: o fruto que dá ao corpo uma forma e tira o mar de quem come; e o mito de que comer a
  comida do outro mundo prende quem come a ele.
- O imediato partido: o velho companheiro que virou pirata por uma dívida; e a vontade que se treina até virar
  força, que a capitã ensina a quem sobrevive à rota.
Teste do disfarce: não há chapéu de palha, nem tesouro escondido de um rei pirata, nem romã de deusa.
"""

from __future__ import annotations

from app.missions import CATALOG, MissionScript

LIVRO = MissionScript(
    id="travessia-livro-de-contas",
    kind="missao",
    title="O livro de contas do Corvo-Marinho",
    place="Corvo-Marinho, de Véspera às Salinas do Relento",
    objective=(
        "Fazer a primeira travessia do Corvo-Marinho reerguido até as Salinas do Relento, descobrir o que o "
        "contrabandista Vasco Ferrolho escondeu no porão e escolher com quem fica o livro de contas dele."
    ),
    beats=(
        "A Capitã Benedita Brisa reergueu o Corvo-Marinho depois do naufrágio e contrata o protagonista para a primeira "
        "viagem: dois dias até as Salinas do Relento, com uma carga de lã e sal grosso. A tripulação é pequena: Tibério "
        "Cordame, Iracema do Cesto e Mestre Anselmo Pena.",
        "Os dias de viagem são do motor: a cada 'seguimos viagem' passa um dia, com um encontro no caminho (neblina, cabo "
        "partido, destroços ou calmaria). Quem da tripulação entende do perigo ajuda uma vez.",
        "Mestre Anselmo, o escrivão, confere o manifesto e acha caixas a mais no porão, com o selo de Vasco Ferrolho, "
        "um contrabandista conhecido nas Salinas.",
        "Na chegada, Vasco Ferrolho espera no trapiche com dois carregadores e quer as caixas e o livro de contas que "
        "Anselmo achou. Pode ser enfrentado, enganado ou comprado.",
        "O protagonista decide o destino do livro de contas: entregar à Guarda das Salinas, devolver a Vasco em troca de "
        "paz para o navio, ou queimar e esquecer o que viu.",
    ),
    span="cerca de 10 turnos",
    recommended_level=2,
    rank_minimo="E",
    viagem="vespera_relento",
    final_enemy=("vasco_ferrolho", "Vasco Ferrolho, o Contrabandista", 22, 12),
    final_enemy_stats=(("ataque", 4), ("dado", 6), ("qtdDados", 1), ("danoMod", 2), ("tipoDano", "perfurante")),
    markers=(
        ("travessiaFeita", "Chegada às Salinas do Relento", "narrativo"),
        ("contrabandistaSuperado", "Vasco Ferrolho superado", "inimigo"),
        ("destinoDoLivro", "Destino do livro de contas decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    abertura=(
        "Abra a missão no cais de Véspera, de manhã, com o Corvo-Marinho recém-pintado e a Capitã Benedita Brisa "
        "chamando a tripulação. O navio ainda não zarpou. Não decida a ação do protagonista."
    ),
)

FRUTO = MissionScript(
    id="travessia-fruto-que-nao-apodrece",
    kind="missao",
    title="O fruto que não apodrece",
    place="Corvo-Marinho, das Salinas do Relento a Cinzário",
    objective=(
        "Levar até a Margem de Cinzário a caixa de frutos do Avesso que o Corvo-Marinho carrega, descobrir por que "
        "o Colecionador Ulisses Brasão os quer tanto e escolher com quem ficam os frutos."
    ),
    beats=(
        "Nas Salinas do Relento, uma mulher de luto entrega à Capitã Benedita uma caixa de madeira escura: doze frutos "
        "que não apodrecem, achados num pomar do Avesso. Ela paga para que cheguem a Cinzário, longe dela.",
        "Três dias de viagem, do motor: tempestade, saqueadores de ganchos, destroços, neblina. A tripulação ajuda no que "
        "sabe. Toda noite um dos frutos muda de cor.",
        "Mestre Anselmo lê no diário da mulher que quem come um fruto ganha uma forma (o corpo estica, vira brasa ou "
        "areia) e nunca mais flutua: a água funda não aceita quem comeu a comida do outro lado.",
        "Na Margem de Cinzário, o Colecionador Ulisses Brasão espera com o recibo da compra e uma lâmina de vidro. Ele "
        "quer os doze para vender forma a quem pagar mais. Pode ser enfrentado, enganado ou convencido.",
        "O protagonista decide o destino dos frutos: entregar ao Colecionador, devolver ao pomar do Avesso, enterrar "
        "em Cinzário ou comer um deles e ficar com o Dom da Forma.",
    ),
    span="cerca de 12 turnos",
    recommended_level=6,
    rank_minimo="C",
    viagem="relento_cinzario",
    final_enemy=("ulisses_brasao", "Ulisses Brasão, o Colecionador", 48, 15),
    final_enemy_stats=(("ataque", 6), ("dado", 8), ("qtdDados", 1), ("danoMod", 3), ("tipoDano", "cortante")),
    markers=(
        ("travessiaFeita", "Chegada à Margem de Cinzário", "narrativo"),
        ("colecionadorSuperado", "Ulisses Brasão superado", "inimigo"),
        ("destinoDosFrutos", "Destino dos frutos decidido", "final"),
    ),
    marcos_extras=(
        ("destinoDosFrutos", {
            "opcoes": ("Entregar os frutos ao Colecionador", "Devolver os frutos ao pomar do Avesso",
                       "Enterrar os frutos em Cinzário", "Comer um dos frutos e ficar com o Dom da Forma"),
            "como": "decida o que fazer com os frutos (comer um deles também vale)",
        }),
    ),
    ambiente=(("luz", "fraca"), ("cobertura", "parcial")),
    abertura=(
        "Abra a missão no trapiche das Salinas do Relento, ao entardecer, com a mulher de luto entregando a caixa "
        "escura à Capitã Benedita. O navio ainda não zarpou. Não decida a ação do protagonista."
    ),
)

IMEDIATO = MissionScript(
    id="travessia-imediato-partido",
    kind="missao",
    title="O imediato partido",
    place="Corvo-Marinho, de Cinzário às Docas do Metrônomo",
    objective=(
        "Levar o Corvo-Marinho até as Docas do Metrônomo pela rota longa, enfrentar Bertoldo Quilha, o velho imediato "
        "da Capitã Benedita que virou chefe de saqueadores, e tomar uma posição sobre a dívida dele."
    ),
    beats=(
        "A Capitã Benedita precisa levar remédio de ferrugem às Docas do Metrônomo. A rota longa passa pela água de "
        "Bertoldo Quilha, que foi imediato dela por vinte anos e virou chefe de saqueadores por uma dívida.",
        "Quatro dias de viagem, do motor: tempestades, abordagens, neblina, calmaria. A tripulação ajuda no que sabe. "
        "Benedita treina o protagonista na proa toda manhã: a vontade que endurece o golpe e lê o ataque.",
        "Os saqueadores que abordam carregam um recado: Bertoldo deve a vida aos relojoeiros das Docas e precisa do "
        "remédio para pagar.",
        "Nas Docas do Metrônomo, Bertoldo Quilha espera no guindaste com a tripulação dele. Pode ser enfrentado, "
        "convencido pela capitã ou ajudado a pagar a dívida de outro jeito.",
        "O protagonista decide o destino de Bertoldo: entregar aos relojoeiros, devolvê-lo ao Corvo-Marinho como "
        "imediato ou deixá-lo partir com um barco pequeno e a dívida paga.",
    ),
    span="cerca de 14 turnos",
    recommended_level=9,
    rank_minimo="B",
    viagem="cinzario_metronomo",
    final_enemy=("bertoldo_quilha", "Bertoldo Quilha, o Imediato Partido", 70, 16),
    final_enemy_stats=(("ataque", 8), ("dado", 10), ("qtdDados", 1), ("danoMod", 4), ("tipoDano", "cortante")),
    markers=(
        ("travessiaFeita", "Chegada às Docas do Metrônomo", "narrativo"),
        ("imediatoSuperado", "Bertoldo Quilha superado", "inimigo"),
        ("destinoDaDivida", "Destino da dívida do velho companheiro decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    abertura=(
        "Abra a missão na Margem de Cinzário, de madrugada, com a Capitã Benedita conferindo a carga de remédio e "
        "contando ao protagonista quem é Bertoldo Quilha. O navio ainda não zarpou. Não decida a ação do protagonista."
    ),
)

TRAVESSIAS: tuple[MissionScript, ...] = (LIVRO, FRUTO, IMEDIATO)

for _travessia in TRAVESSIAS:
    CATALOG[_travessia.id] = _travessia
