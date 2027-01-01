"""Mesa em grupo (app/grupo.py), parte do GrupoService: a narração da rodada (árbitro, motor e narrador), invocados, ecos e a recompensa do ato."""

from __future__ import annotations

from app.frases import runas as rotulo_runas
import json
import time
from contextlib import asynccontextmanager

from app.moderation import fade_to_black
from app import caca, echo, echo_fio, mesa_couraca, mesa_escala, mesa_missoes
from app.engine.objetos import mesmo_local
from app.engine import apresentacao, fuga
from app.engine.resolve import format_locked, parse_intent, resolve_action
from app.engine.sheet import grant_xp, recompute_pe
from app.genero import ajustar_grupo, identidade_grupo
from app.gate import GateFull, GateTimeout
from app.grupo_comum import (
    _INVOCADO_SINO,
    _copia,
    GRUPO_NOTA,
    GrupoErro,
    _cena_de_reserva,
    _devolver,
    aliados_da_mesa,
    entregar_auxilios,
    _narracao_de_reserva,
    _prompt_arbitro,
    _prompt_narrador,
    _sem_repeticao,
    _sem_falas_inventadas,
    _teto_narracao,
    _visao,
)
from app.grupo_historias import CampanhaGrupo
from app.grupo_rodada import guardar_diario
from app.items import item_por_id
from app.llm import USO_DO_TURNO, NarratorUnavailable, log_narrator_failure, mensagem_ocupado, player_failure_text, resumo_da_ia
from app.marco_acao import juntar_acoes
from app.mesa_contexto import linha_do_heroi, mundo_da_mesa
from app.mesa_cosmeticos import equipada as mesa_equipada
from app.plans import day_key, effective_plan, llm_route
from app.prosa_limpa import limpar_prosa
from app.turno_etapas import resposta_do_motor
from app.story import (
    apply_engine_updates,
    apply_patch,
    format_sheet,
    format_world,
    moralizes,
    parse_narration,
    progresso_do_turno,
    strip_moralizing,
    validate_narrator_patch,
    nomes_da_cena,
    separar_nomes_colados,
)
from app.wallet import pagar_recompensa

# Fase 1d: as ações de cada herói nas rodadas narradas do ato em curso (dados da mesa), para o XP proporcional.
TURNOS_DO_ATO = "turnosAto"
# Fase 1e: as campanhas cujo item de recompensa o herói já recebeu (uma vez por herói para sempre).
CAMPO_CAMPANHAS_PREMIADAS = "campanhasPremiadas"


def _cena_echo(visao: dict, frente: str) -> dict:
    """O ECHO só recebe testemunhas situadas na frente da ação."""
    if not frente:
        return visao

    def na_frente(pessoa: dict) -> bool:
        local = pessoa.get("frente") or pessoa.get("local")
        if local:
            return mesmo_local(local, frente)
        return any(mesmo_local(lugar, frente) for lugar in pessoa.get("locais") or [])

    npcs = [n for n in visao.get("npcs") or [] if isinstance(n, dict) and na_frente(n)]
    segredos = visao.get("segredos") or {}
    atores = [a for a in segredos.get("atores") or [] if isinstance(a, dict) and na_frente(a)]
    return {**visao, "local": frente, "npcs": npcs, "segredos": {**segredos, "atores": atores}}


def _contexto_echo(store, ficha, saga_id: str, cena: dict) -> str:
    contexto = echo.contexto(store, character_id=ficha.id, personagem=ficha.name, saga_id=saga_id, world=cena)
    return "".join("\n" + titulo + "\n" + "\n".join(linhas)
                   for titulo, linhas, _ in contexto["secoes"] if linhas)


class NarracaoDaMesa:
    """Parte do GrupoService (mixin): a narração da rodada (árbitro, motor e narrador), invocados, ecos e a recompensa do ato."""

    def _desbarrar(self, grupo_id: str, rodada: int, acoes: list) -> list | None:
        """Tira da rodada as ações prontas sem turno pago (de antes do deploy, no teto) e devolve o turno.
        Devolve as ações que ficam; None quando não sobra nenhuma (a rodada não acontece)."""
        barradas = [a for a in acoes if not a["turno_dia"] and self._aviso_limite_ia(a["user_id"]) is not None]
        if not barradas:
            return acoes
        for a in barradas:
            self.store.refund_turn(a["user_id"], a["turno_dia"])
        with self.store._lock, self.db:
            self.db.executemany("UPDATE grupo_acoes SET pronto = 0, turno_dia = '' WHERE grupo_id = ? AND round = ? AND user_id = ?",
                                [(grupo_id, rodada, a["user_id"]) for a in barradas])
        return [a for a in acoes if a not in barradas] or None

    def _gravar_echo(self, grupo_id: str, rodada: int, ecos: list, now: int) -> list[str]:
        """Grava o ECHO de cada herói. Devolve as consequências tardias nomeadas (cartão 291), para o registro da mesa."""
        tardias: list[str] = []
        # A narração é coletiva. Só o resultado do motor pertence à ação individual.
        for saga_id, uid, ficha, antes, depois, resolvido, declaracao, presentes in ecos:
            registro = echo.processar_turno(
                self.store, user_id=uid, character=ficha, saga_id=saga_id, antes=antes, depois=depois,
                resolved=resolvido, player_text=declaracao, beat="", narracao_valida=False, turno=rodada,
            )
            # Heróis registram presença sem ganhar relações ou rotas de rumor de NPC.
            for escolha in registro["escolhas"]:
                if not (depois.get("furtivo") or {}).get("escondido") and "pista deixada no local" not in escolha["evidencias"]:
                    escolha["testemunhas"].update({nome: "viu" for nome in presentes})
            self.store._echo_write(self.db, saga_id, registro, now, grupo_id=grupo_id)
            tardias += echo_fio.anotar(self.store, {}, user_id=uid, character_id=ficha.id, saga_id=saga_id,
                                       consequencias=registro.get("consequencias") or [], quem=ficha.name)
        return tardias

    async def _narrar(self, grupo_id: str, abertura: bool = False, quem: str = "") -> str:
        if grupo_id in self._ocupado:
            return ""
        self._ocupado.add(grupo_id)
        grupo = self._grupo(grupo_id)
        rodada = int(grupo["round"])
        acoes = [] if abertura else self._rows(
            "SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1", (grupo_id, rodada))
        # Contador único (Fase 1d): a ação pronta já pagou o turno da rodada (consume_turn no "Marcar pronto"), então
        # jogar solo depois não a tira da rodada. Só sai a ação pronta sem turno pago (de antes do deploy, no teto).
        acoes = self._desbarrar(grupo_id, rodada, acoes)
        if acoes is None:
            self._ocupado.discard(grupo_id)
            return ""
        salvo, resultado, sem_ia = False, "", False
        narrada = ""  # o texto gravado nesta chamada (a pré-síntese da voz do bot agenda a partir dele)
        try:
            campanha = self._campanha(grupo)
            indice = int(grupo["ato"] or 0)
            ato = campanha.atos[indice]
            historia = ato.script
            mundo = json.loads(grupo["world_json"])
            dados = json.loads(grupo["dados_json"] or "{}")
            if abertura:
                if indice in (dados.get("aberturas") or []):
                    # Uma abertura por cena (ato): repetir a chamada não regera nem regrava o texto.
                    salvo = True
                    return ""
                dados["aberturas"] = [*(dados.get("aberturas") or []), indice]
                # XP proporcional ao jogado (Fase 1d): cada ato nasce com o contador de ações de cada herói zerado.
                dados[TURNOS_DO_ATO] = {}
            membros = {m["user_id"]: m for m in self._membros(grupo_id) if m["state"] == "aceito"}
            fichas = {uid: self._personagem(uid, m["character_id"]) for uid, m in membros.items()}
            nomes = {uid: f.name for uid, f in fichas.items()}
            nomes_frente = {f: n for f, n in ato.frentes}
            por_assento = sorted(acoes, key=lambda a: membros.get(a["user_id"], {"seat": mesa_escala.TETO_HEROIS})["seat"])
            now = self.now()
            rota = self._rota_da_rodada(por_assento, now)
            rolagens, travados, avisos = [], [], []
            respondidas: list[dict] = []  # cartão 338: as ações que o motor respondeu sem resolver (resposta_do_motor)
            motor_extra: list[str] = []  # o que a regra do ato (a couraça do Krampus) resolveu em cada ação
            mundo_antes = json.loads(json.dumps(mundo))
            ecos = []
            resolvidos_rodada: list[dict] = []
            # Orçamento da rodada esperando a IA, como no solo (NARRADOR_ORCAMENTO_SEGUNDOS): um prazo só para os
            # árbitros e a narração (cartão 158: com a narração num prazo novo, o narrador que perdia o fio prendia
            # a mesa ~2 orçamentos com o Agir travado). Estourou ou todos os provedores falharam: o motor resolve e a
            # cena sai pela narração de reserva, em vez de a rodada inteira cair com "tente de novo".
            orcamento = max(1.0, float(self.settings.narrador_orcamento_segundos))
            prazo = time.monotonic() + orcamento
            async with self._vaga():
                for i, acao in enumerate(por_assento):
                    uid = acao["user_id"]
                    ficha = fichas.get(uid)
                    heroi = mundo["grupo"]["herois"].get(uid)
                    if ficha is None or heroi is None:
                        continue
                    frente = heroi.get("local") or ""
                    visao = _visao(mundo, heroi)
                    visao["heroiChave"] = uid  # Brado de Ferro e Ordem de Marcha sabem de quem é a vez
                    visao["aliadosDaMesa"] = aliados_da_mesa(mundo, uid, nomes)  # cartão 150: a cura vai ao nomeado
                    visao["rodadaGrupo"] = rodada  # condições dos inimigos contam uma vez por rodada do grupo
                    arbitro = [
                        {"role": "system", "content": _prompt_arbitro()},
                        {"role": "user", "content": format_sheet(ficha) + "\n\n" + format_world(visao) + "\n\nAÇÃO\n" + acao["texto"]},
                    ]
                    bruto = await self._intencao(rota, arbitro, acao["texto"], prazo)
                    intent = parse_intent(bruto)
                    saga_id = f"grupo:{grupo_id}"
                    local_echo = frente if ato.frentes else ""
                    antes = _cena_echo(visao, local_echo)
                    memoria = _contexto_echo(self.store, ficha, saga_id, antes)
                    resolvido = resolve_action(character=ficha, world=visao, action=acao["texto"], intent=intent,
                                               seed=f"{grupo_id}|{rodada}|{uid}", mode="missao", profile="normal",
                                               abertura=False, now=now)
                    if resposta_do_motor(resolvido):
                        # Cartão 338: como no solo, a pergunta do motor (em quem vai a cura, "isso é um ataque?") vai ao
                        # jogador e a ação não vai ao narrador: nada rolou nem foi cobrado, a IA não narra efeito nenhum.
                        respondidas.append(acao)
                        avisos.extend(_linhas_da_resposta(ficha.name, resolvido))
                        continue
                    # Guarde a cena antes que a próxima ação altere o mundo comum.
                    depois = _cena_echo(_copia(resolvido["mundo"]), local_echo)
                    presentes = [a["nome"] for a in visao["aliadosDaMesa"] if a["perto"]
                                 and mundo["grupo"]["herois"][a["id"]].get("vida", 0) > 0]
                    ecos.append((saga_id, uid, ficha, antes, depois, resolvido, acao["texto"], presentes))
                    resolvidos_rodada.append(resolvido)
                    avisos.extend(_avisos_do_motor(ficha.name, resolvido))
                    _guardar_ficha_da_acao(self.store, ficha, resolvido)
                    _devolver(mundo, uid, resolvido["mundo"], frente)
                    avisos.extend(entregar_auxilios(mundo, nomes))  # Palavra de Rumo, Amparo e Gole de Caldo no aliado
                    # o chefe de couraça (app/mesa_couraca.py): guarda e Julgamento por ação; nada fora desse ato
                    motor_extra += mesa_couraca.apos_acao(mundo, dados, ato, uid, nomes, acao["texto"], intent, resolvido,
                                                          rodada)
                    onde = f" (na frente: {nomes_frente.get(frente, frente)})" if ato.frentes else ""
                    travados.append((ficha.name + onde, acao["texto"], format_locked(resolvido) + memoria))
                    if resolvido.get("mesa"):
                        visual = mesa_equipada(self.store.user_prefs(uid), self.store.owned_cosmetics(uid))
                        rolagens.append({"id": f"{grupo_id}|{rodada}|{uid}", "userId": uid, "nome": ficha.name,
                                         "mesa": resolvido["mesa"], "visual": visual, "ordem": i})
                if respondidas and not travados:
                    # Todos os prontos foram respondidos pelo motor: nada aconteceu; a rodada não passa nem é narrada.
                    salvo = self._responder_sem_rodada(grupo_id, rodada, respondidas, avisos, now)
                    return ""
                por_assento = [a for a in por_assento if a not in respondidas]  # quem agiu de fato nesta rodada
                linhas_sino = [] if abertura else [*motor_extra, *self._motor_da_mesa(mundo, ato, dados, nomes, rodada)]
                historico = self._rows("SELECT * FROM grupo_mensagens WHERE grupo_id = ? ORDER BY id DESC LIMIT 10", (grupo_id,))
                recente = "\n".join(
                    (f"{nomes.get(m['user_id'], 'Jogador')}: " if m["role"] == "jogador" else ("Narrador: " if m["role"] == "narrador" else "Sistema: "))
                    + m["content"] for m in reversed(historico))
                # Cartão 326: cada herói com o estado dele (caído, condições) e o mundo sem o "protagonista" do solo.
                grupo_txt = "\n".join(
                    linha_do_heroi(identidade_grupo(f.name, f.archetype or (f.sheet or {}).get('classeId', ''), f.sheet),
                                   mundo["grupo"]["herois"][uid], nomes_frente.get(mundo["grupo"]["herois"][uid].get("local"), ""))
                    for uid, f in fichas.items() if uid in mundo["grupo"]["herois"])
                inimigos_txt = ""
                if ato.frentes:
                    inimigos_txt = "\n\nINIMIGOS POR FRENTE\n" + "\n".join(
                        f"- {i.get('nome')} ({nomes_frente.get(i.get('frente'), 'todas')}): vida {i.get('vida')}/{i.get('vidaMax')}"
                        + (f" · chama {(ato.invocado or _INVOCADO_SINO).get('chamada', 'um reforço')} por rodada" if i.get("invocador") else "")
                        for i in mundo.get("inimigos") or [] if int(i.get("vida") or 0) > 0)
                aliados = dados.get("aliadosRestantes")
                if ato.ecos == "aliados" and aliados is not None:
                    inimigos_txt += f"\nEcos aliados ainda de pé ao lado do grupo: {aliados}"
                roteiro = (f"ROTEIRO: {historia.title} ({historia.place})\nObjetivo: {historia.objective}\n"
                           + "\n".join(f"{n}. {b}" for n, b in enumerate(historia.beats, 1))
                           + (f"\n\n{historia.lore}" if historia.lore else ""))  # a bíblia do mestre, como no solo
                inimigos_txt = "\n\n".join(filter(None, [inimigos_txt, mesa_couraca.contexto(ato, dados, nomes, rodada)]))
                if abertura:
                    pedido = f"<abertura>\n{historia.abertura or 'Abra a cena com a chegada do grupo.'}\n</abertura>"
                else:
                    pedido = "\n\n".join(f"<acao_do_jogador heroi=\"{nome}\">\n{texto}\n</acao_do_jogador>\n{trava}"
                                         for nome, texto, trava in travados)
                    if linhas_sino:
                        pedido += "\n\nO MOTOR AINDA RESOLVEU:\n" + "\n".join(linhas_sino)
                narracao = [
                    {"role": "system", "content": _prompt_narrador() + GRUPO_NOTA},
                    {"role": "user", "content": (f"{roteiro}\n\nGRUPO\n{grupo_txt}{inimigos_txt}{self._contexto_ecos(ato, dados, nomes)}"
                                                 f"\n\nMUNDO\n{mundo_da_mesa(mundo, nomes_frente)}"
                                                 f"\n\nÚltimos acontecimentos:\n{recente or '(início)'}\n\nRODADA {rodada}\n{pedido}")},
                ]
                # Uma chamada de narração por rodada; o uso dela diz quem narrou (provedor, modelo, fallback).
                uso_token = USO_DO_TURNO.set([])
                try:
                    bruto, modelo_ia, reserva = await self._cena_da_rodada(rota, narracao, prazo, travados,
                                                                           resolvidos_rodada, mundo_antes)
                    dados["ia"] = {**resumo_da_ia(USO_DO_TURNO.get(), modelo_ia, rota, reserva=reserva), "rodada": rodada}
                    sem_ia = reserva
                finally:
                    USO_DO_TURNO.reset(uso_token)
            parsed = parse_narration(bruto)
            texto = separar_nomes_colados(limpar_prosa(parsed.narrative.strip(), mundo), nomes_da_cena(mundo_antes, mundo, extras=tuple(
                f.name for f in fichas.values())))
            texto = ajustar_grupo(texto, [(f.name, f.sheet) for f in fichas.values()])
            if moralizes(texto):
                texto = strip_moralizing(texto)
            if not abertura:
                # A narração da rodada não reconta a abertura (nem repete a última cena): o log mostra cada
                # parágrafo uma vez só. Sem reescrita (continua 1 chamada por rodada): tira os parágrafos repetidos.
                texto = _sem_falas_inventadas(texto, travados)
                texto = _sem_repeticao(texto, self._narracoes_do_ato(grupo_id, int(dados.get("rodadaInicioAto") or 1)))
                if not texto:
                    texto = _cena_de_reserva(travados)
            if not texto:
                raise GrupoErro(503, "narrador", "O mestre não devolveu a cena. Nada foi gravado; tentem de novo.")
            texto = fade_to_black(texto)  # Fase 2, item 24: romance adulto só até o fade-to-black
            recusa = await self.narrator.moderator.check(texto, "output")
            if recusa is not None:
                texto = "A cena se fecha antes de mostrar isso. Tentem outra ação."
            patch = dict(parsed.patch if recusa is None else {})
            self._registrar_ecos(patch.pop("ecos", None), mundo, dados)
            patch.pop("local", None)
            acoes_txt = juntar_acoes([a["texto"] for a in por_assento])
            patch, updates = validate_narrator_patch(mundo, patch, acoes_txt, abertura=abertura,
                                                     progresso=progresso_do_turno(resolvidos_rodada, mundo_antes))
            protegido = {k: mundo[k] for k in ("inimigos", "progressoConclusao", "marcosOrdem", "marcosConclusao", "marcosConclusaoRequeridos",
                                                "roteiroId", "recompensaElegivel", "grupo", "fuga", "escolhasFeitas") if k in mundo}
            mundo = apply_patch(mundo, patch)
            mundo.update(protegido)
            apply_engine_updates(mundo, updates)
            # Desfecho e fim liberado, como no jogo solo (app/desfecho.py): sem isso a mesa nunca via os chips
            # da decisão final nem saía de um passo do meio travado.
            from app.desfecho import atualizar as atualizar_desfecho

            atualizar_desfecho(mundo, mundo_antes, updates)
            mundo["lugar"] = mundo.get("lugar") or historia.place
            # Bug 15 (15/12): cada NPC fica onde foi visto, como no solo (app/turno_etapas.py). Sem isso a Dona Ilda,
            # vista na praia, seguia "na cena" dentro do casco e a sugestão "Falar com Dona Ilda" não saía.
            from app.memory import sincronizar_presenca

            sincronizar_presenca(mundo, str(mundo_antes.get("local") or mundo_antes.get("lugar") or ""), patch, acoes_txt)
            apresentacao.recuperar(mundo, self._narracoes_do_ato(grupo_id, int(dados.get("rodadaInicioAto") or 1)))
            apresentacao.registrar(mundo, texto)  # quem a mesa acabou de ler pode virar sugestão
            mesa_couraca.depois_do_patch(mundo, dados, ato, nomes)  # o narrador não fura a couraça nem o Saco
            terminou = mundo.get("objetivoStatus") == "concluida" and mundo.get("recompensaElegivel")
            caidos = all(int(h.get("vida") or 0) <= 0 for h in mundo["grupo"]["herois"].values())
            proximo = indice + 1 if terminou and indice + 1 < len(campanha.atos) else None
            ordem = [uid for uid in mundo["grupo"].get("ordem") or fichas if uid in fichas]
            herois_no_ato = int(mundo["grupo"].get("n") or len(ordem))
            que = self._que(grupo)
            linhas_pagas = self._pagar_antes_de_fechar(grupo_id, campanha, fichas, mundo, dados, por_assento, now,
                                                       terminou=terminou, ultimo=proximo is None)
            with self.store._lock, self.db:
                atual = self.db.execute("SELECT state, round, dados_json FROM grupos WHERE id = ?", (grupo_id,)).fetchone()
                if atual["state"] != "ativo" or int(atual["round"]) != rodada:
                    raise GrupoErro(409, "rodada", "A mesa mudou enquanto a rodada era narrada.")
                if abertura and indice in (json.loads(atual["dados_json"] or "{}").get("aberturas") or []):
                    salvo = True  # outra chamada gravou a abertura deste ato primeiro: nada é regravado
                    return ""
                ultima = self.db.execute("SELECT content FROM grupo_mensagens WHERE grupo_id = ? AND role = 'narrador' ORDER BY id DESC LIMIT 1",
                                         (grupo_id,)).fetchone()
                if abertura and ultima is not None and ultima["content"].strip() == texto.strip():
                    salvo = True  # o mesmo texto já está no log: não grava duas vezes
                    return ""
                tardias = self._gravar_echo(grupo_id, rodada, ecos, now)
                for acao in por_assento:
                    self._mensagem(grupo_id, rodada, "jogador", acao["user_id"], acao["texto"], now)
                self._mensagem(grupo_id, rodada, "narrador", None, texto, now)
                narrada = texto
                # Bug 1 (playtest de 15/12): o que o motor recusou chega à mesa, não só ao narrador. Sem isso, o
                # grupo repetia "pego o diário" (mesma abordagem) e a entrega sem saber o que faltava, em loop.
                for linha in [*linhas_sino, *avisos, *tardias, *_falta_na_mesa(mundo, terminou)]:
                    self._mensagem(grupo_id, rodada, "sistema", None, linha, now)
                estado, final, ato_novo = "ativo", "", indice
                if proximo is not None:
                    self._mensagem(grupo_id, rodada, "sistema", None,
                                   f"Fim da noite{': ' + campanha.resumo_atos[indice] if indice < len(campanha.resumo_atos) else ''}. Cada herói recebe XP e Runas.", now)
                    # Liga (Fase 1d, "vitória antes da hora"): a noite do meio não fecha a partida ranqueada; ela
                    # segue aberta e fecha só no último ato (vitória) ou quando todos caem (derrota).
                    guardar_diario(dados, mundo)  # Diário da campanha: NPCs e pistas seguem para a próxima noite
                    mundo = self._montar_ato(campanha, proximo, fichas, ordem, dados, mundo["grupo"]["herois"])
                    dados["rodadaInicioAto"] = rodada + 1
                    dados["invocados"] = 0
                    ato_novo = proximo
                    resultado = "proximo_ato"
                elif terminou:
                    estado, final = "encerrado", "vitoria"
                    self._liga_fechar(grupo, dados, "vitoria", now)
                    self._mensagem(grupo_id, rodada, "sistema", None, f"{que.capitalize()} concluída! Cada herói recebe XP e Runas.", now)
                    from app.ganchos import ficha_do_conteudo, gancho

                    fim = gancho(campanha.id) or {}
                    if fim.get("frase"):  # o que vem depois (app/ganchos.py): a frase e o próximo conteúdo
                        seguinte = ficha_do_conteudo(fim.get("proximo"))
                        destino = f" Próximo: {seguinte['titulo']} (rank {seguinte['rank']})." if seguinte else ""
                        self._mensagem(grupo_id, rodada, "sistema", None, f"O que vem depois: {fim['frase']}{destino}", now)
                    resultado = "fim"
                elif caidos:
                    estado, final = "encerrado", "derrota"
                    self._liga_fechar(grupo, dados, "derrota", now)
                    self._mensagem(grupo_id, rodada, "sistema", None, campanha.derrota or f"Todos os heróis caíram. Fim da {que}.", now)
                    self._mensagem(grupo_id, rodada, "sistema", None,
                                   "Na Guilda, todos se recuperaram. A queda não reduziu os PV das fichas.", now)
                    resultado = "fim"
                self._linhas_do_sistema(grupo_id, rodada, linhas_pagas, now)  # na mesma transação do "encerrado"
                self.db.execute(
                    """UPDATE grupos SET world_json = ?, rolagens_json = ?, dados_json = ?, round = ?, ato = ?, state = ?, resultado = ?,
                       updated_at = ? WHERE id = ?""",
                    (json.dumps(mundo, ensure_ascii=False), json.dumps(rolagens, ensure_ascii=False), json.dumps(dados, ensure_ascii=False),
                     rodada if abertura else rodada + 1, ato_novo, estado, final, now, grupo_id))
                from app.bestiario import registrar

                registrar(self.db, list(fichas), mundo, now, luta=grupo_id)  # bestiário (C1): a mesa inteira viu a criatura
                self._registrar_caca(mundo, now)
            salvo = True
            self._presintetizar(narrada)
            self._devolver_turnos(respondidas)
            if not abertura:
                self._depois_da_rodada(grupo_id, dados, por_assento, sem_ia)
            if terminou:
                self._pagar_a_noite(grupo_id, fichas, now, indice, campanha, ultimo=proximo is None, dados=dados,
                                    mundo=mundo, rodada=rodada, herois=herois_no_ato)
            elif caidos:
                self._registrar_derrota_da_missao(campanha, grupo_id, fichas, mundo, now)
        except NarratorUnavailable as exc:
            log_narrator_failure(exc, self.settings.secrets)
            raise GrupoErro(503, "narrador", player_failure_text(exc, self.settings)) from exc
        finally:
            self._ocupado.discard(grupo_id)
            if not salvo:
                self._devolver_quem_disparou(grupo_id, rodada, acoes, quem)
        return resultado

    def _devolver_quem_disparou(self, grupo_id: str, rodada: int, acoes: list, quem: str) -> None:
        """Rodada não gravada (cartão 353): só a ação de quem disparou a narração volta para editar, com o turno de
        volta, porque só ele recebe o erro. As dos outros seguem prontas e pagas: antes, o erro de um jogador zerava o
        pronto da rodada inteira e o outro nunca ficava sabendo (a mesa travava nele até pausar)."""
        self._devolver_para_editar(grupo_id, rodada, [acao for acao in acoes if acao["user_id"] == quem])

    def _devolver_para_editar(self, grupo_id: str, rodada: int, acoes: list) -> None:
        """A ação volta para editar (pronto desmarcado), com o turno do dia de volta."""
        for acao in acoes:
            self.store.refund_turn(acao["user_id"], acao["turno_dia"])
            with self.store._lock, self.db:
                self.db.execute("UPDATE grupo_acoes SET pronto = 0, turno_dia = '' WHERE grupo_id = ? AND round = ? AND user_id = ?",
                                (grupo_id, rodada, acao["user_id"]))

    def _devolver_turnos(self, respondidas: list) -> None:
        """Cartão 338: a ação que o motor respondeu sem resolver não gasta o turno do dia (como no solo,
        narrator._devolver_turno_se_repetida). A rodada dos outros seguiu; a vez dele volta na próxima."""
        for acao in respondidas:
            self.store.refund_turn(acao["user_id"], acao["turno_dia"])

    def _responder_sem_rodada(self, grupo_id: str, rodada: int, respondidas: list, linhas: list[str], now: int) -> bool:
        """Cartão 338: todos os prontos foram respondidos pelo motor (nada rolou nem foi cobrado). A rodada não passa e
        não é narrada; as respostas vão à mesa e as ações voltam para editar, sem gastar turno. Devolve True (salvo)."""
        self._devolver_para_editar(grupo_id, rodada, respondidas)
        with self.store._lock, self.db:
            for linha in linhas:
                self._mensagem(grupo_id, rodada, "sistema", None, linha, now)
        return True

    def _rota_da_rodada(self, por_assento: list, now: int) -> str:
        """A rota do narrador da rodada: o plano de quem está no primeiro assento (grátis sem ninguém)."""
        dono = self._usuario(por_assento[0]["user_id"]) if por_assento else None
        return llm_route(effective_plan(dono.plan, dono.trial_ends_at, now, dono.pro_ate)) if dono else "free"

    @asynccontextmanager
    async def _vaga(self):
        """Uma vaga do narrador (LLM_MAX_CONCURRENCY). Todas ocupadas: o mesmo aviso do solo, não um erro 500."""
        try:
            async with self.narrator.gate:
                yield
        except (GateFull, GateTimeout) as exc:
            raise GrupoErro(429, "ocupado", mensagem_ocupado(self.settings.queue_wait_seconds)) from exc

    async def _cena_da_rodada(self, rota: str, narracao: list[dict], prazo: float, travados: list,
                              resolvidos: list[dict], mundo_antes: dict) -> tuple[str, str, bool]:
        """A narração da rodada (prosa, com teto), dentro do prazo da rodada (o que os árbitros deixaram). Sem
        resposta depois que os dados já rolaram, a rodada fecha com o que o motor resolveu (narração de reserva,
        como no solo); na abertura, a falha sobe."""
        try:
            bruto, modelo, *_ = await self.narrator._gather(rota, narracao, expect="prose", prazo=prazo,
                                                            max_tokens=_teto_narracao(self.settings))
            return bruto, modelo, False
        except NarratorUnavailable as exc:
            if not travados:
                raise
            log_narrator_failure(exc, self.settings.secrets)
            return _narracao_de_reserva(travados, resolvidos, mundo_antes), "", True

    async def _intencao(self, rota: str, arbitro: list[dict], texto: str, prazo: float) -> str:
        """Intenção do árbitro para a ação de um herói. JSON fora do formato vai ao próximo provedor; se nenhum
        responder (cota, prazo), a intenção sai do próprio texto (intencao_de_reserva), como no solo."""
        from app.narrator import _intencao_valida, intencao_de_reserva

        try:
            bruto, *_ = await self.narrator._gather(rota, arbitro, expect="json", temperature=0.2, prazo=prazo,
                                                    validar=_intencao_valida)
        except NarratorUnavailable as exc:
            log_narrator_failure(exc, self.settings.secrets)
            return intencao_de_reserva(texto)
        return bruto if _intencao_valida(bruto) else intencao_de_reserva(texto)

    def _presintetizar(self, texto: str) -> None:
        """Pré-síntese da voz do bot (latência da call, 25/12): a narração acabou de ser gravada e o servidor
        já tem o texto e o cache de voz — agenda a síntese dos primeiros pedaços na voz do bot para o pedido
        dele cair no cache (app/voz_servidor.py), em vez de pagar a síntese do Kokoro em CPU na hora de tocar.
        Sem o bot configurado (segredo vazio, as rotas dele nem existem) ou sem as vozes ligadas na mesa,
        não agenda nada. Nunca levanta: é um atalho best-effort, a rodada não depende dele — sem ele, o bot
        sintetiza na hora, como sempre foi."""
        vozes = getattr(self, "vozes", None)
        if vozes is None or not self.settings.bot_segredo or not texto:
            return
        try:
            from app.rotas_bot import USUARIO_BOT
            from app.voz_frases import frases_para_falar, partir_inicio

            frases = partir_inicio(frases_para_falar(texto))
            vozes.presintetizar(USUARIO_BOT, self.settings.voz_bot_motor, self.settings.voz_bot_nome,
                                frases, self.settings.voz_bot_velocidade)
        except Exception:  # noqa: BLE001 - a pré-síntese é um atalho; falhar aqui nunca pode custar a rodada
            pass

    def _depois_da_rodada(self, grupo_id: str, dados: dict, por_assento: list, sem_ia: bool) -> None:
        self._contar_acoes_do_ato(grupo_id, dados, por_assento)
        if sem_ia:
            # Contador único (Fase 1d): a rodada narrada pela reserva, sem IA, devolve o turno de quem agiu.
            self._devolver_sem_ia(por_assento)

    def _contar_acoes_do_ato(self, grupo_id: str, dados: dict, por_assento: list) -> None:
        """As ações de cada herói nas rodadas narradas deste ato, para o XP proporcional (Fase 1d). O contador nasce
        na abertura do ato; campanha aberta antes do deploy não tem contador e paga cheio."""
        contagem = dados.get(TURNOS_DO_ATO)
        if not isinstance(contagem, dict):
            return
        for acao in por_assento:
            contagem[acao["user_id"]] = int(contagem.get(acao["user_id"]) or 0) + 1
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET dados_json = ? WHERE id = ?", (json.dumps(dados, ensure_ascii=False), grupo_id))

    def _narracoes_do_ato(self, grupo_id: str, rodada_inicio: int) -> list[str]:
        """Textos do mestre já gravados neste ato (a abertura primeiro), para não repetir parágrafos."""
        # Uma rodada longa não deve expulsar a abertura da janela de comparação.
        filtro = "FROM grupo_mensagens WHERE grupo_id = ? AND role = 'narrador' AND round >= ?"
        params = (grupo_id, rodada_inicio)
        cenas = self._rows(f"SELECT id, content {filtro} ORDER BY id DESC LIMIT 6", params)[::-1]
        if len(cenas) == 6:
            primeira = self._rows(f"SELECT id, content {filtro} ORDER BY id LIMIT 1", params)
            if primeira and primeira[0]["id"] != cenas[0]["id"]:
                cenas = [*primeira, *cenas]
        return [r["content"] for r in cenas]

    def _registrar_caca(self, mundo: dict, now: int) -> None:
        """Os sinais de caça são de quem percebeu: registra a caça de cada herói da mesa."""
        for uid, heroi in mundo["grupo"]["herois"].items():
            caca.registrar(self.db, uid, heroi, now)

    def _registrar_derrota_da_missao(self, campanha, grupo_id: str, fichas: dict, mundo: dict, now: int) -> None:
        """Mesa que caiu numa missão (não numa campanha) tem a derrota registrada nela."""
        if mesa_missoes.e_missao(campanha):
            mesa_missoes.registrar_derrota(self, grupo_id, fichas, mundo, now)

    def _motor_da_mesa(self, mundo: dict, ato, dados: dict, nomes: dict | None = None, rodada: int = 0) -> list[str]:
        """O que o motor resolve depois das ações de todos: a regra do ato (a Caçada e a couraça do Krampus), a escolta
        do chefe, o reforço dele e a fuga da mesa."""
        return [*mesa_couraca.apos_rodada(mundo, dados, ato, nomes or {}, rodada), *mesa_escala.mover_escolta(mundo),
                *self._invocar(mundo, ato, dados), *fuga.conferir_mesa(mundo)]

    def _invocar(self, mundo: dict, ato, dados: dict) -> list[str]:
        """O invocador (o sino) chama um Eco por rodada até cair. Cada Eco perdoado segura uma chamada."""
        invocador = next((i for i in mundo.get("inimigos") or [] if i.get("invocador") and int(i.get("vida") or 0) > 0), None)
        if invocador is None or int(dados.get("invocados") or 0) >= mesa_escala.teto_de_invocados(mundo["grupo"].get("n")):
            return []
        if int(dados.get("aliadosRestantes") or 0) > 0:
            dados["aliadosRestantes"] = int(dados["aliadosRestantes"]) - 1
            return ["O sino chama mais um morto, mas um Eco perdoado se põe no caminho e o segura."]
        dados["invocados"] = int(dados.get("invocados") or 0) + 1
        frentes = [f for f, _n in ato.frentes] or [""]
        frente = frentes[(dados["invocados"] - 1) % len(frentes)]
        nome_frente = dict(ato.frentes).get(frente, frente)
        # Cada campanha diz o que o chefe chama (AtoGrupo.invocado); sem isso, o sino da Grande Contenção.
        modelo = dict(ato.invocado or _INVOCADO_SINO)
        anuncio = str(modelo.pop("anuncio", ""))
        modelo.pop("chamada", None)
        novo = {**modelo, "id": f"invocado_{dados['invocados']}", "vidaMax": modelo["vida"], "ativo": True, "frente": frente}
        mesa_escala.nivelar_novo(mundo, novo)  # o eixo nível do ato (o Krampus): o reforço chega na medida da mesa
        mundo.setdefault("inimigos", []).append(novo)
        onde = ("na " + nome_frente) if frente else "perto do grupo"
        return [anuncio.format(onde=onde)]

    def _registrar_ecos(self, relato, mundo: dict, dados: dict) -> None:
        """Perdoado, provocado ou destruído: o narrador relata, o jogo guarda só para Ecos que existem."""
        ecos = dados.get("ecos") or {}
        if not ecos:
            return
        por_nome = {}
        for lista in ecos.values():
            for e in lista:
                por_nome[e["nome"].casefold()] = e
                por_nome[f"eco de {e['nome']}".casefold()] = e
        if isinstance(relato, dict):
            for nome, estado in list(relato.items())[:12]:
                e = por_nome.get(str(nome).strip().casefold())
                if e is not None and estado in {"perdoado", "provocado", "destruido"}:
                    e["estado"] = estado
        for inimigo in mundo.get("inimigos") or []:  # Eco que o motor derrubou conta como destruído
            if inimigo.get("eco") and inimigo.get("origem") and int(inimigo.get("vida") or 0) <= 0:
                e = por_nome.get(str(inimigo["origem"]).casefold())
                if e is not None and not e.get("estado"):
                    e["estado"] = "destruido"

    def _linhas_do_sistema(self, grupo_id: str, rodada: int, linhas: list[str], now: int) -> None:
        for linha in linhas:
            self._mensagem(grupo_id, rodada, "sistema", None, linha, now)

    def _pagar_antes_de_fechar(self, grupo_id: str, campanha: CampanhaGrupo, fichas: dict, mundo: dict, dados: dict,
                               por_assento: list, now: int, *, terminou: bool, ultimo: bool) -> list[str]:
        """O fim da missão de mesa, antes de gravar "encerrado" (cartões 316 e 352). O registro da missão fecha no
        mesmo mundo que grava o fim, e a mesa paga antes: uma queda aqui deixa a mesa ativa e a rodada é refeita, e
        quem já recebeu fica marcado na ficha (mesa_missoes.pagar). Devolve as linhas do pagamento (a campanha paga
        a noite depois, em _pagar_a_noite)."""
        if not terminou:
            return []
        if ultimo:
            from app.turno_etapas import fechar_registro

            fechar_registro(mundo)
        if not mesa_missoes.e_missao(campanha):
            return []
        return mesa_missoes.pagar(self, grupo_id, campanha, fichas, mundo, _contagem_com_a_rodada(dados, por_assento), now)

    def _pagar_a_noite(self, grupo_id: str, fichas: dict, now: int, indice: int, campanha: CampanhaGrupo, *,
                       ultimo: bool, **kw) -> None:
        """Paga a noite e, se a campanha segue, relê as fichas: a noite nova vale com XP, nível e PV já pagos."""
        if mesa_missoes.e_missao(campanha):
            return  # a missão de mesa já pagou antes de fechar (_pagar_antes_de_fechar, cartão 352)
        self._recompensar(grupo_id, fichas, now, indice, campanha, ultimo=ultimo, **kw)
        if not ultimo:
            self._reler_fichas_da_noite(grupo_id)

    def _recompensar(self, grupo_id: str, fichas: dict, now: int, indice: int, campanha: CampanhaGrupo, *, ultimo: bool,
                     dados: dict, mundo: dict | None = None, rodada: int = 0, herois: int | None = None) -> None:
        """XP na ficha e Runas na carteira de cada herói, uma vez por ato (chaves idempotentes). Diamante não (Cartão 128).
        No fim da campanha, o item de recompensa vai para a mochila e as escolhas sobre os Ecos para a ficha."""
        sufixo = f":{indice}" if len(campanha.atos) > 1 else ""
        itens = [i for i in (item_por_id(c) for c in (campanha.recompensa_item, *campanha.recompensa_extra) if c) if i] if ultimo else []
        from app.progressao import (
            aplicar_teto_diario,
            contornados,
            marcar_conclusao,
            rank_por_nivel,
            recompensa_de_conclusao,
            vezes_concluido,
        )

        roteiro_ato = campanha.atos[indice].script if indice < len(campanha.atos) else None
        rank_ato = rank_por_nivel((roteiro_ato.recommended_level if roteiro_ato else None) or campanha.recommended_level)
        chave_ato = roteiro_ato.id if roteiro_ato else f"{campanha.id}:{indice}"
        pulados = contornados(mundo)  # passos do meio contornados pelo fim liberado não pagam XP (app/progressao.py)
        contagem = dados.get(TURNOS_DO_ATO) if isinstance(dados.get(TURNOS_DO_ATO), dict) else None
        for uid, ficha in fichas.items():
            # XP e Runas pelo rank da noite (plano de progressão, fase 2), conforme o nível de cada herói. Fase 1d:
            # proporcional às ações dele nas rodadas narradas do ato (sem contador, cheio).
            turnos = None if contagem is None else int(contagem.get(uid) or 0)
            premio = recompensa_de_conclusao(rank_ato, "grupo", int((ficha.sheet or {}).get("nivel") or 1),
                                             vezes_concluido(ficha.sheet or {}, chave_ato), pulados, turnos)
            premio = mesa_escala.premiar(premio, herois)  # bônus de mesa, até ×1,30, antes do teto diário
            # Teto diário por faixa (Fase 1d, app/progressao.py). O motivo do corte agora aparece na mesa.
            xp_pago, sheet, motivo_teto = aplicar_teto_diario(ficha.sheet or {}, premio["xp"],
                                                              day_key(now, self.settings.day_offset_hours))
            motivos_xp = [m for m in (str(premio.get("motivo") or ""), motivo_teto) if m]
            sheet = recompute_pe(grant_xp(sheet, xp_pago, ficha.attributes["vigor"]), ficha.attributes)
            sheet = marcar_conclusao(sheet, chave_ato)
            sheet, subida = _guilda_do_ato(sheet, ficha.attributes, campanha, indice, now)
            if ultimo and (dados.get("ecos") or {}).get(uid):
                memorias = list(sheet.get("memoriasGrupo") or [])
                for e in dados["ecos"][uid]:
                    if e.get("estado"):
                        memorias.append(f"{campanha.title}: o Eco de {e['nome']} foi {e['estado']}.")
                sheet["memoriasGrupo"] = memorias[-20:]
            # Fase 1e: o item de recompensa da campanha vem uma vez por herói para sempre (antes só não se repetia
            # se ainda estivesse na mochila: vendido ou guardado no baú, vinha de novo).
            ja_recebidas = [str(x) for x in sheet.get(CAMPO_CAMPANHAS_PREMIADAS) or []]
            itens_heroi = [] if campanha.id in ja_recebidas else itens
            if itens:
                sheet[CAMPO_CAMPANHAS_PREMIADAS] = list(dict.fromkeys([*ja_recebidas, campanha.id]))[-100:]
            sheet, selo = _selo_da_campanha(sheet, campanha) if ultimo else (sheet, "")
            primeira_vez = vezes_concluido(ficha.sheet or {}, chave_ato) == 0
            sheet, achado = _achado_epico_grupo(sheet, f"epico:grupo:{grupo_id}:{uid}{sufixo}", rank_ato, ultimo,
                                                primeira_vez=primeira_vez, nivel=int((ficha.sheet or {}).get("nivel") or 1),
                                                vezes_antes=vezes_concluido(ficha.sheet or {}, chave_ato))
            ficha.sheet = sheet
            self.store.update_character_sheet(ficha)
            pagar_recompensa(self.store, character_id=ficha.id, tipo="missao",
                             missao_id=f"grupo:{grupo_id}:{uid}{sufixo}", now=now, origem="grupo",
                             runas=premio["runas"] + int((achado or {}).get("runas") or 0))
            pedras = _pedras_da_mesa(self.store, uid, f"grupo:{grupo_id}:{uid}{sufixo}", ultimo, rank_ato, now)
            # Bug 1 (playtest de 15/12): a tela de fim mostra o que cada herói ganhou, item por item.
            linha_xp = f"+{xp_pago} XP" + (f" (reduzido por {'; '.join(motivos_xp)})" if motivos_xp else "")
            ganhos = [linha_xp, f"+{rotulo_runas(premio['runas'] + int((achado or {}).get('runas') or 0))}",
                      *[i["nome"] for i in itens_heroi], *([selo] if selo else []),
                      *([achado["nome"]] if achado and achado.get("nome") else []), *pedras, *subida]
            with self.store._lock, self.db:
                self._mensagem(grupo_id, rodada, "sistema", None, f"Recompensa de {ficha.name}: " + ", ".join(ganhos) + ".", now)
            if achado:
                with self.store._lock, self.db:
                    self._mensagem(grupo_id, rodada, "sistema", None, f"{ficha.name}: {achado['linha']}", now)
            if achado and achado.get("nome"):
                from app.poderes_mundo import entregar_na_mochila

                self.store.mutate_satchel(uid, ficha.id, lambda mochila, chave=f"epico:grupo:{grupo_id}:{uid}{sufixo}",
                                          nome=achado["nome"]: entregar_na_mochila(mochila, chave, nome))
            for item in itens_heroi:
                def entregar(mochila, nome=item["nome"]):
                    inventario = list(mochila.get("inventario") or [])
                    if nome in inventario:
                        return {"ok": True, "repetida": True}
                    mochila["inventario"] = inventario + [nome]
                    return {"ok": True}
                self.store.mutate_satchel(uid, ficha.id, entregar)


def _guilda_do_ato(sheet: dict, attributes: dict | None, campanha: CampanhaGrupo, indice: int,
                   now: int) -> tuple[dict, list[str]]:
    """Guilda: o ato vencido em grupo conta como missão do rank dele (uma vez por herói e por ato). Cartão 417: se
    com ele o herói cumpriu o rank seguinte, o rank sobe na hora. Devolve a ficha e o rank novo para a linha de
    recompensa da mesa ("rank D da Guilda"), ou nada."""
    if indice >= len(campanha.atos):
        return sheet, []
    from app.guilda import estado, promover, rank_por_nivel, registrar_feitos

    roteiro = campanha.atos[indice].script
    sheet = registrar_feitos(sheet, [{
        "tipo": "missao", "id": roteiro.id, "nome": roteiro.title,
        "rank": rank_por_nivel(roteiro.recommended_level or campanha.recommended_level)}], now)
    sheet, linhas = promover(sheet, attributes, agora=now)
    return sheet, [f"rank {estado(sheet)['rank']} da Guilda"] if linhas else []


def _pedras_da_mesa(store, user_id: str, missao_id: str, ultimo: bool, rank: str, now: int) -> list[str]:
    """Cartão 122: a noite vencida em grupo também sorteia pedras (campanha de várias noites = missão longa; a última
    noite traz o chefe). Devolve os nomes curtos para a linha de recompensa da mesa."""
    from app.evolucao import ELEMENTOS

    drop = store.pedras_da_missao(user_id, missao_id, {"comprimento": "longa", "chefe": ultimo, "rank": rank}, now)
    nomes = ["Pedra de Evolução"] if drop["evolucao"] else []
    return nomes + ([f"pedra de {ELEMENTOS[drop['elemento']][0]}"] if drop["elemento"] else [])


def _selo_da_campanha(sheet: dict, campanha: CampanhaGrupo) -> tuple[dict, str]:
    """O exclusivo de mesa da campanha (selo ou título, nunca poder), uma vez por herói, no padrão das missões em mesa
    (app/mesa_missoes.py). Devolve a ficha e o nome do selo novo ("" se já tinha ou se a campanha não declara)."""
    from app.mesa_missoes import CAMPO_SELOS

    nome = str((campanha.selo_mesa or {}).get("nome") or "")
    selos = [s for s in sheet.get(CAMPO_SELOS) or [] if isinstance(s, dict)]
    if not nome or any(s.get("nome") == nome for s in selos):
        return sheet, ""
    tipo = str(campanha.selo_mesa.get("tipo") or "selo")
    return {**sheet, CAMPO_SELOS: [*selos, {"nome": nome, "tipo": tipo, "de": campanha.id}]}, nome


def _achado_epico_grupo(sheet: dict, semente: str, rank: str, ultimo: bool, *, primeira_vez: bool = True,
                        nivel: int = 1, vezes_antes: int = 0) -> tuple[dict, dict | None]:
    """Achado épico de cada herói no ato de campanha (app/achado_epico.py): 2%, ou 8% no fim da campanha (Fase 1e),
    com os freios do XP: repetição, herói acima da faixa e o bônus de fim só na primeira conclusão."""
    from app import achado_epico

    fim = ultimo and primeira_vez
    pct = achado_epico.chance("grupo", rank, ultimo=fim, vezes_antes=vezes_antes, nivel=nivel)
    return achado_epico.sortear(sheet, semente, pct, rank=rank, ultimo=fim, nivel=nivel)


CHAVES_DA_INSPIRACAO = ("inspiracao", "inspiracaoGanha", "inspiracaoOrigem")


def _inspiracao_mudou(ficha, resolvido: dict) -> bool:
    """Bug 21 (15/12): a Inspiração gasta ou ganha na rodada do grupo vai para a ficha. Antes só a recompensa
    gravava a ficha, e a Inspiração voltava a cada rodada (era infinita no grupo)."""
    nova = resolvido.get("sheet") or {}
    atual = ficha.sheet if isinstance(ficha.sheet, dict) else {}
    mudou = [k for k in CHAVES_DA_INSPIRACAO if k in nova and nova.get(k) != atual.get(k)]
    if mudou:
        ficha.sheet = {**atual, **{k: nova[k] for k in mudou}}
    return bool(mudou)


def _chamado_mudou(ficha, resolvido: dict) -> bool:
    """Cartão 390: o que o motor marcou do Chamado do Poço na ação (objetivo cumprido, carga, XP) vai para a ficha, como
    no solo; antes a mesa jogava fora e o Poço nunca andava. O XP pendente é pago pelo mesmo caminho do solo."""
    from app.engine.chamado import CHAVES_DA_FICHA, pagar_pendente

    nova = resolvido.get("sheet")
    if not isinstance(nova, dict):
        return False
    atual = dict(ficha.sheet) if isinstance(ficha.sheet, dict) else {}
    mudou = [k for k in CHAVES_DA_FICHA if nova.get(k) != atual.get(k)]
    for k in mudou:
        if k in nova:
            atual[k] = nova[k]
        else:
            atual.pop(k, None)
    if mudou:
        ficha.sheet, _linha = pagar_pendente(atual, ficha.attributes)
    return bool(mudou)


def _guardar_ficha_da_acao(store, ficha, resolvido: dict) -> None:
    """A ficha depois de uma ação na mesa: Inspiração e Chamado do Poço (o resto a mesa paga no fim)."""
    inspiracao = _inspiracao_mudou(ficha, resolvido)
    if _chamado_mudou(ficha, resolvido) or inspiracao:
        store.update_character_sheet(ficha)


def _avisos_do_motor(nome: str, resolvido: dict) -> list[str]:
    """Linhas do motor que o jogador precisa ver na mesa: a mesma abordagem que não rola de novo ("↺")."""
    return [f"{nome}: {linha}" for linha in resolvido.get("linhas") or [] if str(linha).startswith("↺")]


def _linhas_da_resposta(nome: str, resolvido: dict) -> list[str]:
    """Cartão 338: a resposta do motor (a pergunta antes de cobrar) chega à mesa com o nome de quem agiu."""
    return [f"{nome}: {str(linha).replace('⚠️', '').strip()}" for linha in resolvido.get("linhas") or [] if str(linha).strip()]


def _contagem_com_a_rodada(dados: dict, por_assento: list) -> dict | None:
    """As ações de cada herói no ato contando a desta rodada, que _contar_acoes_do_ato só grava depois do fechamento."""
    contagem = dados.get(TURNOS_DO_ATO)
    if not isinstance(contagem, dict):
        return None
    contagem = dict(contagem)
    for acao in por_assento:
        contagem[acao["user_id"]] = int(contagem.get(acao["user_id"]) or 0) + 1
    return contagem


def _falta_na_mesa(mundo: dict, terminou: bool) -> list[str]:
    """O caminho do marco que falta (app/desfecho.py) quando o narrador tentou encerrar ou o fim está travado."""
    if terminou:
        return []
    falta = mundo.get("faltaParaEncerrar") or []
    if falta:
        return ["Ainda não dá para encerrar. Falta: " + ", ".join(str(f) for f in falta) + "."]
    dica = str(mundo.get("dicaDoMarco") or "")
    return [dica] if dica else []
