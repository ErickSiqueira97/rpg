"""Mesa em grupo (app/grupo.py), parte do GrupoService: o link da sala de cada jogador pronto (cartão 147, parte 2).

Cada pessoa sentada e pronta (``aceito``) tem o próprio token, em ``dados_json.links = {user_id: {"t", "e"}}``
(o mesmo lugar de ``removidos`` e ``entrouCodigo``, sem migração de banco). O token do anfitrião também fica em
``grupos.codigo``/``codigo_expira``: é onde ele nasce no ``criar()`` e onde o bot do Discord sempre procurou.

- O token vale 24 h (``LINK_SEGUNDOS``). Vencido, o próximo saguão aberto por esse pronto já traz outro.
- "Gerar novo link" (só o anfitrião, na sala) apaga todos os tokens e deixa só um novo, o do anfitrião.
- O link morre com o dono: se o dono do token sai da mesa, ninguém mais entra por ele (``entrar_link``).
"""

from __future__ import annotations

import json

from app.grupo_comum import LINK_SEGUNDOS, GrupoErro
from app.link_sala import LINK_NEUTRO, novo_token

# Achar um token pessoal varre só as salas mexidas há menos de 24 h, as mais recentes primeiro: é o caminho de quem
# abre um link, não um laço quente.
LINKS_VARREDURA = 50
SENTADOS = ("convidado", "aceito")
SAIDOS_GUARDAR = 32  # quem saiu desta sala e não volta por link (a sala tem no máximo 8 lugares)


class LinksDaMesa:
    """Parte do GrupoService (mixin): o token de cada pronto, a busca da sala pelo token e o "Gerar novo link"."""

    def _garantir_link(self, grupo, user_id: str) -> tuple[str, int]:
        """O token desta pessoa na sala em lobby: o que ela já tem, se ainda vale, ou um novo de 24 h."""
        now = self.now()
        anfitriao = grupo["host_user_id"] == user_id
        with self.store._lock, self.db:
            atual = self.db.execute("SELECT state, codigo, codigo_expira, dados_json FROM grupos WHERE id = ?",
                                    (grupo["id"],)).fetchone()
            dados = json.loads(atual["dados_json"] or "{}")
            links = dados.get("links") or {}
            meu = links.get(user_id)
            if meu is None and anfitriao and atual["codigo"]:
                meu = {"t": atual["codigo"], "e": int(atual["codigo_expira"] or 0)}  # o token que nasceu com a sala
            if not meu or int(meu.get("e") or 0) <= now:
                if atual["state"] != "lobby":
                    return "", 0
                meu = {"t": novo_token(), "e": now + LINK_SEGUNDOS}
            if links.get(user_id) != meu:
                dados["links"] = {**links, user_id: meu}
                self.db.execute("UPDATE grupos SET dados_json = ? WHERE id = ?", (json.dumps(dados, ensure_ascii=False), grupo["id"]))
            if anfitriao and atual["codigo"] != meu["t"]:
                self.db.execute("UPDATE grupos SET codigo = ?, codigo_expira = ? WHERE id = ?", (meu["t"], meu["e"], grupo["id"]))
        return str(meu["t"]), int(meu["e"])

    def _sala_do_token(self, token: str):
        """(grupo, dono do token, expira) ou None. Primeiro o token do anfitrião (``grupos.codigo``), depois os pessoais."""
        rows = self._rows("SELECT * FROM grupos WHERE codigo = ? ORDER BY updated_at DESC LIMIT 1", (token,))
        if rows:
            grupo = rows[0]
            dono = self._dono_do_token(grupo, token) or grupo["host_user_id"]
            return grupo, dono, int(grupo["codigo_expira"] or 0)
        # O LIKE só pré-filtra (o "_" do token casa com qualquer letra): quem decide é a conferência exata abaixo.
        for grupo in self._rows("SELECT * FROM grupos WHERE updated_at >= ? AND dados_json LIKE ? ORDER BY updated_at DESC LIMIT ?",
                                (self.now() - LINK_SEGUNDOS, f'%"{token}"%', LINKS_VARREDURA)):
            dono = self._dono_do_token(grupo, token)
            if dono is not None:
                return grupo, dono, int(self._dados(grupo)["links"][dono].get("e") or 0)
        return None

    def _dono_do_token(self, grupo, token: str) -> str | None:
        links = self._dados(grupo).get("links") or {}
        return next((uid for uid, link in links.items() if isinstance(link, dict) and link.get("t") == token), None)

    def _barrar_link(self, user, grupo, dono: str) -> None:
        """Quem não entra por este link, sempre com a mesma mensagem neutra (não revela a sala)."""
        membros = self._membros(grupo["id"])
        sentados = {m["user_id"] for m in membros if m["state"] in SENTADOS} | {grupo["host_user_id"]}
        if user.id in (self._dados(grupo).get("removidos") or []) or any(
                self._bloqueia(user.id, outro) for outro in sentados - {user.id}):
            raise GrupoErro(404, "link", LINK_NEUTRO)
        if grupo["state"] != "lobby":
            return
        estado = {m["user_id"]: m["state"] for m in membros}
        # O link morre com o dono (saiu, recusou, foi removido ou voltou só como convidado), e quem já saiu desta
        # mesa não volta por link: o anfitrião pode chamar de novo pelo nome. "saidos" lembra quem saiu depois que o
        # assento foi reusado.
        saiu = estado.get(user.id) in {"saiu", "recusado"} or (
            estado.get(user.id) not in SENTADOS and user.id in (self._dados(grupo).get("saidos") or []))
        if not self._dono_pronto(grupo, membros, dono) or saiu:
            raise GrupoErro(404, "link", LINK_NEUTRO)

    @staticmethod
    def _dono_pronto(grupo, membros, dono: str) -> bool:
        """O link só vale enquanto o dono está pronto na mesa (decisão 1: só o pronto compartilha). Quem saiu e foi
        chamado de novo volta como convidado: o token velho dele não serve até ele aceitar de novo. Cartão 332: o
        anfitrião compartilha desde que abre a sala, ainda com o próprio convite aberto."""
        estados = ("aceito", "convidado") if dono == grupo["host_user_id"] else ("aceito",)
        return any(m["user_id"] == dono and m["state"] in estados for m in membros)

    def _lembrar_saidos_sem_lock(self, grupo_id: str, seat: int) -> None:
        """Antes de reusar o assento de quem saiu ou recusou: guarda quem era, para o link não o trazer de volta."""
        quem = [r["user_id"] for r in self.db.execute(
            "SELECT user_id FROM grupo_membros WHERE grupo_id = ? AND seat = ? AND state IN ('recusado', 'saiu')",
            (grupo_id, seat)).fetchall()]
        if not quem:
            return
        atual = self.db.execute("SELECT dados_json FROM grupos WHERE id = ?", (grupo_id,)).fetchone()
        dados = json.loads(atual["dados_json"] or "{}")
        dados["saidos"] = [u for u in dados.get("saidos") or [] if u not in quem][-SAIDOS_GUARDAR:] + quem
        self.db.execute("UPDATE grupos SET dados_json = ? WHERE id = ?", (json.dumps(dados, ensure_ascii=False), grupo_id))

    def novo_link(self, user, grupo_id: str) -> dict:
        """"Gerar novo link": todos os links antigos param de valer na hora; fica só um novo, o do anfitrião."""
        grupo = self._anfitriao_em_lobby(user, grupo_id, "gerar um link novo")
        now = self.now()
        token, expira = novo_token(), now + LINK_SEGUNDOS
        with self.store._lock, self.db:
            atual = self.db.execute("SELECT dados_json FROM grupos WHERE id = ?", (grupo["id"],)).fetchone()
            dados = json.loads(atual["dados_json"] or "{}")
            dados["links"] = {user.id: {"t": token, "e": expira}}
            self.db.execute("UPDATE grupos SET codigo = ?, codigo_expira = ?, dados_json = ?, updated_at = ? WHERE id = ?",
                            (token, expira, json.dumps(dados, ensure_ascii=False), now, grupo_id))
        self._chat_sistema(grupo_id, "O anfitrião gerou um link novo para a sala. O link antigo não vale mais.")
        return self.ver(user, grupo_id)
