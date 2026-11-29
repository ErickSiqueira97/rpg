"""Missões curtas prontas. Sagas longas, em capítulos, entram depois no mesmo registro."""

from __future__ import annotations

from dataclasses import dataclass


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
    # a queda do inimigo final ou a rendição em combate) e "final" (só depois dos outros).
    markers: tuple[tuple[str, str, str], ...] = ()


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
    span="cerca de 8 turnos",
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
        "Tico, aprendiz da guilda, está nervoso e sabe mais do que diz; pode ser convencido, intimidado ou seguido de longe.",
        "No armazém alagado do cais, o Contrabandista de Sal guarda o livro e não quer testemunhas. Pode ser enfrentado, convencido, enganado ou subornado; em desvantagem, prefere negociar ou fugir.",
        "Com o contrabandista superado (vencido, rendido ou convencido), o livro revela dívidas de gente importante do porto: devolver à guilda, entregar à guarda, queimar ou usar os segredos.",
    ),
    span="cerca de 8 a 10 turnos",
    recommended_level=1,
    final_enemy=("contrabandista_sal", "Contrabandista de Sal", 11, 12),
    markers=(
        ("ladraoIdentificado", "Ladrão identificado", "narrativo"),
        ("contrabandistaVencido", "Contrabandista superado", "inimigo"),
        ("destinoDoLivro", "Destino do livro decidido", "final"),
    ),
)

CATALOG: dict[str, MissionScript] = {STARTER.id: STARTER, SAL.id: SAL}


def mission_by_id(script_id: str | None) -> MissionScript | None:
    if not script_id:
        return None
    return CATALOG.get(script_id)


def format_script(mission: MissionScript) -> str:
    steps = "\n".join(f"{index}. {beat}" for index, beat in enumerate(mission.beats, start=1))
    level = f"Nível sugerido: {mission.recommended_level}" if mission.recommended_level else "Nível sugerido: livre"
    kind = "missão curta" if mission.kind == "missao" else "saga"
    lines = [
        f"ROTEIRO ({kind}): {mission.title}",
        f"Lugar: {mission.place}",
        f"Objetivo: {mission.objective}",
        level,
        f"Duração esperada: {mission.span}. Conduza por estes passos e aceite o que o jogador fizer.",
        steps,
        "Quando o objetivo se resolver, encerre a missão com uma cena clara e mande objetivoStatus \"concluida\".",
    ]
    if mission.id == STARTER.id:
        lines.append("Não abra a caixa no lugar do jogador; se ele abrir, mostre o conteúdo e as consequências.")
    if mission.markers:
        wanted = "; ".join(f"{key} = {label}" for key, label, _kind in mission.markers)
        lines.append(
            "Contrato de conclusão validado pelo motor: " + wanted + ". "
            "Quando cada um acontecer na história, mande em \"marcos\" a chave com true "
            "(o marco final pode levar uma frase com a escolha). O inimigo final conta como superado "
            "se cair em combate, se render, ou se o jogador o convencer, enganar ou contornar; "
            "lutar não é obrigatório."
        )
    return "\n".join(lines)


def opening_command(mission: MissionScript | None) -> str:
    if mission is None:
        return (
            "<comando_do_servidor>\n"
            "Abra a cena agora. Apresente o lugar, um NPC e um gancho. Não decida a ação do protagonista.\n"
            "</comando_do_servidor>"
        )
    return (
        "<comando_do_servidor>\n"
        f"Abra a missão «{mission.title}» agora, em {mission.place}. "
        "Mostre o lugar, o objetivo e Maíra com a caixa. Não decida a ação do protagonista. "
        "Siga o roteiro que está no contexto.\n"
        "</comando_do_servidor>"
    )
