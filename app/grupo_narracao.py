"""Mesa em grupo (app/grupo.py), parte do GrupoService: a narração da rodada (árbitro, motor e narrador), invocados, ecos e a recompensa do ato."""

from __future__ import annotations

import json
import time
from contextlib import asynccontextmanager

from app.engine.resolve import format_locked, parse_intent, resolve_action
from app.engine.sheet import grant_xp, recompute_pe
from app.gate import GateFull, GateTimeout
from app.grupo_comum import (
    _INVOCADO_SINO,
    GRUPO_NOTA,
    MAX_INVOCADOS,
    GrupoErro,
    _cena_de_reserva,
    _devolver,
    entregar_auxilios,
    _narracao_de_reserva,
    _prompt_arbitro,
    _prompt_narrador,
    _sem_repeticao,
    _teto_narracao,
    _visao,
    mesclar_diario,
)
from app.grupo_historias import CampanhaGrupo
from app.items import item_por_id
from app.llm import USO_DO_TURNO, NarratorUnavailable, log_narrator_failure, mensagem_ocupado, player_failure_text, resumo_da_ia
from app.mesa_cosmeticos import equipada as mesa_equipada
from app.plans import day_key, effective_plan, llm_route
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


class NarracaoDaMesa:
    """Parte do GrupoService (mixin): a narração da rodada (árbitro, motor e narrador), invocados, ecos e a recompensa do ato."""

    async def _narrar(self, grupo_id: str, abertura: bool = False) -> str:
        if grupo_id in self._ocupado:
            return ""
        self._ocupado.add(grupo_id)
        grupo = self._grupo(grupo_id)
        rodada = int(grupo["round"])
        acoes = [] if abertura else self._rows(
            "SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1", (grupo_id, rodada))
        # Marcou pronto e chegou ao limite de turnos com narrador antes da narração (jogou solo no meio): a ação
        # sai desta rodada, sem gastar nada; a dos outros segue.
        barradas = [a for a in acoes if self._aviso_limite_ia(a["user_id"], ja_pronto=True) is not None]
        if barradas:
            for a in barradas:
                self.store.refund_turn(a["user_id"], a["turno_dia"])
            with self.store._lock, self.db:
                self.db.executemany("UPDATE grupo_acoes SET pronto = 0, turno_dia = '' WHERE grupo_id = ? AND round = ? AND user_id = ?",
                                    [(grupo_id, rodada, a["user_id"]) for a in barradas])
            acoes = [a for a in acoes if a not in barradas]
            if not acoes:
                self._ocupado.discard(grupo_id)
                return ""
        salvo, resultado, usou_ia = False, "", False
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
            membros = {m["user_id"]: m for m in self._membros(grupo_id) if m["state"] == "aceito"}
            fichas = {uid: self._personagem(uid, m["character_id"]) for uid, m in membros.items()}
            nomes = {uid: f.name for uid, f in fichas.items()}
            nomes_frente = {f: n for f, n in ato.frentes}
            por_assento = sorted(acoes, key=lambda a: membros.get(a["user_id"], {"seat": 9})["seat"])
            now = self.now()
            rota = "free"
            if por_assento:
                dono = self._usuario(por_assento[0]["user_id"])
                if dono:
                    rota = llm_route(effective_plan(dono.plan, dono.trial_ends_at, now, dono.pro_ate))
            rolagens, travados, avisos = [], [], []
            mundo_antes = json.loads(json.dumps(mundo))
            resolvidos_rodada: list[dict] = []
            # Orçamento da rodada esperando a IA, como no solo (NARRADOR_ORCAMENTO_SEGUNDOS): os árbitros dividem
            # um prazo e a narração tem outro. Estourou ou todos os provedores falharam: o motor resolve e a cena
            # sai pela narração de reserva, em vez de a rodada inteira cair com "tente de novo".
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
                    # Fase 1d (bug 1): "chego à Ponte Velha" leva o herói para a frente que ele nomeou, como trocar a
                    # frente na tela. Antes a ação não mudava nada e o marco de chegada nunca via o grupo lá.
                    heroi["local"] = frente = _frente_pelo_texto(ato.frentes, acao["texto"]) or frente
                    visao = _visao(mundo, heroi)
                    visao["heroiChave"] = uid  # Brado de Ferro e Ordem de Marcha sabem de quem é a vez
                    visao["rodadaGrupo"] = rodada  # condições dos inimigos contam uma vez por rodada do grupo
                    arbitro = [
                        {"role": "system", "content": _prompt_arbitro()},
                        {"role": "user", "content": format_sheet(ficha) + "\n\n" + format_world(visao) + "\n\nAÇÃO\n" + acao["texto"]},
                    ]
                    bruto = await self._intencao(rota, arbitro, acao["texto"], prazo)
                    resolvido = resolve_action(character=ficha, world=visao, action=acao["texto"], intent=parse_intent(bruto),
                                               seed=f"{grupo_id}|{rodada}|{uid}", mode="missao", profile="normal",
                                               abertura=False, now=now)
                    resolvidos_rodada.append(resolvido)
                    avisos.extend(_avisos_do_motor(ficha.name, resolvido))
                    _guardar_inspiracao(self.store, ficha, resolvido)
                    _devolver(mundo, uid, resolvido["mundo"], frente)
                    avisos.extend(entregar_auxilios(mundo, nomes))  # Palavra de Rumo, Amparo e Gole de Caldo no aliado
                    onde = f" (na frente: {nomes_frente.get(frente, frente)})" if ato.frentes else ""
                    travados.append((ficha.name + onde, acao["texto"], format_locked(resolvido)))
                    if resolvido.get("mesa"):
                        visual = mesa_equipada(self.store.user_prefs(uid), self.store.owned_cosmetics(uid))
                        rolagens.append({"id": f"{grupo_id}|{rodada}|{uid}", "userId": uid, "nome": ficha.name,
                                         "mesa": resolvido["mesa"], "visual": visual, "ordem": i})
                linhas_sino = [] if abertura else self._invocar(mundo, ato, dados)
                historico = self._rows("SELECT * FROM grupo_mensagens WHERE grupo_id = ? ORDER BY id DESC LIMIT 10", (grupo_id,))
                recente = "\n".join(
                    (f"{nomes.get(m['user_id'], 'Jogador')}: " if m["role"] == "jogador" else ("Narrador: " if m["role"] == "narrador" else "Sistema: "))
                    + m["content"] for m in reversed(historico))
                grupo_txt = "\n".join(
                    f"- {f.name} ({f.archetype or (f.sheet or {}).get('classeId', '')}): vida {mundo['grupo']['herois'][uid].get('vida')}/"
                    f"{mundo['grupo']['herois'][uid].get('vidaMax')}"
                    + (f" · frente: {nomes_frente.get(mundo['grupo']['herois'][uid].get('local'), '')}" if ato.frentes else "")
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
                           + "\n".join(f"{n}. {b}" for n, b in enumerate(historia.beats, 1)))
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
                                                 f"\n\nMUNDO\n{format_world({k: v for k, v in mundo.items() if k != 'grupo'})}"
                                                 f"\n\nÚltimos acontecimentos:\n{recente or '(início)'}\n\nRODADA {rodada}\n{pedido}")},
                ]
                # Uma chamada de narração por rodada; o uso dela diz quem narrou (provedor, modelo, fallback).
                uso_token = USO_DO_TURNO.set([])
                try:
                    bruto, modelo_ia, reserva = await self._cena_da_rodada(rota, narracao, orcamento, travados,
                                                                           resolvidos_rodada, mundo_antes)
                    dados["ia"] = {**resumo_da_ia(USO_DO_TURNO.get(), modelo_ia, rota, reserva=reserva), "rodada": rodada}
                    usou_ia = not reserva and any(e.get("motivo") == "ok" for e in (USO_DO_TURNO.get() or []))
                finally:
                    USO_DO_TURNO.reset(uso_token)
            parsed = parse_narration(bruto)
            texto = separar_nomes_colados(parsed.narrative.strip(), nomes_da_cena(mundo_antes, mundo, extras=tuple(
                f.name for f in fichas.values())))
            if moralizes(texto):
                texto = strip_moralizing(texto)
            if not abertura:
                # A narração da rodada não reconta a abertura (nem repete a última cena): o log mostra cada
                # parágrafo uma vez só. Sem reescrita (continua 1 chamada por rodada): tira os parágrafos repetidos.
                texto = _sem_repeticao(texto, self._narracoes_do_ato(grupo_id, int(dados.get("rodadaInicioAto") or 1)))
                if not texto:
                    texto = _cena_de_reserva(travados)
            if not texto:
                raise GrupoErro(503, "narrador", "O mestre não devolveu a cena. Nada foi gravado; tentem de novo.")
            recusa = await self.narrator.moderator.check(texto, "output")
            if recusa is not None:
                texto = "A cena se fecha antes de mostrar isso. Tentem outra ação."
            patch = dict(parsed.patch if recusa is None else {})
            self._registrar_ecos(patch.pop("ecos", None), mundo, dados)
            patch.pop("local", None)
            acoes_txt = " ".join(a["texto"] for a in por_assento)
            patch, updates = validate_narrator_patch(mundo, patch, acoes_txt, abertura=abertura,
                                                     progresso=progresso_do_turno(resolvidos_rodada, mundo_antes))
            protegido = {k: mundo[k] for k in ("inimigos", "progressoConclusao", "marcosConclusao", "marcosConclusaoRequeridos",
                                                "roteiroId", "recompensaElegivel", "grupo") if k in mundo}
            mundo = apply_patch(mundo, patch)
            mundo.update(protegido)
            apply_engine_updates(mundo, updates)
            # Fase 1d (bugs 1 e 2): marco de chegada vale pela chegada (o herói agiu na frente do lugar) e marco ligado
            # a um inimigo vale quando o grupo o encara, sem depender de um teste novo escondido na mesma rodada.
            marcos_do_evento = [] if abertura else _marcos_do_evento(mundo, ato, por_assento, nomes_frente, acoes_txt)
            # Desfecho e fim liberado, como no jogo solo (app/desfecho.py): sem isso a mesa nunca via os chips
            # da decisão final nem saía de um passo do meio travado.
            from app.desfecho import atualizar as atualizar_desfecho

            atualizar_desfecho(mundo, mundo_antes, updates)
            mundo["lugar"] = mundo.get("lugar") or historia.place
            # Bug 15 (15/12): cada NPC fica onde foi visto, como no solo (app/turno_etapas.py). Sem isso a Dona Ilda,
            # vista na praia, seguia "na cena" dentro do casco e a sugestão "Falar com Dona Ilda" não saía.
            from app.memory import sincronizar_presenca

            sincronizar_presenca(mundo, str(mundo_antes.get("local") or mundo_antes.get("lugar") or ""), patch, acoes_txt)
            terminou = mundo.get("objetivoStatus") == "concluida" and mundo.get("recompensaElegivel")
            caidos = all(int(h.get("vida") or 0) <= 0 for h in mundo["grupo"]["herois"].values())
            proximo = indice + 1 if terminou and indice + 1 < len(campanha.atos) else None
            # Fase 1e: a recompensa lê o mundo da noite que acabou (antes lia o da noite seguinte, e os passos
            # contornados se perdiam) e os turnos de cada herói desde o começo dela.
            mundo_da_noite, inicio_da_noite = mundo, int(dados.get("rodadaInicioAto") or 1)
            ordem = [uid for uid in mundo["grupo"].get("ordem") or fichas if uid in fichas]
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
                for acao in por_assento:
                    self._mensagem(grupo_id, rodada, "jogador", acao["user_id"], acao["texto"], now)
                self._mensagem(grupo_id, rodada, "narrador", None, texto, now)
                # Bug 1 (playtest de 15/12): o que o motor recusou chega à mesa, não só ao narrador. Sem isso, o
                # grupo repetia "pego o diário" (mesma abordagem) e a entrega sem saber o que faltava, em loop.
                for linha in [*linhas_sino, *avisos, *marcos_do_evento, *_falta_na_mesa(mundo, terminou)]:
                    self._mensagem(grupo_id, rodada, "sistema", None, linha, now)
                estado, final, ato_novo = "ativo", "", indice
                mesclar_diario(dados, mundo, indice)  # o Diário da campanha guarda quem a mesa conheceu e as pistas
                if proximo is not None:
                    self._mensagem(grupo_id, rodada, "sistema", None,
                                   f"Fim da noite{': ' + campanha.resumo_atos[indice] if indice < len(campanha.resumo_atos) else ''}. Cada herói recebe XP e Runas.", now)
                    # Fase 1d (bug 4): a Liga fecha só na conclusão formal da campanha (último ato) ou na derrota; o fim de
                    # uma noite do meio não abre o diálogo de vitória. A noite seguinte é montada de novo depois da
                    # recompensa, com a ficha relida (bug 8, _remontar_noite).
                    mundo = self._montar_ato(campanha, proximo, fichas, ordem, dados, mundo["grupo"]["herois"])
                    dados["rodadaInicioAto"] = rodada + 1
                    dados["invocados"] = 0
                    ato_novo = proximo
                    resultado = "proximo_ato"
                elif terminou:
                    estado, final = "encerrado", "vitoria"
                    self._liga_fechar(grupo, dados, "vitoria", now)
                    self._mensagem(grupo_id, rodada, "sistema", None, "Campanha concluída! Cada herói recebe XP e Runas.", now)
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
                    self._mensagem(grupo_id, rodada, "sistema", None, "Todos os heróis caíram. Fim da campanha.", now)
                    resultado = "fim"
                self.db.execute(
                    """UPDATE grupos SET world_json = ?, rolagens_json = ?, dados_json = ?, round = ?, ato = ?, state = ?, resultado = ?,
                       updated_at = ? WHERE id = ?""",
                    (json.dumps(mundo, ensure_ascii=False), json.dumps(rolagens, ensure_ascii=False), json.dumps(dados, ensure_ascii=False),
                     rodada if abertura else rodada + 1, ato_novo, estado, final, now, grupo_id))
                from app.bestiario import registrar

                registrar(self.db, list(fichas), mundo, now, luta=grupo_id)  # bestiário (C1): a mesa inteira viu a criatura
            salvo = True
            if usou_ia:
                # Limite diário de turnos com narrador (opção A): a rodada conta 1 turno para cada um que agiu
                # nela; a abertura do ato conta para o anfitrião.
                self._contar_turnos_ia([grupo["host_user_id"]] if abertura else [a["user_id"] for a in por_assento])
            if terminou:
                self._recompensar(grupo_id, fichas, now, indice, campanha, ultimo=proximo is None, dados=dados,
                                  mundo=mundo_da_noite, rodada=rodada,
                                  turnos=self._turnos_da_noite(grupo_id, inicio_da_noite))
            self._remontar_noite(grupo_id, campanha, proximo, ordem)
        except NarratorUnavailable as exc:
            log_narrator_failure(exc, self.settings.secrets)
            raise GrupoErro(503, "narrador", player_failure_text(exc, self.settings)) from exc
        finally:
            self._ocupado.discard(grupo_id)
            if not salvo:
                for acao in acoes:  # rodada não gravada: a cota de todos volta e as ações continuam prontas
                    self.store.refund_turn(acao["user_id"], acao["turno_dia"])
                with self.store._lock, self.db:
                    self.db.execute("UPDATE grupo_acoes SET pronto = 0, turno_dia = '' WHERE grupo_id = ? AND round = ?", (grupo_id, rodada))
        return resultado

    def _remontar_noite(self, grupo_id: str, campanha: CampanhaGrupo, indice: int | None, ordem: list[str]) -> None:
        """Fase 1d (bug 8): a noite seguinte era montada com as fichas lidas no começo da rodada, antes de a
        recompensa subir o nível, e a mesa da noite II mostrava a vida e os PE do nível antigo. Depois de pagar,
        a ficha é relida e a noite é montada de novo (a mochila da noite anterior segue). Sem noite seguinte, nada."""
        if indice is None:
            return
        with self.store._lock:
            atual = self.db.execute("SELECT state, ato, world_json, dados_json FROM grupos WHERE id = ?", (grupo_id,)).fetchone()
        if atual is None or atual["state"] != "ativo" or int(atual["ato"] or 0) != indice:
            return
        membros = {m["user_id"]: m for m in self._membros(grupo_id) if m["state"] == "aceito"}
        ordem = [uid for uid in ordem if uid in membros]
        fichas = {uid: self.store.get_character(uid, str(membros[uid]["character_id"] or "")) for uid in ordem}
        fichas = {uid: f for uid, f in fichas.items() if f is not None}
        ordem = [uid for uid in ordem if uid in fichas]
        if not ordem:
            return
        mundo_antes = json.loads(atual["world_json"] or "{}")
        dados = json.loads(atual["dados_json"] or "{}")
        mundo = self._montar_ato(campanha, indice, fichas, ordem, dados, (mundo_antes.get("grupo") or {}).get("herois"))
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET world_json = ?, dados_json = ? WHERE id = ? AND ato = ? AND state = 'ativo'",
                            (json.dumps(mundo, ensure_ascii=False), json.dumps(dados, ensure_ascii=False), grupo_id, indice))

    @asynccontextmanager
    async def _vaga(self):
        """Uma vaga do narrador (LLM_MAX_CONCURRENCY). Todas ocupadas: o mesmo aviso do solo, não um erro 500."""
        try:
            async with self.narrator.gate:
                yield
        except (GateFull, GateTimeout) as exc:
            raise GrupoErro(429, "ocupado", mensagem_ocupado(self.settings.queue_wait_seconds)) from exc

    async def _cena_da_rodada(self, rota: str, narracao: list[dict], orcamento: float, travados: list,
                              resolvidos: list[dict], mundo_antes: dict) -> tuple[str, str, bool]:
        """A narração da rodada (prosa, com prazo e teto). Sem resposta depois que os dados já rolaram, a rodada
        fecha com o que o motor resolveu (narração de reserva, como no solo); na abertura, a falha sobe."""
        try:
            bruto, modelo, *_ = await self.narrator._gather(rota, narracao, expect="prose", prazo=time.monotonic() + orcamento,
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

    def _narracoes_do_ato(self, grupo_id: str, rodada_inicio: int) -> list[str]:
        """Textos do mestre já gravados neste ato (a abertura primeiro), para não repetir parágrafos."""
        return [r["content"] for r in self._rows(
            "SELECT content FROM grupo_mensagens WHERE grupo_id = ? AND role = 'narrador' AND round >= ? ORDER BY id DESC LIMIT 6",
            (grupo_id, rodada_inicio))][::-1]

    def _invocar(self, mundo: dict, ato, dados: dict) -> list[str]:
        """O invocador (o sino) chama um Eco por rodada até cair. Cada Eco perdoado segura uma chamada."""
        invocador = next((i for i in mundo.get("inimigos") or [] if i.get("invocador") and int(i.get("vida") or 0) > 0), None)
        if invocador is None or int(dados.get("invocados") or 0) >= MAX_INVOCADOS:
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
        mundo.setdefault("inimigos", []).append({
            **modelo, "id": f"invocado_{dados['invocados']}", "vidaMax": modelo["vida"], "ativo": True, "frente": frente})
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

    def _turnos_da_noite(self, grupo_id: str, inicio: int) -> dict[str, int]:
        """Fase 1e: quantas rodadas narradas cada herói jogou na noite (as ações dele gravadas na mesa)."""
        with self.store._lock:
            linhas = self.db.execute(
                "SELECT user_id, COUNT(DISTINCT round) AS n FROM grupo_mensagens WHERE grupo_id = ? AND role = 'jogador' "
                "AND round >= ? AND user_id IS NOT NULL GROUP BY user_id", (grupo_id, int(inicio))).fetchall()
        return {str(r["user_id"]): int(r["n"]) for r in linhas}

    def _recompensar(self, grupo_id: str, fichas: dict, now: int, indice: int, campanha: CampanhaGrupo, *, ultimo: bool,
                     dados: dict, mundo: dict | None = None, rodada: int = 0, turnos: dict | None = None) -> None:
        """XP na ficha e Runas/Diamantes na carteira de cada herói, uma vez por ato (chaves idempotentes).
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
        for uid, ficha in fichas.items():
            # XP e Runas pelo rank da noite (plano de progressão, fase 2), conforme o nível de cada herói.
            premio = recompensa_de_conclusao(rank_ato, "grupo", int((ficha.sheet or {}).get("nivel") or 1),
                                             vezes_concluido(ficha.sheet or {}, chave_ato), pulados,
                                             None if turnos is None else int(turnos.get(uid) or 0))
            # Teto diário por faixa (app/progressao.py): um nível por dia do 5 ao 10, meio nível do 11 em diante.
            xp_pago, sheet, motivo_teto = aplicar_teto_diario(ficha.sheet or {}, premio["xp"],
                                                          day_key(now, self.settings.day_offset_hours))
            sheet = recompute_pe(grant_xp(sheet, xp_pago, ficha.attributes["vigor"]), ficha.attributes)
            sheet = marcar_conclusao(sheet, chave_ato)
            # Guilda: o ato vencido em grupo conta como missão do rank dele (uma vez por herói e por ato).
            if indice < len(campanha.atos):
                from app.guilda import rank_por_nivel, registrar_feitos

                roteiro = campanha.atos[indice].script
                sheet = registrar_feitos(sheet, [{
                    "tipo": "missao", "id": roteiro.id, "nome": roteiro.title,
                    "rank": rank_por_nivel(roteiro.recommended_level or campanha.recommended_level)}], now)
            if ultimo and (dados.get("ecos") or {}).get(uid):
                memorias = list(sheet.get("memoriasGrupo") or [])
                for e in dados["ecos"][uid]:
                    if e.get("estado"):
                        memorias.append(f"{campanha.title}: o Eco de {e['nome']} foi {e['estado']}.")
                sheet["memoriasGrupo"] = memorias[-20:]
            sheet, achado = _achado_epico_grupo(sheet, f"epico:grupo:{grupo_id}:{uid}{sufixo}", rank_ato, ultimo, premio)
            # Fase 1e (auditoria de lendários): o item de história da campanha vem uma vez por herói. Antes só não
            # repetia se ainda estava na mochila; quem vendesse ou guardasse podia ganhar de novo jogando outra vez.
            itens_do_heroi = [] if campanha.id in (sheet.get("recompensasCampanha") or []) else itens
            if itens_do_heroi:
                sheet["recompensasCampanha"] = [*(sheet.get("recompensasCampanha") or []), campanha.id][-200:]
            ficha.sheet = sheet
            self.store.update_character_sheet(ficha)
            pago = pagar_recompensa(self.store, character_id=ficha.id, user_id=uid, tipo="campanha",
                                    missao_id=f"grupo:{grupo_id}:{uid}{sufixo}", now=now,
                                    runas=premio["runas"] + int((achado or {}).get("runas") or 0))
            with self.store._lock, self.db:
                self._mensagem(grupo_id, rodada, "sistema", None,
                               _linha_da_recompensa(ficha.name, xp_pago, premio, motivo_teto, pago, achado, itens_do_heroi, ultimo), now)
            if achado:
                with self.store._lock, self.db:
                    self._mensagem(grupo_id, rodada, "sistema", None, f"{ficha.name}: {achado['linha']}", now)
            if achado and achado.get("nome"):
                from app.poderes_mundo import entregar_na_mochila

                self.store.mutate_satchel(uid, ficha.id, lambda mochila, chave=f"epico:grupo:{grupo_id}:{uid}{sufixo}",
                                          nome=achado["nome"]: entregar_na_mochila(mochila, chave, nome))
            for item in itens_do_heroi:
                def entregar(mochila, nome=item["nome"]):
                    inventario = list(mochila.get("inventario") or [])
                    if nome in inventario:
                        return {"ok": True, "repetida": True}
                    mochila["inventario"] = inventario + [nome]
                    return {"ok": True}
                self.store.mutate_satchel(uid, ficha.id, entregar)


def _achado_epico_grupo(sheet: dict, semente: str, rank: str, ultimo: bool,
                        premio: dict | None = None) -> tuple[dict, dict | None]:
    """Achado épico de cada herói no ato de campanha (app/achado_epico.py): 2%, ou 8% no fim da campanha na primeira
    vez, com os freios do XP (repetição e herói acima da faixa, do prêmio da noite)."""
    from app import achado_epico

    premio = premio or {}
    pct = achado_epico.chance("grupo", rank, ultimo=ultimo, vezes_antes=int(premio.get("vezesAntes") or 0),
                              abaixo=bool(premio.get("abaixoDoNivel")))
    return achado_epico.sortear(sheet, semente, pct, rank=rank, ultimo=ultimo)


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


def _guardar_inspiracao(store, ficha, resolvido: dict) -> None:
    if _inspiracao_mudou(ficha, resolvido):
        store.update_character_sheet(ficha)


def _avisos_do_motor(nome: str, resolvido: dict) -> list[str]:
    """Linhas do motor que o jogador precisa ver na mesa: a mesma abordagem que não rola de novo ("↺")."""
    return [f"{nome}: {linha}" for linha in resolvido.get("linhas") or [] if str(linha).startswith("↺")]


def _marcos_do_evento(mundo: dict, ato, por_assento: list, nomes_frente: dict, acoes_txt: str) -> list[str]:
    """Fase 1d (bugs 1 e 2): marco de chegada vale pela chegada (o herói agiu na frente do lugar) e marco ligado a um
    inimigo vale quando o grupo o encara, sem depender de um teste novo escondido na mesma rodada."""
    from app.desfecho import marcos_por_evento

    onde_agiram = {(mundo["grupo"]["herois"].get(a["user_id"]) or {}).get("local") for a in por_assento} - {None, ""}
    lugares = [nomes_frente.get(f, f) for f in onde_agiram] + list(onde_agiram)
    if not ato.frentes and por_assento:
        lugares.append(str(mundo.get("local") or ""))
    rotulos = {m.get("id"): m.get("rotulo") for m in mundo.get("marcosConclusao") or []}
    return [f"Marco cumprido: {rotulos.get(k) or k}." for k in marcos_por_evento(mundo, lugares=lugares, texto=acoes_txt)]


def _linha_da_recompensa(nome: str, xp: int, premio: dict, motivo_teto: str, pago: dict, achado: dict | None,
                         itens: list[dict], ultimo: bool) -> str:
    """Bug 1 (playtest de 15/12): a tela de fim mostra o que cada herói ganhou, item por item. Fase 1d (bugs 10 e 11):
    cada ganho diz de onde veio (a conclusão da noite ou da campanha, o item da campanha, o achado épico) e o XP
    menor diz por quê (abaixo do nível, repetição, teto do dia), em vez de números sem motivo."""
    fonte = "pela conclusão da campanha" if ultimo else "pela conclusão da noite"
    runas = int(premio.get("runas") or 0) + int((achado or {}).get("runas") or 0)
    diamantes = int((pago.get("pagou") or pago.get("valores") or {}).get("diamantes") or 0)  # o que entrou de fato
    ganhos = [f"+{xp} XP", f"+{runas} Runas"] + ([f"+{diamantes} Diamantes"] if diamantes else [])
    texto = f"Recompensa de {nome}: " + ", ".join(ganhos) + f" {fonte}"
    extras = [f"{i['nome']} (item da campanha)" for i in itens]
    if achado and achado.get("nome"):
        extras.append(f"{achado['nome']} (achado épico)")
    if extras:
        texto += "; " + ", ".join(extras)
    motivos = "; ".join(m for m in (str(premio.get("motivo") or ""), str(motivo_teto or "")) if m)
    if motivos:
        texto += f". XP menor por: {motivos}"
    return texto + "."


def _frente_pelo_texto(frentes, texto: str) -> str:
    """A frente que a ação nomeia com um verbo de ir ("chego à Ponte Velha", "corro para o moinho"); "" se nenhuma."""
    import re

    from app.desfecho import _fold
    from app.engine.resolve import MOVE_WORDS

    dobrado = _fold(texto)
    if not frentes or (re.search(MOVE_WORDS, dobrado) is None and re.search(r"\bcheg\w*", dobrado) is None):
        return ""
    palavras = re.findall(r"\w+", dobrado)
    melhor, posicao = "", len(palavras)
    for fid, nome in frentes:
        chaves = {w for w in re.findall(r"\w+", _fold(nome)) if len(w) >= 4 and w not in _GENERICAS_DE_LUGAR} | {_fold(fid)}
        # A frente citada primeiro ("chego à Ponte Velha do Relento" é a ponte, não a estrada do Relento).
        primeira = next((i for i, w in enumerate(palavras) if w in chaves), None)
        if primeira is not None and primeira < posicao:
            melhor, posicao = fid, primeira
    return melhor


_GENERICAS_DE_LUGAR = {"velha", "velho", "campo", "grande", "sala", "salao", "lado", "beira", "meio"}


def _falta_na_mesa(mundo: dict, terminou: bool) -> list[str]:
    """O caminho do marco que falta (app/desfecho.py) quando o narrador tentou encerrar ou o fim está travado."""
    if terminou:
        return []
    falta = mundo.get("faltaParaEncerrar") or []
    if falta:
        return ["Ainda não dá para encerrar. Falta: " + ", ".join(str(f) for f in falta) + "."]
    dica = str(mundo.get("dicaDoMarco") or "")
    return [dica] if dica else []
