"""Saga 8 — O Avesso da Costura (Fase C4 do plano de 08/12). Rank S, níveis 17 a 20. Fecha o arco do "A.".

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
o mundo em ruína depois que uma ordem quebrou, com senhores que guardam fragmentos, a história contada pelos
itens e a escolha do fim; e as ameaças únicas que chegam uma a uma, com a organização que protege a cidade
escondendo um plano próprio. Teste do disfarce: não há anel, nem semideuses, nem robôs gigantes, nem anjos.
Os fragmentos são do Fuso Sem-Fim, os senhores são os três emissários da Saga 1 e as ameaças são Arautos do Avesso.

Fio de todas as sagas: Anacronte deixou a última página em branco com "A Costura foi feita por três. Eu só cheguei
tarde. Vá ao Avesso." Aqui o protagonista descobre quem fez a Costura, o que a Guilda do Arremate queria com ela e
decide o destino do Véu. O que ele fez em todas as sagas anteriores pesa no fim.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "avesso-da-costura"
_CICATRIZ = "cicatriz-do-multiverso"
_URDUME = "cerco-de-urdume"
_FERRUGEM = "coroa-de-ferrugem"
_AREAL = "herdeiro-da-areia-lenta"
_ERAS = "seis-eras-de-vespera"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- O Avesso é o lado de baixo do Véu, onde aparecem as costuras. É um reino em ruína: pontes de linha partida, cidades presas pelo avesso, céu de tecido esgarçado. Foi ali que a Costura foi feita.
- A Costura foi feita por três: os Manipuladores (Dom Entrelinha), os Arquitetos (Dama Esquadria) e os Devoradores (Senhor Fastio). O artefato era o Fuso Sem-Fim. A manipulação foi de Dom Entrelinha: ele disse aos outros dois que o ritual fecharia o Véu, e o ritual o abriu, para que segredos passassem de um mundo ao outro. Cada um dos três guarda até hoje um fragmento do Fuso, quebrado na noite da Costura.
- Os Arautos do Avesso são ameaças únicas que sobem do Avesso para Véspera, uma de cada vez, sempre que um fragmento do Fuso se mexe. Cada um é feito da intenção de quem guarda o fragmento.
- A Guilda do Arremate foi fundada, gerações atrás, por um conselho secreto, o Conselho do Arremate, para dar o último ponto da Costura: o arremate, que fecharia o Véu para sempre, cada mundo sozinho, sem dungeons e sem travessias. Os fundadores achavam que isso salvaria todos. Quitéria Alinhavo, que entrega os contratos no balcão, achou o livro do Conselho e esconde o que leu porque ama a Guilda.
- O Fuso Sem-Fim reunido pode descosturar o Véu (os mundos ficam livres e se misturam), arrematá-lo (os mundos se fecham para sempre) ou recosê-lo com folga (as travessias continuam, mas só com o consentimento de quem atravessa). Só quem juntou os três fragmentos escolhe.
- No Nó Primordial, onde a Saga 1 terminou, a própria Costura acorda como uma coisa viva, com os três rostos dos que a fizeram, para impedir qualquer mão de mexer nela.
- Nenhum final é limpo: descosturar mistura tudo e as dungeons viram estradas; arrematar separa amigos de mundos diferentes para sempre; recoser com folga exige que alguém fique de guardião do Fuso.
"""

ELENCO = (
    ("quiteria", {"nome": "Quitéria Alinhavo", "papel": "atendente do balcão da Guilda do Arremate", "grupo": "guilda"}),
    ("entrelinha", {"nome": "Dom Entrelinha", "papel": "emissário dos Manipuladores", "grupo": "manipuladores"}),
    ("esquadria", {"nome": "Dama Esquadria", "papel": "emissária dos Arquitetos", "grupo": "arquitetos"}),
    ("fastio", {"nome": "Senhor Fastio", "papel": "emissário dos Devoradores", "grupo": "devoradores"}),
    ("tacito", {"nome": "Tácito Rubrica", "papel": "arquivista da Ordem do Limiar, nesta linha do tempo", "grupo": "guilda"}),
)

GRUPOS = (
    ("guilda", "Guilda do Arremate"),
    ("manipuladores", "os Manipuladores"),
    ("arquitetos", "os Arquitetos"),
    ("devoradores", "os Devoradores"),
)

_TITULO = "O Avesso da Costura"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="avesso-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: O primeiro Arauto",
    place="Salão da Guilda do Arremate, em Véspera",
    objective=(
        "Um vulto de linha preta subiu do chão do porto de Véspera e parou diante da Guilda do Arremate. Não ataca: espera. No balcão, a Balança de Aferição treme sozinha. Alguém na Guilda sabia que ele vinha. Ache essa pessoa e escolha com quem divide a página que Anacronte deixou com você."
    ),
    beats=(
        "Você volta a Véspera com a página em branco que Anacronte deixou: 'A Costura foi feita por três. Eu só cheguei tarde. Vá ao Avesso.' Na mesma noite, um vulto de linha preta sobe do chão do porto e para diante da Guilda do Arremate.",
        "O primeiro Arauto do Avesso não ataca: espera. A Balança de Aferição treme sozinha no balcão, e Quitéria Alinhavo manda todo mundo sair.",
        "Tácito Rubrica, o arquivista desta linha do tempo, vem ver o Arauto e não sabe que tem o rosto de Anacronte. Um escrivão da Guilda anota a chegada do Arauto num livro em que a data já estava escrita, e fecha o livro depressa quando alguém se aproxima.",
        "O Arauto aponta para o chão: para baixo, pelo avesso, há um caminho.",
        "O protagonista decide o destino da página de Anacronte: entregar à Guilda do Arremate, guardar consigo ou mostrar a Tácito Rubrica.",
    ),
    span="cerca de 12 turnos",
    recommended_level=17,
    markers=(
        ("arautoVisto", "O primeiro Arauto do Avesso visto", "narrativo"),
        ("escrivaoIdentificado", "Quem na Guilda já esperava o Arauto descoberto", "narrativo"),
        ("destinoDaPagina", "Destino da página de Anacronte decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "escrivao_guilda",
            "perfil": "comerciante",
            "nomePublico": "escrivão da Guilda de pena atrás da orelha",
            "referencia": "escrivão da Guilda",
            "nomeReal": "escrivão do Conselho do Arremate",
            "identidade": "serve ao Conselho do Arremate, o conselho secreto que fundou a Guilda; anota a chegada dos Arautos num livro em que as datas foram escritas pelos fundadores, gerações atrás",
            "segredo": "o livro dele tem na capa um nó desenhado e a palavra 'arremate', e a primeira página é uma lista de mundos com um risco em cada um",
            "termos": ["conselho do arremate", "livro dos arautos"],
            "locais": ["salao da guilda", "balcao", "arquivo da guilda", "porta da guilda"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "escrivaoIdentificado",
            "pistas": [
                {"id": "livro", "metodo": "investigar", "cd": 19, "peso": 2,
                 "texto": "No livro do escrivão, a chegada do Arauto já estava escrita com tinta velha, e na capa há um nó desenhado e a palavra 'arremate'."},
                {"id": "calma", "metodo": "observar", "cd": 18, "peso": 1,
                 "texto": "Enquanto todos correm do Arauto, o escrivão só confere a hora e molha a pena."},
                {"id": "fundadores", "metodo": "conversar", "cd": 19, "peso": 1,
                 "texto": "Perguntado sobre a Guilda, o escrivão fala 'dos fundadores' como quem fala de gente viva."},
                {"id": "balanca", "metodo": "arredores", "cd": 18, "peso": 1,
                 "texto": "Debaixo da Balança de Aferição há um prato escondido, com a forma de um nó, que treme junto com o Arauto."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I no salão da Guilda do Arremate, em Véspera, à noite, com o primeiro Arauto do Avesso parado diante "
        "da porta e a Balança de Aferição tremendo sozinha no balcão. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_1 = (
    {"se": {"outraSaga": (_ERAS, "anacronte_poupado")}, "efeitos": (
        {"tipo": "nota", "texto": "Anacronte, poupado no fim do tempo, deixou na página uma segunda linha, que só aparece à luz do Arauto: 'Entrelinha mentiu aos outros dois.'"},
    )},
    {"se": {"outraSaga": (_ERAS, "fios_com_ordem")}, "efeitos": (
        {"tipo": "elenco", "id": "tacito", "nota": "veio com os Fios-Mestres trancados num cofre da Ordem e não sabe o que fazer com eles"},
    )},
    {"se": {"outraSaga": (_CICATRIZ, "sem_alianca")}, "efeitos": (
        {"tipo": "pista", "texto": "Você não deve nada a nenhum dos três visitantes do Nó: nenhum deles pode cobrar de você no Avesso."},
    )},
)

MARCAS_ATO_1 = (
    {"id": "pagina_com_guilda", "descricao": "A página de Anacronte foi entregue à Guilda do Arremate.", "grupoExclusivo": "pagina",
     "texto": r"\b(entreg\w*|d(ei|ou)|lev\w*)\b.{0,40}\b(guilda|quiteria|balcao|escrivao)\b",
     "reputacao": {"guilda": 1}, "relacoes": {"quiteria": 1}},
    {"id": "pagina_com_protagonista", "descricao": "Você guardou a página de Anacronte.", "grupoExclusivo": "pagina",
     "texto": r"\b(guard\w*|fic\w* com|lev\w* comigo|escond\w*)\b"},
    {"id": "pagina_com_tacito", "descricao": "A página de Anacronte foi mostrada a Tácito Rubrica.", "grupoExclusivo": "pagina",
     "texto": r"\b(mostr\w*|entreg\w*|d(ei|ou))\b.{0,40}\b(tacito|arquivista|rubrica)\b",
     "relacoes": {"tacito": 2}},
    {"id": "escrivao_desmascarado", "descricao": "O escrivão foi pego com o livro do Conselho do Arremate.", "atorRevelado": "escrivao_guilda",
     "reputacao": {"guilda": -1}},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="avesso-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: A corte das Entrelinhas",
    place="Corte das Entrelinhas, no Avesso",
    objective=(
        "Debaixo do chão de Véspera fica o Avesso, um reino de pontes partidas e céu esgarçado. Na Corte das Entrelinhas, onde a entrada se paga com um segredo, Dom Entrelinha guarda o primeiro fragmento do Fuso Sem-Fim, e nenhuma frase dele é mentira inteira nem verdade inteira. Faça-o contar o que fez na noite da Costura antes de pôr a mão no fragmento."
    ),
    beats=(
        "O caminho do Arauto desce pelo avesso do chão de Véspera e abre no Avesso: um reino em ruína, de pontes de linha partida e céu de tecido esgarçado. A primeira cidade é a Corte das Entrelinhas, onde as paredes são cartas dobradas.",
        "Dom Entrelinha recebe você com cortesia e lembra de tudo o que foi feito no Nó. Um copista da corte, que passa a limpo as cartas do emissário, treme quando ouve a palavra 'Costura' e derruba a pena.",
        "Na corte, cada segredo vale uma moeda, e as pessoas pagam a entrada contando uma coisa que nunca disseram a ninguém.",
        "Na sala do fragmento, o Arauto das Entrelinhas, uma figura de cartas dobradas que fala com a voz de quem o herói mais confia, guarda o primeiro pedaço do Fuso. Pode ser enfrentado, desmentido ou contornado com um segredo verdadeiro.",
        "O protagonista decide o destino do primeiro fragmento do Fuso: levar consigo, deixar com Dom Entrelinha em troca da verdade, ou quebrá-lo.",
    ),
    span="cerca de 14 turnos",
    recommended_level=18,
    final_enemy=("arauto_entrelinhas", "Arauto das Entrelinhas", 150, 20),
    final_enemy_stats=(("ataque", 12), ("dado", 10), ("qtdDados", 4), ("danoMod", 7), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico",))),
    markers=(
        ("corteAlcancada", "A Corte das Entrelinhas alcançada", "narrativo"),
        ("copistaIdentificado", "O que Entrelinha fez na noite da Costura descoberto", "narrativo"),
        ("arautoEntrelinhasSuperado", "Arauto das Entrelinhas superado", "inimigo"),
        ("destinoDoPrimeiroFragmento", "Destino do primeiro fragmento do Fuso decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "copista",
            "perfil": "civil",
            "nomePublico": "copista da corte de dedos manchados",
            "referencia": "copista da corte",
            "nomeReal": "copista que passou a limpo a mentira da Costura",
            "identidade": "passou a limpo, na noite da Costura, a carta em que Dom Entrelinha disse aos Arquitetos e aos Devoradores que o ritual fecharia o Véu, sabendo que ele o abriria",
            "segredo": "guarda o rascunho da carta, com a letra de Entrelinha, em que a palavra 'abrir' foi riscada e trocada por 'fechar'",
            "termos": ["mentira da costura", "rascunho da carta"],
            "locais": ["corte", "sala dos copistas", "ponte de linha", "sala do fragmento"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "copistaIdentificado",
            "pistas": [
                {"id": "rascunho", "metodo": "investigar", "cd": 20, "peso": 2,
                 "texto": "No forro da mesa do copista, um rascunho com a letra de Dom Entrelinha: a palavra 'abrir' riscada e trocada por 'fechar'."},
                {"id": "tinta", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "Os dedos do copista estão manchados de uma tinta que não sai, a mesma dos registros da noite da Costura."},
                {"id": "medo", "metodo": "conversar", "cd": 20, "peso": 1,
                 "texto": "O copista diz que 'só passou a limpo' e pergunta se quem copia uma mentira também mente."},
                {"id": "moedas", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "Na caixa de segredos da corte, a moeda mais antiga tem gravado: 'eles acreditaram que fecharia'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato II no caminho do Arauto, descendo pelo avesso do chão de Véspera até o Avesso, com a Corte das "
        "Entrelinhas aparecendo como uma cidade de cartas dobradas. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "pagina_com_tacito"}, "efeitos": (
        {"tipo": "elenco", "id": "tacito", "nota": "desceu ao Avesso com o protagonista, com a página de Anacronte guardada no peito"},
    )},
    {"se": {"marca": "pagina_com_guilda"}, "efeitos": (
        {"tipo": "nota", "texto": "A Guilda mandou o escrivão atrás do protagonista. Ele anota cada passo num livro com um nó na capa."},
    )},
    {"se": {"outraSaga": (_CICATRIZ, "confia_entrelinha")}, "efeitos": (
        {"tipo": "nota", "texto": "Dom Entrelinha lembra do favor do Nó e quer cobrar: oferece a verdade em troca do fragmento."},
    )},
    {"se": {"outraSaga": (_AREAL, "ciro_salvo")}, "efeitos": (
        {"tipo": "pista", "texto": "Ciro, salvo no Areal, ensinou a você uma palavra que cala por um instante quem fala com a voz dos outros."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "primeiro_fragmento_levado", "descricao": "O primeiro fragmento do Fuso foi levado por você.", "grupoExclusivo": "fragmento_1",
     "texto": r"\b(lev\w*|pego|guard\w*|fic\w* com)\b", "reputacao": {"manipuladores": -1}},
    {"id": "primeiro_fragmento_trocado", "descricao": "O primeiro fragmento ficou com Dom Entrelinha em troca da verdade.", "grupoExclusivo": "fragmento_1",
     "texto": r"\b(deix\w*|troc\w*|d(ei|ou))\b.{0,40}\b(entrelinha|verdade)\b",
     "reputacao": {"manipuladores": 2}, "relacoes": {"entrelinha": 2}},
    {"id": "primeiro_fragmento_quebrado", "descricao": "O primeiro fragmento do Fuso foi quebrado.", "grupoExclusivo": "fragmento_1",
     "texto": r"\b(quebr\w*|destr[uo]\w*|parti|esmag\w*)\b", "reputacao": {"manipuladores": -2}, "relacoes": {"entrelinha": -2}},
    {"id": "arauto_entrelinhas_desmentido", "descricao": "O Arauto das Entrelinhas foi superado sem ser destruído.", "inimigoSuperado": "arauto_entrelinhas"},
    {"id": "arauto_entrelinhas_destruido", "descricao": "O Arauto das Entrelinhas foi destruído.", "inimigoCaido": "arauto_entrelinhas"},
    {"id": "mentira_descoberta", "descricao": "Você descobriu que Entrelinha enganou os outros dois na Costura.", "atorRevelado": "copista",
     "relacoes": {"entrelinha": -1}},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="avesso-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: A cidade em esquadro",
    place="Cidade em Esquadro, no Avesso",
    objective=(
        "Na Cidade em Esquadro, ruas, gente e até nuvens têm ângulo reto, e quem anda torto é corrigido por réguas de luz. A Dama Esquadria guarda ali o segundo fragmento do Fuso e uma maquete do Véu em que Véspera aparece cortada ao meio. Entenda o que mais ela quer recortar. O fragmento serve de moeda com ela, se você aceitar negociar."
    ),
    beats=(
        "A Cidade em Esquadro é toda de ângulos retos: ruas, gente, árvores e até nuvens. Quem anda torto é corrigido por réguas de luz.",
        "A Dama Esquadria mostra a maquete do Véu que ela quer: cada mundo num quadrado, sem fronteira torta. Uma aprendiz de arquiteta guarda o projeto inteiro de cor e fica pálida quando alguém aponta a metade cinza de Véspera.",
        "Na maquete, Véspera está recortada em dois quadrados, e uma metade foi pintada de cinza.",
        "Diante da maquete, o Arauto do Esquadro, um gigante de réguas e compassos que corta o que não for reto, guarda o segundo pedaço do Fuso. Pode ser enfrentado, desalinhado ou convencido de que o torto também se sustenta.",
        "O protagonista decide o destino do segundo fragmento do Fuso: levar consigo, deixar com a Dama Esquadria em troca da maquete, ou quebrá-lo.",
    ),
    span="cerca de 14 turnos",
    recommended_level=18,
    final_enemy=("arauto_esquadro", "Arauto do Esquadro", 158, 21),
    final_enemy_stats=(("ataque", 12), ("dado", 12), ("qtdDados", 3), ("danoMod", 7), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("esquadroAlcancado", "A Cidade em Esquadro alcançada", "narrativo"),
        ("aprendizIdentificada", "O que a Dama Esquadria quer recortar descoberto", "narrativo"),
        ("arautoEsquadroSuperado", "Arauto do Esquadro superado", "inimigo"),
        ("destinoDoSegundoFragmento", "Destino do segundo fragmento do Fuso decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "aprendiz_arquiteta",
            "perfil": "civil",
            "nomePublico": "aprendiz de arquiteta de régua no cinto",
            "referencia": "aprendiz de arquiteta",
            "nomeReal": "aprendiz que sabe o preço do recorte",
            "identidade": "decorou o projeto da Dama Esquadria e sabe que, para cada mundo ficar num quadrado, a parte torta de cada um precisa ser cortada fora, com gente dentro",
            "segredo": "nasceu numa das partes tortas pintadas de cinza na maquete, e a família dela ainda mora lá",
            "termos": ["preco do recorte", "parte torta"],
            "locais": ["cidade", "sala da maquete", "rua reta", "torre de reguas"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "aprendizIdentificada",
            "pistas": [
                {"id": "maquete", "metodo": "investigar", "cd": 20, "peso": 2,
                 "texto": "Debaixo da maquete, as partes pintadas de cinza têm nomes de bairros e uma contagem de moradores."},
                {"id": "regua", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "A régua no cinto da aprendiz é torta de propósito, escondida numa bainha reta."},
                {"id": "casa", "metodo": "conversar", "cd": 20, "peso": 1,
                 "texto": "Perguntada de onde vem, a aprendiz aponta para uma parte cinza da maquete e não diz nada."},
                {"id": "nuvens", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "Nas bordas da cidade, pedaços de nuvem torta cortados fora, empilhados como lixo."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III na entrada da Cidade em Esquadro, no Avesso, com ruas, árvores e nuvens em ângulo reto e réguas de "
        "luz corrigindo quem anda torto. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "mentira_descoberta"}, "efeitos": (
        {"tipo": "pista", "texto": "A Dama Esquadria não sabe que foi enganada por Entrelinha: contar a ela muda a conversa."},
    )},
    {"se": {"marca": "primeiro_fragmento_trocado"}, "efeitos": (
        {"tipo": "nota", "texto": "Dom Entrelinha contou à Dama Esquadria que o protagonista viria. Ela o espera com réguas prontas."},
    )},
    {"se": {"marca": "arauto_entrelinhas_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "arauto_esquadro", "vida": 6, "ataque": 1,
         "nota": "Os Arautos sentem quando um deles cai: o Arauto do Esquadro chega mais pesado."},
    )},
    {"se": {"outraSaga": (_CICATRIZ, "confia_esquadria")}, "efeitos": (
        {"tipo": "nota", "texto": "A Dama Esquadria lembra do favor do Nó e oferece um recorte 'pequeno': só uma parte de Véspera."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "segundo_fragmento_levado", "descricao": "O segundo fragmento do Fuso foi levado por você.", "grupoExclusivo": "fragmento_2",
     "texto": r"\b(lev\w*|pego|guard\w*|fic\w* com)\b", "reputacao": {"arquitetos": -1}},
    {"id": "segundo_fragmento_trocado", "descricao": "O segundo fragmento ficou com a Dama Esquadria em troca da maquete.", "grupoExclusivo": "fragmento_2",
     "texto": r"\b(deix\w*|troc\w*|d(ei|ou))\b.{0,40}\b(esquadria|dama|maquete)\b",
     "reputacao": {"arquitetos": 2}, "relacoes": {"esquadria": 2}},
    {"id": "segundo_fragmento_quebrado", "descricao": "O segundo fragmento do Fuso foi quebrado.", "grupoExclusivo": "fragmento_2",
     "texto": r"\b(quebr\w*|destr[uo]\w*|parti|esmag\w*)\b", "reputacao": {"arquitetos": -2}, "relacoes": {"esquadria": -2}},
    {"id": "arauto_esquadro_desalinhado", "descricao": "O Arauto do Esquadro foi superado sem ser destruído.", "inimigoSuperado": "arauto_esquadro"},
    {"id": "arauto_esquadro_destruido", "descricao": "O Arauto do Esquadro foi destruído.", "inimigoCaido": "arauto_esquadro"},
    {"id": "recorte_descoberto", "descricao": "Você descobriu o preço do recorte da Dama Esquadria.", "atorRevelado": "aprendiz_arquiteta"},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="avesso-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: O banquete sem fim",
    place="Salão do Banquete sem Fim, no Avesso",
    objective=(
        "No Salão do Banquete sem Fim, os convidados comem sem parar e emagrecem a cada prato. O Senhor Fastio, anfitrião e dono do terceiro fragmento do Fuso, tem cada vez mais fome. Sente-se à mesa e entenda o que o devora por dentro. O fragmento que ele guarda não precisa sair dali inteiro."
    ),
    beats=(
        "O Salão do Banquete sem Fim é uma mesa que atravessa o Avesso inteiro. Os convidados comem sem parar, e quanto mais comem, mais magros ficam.",
        "O Senhor Fastio, sempre com fome, convida você para sentar. Um convidado antigo, que a própria fome vai comendo aos poucos, conhece o segredo do anfitrião e só fala dele em troca de um prato.",
        "Na mesa servem pedaços de mundos: um doce de Urdume, um pão do Gume, vidro do Areal. Tudo o que você salvou ou perdeu nas outras sagas está no cardápio.",
        "Na cabeceira, o Arauto da Fome, uma boca do tamanho de uma porta com dentes de agulha, guarda o terceiro pedaço do Fuso. Pode ser enfrentado, saciado ou enganado com um prato vazio.",
        "O protagonista decide o destino do terceiro fragmento do Fuso: levar consigo, deixar com o Senhor Fastio para ele comer devagar, ou quebrá-lo.",
    ),
    span="cerca de 14 a 16 turnos",
    recommended_level=19,
    final_enemy=("arauto_da_fome", "Arauto da Fome", 166, 21),
    final_enemy_stats=(("ataque", 13), ("dado", 10), ("qtdDados", 4), ("danoMod", 7), ("tipoDano", "necrotico"),
                       ("resistencias", ("necrotico", "veneno"))),
    markers=(
        ("banqueteAlcancado", "O Banquete sem Fim alcançado", "narrativo"),
        ("convidadoIdentificado", "Por que Fastio tem cada vez mais fome descoberto", "narrativo"),
        ("arautoFomeSuperado", "Arauto da Fome superado", "inimigo"),
        ("destinoDoTerceiroFragmento", "Destino do terceiro fragmento do Fuso decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "convidado",
            "perfil": "civil",
            "nomePublico": "convidado antigo de roupas largas demais",
            "referencia": "convidado antigo",
            "nomeReal": "convidado que sabe por que Fastio tem fome",
            "identidade": "sabe que o Senhor Fastio come as rupturas do Véu e que, se alguém arrematar o Véu, ele morre de fome em um dia; por isso Fastio ajuda e atrapalha ao mesmo tempo",
            "segredo": "foi o cozinheiro da noite da Costura e guarda no bolso o cardápio daquela noite, em que o prato principal era 'o primeiro rasgo'",
            "termos": ["fome de fastio", "cardapio da costura"],
            "locais": ["mesa", "cozinha", "cabeceira", "salao do banquete"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "convidadoIdentificado",
            "pistas": [
                {"id": "cardapio", "metodo": "investigar", "cd": 20, "peso": 2,
                 "texto": "No bolso do convidado, um cardápio antigo da noite da Costura: o prato principal era 'o primeiro rasgo'."},
                {"id": "roupas", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "As roupas do convidado eram de um homem gordo; ele as amarrou com barbante para não caírem."},
                {"id": "fome", "metodo": "conversar", "cd": 20, "peso": 1,
                 "texto": "O convidado diz que o anfitrião 'só come o que está rasgado' e que 'um pano inteiro mataria ele de fome'."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV na entrada do Salão do Banquete sem Fim, no Avesso, com a mesa atravessando o horizonte e os "
        "convidados comendo sem parar. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "recorte_descoberto"}, "efeitos": (
        {"tipo": "pista", "texto": "A aprendiz de arquiteta contou: o Senhor Fastio é o único dos três que perde tudo se o Véu for arrematado."},
    )},
    {"se": {"marca": "segundo_fragmento_quebrado"}, "efeitos": (
        {"tipo": "nota", "texto": "O fragmento quebrado abriu um rasgo novo no Avesso, e o Senhor Fastio está saciado e de bom humor."},
    )},
    {"se": {"marca": "arauto_esquadro_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "arauto_da_fome", "vida": 6, "ataque": 1,
         "nota": "O Arauto da Fome comeu o que sobrou do Arauto do Esquadro."},
    )},
    {"se": {"outraSaga": (_CICATRIZ, "confia_fastio")}, "efeitos": (
        {"tipo": "nota", "texto": "O Senhor Fastio lembra do favor do Nó: guarda uma cadeira para o protagonista e cobra a conta no fim."},
    )},
    {"se": {"outraSaga": (_URDUME, "muralhas_desfeitas")}, "efeitos": (
        {"tipo": "pista", "texto": "No cardápio há 'anos de Urdume, devolvidos': o Senhor Fastio não conseguiu comê-los, porque voltaram para os donos."},
    )},
)

MARCAS_ATO_4 = (
    {"id": "terceiro_fragmento_levado", "descricao": "O terceiro fragmento do Fuso foi levado por você.", "grupoExclusivo": "fragmento_3",
     "texto": r"\b(lev\w*|pego|guard\w*|fic\w* com)\b", "reputacao": {"devoradores": -1}},
    {"id": "terceiro_fragmento_trocado", "descricao": "O terceiro fragmento ficou com o Senhor Fastio.", "grupoExclusivo": "fragmento_3",
     "texto": r"\b(deix\w*|d(ei|ou))\b.{0,40}\b(fastio|senhor|ele comer)\b",
     "reputacao": {"devoradores": 2}, "relacoes": {"fastio": 2}},
    {"id": "terceiro_fragmento_quebrado", "descricao": "O terceiro fragmento do Fuso foi quebrado.", "grupoExclusivo": "fragmento_3",
     "texto": r"\b(quebr\w*|destr[uo]\w*|parti|esmag\w*)\b", "reputacao": {"devoradores": -2}, "relacoes": {"fastio": -2}},
    {"id": "arauto_fome_saciado", "descricao": "O Arauto da Fome foi superado sem ser destruído.", "inimigoSuperado": "arauto_da_fome"},
    {"id": "arauto_fome_destruido", "descricao": "O Arauto da Fome foi destruído.", "inimigoCaido": "arauto_da_fome"},
    {"id": "fome_explicada", "descricao": "Você descobriu que Fastio morre se o Véu for arrematado.", "atorRevelado": "convidado"},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="avesso-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: O plano do Arremate",
    place="Cofre dos Fundadores, sob a Guilda do Arremate",
    objective=(
        "De volta a Véspera, a Guilda do Arremate está fechada, mas há luz no porão e passos à noite. Debaixo do salão existe um cofre que não aparece em planta nenhuma. Desça até ele e leia o plano dos fundadores. Depois disso, a Guilda vai querer saber de que lado você está."
    ),
    beats=(
        "A volta do Avesso termina numa Guilda do Arremate fechada, com luz no porão. Debaixo do salão há um cofre que não aparece em nenhuma planta: o Cofre dos Fundadores.",
        "Quitéria Alinhavo espera na escada do cofre, com um livro de capa de couro no colo. Ela sabe o que os fundadores queriam e aperta o livro contra o peito quando alguém pede para ver.",
        "No cofre, retratos dos fundadores da Guilda e um bastidor do tamanho da sala, com um ponto só faltando: o arremate. Um nó desenhado em cada contrato da Guilda era uma linha do plano.",
        "Na porta do bastidor, a Balança de Aferição Desperta, a balança do balcão crescida e armada, pesa quem chega e ataca quem pesa 'demais'. Pode ser enfrentada, enganada com um peso falso ou convencida a pesar de novo.",
        "O protagonista decide o destino do plano do Arremate: impedir o Conselho, apoiar o arremate do Véu, ou negociar um meio-termo com a Guilda.",
    ),
    span="cerca de 14 a 16 turnos",
    recommended_level=19,
    final_enemy=("balanca_desperta", "Balança de Aferição Desperta", 172, 21),
    final_enemy_stats=(("ataque", 13), ("dado", 12), ("qtdDados", 3), ("danoMod", 8), ("tipoDano", "contundente"),
                       ("resistencias", ("contundente", "psiquico"))),
    markers=(
        ("cofreAlcancado", "O Cofre dos Fundadores alcançado", "narrativo"),
        ("planoDoArremateDescoberto", "O plano do Conselho do Arremate descoberto", "narrativo"),
        ("balancaSuperada", "Balança de Aferição Desperta superada", "inimigo"),
        ("destinoDoArremate", "Destino do plano do Arremate decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "total")),
    atores=(
        {
            "id": "quiteria",
            "perfil": "comerciante",
            "nomePublico": "Quitéria Alinhavo",
            "referencia": "Quitéria",
            "nomeReal": "Quitéria, que leu o livro do Conselho",
            "identidade": "achou o livro do Conselho do Arremate e sabe que a Guilda foi fundada para fechar o Véu para sempre; escondeu porque ama a Guilda e acha que o plano pode estar certo",
            "segredo": "o livro do Conselho tem o nome dela na última página, como a 'mão que dá o arremate', escrito antes de ela nascer",
            "termos": ["livro do conselho", "mao do arremate"],
            "locais": ["cofre", "escada do cofre", "bastidor", "porao da guilda"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "planoDoArremateDescoberto",
            "pistas": [
                {"id": "nome", "metodo": "investigar", "cd": 20, "peso": 2,
                 "texto": "Na última página do livro de couro, com tinta de gerações atrás: 'a mão que dá o arremate: Quitéria Alinhavo'."},
                {"id": "contratos", "metodo": "arredores", "cd": 19, "peso": 1,
                 "texto": "No bastidor do cofre, cada contrato da Guilda pregado é um ponto, e só falta um no meio."},
                {"id": "olhos", "metodo": "observar", "cd": 19, "peso": 1,
                 "texto": "Quitéria aperta o livro contra o peito como quem segura uma criança e não olha para o bastidor."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V na Guilda do Arremate fechada, à noite, com luz no porão e Quitéria Alinhavo sentada na escada do "
        "Cofre dos Fundadores. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "fome_explicada"}, "efeitos": (
        {"tipo": "pista", "texto": "Se o Véu for arrematado, o Senhor Fastio morre de fome em um dia, e com ele tudo o que come as rupturas."},
    )},
    {"se": {"marca": "escrivao_desmascarado"}, "efeitos": (
        {"tipo": "pista", "texto": "O escrivão desmascarado contou a senha do cofre: 'o último ponto é o primeiro'."},
    )},
    {"se": {"marca": "terceiro_fragmento_trocado"}, "efeitos": (
        {"tipo": "elenco", "id": "fastio", "nota": "subiu do Avesso atrás do protagonista para cobrar: não quer o Véu fechado"},
    )},
    {"se": {"marca": "arauto_fome_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "balanca_desperta", "vida": 6, "ataque": 1,
         "nota": "A Balança pesou os Arautos destruídos e ficou mais pesada."},
    )},
    {"se": {"relacao": ("tacito", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "tacito", "nota": "desceu ao cofre com o protagonista: reconhece a letra dos fundadores, é a mesma dos bilhetes de 'A.'"},
    )},
)

MARCAS_ATO_5 = (
    {"id": "arremate_impedido", "descricao": "Você impediu o plano do Conselho do Arremate.", "grupoExclusivo": "arremate",
     "texto": r"\b(imped\w*|par\w* o plano|sabot\w*|quebr\w* o bastidor)\b",
     "reputacao": {"guilda": -1, "devoradores": 1}, "relacoes": {"quiteria": 1}},
    {"id": "arremate_apoiado", "descricao": "Você apoiou o arremate do Véu.", "grupoExclusivo": "arremate",
     "texto": r"\b(apoi\w*|ajud\w*|aceit\w*)\b.{0,40}\b(arremate|conselho|guilda|plano)\b",
     "reputacao": {"guilda": 2, "devoradores": -2}, "relacoes": {"quiteria": 2, "fastio": -3}},
    {"id": "arremate_negociado", "descricao": "Você negociou um meio-termo com a Guilda.", "grupoExclusivo": "arremate",
     "texto": r"\b(negoci\w*|acordo|meio-termo|meio termo|tregua)\b",
     "reputacao": {"guilda": 1}, "relacoes": {"quiteria": 2}},
    {"id": "balanca_repesou", "descricao": "A Balança de Aferição Desperta foi superada sem ser destruída.", "inimigoSuperado": "balanca_desperta"},
    {"id": "balanca_quebrada", "descricao": "A Balança de Aferição Desperta foi destruída.", "inimigoCaido": "balanca_desperta",
     "reputacao": {"guilda": -1}},
    {"id": "quiteria_aliada", "descricao": "Quitéria Alinhavo ficou ao seu lado.", "elencoAcompanha": "quiteria",
     "relacoes": {"quiteria": 1}},
    {"id": "livro_do_conselho_lido", "descricao": "Quitéria mostrou o livro do Conselho com o nome dela.", "atorRevelado": "quiteria"},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="avesso-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: A Costura",
    place="O Nó Primordial, no fundo do Poço do Avesso",
    objective=(
        "O Fuso Sem-Fim voltou ao Nó Primordial, no fundo do Poço do Avesso, e a Costura acordou para impedir qualquer mão de mexer nele. Desça as escadas onde a Saga da Cicatriz terminou e chegue ao Fuso. O Véu só aceita uma decisão, e quem a toma é você."
    ),
    beats=(
        "A descida leva de novo ao fundo do Poço do Avesso, onde a Saga da Cicatriz terminou. O Nó Primordial está lá, maior, e o Fuso Sem-Fim, inteiro ou em pedaços, gira sozinho no meio dele.",
        "Tudo o que você fez, em todas as sagas, volta aqui: Urdume, o Gume, o Areal, as eras de Véspera e os três emissários. Quem foi salvo e quem foi perdido desce as mesmas escadas.",
        "A Costura Viva acorda: uma figura de linha com os três rostos dos que a fizeram, Entrelinha, Esquadria e Fastio, falando ao mesmo tempo. Ela pode ser enfrentada, convencida a se deixar mexer ou contida, e fica mais forte a cada fragmento e a cada Arauto que caiu em violência.",
        "O Véu só aceita uma decisão. A vitória cobra um preço de qualquer jeito: descosturar mistura os mundos; arrematar separa todos para sempre; recoser com folga exige um guardião do Fuso.",
        "Ao encerrar o ato, narre a cena final: a página em branco de Anacronte se enche sozinha com o nome do protagonista e com uma única frase, na letra dele mesmo: 'Desta vez, ninguém chegou tarde.'",
    ),
    span="cerca de 16 a 20 turnos",
    recommended_level=20,
    final_enemy=("costura_viva", "A Costura Viva", 190, 22),
    final_enemy_stats=(("ataque", 14), ("dado", 12), ("qtdDados", 4), ("danoMod", 8), ("tipoDano", "psiquico"),
                       ("resistencias", ("psiquico", "necrotico", "cortante"))),
    markers=(
        ("noFinalAlcancado", "O Nó Primordial alcançado de novo", "narrativo"),
        ("costuraSuperada", "A Costura Viva superada", "inimigo"),
        ("destinoDoVeu", "Destino do Véu e do Fuso decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=(
        "Abra o Ato VI na descida ao fundo do Poço do Avesso, com o Nó Primordial maior do que antes e o Fuso Sem-Fim "
        "girando sozinho no meio dele. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "A Costura Viva fica mais forte: "
ENTRADA_ATO_6 = (
    {"se": {"marca": "arauto_entrelinhas_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "costura_viva", "vida": 5, "ataque": 1, "nota": _ESCALA + "o Arauto das Entrelinhas destruído voltou para ela."},)},
    {"se": {"marca": "arauto_esquadro_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "costura_viva", "vida": 5, "ataque": 0, "nota": _ESCALA + "o Arauto do Esquadro destruído voltou para ela."},)},
    {"se": {"marca": "arauto_fome_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "costura_viva", "vida": 5, "ataque": 1, "nota": _ESCALA + "o Arauto da Fome destruído voltou para ela."},)},
    {"se": {"marca": "arremate_apoiado"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "costura_viva", "vida": 6, "ataque": 1, "nota": _ESCALA + "o Conselho do Arremate já começou o último ponto."},)},
    {"se": {"outraSaga": (_ERAS, "fios_com_anacronte")}, "efeitos": (
        {"tipo": "escalar", "inimigo": "costura_viva", "vida": 6, "ataque": 0,
         "nota": _ESCALA + "Anacronte, com os Fios-Mestres, reescreveu um pedaço dela."},)},
    {"se": {"outraSaga": (_CICATRIZ, "no_entregue")}, "efeitos": (
        {"tipo": "nota", "texto": "O Nó foi entregue a um dos visitantes na Cicatriz: esse visitante está no Nó e fala primeiro, antes da Costura acordar."},
    )},
    # Poupar muda o final: com os três Arautos poupados e sem apoio ao arremate, a Costura aceita conversar.
    {"se": {"todas": ({"marca": "arauto_entrelinhas_desmentido"}, {"marca": "arauto_esquadro_desalinhado"},
                      {"marca": "arauto_fome_saciado"}, {"nenhuma": ({"marca": "arremate_apoiado"},)})}, "efeitos": (
        {"tipo": "nota", "texto": "Os três Arautos foram poupados: a Costura Viva reconhece quem não rasgou nada e aceita ser mexida sem luta (Persuasão)."},
        {"tipo": "pista", "texto": "Os três rostos da Costura discordam entre si: falar com um de cada vez a desfaz mais do que qualquer golpe."},
    )},
    {"se": {"marca": "quiteria_aliada"}, "efeitos": (
        {"tipo": "elenco", "id": "quiteria", "nota": "desceu com o livro do Conselho para rasgar a última página na frente da Costura"},
    )},
    {"se": {"relacao": ("tacito", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "tacito", "nota": "desceu ao Nó com a página de Anacronte: ele sabe o que viraria, e escolheu vir"},
    )},
    {"se": {"outraSaga": (_FERRUGEM, "coroa_quebrada")}, "efeitos": (
        {"tipo": "nota", "texto": "Do Gume, Cosme Arnela mandou o que sobrou da Companhia do Fio Rubro: eles seguram a escada do Poço."},
    )},
    {"se": {"outraSaga": (_AREAL, "ciro_salvo")}, "efeitos": (
        {"tipo": "nota", "texto": "Do Areal, Ciro mandou Ilda com um vidro de areia lenta: no Nó, ele dá ao protagonista um instante a mais para decidir."},
    )},
)

MARCAS_ATO_6 = (
    {"id": "veu_descosturado", "descricao": "O Véu foi descosturado: os mundos ficaram livres e se misturam.", "grupoExclusivo": "veu",
     "texto": r"\b(descostur\w*|solt\w* (o veu|os mundos)|liber\w* os mundos|desfa\w* a costura)\b",
     "reputacao": {"devoradores": 2, "guilda": -2, "arquitetos": -2}},
    {"id": "veu_arrematado", "descricao": "O Véu foi arrematado: cada mundo ficou sozinho para sempre.", "grupoExclusivo": "veu",
     "texto": r"\b(arremat\w*|fech\w* o veu|fech\w* para sempre|ultimo ponto)\b",
     "reputacao": {"guilda": 3, "devoradores": -3, "manipuladores": -2}, "relacoes": {"fastio": -3}},
    {"id": "veu_recosido_com_folga", "descricao": "O Véu foi recosido com folga: as travessias continuam, só com consentimento.", "grupoExclusivo": "veu",
     "texto": r"\b(recos\w*|folga|consentimento|guardi\w* do fuso|costur\w* de novo)\b",
     "reputacao": {"guilda": 1, "manipuladores": 1, "arquitetos": 1, "devoradores": 1}, "relacoes": {"quiteria": 1, "tacito": 1}},
    {"id": "costura_convencida", "descricao": "A Costura Viva foi superada sem ser destruída.", "inimigoSuperado": "costura_viva"},
    {"id": "costura_destruida", "descricao": "A Costura Viva foi destruída.", "inimigoCaido": "costura_viva"},
)

AVESSO = Saga(
    id=SAGA_ID,
    arco_origem=("A35", "J00"),
    titulo=_TITULO,
    genero="Fantasia cósmica e decisão final",
    premissa=(
        "Anacronte deixou uma página em branco: a Costura foi feita por três, e ele só chegou tarde. Na mesma noite, uma "
        "coisa sobe do Avesso e para diante da Guilda do Arremate. Lá embaixo, num reino em ruína, os três que fizeram a "
        "Costura guardam os pedaços do Fuso Sem-Fim, e aqui em cima a Guilda esconde por que foi fundada. No fim, só "
        "você decide o que fazer com o Véu."
    ),
    lore=LORE,
    atos=(
        Ato(1, "O primeiro Arauto", "Abrir o fim do arco em casa.",
            "Uma coisa sobe do Avesso e para diante da Guilda, e a Balança de Aferição treme sozinha.",
            "Os Arautos do Avesso sobem quando o Fuso se mexe, e alguém na Guilda já esperava por eles.",
            "A Guilda do Arremate fecha o balcão por uma noite, pela primeira vez.",
            ATO_1, marcas=MARCAS_ATO_1, entrada=ENTRADA_ATO_1, elenco=("quiteria", "tacito")),
        Ato(2, "A corte das Entrelinhas", "Descer ao Avesso e achar a mentira.",
            "Sob Véspera há um reino em ruína, e a primeira cidade é feita de cartas dobradas.",
            "Dom Entrelinha enganou os outros dois: disse que a Costura fecharia o Véu, e ela o abriu.",
            "Segredos antigos começam a aparecer escritos nas paredes de Véspera.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2, elenco=("entrelinha",)),
        Ato(3, "A cidade em esquadro", "Ver o que os Arquitetos fariam.",
            "No Avesso, uma cidade de ângulos retos corrige quem anda torto.",
            "A Dama Esquadria quer cada mundo num quadrado, e cortaria fora as partes tortas com gente dentro.",
            "As fronteiras dos mapas da Ordem amanhecem retas, e ninguém sabe quem as redesenhou.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3, elenco=("esquadria",)),
        Ato(4, "O banquete sem fim", "Ver o que os Devoradores perderiam.",
            "No Avesso, um banquete atravessa o horizonte, e quanto mais se come, mais fome se tem.",
            "O Senhor Fastio come as rupturas e morreria de fome com o Véu fechado.",
            "As masmorras de Véspera ficam mais famintas, e os contratos da Guilda dobram.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4, elenco=("fastio",)),
        Ato(5, "O plano do Arremate", "Revelar a organização por trás da porta de casa.",
            "A Guilda do Arremate se mexe sozinha à noite, e há luz no porão.",
            "A Guilda foi fundada para dar o último ponto da Costura e fechar o Véu para sempre.",
            "O balcão da Guilda reabre, mas a Balança de Aferição pesa diferente.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5),
        Ato(6, "A Costura", "Clímax e fim do arco do 'A.'.",
            "No fundo do Poço do Avesso, a própria Costura acorda para impedir qualquer mão.",
            "A Costura foi feita por três, mentida por um, e só quem juntou o Fuso escolhe o destino do Véu.",
            "O Multiverso sente o destino do Véu, e a página de Anacronte se enche com o seu nome.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="S",
)
