"""Missões curtas prontas. Sagas longas, em capítulos, entram depois no mesmo registro."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MissionScript:
    id: str
    kind: str  # "missao" (curta) ou, no futuro, "saga"
    title: str
    place: str
    objective: str
    beats: tuple[str, ...]
    span: str
    recommended_level: int | None = None
    final_enemy: tuple[str, str, int, int] | None = None
    completion_markers: tuple[str, ...] = ()
    # (chave, rótulo, tipo). tipo: "narrativo" (a IA relata), "inimigo" (o motor confirma
    # a queda do inimigo final ou a rendição em combate) e "final" (só depois dos outros). "fuga": só o motor marca (app/engine/fuga.py).
    markers: tuple[tuple[str, str, str], ...] = ()
    # NPCs com comportamento e segredo controlados pelo motor (app/engine/npcs.py).
    atores: tuple[dict, ...] = ()
    # Luz, cobertura e ruído do lugar: (chave, valor).
    ambiente: tuple[tuple[str, str], ...] = ()
    # Objetos de história com local (app/engine/objetos.py).
    objetos: tuple[dict, ...] = ()
    # Comando de abertura próprio (sem isso, usa o da missão inicial).
    abertura: str = ""
    # Bíblia do mestre: só vai para o narrador (sagas).
    lore: str = ""
    # Guilda: rank mínimo para aceitar (None = livre). Atos de saga usam o da saga (app/saga_base.py).
    rank_minimo: str | None = None
    # Contrato da Guilda (Fase 2b): a trava de rank vale também para herói antigo.
    contrato: bool = False
    # Rank do roteiro quando ele difere do rank pelo nível (app/guilda.rank_de_roteiro). None = pelo nível. Não é trava.
    rank: str | None = None
    # Ficha do inimigo final além de vida e CA: (chave, valor) com ataque, dado, qtdDados, danoMod,
    # tipoDano e resistencias. Sem isso o motor usa +4 e 1d6+2 (o guarda do porto).
    final_enemy_stats: tuple[tuple[str, object], ...] = ()
    # Viagem de navio (Fase C8, app/engine/viagem.py): id da rota. O marco "travessiaFeita" só o motor marca.
    viagem: str = ""
    # Fim de missão sem palavra mágica (app/desfecho.py): (chave do marco, {"opcoes": [...], "como": "...",
    # "pericia": "..."}). opcoes = saídas do marco final (chips no desfecho); como = o que fazer, no painel;
    # pericia = teste de um marco narrativo citado numa ação "sem teste".
    marcos_extras: tuple[tuple[str, dict], ...] = field(default=(), hash=False, compare=False)
    # Pontos de interesse (app/pontos.py): {id, rotulo (sem spoiler), onde, entrega (vai ao Diário quando
    # achado), alimenta (marco), metodos, pistas (ids das pistas dos atores), equivalentes (outros pontos ou
    # pistas que dão a mesma informação), dica (rumo sem a resposta)}. Sem isso, derivados das pistas.
    pontos: tuple[dict, ...] = field(default=(), hash=False, compare=False)
    # Ameaça que não se vence (app/engine/fuga.py), com um marco do tipo "fuga" que só o motor marca.
    ameaca: dict = field(default_factory=dict, hash=False, compare=False)
    # Sinais de criaturas do bestiário (app/caca.py): {"especie", "pista": {"onde", "tipo", "texto", "condicao"}}.
    caca: tuple[dict, ...] = field(default=(), hash=False, compare=False)
    # Arcos de docs/referencias que o roteiro usou (ids do mapeamento.json, ex.: "A15"). Só contagem.
    arco_origem: tuple[str, ...] = ()


STARTER = MissionScript(
    id="farol-de-vespera",
    kind="missao",
    title="O sinal do farol",
    place="Porto de Véspera",
    objective=(
        # Cartão 131 (Sol): o objetivo sai na prévia e no HUD antes da abertura; só ganchos, nunca quem a cena apresenta.
        "O farol de Véspera, apagado há anos, voltou a acender com uma luz azul, e "
        "algo guardado veio parar nas suas mãos. Suba a torre, descubra quem reacendeu "
        "a luz e o que isso tem a ver com o que você carrega."
    ),
    beats=(
        "Noite de névoa. O protagonista desperta entre os destroços de um naufrágio, na praia colada ao cais de Véspera, e a primeira coisa que vê é o farol aceso ao longe, com uma luz azul. Todo mundo ali sabe que aquele farol devia estar apagado.",
        "Maíra desce do cais e ajuda o protagonista a se levantar. Ela traz uma caixa de madeira lacrada, marcada por um símbolo, e a entrega ao protagonista assim que ele se põe de pé: não sabe o que há dentro, só que devia chegar às mãos de quem a costa devolvesse. Dois guardas observam de longe e não interferem, a menos que o protagonista os provoque.",
        "O mesmo símbolo está riscado num poste do cais e aponta o caminho do farol. Na névoa, entre o cais e a escada da torre, ronda uma figura de lanterna azul. Chame-a só assim (uma presença, a figura da lanterna) até a causa do farol ser descoberta ou ela barrar a passagem no alto: não diga o título nem o nome dela antes. A investigação começa aqui e anda por pistas do motor: o poste, a caixa, os degraus do farol, a própria figura.",
        "O passado do farol (quem cuidava dele, por que se apagou, quem o acendeu de novo) aparece pelas pistas sobre a figura da lanterna azul, um pedaço de cada vez. Não o conte antes de o motor liberar a pista.",
        "No alto, a luz azul pulsa e o Guardião do Farol de Véspera bloqueia a passagem. Ele guarda a torre, não é um monstro: pode ser enfrentado ou convencido. Com quem já descobriu quem ele é, a conversa é outra: ele responde pelo nome, reconhece o símbolo da caixa e diz por que acendeu a luz. A névoa permite rondá-lo sem ser visto e chegar com vantagem; um ruído o põe em alerta. Escondido ou não, o protagonista só passa depois de resolver a questão cara a cara.",
        "Com o Guardião superado (lutando ou não), o destino da caixa cabe em poucos gestos: entregá-la a quem a espera, escondê-la, abri-la ou usá-la para confrontar quem reacendeu o farol. Abrir a caixa é uma escolha válida e tem consequências na história. Seja qual for a escolha, o fim dá nome ao símbolo: é o selo da Guilda do Arremate, que fica na cidade, recruta quem sobrevive à costa e vai querer saber que a luz voltou. Mostre isso por um gesto, um objeto ou uma fala, sem explicar a Guilda.",
    ),
    span="cerca de 12 a 15 turnos",
    recommended_level=1,
    # Portão do jogador novo: a abertura é missão E (exibição e trava alinhadas); app/guilda.py: ID_ABERTURA.
    rank_minimo="E",
    final_enemy=("guardiao_farol", "Guardião do Farol de Véspera", 16, 12),
    completion_markers=("causa_descoberta", "guardiao_derrotado", "escolha_final"),
    markers=(
        ("causaDescoberta", "Causa do farol descoberta", "narrativo"),
        ("guardiaoDerrotado", "Guardião superado", "inimigo"),
        ("escolhaFinal", "Destino da caixa decidido", "final"),
    ),
    marcos_extras=(
        ("escolhaFinal", {
            "opcoes": ("Entregar a caixa a quem a espera", "Esconder a caixa", "Abrir a caixa",
                       "Usar a caixa para confrontar quem reacendeu o farol"),
            "como": "A caixa de Maíra está nas suas mãos: entregue a quem a espera, esconda, abra ou use contra quem reacendeu o farol",
        }),
    ),
    # O poste e a caixa trazem a mesma marca: examinar uma das duas mostra a outra. Poste e degraus bastam para
    # identificar o Guardião (2 + 1), então quem segue só os rumos chega à causa.
    pontos=(
        {"id": "poste", "rotulo": "O poste riscado do cais", "onde": "cais", "ator": "guardiao", "termos": ["simbolo"],
         "entrega": "O símbolo do poste é o mesmo da caixa de Maíra, e o corte na madeira é recente.",
         "alimenta": "causaDescoberta", "metodos": ["investigar"], "pistas": ["selo"], "equivalentes": [],
         "dica": "Vale examinar de perto o símbolo riscado no poste do cais."},
        {"id": "caixa", "rotulo": "A caixa lacrada, vista de perto", "onde": "cais", "ator": "guardiao",
         "entrega": "A marca da caixa é um selo, e a figura da lanterna azul a reconhece.",
         "alimenta": "causaDescoberta", "metodos": ["observar"], "pistas": ["olhar"], "equivalentes": ["selo"],
         "dica": "Vale observar a marca na madeira da caixa, e quem mais olha para ela."},
        {"id": "degraus", "rotulo": "Os degraus do farol", "onde": "escadaria", "ator": "guardiao",
         "termos": ["pegadas", "degrau", "escada"],
         "entrega": "Um só par de pegadas sobe e desce a escada do farol, sem errar o degrau quebrado.",
         "alimenta": "causaDescoberta", "metodos": ["arredores"], "pistas": ["pegadas"], "equivalentes": [],
         "dica": "Vale olhar as pegadas nos degraus da escadaria do farol."},
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    # Playtest de 21/12 (achado 8): sem o objeto, a caixa ia de Maíra no cais para as mãos de Elói na galeria. Com ele,
    # o motor sabe quem está com ela a cada turno (app/engine/objetos.py) e o narrador lê isso no bloco do mundo.
    # Decisão do Erick (21/12): Maíra entrega a caixa ao protagonista já na abertura. Ela começa com ele; o histórico
    # registra a entrega dela no cais, e daí em diante só o motor muda a caixa de mãos.
    objetos=(
        {"id": "caixa_maira", "nome": "caixa de Maíra", "termos": ["caixa", "caixa lacrada", "caixa de madeira"],
         "local": "cais", "portador": "protagonista",
         "historico": [{"turno": 0, "local": "cais", "portador": "Maíra"}]},
    ),
    atores=(
        {
            "id": "guardiao",
            "perfil": "guarda",
            # Vigia sozinho: não tem colegas a chamar, então suspeita alta vira hostilidade (e não pedido de reforço).
            "hostilidade": 4,
            "descricao": "vigia o farol sozinho, ronda da torre ao cais com uma lanterna azul, confere barulhos e barra quem sobe",
            "nomePublico": "Guardião do Farol de Véspera",
            "referencia": "Guardião",
            # Cartão 131: o nome da cena até a revelação (app/engine/npcs.nome_em_cena); o título só depois.
            "gancho": "a figura da lanterna azul",
            # Mantém a palavra "Guardião": é pelo nome que o motor sabe que o jogador fala com ele.
            "nomeReal": "Elói Varela, faroleiro e Guardião",
            "identidade": "é Elói Varela, o antigo faroleiro de Véspera, tido como desaparecido desde a noite em que o farol se apagou",
            "segredo": ("foi ele quem reacendeu o farol, com a lâmpada azul que a Guilda do Arremate tinha selado na torre; "
                        "o símbolo da caixa e do poste é o selo da Guilda, e ele o reconhece"),
            "termos": ["Elói Varela", "Varela"],
            # O cais entra porque as duas primeiras pistas estão lá: o motor só libera pista de quem está em cena.
            "locais": ["cais", "escada", "galeria", "lanterna", "topo do farol", "torre"],
            "inimigoId": "guardiao_farol",
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "causaDescoberta",
            "pistas": [
                {"id": "selo", "metodo": "investigar", "cd": 11, "peso": 2,
                 "texto": "O símbolo do poste e o da caixa de Maíra são o mesmo selo, traço por traço. No poste, o corte é recente, "
                          "feito por mão que conhece o desenho de cor."},
                {"id": "olhar", "metodo": "observar", "cd": 11, "peso": 1,
                 "texto": "A figura da lanterna azul não vigia o mar: olha para a marca da caixa de Maíra, como quem reconhece "
                          "uma dívida antiga."},
                {"id": "pegadas", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Um só par de pegadas sobe e desce os degraus do farol. Pula o degrau quebrado mesmo no escuro: é "
                          "alguém que fez esse caminho a vida inteira."},
                {"id": "sumico", "metodo": "conversar", "cd": 12, "peso": 1,
                 "texto": "No porto se conta que o homem que cuidava da luz sumiu na noite em que o farol se apagou. Ninguém "
                          "achou o corpo, e ninguém procurou muito."},
                {"id": "lampada", "metodo": "seguir", "cd": 13, "peso": 2,
                 "texto": "Seguindo a figura da lanterna azul sem ser visto, você a vê limpar a lâmpada azul com cuidado de dono. Ao lado "
                          "dela, um lacre partido traz o mesmo símbolo da caixa."},
            ],
            # Classe 4 (docs/fases/fase-superacao-generalizada.md): descobrir que ele é Elói Varela muda a conversa.
            # Com a identidade revelada, convencê-lo vale a CD 13 (proposta do Astra para o nível 1); sem ela, o 20
            # natural de sempre (#227).
            "superacao": {
                "pericias": ["persuasao"], "cd": 13, "exige": {"revelado": True},
                "motivo": "chamá-lo de Elói Varela dá matéria à conversa",
                "linha": "Chamado pelo nome, Elói Varela abaixa a lanterna azul, conta por que reacendeu o farol e deixa "
                         "de ser obstáculo.",
            },
        },
    ),
    abertura=(
        "Abra a missão «O sinal do farol» agora. É noite de névoa em Véspera e o protagonista desperta entre os destroços "
        "de um naufrágio, na praia colada ao cais: frio, sal na boca, madeira partida em volta. Ao longe, um farol que "
        "devia estar apagado está aceso, com uma luz azul: é o primeiro mistério, e quem o vê do cais se espanta. "
        "Maíra desce do cais com uma lanterna, ajuda o protagonista a se levantar e traz debaixo do braço uma caixa de "
        "madeira lacrada, marcada por um símbolo: ela a entrega ao protagonista assim que ele se põe de pé, sem saber o "
        "que há dentro. Mostre o mundo e a entrega pela cena e pela fala dela; não explique regras, ranks "
        "nem organizações, e não diga quem acendeu o farol. Termine com a luz pulsando, a caixa nas mãos do protagonista "
        "e Maíra esperando uma resposta. "
        "Não decida a ação do protagonista. Siga o roteiro que está no contexto."
    ),
)

SAL = MissionScript(
    id="livro-do-sal",
    kind="missao",
    title="O livro-caixa do Mercado de Sal",
    place="Mercado de Sal, Porto de Véspera",
    objective=(
        "Descobrir quem roubou o livro-caixa da Guilda do Sal e decidir o que fazer "
        "com os segredos escritos nele."
    ),
    beats=(
        "Na sala da Guilda do Sal, a mestra contadora Odete Varra conta o roubo: o cofre foi aberto sem arrombamento e só o livro-caixa sumiu.",
        "Grãos de sal grosso no chão e um lacre de cera azul apontam para o cais dos salgadores.",
        "Tico, aprendiz da guilda, está nervoso e sabe mais do que diz: viu um homem de capa encerada rondando o cofre, mas não sabe quem é. Pode ser convencido, intimidado ou seguido de longe.",
        "No armazém alagado do cais trabalha um homem de capa encerada entre sacos e caixas. Quem ele é fica a cargo do motor: o protagonista descobre por pistas, observação, conversa ou seguindo-o. Pode ser enfrentado, convencido, enganado ou subornado; em desvantagem, prefere negociar ou fugir.",
        "Com o contrabandista superado (vencido, rendido ou convencido), o livro revela dívidas de gente importante do porto: devolver à guilda, entregar à guarda, queimar ou usar os segredos.",
    ),
    span="cerca de 12 a 15 turnos",
    recommended_level=1,
    rank_minimo="E",
    final_enemy=("suspeito_sal", "Contrabandista de Sal", 16, 12),
    markers=(
        ("ladraoIdentificado", "Ladrão identificado", "narrativo"),
        ("suspeitoVencido", "Suspeito superado", "inimigo"),
        ("destinoDoLivro", "Destino do livro decidido", "final"),
    ),
    marcos_extras=(
        ("destinoDoLivro", {
            "opcoes": ("Devolver o livro à Guilda do Sal", "Entregar o livro à guarda",
                       "Queimar o livro-caixa", "Usar os segredos do livro"),
            "como": "decida o que fazer com o livro-caixa",
        }),
    ),
    # Pontos de interesse (Gustavo #2). O livro sob os sacos pode ser achado examinando o lacre ou
    # seguindo o homem até o oleado: as duas rotas marcam o mesmo ponto.
    pontos=(
        {"id": "sacos", "rotulo": "Os sacos de sal do armazém", "onde": "armazém", "ator": "homem_capa",
         "entrega": "Um lacre de cera azul igual ao do cofre da Guilda, nos sacos do armazém.",
         "alimenta": "ladraoIdentificado", "metodos": ["investigar"], "pistas": ["lacre"], "equivalentes": ["oleado"],
         "dica": "Vale examinar de perto os sacos de sal do armazém alagado."},
        {"id": "homem", "rotulo": "O homem de capa encerada", "onde": "armazém", "ator": "homem_capa",
         "entrega": "O jeito do homem de capa encerada: olha para a porta dos fundos e esconde as mãos.",
         "alimenta": "ladraoIdentificado", "metodos": ["observar", "conversar"], "pistas": ["olhares", "nervoso"],
         "equivalentes": [], "dica": "Vale observar o homem de capa encerada, ou puxar conversa com ele."},
        {"id": "porta", "rotulo": "A porta dos fundos do armazém", "onde": "armazém", "ator": "homem_capa",
         "entrega": "Rastros de sal grosso até a porta dos fundos, de tranca recém-oleada.",
         "alimenta": "ladraoIdentificado", "metodos": ["arredores"], "pistas": ["rastros"], "equivalentes": [],
         "dica": "Vale olhar a porta dos fundos do armazém e o chão em volta."},
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "homem_capa",
            "perfil": "contrabandista",
            "nomePublico": "Homem de capa encerada",
            "referencia": "homem de capa encerada",
            "identidade": "é o Contrabandista de Sal, que roubou o livro-caixa da Guilda",
            "segredo": "o livro-caixa está embrulhado em oleado debaixo dos sacos de sal",
            "termos": ["contrabandista"],
            "locais": ["armazem", "bancas do sal grosso"],
            "inimigoId": "suspeito_sal",
            "rotaFuga": "pela porta dos fundos que dá para o canal",
            "destinoFuga": ["canal", "barcaca"],
            "rastroFuga": "Pegadas molhadas de sal grosso saem pela porta dos fundos e seguem para o canal dos salgadores.",
            "aliado": {"id": "comparsa_sal", "nome": "Comparsa do armazém", "vida": 7, "ca": 12, "ataque": 3, "dado": 6,
                       "danoMod": 1, "tipoDano": "contundente"},
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "ladraoIdentificado",
            "pistas": [
                {"id": "olhares", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "O homem de capa encerada olha para a porta dos fundos toda vez que alguém entra no armazém."},
                {"id": "lacre", "metodo": "investigar", "cd": 13, "peso": 2, "tag": "mercadoria",
                 "texto": "Um dos sacos de sal tem um lacre de cera azul, igual ao do cofre da Guilda do Sal."},
                {"id": "rastros", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Rastros de sal grosso vão das caixas até a porta dos fundos, que tem a tranca recém-oleada."},
                {"id": "nervoso", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Perguntado sobre a carga, ele responde rápido demais e esconde as mãos manchadas de tinta de livro."},
                {"id": "oleado", "metodo": "seguir", "cd": 13, "peso": 2,
                 "texto": "Seguindo-o sem ser visto, você o vê conferir um volume embrulhado em oleado debaixo dos sacos."},
            ],
        },
    ),
)

CATALOG: dict[str, MissionScript] = {STARTER.id: STARTER, SAL.id: SAL}

# Os contratos da Guilda (app/contratos.py) entram neste mesmo catálogo: o módulo se registra ao carregar
# (import simples, para funcionar em qualquer ordem de import).
import app.contratos  # noqa: E402,F401
import app.missoes_c6  # noqa: E402,F401
import app.travessias  # noqa: E402,F401
import app.missoes_c10  # noqa: E402,F401
import app.missoes_topo  # noqa: E402,F401
import app.missoes_pacote  # noqa: E402,F401
import app.missoes_geradas  # noqa: E402,F401  (importador de missões, Fase 1 do Plano Master)


def mission_by_id(script_id: str | None) -> MissionScript | None:
    """Missões curtas e atos de saga. O catálogo de missões (/api/missoes) continua só com as missões."""
    if not script_id:
        return None
    if script_id in CATALOG:
        return CATALOG[script_id]
    from app.engine.prova import PROVA

    if script_id == PROVA.id:
        return PROVA
    from app.rotina import ROTINAS

    if script_id in ROTINAS:
        return ROTINAS[script_id]
    from app.sagas import ATOS

    return ATOS.get(script_id)


def format_script(mission: MissionScript) -> str:
    steps = "\n".join(f"{index}. {beat}" for index, beat in enumerate(mission.beats, start=1))
    level = f"Nível sugerido: {mission.recommended_level}" if mission.recommended_level else "Nível sugerido: livre"
    kind = "missão curta" if mission.kind == "missao" else "ato de saga"
    lines = [
        f"ROTEIRO ({kind}): {mission.title}",
        f"Lugar: {mission.place}",
        f"Objetivo: {mission.objective}",
        level,
        f"Duração esperada: {mission.span}. Conduza por estes passos e aceite o que o jogador fizer.",
        steps,
        "Quando o objetivo se resolver, encerre a missão com uma cena clara e mande objetivoStatus \"concluida\".",
    ]
    if mission.lore:
        lines.append(mission.lore)
    if mission.id == STARTER.id:
        lines.append("Não abra a caixa no lugar do jogador; se ele abrir, mostre o conteúdo e as consequências.")
    if mission.markers:
        wanted = "; ".join(f"{key} = {label}" for key, label, _kind in mission.markers)
        lines.append(
            "Contrato de conclusão validado pelo motor: " + wanted + ". "
            "Quando cada um acontecer na história, mande em \"marcos\" a chave com true "
            "(o marco final pode levar uma frase com a escolha). O motor só aceita um marco com progresso "
            "real no turno (teste vencido ou combate vencido): não entregue a resposta numa ação sem risco. "
            "O inimigo final conta como superado se cair em combate, ou se o jogador vencer um teste para "
            "convencê-lo, enganá-lo, intimidá-lo ou contorná-lo; lutar não é obrigatório."
        )
    return "\n".join(lines)


def opening_command(mission: MissionScript | None) -> str:
    if mission is None:
        return (
            "<comando_do_servidor>\n"
            "Abra a cena agora. Apresente o lugar, um NPC e um gancho. Não decida a ação do protagonista.\n"
            "</comando_do_servidor>"
        )
    if mission.abertura:
        return "<comando_do_servidor>\n" + mission.abertura + "\n</comando_do_servidor>"
    return (
        "<comando_do_servidor>\n"
        f"Abra a missão «{mission.title}» agora, em {mission.place}. "
        "Mostre o lugar, o objetivo e Maíra com a caixa. Não decida a ação do protagonista. "
        "Siga o roteiro que está no contexto.\n"
        "</comando_do_servidor>"
    )
