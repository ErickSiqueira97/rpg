"""Etapas do turno solo depois da narração (Plano de melhoria de 15/12, item 3).

O `Narrator._turno` era uma função só, de complexidade 93. As partes que não falam com a IA nem mandam eventos
para a tela vivem aqui, uma por etapa, cada uma com a mesma ordem e as mesmas regras de antes:
montar o mundo depois do patch do narrador, registrar a derrota, pagar o guardião e pagar a conclusão.
"""

from __future__ import annotations

from app.frases import runas as rotulo_runas
import re
import unicodedata
from dataclasses import dataclass, replace

from app.engine import pergaminhos
from app.engine.sheet import grant_xp, recompute_pe
from app.plans import day_key
from app.sagas import nomes_do_elenco, registrar_conclusao
from app.engine.npcs import mundo_publico, ocultar, ocultar_no_patch, termos_secretos, vazamentos
from app.engine.resolve import acao_repetida, contradicts
from app.local_da_cena import local_recusado
from app.narrador_unico import acao_sem_risco
from app.prosa_limpa import limpar_prosa, troca_de_pessoa
from app.story import (
    apply_engine_updates,
    apply_patch,
    cd_do_turno,
    moralizes,
    nomes_da_cena,
    preencher_cd_vazia,
    repete_abertura,
    separar_nomes_colados,
    strip_moralizing,
    use_character_name,
    validate_narrator_patch,
)
from app import memory as memoria
from app.wallet import pagar_recompensa


def anotar_evento(world: dict, linha: str, tipo: str = "recompensa") -> None:
    """Uma linha no registro de eventos do mundo (os 40 mais recentes)."""
    world["eventos"] = [*(world.get("eventos") or []), {"estado": "registrado", "tipo": tipo,
                                                         "titulo": linha, "descricao": linha}][-40:]


# --------------------------------------------------------------------------- antes do árbitro
def resposta_do_motor(resolved: dict) -> bool:
    """O motor respondeu sem resolver a ação (``repetida``): a pergunta antes de cobrar (cartão 150: em quem vai a
    cura, "isso é um ataque?", atacar ou fugir), o "nada mudou" da repetição, a resposta à Inspiração. Nada rolou nem
    foi cobrado: a resposta é do motor, sem IA e sem gastar turno. Cartão 338: o mesmo contrato no solo
    (app/narrator.py) e na mesa em grupo (app/grupo_narracao.py) — a sala muda só a presença dos jogadores."""
    return bool(resolved.get("repetida"))


def resposta_sem_ia(mundo: dict, texto: str) -> bool:
    """O motor responde sem IA e sem gastar turno: a ação repetida (v99) ou a resposta à oferta de Inspiração
    (Fase 2, Prompt 1: aceitar ou recusar é parte da rolagem que falhou, não uma ação nova)."""
    from app.engine.oferta_inspiracao import resposta

    return acao_repetida(mundo, texto) or bool(resposta(mundo, texto))


def motivo_para_pular(mundo_antes: dict, texto_acao: str, *, abertura: bool, encerrar: bool) -> tuple[str, bool]:
    """Por que o turno não chama o árbitro ("" = chama). Devolve (motivo, se a narração é curta)."""
    caido = int(mundo_antes.get("vida") or 0) <= 0 and not mundo_antes.get("morto")
    if encerrar:
        return "encerrar", False  # botão "Encerrar a missão agora": nada a rolar
    if abertura:
        return "abertura", False
    if resposta_sem_ia(mundo_antes, texto_acao):
        return "repetida", False
    if caido:
        return "caido", False
    if pergaminhos.citado(mundo_antes, texto_acao):
        return "pergaminho", False  # o motor já sabe qual técnica resolver: não há intenção a decidir
    if acao_sem_risco(mundo_antes, texto_acao):
        return "sem_risco", True
    return "", False


def cena_repetida(parsed):
    """Ação repetida: resposta curta, sem IA, sem mudar o mundo."""
    curta = "Insistir do mesmo jeito não muda nada. Escolha outro caminho ou escreva o seu."
    return replace(parsed, narrative=curta, beat="Insistiu na mesma ação, sem mudança.", patch={})


_FRASE_INSPIRACAO = {
    "sucesso": "Você respira fundo e tenta outra vez. Desta vez, dá certo.",
    "falha": "Você respira fundo e tenta outra vez, com tudo o que tem. Ainda não basta.",
    None: "Você guarda a Inspiração para outra hora. O resultado fica como estava.",
}


def cena_de_reserva(parsed, *, repetida: bool, reserva: bool, encerrar: bool, resolved: dict, mundo: dict,
                    texto_jogador: str, texto_fim: str):
    """A cena curta da ação repetida ou a narração de reserva do próprio resultado. Devolve (cena, se é reserva)."""
    if repetida and not reserva and resolved.get("confirmar"):
        # "Isso é um ataque?": a própria pergunta do motor é a cena; nada aconteceu no mundo.
        pergunta = next((linha for linha in resolved.get("linhas") or [] if "Isso é um ataque" in str(linha)), "")
        texto = pergunta.replace("⚠️", "").strip() or "Antes de agir: isso é um ataque?"
        return replace(parsed, narrative=texto, beat="Pediu confirmação antes de atacar.", patch={}), True
    if repetida and not reserva and resolved.get("inspiracaoResposta"):
        # Fase 2, Prompt 1: a resposta à oferta de Inspiração sai sem IA. As linhas do motor já vão no topo (texto_da_cena);
        # a prosa é uma frase própria do resultado, não a linha do rolamento repetida (Nota 91).
        resultado = (resolved.get("rolagem") or {}).get("resultado")
        return replace(parsed, narrative=_FRASE_INSPIRACAO.get(resultado, _FRASE_INSPIRACAO[None]),
                       beat="Respondeu à oferta de Inspiração.", patch={}), True
    if repetida and not reserva:
        return cena_repetida(parsed), True
    if not reserva:
        return parsed, False
    reserva_texto = texto_fim if encerrar else memoria.narrativa_de_reserva(resolved, mundo, texto_jogador)
    return replace(parsed, narrative=reserva_texto, beat=reserva_texto, patch={}), True


# --------------------------------------------------------------------------- validadores da cena
@dataclass
class ConferenciaCena:
    """Validadores da cena (motor, segredos, abertura, memória, sermão) e as correções do próprio motor."""
    resolved: dict
    world: dict
    abertura: bool
    texto_jogador: str
    progresso: dict
    conhecimento: object
    certezas: object
    abertura_gravada: str
    vida_antes: int
    personagem: str = ""

    def problemas(self, cena) -> dict:
        achados: dict = {}
        if contradicts(cena.narrative, self.resolved):
            achados["contradiz"] = True
        if vazamentos(cena.narrative, self.world):
            achados["segredo"] = True
        if not self.abertura and repete_abertura(cena.narrative, self.abertura_gravada):
            achados["abertura"] = True
        memoria_problemas = memoria.validar(
            cena.narrative, world=self.world, resolved=self.resolved, conhecimento=self.conhecimento,
            missao_encerra=memoria.conclusao_aceita(self.world, cena.patch, self.texto_jogador, self.abertura,
                                                    self.progresso),
            certezas=self.certezas, vida_antes=None if self.abertura else self.vida_antes,
        ) + local_recusado(self.world, cena.patch, self.texto_jogador, abertura=self.abertura, progresso=self.progresso)
        if memoria_problemas:
            achados["memoria"] = memoria_problemas
        if moralizes(cena.narrative):
            achados["sermao"] = True
        if troca_de_pessoa(cena.narrative, self.personagem):
            achados["pessoa"] = True  # só pede a reescrita; sem ela, a cena fica (não vira a narração segura)
        return achados

    def corrigir(self, parsed, problemas: dict, reescrita_ok: bool):
        """Sem reescrita boa: as correções do próprio motor. Devolve (cena, se a narração vale para a memória)."""
        if not problemas or reescrita_ok:
            return parsed, True
        narracao_valida = True
        if problemas.get("abertura") or problemas.get("memoria"):
            # Não aceita a contradição nem muda o mundo com base nela.
            parsed = replace(parsed, narrative=memoria.narrativa_segura(self.resolved, self.world, self.texto_jogador),
                             beat="", patch={})
            narracao_valida = not problemas.get("memoria")
        if moralizes(parsed.narrative):
            cleaned = strip_moralizing(parsed.narrative)
            parsed = replace(parsed, narrative=cleaned or "A cena segue; quem ouviu reage do seu jeito.")
        return parsed, narracao_valida

    def ocultar_segredos(self, parsed):
        if vazamentos(parsed.narrative, self.world) or termos_secretos(self.world):
            parsed = replace(
                parsed,
                narrative=ocultar(parsed.narrative, self.world),
                beat=ocultar(parsed.beat, self.world),
                patch=ocultar_no_patch(parsed.patch, self.world),
            )
        return parsed


# --------------------------------------------------------------------------- texto que vai para a tela
_LINHA_DA_ESCOLHA = "⚖️ Escolha: "


def _sem_pontuacao(texto: str) -> str:
    """Minúsculas, sem acento, só letras e números com um espaço entre as palavras."""
    base = unicodedata.normalize("NFD", texto.lower())
    base = "".join(c for c in base if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", base))


def sem_pergunta_repetida(linhas: list[str], prosa: str) -> list[str]:
    """Cartão 378 (R26): a linha "⚖️ Escolha: <pergunta>" sai quando a narração deste turno já escreveu a mesma
    pergunta; o jogador lia a pergunta duas vezes seguidas. Os botões da escolha (``escolhaAberta``) não dependem da
    linha, e a narração que traz a pergunta apresenta quem ela nomeia (o mesmo papel da linha no cartão 159)."""
    corpo = _sem_pontuacao(prosa or "")
    if not corpo:
        return linhas

    def repetida(linha: str) -> bool:
        if not linha.startswith(_LINHA_DA_ESCOLHA):
            return False
        pergunta = _sem_pontuacao(linha[len(_LINHA_DA_ESCOLHA):])
        return bool(pergunta) and pergunta in corpo

    return [linha for linha in linhas if not repetida(linha)]


def texto_da_cena(narrative: str, personagem: str, usuario: str, locked_world: dict, resolved: dict) -> tuple[str, bool]:
    """O nome do personagem no lugar do usuário, nomes colados separados e as linhas do motor no topo.

    Devolve (texto, se mudou algo que pede trocar o que já foi mostrado)."""
    from app.genero import ajustar

    sheet = resolved.get("sheet") if isinstance(resolved.get("sheet"), dict) else None
    # Auditoria de UX (A03/A04): a prosa sai sem emoji e sem o menu da escolha entre parênteses.
    limpa = limpar_prosa(narrative, resolved.get("mundo") or locked_world)
    prosa_limpa = limpa != narrative
    no_genero = ajustar(limpa, sheet)  # reteste do Bambu (22/12): a heroína no feminino também na prosa
    genero_corrigido = no_genero != limpa or prosa_limpa
    narrative = use_character_name(no_genero, personagem, usuario)
    separado = separar_nomes_colados(narrative, nomes_da_cena(locked_world, resolved.get("mundo") or {}, extras=(personagem,)))
    cd = cd_do_turno(resolved) or ((locked_world.get("prova") or {}).get("cd") if isinstance(
        locked_world.get("prova"), dict) else None)
    separado = preencher_cd_vazia(separado, cd)
    espacos_corrigidos = separado != narrative
    narrative = separado
    linhas = sem_pergunta_repetida([line for line in (resolved.get("linhas") or []) if line], narrative)
    if linhas:
        narrative = "\n".join([*linhas, "", narrative])
    return narrative, bool(linhas) or espacos_corrigidos or genero_corrigido


def beat_da_cena(beat: str, recusada: bool, personagem: str, usuario: str) -> str:
    """A linha do resumo deste turno (a recusa da moderação não deixa o texto recusado no resumo).

    O nome do herói colado na palavra vizinha ("Playtest Farolaproxima-se", playtest de 21/12) é separado aqui também:
    o resumo volta ao narrador como memória e não passava por ``separar_nomes_colados``."""
    linha = use_character_name("A cena foi interrompida." if recusada else beat, personagem, usuario)
    return separar_nomes_colados(linha, [personagem]) if linha and not recusada else linha


def titulo_da_aventura(titulo: str, world: dict) -> str:
    saga_name = world.get("saga")
    if saga_name and saga_name != "a revelar":
        return str(saga_name)[:80]
    return titulo


def campos_do_mundo(world: dict, summary: str, title: str, premio_guardiao: dict | None) -> dict:
    """A parte do evento "done" que vem do mundo gravado."""
    return {
        "mundo": mundo_publico(world),
        "resumo": summary,
        "titulo": title,
        "objetivo": world.get("objetivo"),
        "objetivoStatus": world.get("objetivoStatus") or "ativa",
        "objetivoOriginal": world.get("objetivoOriginal"),
        "recompensa": premio_guardiao["linha"] if premio_guardiao else None,
    }


def com_falantes(parsed, locked_world: dict, texto_jogador: str, personagem: str) -> dict:
    """O patch do narrador com quem falou na cena e ele esqueceu de listar (bug 13). Sem lista no patch, a lista
    nova leva também quem já estava presente, para ninguém sair do painel por isso."""
    from app.story import falantes_da_cena

    patch = dict(parsed.patch or {})
    inimigos = [str(i.get("nome")) for i in locked_world.get("inimigos") or [] if isinstance(i, dict)]
    novos = falantes_da_cena(parsed.narrative, texto_jogador, [personagem, *inimigos])
    lista = patch.get("npcs") if isinstance(patch.get("npcs"), list) else None
    base = lista if lista is not None else [n for n in locked_world.get("npcs") or [] if isinstance(n, dict) and n.get("presente")]
    conhecidos = {str(n.get("nome") or "").casefold() for n in base if isinstance(n, dict)}
    faltam = [{"nome": nome} for nome in novos if nome.casefold() not in conhecidos]
    if faltam:
        patch["npcs"] = [*base, *faltam]
    return patch


# --------------------------------------------------------------------------- mundo depois do narrador
def montar_mundo(*, character, memory: dict, locked_world: dict, patch_narrador: dict, texto_jogador: str,
                 abertura: bool, progresso: dict, protegidos: tuple[str, ...]) -> tuple[dict, dict]:
    """O patch do narrador validado e aplicado sobre o mundo travado pelo motor. Devolve (mundo, patch)."""
    patch, engine_updates = validate_narrator_patch(locked_world, patch_narrador, texto_jogador,
                                                    abertura=abertura, progresso=progresso)
    world = apply_patch(locked_world, patch)
    for field in protegidos:
        if field in locked_world:
            world[field] = locked_world[field]
    apply_engine_updates(world, engine_updates)
    # Desfecho: liga/desliga, conta os turnos sem decisão e guarda o recado da recusa (app/desfecho.py).
    # Cartão 441: o "antes" é o mundo de antes do turno (memory), como na mesa (app/grupo_narracao.py) e nos pontos
    # abaixo. O travado já traz o que o motor fez (avanço com custo, identidade pelas pistas, a própria rede do turno
    # parado): comparado com ele, o passo que o motor andou não contava e o turnosSemMarco seguia subindo.
    from app.desfecho import atualizar as atualizar_desfecho

    antes_do_turno = memory.get("mundo") or locked_world
    atualizar_desfecho(world, antes_do_turno, engine_updates)
    # Pontos de interesse: visto/achado, turnos parados e o intervalo do rumo (app/pontos.py).
    # A comparação é com o mundo de antes do turno (memory), não com o já resolvido pelo motor.
    from app.pontos import atualizar as atualizar_pontos

    atualizar_pontos(world, memory["mundo"], texto_jogador)
    _painel_de_sombras(world, character.sheet)
    # Cartão 441: o lugar de antes do turno. O botão do mapa muda o local no motor, e o travado já vinha com o lugar
    # novo: o herói "não se movia" para a presença, e quem estava na cena de antes ia junto para a nova.
    memoria.sincronizar_presenca(world, str(antes_do_turno.get("local") or antes_do_turno.get("lugar") or ""),
                                 patch, texto_jogador)
    if locked_world.get("roteiroId"):
        world["lugar"] = locked_world.get("lugar")
        world["missoes"] = locked_world.get("missoes") or []
    if locked_world.get("derrota"):
        _marcar_derrota(world, locked_world)
    return world, patch


def _painel_de_sombras(world: dict, sheet) -> None:
    # Pastor de Sombras: o painel (chips "Chamar sombras"/"Erguer sombra") vale também quando a luta
    # começou pela narração, depois do motor (app/engine/sombras.py).
    from app.engine import sombras as sombras_motor

    if sombras_motor.e_pastor(sheet):
        from app.engine.resolve import _in_combat

        em_luta = _in_combat(world)
        sombras_motor.fim_de_combate(world, em_luta)
        world["sombras"] = sombras_motor.painel(world, sheet, em_luta)


def _marcar_derrota(world: dict, locked_world: dict) -> None:
    world["objetivoStatus"] = "falhou"
    world["missoes"] = locked_world.get("missoes") or []
    world["historicoDerrotas"] = locked_world.get("historicoDerrotas") or []
    events = list(world.get("eventos") or [])
    latest_defeat = (world.get("historicoDerrotas") or [{}])[-1]
    reason = latest_defeat.get("motivo") or "Missão perdida."
    if not any(item.get("tipo") == "derrota" and item.get("descricao") == reason
               for item in events if isinstance(item, dict)):
        events.append(
            {
                "estado": "registrado",
                "tipo": "derrota",
                "titulo": "Personagem derrotado",
                "descricao": reason,
                "local": world.get("lugar") or "",
                "quando": world.get("quando") or "",
            }
        )
    world["eventos"] = events[-40:]


# --------------------------------------------------------------------------- derrota na Guilda
def derrota_na_guilda(sheet: dict, character, locked_world: dict, saga_id: str, now: int) -> tuple[dict, list[str], bool]:
    """A derrota fica no registro (uma vez por aventura); não muda o rank (Fase 4 decide).

    Devolve (ficha, linhas da queda de rank, se registrou)."""
    from app.guilda import rank_de_roteiro, registrar_feitos
    from app.missions import mission_by_id

    roteiro_id = str(locked_world.get("roteiroId") or "")
    roteiro_derrota = mission_by_id(roteiro_id)
    if roteiro_derrota is None or roteiro_id.startswith("rotina-"):
        return sheet, [], False
    sheet = registrar_feitos(sheet, [{"tipo": "derrota", "id": saga_id, "nome": roteiro_derrota.title,
                                      "rank": rank_de_roteiro(roteiro_derrota),
                                      "contrato": roteiro_derrota.contrato}], now)
    linhas_queda: list[str] = []
    if roteiro_derrota.contrato:
        # Fase 4: derrotas seguidas em contratos do próprio rank derrubam uma letra.
        from app.guilda import aplicar_queda

        sheet, linhas_queda = aplicar_queda(sheet, character.attributes, agora=now)
    return sheet, linhas_queda, True


def vida_com_maximo_da_ficha(world: dict, vida_max_ficha) -> tuple[int, int]:
    """PV da missão com o máximo atual da ficha (bug 11 de 15/12).

    O mundo salvo só reaprende a vida máxima no próximo turno; quem subiu de nível em outra aventura
    via 5/11 no saguão e 19/19 na ficha. O máximo vem da ficha e a vida não passa dele.
    """
    maximo = int(vida_max_ficha or 0) or int(world.get("vidaMax") or 0)
    return min(int(world.get("vida") or 0), maximo), maximo


def sincronizar_vida_max(world: dict, sheet: dict) -> None:
    """Antes de resolver o turno, o mundo da missão usa a vida máxima atual da ficha."""
    if world.get("vida") is not None and (sheet or {}).get("vidaMax"):
        world["vida"], world["vidaMax"] = vida_com_maximo_da_ficha(world, sheet["vidaMax"])


# --------------------------------------------------------------------------- guardião
def pagar_guardiao(store, user, character, world: dict, saga_id: str, sheet: dict) -> tuple[dict, dict | None]:
    """Inimigo final caído ou superado: XP e um item pequeno na hora, com uma linha de resumo."""
    from app.poderes_mundo import entregar_na_mochila, recompensa_do_guardiao

    premio = recompensa_do_guardiao(world)
    if not premio:
        return sheet, None
    sheet = grant_xp(sheet, premio["xp"], character.attributes["vigor"])
    sheet = recompute_pe(sheet, character.attributes)
    world["vidaMax"] = sheet.get("vidaMax") or world.get("vidaMax")
    # O item entra já na mochila do herói (a da cidade), uma vez por missão (chave
    # idempotente), e também na da missão para poder ser usado agora. A foto do
    # início da missão ganha o item junto: no fim, a diferença não o soma de novo.
    _res, mochila = store.mutate_satchel(
        user.id, character.id,
        lambda satchel: entregar_na_mochila(satchel, f"guardiao:{saga_id}", premio["item"]),
    )
    if mochila is not None:
        character.satchel = mochila
    world["inventario"] = [*(world.get("inventario") or []), premio["item"]]
    from app.recompensa import registrar_item

    registrar_item(world, premio["item"], "guardião vencido")  # Fase 2, item 19: entra na revelação do fim
    if isinstance(world.get("mochilaInicial"), dict):
        inicial = dict(world["mochilaInicial"])
        inicial["inventario"] = [*(inicial.get("inventario") or []), premio["item"]]
        world["mochilaInicial"] = inicial
    world["recompensaGuardiaoPaga"] = True
    world["xpGuardiao"] = int(premio["xp"])
    anotar_evento(world, premio["linha"])
    return sheet, premio


# --------------------------------------------------------------------------- conclusão
def fechar_registro(world: dict) -> None:
    """Cartão 316: a conclusão fecha o registro da missão (`missoes[].status`). Antes o Quati ficou com a recompensa
    paga e a missão "ativa" no registro, que o narrador lê como missão em curso."""
    world["missoes"] = [{**m, "status": "concluida"} if isinstance(m, dict) else m for m in world.get("missoes") or []]


def conclusao_pendente(world: dict) -> bool:
    return bool(world.get("objetivoStatus") == "concluida" and world.get("recompensaElegivel")
                and not world.get("xpPago"))


def pagar_conclusao(store, settings, user, character, world: dict, memory: dict, saga_id: str,
                    sheet: dict, now: int) -> dict:
    """Missão (ou ato) concluída: XP, Runas, feitos da Guilda, poderes da história e a carteira. Devolve a ficha."""
    from app import rotina

    e_rotina = rotina.eh_rotina(str(world.get("roteiroId") or ""))
    ficha_antes = dict(sheet)
    eventos_antes = len(world.get("eventos") or [])
    inventario_antes = list(world.get("inventario") or [])
    sheet, premio, rotina_sem_pagamento = _xp_da_conclusao(settings, character, world, memory, saga_id,
                                                           sheet, now, e_rotina)
    sheet = _chamado_da_conclusao(character, world, sheet)
    uma_linha_de_xp(world, eventos_antes)
    # Ato de saga concluído: revelação, decisão e evento global vão para a ficha.
    lembrancas = {nome: store.npc_knowledge(saga_id, nome) for nome in nomes_do_elenco(world)}
    sheet = registrar_conclusao(sheet, world, lembrancas)
    sheet = _feitos_da_conclusao(world, memory, saga_id, sheet, now, e_rotina)
    sheet = _promocao_da_conclusao(character, world, sheet, now, e_rotina)
    # Poderes e itens que a história declara (plano de poderes, Etapa 5).
    from app.poderes_mundo import conceder_recompensas

    for linha in conceder_recompensas(sheet, world, str(world.get("roteiroId") or "")):
        anotar_evento(world, linha)
    sheet, runas_achado = _achado_epico(character, world, memory, saga_id, sheet, premio, e_rotina, rotina_sem_pagamento)
    world["vidaMax"] = sheet.get("vidaMax") or world.get("vidaMax")
    stage = int(sheet.get("estagio") or 0)
    if stage < 3 and int(sheet.get("nivel") or 1) >= (5, 11, 17)[stage]:
        sheet["ritoPronto"] = True
    # Recompensa paga na carteira, uma única vez por missão (chave idempotente): só Runas para o personagem.
    # Diamante não sai de conclusão nenhuma (Cartão 128); o campo antigo de um mundo salvo antes não volta à tela.
    world.pop("diamantesGanhos", None)
    if not rotina_sem_pagamento:
        reward = pagar_recompensa(store, character_id=character.id,
                                  tipo=memory.get("tipo") or "missao", missao_id=saga_id, now=now,
                                  runas=premio["runas"] + runas_achado)
        world["runas"] = reward["runas"]
        # Cartão 122: a Pedra de Evolução (teto 1/dia/conta) e a elemental caem só na conclusão paga.
        from app.evolucao import entregar_pedras

        pedras = entregar_pedras(store, user.id, saga_id, world, memory.get("tipo") or "missao", now)
        world["pedrasGanhas"] = {k: pedras[k] for k in ("evolucao", "teto", "elemento")}
        for linha in pedras["linhas"]:
            anotar_evento(world, linha)
    _ganhos_da_conclusao(world, ficha_antes, sheet, eventos_antes, premio, rotina_sem_pagamento)
    from app.recompensa import montar

    # Fase 2, Frente C: a revelação da tela de recompensas (itens por raridade, contadores e o nível).
    montar(world, ficha_antes, sheet, {**premio, "runas": int(premio.get("runas") or 0) + runas_achado},
           inventario_antes=inventario_antes, achado=str(world.get("_achadoNome") or ""), pago=not rotina_sem_pagamento)
    world.pop("_achadoNome", None)
    if (memory.get("tipo") or "missao") != "saga":
        world["exaustao"] = 0
        world["formas"] = []
        world["vidaTemp"] = 0
    return sheet


_XP_DO_POCO = re.compile(r" \(\+(\d+) XP\)")


def uma_linha_de_xp(world: dict, eventos_antes: int) -> None:
    """Fase 1d (missão solo): o fim mostrava três linhas de XP (missão, guardião e Chamado do Poço). Agora o XP sai
    numa linha só, itemizada uma vez: "+40 XP: missão de rank E +30 · Chamado do Poço +10 (o guardião deu +12 na
    luta)". As linhas do Poço ficam, sem o número repetido."""
    eventos = world.get("eventos") or []
    novos = eventos[eventos_antes:]
    linha_missao = next((e for e in novos if isinstance(e, dict) and str(e.get("titulo") or "").startswith("+")
                         and " XP (missão" in str(e.get("titulo") or "")), None)
    if linha_missao is None:
        return
    poco = 0
    for e in novos:
        titulo = str(e.get("titulo") or "") if isinstance(e, dict) else ""
        achado = _XP_DO_POCO.search(titulo)
        if titulo.startswith("🕳️") and achado:
            poco += int(achado.group(1))
            e["titulo"] = e["descricao"] = _XP_DO_POCO.sub("", titulo)
    texto = str(linha_missao["titulo"])
    casou = re.match(r"\+(\d+) XP \((missão de rank [^)]+)\)(.*)$", texto)
    if not casou:
        return
    missao, rotulo, resto = int(casou.group(1)), casou.group(2), casou.group(3)
    partes = [f"{rotulo} +{missao}"] + ([f"Chamado do Poço +{poco}"] if poco else [])
    guardiao = int(world.get("xpGuardiao") or 0)
    # Na mesa o guardião é pago no encerramento. No solo já entrou durante a luta.
    total = missao + poco
    if guardiao and world.get("heroisNaMesa"):
        total += guardiao
        partes.append(f"guardião +{guardiao}")
    elif guardiao:
        resto += f" (o guardião deu +{guardiao} na luta)"
    linha = f"+{total} XP: " + " · ".join(partes) + resto
    linha_missao["titulo"] = linha_missao["descricao"] = linha
    # Cartão 282: as mesmas parcelas, em dado, para a revelação do fim (app/recompensa.py) itemizar o XP.
    world["xpParcelas"] = [{"rotulo": rotulo[:1].upper() + rotulo[1:], "xp": missao}] + (
        [{"rotulo": "Chamado do Poço", "xp": poco}] if poco else [])


def _ganhos_da_conclusao(world: dict, ficha_antes: dict, sheet: dict, eventos_antes: int, premio: dict,
                        rotina_sem_pagamento: bool) -> None:
    """O que a conclusão rendeu, para a tela de fim (playtest de 15/12: Runas e nível sem aviso): XP, Runas, a
    subida de nível com o ganho de PV, o Chamado do Poço (explicado na primeira vez) e itens. Campo novo, opcional."""
    from app.engine.explicar import explicar_primeira_vez, linha_de_nivel

    linhas = [str(e.get("titulo") or "") for e in (world.get("eventos") or [])[eventos_antes:] if isinstance(e, dict)]
    linhas = [linha for linha in linhas if linha]
    if not rotina_sem_pagamento and int(premio.get("runas") or 0) > 0:
        linhas.insert(1 if linhas else 0, f"+{rotulo_runas(int(premio['runas']))} (já na carteira: {int(world.get('runas') or 0)})")
    nivel = linha_de_nivel(ficha_antes, sheet)
    if nivel:
        linhas.append(nivel)
        anotar_evento(world, nivel)
    linhas += explicar_primeira_vez(linhas, sheet)
    from app.escolhas import eco

    linhas += eco(world)  # Fase 2, item 17: "Porque você poupou X, Y aconteceu"
    world["ganhosDaConclusao"] = linhas


def _achado_epico(character, world: dict, memory: dict, saga_id: str, sheet: dict, premio: dict, e_rotina: bool,
                  rotina_sem_pagamento: bool) -> tuple[dict, int]:
    """A chance de um épico cair (app/achado_epico.py). O item vai para a mochila da missão; quem já tem todos
    recebe Runas, pagas junto com a recompensa. Devolve (ficha, Runas a mais)."""
    from app import achado_epico

    if rotina_sem_pagamento or world.get("prova") or world.get("pvp") or world.get("treino"):
        return sheet, 0
    roteiro_id = str(world.get("roteiroId") or "")
    tipo = "saga" if memory.get("tipo") == "saga" else ("rotina" if e_rotina else "missao")
    # Fase 1e: os freios do XP valem no sorteio (repetição, acima da faixa, bônus de fim só na primeira vez).
    vezes_antes = 0 if e_rotina else int(premio.get("vezesAntes") or 0)
    fim = tipo == "saga" and achado_epico.ultimo_ato_da_saga(roteiro_id) and vezes_antes == 0
    nivel = int(premio.get("nivel") or sheet.get("nivel") or 1)
    pct = achado_epico.chance(tipo, premio.get("rank"), ultimo=fim, vezes_antes=vezes_antes, nivel=nivel)
    sheet, achado = achado_epico.sortear(sheet, f"epico:{character.id}:{saga_id}:{roteiro_id}", pct,
                                         achado_epico.ids_que_tem(world), premio.get("rank"), ultimo=fim, nivel=nivel)
    if achado is None:
        return sheet, 0
    if achado.get("nome"):
        world["inventario"] = [*(world.get("inventario") or []), achado["nome"]]
        world["_achadoNome"] = achado["nome"]
    anotar_evento(world, achado["linha"])
    return sheet, int(achado.get("runas") or 0)


def _premio_da_conclusao(settings, world: dict, memory: dict, saga_id: str, sheet: dict, now: int,
                         e_rotina: bool) -> tuple[dict, dict, str, bool, bool]:
    """XP e Runas pelo rank da missão (plano de progressão, fase 2), com freio de nível e de repetição.

    Devolve (ficha, prêmio, chave da conclusão, se já fora concluído, se a rotina passou do limite pago)."""
    from app import rotina
    from app.missions import mission_by_id
    from app.progressao import contornados, rank_do_roteiro, recompensa_de_conclusao, turnos_do_mundo, vezes_concluido
    from app.sagas import progresso, saga_do_ato

    roteiro_id = str(world.get("roteiroId") or "")
    tipo_conclusao = "saga" if memory.get("tipo") == "saga" else ("rotina" if e_rotina else "missao")
    ato_da_saga = saga_do_ato(roteiro_id) if tipo_conclusao == "saga" else None
    ja_concluido = bool(ato_da_saga) and ato_da_saga[1].numero in progresso(sheet, ato_da_saga[0].id)["concluidos"]
    chave_conclusao = roteiro_id or saga_id
    # Rotina não tem freio de repetição (ela se repete por natureza): o limite é de 3 pagas por dia.
    premio = recompensa_de_conclusao(
        rank_do_roteiro(mission_by_id(roteiro_id)), tipo_conclusao, int(sheet.get("nivel") or 1),
        0 if e_rotina else vezes_concluido(sheet, chave_conclusao, ja_concluido=ja_concluido),
        contornados(world), None if world.get("prova") else turnos_do_mundo(world))  # a Prova tem etapas fixas
    rotina_sem_pagamento = False
    if e_rotina:
        hoje = day_key(now, settings.day_offset_hours)
        if rotina.restantes_hoje(sheet, hoje) <= 0:
            rotina_sem_pagamento = True
            premio = {**premio, "xp": 0, "runas": 0,
                      "motivo": f"limite de {rotina.LIMITE_PAGO_DIA} contratos de rotina pagos por dia"}
        else:
            sheet = rotina.marcar_paga(sheet, hoje)
    extra = int(world.get("runasDaEscolha") or 0)
    if extra and int(premio.get("runas") or 0) > 0:
        # Fase 2, item 17: a escolha consequente soma as Runas dela, só quando a missão ainda paga (sem farm).
        premio = {**premio, "runas": int(premio["runas"]) + extra}
    return sheet, premio, chave_conclusao, ja_concluido, rotina_sem_pagamento


def _xp_da_conclusao(settings, character, world: dict, memory: dict, saga_id: str, sheet: dict, now: int,
                     e_rotina: bool) -> tuple[dict, dict, bool]:
    from app.ganchos import registrar_eco
    from app.progressao import marcar_conclusao, teto_no_premio

    sheet, premio, chave_conclusao, ja_concluido, rotina_sem_pagamento = _premio_da_conclusao(
        settings, world, memory, saga_id, sheet, now, e_rotina)
    # Teto diário por faixa, desde o nível 1 (app/progressao.py): um nível por dia do 1 ao 4, meio nível do 5 ao 10,
    # um sexto de nível do 11 em diante. O que passa do orçamento do dia paga 10%. Modo único: o XP é o do prêmio,
    # sem multiplicador de dificuldade (xp_da_missao saiu junto com o seletor).
    xp_ganho, sheet, premio = teto_no_premio(sheet, premio, premio["xp"], day_key(now, settings.day_offset_hours))
    sheet = grant_xp(sheet, xp_ganho, character.attributes["vigor"])
    sheet = recompute_pe(sheet, character.attributes)
    sheet = marcar_conclusao(sheet, chave_conclusao, ja_concluido=ja_concluido)
    sheet = registrar_eco(sheet, world)  # decisão que ecoa em outro conteúdo (app/ganchos.py)
    world["xpPago"] = True
    fechar_registro(world)  # cartão 316: pago e fechado no mesmo mundo, que grava numa escrita só
    world["xpGanho"] = xp_ganho
    linha_xp = f"+{xp_ganho} XP (missão de rank {premio['rank']})"
    if rotina_sem_pagamento:
        from app.rotina import AVISO_SEM_PAGAMENTO

        linha_xp = AVISO_SEM_PAGAMENTO
    elif premio["motivo"]:
        linha_xp += f": reduzido por {premio['motivo']}"
    anotar_evento(world, linha_xp)
    return sheet, premio, rotina_sem_pagamento


def _chamado_da_conclusao(character, world: dict, sheet: dict) -> dict:
    # Chamado do Poço: "Conclua uma missão" (fora de duelo e treino, como os outros objetivos).
    if world.get("pvp") or world.get("treino"):
        return sheet
    from app.engine.chamado import registrar as registrar_chamado
    from app.progressao import MOTIVO_PRIMEIRA_CONCLUSAO, limite_do_chamado_na_primeira_conclusao

    linhas = registrar_chamado(sheet, "concluir")
    pendente = int(sheet.get("xpChamadoPendente") or 0)
    if pendente > 0:
        # Erick, 20/12: na primeira conclusão da vida, nem o Chamado leva ao nível 2. O que passa é cortado, e a linha
        # anuncia só o que foi pago.
        limite = limite_do_chamado_na_primeira_conclusao(sheet)
        pago = pendente if limite is None else min(pendente, limite)
        if pago < pendente and linhas:
            linhas[0] = (_XP_DO_POCO.sub(f" (+{pago} XP)", linhas[0])
                         + f" XP do Chamado reduzido por {MOTIVO_PRIMEIRA_CONCLUSAO}.")
        sheet.pop("xpChamadoPendente")
        sheet = recompute_pe(grant_xp(sheet, pago, character.attributes["vigor"]), character.attributes)
    for linha in linhas:
        anotar_evento(world, linha)
    return sheet


def _promocao_da_conclusao(character, world: dict, sheet: dict, now: int, e_rotina: bool) -> dict:
    """Cartão 417: cumpriu o rank seguinte com esta missão, o rank sobe na hora, sem pedir no balcão. A linha sai
    na tela do fim. A Prova dá o rank pela conta dela; rotina não sobe rank (plano de progressão, fase 3)."""
    if world.get("prova") or e_rotina:
        return sheet
    from app.guilda import promover

    sheet, linhas = promover(sheet, character.attributes, agora=now)
    for linha in linhas:
        anotar_evento(world, linha)
    return sheet


def _feitos_da_conclusao(world: dict, memory: dict, saga_id: str, sheet: dict, now: int, e_rotina: bool) -> dict:
    # Guilda: missão (ou ato), chefe e vitória sem luta confirmados pelo motor viram feitos.
    # Só registra; quem sobe o rank é _promocao_da_conclusao (cartão 417), logo depois.
    from app.guilda import feitos_da_missao, rank_de_roteiro, registrar_feitos
    from app.missions import mission_by_id

    roteiro_guilda = mission_by_id(str(world.get("roteiroId") or ""))
    # A Prova conta pelo feito "prova"; rotina não sobe rank (plano de progressão, fase 3).
    if roteiro_guilda is None or world.get("prova") or e_rotina:
        return sheet
    rank = rank_de_roteiro(roteiro_guilda)
    vitoria = [{"tipo": "vitoria", "id": saga_id, "rank": rank,
                "nome": roteiro_guilda.title, "contrato": True}] if roteiro_guilda.contrato else []
    return registrar_feitos(sheet, [*feitos_da_missao(
        world, rank=rank, nome=roteiro_guilda.title,
        tipo_missao=memory.get("tipo") or "missao"), *vitoria], now)
