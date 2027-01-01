"""Mesa em grupo (app/grupo.py), parte do GrupoService: criar a mesa, convidar, aceitar, sair e jogar sozinho."""

from __future__ import annotations

import json
import uuid

from app.grupo_comum import (
    CAMPO_ANFITRIAO_PASSOU,
    CAMPO_ANFITRIAO_TROCA,
    CAMPO_PAUSA,
    CONVITE_NEUTRO,
    CONVITE_SEGUNDOS,
    MAX_MESAS_ABERTAS,
    PAUSA_CONVITE_SEGUNDOS,
    RECONVITE_SEGUNDOS,
    LINK_SEGUNDOS,
    GrupoErro,
)
from app.link_sala import novo_token
from app.grupo_historias import historia_por_id
from app.mesa_missoes import e_missao


class ConvitesDaMesa:
    """Parte do GrupoService (mixin): criar a mesa, convidar, aceitar, sair e jogar sozinho."""

    # ------------------------------------------------------------------ criar e convidar
    def criar(self, user, historia_id: str, character_id: str, convidados: list[str], *, solo: bool = False) -> dict:
        campanha = historia_por_id(historia_id)
        if campanha is None:
            raise GrupoErro(404, "historia", "Aventura desconhecida, ou ela não abre mesa.")
        self._personagem(user.id, character_id, historia_id, abrindo=True)
        self._barrar_comeco_no_teto(user.id)
        lugares = self._lugares(campanha)
        nomes = []
        for nome in convidados or []:
            nome = " ".join(str(nome or "").split())
            if nome and nome.casefold() not in {n.casefold() for n in nomes} and nome.casefold() != user.username.casefold():
                nomes.append(nome)
        # Sem convidado vale: a sala abre e o anfitrião chama amigos com 1 clique ou manda o link.
        if len(nomes) > lugares - 1:
            raise GrupoErro(400, "lotada", f"Esta mesa tem até {lugares} jogadores.")
        self._fechar_paradas()
        alvos = []
        for nome in nomes:
            alvo = self.store.user_by_username(nome)
            if alvo is None or self._bloqueia(user.id, alvo.id):
                raise GrupoErro(400, "convite", CONVITE_NEUTRO.format(nome=nome))
            self._checar_pausa(user.id, alvo)
            alvos.append(alvo)
        now = self.now()
        gid = str(uuid.uuid4())
        with self.store._lock, self.db:
            self._exigir_mesa_unica(user.id, solo=solo)
            # O link da sala já nasce com ela (24 h): o anfitrião entra no saguão com ele à mão, sem clique extra.
            # Cartão 147 (parte 2): o token do anfitrião é o primeiro dos links pessoais (app/grupo_links.py).
            token, expira = novo_token(), now + LINK_SEGUNDOS
            self.db.execute("INSERT INTO grupos (id, host_user_id, script_id, state, created_at, updated_at, codigo, codigo_expira, dados_json) "
                            "VALUES (?,?,?,?,?,?,?,?,?)", (gid, user.id, campanha.id, "lobby", now, now, token, expira,
                                                         json.dumps({"links": {user.id: {"t": token, "e": expira}}})))
            # Cartão 147 (decisão 1 do Erick, 24/12): quem abre a sala nasce convidado dela, com o herói escolhido
            # guardado no convite, e entra pelo mesmo aceitar() dos outros. O convite já nasce visto: ele está no saguão.
            self.db.execute("INSERT INTO grupo_membros (grupo_id, user_id, seat, character_id, state, invited_at, visto_at) "
                            "VALUES (?,?,?,?,?,?,?)", (gid, user.id, 0, str(character_id), "convidado", now, now))
            for i, alvo in enumerate(alvos, start=1):
                self.db.execute("INSERT INTO grupo_membros (grupo_id, user_id, seat, state, invited_at) VALUES (?,?,?,?,?)",
                                (gid, alvo.id, i, "convidado", now))
        return self.ver(user, gid)

    def _exigir_mesa_unica(self, user_id: str, grupo_id: str = "", *, solo: bool = False) -> None:
        """O jogador só participa de uma mesa ativa por vez (regra do Erick, 20/12): membro "aceito" em mesa "lobby" ou
        "ativo", e a pausada segue "ativo". Convite pendente não conta, nem a própria mesa em que ele está entrando
        (`grupo_id`). Todo caminho que senta alguém passa por aqui, na mesma transação que grava o "aceito".
        A sala que a pessoa abriu conta desde a criação, como antes, mesmo com o próprio convite ainda aberto (cartão 147).
        Cartão 431: a missão solo pausada (largada, ela pausa sozinha) fica salva e não segura a mesa em grupo. Ela ainda
        conta quando o que se abre é outra solo (`solo`), para não acumular, e a retomada dela passa por aqui também."""
        ativas = [g for g in self._rows(
            """SELECT g.* FROM grupos g JOIN grupo_membros m ON m.grupo_id = g.id
               WHERE m.user_id = ? AND g.state IN ('lobby', 'ativo') AND g.id != ?
                 AND (m.state = 'aceito' OR (m.state = 'convidado' AND g.state = 'lobby' AND g.host_user_id = m.user_id))
               ORDER BY g.updated_at DESC""", (user_id, grupo_id)) if solo or not self._solo_pausada(g)]
        if len(ativas) < MAX_MESAS_ABERTAS:
            return
        atual = ativas[0]
        campanha = historia_por_id(atual["script_id"])
        situacao = ("esperando jogadores" if atual["state"] == "lobby"
                    else "pausada" if self._dados(atual).get(CAMPO_PAUSA) else "em jogo")
        raise GrupoErro(409, "mesas_abertas",
                        f"Você já está numa mesa ativa: “{campanha.title if campanha else atual['script_id']}” ({situacao}). "
                        "Saia da mesa atual para entrar em outra. Ela fica em Aventuras, Em andamento.")

    def _solo_pausada(self, grupo) -> bool:
        dados = self._dados(grupo)
        return grupo["state"] == "ativo" and bool(dados.get("solo")) and bool(dados.get(CAMPO_PAUSA))

    def convidar(self, user, grupo_id: str, nome: str) -> dict:
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só quem abriu a mesa convida.")
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", f"A {self._que(grupo)} já começou.")
        nome = " ".join(str(nome or "").split())
        alvo = self.store.user_by_username(nome)
        if alvo is None or self._bloqueia(user.id, alvo.id):
            raise GrupoErro(400, "convite", CONVITE_NEUTRO.format(nome=nome))
        membro = next((m for m in self._membros(grupo_id) if m["user_id"] == alvo.id), None)
        if membro is not None and membro["state"] == "convidado" and not membro["visto_at"]:
            return self._reconvidar(user, grupo_id, alvo, membro)
        self._checar_pausa(user.id, alvo)
        self._sentar(grupo_id, alvo.id)
        self._des_remover(grupo, alvo.id)  # convite do anfitrião desfaz uma remoção anterior
        return self.ver(user, grupo_id)

    # Pausa de convite: de_user_id é o anfitrião que levou o "Recusar", ou TODOS para o "Agora não" (ninguém convida).
    TODOS = "*"

    def _pausa(self, de_id: str, para_id: str) -> tuple[int, str]:
        """(segundos que faltam, motivo) da pausa que vale para este anfitrião chamar esta pessoa; (0, "") sem pausa."""
        rows = self._rows("SELECT ate, motivo FROM grupo_pausas WHERE para_user_id = ? AND de_user_id IN (?, ?) AND ate > ? "
                          "ORDER BY de_user_id = ? DESC, ate DESC LIMIT 1", (para_id, de_id, self.TODOS, self.now(), self.TODOS))
        return (int(rows[0]["ate"]) - self.now(), rows[0]["motivo"]) if rows else (0, "")

    def _pausa_restante(self, de_id: str, para_id: str) -> int:
        return self._pausa(de_id, para_id)[0]

    def _checar_pausa(self, de_id: str, alvo) -> None:
        resta, motivo = self._pausa(de_id, alvo.id)
        if resta:
            minutos = max(1, -(-resta // 60))
            if motivo == "agora_nao":
                raise GrupoErro(429, "pausa", f"Esse jogador não quer jogar agora. Dá para chamar de novo em {minutos} min.")
            raise GrupoErro(429, "pausa", f"Esse jogador recusou e pode ser convidado daqui a {minutos} min.")

    def _pausar_sem_lock(self, de_id: str, para_id: str, motivo: str) -> None:
        self.db.execute("INSERT INTO grupo_pausas (de_user_id, para_user_id, ate, motivo) VALUES (?,?,?,?) "
                        "ON CONFLICT(de_user_id, para_user_id) DO UPDATE SET ate = excluded.ate, motivo = excluded.motivo",
                        (de_id, para_id, self.now() + PAUSA_CONVITE_SEGUNDOS, motivo))
        self.db.execute("DELETE FROM grupo_pausas WHERE ate < ?", (self.now() - 3600,))

    def _reconvidar(self, user, grupo_id: str, alvo, membro) -> dict:
        """"Convidar de novo": o convite ainda não visto volta a aparecer na tela do amigo (no máximo 1 vez por minuto)."""
        self._checar_pausa(user.id, alvo)
        espera = RECONVITE_SEGUNDOS - (self.now() - int(membro["invited_at"]))
        if espera > 0:
            raise GrupoErro(429, "reconvite", f"Convite enviado agora há pouco. Dá para chamar de novo em {espera} s.")
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_membros SET invited_at = ? WHERE grupo_id = ? AND user_id = ?",
                            (self.now(), grupo_id, alvo.id))
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ? AND state = 'lobby'", (self.now(), grupo_id))
        return self.ver(user, grupo_id)

    def _reconvidar_em(self, grupo, m) -> int:
        """Segundos até o anfitrião poder chamar de novo (pausa do "Agora não" ou 1 min desde o último convite)."""
        return max(self._pausa_restante(grupo["host_user_id"], m["user_id"]),
                   RECONVITE_SEGUNDOS - (self.now() - int(m["invited_at"])), 0)

    def pausas_do_anfitriao(self, user_id: str) -> list[dict]:
        """Quem este anfitrião não pode chamar agora ("Recusar" dele ou "Agora não" geral), para o botão esperar."""
        saida: dict[str, dict] = {}
        for r in self._rows("""SELECT p.para_user_id, p.ate, p.motivo, u.username FROM grupo_pausas p JOIN users u ON u.id = p.para_user_id
                               WHERE p.de_user_id IN (?, ?) AND p.ate > ? ORDER BY p.ate""", (user_id, self.TODOS, self.now())):
            saida[r["para_user_id"]] = {"usuario": r["username"], "segundos": int(r["ate"]) - self.now(), "motivo": r["motivo"]}
        return list(saida.values())

    def adiar(self, user, grupo_id: str) -> dict:
        """"Agora não (5 min)": conta como recusa e ninguém consegue convidar a pessoa por 5 min."""
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] == user.id:  # cartão 147: o próprio convite não pausa ninguém; recusá-lo é fechar a sala
            raise GrupoErro(409, "anfitriao", "O convite da sua sala não tem “Agora não”: para desistir, feche a sala.")
        membro = self._membro_ou_fechou(grupo, user.id)
        if grupo["state"] != "lobby" or membro["state"] != "convidado":
            raise GrupoErro(409, "estado", "Esse convite não está mais aberto.")
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_membros SET state = 'recusado' WHERE grupo_id = ? AND user_id = ?", (grupo_id, user.id))
            self._pausar_sem_lock(self.TODOS, user.id, "agora_nao")
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (self.now(), grupo_id))
        self._chat_sistema(grupo_id, f"{self._nome_na_mesa(grupo_id, user.id, generico='um convidado')} não quer jogar agora.")
        return {"ok": True, "minutos": PAUSA_CONVITE_SEGUNDOS // 60}

    def convites_novos(self, user) -> dict:
        """Convites de amigos ainda não vistos, para o aviso na tela (fora os adiados por "Agora não")."""
        self._fechar_paradas()
        now = self.now()
        rows = self._rows(
            """SELECT g.*, m.invited_at AS convidado_em FROM grupo_membros m JOIN grupos g ON g.id = m.grupo_id
               WHERE m.user_id = ? AND m.state = 'convidado' AND m.visto_at = 0 AND g.host_user_id != m.user_id
                 AND g.state = 'lobby' AND m.invited_at >= ? ORDER BY m.invited_at DESC LIMIT 5""",
            (user.id, now - CONVITE_SEGUNDOS))
        fichas = [f for f in self.store.list_characters(user.id) if not self.store.character_dormant(user.id, f.id, now)]
        saida = []
        for g in rows:
            if self.amigos is None or self.amigos.relacao(user.id, g["host_user_id"]) != "amigo":
                continue  # convite por nome de quem não é amigo fica só em Aventuras, "Em andamento"
            campanha = historia_por_id(g["script_id"])
            if campanha is None:
                continue
            host = self._usuario(g["host_user_id"])
            # Auditoria de UX (A10): o aviso diz o herói de quem chama, nunca o login da conta.
            anfitriao_nome = self._nome_na_mesa(g["id"], g["host_user_id"])
            ativos = [m for m in self._membros(g["id"]) if m["state"] in {"convidado", "aceito"}]
            herois = []
            for f in fichas:
                try:
                    self._personagem(user.id, f.id, g["script_id"])
                except GrupoErro:
                    continue
                herois.append({"id": f.id, "nome": f.name, "nivel": int((f.sheet or {}).get("nivel") or 1)})
            saida.append({"id": g["id"], "convite": int(g["convidado_em"]), "anfitriao": host.username if host else "", "anfitriaoNome": anfitriao_nome,
                          "titulo": campanha.title, "rank": campanha.rank_minimo or "", "tipo": "missao" if e_missao(campanha) else "campanha",
                          "naMesa": len(ativos), "maxJogadores": self._lugares(campanha), "herois": herois})
        return {"convites": saida}

    def _sentar(self, grupo_id: str, alvo_id: str, visto: bool = False) -> None:
        """Põe a conta como convidada no primeiro assento livre (convite de amigo ou link da sala)."""
        membros = self._membros(grupo_id)
        ativos = [m for m in membros if m["state"] in {"convidado", "aceito"}]
        if any(m["user_id"] == alvo_id for m in ativos):
            raise GrupoErro(409, "ja_na_mesa", "Esse jogador já está na mesa.")
        lugares = self._lugares(historia_por_id(self._grupo(grupo_id)["script_id"]))
        if len(ativos) >= lugares:
            raise GrupoErro(400, "lotada", f"Esta mesa tem até {lugares} jogadores.")
        livres = sorted(set(range(lugares)) - {m["seat"] for m in ativos})
        now = self.now()
        with self.store._lock, self.db:
            self.db.execute("DELETE FROM grupo_membros WHERE grupo_id = ? AND user_id = ?", (grupo_id, alvo_id))
            self._lembrar_saidos_sem_lock(grupo_id, livres[0])  # cartão 147: quem saiu não volta pelo link
            self.db.execute("DELETE FROM grupo_membros WHERE grupo_id = ? AND seat = ? AND state IN ('recusado', 'saiu')",
                            (grupo_id, livres[0]))
            self.db.execute("INSERT INTO grupo_membros (grupo_id, user_id, seat, state, invited_at, visto_at) VALUES (?,?,?,?,?,?)",
                            (grupo_id, alvo_id, livres[0], "convidado", now, now if visto else 0))
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ? AND state = 'lobby'", (now, grupo_id))

    def aceitar(self, user, grupo_id: str, character_id: str, *, solo: bool = False) -> dict:
        self._fechar_paradas()  # sala vencida não segura a pessoa
        self._expirar(grupo_id)
        grupo = self._grupo(grupo_id)
        membro = self._membro_ou_fechou(grupo, user.id)
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", f"A {self._que(grupo)} já começou.")
        if membro["state"] != "convidado":
            raise GrupoErro(409, "estado", "Você já está nesta mesa.")
        # O anfitrião aceitando o próprio convite passa pela régua de quem abre a mesa, a mesma do criar().
        self._personagem(user.id, character_id, grupo["script_id"], abrindo=grupo["host_user_id"] == user.id)
        with self.store._lock, self.db:
            self._exigir_mesa_unica(user.id, grupo_id, solo=solo)
            self.db.execute("UPDATE grupo_membros SET state = 'aceito', character_id = ? WHERE grupo_id = ? AND user_id = ?",
                            (str(character_id), grupo_id, user.id))
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (self.now(), grupo_id))
        return self.ver(user, grupo_id)

    def sair(self, user, grupo_id: str) -> dict:
        grupo = self._grupo(grupo_id)
        membro = self._membro_ou_fechou(grupo, user.id)
        now = self.now()
        encerrou = recusou = False
        with self.store._lock, self.db:
            if grupo["host_user_id"] == user.id and grupo["state"] == "lobby":
                self._cancelar_sala_sem_lock(grupo_id, "anfitriao", now)  # a sala fecha pra todos (Erick, 21/12)
            else:
                novo = "recusado" if membro["state"] == "convidado" else "saiu"
                recusou = novo == "recusado" and grupo["state"] == "lobby"
                if recusou:  # o anfitrião espera 5 min para chamar de novo
                    self._pausar_sem_lock(grupo["host_user_id"], user.id, "recusou")
                self.db.execute("UPDATE grupo_membros SET state = ? WHERE grupo_id = ? AND user_id = ?", (novo, grupo_id, user.id))
                if grupo["state"] == "ativo":
                    self._mensagem(grupo_id, grupo["round"], "sistema", None, f"{self._nome_na_mesa(grupo_id, user.id)} deixou a mesa.", now)
                    if self.liga is not None and membro["state"] == "aceito":
                        self.liga.abandono_sem_lock(self._dados(grupo), grupo_id=grupo_id, script_id=grupo["script_id"],
                                                    user_id=user.id, now=now)
                    restantes = self.db.execute(
                        "SELECT user_id FROM grupo_membros WHERE grupo_id = ? AND state = 'aceito' ORDER BY seat", (grupo_id,)
                    ).fetchall()
                    if not restantes:
                        # O último saiu: a campanha termina e sai do contador do painel (não fica "zumbi").
                        self._encerrar_sem_lock(grupo_id, grupo["round"], "abandonada",
                                                f"Todos deixaram a mesa. A {self._que(grupo)} foi encerrada.", now)
                        encerrou = True
                    else:
                        if grupo["host_user_id"] == user.id:  # o anfitrião saiu: o próximo assento assume
                            # e fica sabendo no saguão, não só pela crônica de dentro (Bambu, cartão 11, 24/12).
                            dados = json.loads(self.db.execute("SELECT dados_json FROM grupos WHERE id = ?",
                                                               (grupo_id,)).fetchone()["dados_json"] or "{}")
                            dados[CAMPO_ANFITRIAO_PASSOU] = {"para": restantes[0]["user_id"], "de": self._nome_na_mesa(grupo_id, user.id)}
                            dados[CAMPO_ANFITRIAO_TROCA] = {**dados[CAMPO_ANFITRIAO_PASSOU], "rodada": int(grupo["round"])}
                            self.db.execute("UPDATE grupos SET host_user_id = ?, dados_json = ? WHERE id = ?",
                                            (restantes[0]["user_id"], json.dumps(dados, ensure_ascii=False), grupo_id))
                            novo_host = self._usuario(restantes[0]["user_id"])
                            if novo_host:
                                self._mensagem(grupo_id, grupo["round"], "sistema", None, f"{self._nome_na_mesa(grupo_id, novo_host.id)} agora é o anfitrião.", now)
                        self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (now, grupo_id))
        for acao in self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ? AND pronto = 1",
                               (grupo_id, grupo["round"], user.id)):
            self.store.refund_turn(user.id, acao["turno_dia"])
        with self.store._lock, self.db:  # a ação de quem saiu não entra mais na rodada
            self.db.execute("UPDATE grupo_acoes SET pronto = 0, turno_dia = '' WHERE grupo_id = ? AND round = ? AND user_id = ?",
                            (grupo_id, grupo["round"], user.id))
        if recusou:
            self._chat_sistema(grupo_id, f"{self._nome_na_mesa(grupo_id, user.id, generico='um convidado')} recusou. Dá para convidar de novo daqui a um tempo.")
        if encerrou:
            self._devolver_prontos(grupo_id, int(grupo["round"]))
        elif grupo["state"] == "ativo":
            self.fechar_votacao_se_completa(grupo_id)  # o voto que faltava era de quem saiu
        return {"ok": True}

    async def depois_de_sair(self, grupo_id: str) -> None:
        """Quem saiu era o único que faltava: a rodada segue com quem ficou (a mesa não trava)."""
        await self.seguir_rodada_pendente(grupo_id)

    async def seguir_rodada_pendente(self, grupo_id: str) -> None:
        """Todos os que estão de pé já marcaram pronto e a rodada não foi narrada (quem faltava saiu, a mesa foi
        retomada da pausa com a ação guardada, cartão 353): narra agora. Pausada ou narrando, espera."""
        grupo = self._grupo(grupo_id)
        if grupo["state"] != "ativo" or grupo_id in self._ocupado or self._dados(grupo).get(CAMPO_PAUSA):
            return
        rodada = int(grupo["round"])
        if self._todos_prontos(grupo_id, rodada):
            try:
                await self._rodada_completa(grupo_id)
            except GrupoErro:
                pass  # a ação continua pronta; o anfitrião pode mandar narrar de novo

    def sozinho(self, user, grupo_id: str, escolha: str) -> dict:
        """Sobrou 1 jogador na campanha: ele encerra ou continua sozinho (a mesa segue sem travar)."""
        grupo = self._grupo(grupo_id)
        membro = self._membro_ou_fechou(grupo, user.id)
        if grupo["state"] != "ativo" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", "Esta mesa não está em jogo.")
        if len(self._jogando(grupo_id)) != 1:
            raise GrupoErro(409, "nao_sozinho", "Ainda há outros jogadores na mesa.")
        now = self.now()
        if escolha == "encerrar":
            with self.store._lock, self.db:
                self._encerrar_sem_lock(grupo_id, grupo["round"], "encerrada", f"{self._nome_na_mesa(grupo_id, user.id)} encerrou a {self._que(grupo)}.", now)
            self._devolver_prontos(grupo_id, int(grupo["round"]))
            return self.ver(user, grupo_id)
        if escolha != "continuar":
            raise GrupoErro(400, "escolha", "Escolha encerrar ou continuar.")
        dados = self._dados(grupo)
        dados["sozinho"] = user.id
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET dados_json = ?, host_user_id = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(dados, ensure_ascii=False), user.id, now, grupo_id))
            self._mensagem(grupo_id, grupo["round"], "sistema", None, f"{self._nome_na_mesa(grupo_id, user.id)} segue sozinho na {self._que(grupo)}.", now)
        return self.ver(user, grupo_id)

    def encerrar_para_todos(self, user, grupo_id: str) -> dict:
        """A anfitriã encerra a campanha em jogo para todos (Bambu, cartões 140/11, 24/12): "sair" no meio passa a
        mesa ao próximo assento, e sem este caminho quem ficava seguia preso a ela. No saguão quem fecha é o "Fechar
        a sala" (`sair`). Na noite ranqueada, quem encerra leva o mesmo abandono de quem sai; os outros, nada."""
        grupo = self._grupo(grupo_id)
        membro = self._membro_ou_fechou(grupo, user.id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", f"Só o anfitrião encerra a {self._que(grupo)} para todos.")
        if grupo["state"] != "ativo":
            raise GrupoErro(409, "estado", "Esta mesa não está em jogo.")
        now = self.now()
        with self.store._lock, self.db:
            if self.liga is not None and membro["state"] == "aceito":
                self.liga.abandono_sem_lock(self._dados(grupo), grupo_id=grupo_id, script_id=grupo["script_id"],
                                            user_id=user.id, now=now)
            self._encerrar_sem_lock(grupo_id, grupo["round"], "encerrada",
                                    f"{self._nome_na_mesa(grupo_id, user.id)} encerrou a {self._que(grupo)} para todos.", now)
        self._devolver_prontos(grupo_id, int(grupo["round"]))
        return self.ver(user, grupo_id)

    def _encerrar_sem_lock(self, grupo_id: str, rodada: int, resultado: str, texto: str, now: int) -> None:
        """Encerra a campanha (status finalizada). Chame com store._lock e a transação abertos."""
        self.db.execute("UPDATE grupos SET state = 'encerrado', resultado = ?, updated_at = ? WHERE id = ? AND state = 'ativo'",
                        (resultado, now, grupo_id))
        self._mensagem(grupo_id, rodada, "sistema", None, texto, now)

    def _cancelar_sala_sem_lock(self, grupo_id: str, motivo: str, now: int) -> None:
        """Fecha a sala (mesa em lobby) pra todos: ninguém fica "Na mesa" (regra do Erick, 21/12). Caminho único do
        anfitrião que fecha (`motivo` "anfitriao") e da sala parada 30 min ("inatividade"). Quem estava sentado ou
        convidado fica gravado em `fechamentoMesa`, para ainda abrir a sala e ler o aviso do fim.
        Chame com store._lock e a transação abertos."""
        row = self.db.execute("SELECT dados_json FROM grupos WHERE id = ?", (grupo_id,)).fetchone()
        dados = json.loads((row["dados_json"] if row else "") or "{}")
        dados["fechamento"] = motivo
        dados["fechamentoMesa"] = [r["user_id"] for r in self.db.execute(
            "SELECT user_id FROM grupo_membros WHERE grupo_id = ? AND state IN ('convidado', 'aceito')", (grupo_id,)).fetchall()]
        self.db.execute("UPDATE grupos SET state = 'cancelado', dados_json = ?, updated_at = ? WHERE id = ?",
                        (json.dumps(dados, ensure_ascii=False), now, grupo_id))
        self.db.execute("UPDATE grupo_membros SET state = 'saiu' WHERE grupo_id = ? AND state IN ('convidado', 'aceito')",
                        (grupo_id,))

    def _devolver_prontos(self, grupo_id: str, rodada: int) -> None:
        """Campanha encerrada sem narrar a rodada: a cota de quem já tinha marcado pronto volta."""
        for acao in self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1", (grupo_id, rodada)):
            self.store.refund_turn(acao["user_id"], acao["turno_dia"])
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_acoes SET pronto = 0, turno_dia = '' WHERE grupo_id = ? AND round = ?", (grupo_id, rodada))
