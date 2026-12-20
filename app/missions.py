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
        "Descobrir por que o farol apagado de Véspera voltou a acender "
        "e decidir o destino da caixa lacrada de Maíra."
    ),
    beats=(
        "O protagonista chega ao cais sob a névoa. Maíra espera com uma caixa de madeira marcada por um símbolo.",
        "Dois guardas observam de longe e não interferem, a menos que o protagonista os provoque.",
        "O símbolo da caixa também está riscado num poste do cais e aponta o caminho do farol.",
        "No caminho, um detalhe do passado do farol (quem o apagou, ou por quê) aparece por um NPC ou por um objeto.",
        "Diante do farol, a luz azul pulsa e o Guardião do Farol de Véspera bloqueia a passagem. Ele guarda a torre, não é um monstro: pode ser enfrentado, convencido (por exemplo, reconhecendo o símbolo da caixa) ou contornado com astúcia.",
        "Depois de superar o Guardião (lutando ou não), o desfecho cabe em poucos gestos: entregar a caixa a quem a espera, escondê-la, abri-la ou confrontar quem reacendeu o farol. Abrir a caixa é uma escolha válida e tem consequências na história.",
    ),
    span="cerca de 12 a 15 turnos",
    recommended_level=1,
    final_enemy=("guardiao_farol", "Guardião do Farol de Véspera", 8, 12),
    completion_markers=("causa_descoberta", "guardiao_derrotado", "escolha_final"),
    markers=(
        ("causaDescoberta", "Causa do farol descoberta", "narrativo"),
        ("guardiaoDerrotado", "Guardião superado", "inimigo"),
        ("escolhaFinal", "Destino da caixa decidido", "final"),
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
    final_enemy=("suspeito_sal", "Contrabandista de Sal", 11, 12),
    markers=(
        ("ladraoIdentificado", "Ladrão identificado", "narrativo"),
        ("suspeitoVencido", "Suspeito superado", "inimigo"),
        ("destinoDoLivro", "Destino do livro decidido", "final"),
    ),
    marcos_extras=(
        ("destinoDoLivro", {
            "opcoes": ("Devolver o livro à Guilda do Sal", "Entregar o livro à guarda",
                       "Queimar o livro-caixa", "Usar os segredos do livro"),
            "como": "diga o que o protagonista faz com o livro-caixa",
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
            "locais": ["armazem"],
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
