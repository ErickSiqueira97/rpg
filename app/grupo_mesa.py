"""Mesa em grupo (app/grupo.py), parte do GrupoService: o que a tela vê, o saguão, a Liga Ranqueada, a gestão da sala, o chat e as consultas para amigos e ADM."""

from __future__ import annotations

import json
import secrets

from app.grupo_comum import (
    CAMPANHA_INATIVA_SEGUNDOS,
    CHAT_GUARDAR,
    CHAT_MAX,
    CHAT_POR_MINUTO,
    CODIGO_JANELA,
    CODIGO_LETRAS,
    CODIGO_NEUTRO,
    CODIGO_SEGUNDOS,
    CODIGO_TAMANHO,
    CODIGO_TENTATIVAS,
    CONVITE_SEGUNDOS,
    MAX_JOGADORES,
    MIN_JOGADORES,
    SALA_INATIVA_SEGUNDOS,
    SALA_TOQUE_SEGUNDOS,
    GrupoErro,
    _visao,
    diario_publico,
)
from app.grupo_historias import historia_por_id
from app.mesa_cosmeticos import equipada as mesa_equipada


class TelaDaMesa:
    """Parte do GrupoService (mixin): o que a tela vê, o saguão, a Liga Ranqueada, a gestão da sala, o chat e as consultas para amigos e ADM."""

    # ------------------------------------------------------------------ o que a tela vê
    def listar(self, user) -> dict:
        self._fechar_paradas()
        rows = self._rows(
            """SELECT g.* FROM grupos g JOIN grupo_membros m ON m.grupo_id = g.id
               WHERE m.user_id = ? AND m.state IN ('convidado', 'aceito') AND g.state IN ('lobby', 'ativo', 'encerrado')
               ORDER BY g.updated_at DESC LIMIT 20""", (user.id,))
        return {"mesas": [self._resumo(user, r) for r in rows], "historias": self.historias(),
                "discordUrl": self.settings.discord_url or None}

    def _resumo(self, user, grupo) -> dict:
        membros = self._membros(grupo["id"])
        campanha = historia_por_id(grupo["script_id"])
        eu = next((m for m in membros if m["user_id"] == user.id), None)
        nomes = {r["id"]: r["username"] for r in self._rows(
            f"SELECT id, username FROM users WHERE id IN ({','.join('?' * len(membros))})", [m["user_id"] for m in membros])} if membros else {}
        pronto = self._rows("SELECT 1 FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ? AND pronto = 1",
                            (grupo["id"], grupo["round"], user.id))
        indice = int(grupo["ato"] or 0)
        dados = json.loads(grupo["dados_json"] or "{}")
        total = len(campanha.atos) if campanha else 1
        return {
            "id": grupo["id"], "historiaId": grupo["script_id"],
            "titulo": campanha.title if campanha else grupo["script_id"], "estado": grupo["state"],
            "rodada": max(1, int(grupo["round"]) - int(dados.get("rodadaInicioAto") or 1) + 1) if grupo["state"] != "lobby" else 0,
            "rodadaGeral": grupo["round"], "resultado": grupo["resultado"], "anfitriao": grupo["host_user_id"] == user.id,
            "anfitriaoNome": nomes.get(grupo["host_user_id"], ""), "meuEstado": eu["state"] if eu else "",
            "suaVez": grupo["state"] == "ativo" and not pronto,
            # Fase 1d (bug 7): campanha parada não morre; fica pausada com tudo salvo e volta de onde parou.
            "pausada": grupo["state"] == "ativo" and bool(dados.get("pausada")),
            "ato": {"numero": indice + 1, "total": total,
                    "titulo": (campanha.resumo_atos[indice] if campanha and indice < len(campanha.resumo_atos) else "")},
            "jogadores": [{"usuario": nomes.get(m["user_id"], ""), "estado": m["state"]} for m in membros if m["state"] in {"convidado", "aceito"}],
        }

    def ver(self, user, grupo_id: str) -> dict:
        self._fechar_paradas()
        self._expirar(grupo_id)
        grupo = self._grupo(grupo_id)
        eu_membro = self._membro(grupo_id, user.id)
        if eu_membro["state"] == "convidado" and not eu_membro["visto_at"]:
            with self.store._lock, self.db:  # abriu a sala: no saguão deixa de ser "Convite pendente"
                self.db.execute("UPDATE grupo_membros SET visto_at = ? WHERE grupo_id = ? AND user_id = ?", (self.now(), grupo_id, user.id))
        if grupo["state"] == "lobby" and eu_membro["state"] == "aceito" and self.now() - int(grupo["updated_at"]) >= SALA_TOQUE_SEGUNDOS:
            self._tocar(grupo_id)  # alguém está na sala: ela não fecha por inatividade
        mundo = json.loads(grupo["world_json"] or "{}")
        dados = json.loads(grupo["dados_json"] or "{}")
        herois = (mundo.get("grupo") or {}).get("herois") or {}
        frentes = [{"id": f, "nome": n} for f, n in (mundo.get("grupo") or {}).get("frentes") or []]
        nome_frente = {f["id"]: f["nome"] for f in frentes}
        rodada = int(grupo["round"])
        acoes = {a["user_id"]: a for a in self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ?", (grupo_id, rodada))}
        jogadores, nomes, usuarios = [], {}, {}
        for m in self._membros(grupo_id):
            ficha = self.store.get_character(m["user_id"], m["character_id"]) if m["character_id"] else None
            nomes[m["user_id"]] = ficha.name if ficha else ""
            dono = self._usuario(m["user_id"])
            usuarios[m["user_id"]] = dono.username if dono else ""
            if m["state"] not in {"convidado", "aceito"}:
                continue
            u = self._usuario(m["user_id"])
            h = herois.get(m["user_id"]) or {}
            jogadores.append({
                "assento": m["seat"], "usuario": u.username if u else "", "voce": m["user_id"] == user.id, "estado": m["state"],
                "nome": ficha.name if ficha else "", "classe": (ficha.sheet or {}).get("classe") if ficha else "",
                "retrato": (ficha.sheet or {}).get("retrato") if ficha else None,
                # Avatar redondo do assento (só tela): a gravura da raça quando não há retrato enviado.
                "racaId": str((ficha.sheet or {}).get("racaId") or "") if ficha else "",
                "corpo": str((ficha.sheet or {}).get("corpo") or "") if ficha else "",
                "vida": h.get("vida"), "vidaMax": h.get("vidaMax"), "vidaTemp": int(h.get("vidaTemp") or 0),
                "pe": h.get("pe"), "peMax": h.get("peMax"), "furia": bool(h.get("furiaAtiva")),
                "frente": h.get("local") if frentes else None, "frenteNome": nome_frente.get(h.get("local") or "", ""),
                "pronto": bool(acoes.get(m["user_id"]) and acoes[m["user_id"]]["pronto"]),
                # Sem turnos com narrador hoje: a mesa não espera por ele ("Faltam" não o lista).
                "limiteIa": grupo["state"] == "ativo" and m["state"] == "aceito" and self._aviso_limite_ia(
                    m["user_id"], ja_pronto=bool(acoes.get(m["user_id"]) and acoes[m["user_id"]]["pronto"])) is not None,
                "anfitriao": m["user_id"] == grupo["host_user_id"],
                # Convite que a pessoa ainda não abriu: o saguão mostra "Convite pendente" e "Convidar de novo".
                "pendente": m["state"] == "convidado" and not m["visto_at"] and m["user_id"] != user.id,
                "reconvidarEm": self._reconvidar_em(grupo, m) if m["state"] == "convidado" and not m["visto_at"] else 0,
                # "Adicionar amigo" (fim da campanha e saguão): amigo, enviado, recebido, bloqueado ou vazio.
                "relacao": self.amigos.relacao(user.id, m["user_id"]) if self.amigos is not None else "",
                "personagemId": m["character_id"] if m["user_id"] == user.id else None,
                # Selo de pronto de cada um: os outros veem o lacre que a pessoa escolheu.
                "selo": mesa_equipada(self.store.user_prefs(m["user_id"]), self.store.owned_cosmetics(m["user_id"])).get("selo", "padrao"),
            })
        mensagens = [{"id": r["id"], "rodada": r["round"], "papel": r["role"], "nome": nomes.get(r["user_id"] or "", ""),
                      "usuario": usuarios.get(r["user_id"] or "", ""), "texto": r["content"]}
                     for r in self._rows("SELECT * FROM grupo_mensagens WHERE grupo_id = ? ORDER BY id DESC LIMIT 60", (grupo_id,))][::-1]
        minha = acoes.get(user.id)
        progresso = mundo.get("progressoConclusao") or {}
        from app.desfecho import abordagem_do_marco
        from app.mapas import objetivo_do_marco

        roteiro = str(mundo.get("roteiroId") or "")
        # Fase 1d (bug 1): o marco pendente diz o que falta ("falta: um herói chegar à frente Ponte Velha"), para o
        # caminho nunca ficar escondido atrás de uma abordagem que a tela não mostra.
        marcos = [{"rotulo": m.get("rotulo"), "feito": bool(progresso.get(m.get("id"))),
                   "objetivo": objetivo_do_marco(roteiro, str(m.get("id") or ""), str(m.get("rotulo") or "")),
                   "falta": "" if progresso.get(m.get("id")) or not m.get("id") else abordagem_do_marco(mundo, m, nome_frente)}
                  for m in mundo.get("marcosConclusao") or []]
        meus_ecos = [{"nome": e["nome"], "como": e["como"], "estado": e.get("estado", "")}
                     for e in (dados.get("ecos") or {}).get(user.id) or []]
        ia = dados.get("ia") or {}
        aceitos = [j for j in jogadores if j["estado"] == "aceito"]
        meu_mundo = self._meu_mundo(grupo, user.id)
        eu_pronto = bool(minha and minha["pronto"])
        return {
            **self._resumo(user, grupo),
            "lugar": mundo.get("local") or mundo.get("lugar") or "",
            "objetivo": mundo.get("objetivo") or "",
            "marcos": marcos,
            "frentes": frentes,
            "inimigosPorFrente": [{"nome": i.get("nome"), "frente": nome_frente.get(i.get("frente") or "", ""),
                                   "vida": i.get("vida"), "vidaMax": i.get("vidaMax")}
                                  for i in mundo.get("inimigos") or [] if frentes and int(i.get("vida") or 0) > 0 and i.get("ativo")],
            "meusEcos": meus_ecos,
            "jogadores": jogadores,
            # Amigos que pediram um tempo a você ("Agora não" ou "Recusar"): o botão deles espera.
            "pausasConvite": (self.pausas_do_anfitriao(user.id)
                              if grupo["state"] == "lobby" and grupo["host_user_id"] == user.id else []),
            "minhaAcao": {"texto": minha["texto"] if minha else "", "pronto": bool(minha and minha["pronto"])},
            "narrando": grupo_id in self._ocupado,
            "mensagens": mensagens,
            # O mundo como o seu herói vê (como na missão): vida, inimigos da sua frente, NPCs, mapa e as sugestões de
            # combate. A tela da mesa usa para a ficha, a mochila, o mapa e a faixa de ideias.
            "meuMundo": meu_mundo,
            # Fase 1d (bug 9): o Diário da campanha inteira (quem a mesa conheceu e as pistas de todas as noites).
            "diario": diario_publico(dados, meu_mundo) if grupo["state"] in {"ativo", "encerrado"} else None,
            # A ficha do seu herói com os números desta noite (vida, PE, mochila e equipamento do mundo da mesa), a mesma
            # conta que a missão manda em "detalhamentoFicha": a tela da mesa usa na Ficha e na Mochila (Fase 0).
            "meuDetalhamento": self._meu_detalhamento(grupo, user.id),
            "podeRerrolar": self._pode_rerrolar(grupo, user.id),
            # "voce": a sua rolagem tem o botão de lançar (como na missão); as dos outros rolam sozinhas.
            "rolagens": [{**r, "voce": r.get("userId") == user.id} for r in json.loads(grupo["rolagens_json"] or "[]")],
            "discordUrl": self.settings.discord_url or None,
            # Quem narrou a última rodada (igual ao turno solo): provedor, modelo e o motivo do fallback.
            "provedor": ia.get("provedor", ""), "modelo": ia.get("modelo", ""), "motivo": ia.get("motivo", ""),
            "rodadaNarrada": ia.get("rodada"),
            # Sobrou só você na campanha: a tela oferece encerrar ou continuar sozinho (a mesa não trava).
            "sozinho": grupo["state"] == "ativo" and len(aceitos) == 1 and aceitos[0]["voce"],
            "sozinhoDecidido": dados.get("sozinho") == user.id,
            # Você usou os turnos com narrador de hoje: o aviso do solo; a mesa segue sem a sua ação.
            "limiteIa": self._aviso_limite_ia(user.id, ja_pronto=eu_pronto) if grupo["state"] == "ativo" else None,
            # Fase 1d (bug 5): quem ficou sem turnos hoje. Os outros veem e escolhem pausar ou seguir sem a pessoa.
            "semTurnos": [{"usuario": j["usuario"], "nome": j["nome"]} for j in aceitos if j["limiteIa"] and not j["voce"]]
            if grupo["state"] == "ativo" else [],
            "seguindoSem": [usuarios.get(u, "") for u in dados.get("seguirSem") or [] if usuarios.get(u)],
            "pausa": self._pausa_publica(grupo, dados),
            # Fase 1d (bug 15): o topo (Runas, Diamantes, nível, PV e turnos) muda sem recarregar o lobby.
            "topo": self._topo(user, grupo, eu_membro),
            # Liga Ranqueada: há resultado de noite ranqueada que você ainda não viu (a tela abre o pós-partida).
            "ligaPendente": bool(self.liga is not None and self.liga.tem_pendente(user.id)),
            **self._saguao(user, grupo),
        }

    # ------------------------------------------------------------------ saguão (sala de espera)
    def _meu_detalhamento(self, grupo, user_id: str) -> dict | None:
        if grupo["state"] not in {"ativo", "encerrado"}:
            return None
        mundo = json.loads(grupo["world_json"] or "{}")
        heroi = ((mundo.get("grupo") or {}).get("herois") or {}).get(user_id)
        membro = self._membro(grupo["id"], user_id)
        ficha = self.store.get_character(user_id, membro["character_id"]) if membro["character_id"] else None
        if not isinstance(heroi, dict) or ficha is None:
            return None
        from app.rotas_comum import _character_detail

        return _character_detail(ficha.attributes, ficha.sheet or {}, ficha.archetype, name=ficha.name, origin=ficha.origin,
                                 concept=ficha.concept, world=_visao(mundo, heroi))

    def _pode_rerrolar(self, grupo, user_id: str) -> bool:
        """Bug 21 (15/12): com a última rolagem de cada herói guardada, a mesa oferece a rerrolagem como no solo."""
        from app.engine.acao_testes import pode_rerrolar

        if grupo["state"] != "ativo":
            return False
        mundo = json.loads(grupo["world_json"] or "{}")
        heroi = ((mundo.get("grupo") or {}).get("herois") or {}).get(user_id)
        membro = self._membro(grupo["id"], user_id)
        ficha = self.store.get_character(user_id, membro["character_id"]) if membro["character_id"] else None
        return isinstance(heroi, dict) and ficha is not None and pode_rerrolar(ficha.sheet or {}, heroi)

    def _meu_mundo(self, grupo, user_id: str) -> dict | None:
        if grupo["state"] not in {"ativo", "encerrado"}:
            return None
        mundo = json.loads(grupo["world_json"] or "{}")
        heroi = ((mundo.get("grupo") or {}).get("herois") or {}).get(user_id)
        if not isinstance(heroi, dict):
            return None
        from app.engine.npcs import mundo_publico

        return mundo_publico(_visao(mundo, heroi))

    def _saguao(self, user, grupo) -> dict:
        campanha = historia_por_id(grupo["script_id"])
        codigo = ""
        if grupo["state"] == "lobby" and grupo["host_user_id"] == user.id and int(grupo["codigo_expira"] or 0) > self.now():
            codigo = grupo["codigo"]
        nomes = {}
        chat = []
        for r in self._rows("SELECT * FROM grupo_chat WHERE grupo_id = ? ORDER BY id DESC LIMIT ?", (grupo["id"], CHAT_GUARDAR))[::-1]:
            if r["user_id"] and r["user_id"] not in nomes:
                u = self._usuario(r["user_id"])
                nomes[r["user_id"]] = u.username if u else ""
            chat.append({"id": r["id"], "usuario": nomes.get(r["user_id"] or "", ""), "texto": r["texto"],
                         "sistema": not r["user_id"], "voce": r["user_id"] == user.id})
        return {
            "maxJogadores": MAX_JOGADORES,
            "minimo": max(MIN_JOGADORES, campanha.minimo if campanha else MIN_JOGADORES),
            "codigo": codigo,
            "codigoExpira": int(grupo["codigo_expira"] or 0) if codigo else 0,
            "chat": chat,
            "fechaEm": int(grupo["updated_at"]) + SALA_INATIVA_SEGUNDOS if grupo["state"] == "lobby" else 0,
            "ranqueado": self._liga_saguao(user, grupo, campanha),
        }

    # ------------------------------------------------------------------ Liga Ranqueada (app/liga.py)
    def _liga_abrir(self, grupo, dados: dict, campanha, indice: int, fichas: dict, now: int) -> None:
        if self.liga is not None:
            self.liga.abrir_noite(dados, ranqueado=bool(grupo["ranqueado"]), campanha=campanha, indice=indice, fichas=fichas, now=now)

    def _liga_fechar(self, grupo, dados: dict, resultado: str, now: int) -> None:
        """Fim da noite ranqueada, dentro da transação que grava o fim (antes de a tela mostrar a narração)."""
        if self.liga is None or not dados.get("liga"):
            return
        sentados = [r["user_id"] for r in self.db.execute(
            "SELECT user_id FROM grupo_membros WHERE grupo_id = ? AND state = 'aceito'", (grupo["id"],)).fetchall()]
        self.liga.fechar_noite_sem_lock(dados, grupo_id=grupo["id"], script_id=grupo["script_id"], resultado=resultado,
                                        sentados=sentados, now=now)

    def _liga_saguao(self, user, grupo, campanha) -> dict | None:
        if self.liga is None or campanha is None:
            return None
        membro = next((m for m in self._membros(grupo["id"]) if m["user_id"] == user.id), None)
        ficha = self.store.get_character(user.id, membro["character_id"]) if membro and membro["character_id"] else None
        return self.liga.saguao(user.id, ranqueado=bool(grupo["ranqueado"]), campanha=campanha, sheet=ficha.sheet if ficha else None)

    def ranqueado(self, user, grupo_id: str, ligado: bool) -> dict:
        """Liga ou desliga o modo ranqueado: só o anfitrião, só no saguão (depois de começar, não muda)."""
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só quem abriu a mesa liga o modo ranqueado.")
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", "O modo ranqueado só muda antes de a campanha começar.")
        if ligado and (self.liga is None or self.liga.temporada() is None):
            raise GrupoErro(409, "liga", "A liga ainda não começou.")
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET ranqueado = ?, updated_at = ? WHERE id = ?", (1 if ligado else 0, self.now(), grupo_id))
        return self.ver(user, grupo_id)

    def _tocar(self, grupo_id: str) -> None:
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ? AND state = 'lobby'", (self.now(), grupo_id))

    def _fechar_paradas(self) -> None:
        """Sala (mesa em lobby) sem atividade por 30 min fecha sozinha; o código e os convites vencem junto.
        Campanha em jogo sem ninguém na mesa é encerrada. Campanha sem nenhuma ação por 30 min fica pausada, com tudo
        salvo, e volta de onde parou (Fase 1d, bug 7): antes ela era encerrada e a Liga contava derrota."""
        now = self.now()
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET state = 'cancelado', codigo = '' WHERE state = 'lobby' AND updated_at < ?",
                            (now - SALA_INATIVA_SEGUNDOS,))
            paradas = self.db.execute(
                """SELECT g.id, g.round, g.updated_at, g.dados_json,
                          (SELECT COUNT(*) FROM grupo_membros m WHERE m.grupo_id = g.id AND m.state = 'aceito') AS jogando,
                          (SELECT MAX(a.updated_at) FROM grupo_acoes a WHERE a.grupo_id = g.id) AS ultima_acao
                   FROM grupos g WHERE g.state = 'ativo'""").fetchall()
            mexidas = []
            for g in paradas:
                if g["id"] in self._ocupado:
                    continue  # o mestre está narrando agora
                ultima = max(int(g["updated_at"] or 0), int(g["ultima_acao"] or 0))
                if int(g["jogando"] or 0) == 0:
                    self._encerrar_sem_lock(g["id"], g["round"], "abandonada", "Todos deixaram a mesa. A campanha foi encerrada.", now)
                elif now - ultima >= CAMPANHA_INATIVA_SEGUNDOS and not json.loads(g["dados_json"] or "{}").get("pausada"):
                    self._pausar_campanha_sem_lock(g["id"], int(g["round"]), "inativa", now)
                else:
                    continue
                mexidas.append((g["id"], int(g["round"])))
        for gid, rodada in mexidas:
            self._devolver_prontos(gid, rodada)

    # ------------------------------------------------------------------ pausa e retomada (Fase 1d, bugs 5 e 7)
    def _pausar_campanha_sem_lock(self, grupo_id: str, rodada: int, motivo: str, now: int, quem: str = "") -> None:
        """Pausa a campanha com tudo salvo (o estado continua 'ativo': a tabela não ganha estado novo). A Liga não conta
        nada: pausa não é derrota. O código da sala volta a valer para quem já está na mesa retomar por ele."""
        grupo = self.db.execute("SELECT * FROM grupos WHERE id = ?", (grupo_id,)).fetchone()
        dados = json.loads(grupo["dados_json"] or "{}")
        dados["pausada"] = {"motivo": motivo, "desde": now, "quem": quem}
        codigo, expira = str(grupo["codigo"] or ""), int(grupo["codigo_expira"] or 0)
        if not codigo or expira <= now:
            codigo, expira = self._codigo_novo_sem_lock(now), now + CODIGO_SEGUNDOS
        self.db.execute("UPDATE grupos SET dados_json = ?, codigo = ?, codigo_expira = ?, updated_at = ? WHERE id = ?",
                        (json.dumps(dados, ensure_ascii=False), codigo, expira, now, grupo_id))
        self._mensagem(grupo_id, rodada, "sistema", None, _texto_pausa(motivo, quem, codigo), now)

    def _codigo_novo_sem_lock(self, now: int) -> str:
        codigo = ""
        for _ in range(20):
            codigo = "".join(secrets.choice(CODIGO_LETRAS) for _ in range(CODIGO_TAMANHO))
            if not self.db.execute("SELECT 1 FROM grupos WHERE codigo = ? AND codigo_expira > ?", (codigo, now)).fetchone():
                break
        return codigo

    def _pausa_publica(self, grupo, dados: dict) -> dict | None:
        pausa = dados.get("pausada")
        if grupo["state"] != "ativo" or not isinstance(pausa, dict):
            return None
        motivo, quem = str(pausa.get("motivo") or ""), str(pausa.get("quem") or "")
        codigo = grupo["codigo"] if int(grupo["codigo_expira"] or 0) > self.now() else ""
        return {"motivo": motivo, "desde": int(pausa.get("desde") or 0), "codigo": codigo,
                "mensagem": _texto_pausa(motivo, quem, codigo)}

    def retomar(self, user, grupo_id: str) -> dict:
        """"Retomar de onde parou": qualquer jogador sentado tira a pausa; a rodada recomeça do mesmo ponto."""
        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "ativo" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", "Esta campanha não está em jogo.")
        self._retomar(grupo_id, user)
        return self.ver(user, grupo_id)

    def _retomar(self, grupo_id: str, user) -> bool:
        now = self.now()
        with self.store._lock, self.db:
            grupo = self.db.execute("SELECT * FROM grupos WHERE id = ?", (grupo_id,)).fetchone()
            dados = json.loads(grupo["dados_json"] or "{}")
            if grupo["state"] != "ativo" or not dados.pop("pausada", None):
                return False
            dados.pop("seguirSem", None)  # quem voltou com a retomada joga de novo
            self.db.execute("UPDATE grupos SET dados_json = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(dados, ensure_ascii=False), now, grupo_id))
            self._mensagem(grupo_id, grupo["round"], "sistema", None,
                           f"{user.username} retomou a campanha de onde ela parou.", now)
        return True

    def sem_turnos(self, user, grupo_id: str, escolha: str) -> dict:
        """Um parceiro ficou sem turnos hoje: quem está na mesa escolhe pausar (todos voltam juntos depois) ou seguir sem
        ele até o fim. A mesa nunca fica travada esperando quem não pode jogar (Fase 1d, bug 5)."""
        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "ativo" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", "Esta campanha não está em jogo.")
        sem = [uid for uid in self._jogando(grupo_id) if uid != user.id and self._aviso_limite_ia(uid) is not None]
        if not sem:
            raise GrupoErro(409, "sem_turnos", "Todos na mesa ainda têm turnos hoje.")
        now = self.now()
        if escolha == "pausar":
            with self.store._lock, self.db:
                self._pausar_campanha_sem_lock(grupo_id, int(grupo["round"]), "sem_turnos", now, quem=user.username)
            self._devolver_prontos(grupo_id, int(grupo["round"]))
            return self.ver(user, grupo_id)
        if escolha != "seguir":
            raise GrupoErro(400, "escolha", "Escolha pausar ou seguir.")
        dados = self._dados(grupo)
        dados["seguirSem"] = sorted(set(dados.get("seguirSem") or []) | set(sem))
        nomes = ", ".join(u.username for u in (self._usuario(uid) for uid in sem) if u)
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET dados_json = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(dados, ensure_ascii=False), now, grupo_id))
            self._mensagem(grupo_id, grupo["round"], "sistema", None,
                           f"{user.username} decidiu seguir sem {nomes}. Quem ficou sem turnos volta quando eles renovarem.", now)
        return self.ver(user, grupo_id)

    def _topo(self, user, grupo, membro) -> dict:
        """O topo da tela (Fase 1d, bug 15): Runas do herói, Diamantes da conta, nível, PV e os turnos de hoje, para a
        mesa atualizar o cabeçalho a cada resposta sem precisar recarregar o lobby."""
        cid = str(membro["character_id"] or "") if membro else ""
        ficha = self.store.get_character(user.id, cid) if cid else None
        heroi = (((json.loads(grupo["world_json"] or "{}").get("grupo") or {}).get("herois") or {}).get(user.id)
                 if grupo["state"] in {"ativo", "encerrado"} else None) or {}
        return {"personagemId": cid or None, "nivel": int((ficha.sheet or {}).get("nivel") or 1) if ficha else None,
                "runas": self.store.wallet_balance("personagem", cid, "runas") if ficha else None,
                "diamantes": self.store.wallet_balance("conta", user.id, "diamantes"),
                "vida": heroi.get("vida"), "vidaMax": heroi.get("vidaMax"), "cota": self._cota(user.id)}

    def _bloqueia(self, a: str, b: str) -> bool:
        return bool(self.amigos is not None and self.amigos.bloqueado(a, b))

    def _anfitriao_em_lobby(self, user, grupo_id: str, acao: str):
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", f"Só o anfitrião pode {acao}.")
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", "A sala já não está esperando jogadores.")
        return grupo

    def _alvo_na_mesa(self, grupo_id: str, nome: str, estados: set[str]):
        alvo = self.store.user_by_username(" ".join(str(nome or "").split()))
        membro = next((m for m in self._membros(grupo_id) if alvo and m["user_id"] == alvo.id and m["state"] in estados), None)
        if membro is None:
            raise GrupoErro(404, "nao_na_mesa", "Esse jogador não está na sala.")
        return alvo, membro

    def _chat_sistema(self, grupo_id: str, texto: str) -> None:
        with self.store._lock, self.db:
            self.db.execute("INSERT INTO grupo_chat (grupo_id, user_id, texto, created_at) VALUES (?, NULL, ?, ?)",
                            (grupo_id, texto, self.now()))
        self._podar_chat(grupo_id)

    def _podar_chat(self, grupo_id: str) -> None:
        with self.store._lock, self.db:
            self.db.execute("""DELETE FROM grupo_chat WHERE grupo_id = ? AND id NOT IN (
                                   SELECT id FROM grupo_chat WHERE grupo_id = ? ORDER BY id DESC LIMIT ?)""",
                            (grupo_id, grupo_id, CHAT_GUARDAR))

    def _dados(self, grupo) -> dict:
        return json.loads(grupo["dados_json"] or "{}")

    def _des_remover(self, grupo, user_id: str) -> None:
        dados = self._dados(grupo)
        if user_id in (dados.get("removidos") or []):
            dados["removidos"] = [u for u in dados["removidos"] if u != user_id]
            with self.store._lock, self.db:
                self.db.execute("UPDATE grupos SET dados_json = ? WHERE id = ?", (json.dumps(dados), grupo["id"]))

    def remover(self, user, grupo_id: str, nome: str) -> dict:
        grupo = self._anfitriao_em_lobby(user, grupo_id, "remover alguém da sala")
        alvo, _membro = self._alvo_na_mesa(grupo_id, nome, {"convidado", "aceito"})
        if alvo.id == user.id:
            raise GrupoErro(400, "anfitriao", "Para sair, feche a sala ou passe o papel de anfitrião antes.")
        dados = self._dados(grupo)
        dados["removidos"] = sorted(set(dados.get("removidos") or []) | {alvo.id})  # registro; pelo código ele pode voltar
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_membros SET state = 'saiu' WHERE grupo_id = ? AND user_id = ?", (grupo_id, alvo.id))
            self.db.execute("UPDATE grupos SET dados_json = ?, updated_at = ? WHERE id = ?", (json.dumps(dados), self.now(), grupo_id))
        self._chat_sistema(grupo_id, f"{alvo.username} foi removido da sala.")
        return self.ver(user, grupo_id)

    def passar_anfitriao(self, user, grupo_id: str, nome: str) -> dict:
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só o anfitrião pode passar o papel.")
        if grupo["state"] not in {"lobby", "ativo"}:
            raise GrupoErro(409, "estado", "Esta mesa já terminou.")
        alvo, _membro = self._alvo_na_mesa(grupo_id, nome, {"aceito"})
        if alvo.id == user.id:
            return self.ver(user, grupo_id)
        now = self.now()
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET host_user_id = ?, codigo = '', codigo_expira = 0, updated_at = ? WHERE id = ?",
                            (alvo.id, now, grupo_id))
        self._chat_sistema(grupo_id, f"{alvo.username} agora é o anfitrião.")
        return self.ver(user, grupo_id)

    def trocar_heroi(self, user, grupo_id: str, character_id: str) -> dict:
        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "lobby" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", "Só dá para trocar o herói na sala, antes de começar.")
        self._personagem(user.id, character_id, grupo["script_id"])
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_membros SET character_id = ? WHERE grupo_id = ? AND user_id = ?",
                            (str(character_id), grupo_id, user.id))
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (self.now(), grupo_id))
        return self.ver(user, grupo_id)

    def gerar_codigo(self, user, grupo_id: str) -> dict:
        """Código de 6 letras (24 h) para mandar no WhatsApp. Gera de novo só se o atual venceu ou se pedirem novo."""
        grupo = self._anfitriao_em_lobby(user, grupo_id, "gerar o código da sala")
        now = self.now()
        if grupo["codigo"] and int(grupo["codigo_expira"] or 0) > now:
            return self.ver(user, grupo_id)
        for _ in range(20):
            codigo = "".join(secrets.choice(CODIGO_LETRAS) for _ in range(CODIGO_TAMANHO))
            if not self._rows("SELECT 1 FROM grupos WHERE codigo = ? AND codigo_expira > ?", (codigo, now)):
                break
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET codigo = ?, codigo_expira = ?, updated_at = ? WHERE id = ?",
                            (codigo, now + CODIGO_SEGUNDOS, now, grupo_id))
        return self.ver(user, grupo_id)

    def _erro_codigo(self, user_id: str) -> None:
        now = self.now()
        lista = [t for t in self._erros_codigo.get(user_id, []) if now - t < CODIGO_JANELA] + [now]
        self._erros_codigo[user_id] = lista

    def entrar_codigo(self, user, codigo: str) -> dict:
        """Entra na sala pelo código (precisa estar logado). Depois escolhe o herói com /aceitar."""
        now = self.now()
        erros = [t for t in self._erros_codigo.get(user.id, []) if now - t < CODIGO_JANELA]
        if len(erros) >= CODIGO_TENTATIVAS:
            raise GrupoErro(429, "codigo_tentativas", "Muitas tentativas de código. Espere alguns minutos.")
        codigo = "".join(ch for ch in str(codigo or "").upper() if ch.isalnum())
        self._fechar_paradas()
        rows = self._rows("SELECT * FROM grupos WHERE codigo = ? AND codigo_expira > ? AND state IN ('lobby', 'ativo')",
                          (codigo, now)) if len(codigo) == CODIGO_TAMANHO else []
        grupo = rows[0] if rows else None
        membro = next((m for m in self._membros(grupo["id"]) if m["user_id"] == user.id), None) if grupo else None
        if grupo is not None and grupo["state"] == "ativo":
            # Campanha pausada: quem já está na mesa volta pelo mesmo código e ela recomeça de onde parou (Fase 1d,
            # bug 7). Quem não estava sentado não entra numa campanha começada.
            if membro is None or membro["state"] != "aceito":
                self._erro_codigo(user.id)
                raise GrupoErro(404, "codigo", CODIGO_NEUTRO)
            self._retomar(grupo["id"], user)
            return self.ver(user, grupo["id"])
        if grupo is None or self._bloqueia(user.id, grupo["host_user_id"]):
            self._erro_codigo(user.id)
            raise GrupoErro(404, "codigo", CODIGO_NEUTRO)
        # Fase 1d (bug 14): quem foi removido volta pelo código enquanto a sala estiver aberta.
        self._des_remover(grupo, user.id)
        if membro is not None and membro["state"] in {"convidado", "aceito"}:
            if membro["state"] == "convidado":  # o convite vira entrada pelo código: não vence e não fica "pendente"
                with self.store._lock, self.db:
                    self.db.execute("UPDATE grupo_membros SET invited_at = ?, visto_at = ? WHERE grupo_id = ? AND user_id = ?",
                                    (now, now, grupo["id"], user.id))
            return self.ver(user, grupo["id"])
        ativos = [m for m in self._membros(grupo["id"]) if m["state"] in {"convidado", "aceito"}]
        if len(ativos) >= MAX_JOGADORES:
            raise GrupoErro(409, "lotada", "Essa sala já está cheia.")
        self._sentar(grupo["id"], user.id, visto=True)  # entrou sozinho: já está escolhendo o herói
        # "Entrou pelo código" aparece uma vez por pessoa nesta sala: entrar de novo (duas abas, link
        # aberto duas vezes, voltar depois de sair) não repete o recado no chat.
        with self.store._lock, self.db:
            atual = self.db.execute("SELECT dados_json FROM grupos WHERE id = ?", (grupo["id"],)).fetchone()
            dados = json.loads(atual["dados_json"] or "{}")
            ja_avisado = user.id in (dados.get("entrouCodigo") or [])
            if not ja_avisado:
                dados["entrouCodigo"] = [*(dados.get("entrouCodigo") or []), user.id][-MAX_JOGADORES * 4:]
                self.db.execute("UPDATE grupos SET dados_json = ? WHERE id = ?", (json.dumps(dados, ensure_ascii=False), grupo["id"]))
        if not ja_avisado:
            u = self._usuario(user.id)
            self._chat_sistema(grupo["id"], f"{u.username if u else 'Alguém'} entrou pelo código.")
        return self.ver(user, grupo["id"])

    async def chat(self, user, grupo_id: str, texto: str) -> dict:
        grupo = self._grupo(grupo_id)
        self._membro(grupo_id, user.id)
        if grupo["state"] not in {"lobby", "ativo"}:
            raise GrupoErro(409, "estado", "Esta sala já fechou.")
        texto = " ".join(str(texto or "").split())
        if not texto:
            raise GrupoErro(400, "chat_vazio", "Escreva alguma coisa.")
        if len(texto) > CHAT_MAX:
            raise GrupoErro(400, "chat_longo", f"A mensagem pode ter até {CHAT_MAX} caracteres.")
        now = self.now()
        recentes = self._rows("SELECT COUNT(*) FROM grupo_chat WHERE grupo_id = ? AND user_id = ? AND created_at > ?",
                              (grupo_id, user.id, now - 60))[0][0]
        if recentes >= CHAT_POR_MINUTO:
            raise GrupoErro(429, "chat_rapido", f"Calma: até {CHAT_POR_MINUTO} mensagens por minuto.")
        if await self.narrator.moderator.check(texto, "input"):  # a mesma moderação das ações
            raise GrupoErro(400, "moderacao", "Essa mensagem não pode ser enviada no chat.")
        with self.store._lock, self.db:
            self.db.execute("INSERT INTO grupo_chat (grupo_id, user_id, texto, created_at) VALUES (?,?,?,?)",
                            (grupo_id, user.id, texto, now))
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ? AND state IN ('lobby', 'ativo')", (now, grupo_id))
        self._podar_chat(grupo_id)
        return self.ver(user, grupo_id)

    # ------------------------------------------------------------------ consultas para amigos, avisos e ADM
    def ids_em_campanha(self, ids) -> set[str]:
        ids = list(ids)
        if not ids:
            return set()
        return {r[0] for r in self._rows(
            f"""SELECT m.user_id FROM grupo_membros m JOIN grupos g ON g.id = m.grupo_id
                WHERE g.state = 'ativo' AND m.state = 'aceito' AND m.user_id IN ({','.join('?' * len(ids))})""", ids)}

    def companheiros(self, user_id: str, desde: int) -> list[tuple[str, str]]:
        """Quem jogou uma campanha em grupo comigo (começada), mais recente primeiro."""
        rows = self._rows(
            """SELECT o.user_id, u.username FROM grupo_membros eu
               JOIN grupos g ON g.id = eu.grupo_id
               JOIN grupo_membros o ON o.grupo_id = g.id AND o.user_id != eu.user_id
               JOIN users u ON u.id = o.user_id
               WHERE eu.user_id = ? AND eu.state IN ('aceito', 'saiu') AND o.state IN ('aceito', 'saiu')
                 AND o.character_id IS NOT NULL AND eu.character_id IS NOT NULL
                 AND g.state IN ('ativo', 'encerrado') AND g.updated_at >= ?
               ORDER BY g.updated_at DESC""", (user_id, desde))
        vistos, saida = set(), []
        for r in rows:
            if r["user_id"] not in vistos:
                vistos.add(r["user_id"])
                saida.append((r["user_id"], r["username"]))
        return saida

    def convites_pendentes(self, user_id: str) -> int:
        self._fechar_paradas()
        return int(self._rows(
            """SELECT COUNT(*) FROM grupo_membros m JOIN grupos g ON g.id = m.grupo_id
               WHERE m.user_id = ? AND m.state = 'convidado' AND g.state = 'lobby' AND m.invited_at >= ?""",
            (user_id, self.now() - CONVITE_SEGUNDOS))[0][0])

    def em_andamento(self, user_id: str) -> dict | None:
        """A campanha em grupo rodando desta conta (para o "Voltar" de quem caiu da internet)."""
        rows = self._rows(
            """SELECT g.* FROM grupos g JOIN grupo_membros m ON m.grupo_id = g.id
               WHERE m.user_id = ? AND m.state = 'aceito' AND g.state = 'ativo' ORDER BY g.updated_at DESC LIMIT 1""", (user_id,))
        if not rows:
            return None
        campanha = historia_por_id(rows[0]["script_id"])
        return {"id": rows[0]["id"], "titulo": campanha.title if campanha else rows[0]["script_id"]}

    def contadores_admin(self) -> dict:
        self._fechar_paradas()
        contagem = {r["state"]: r["n"] for r in self._rows(
            "SELECT state, COUNT(*) AS n FROM grupos WHERE state IN ('lobby', 'ativo') GROUP BY state")}
        # Fase 1d (bug 7): campanha pausada continua 'ativo' no banco, mas não está rodando: o painel a conta à parte.
        pausadas = sum(1 for r in self._rows("SELECT dados_json FROM grupos WHERE state = 'ativo'")
                       if json.loads(r["dados_json"] or "{}").get("pausada"))
        return {"salasAbertas": int(contagem.get("lobby", 0)), "campanhasGrupo": int(contagem.get("ativo", 0)) - pausadas,
                "campanhasPausadas": pausadas}


def _texto_pausa(motivo: str, quem: str, codigo: str) -> str:
    """A mensagem inteira da pausa (Fase 1d, bug 7): diz por que parou, que nada se perdeu e como voltar."""
    if motivo == "sem_turnos":
        inicio = f"{quem} pausou a campanha porque um parceiro ficou sem turnos hoje." if quem else \
            "A campanha foi pausada porque um parceiro ficou sem turnos hoje."
    else:
        inicio = "A campanha foi pausada depois de 30 minutos sem nenhuma ação na mesa."
    volta = f" ou entre com o código {codigo}" if codigo else ""
    return (f"{inicio} O progresso está salvo e ninguém perdeu nada. Para voltar, toque em Retomar de onde parou na lista "
            f"de mesas{volta}.")
