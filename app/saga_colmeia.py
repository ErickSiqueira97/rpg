"""Saga 2 — A Colmeia de Bronze (Metrônomo). Fase 1 do plano de conteúdo.

Fontes misturadas (só esqueleto e tropos, docs/referencias): a colônia que aprende com quem devora,
o reino de insetos sob a terra com um selo quebrado e "poupar muda o final". Não há rainha nem rei:
quem dá corda no enxame é um relógio antigo, o Mecanismo-Mãe. O enxame aprende ofícios, não força.

Regra que atravessa a saga (app/engine/sagas_motor.py): cada tipo de dano que o herói usa contra o
enxame vira resistência dos insetos no ato seguinte (``contadores.enxameAprendeu``). Quem vence sem
lutar não ensina nada. No Ato VI, a Herdeira fica mais forte a cada marca de violência.
"""

from __future__ import annotations

from app.missions import MissionScript
from app.saga_base import Ato, Saga

SAGA_ID = "colmeia-de-bronze"

LORE = """BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.

- O Metrônomo é um mundo de engrenagens em que o tempo é racionado: a Casa das Horas decide quantas horas cada bairro tem por dia. A cidade de baixo, o Fundo das Engrenagens, recebe as horas que sobram.
- O Mecanismo-Mãe é um relógio antigo, do tamanho de um bairro, enterrado sob o Selo do Compasso. A Casa das Horas o construiu há gerações para racionar o tempo. Os insetos de bronze são os ponteiros soltos dele: peças que ganharam vontade quando o Selo rachou.
- O enxame aprende o ofício de tudo o que consome (ferramentas, máquinas, sinos). Ele não sabe ferir até alguém ensinar: cada golpe que leva vira lição. Um enxame tratado com paciência aprende a consertar, não a lutar.
- Pêndula, a herdeira, nasceu quando o enxame devorou a caixinha de música da filha de Ambrósio Escapo, morta numa falta de horas da Casa. Por isso ela cantarola a melodia da menina e volta à oficina de Ambrósio à noite, para aprender relojoaria com ele.
- Ambrósio Escapo é mudo porque pagou uma dívida de horas à Casa com a própria voz. Ele sabe o que o enxame é e nunca contou.
- O Intendente Aurélio Corda sabe do Mecanismo-Mãe e quer pará-lo de vez com a Ordem de Parar, mesmo que isso congele a cidade de baixo com gente dentro. Para ele, perder um bairro é aceitável.
- Brígida Lima, chefe dos Limadores, odeia o enxame porque perdeu a oficina para ele, mas não aceita matar gente da cidade de baixo.
- O enxame pode ser destruído, entregue à Casa como ferramenta ou deixado com Pêndula como um povo. Nenhum caminho é limpo: sem o Mecanismo, a cidade de baixo perde o pouco tempo que tem.
"""

ELENCO = (
    ("ambrosio", {"nome": "Ambrósio Escapo", "papel": "relojoeiro mudo do Fundo das Engrenagens", "grupo": "neutro"}),
    ("pendula", {"nome": "Pêndula", "papel": "herdeira do enxame de bronze", "grupo": "colmeia"}),
    ("aurelio", {"nome": "Aurélio Corda", "papel": "intendente da Casa das Horas", "grupo": "casa_das_horas"}),
    ("brigida", {"nome": "Brígida Lima", "papel": "chefe dos Limadores", "grupo": "limadores"}),
)

GRUPOS = (
    ("casa_das_horas", "Casa das Horas"),
    ("limadores", "Limadores"),
    ("colmeia", "a Colmeia"),
)

_TITULO = "A Colmeia de Bronze"

# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="colmeia-ato-1",
    kind="saga",
    title=f"{_TITULO} · Ato 1: As ferramentas que somem",
    place="Oficina do Escapo, no Fundo das Engrenagens",
    objective=(
        "Limas, pinças e molas somem toda noite da oficina de Ambrósio Escapo, de porta trancada, e o relojoeiro mudo não pode contar o que viu. O aprendiz jura que é rato. Passe a noite ali e escute as calhas."
    ),
    beats=(
        "Você chega à oficina de Ambrósio Escapo, um relojoeiro mudo do Fundo das Engrenagens, a cidade de baixo do Metrônomo. Ambrósio escreve num quadro: limas, pinças e molas somem toda noite, e a porta continua trancada.",
        "Na oficina há marcas pequenas de mordida no metal, como se alguém tivesse provado as ferramentas antes de levar. O aprendiz Tobias diz que deve ser rato. Ambrósio apaga o quadro quando Tobias chega.",
        "À noite, um zumbido de bronze passa pelas calhas. Insetos do tamanho de um polegar carregam uma mola pelo telhado. Eles param diante de um relógio quebrado e, em minutos, o consertam.",
        "Tobias, o aprendiz, varre a bancada antes que alguém chegue perto dela e fica sempre entre a visita e o canto de baixo. Seguir o zumbido leva a uma grade no chão do beco, que desce para o fundo da cidade.",
        "O protagonista decide o destino do aprendiz: expor Tobias a Ambrósio, protegê-lo e guardar o segredo, ou entregá-lo à Casa das Horas.",
    ),
    span="cerca de 8 a 10 turnos",
    recommended_level=1,
    markers=(
        ("ferramentasRastreadas", "Rastro das ferramentas seguido", "narrativo"),
        ("aprendizIdentificado", "Quem entrega as peças descoberto", "narrativo"),
        ("destinoDoAprendiz", "Destino do aprendiz decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "tobias",
            "perfil": "civil",
            "nomePublico": "Tobias, o aprendiz",
            "referencia": "Tobias",
            "nomeReal": "Tobias, que troca peças com o enxame",
            "identidade": "deixa ferramentas de Ambrósio na grade do beco toda noite; em troca, os insetos consertam o relógio da mãe dele, que a Casa das Horas mandou parar",
            "segredo": "guarda debaixo da bancada um relógio de pulso consertado por mãos que não são humanas",
            "termos": ["entrega as pecas", "troca com o enxame"],
            "locais": ["oficina", "deposito", "beco", "grade"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "aprendizIdentificado",
            "pistas": [
                {"id": "bolso", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Os bolsos do avental de Tobias estão furados por dentro, como se algo pequeno tivesse roído o pano para sair."},
                {"id": "relogio", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "Debaixo da bancada de Tobias há um relógio de pulso consertado com soldas finas demais para qualquer mão."},
                {"id": "mae", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Perguntado sobre a família, Tobias conta que a Casa das Horas parou o relógio da mãe dele e muda de assunto."},
                {"id": "grade", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Na grade do beco há uma lima de Ambrósio deixada com cuidado, embrulhada num pano, como uma oferta."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato I na oficina de Ambrósio Escapo, no Fundo das Engrenagens do Metrônomo. Mostre o quadro em que ele "
        "escreve, porque não fala, e o pedido: descobrir quem leva as ferramentas. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

MARCAS_ATO_1 = (
    {"id": "aprendiz_exposto", "descricao": "Tobias foi exposto como quem entrega peças ao enxame.", "grupoExclusivo": "aprendiz",
     "texto": r"\b(expo\w*|denunci\w*|cont\w*|revel\w*|mostr\w*)\b.{0,40}\b(ambrosio|mestre|relojoeiro)\b",
     "relacoes": {"ambrosio": 1}, "reputacao": {"colmeia": -1}},
    {"id": "aprendiz_entregue", "descricao": "Tobias foi entregue à Casa das Horas.", "grupoExclusivo": "aprendiz",
     "texto": r"\b(entreg\w*|lev\w*)\b.{0,40}\b(casa das horas|intendente|aurelio|guarda)\b",
     "reputacao": {"casa_das_horas": 1, "colmeia": -1}, "relacoes": {"ambrosio": -1}},
    {"id": "aprendiz_protegido", "descricao": "Você protegeu Tobias e guardou o segredo.", "grupoExclusivo": "aprendiz",
     "texto": r"\b(proteg\w*|acobert\w*|perdo\w*|guard\w* (o )?segredo|nao cont\w*|deix\w*)\b",
     "reputacao": {"colmeia": 1}},
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="colmeia-ato-2",
    kind="saga",
    title=f"{_TITULO} · Ato 2: O Fundo das Engrenagens",
    place="Fundo das Engrenagens, sob a cidade do Metrônomo",
    objective=(
        "Sob a grade do beco, o Fundo desce em degraus de engrenagens paradas, e os Limadores querem o ninho do enxame limado até virar pó. Os insetos só atacam quem corre. Desça devagar até a câmara dos sinos."
    ),
    beats=(
        "Sob a grade, o Fundo das Engrenagens desce em degraus de engrenagens paradas. Cada uma marca uma hora que a cidade de baixo perdeu. Os Limadores, caçadores de insetos de bronze, montaram um posto na descida.",
        "Brígida Lima, chefe dos Limadores, quer o ninho achado e limado até virar pó. Uma batedora dos Limadores parece saber mais do que diz e, quando os insetos passam perto, olha primeiro para as mãos de quem está ao lado.",
        "No caminho, os insetos não atacam quem anda devagar: só quem corre ou bate. Um corredor inteiro foi consertado por eles e funciona melhor do que a cidade de cima.",
        "Diante da câmara dos sinos, o Zangão Afinador, um inseto do tamanho de um cão que aprendeu a afinar sinos, guarda a passagem e usa o som como arma. Pode ser enfrentado, acalmado com um sino afinado ou contornado.",
        "Além do Zangão, o protagonista encontra o mapa do ninho, riscado em latão pelos próprios insetos. Ele decide o destino do mapa: entregar à Casa das Horas, aos Limadores, guardar ou destruir.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=2,
    final_enemy=("zangao_afinador", "Zangão Afinador", 18, 13),
    markers=(
        ("descidaFeita", "Descida ao Fundo das Engrenagens feita", "narrativo"),
        ("batedoraIdentificada", "O que a batedora esconde descoberto", "narrativo"),
        ("zangaoSuperado", "Zangão Afinador superado", "inimigo"),
        ("destinoDoMapa", "Destino do mapa do ninho decidido", "final"),
    ),
    marcos_extras=(
        ("descidaFeita", {"pericia": "atletismo"}),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "batedora",
            "perfil": "guarda",
            "nomePublico": "Batedora dos Limadores",
            "referencia": "batedora dos Limadores",
            "nomeReal": "batedora que já achou o ninho",
            "identidade": "já achou o ninho há uma semana e não contou a Brígida: o irmão dela trabalha no ninho como 'consertado', um homem a quem o enxame devolveu a mão que uma engrenagem tinha esmagado",
            "segredo": "a mão do irmão dela é de bronze e se mexe sozinha",
            "termos": ["ja achou o ninho", "irmao no ninho"],
            "locais": ["posto", "descida", "trilha", "corredor"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "batedoraIdentificada",
            "pistas": [
                {"id": "botas", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "As botas da batedora têm pó de latão dos corredores mais fundos, onde nenhum Limador diz ter ido."},
                {"id": "desenho", "metodo": "investigar", "cd": 13, "peso": 1,
                 "texto": "No caderno da batedora, um desenho de uma mão de bronze, com o nome de um homem embaixo."},
                {"id": "pausa", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Quando Brígida fala em limar o ninho inteiro, a batedora aperta o cabo da lima até os dedos ficarem brancos."},
            ],
        },
    ),
    objetos=(
        {"id": "mapa_ninho", "nome": "mapa do ninho", "termos": ["mapa", "mapa do ninho"], "local": "câmara dos sinos", "portador": ""},
    ),
    abertura=(
        "Abra o Ato II na grade do beco, descendo para o Fundo das Engrenagens. Mostre o posto dos Limadores e Brígida "
        "Lima. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "aprendiz_protegido"}, "efeitos": (
        {"tipo": "pista", "texto": "Tobias contou o caminho que os insetos usam: eles nunca atacam quem anda devagar e de mãos abertas."},
    )},
    {"se": {"marca": "aprendiz_exposto"}, "efeitos": (
        {"tipo": "pista", "texto": "Ambrósio desenhou no quadro uma engrenagem com um sino no meio: o caminho passa por uma câmara de sinos."},
    )},
    {"se": {"marca": "aprendiz_entregue"}, "efeitos": (
        {"tipo": "nota", "texto": "A Casa das Horas soube do enxame pelo protagonista e mandou guardas atrás: eles fazem barulho e assustam os insetos."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "zangao_poupado", "descricao": "O Zangão Afinador foi superado sem ser destruído.", "inimigoSuperado": "zangao_afinador",
     "reputacao": {"colmeia": 1}},
    {"id": "zangao_destruido", "descricao": "O Zangão Afinador foi destruído.", "inimigoCaido": "zangao_afinador",
     "reputacao": {"limadores": 1, "colmeia": -1}},
    {"id": "mapa_com_casa", "descricao": "O mapa do ninho foi entregue à Casa das Horas.", "grupoExclusivo": "mapa",
     "objeto": ("mapa_ninho", ("Aurélio Corda",)), "texto": r"\b(entreg\w*|lev\w*)\b.{0,40}\b(casa das horas|aurelio|intendente)\b",
     "reputacao": {"casa_das_horas": 1}, "relacoes": {"aurelio": 1}},
    {"id": "mapa_com_limadores", "descricao": "O mapa do ninho foi entregue aos Limadores.", "grupoExclusivo": "mapa",
     "objeto": ("mapa_ninho", ("Brígida Lima",)), "texto": r"\b(entreg\w*|d(ei|ou))\b.{0,40}\b(limador\w*|brigida)\b",
     "reputacao": {"limadores": 1, "colmeia": -1}, "relacoes": {"brigida": 1}},
    {"id": "mapa_destruido", "descricao": "O mapa do ninho foi destruído.", "grupoExclusivo": "mapa",
     "texto": r"\b(destr[uo]\w*|queim\w*|derret\w*|quebr\w*)\b", "reputacao": {"colmeia": 1}, "relacoes": {"brigida": -1}},
    {"id": "mapa_com_protagonista", "descricao": "Você guardou o mapa do ninho.", "grupoExclusivo": "mapa",
     "objeto": ("mapa_ninho", ("protagonista",)), "texto": r"\b(guard\w*|fic\w* com|lev\w* comigo)\b"},
    {"id": "batedora_exposta", "descricao": "O segredo da batedora foi descoberto.", "atorRevelado": "batedora"},
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="colmeia-ato-3",
    kind="saga",
    title=f"{_TITULO} · Ato 3: O enxame aprende",
    place="Rua das Fundições, no Fundo das Engrenagens",
    objective=(
        "Na Rua das Fundições, o enxame já não conserta: derrete portões e repete os golpes de quem o enfrentou. Ache quem continua dando metal aos insetos. O forno da fundição maior nunca apaga."
    ),
    beats=(
        "Na Rua das Fundições, os insetos de bronze já não consertam: derretem portões, soldam fechaduras e copiam os golpes de quem os enfrentou antes.",
        "Os fundidores culpam os Limadores; os Limadores culpam a Casa das Horas. Um mestre fundidor parece saber demais sobre o que os insetos querem e, quando alguém fala da Casa das Horas, apalpa o bolso do avental onde guarda papéis.",
        "Os moradores contam que o enxame só ficou violento depois que alguém começou a lutar com ele. As marcas nas paredes repetem cortes, queimaduras e pancadas que eles levaram.",
        "Na fundição maior, o Soldado de Mil Ofícios, um amontoado de insetos que luta com tudo o que o enxame aprendeu, guarda o forno. Pode ser enfrentado, enganado com um ofício que ele não conhece ou acalmado.",
        "O protagonista decide o destino da fundição: fechar o forno que alimenta o enxame, entregar o fundidor aos Limadores ou deixar que ele siga, em troca de saber para onde o metal vai.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=3,
    final_enemy=("soldado_mil_oficios", "Soldado de Mil Ofícios", 26, 13),
    markers=(
        ("ataquesInvestigados", "Ataques às fundições investigados", "narrativo"),
        ("fundidorIdentificado", "Quem alimenta o enxame descoberto", "narrativo"),
        ("soldadoSuperado", "Soldado de Mil Ofícios superado", "inimigo"),
        ("destinoDaFundicao", "Destino da fundição decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "fundidor",
            "perfil": "comerciante",
            "nomePublico": "Mestre fundidor de barba chamuscada",
            "referencia": "mestre fundidor",
            "nomeReal": "fundidor que alimenta o enxame de propósito",
            "identidade": "joga metal no forno para o enxame comer porque a Casa das Horas lhe paga por cada inseto que vira ferramenta",
            "segredo": "tem recibos da Casa das Horas, assinados pelo escrivão do Intendente, pagando por 'ponteiros recolhidos'",
            "termos": ["alimenta o enxame", "pago pela casa"],
            "locais": ["fundicao", "forno", "rua das fundicoes"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "fundidorIdentificado",
            "pistas": [
                {"id": "recibos", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "Atrás do forno, recibos da Casa das Horas pagam por 'ponteiros recolhidos', com a assinatura do escrivão do Intendente."},
                {"id": "forno", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "O forno do fundidor fica aceso à noite, com a porta aberta, quando nenhuma peça está sendo fundida."},
                {"id": "medo", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "O fundidor jura que odeia os insetos, mas sabe dizer o que cada um deles já aprendeu."},
                {"id": "trilha", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Uma trilha de limalha brilhante vai da porta do fundidor até uma grade no chão."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III na Rua das Fundições, com um portão recém-derretido e fundidores discutindo com Limadores. "
        "Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "zangao_poupado"}, "efeitos": (
        {"tipo": "pista", "texto": "O Zangão Afinador, poupado, afina os sinos da rua toda vez que o enxame vai atacar: dá para ouvir o aviso."},
    )},
    {"se": {"marca": "zangao_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "soldado_mil_oficios", "vida": 4, "ataque": 0,
         "nota": "O enxame lembra do Zangão destruído: o Soldado de Mil Ofícios chega mais inteiro e mais pesado."},
    )},
    {"se": {"marca": "mapa_com_casa"}, "efeitos": (
        {"tipo": "elenco", "id": "aurelio", "nota": "veio em pessoa às fundições com o mapa do ninho debaixo do braço"},
    )},
    {"se": {"marca": "mapa_com_limadores"}, "efeitos": (
        {"tipo": "elenco", "id": "brigida", "nota": "já mandou Limadores para a rua e confia no protagonista"},
    )},
    {"se": {"marca": "mapa_com_protagonista"}, "efeitos": (
        {"tipo": "pista", "texto": "No mapa do ninho, a Rua das Fundições está marcada com um forno e um sinal de 'comida'."},
    )},
)

MARCAS_ATO_3 = (
    {"id": "fundicao_fechada", "descricao": "O forno que alimentava o enxame foi fechado.", "grupoExclusivo": "fundicao",
     "texto": r"\b(fech\w*|apag\w*|lacr\w*|tranc\w*|desmont\w*)\b", "reputacao": {"limadores": 1}},
    {"id": "fundidor_entregue", "descricao": "O fundidor foi entregue aos Limadores.", "grupoExclusivo": "fundicao",
     "texto": r"\b(entreg\w*|lev\w*)\b.{0,40}\b(limador\w*|brigida)\b", "reputacao": {"limadores": 1, "casa_das_horas": -1},
     "relacoes": {"brigida": 1}},
    {"id": "fundidor_poupado", "descricao": "O fundidor seguiu livre, em troca de saber para onde vai o metal.", "grupoExclusivo": "fundicao",
     "texto": r"\b(deix\w*|poup\w*|solt\w*|acordo|troca)\b", "reputacao": {"colmeia": 1}},
    {"id": "soldado_poupado", "descricao": "O Soldado de Mil Ofícios foi superado sem ser destruído.", "inimigoSuperado": "soldado_mil_oficios"},
    {"id": "soldado_destruido", "descricao": "O Soldado de Mil Ofícios foi destruído.", "inimigoCaido": "soldado_mil_oficios",
     "reputacao": {"colmeia": -1}},
    {"id": "fundidor_exposto", "descricao": "O fundidor foi desmascarado: a Casa das Horas paga pelos insetos.",
     "atorRevelado": "fundidor", "reputacao": {"casa_das_horas": -1}},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="colmeia-ato-4",
    kind="saga",
    title=f"{_TITULO} · Ato 4: O Favo de Bronze",
    place="O Favo de Bronze, dentro da colônia",
    objective=(
        "No Favo de Bronze, do tamanho de uma catedral, o enxame se move no ritmo de uma caixinha de música. Atravesse o Favo atrás de quem cantarola. Os moradores que o enxame consertou não querem sair."
    ),
    beats=(
        "O Favo de Bronze é uma colmeia de engrenagens do tamanho de uma catedral. Os insetos fazem ali tudo o que aprenderam: relógios, ferramentas, brinquedos e armas.",
        "Uma melodia de caixinha de música atravessa o Favo inteiro, e o enxame se move no ritmo dela. Uma figura de capa que cantarola anda entre os insetos sem ser tocada e, de vez em quando, gira entre os dedos uma chave pequena, como quem dá corda.",
        "Há gente no Favo: moradores do Fundo que o enxame 'consertou', com mãos e joelhos de bronze. Eles não são prisioneiros e não querem sair.",
        "Na entrada do coração do Favo, o Guarda do Favo, um muro de insetos com a forma de um homem, barra a passagem. Pode ser enfrentado, convencido pela herdeira ou contornado pelos corredores dos consertados.",
        "Diante da herdeira, o protagonista decide o destino do encontro: ouvir o que ela quer, fazer uma promessa, prendê-la ou atacá-la.",
    ),
    span="cerca de 12 turnos",
    recommended_level=4,
    final_enemy=("guarda_favo", "Guarda do Favo", 30, 14),
    markers=(
        ("favoAlcancado", "O Favo de Bronze alcançado", "narrativo"),
        ("herdeiraIdentificada", "Quem guia o enxame descoberto", "narrativo"),
        ("guardaSuperado", "Guarda do Favo superado", "inimigo"),
        ("destinoDoEncontro", "Destino do encontro com a herdeira decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "pendula",
            "perfil": "civil",
            "nomePublico": "Figura de capa que cantarola",
            "referencia": "figura de capa",
            "nomeReal": "Pêndula, a herdeira do enxame",
            "identidade": "nasceu do enxame quando ele devorou a caixinha de música da filha de Ambrósio; cantarola a melodia da menina e visita a oficina dele à noite para aprender relojoaria",
            "segredo": "carrega a chave da caixinha de música, gravada com o nome da filha de Ambrósio",
            "termos": ["herdeira", "pendula", "nasceu do enxame"],
            "locais": ["favo", "camara da rainha", "coracao do favo", "corredores"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "herdeiraIdentificada",
            "pistas": [
                {"id": "melodia", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "A melodia da figura de capa é a mesma que Ambrósio assobia sem som quando acha que ninguém olha."},
                {"id": "chave", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "Presa ao pescoço da figura, uma chavinha de caixinha de música com um nome de menina gravado."},
                {"id": "maos", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "A figura pergunta se você conhece 'o velho que não fala', e se ele ainda está bravo."},
                {"id": "oficina", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "Num nicho do Favo, uma bancada copiada da oficina de Ambrósio, peça por peça, até o quadro de escrever."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato IV na entrada do Favo de Bronze, com a melodia de caixinha de música soando por dentro. "
        "Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "fundidor_poupado"}, "efeitos": (
        {"tipo": "pista", "texto": "O fundidor contou: o metal vai para o coração do Favo, onde 'a que canta' decide o que fazer com ele."},
    )},
    {"se": {"marca": "fundidor_exposto"}, "efeitos": (
        {"tipo": "nota", "texto": "A Casa das Horas sabe que o protagonista achou os recibos e o observa de longe."},
    )},
    {"se": {"relacao": ("ambrosio", ">=", 1)}, "efeitos": (
        {"tipo": "elenco", "id": "ambrosio", "nota": "desceu junto, em silêncio, com uma caixinha de música vazia nas mãos"},
    )},
    {"se": {"marca": "soldado_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "guarda_favo", "vida": 4, "ataque": 1,
         "nota": "O enxame ainda está em guerra depois do Soldado destruído: o Guarda do Favo está mais forte e não conversa fácil."},
    )},
)

MARCAS_ATO_4 = (
    {"id": "herdeira_ouvida", "descricao": "Você ouviu a herdeira e fez uma promessa.", "grupoExclusivo": "encontro",
     "texto": r"\b(ouc\w*|ouv\w*|escut\w*|promet\w*|convers\w*|acord\w*|aceit\w*)\b",
     "reputacao": {"colmeia": 1}, "relacoes": {"pendula": 2}},
    {"id": "herdeira_presa", "descricao": "Você prendeu a herdeira.", "grupoExclusivo": "encontro",
     "texto": r"\b(prend\w*|captur\w*|amarr\w*|lev\w* presa)\b",
     "reputacao": {"colmeia": -1, "casa_das_horas": 1}, "relacoes": {"pendula": -2}},
    {"id": "herdeira_atacada", "descricao": "Você atacou a herdeira.", "grupoExclusivo": "encontro",
     "texto": r"\b(ataq\w*|atac\w*|feri\w*|golpe\w*|mato|matei|matar)\b",
     "reputacao": {"colmeia": -2, "limadores": 1}, "relacoes": {"pendula": -3}},
    {"id": "guarda_poupado", "descricao": "O Guarda do Favo foi superado sem ser destruído.", "inimigoSuperado": "guarda_favo"},
    {"id": "guarda_destruido", "descricao": "O Guarda do Favo foi destruído.", "inimigoCaido": "guarda_favo", "reputacao": {"colmeia": -1}},
    {"id": "herdeira_reconhecida", "descricao": "A herdeira foi reconhecida como Pêndula, nascida da caixinha de música.",
     "atorRevelado": "pendula", "relacoes": {"ambrosio": 1}},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="colmeia-ato-5",
    kind="saga",
    title=f"{_TITULO} · Ato 5: A Ordem de Parar",
    place="Casa das Horas, na cidade de cima do Metrônomo",
    objective=(
        "Na Casa das Horas, os mostradores do Fundo são desmontados um a um, e o Intendente agradece sua ajuda contra o enxame. Ponha a mão na ordem que ninguém lê em voz alta. O Fundo inteiro cabe numa linha dela."
    ),
    beats=(
        "A Casa das Horas é uma torre de mostradores, cada um marcando as horas de um bairro. Os mostradores do Fundo das Engrenagens estão sendo desmontados um a um.",
        "O Intendente Aurélio Corda recebe você com cortesia e agradece pela ajuda contra o enxame. Um escrivão da Casa evita olhar para os papéis da mesa e, quando o Intendente fala da cidade de baixo, aperta contra o peito a pasta que carrega.",
        "A Ordem de Parar existe: um decreto que para o Mecanismo-Mãe e, com ele, todo o tempo da cidade de baixo, com gente dentro. Brígida Lima chega à Casa e descobre ao mesmo tempo.",
        "Na sala dos sinos, o Carrilhão de Guerra, os sinos da Casa montados numa máquina de bater, guarda a alavanca da Ordem. Pode ser enfrentado, desafinado ou desligado por quem souber a sequência.",
        "O protagonista decide o destino da Ordem de Parar: sabotar a máquina, adiar a ordem com um acordo ou deixar que ela seja cumprida.",
    ),
    span="cerca de 12 turnos",
    recommended_level=4,
    final_enemy=("carrilhao_guerra", "Carrilhão de Guerra", 34, 14),
    markers=(
        ("casaInvestigada", "A Casa das Horas investigada", "narrativo"),
        ("ordemDescoberta", "O que a Ordem de Parar faz descoberto", "narrativo"),
        ("carrilhaoSuperado", "Carrilhão de Guerra superado", "inimigo"),
        ("destinoDaOrdem", "Destino da Ordem de Parar decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "escrivao",
            "perfil": "guarda",
            "nomePublico": "Escrivão da Casa das Horas",
            "referencia": "escrivão",
            "nomeReal": "escrivão que redigiu a Ordem de Parar",
            "identidade": "redigiu a Ordem de Parar a mando de Aurélio Corda e sabe que ela congela a cidade de baixo com gente dentro; tem medo de ser o próximo bairro",
            "segredo": "guarda uma cópia da Ordem, com a lista dos bairros que param primeiro, e o bairro dele está nela",
            "termos": ["redigiu a ordem", "copia da ordem"],
            "locais": ["casa das horas", "arquivo", "escritorio", "sala dos mostradores"],
            "pistasParaIdentificar": 2,
            "marcoAoIdentificar": "ordemDescoberta",
            "pistas": [
                {"id": "copia", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "Na gaveta do escrivão, uma cópia da Ordem de Parar com a lista dos bairros que param primeiro."},
                {"id": "tinta", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Os dedos do escrivão estão manchados da tinta vermelha que a Casa só usa em decretos."},
                {"id": "bairro", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Perguntado de onde vem, o escrivão diz um bairro do Fundo e se arrepende na hora."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V na Casa das Horas, com os mostradores do Fundo das Engrenagens sendo desmontados. Mostre Aurélio "
        "Corda recebendo o protagonista. Não decida a ação do protagonista."
    ),
    lore=LORE,
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "herdeira_ouvida"}, "efeitos": (
        {"tipo": "pista", "texto": "Pêndula mandou um inseto pequeno junto: ele sabe a sequência que desafina os sinos da Casa."},
    )},
    {"se": {"marca": "herdeira_presa"}, "efeitos": (
        {"tipo": "nota", "texto": "Pêndula está presa na Casa das Horas, numa gaiola de relógio. Aurélio quer usá-la para guiar o enxame até a Ordem."},
    )},
    {"se": {"reputacao": ("limadores", ">=", 1)}, "efeitos": (
        {"tipo": "elenco", "id": "brigida", "nota": "subiu à Casa para cobrar pagamento pelos insetos limados"},
    )},
    {"se": {"reputacao": ("casa_das_horas", "<=", -1)}, "efeitos": (
        {"tipo": "nota", "texto": "A Casa das Horas sabe que o protagonista mexeu nos recibos: os guardas o revistam na entrada."},
    )},
)

MARCAS_ATO_5 = (
    {"id": "ordem_sabotada", "descricao": "A Ordem de Parar foi sabotada.", "grupoExclusivo": "ordem",
     "texto": r"\b(sabot\w*|quebr\w*|destr[uo]\w*|desafin\w*|deslig\w*|rasg\w*|queim\w*)\b",
     "reputacao": {"casa_das_horas": -2, "colmeia": 1}, "relacoes": {"aurelio": -2}},
    {"id": "ordem_adiada", "descricao": "A Ordem de Parar foi adiada por um acordo.", "grupoExclusivo": "ordem",
     "texto": r"\b(adi\w*|acordo|negoci\w*|suspend\w*|segur\w*)\b", "reputacao": {"casa_das_horas": 1}, "relacoes": {"aurelio": 1}},
    {"id": "ordem_cumprida", "descricao": "A Ordem de Parar foi cumprida.", "grupoExclusivo": "ordem",
     "texto": r"\b(cumpr\w*|execut\w*|puxo a alavanca|deix\w* (que )?(par|cumpr)\w*|aciono)\b",
     "reputacao": {"casa_das_horas": 2, "colmeia": -2}, "relacoes": {"aurelio": 2, "brigida": -2}},
    {"id": "brigida_aliada", "descricao": "Brígida Lima ficou ao seu lado.", "elencoAcompanha": "brigida",
     "relacoes": {"brigida": 1}},
    {"id": "carrilhao_poupado", "descricao": "O Carrilhão de Guerra foi desligado sem ser destruído.", "inimigoSuperado": "carrilhao_guerra"},
    {"id": "carrilhao_destruido", "descricao": "O Carrilhão de Guerra foi destruído.", "inimigoCaido": "carrilhao_guerra"},
    {"id": "escrivao_exposto", "descricao": "O escrivão revelou o que a Ordem de Parar faz.", "atorRevelado": "escrivao",
     "reputacao": {"casa_das_horas": -1}},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="colmeia-ato-6",
    kind="saga",
    title=f"{_TITULO} · Ato 6: O Selo do Compasso",
    place="O Selo do Compasso, sob a cidade do Metrônomo",
    objective=(
        "Sob a cidade, o Mecanismo-Mãe bate pela rachadura do Selo do Compasso, e Pêndula já está diante dele. Desça antes que ele pare ou dispare. A cidade de baixo vive das horas que ele deixa sobrar."
    ),
    beats=(
        "O Selo do Compasso é um disco de bronze rachado do tamanho de uma praça, sob a cidade. Pela rachadura, o Mecanismo-Mãe bate devagar, e cada batida faz o Metrônomo inteiro tremer.",
        "Tudo o que você fez volta aqui: o que o enxame aprendeu, quem você poupou e a quem fez promessas. Os aliados e os rivais chegam ao Selo pelas mesmas escadas.",
        "Pêndula está diante do Mecanismo-Mãe, desperta por ele, e fala com a voz de todos os insetos ao mesmo tempo. Ela pode ser enfrentada, convencida ou contida, e fica tão perigosa quanto o enxame aprendeu a ser.",
        "O Mecanismo-Mãe só aceita uma mão por vez. A vitória cobra um preço de qualquer jeito: sem ele, a cidade de baixo perde o pouco tempo que tem; com ele nas mãos erradas, perde tudo.",
        "O protagonista decide o destino do Mecanismo-Mãe: destruí-lo, entregá-lo a Pêndula para o enxame virar um povo, ou entregá-lo à Casa das Horas.",
    ),
    span="cerca de 12 a 15 turnos",
    recommended_level=5,
    final_enemy=("pendula_desperta", "Pêndula Desperta", 45, 15),
    markers=(
        ("seloAlcancado", "O Selo do Compasso alcançado", "narrativo"),
        ("herdeiraSuperada", "Pêndula Desperta superada", "inimigo"),
        ("destinoDoMecanismo", "Destino do Mecanismo-Mãe decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    abertura=(
        "Abra o Ato VI na descida ao Selo do Compasso, com o Metrônomo tremendo a cada batida do Mecanismo-Mãe. "
        "Não decida a ação do protagonista."
    ),
    lore=LORE,
)

_ESCALA = "Pêndula Desperta fica mais forte: "
ENTRADA_ATO_6 = (
    # O chefe escala: cada marca de violência acumulada soma vida e ataque (com teto no motor).
    {"se": {"marca": "zangao_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "pendula_desperta", "vida": 6, "ataque": 1, "nota": _ESCALA + "o enxame lembra do Zangão destruído."},)},
    {"se": {"marca": "herdeira_atacada"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "pendula_desperta", "vida": 6, "ataque": 1, "nota": _ESCALA + "ela lembra de quem a atacou no Favo."},)},
    {"se": {"marca": "guarda_destruido"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "pendula_desperta", "vida": 6, "ataque": 0, "nota": _ESCALA + "o Guarda do Favo destruído virou parte dela."},)},
    {"se": {"marca": "ordem_cumprida"}, "efeitos": (
        {"tipo": "escalar", "inimigo": "pendula_desperta", "vida": 6, "ataque": 1, "nota": _ESCALA + "a Ordem de Parar foi cumprida e o enxame está desesperado."},)},
    {"se": {"contador": ("enxameAprendeu", ">=", 3)}, "efeitos": (
        {"tipo": "escalar", "inimigo": "pendula_desperta", "vida": 6, "ataque": 1, "nota": _ESCALA + "o enxame aprendeu a lutar com o protagonista."},)},
    # Poupar muda o final: com o enxame poupado e a promessa feita, a luta pode virar conversa.
    {"se": {"todas": ({"marca": "herdeira_ouvida"}, {"contador": ("enxameAprendeu", "<=", 1)})}, "efeitos": (
        {"tipo": "nota", "texto": "Pêndula lembra da promessa e o enxame quase não aprendeu a ferir: ela pode ser convencida sem luta (Persuasão)."},
        {"tipo": "pista", "texto": "A melodia da caixinha de música acalma Pêndula: quem a cantarolar tem a atenção dela."},
    )},
    {"se": {"relacao": ("ambrosio", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "ambrosio", "nota": "desceu ao Selo com a caixinha de música consertada"},
    )},
    {"se": {"marca": "brigida_aliada"}, "efeitos": (
        {"tipo": "elenco", "id": "brigida", "nota": "veio com os Limadores e segura as escadas para o protagonista"},
    )},
    {"se": {"marca": "ordem_adiada"}, "efeitos": (
        {"tipo": "elenco", "id": "aurelio", "nota": "desceu para cobrar o acordo: quer o Mecanismo para a Casa"},
    )},
    {"se": {"marca": "ordem_sabotada"}, "efeitos": (
        {"tipo": "nota", "texto": "Com a Ordem sabotada, a Casa das Horas mandou guardas ao Selo: eles chegam no meio da conversa."},
    )},
)

MARCAS_ATO_6 = (
    {"id": "mecanismo_destruido", "descricao": "O Mecanismo-Mãe foi destruído.", "grupoExclusivo": "mecanismo",
     "texto": r"\b(destr[uo]\w*|quebr\w*|par\w* de vez|desmont\w*|esmag\w*)\b", "reputacao": {"limadores": 1, "colmeia": -3}},
    {"id": "mecanismo_com_herdeira", "descricao": "O Mecanismo-Mãe ficou com Pêndula, e o enxame virou um povo.", "grupoExclusivo": "mecanismo",
     "texto": r"\b(entreg\w*|d(ei|ou)|deix\w*)\b.{0,40}\b(pendula|herdeira|enxame|colmeia)\b",
     "reputacao": {"colmeia": 2, "casa_das_horas": -2}, "relacoes": {"pendula": 2}},
    {"id": "mecanismo_com_casa", "descricao": "O Mecanismo-Mãe foi entregue à Casa das Horas.", "grupoExclusivo": "mecanismo",
     "texto": r"\b(entreg\w*|d(ei|ou))\b.{0,40}\b(casa das horas|aurelio|intendente)\b",
     "reputacao": {"casa_das_horas": 2, "colmeia": -2}, "relacoes": {"aurelio": 2}},
    {"id": "herdeira_poupada", "descricao": "Pêndula foi superada sem ser destruída.", "inimigoSuperado": "pendula_desperta"},
    {"id": "herdeira_destruida", "descricao": "Pêndula foi destruída.", "inimigoCaido": "pendula_desperta"},
)

# O enxame aprende em todo ato com inimigo final de bronze.
_ENXAME = {
    2: ("zangao_afinador",), 3: ("soldado_mil_oficios",), 4: ("guarda_favo",), 6: ("pendula_desperta",),
}

COLMEIA = Saga(
    id=SAGA_ID,
    arco_origem=("A01", "J07", "J14"),
    titulo=_TITULO,
    genero="Mistério e fantasia de engrenagens",
    premissa=(
        "Sob a cidade do Metrônomo, onde o tempo é racionado, um enxame de insetos de bronze aprende o ofício de tudo o "
        "que consome: ferramentas, máquinas e, um dia, gente. Uma herdeira do enxame aprende relojoaria com um velho que "
        "não fala. Você vai decidir se a colônia é praga ou povo, e ela vai aprender com cada golpe que você der."
    ),
    lore=LORE,
    atos=(
        Ato(1, "As ferramentas que somem", "Apresentar o Metrônomo e o enxame.",
            "Ferramentas somem de uma oficina trancada, e o relojoeiro não pode dizer o que viu.",
            "Há um enxame de bronze sob o Metrônomo, e ele aprende ofícios.",
            "Os Limadores começam a caçar insetos de bronze nas calhas da cidade de baixo.",
            ATO_1, marcas=MARCAS_ATO_1, elenco=("ambrosio",)),
        Ato(2, "O Fundo das Engrenagens", "Descer ao mundo do enxame.",
            "Sob a grade do beco, o enxame conserta o que a cidade abandonou. Os Limadores querem achar o ninho.",
            "O enxame não ataca quem não bate, e alguém da cidade convive com ele.",
            "O mapa do ninho passa de mão em mão no Fundo das Engrenagens.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2, elenco=("brigida",), mundo=(("enxame", _ENXAME[2]),)),
        Ato(3, "O enxame aprende", "Mostrar que a violência ensina.",
            "O enxame passou a atacar as fundições, copiando os golpes de quem o enfrentou.",
            "O enxame aprende com o que sofre, e a Casa das Horas paga para alimentá-lo.",
            "As fundições do Fundo fecham as portas à noite.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3, mundo=(("enxame", _ENXAME[3]),)),
        Ato(4, "O Favo de Bronze", "Dar rosto ao enxame.",
            "No coração da colônia, alguém canta e o enxame inteiro dança no ritmo.",
            "O enxame tem uma herdeira, nascida de uma caixinha de música.",
            "A melodia da caixinha de música passa a ser ouvida nas calhas à noite.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4, elenco=("ambrosio",), mundo=(("enxame", _ENXAME[4]),)),
        Ato(5, "A Ordem de Parar", "Mostrar o preço da solução fácil.",
            "A Casa das Horas prepara uma ordem que ninguém lê em voz alta.",
            "A Casa das Horas está disposta a parar o tempo de um bairro inteiro, com gente dentro.",
            "Os mostradores do Fundo das Engrenagens param de girar na torre da Casa.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5, elenco=("aurelio",)),
        Ato(6, "O Selo do Compasso", "Clímax e decisão moral.",
            "Sob a cidade, o relógio que dá corda no enxame bate cada vez mais forte.",
            "O enxame é feito de ponteiros do Mecanismo-Mãe, o relógio que a Casa das Horas usa para racionar o tempo.",
            "O Metrônomo sente o destino do Mecanismo-Mãe: o tempo da cidade de baixo muda para sempre.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6, mundo=(("enxame", _ENXAME[6]),)),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo="E",
    rank="C",
)
