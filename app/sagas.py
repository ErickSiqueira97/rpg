"""Sagas: campanhas longas em atos, separadas das missões curtas.

Saga 1 — A Cicatriz do Multiverso. Cada ato é jogado como uma aventura própria (tipo
"saga") e o progresso da campanha fica na ficha do personagem (``sheet.campanhas``):
atos concluídos, decisões, revelações já conquistadas e eventos globais.

A mitologia completa é a "bíblia do mestre": vai só para o narrador, marcada como
segredo, e nunca é enviada ao navegador. O jogador conquista as revelações ato a ato.

Os nomes seguem uma metáfora única, para que tudo tenha significado:
o Véu é o tecido que separa os mundos; a Primeira Interferência foi uma Costura
forçada (feita com o Fuso Sem-Fim); o Nó Primordial é onde os fios se embolaram;
a Cicatriz é o que a costura malfeita deixou no mundo.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.missions import MissionScript

# --------------------------------------------------------------------------- nomes com significado
# Anacronte: do grego ana- ("contra, para trás") + khronos ("tempo") + arkhon ("o que governa").
# "Aquele que governa a partir de fora do tempo". Na Saga 1 é só uma assinatura ("A.") em
# registros impossíveis; sua natureza fica para sagas futuras.
ANACRONTE = "Anacronte"

MITOLOGIA = f"""BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.
- O Multiverso tem incontáveis mundos com história, tempo e leis próprias. Alguns têm origens ligadas entre si; não são cópias uns dos outros.
- O Véu é o conjunto de leis que mantém cada realidade na própria continuidade. Não é uma parede: é um tecido. Quando é forçado, lugares se sobrepõem, épocas se misturam, criaturas atravessam e pessoas lembram do que nunca aconteceu.
- Dungeons sempre existiram: naturais (instabilidades espontâneas), artificiais (criadas por alguma inteligência) e anômalas (alteram espaço, tempo e estrutura). Antes da saga, só as duas primeiras eram conhecidas.
- A Primeira Interferência, chamada pelos poucos que a conhecem de "a Costura", juntou três coisas: um artefato (o Fuso Sem-Fim, capaz de puxar fios do Véu), um ritual feito por mais de uma inteligência e uma manipulação (alguém enganou os outros sobre o que o ritual faria). Ninguém envolvido entende o resultado por inteiro.
- O resultado foi o Nó Primordial: uma região onde realidades estão sendo forçadas a coexistir. Talvez não seja a origem do problema; talvez seja só onde ele ficou visível.
- Três forças disputam o Nó, sem aliança entre elas: os Manipuladores (a arma deles é a informação; alguns acreditam que desviar um destino evita algo pior), os Arquitetos (querem reorganizar o Véu numa realidade "mais estável" segundo os próprios critérios) e os Devoradores (não criaram nada; se alimentam das rupturas). Um Arquiteto pode estar tentando fechar uma ruptura que ajudou a abrir.
- {ANACRONTE}: só existe como assinatura "A." em registros que descrevem acontecimentos que ainda não ocorreram. Não diga quem ou o que é, não confirme ligação com nenhuma força. Ninguém na Saga 1 sabe.
- Nunca revele nesta saga: quem fez a Costura; se o Nó foi criado, encontrado ou despertado; se as três forças são independentes; o que há além do Véu; se o colapso é acidente ou plano; se existe quem compreenda toda a estrutura.
- Os protagonistas são aventureiros comuns, sem destino escolhido. Ficam importantes porque decidem continuar investigando quando poderiam desistir.
"""


@dataclass(frozen=True)
class Ato:
    numero: int
    titulo: str
    funcao: str
    resumo: str  # o que o jogador vê antes de jogar
    revelacao: str  # o que o jogador passa a saber ao concluir
    evento_global: str  # o que muda no mundo principal ao concluir
    script: MissionScript | None = None  # None = ainda não jogável


@dataclass(frozen=True)
class Saga:
    id: str
    titulo: str
    genero: str
    premissa: str
    lore: str
    atos: tuple[Ato, ...] = field(default_factory=tuple)


# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="cicatriz-ato-1",
    kind="saga",
    title="A Cicatriz do Multiverso · Ato I: O mundo das dungeons",
    place="Porto de Véspera e as Salinas do Sul",
    objective=(
        "A Ordem do Limiar procura notícias da Expedição Clepsidra, que entrou numa dungeon recém-surgida "
        "nas salinas e não voltou. Descubra o que houve antes de decidir o que fazer com a estrutura."
    ),
    beats=(
        "Na sede da Ordem do Limiar (a guilda que cartografa dungeons; 'limiar' é a soleira entre dois lugares), a mestra Odília Prumo convoca o protagonista. Prumo é o fio que mostra o que está reto: ela quer ordem e números exatos. Uma estrutura nova surgiu nas Salinas do Sul e foi apelidada de Poço Inverso.",
        "A Expedição Clepsidra (clepsidra é o relógio de água) entrou há três dias, liderada por Mirela Vau (vau: a passagem rasa por onde se atravessa um rio), e não voltou. O arquivista Tobias Sinete (sinete: o selo que garante um registro) mostra os diários dela: as datas não batem, e uma entrada está datada de duas semanas no futuro.",
        "Relatos contraditórios: Bartolo Dízimo, da Companhia Vela Parda, que financia expedições em troca da décima parte do que se acha, jura que a Clepsidra voltou ontem à noite; os guardas da estrada dizem que ninguém saiu. Recompensas e interesses comerciais disputam o protagonista.",
        "Nas salinas, o Poço Inverso desce, mas quem desce sente que está subindo. O sal ao redor cristalizou em formas de uma arquitetura que ninguém conhece. Primeiros indícios de que algo está errado com o tempo e com o lugar.",
        "Na boca do Poço, o protagonista encontra o caderno de Mirela Vau. A última página está assinada só com 'A.' e diz que outra expedição entrará depois da Clepsidra, descrevendo detalhes do próprio protagonista. Ele decide: entrar, levar o caderno à Ordem ou negociá-lo com a Vela Parda.",
    ),
    span="cerca de 8 a 10 turnos",
    recommended_level=1,
    markers=(
        ("registrosExaminados", "Registros da Clepsidra examinados", "narrativo"),
        ("relatosConfrontados", "Relatos contraditórios esclarecidos", "narrativo"),
        ("bocaDoPoco", "Boca do Poço Inverso alcançada", "narrativo"),
        ("destinoDoCaderno", "Destino do caderno de Mirela decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "bartolo",
            "perfil": "comerciante",
            "nomePublico": "Bartolo Dízimo",
            "referencia": "Bartolo Dízimo",
            "nomeReal": "Bartolo Dízimo, receptador da Clepsidra",
            "identidade": "comprou da Expedição Clepsidra, na véspera do sumiço, um fragmento de sal que marca uma hora que não existe; mente que ela voltou para esconder a compra",
            "segredo": "o fragmento está trancado no escritório da Vela Parda, junto com um recibo assinado por Mirela Vau",
            "termos": ["receptador"],
            "locais": ["vela parda", "escritorio", "companhia"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "relatosConfrontados",
            "pistas": [
                {"id": "recibo", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "Entre os papéis da Vela Parda há um recibo de compra assinado por Mirela Vau, datado da véspera do sumiço."},
                {"id": "maos", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Bartolo esfrega sal cristalizado dos dedos enquanto fala, um sal que brilha como o das salinas."},
                {"id": "versao", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Pressionado, Bartolo muda a hora em que 'viu a Clepsidra voltar' e evita olhar para a gaveta trancada."},
                {"id": "gaveta", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "A gaveta trancada do escritório está fria ao toque, como se guardasse algo que não pertence a este lugar."},
            ],
        },
    ),
    objetos=(
        {"id": "caderno_mirela", "nome": "caderno de Mirela", "termos": ["caderno", "diario"], "local": "boca do poço", "portador": ""},
    ),
    abertura=(
        "Abra o Ato I na sede da Ordem do Limiar, em Porto de Véspera. Mostre a mestra Odília Prumo e o pedido: "
        "notícias da Expedição Clepsidra. Não decida a ação do protagonista."
    ),
    lore=MITOLOGIA,
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="cicatriz-ato-2",
    kind="saga",
    title="A Cicatriz do Multiverso · Ato II: A dungeon impossível",
    place="Poço Inverso, nas Salinas do Sul",
    objective=(
        "Atravesse o Poço Inverso, descubra o destino da Expedição Clepsidra e encontre o que guarda o coração da dungeon."
    ),
    beats=(
        "Dentro do Poço, setores que não deveriam coexistir: um templo de uma civilização desaparecida, com orações a um céu de duas luas; uma fortaleza de outra época, de pedra nova e armas que ninguém fabrica; uma floresta de criaturas desconhecidas crescendo de dentro do sal.",
        "Uma região onde o tempo anda de outro jeito: uma tocha queima ao contrário, um passo dado agora deixa pegada ontem. Há escolhas de caminho, enigmas e consequências; nada obriga a lutar.",
        "Mirela Vau é encontrada viva, mas mais velha do que deveria: para ela, passaram-se anos. Ela fala da Costura como um boato e de três tipos de 'visitantes' que já viu no Poço, sem saber quem são.",
        "No coração do Poço, numa câmara de engrenagens quebradas, o Vigia do Relógio Partido, um guardião feito de bronze e sal que conta horas que não existem, bloqueia a passagem. Pode ser enfrentado, contornado com astúcia ou convencido (ele obedece a quem mostrar uma hora que ele reconheça).",
        "Na câmara está um registro de expedição na letra do próprio protagonista, datado de semanas no futuro, assinado também por 'A.'. Ele decide o que fazer com o registro: ler, guardar, destruir ou entregar à Ordem.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=2,
    final_enemy=("vigia_relogio", "Vigia do Relógio Partido", 18, 13),
    markers=(
        ("setoresAtravessados", "Setores impossíveis atravessados", "narrativo"),
        ("clepsidraEncontrada", "Destino da Clepsidra descoberto", "narrativo"),
        ("vigiaSuperado", "Vigia do Relógio Partido superado", "inimigo"),
        ("registroDoFuturo", "Destino do registro do futuro decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    objetos=(
        {"id": "registro_futuro", "nome": "registro do futuro", "termos": ["registro", "relato da expedicao"],
         "local": "câmara do relógio", "portador": ""},
    ),
    abertura=(
        "Abra o Ato II na descida do Poço Inverso: quem desce sente que sobe. Mostre o primeiro setor impossível. "
        "Não decida a ação do protagonista."
    ),
    lore=MITOLOGIA,
)

CICATRIZ = Saga(
    id="cicatriz-do-multiverso",
    titulo="A Cicatriz do Multiverso",
    genero="Mistério e fantasia cósmica",
    premissa=(
        "Durante anos, dungeons surgiram pelo mundo e a humanidade aprendeu a explorá-las, estudá-las e lucrar com elas. "
        "Ninguém sabia que eram manifestações de algo maior. Uma dungeon anormal começou a aproximar mundos que deveriam "
        "ficar separados. O mundo não está sendo invadido: está perdendo a capacidade de distinguir a própria realidade das outras."
    ),
    lore=MITOLOGIA,
    atos=(
        Ato(1, "O mundo das dungeons", "Apresentar o mundo e criar vínculo.",
            "Uma expedição desapareceu numa dungeon nova, e os registros dela falam de datas que não batem.",
            "Existem dungeons, e algumas são anormais.",
            "A Ordem do Limiar registra o Poço Inverso como a primeira dungeon anômala conhecida.",
            ATO_1),
        Ato(2, "A dungeon impossível", "Apresentar o mistério e a identidade da saga.",
            "Dentro do Poço Inverso, lugares de épocas e mundos diferentes dividem o mesmo corredor.",
            "A dungeon tem regiões de outras épocas e de outros mundos.",
            "Em Véspera, pessoas começam a lembrar de uma festa no cais que nunca aconteceu.",
            ATO_2),
        Ato(3, "A realidade começa a falhar", "Fazer a ameaça passar dos limites da dungeon.",
            "Em breve.", "As anomalias afetam o mundo principal.", ""),
        Ato(4, "Os outros mundos", "Mostrar o tamanho do universo.",
            "Em breve.", "Existem outras realidades independentes.", ""),
        Ato(5, "A guerra das intenções", "Introduzir o conflito entre as inteligências.",
            "Em breve.", "Diferentes inteligências interferem nas dungeons.", ""),
        Ato(6, "A primeira contenção", "Clímax e preparação da próxima saga.",
            "Em breve.", "A primeira dungeon foi alterada de propósito, mas a cadeia de responsáveis segue oculta.", ""),
    ),
)

SAGAS: dict[str, Saga] = {CICATRIZ.id: CICATRIZ}
ATOS: dict[str, MissionScript] = {ato.script.id: ato.script for saga in SAGAS.values() for ato in saga.atos if ato.script}


def saga_do_ato(script_id: str) -> tuple[Saga, Ato] | None:
    for saga in SAGAS.values():
        for ato in saga.atos:
            if ato.script and ato.script.id == script_id:
                return saga, ato
    return None


# --------------------------------------------------------------------------- progresso por personagem


def progresso(sheet: dict, saga_id: str) -> dict:
    campanhas = sheet.get("campanhas") if isinstance(sheet.get("campanhas"), dict) else {}
    atual = campanhas.get(saga_id) if isinstance(campanhas.get(saga_id), dict) else {}
    return {
        "concluidos": [int(n) for n in atual.get("concluidos") or []],
        "decisoes": list(atual.get("decisoes") or []),
        "revelacoes": list(atual.get("revelacoes") or []),
        "eventosGlobais": list(atual.get("eventosGlobais") or []),
    }


def estado_do_ato(saga: Saga, ato: Ato, prog: dict) -> str:
    if ato.numero in prog["concluidos"]:
        return "concluido"
    if ato.script is None:
        return "em_breve"
    anteriores = [a.numero for a in saga.atos if a.numero < ato.numero]
    return "disponivel" if all(n in prog["concluidos"] for n in anteriores) else "travado"


def publica(saga: Saga, sheet: dict | None) -> dict:
    """O que o jogador pode ver da saga (sem a bíblia do mestre)."""
    prog = progresso(sheet or {}, saga.id)
    return {
        "id": saga.id,
        "titulo": saga.titulo,
        "genero": saga.genero,
        "premissa": saga.premissa,
        "revelacoes": prog["revelacoes"],
        "eventosGlobais": prog["eventosGlobais"],
        "decisoes": prog["decisoes"],
        "atos": [
            {
                "numero": ato.numero,
                "titulo": ato.titulo,
                "resumo": ato.resumo,
                "estado": estado_do_ato(saga, ato, prog),
                "roteiroId": ato.script.id if ato.script else None,
                "nivelSugerido": ato.script.recommended_level if ato.script else None,
            }
            for ato in saga.atos
        ],
    }


def pode_jogar(sheet: dict, script_id: str) -> str:
    """'' se pode; senão o motivo."""
    achado = saga_do_ato(script_id)
    if achado is None:
        return "Ato desconhecido."
    saga, ato = achado
    estado = estado_do_ato(saga, ato, progresso(sheet, saga.id))
    if estado == "travado":
        return f"Conclua os atos anteriores de {saga.titulo} primeiro."
    if estado == "concluido":
        return "Esse ato já foi concluído por este personagem."
    return ""


def contexto_campanha(sheet: dict, script_id: str) -> dict | None:
    """O que vem dos atos anteriores para o mundo do novo ato."""
    achado = saga_do_ato(script_id)
    if achado is None:
        return None
    saga, ato = achado
    prog = progresso(sheet, saga.id)
    return {"id": saga.id, "titulo": saga.titulo, "ato": ato.numero, "atoTitulo": ato.titulo, **prog}


def formatar_campanha(campanha: dict | None) -> str:
    """Bloco do roteiro para o narrador: o que o personagem já viveu nesta saga."""
    if not campanha:
        return ""
    linhas = [f"CAMPANHA: {campanha.get('titulo')} — Ato {campanha.get('ato')}: {campanha.get('atoTitulo')}."]
    if campanha.get("revelacoes"):
        linhas.append("O protagonista já descobriu (pode usar): " + " ".join(campanha["revelacoes"]))
    if campanha.get("decisoes"):
        linhas.append("Decisões dele em atos anteriores (têm consequência aqui): " + " | ".join(campanha["decisoes"]))
    if campanha.get("eventosGlobais"):
        linhas.append("Estado do mundo principal: " + " ".join(campanha["eventosGlobais"]))
    linhas.append("Não antecipe revelações de atos seguintes.")
    return "\n".join(linhas)


def registrar_conclusao(sheet: dict, world: dict) -> dict:
    """Ato concluído: grava revelação, decisão e evento global na ficha. Idempotente."""
    campanha = world.get("campanha") if isinstance(world.get("campanha"), dict) else None
    if not campanha:
        return sheet
    achado = saga_do_ato(str(world.get("roteiroId") or ""))
    if achado is None:
        return sheet
    saga, ato = achado
    prog = progresso(sheet, saga.id)
    if ato.numero in prog["concluidos"]:
        return sheet
    prog["concluidos"] = sorted({*prog["concluidos"], ato.numero})
    prog["revelacoes"].append(ato.revelacao)
    if ato.evento_global:
        prog["eventosGlobais"].append(ato.evento_global)
    final = next((m["id"] for m in world.get("marcosConclusao") or [] if m.get("tipo") == "final"), None)
    escolha = (world.get("progressoConclusao") or {}).get(final) if final else None
    if isinstance(escolha, str) and escolha.strip():
        prog["decisoes"].append(f"Ato {ato.numero}: {escolha.strip()[:160]}")
    novo = dict(sheet)
    campanhas = dict(novo.get("campanhas") or {})
    campanhas[saga.id] = prog
    novo["campanhas"] = campanhas
    return novo
