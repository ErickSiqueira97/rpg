"""Amigos: pedido pelo nome, aceitar/recusar/cancelar, desfazer, bloquear e o status de cada amigo.

- Status vem da presença que já existe (app/presenca.py, só memória): online = sinal nos últimos 2 min.
  Em campanha = na tela da mesa em grupo ou com campanha em grupo rodando; Em missão = numa aventura.
- Nada revela se um nome existe: nome inexistente, a própria conta ou quem bloqueou recebem a MESMA
  mensagem neutra, e toda tentativa (com ou sem sucesso) conta no limite por hora. Assim não dá para
  varrer nomes.
- Bloqueio vale para os dois lados: desfaz a amizade, apaga pedidos pendentes e impede pedido e convite
  de grupo (app/grupo.py consulta ``bloqueado``).
- O aviso do lobby (contador) é consultado pela tela; não há notificação push.
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

MAX_AMIGOS = 100
MAX_PENDENTES_ENVIADOS = 20
ENVIOS_POR_HORA = 10
JOGARAM_JUNTO_DIAS = 30

PEDIDO_NEUTRO = "Se esse nome estiver certo e a pessoa puder receber pedidos, o pedido foi enviado."
NAO_DEU_NEUTRO = "Não deu para mandar o pedido. Confira o nome exato do jogador."

SCHEMA = """
CREATE TABLE IF NOT EXISTS amizade_pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    de_user_id TEXT NOT NULL REFERENCES users(id),
    para_user_id TEXT NOT NULL REFERENCES users(id),
    created_at INTEGER NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS amizade_pedidos_par ON amizade_pedidos(de_user_id, para_user_id);
CREATE INDEX IF NOT EXISTS amizade_pedidos_para ON amizade_pedidos(para_user_id);
CREATE TABLE IF NOT EXISTS amizades (
    user_a TEXT NOT NULL REFERENCES users(id),
    user_b TEXT NOT NULL REFERENCES users(id),
    created_at INTEGER NOT NULL,
    PRIMARY KEY (user_a, user_b),
    CHECK (user_a < user_b)
);
CREATE INDEX IF NOT EXISTS amizades_b ON amizades(user_b);
CREATE TABLE IF NOT EXISTS amizade_bloqueios (
    user_id TEXT NOT NULL REFERENCES users(id),
    bloqueado_id TEXT NOT NULL REFERENCES users(id),
    created_at INTEGER NOT NULL,
    PRIMARY KEY (user_id, bloqueado_id)
);
CREATE TABLE IF NOT EXISTS amizade_envios (
    user_id TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS amizade_envios_user ON amizade_envios(user_id, created_at);
"""

STATUS_ORDEM = {"em_campanha": 0, "em_missao": 1, "online": 2, "offline": 3}
STATUS_ROTULO = {"em_campanha": "Em campanha", "em_missao": "Em missão", "online": "Online", "offline": "Offline"}


class AmigoErro(Exception):
    def __init__(self, status: int, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.status, self.codigo, self.mensagem = status, codigo, mensagem


def _par(a: str, b: str) -> tuple[str, str]:
    return (a, b) if a < b else (b, a)


class AmigosService:
    def __init__(self, store, presenca, grupos, now):
        self.store, self.presenca, self.grupos, self.now = store, presenca, grupos, now
        self.db = store._db
        with store._lock:
            self.db.executescript(SCHEMA)
            self.db.commit()
        if grupos is not None:
            grupos.amigos = self  # o grupo consulta bloqueio e amizade (convite e "Adicionar amigo")

    # ------------------------------------------------------------------ consultas
    def _rows(self, sql: str, params=()) -> list:
        with self.store._lock:
            return self.db.execute(sql, params).fetchall()

    def _um(self, sql: str, params=()) -> int:
        with self.store._lock:
            return int(self.db.execute(sql, params).fetchone()[0])

    def sao_amigos(self, a: str, b: str) -> bool:
        x, y = _par(a, b)
        return bool(self._rows("SELECT 1 FROM amizades WHERE user_a = ? AND user_b = ?", (x, y)))

    def bloqueado(self, a: str, b: str) -> bool:
        """Um bloqueou o outro (qualquer lado)."""
        return bool(self._rows(
            "SELECT 1 FROM amizade_bloqueios WHERE (user_id = ? AND bloqueado_id = ?) OR (user_id = ? AND bloqueado_id = ?)",
            (a, b, b, a)))

    def relacao(self, eu: str, outro: str) -> str:
        """amigo | enviado | recebido | bloqueado | '' (para o botão "Adicionar amigo")."""
        if eu == outro:
            return "voce"
        if self.bloqueado(eu, outro):
            return "bloqueado"
        if self.sao_amigos(eu, outro):
            return "amigo"
        if self._rows("SELECT 1 FROM amizade_pedidos WHERE de_user_id = ? AND para_user_id = ?", (eu, outro)):
            return "enviado"
        if self._rows("SELECT 1 FROM amizade_pedidos WHERE de_user_id = ? AND para_user_id = ?", (outro, eu)):
            return "recebido"
        return ""

    def _qtd_amigos(self, uid: str) -> int:
        return self._um("SELECT COUNT(*) FROM amizades WHERE user_a = ? OR user_b = ?", (uid, uid))

    def _ids_amigos(self, uid: str) -> list[str]:
        return [r[0] for r in self._rows(
            "SELECT CASE WHEN user_a = ? THEN user_b ELSE user_a END FROM amizades WHERE user_a = ? OR user_b = ?",
            (uid, uid, uid))]

    def _alvo(self, nome: str):
        nome = " ".join(str(nome or "").split())[:40]
        return self.store.user_by_username(nome) if nome else None

    # ------------------------------------------------------------------ pedidos
    def _gastar_envio(self, user) -> None:
        """Toda tentativa conta no limite por hora, exista o nome ou não (não dá para varrer nomes)."""
        now = self.now()
        usados = self._um("SELECT COUNT(*) FROM amizade_envios WHERE user_id = ? AND created_at > ?", (user.id, now - 3600))
        if usados >= ENVIOS_POR_HORA:
            raise AmigoErro(429, "limite_hora", f"Você mandou muitos pedidos na última hora (máximo {ENVIOS_POR_HORA}). Tente mais tarde.")
        with self.store._lock, self.db:
            self.db.execute("DELETE FROM amizade_envios WHERE created_at < ?", (now - 86400,))
            self.db.execute("INSERT INTO amizade_envios (user_id, created_at) VALUES (?, ?)", (user.id, now))

    def pedir(self, user, nome: str) -> dict:
        self._gastar_envio(user)
        alvo = self._alvo(nome)
        if alvo is None or alvo.id == user.id or self.bloqueado(user.id, alvo.id):
            raise AmigoErro(400, "pedido", NAO_DEU_NEUTRO)
        if self.sao_amigos(user.id, alvo.id):
            raise AmigoErro(409, "ja_amigos", f"Você e {alvo.username} já são amigos.")
        recebido = self._rows("SELECT id FROM amizade_pedidos WHERE de_user_id = ? AND para_user_id = ?", (alvo.id, user.id))
        if recebido:  # a outra pessoa já tinha pedido: vira amizade na hora
            return self.aceitar(user, int(recebido[0]["id"]))
        if self._rows("SELECT 1 FROM amizade_pedidos WHERE de_user_id = ? AND para_user_id = ?", (user.id, alvo.id)):
            return {"ok": True, "mensagem": f"Você já mandou um pedido para {alvo.username}."}
        pendentes = self._um("SELECT COUNT(*) FROM amizade_pedidos WHERE de_user_id = ?", (user.id,))
        if pendentes >= MAX_PENDENTES_ENVIADOS:
            raise AmigoErro(409, "limite_pendentes",
                            f"Você tem {MAX_PENDENTES_ENVIADOS} pedidos esperando resposta. Cancele algum antes de mandar outro.")
        if self._qtd_amigos(user.id) >= MAX_AMIGOS:
            raise AmigoErro(409, "limite_amigos", f"Você chegou ao máximo de {MAX_AMIGOS} amigos.")
        with self.store._lock, self.db:
            self.db.execute("INSERT INTO amizade_pedidos (de_user_id, para_user_id, created_at) VALUES (?,?,?)",
                            (user.id, alvo.id, self.now()))
        return {"ok": True, "mensagem": f"Pedido enviado para {alvo.username}."}

    def _pedido(self, pedido_id: int):
        rows = self._rows("SELECT * FROM amizade_pedidos WHERE id = ?", (int(pedido_id),))
        return rows[0] if rows else None

    def aceitar(self, user, pedido_id: int) -> dict:
        p = self._pedido(pedido_id)
        if p is None or p["para_user_id"] != user.id:
            raise AmigoErro(404, "pedido", "Esse pedido não existe mais.")
        de = p["de_user_id"]
        if self._qtd_amigos(user.id) >= MAX_AMIGOS:
            raise AmigoErro(409, "limite_amigos", f"Você chegou ao máximo de {MAX_AMIGOS} amigos. Desfaça alguma amizade antes.")
        if self._qtd_amigos(de) >= MAX_AMIGOS:
            raise AmigoErro(409, "limite_amigos_outro", "Essa pessoa já chegou ao máximo de amigos.")
        a, b = _par(user.id, de)
        with self.store._lock, self.db:
            self.db.execute("DELETE FROM amizade_pedidos WHERE (de_user_id = ? AND para_user_id = ?) OR (de_user_id = ? AND para_user_id = ?)",
                            (de, user.id, user.id, de))
            self.db.execute("INSERT OR IGNORE INTO amizades (user_a, user_b, created_at) VALUES (?,?,?)", (a, b, self.now()))
        nome = self._nomes([de]).get(de, "")
        return {"ok": True, "mensagem": f"Agora você e {nome} são amigos." if nome else "Amizade aceita."}

    def recusar(self, user, pedido_id: int) -> dict:
        p = self._pedido(pedido_id)
        if p is None or p["para_user_id"] != user.id:
            raise AmigoErro(404, "pedido", "Esse pedido não existe mais.")
        with self.store._lock, self.db:
            self.db.execute("DELETE FROM amizade_pedidos WHERE id = ?", (p["id"],))
        return {"ok": True, "mensagem": "Pedido recusado."}

    def cancelar(self, user, pedido_id: int) -> dict:
        p = self._pedido(pedido_id)
        if p is None or p["de_user_id"] != user.id:
            raise AmigoErro(404, "pedido", "Esse pedido não existe mais.")
        with self.store._lock, self.db:
            self.db.execute("DELETE FROM amizade_pedidos WHERE id = ?", (p["id"],))
        return {"ok": True, "mensagem": "Pedido cancelado."}

    def desfazer(self, user, nome: str) -> dict:
        alvo = self._alvo(nome)
        if alvo is None or not self.sao_amigos(user.id, alvo.id):
            raise AmigoErro(404, "amizade", "Vocês não são amigos.")
        a, b = _par(user.id, alvo.id)
        with self.store._lock, self.db:
            self.db.execute("DELETE FROM amizades WHERE user_a = ? AND user_b = ?", (a, b))
        return {"ok": True, "mensagem": f"Amizade com {alvo.username} desfeita."}

    def bloquear(self, user, nome: str) -> dict:
        """Bloqueia (desfaz amizade e pedidos). Mesma resposta para nome inexistente."""
        alvo = self._alvo(nome)
        mensagem = "Pronto. Essa pessoa não pode mais te mandar pedidos nem convites."
        if alvo is None or alvo.id == user.id:
            self._gastar_envio(user)  # bloquear por nome não serve para varrer nomes
            return {"ok": True, "mensagem": mensagem}
        a, b = _par(user.id, alvo.id)
        with self.store._lock, self.db:
            self.db.execute("INSERT OR IGNORE INTO amizade_bloqueios (user_id, bloqueado_id, created_at) VALUES (?,?,?)",
                            (user.id, alvo.id, self.now()))
            self.db.execute("DELETE FROM amizades WHERE user_a = ? AND user_b = ?", (a, b))
            self.db.execute("DELETE FROM amizade_pedidos WHERE (de_user_id = ? AND para_user_id = ?) OR (de_user_id = ? AND para_user_id = ?)",
                            (user.id, alvo.id, alvo.id, user.id))
        return {"ok": True, "mensagem": mensagem}

    def desbloquear(self, user, nome: str) -> dict:
        alvo = self._alvo(nome)
        if alvo is not None:
            with self.store._lock, self.db:
                self.db.execute("DELETE FROM amizade_bloqueios WHERE user_id = ? AND bloqueado_id = ?", (user.id, alvo.id))
        return {"ok": True, "mensagem": "Desbloqueado."}

    # ------------------------------------------------------------------ status e herói principal
    def _status(self, ids: list[str]) -> dict[str, str]:
        sinais = {s.user_id: s for s in self.presenca.online(self.now())} if self.presenca is not None else {}
        em_campanha = self.grupos.ids_em_campanha(ids) if self.grupos is not None else set()
        saida = {}
        for uid in ids:
            s = sinais.get(uid)
            if s is None:
                saida[uid] = "offline"
            elif s.onde.get("tela") == "grupo" or uid in em_campanha:
                saida[uid] = "em_campanha"
            elif s.onde.get("tela") == "aventura":
                saida[uid] = "em_missao"
            else:
                saida[uid] = "online"
        return saida

    def heroi_principal(self, user_id: str) -> dict | None:
        """O herói de nível mais alto (empate: o mais novo). Só nome, raça/arquétipo e nível."""
        from app.catalog import RACES

        fichas = self.store.list_characters(user_id)
        if not fichas:
            return None
        ficha = max(enumerate(fichas), key=lambda par: (int((par[1].sheet or {}).get("nivel") or 1), par[0]))[1]
        sheet = ficha.sheet or {}
        raca = next((r["nome"] for r in RACES if r["id"] == str(sheet.get("racaId") or "")), "")
        classe = str(sheet.get("classe") or ficha.archetype or "")
        return {"nome": ficha.name, "raca": raca, "arquetipo": classe, "nivel": int(sheet.get("nivel") or 1),
                "retrato": sheet.get("retrato"), "racaId": str(sheet.get("racaId") or ""), "corpo": str(sheet.get("corpo") or "")}

    def _nomes(self, ids) -> dict[str, str]:
        ids = list(ids)
        if not ids:
            return {}
        return {r["id"]: r["username"] for r in self._rows(
            f"SELECT id, username FROM users WHERE id IN ({','.join('?' * len(ids))})", ids)}

    # ------------------------------------------------------------------ o que a tela vê
    def listar(self, user) -> dict:
        ids = self._ids_amigos(user.id)
        nomes = self._nomes(ids)
        status = self._status(ids)
        # Cartão 349: o amigo sentado numa sala PÚBLICA aparece "em sala"; a privada nunca aparece.
        salas = self.grupos.salas_dos_amigos(user.id, ids) if self.grupos is not None else {}
        amigos = []
        for uid in ids:
            if uid not in nomes:
                continue
            st = status.get(uid, "offline")
            amigos.append({"usuario": nomes[uid], "heroi": self.heroi_principal(uid), "status": st,
                           "statusRotulo": STATUS_ROTULO[st], "online": st != "offline", "sala": salas.get(uid)})
        amigos.sort(key=lambda a: (STATUS_ORDEM[a["status"]], a["usuario"].casefold()))
        recebidos = self._rows(
            """SELECT p.id, p.created_at, u.username FROM amizade_pedidos p JOIN users u ON u.id = p.de_user_id
               WHERE p.para_user_id = ? ORDER BY p.created_at DESC""", (user.id,))
        enviados = self._rows(
            """SELECT p.id, p.created_at, u.username FROM amizade_pedidos p JOIN users u ON u.id = p.para_user_id
               WHERE p.de_user_id = ? ORDER BY p.created_at DESC""", (user.id,))
        bloqueados = self._rows(
            """SELECT u.username FROM amizade_bloqueios b JOIN users u ON u.id = b.bloqueado_id
               WHERE b.user_id = ? ORDER BY u.username COLLATE NOCASE""", (user.id,))
        return {
            "amigos": amigos,
            "recebidos": [{"id": r["id"], "usuario": r["username"], "em": r["created_at"]} for r in recebidos],
            "enviados": [{"id": r["id"], "usuario": r["username"], "em": r["created_at"]} for r in enviados],
            "bloqueados": [r["username"] for r in bloqueados],
            "jogaramJunto": self.jogaram_junto(user),
            "limites": {"amigos": MAX_AMIGOS, "pendentes": MAX_PENDENTES_ENVIADOS, "porHora": ENVIOS_POR_HORA},
        }

    def jogaram_junto(self, user) -> list[dict]:
        """Quem dividiu uma campanha em grupo comigo (últimos 30 dias) e ainda não é amigo nem pedido."""
        if self.grupos is None:
            return []
        saida = []
        for uid, nome in self.grupos.companheiros(user.id, self.now() - JOGARAM_JUNTO_DIAS * 86400):
            rel = self.relacao(user.id, uid)
            if rel in {"", "recebido", "enviado"}:
                saida.append({"usuario": nome, "relacao": rel})
        return saida[:20]

    def avisos(self, user) -> dict:
        """Contador discreto do lobby: pedidos recebidos e convites de grupo; e a campanha rolando."""
        pedidos = self._um("SELECT COUNT(*) FROM amizade_pedidos WHERE para_user_id = ?", (user.id,))
        convites = self.grupos.convites_pendentes(user.id) if self.grupos is not None else 0
        campanha = self.grupos.em_andamento(user.id) if self.grupos is not None else None
        return {"pedidos": pedidos, "convites": convites, "total": pedidos + convites, "campanha": campanha}

    def contadores_admin(self) -> dict:
        grupos = self.grupos.contadores_admin() if self.grupos is not None else {"salasAbertas": 0, "campanhasGrupo": 0}
        return {"amizades": self._um("SELECT COUNT(*) FROM amizades"),
                "pedidosPendentes": self._um("SELECT COUNT(*) FROM amizade_pedidos"), **grupos}


def instalar_rotas(app, servico: AmigosService, *, authenticate, error, read_body) -> None:
    async def run(request: Request, fn):
        user = authenticate(request, servico.store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return fn(user)
        except AmigoErro as exc:
            return error(exc.status, exc.codigo, exc.mensagem)

    def sem_cache(dados):
        return JSONResponse(dados, headers={"Cache-Control": "no-store"})

    @app.get("/api/amigos")
    async def amigos_lista(request: Request):
        return await run(request, lambda user: sem_cache(servico.listar(user)))

    @app.get("/api/amigos/avisos")
    async def amigos_avisos(request: Request):
        return await run(request, lambda user: sem_cache(servico.avisos(user)))

    @app.post("/api/amigos/pedidos")
    async def amigos_pedir(request: Request):
        body = await read_body(request)
        return await run(request, lambda user: servico.pedir(user, str(body.get("usuario") or "")))

    def _id(valor) -> int:
        try:
            return int(valor)
        except (TypeError, ValueError):
            raise AmigoErro(404, "pedido", "Esse pedido não existe mais.") from None

    @app.post("/api/amigos/pedidos/{pedido_id}/aceitar")
    async def amigos_aceitar(pedido_id: str, request: Request):
        return await run(request, lambda user: servico.aceitar(user, _id(pedido_id)))

    @app.post("/api/amigos/pedidos/{pedido_id}/recusar")
    async def amigos_recusar(pedido_id: str, request: Request):
        return await run(request, lambda user: servico.recusar(user, _id(pedido_id)))

    @app.post("/api/amigos/pedidos/{pedido_id}/cancelar")
    async def amigos_cancelar(pedido_id: str, request: Request):
        return await run(request, lambda user: servico.cancelar(user, _id(pedido_id)))

    for acao in ("desfazer", "bloquear", "desbloquear"):
        def registrar(acao=acao):
            async def rota(request: Request):
                body = await read_body(request)
                return await run(request, lambda user: getattr(servico, acao)(user, str(body.get("usuario") or "")))
            rota.__name__ = f"amigos_{acao}"
            app.post(f"/api/amigos/{acao}")(rota)
        registrar()
