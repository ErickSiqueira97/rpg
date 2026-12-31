"""Liga Ranqueada (Painel de Rankings, Fase 0): temporadas, estado de cada jogador e histórico.

A conta dos Fragmentos é pura e mora em ``app/engine/liga.py``; aqui ficam as tabelas, a temporada de 8 semanas
e o modo ranqueado da mesa em grupo (``abrir_noite`` / ``fechar_noite``), chamados pelo ``GrupoService`` dentro
da transação que fecha a noite. O servidor é o juiz: o cliente só lê.

Temporada: a 1 começa em ``Settings.liga_inicio`` (``RPG_LIGA_INICIO``); sem a data, não há liga (o modo
ranqueado fica desligado e a API diz que a temporada ainda não começou). Cada temporada dura 8 semanas e a
seguinte abre sozinha (o reinício suave e as recompensas são da Fase 3).
"""

from __future__ import annotations

import json
from typing import Any

from app.engine import liga as motor

TEMPORADA_SEGUNDOS = 8 * motor.SEMANA
JA_VALEU_HOJE = "Vocês dois já fizeram um duelo ranqueado valendo Fragmento hoje. O próximo entre vocês vale amanhã."
MIN_JOGADORES_RANQUEADA = 2
ULTIMAS = 5
POS_PARTIDA_MAX = 3

SCHEMA = """
CREATE TABLE IF NOT EXISTS liga_temporadas (
    id TEXT PRIMARY KEY,
    numero INTEGER NOT NULL UNIQUE,
    nome TEXT NOT NULL,
    inicio INTEGER NOT NULL,
    fim INTEGER NOT NULL CHECK (fim > inicio),
    estado TEXT NOT NULL CHECK (estado IN ('ativa', 'encerrada'))
);
CREATE TABLE IF NOT EXISTS liga_jogadores (
    temporada_id TEXT NOT NULL REFERENCES liga_temporadas(id),
    user_id TEXT NOT NULL REFERENCES users(id),
    liga INTEGER NOT NULL DEFAULT 0,
    divisao INTEGER NOT NULL DEFAULT 0,
    fragmentos INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL DEFAULT 0,
    vitorias INTEGER NOT NULL DEFAULT 0,
    derrotas INTEGER NOT NULL DEFAULT 0,
    abandonos INTEGER NOT NULL DEFAULT 0,
    escudos INTEGER NOT NULL DEFAULT 0,
    barra_escudo INTEGER NOT NULL DEFAULT 0,
    partidas_na_liga INTEGER NOT NULL DEFAULT 0,
    ultima_ranqueada INTEGER NOT NULL DEFAULT 0,
    decaimentos INTEGER NOT NULL DEFAULT 0,
    chegou_em INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (temporada_id, user_id)
);
CREATE INDEX IF NOT EXISTS liga_jogadores_liga ON liga_jogadores(temporada_id, liga);
CREATE TABLE IF NOT EXISTS liga_partidas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    temporada_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    origem TEXT NOT NULL CHECK (origem IN ('mesa', 'duelo', 'decaimento')),
    origem_id TEXT NOT NULL,
    chave_dia TEXT NOT NULL DEFAULT '',
    personagem_id TEXT,
    resultado TEXT NOT NULL CHECK (resultado IN ('vitoria', 'derrota', 'abandono', 'decaimento')),
    delta INTEGER NOT NULL,
    escudo TEXT,
    liga_antes INTEGER NOT NULL,
    divisao_antes INTEGER NOT NULL,
    liga_depois INTEGER NOT NULL,
    divisao_depois INTEGER NOT NULL,
    em INTEGER NOT NULL,
    UNIQUE (user_id, origem_id)
);
CREATE INDEX IF NOT EXISTS liga_partidas_user ON liga_partidas(user_id, em);
CREATE INDEX IF NOT EXISTS liga_partidas_dia ON liga_partidas(user_id, chave_dia);
"""

# coluna da tabela -> chave do estado do motor
COLUNAS = {"liga": "liga", "divisao": "divisao", "fragmentos": "fragmentos", "total": "total", "vitorias": "vitorias",
           "derrotas": "derrotas", "abandonos": "abandonos", "escudos": "escudos", "barra_escudo": "barraEscudo",
           "partidas_na_liga": "partidasNaLiga", "ultima_ranqueada": "ultimaRanqueada", "decaimentos": "decaimentos",
           "chegou_em": "chegouEm"}
RESULTADO_ROTULO = {"vitoria": "Vitória", "derrota": "Derrota", "abandono": "Abandono", "decaimento": "Decaimento"}


def _letra(rank: str | None) -> int:
    from app.guilda import RANKS

    return RANKS.index(rank) if rank in RANKS else 0


def rank_da_campanha(campanha) -> str:
    from app.guilda import rank_por_nivel

    return rank_por_nivel(campanha.recommended_level)


def motivo_sem_fragmento(sheet: dict | None, campanha) -> str:
    """Vazio se o herói pode ganhar Fragmento nesta campanha; senão, o porquê (contra farm: até 1 letra acima)."""
    from app.guilda import estado

    rank_heroi = estado(sheet or {})["rank"] or "E"
    rank_campanha = rank_da_campanha(campanha)
    if _letra(rank_heroi) > _letra(rank_campanha) + 1:
        return f"Seu herói é rank {rank_heroi}; esta campanha (rank {rank_campanha}) só vale Fragmento até o rank um acima dela."
    return ""


class LigaService:
    def __init__(self, store, settings, now):
        self.store, self.settings, self.now = store, settings, now
        self.db = store._db
        with store._lock:
            self.db.executescript(SCHEMA)
            colunas = {r[1] for r in self.db.execute("PRAGMA table_info(liga_partidas)")}
            if "vista" not in colunas:
                # Pós-partida (Fase 2): o que já foi gravado antes conta como visto (ninguém recebe uma fila de cartões velhos).
                self.db.execute("ALTER TABLE liga_partidas ADD COLUMN vista INTEGER NOT NULL DEFAULT 0")
                self.db.execute("UPDATE liga_partidas SET vista = 1")
            if "evento_json" not in colunas:
                self.db.execute("ALTER TABLE liga_partidas ADD COLUMN evento_json TEXT")
            self.db.commit()

    # ------------------------------------------------------------------ temporada
    def _inicio(self) -> int:
        return int(getattr(self.settings, "liga_inicio", 0) or 0)

    def temporada(self, now: int | None = None) -> dict | None:
        """A temporada em curso (criada na primeira leitura), ou None antes da data de início."""
        now = self.now() if now is None else now
        inicio = self._inicio()
        if not inicio or now < inicio:
            return None
        numero = (now - inicio) // TEMPORADA_SEGUNDOS + 1
        comeca = inicio + (numero - 1) * TEMPORADA_SEGUNDOS
        tid = f"temporada-{numero}"
        with self.store._lock:
            row = self.db.execute("SELECT * FROM liga_temporadas WHERE id = ? AND estado = 'ativa'", (tid,)).fetchone()
            if row is None:
                # Pode ser chamado dentro da transação da mesa: só faz commit se ninguém abriu uma antes.
                de_fora = self.db.in_transaction
                self.db.execute("UPDATE liga_temporadas SET estado = 'encerrada' WHERE estado = 'ativa' AND numero < ?", (numero,))
                self.db.execute("INSERT OR IGNORE INTO liga_temporadas (id, numero, nome, inicio, fim, estado) VALUES (?, ?, ?, ?, ?, 'ativa')",
                                (tid, numero, f"Temporada {numero}", comeca, comeca + TEMPORADA_SEGUNDOS))
                if not de_fora:
                    self.db.commit()
                row = self.db.execute("SELECT * FROM liga_temporadas WHERE id = ?", (tid,)).fetchone()
        return {"id": row["id"], "numero": row["numero"], "nome": row["nome"], "inicio": row["inicio"], "fim": row["fim"],
                "diasRestantes": max(0, -(-(row["fim"] - now) // 86400))}

    # ------------------------------------------------------------------ estado do jogador
    def _ler(self, temporada_id: str, user_id: str) -> dict[str, Any]:
        row = self.db.execute("SELECT * FROM liga_jogadores WHERE temporada_id = ? AND user_id = ?", (temporada_id, user_id)).fetchone()
        if row is None:
            return motor.novo_estado()
        return {chave: int(row[coluna]) for coluna, chave in COLUNAS.items()}

    def _gravar(self, temporada_id: str, user_id: str, estado: dict[str, Any]) -> None:
        colunas = list(COLUNAS)
        valores = [int(estado[COLUNAS[c]]) for c in colunas]
        self.db.execute(
            f"""INSERT INTO liga_jogadores (temporada_id, user_id, {', '.join(colunas)}) VALUES (?, ?, {', '.join('?' * len(colunas))})
                ON CONFLICT (temporada_id, user_id) DO UPDATE SET {', '.join(f'{c} = excluded.{c}' for c in colunas)}""",
            (temporada_id, user_id, *valores))

    def _historico(self, temporada_id: str, user_id: str, origem: str, origem_id: str, evento: dict, em: int, *,
                   chave_dia: str = "", personagem_id: str | None = None) -> None:
        antes, depois = evento.get("antes") or {}, evento.get("depois") or {}
        self.db.execute(
            """INSERT OR IGNORE INTO liga_partidas (temporada_id, user_id, origem, origem_id, chave_dia, personagem_id, resultado, delta,
                   escudo, liga_antes, divisao_antes, liga_depois, divisao_depois, em, evento_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (temporada_id, user_id, origem, origem_id, chave_dia, personagem_id, evento["resultado"], int(evento["delta"]),
             evento.get("escudo"), int(antes.get("liga", 0)), int(antes.get("divisao", 0)), int(depois.get("liga", 0)),
             int(depois.get("divisao", 0)), em, json.dumps(_evento_salvo(evento))))

    def _decair_sem_lock(self, temporada_id: str, user_id: str, estado: dict[str, Any], now: int) -> dict[str, Any]:
        novo, eventos = motor.decair(estado, now)
        if novo["decaimentos"] == estado.get("decaimentos") and not eventos:
            return estado
        for ev in eventos:
            liga_div = {"liga": motor.LENDAS, "divisao": 0}
            ev = {**ev, "antes": liga_div, "depois": liga_div}
            self._historico(temporada_id, user_id, "decaimento", f"decaimento:{temporada_id}:{ev['em']}", ev, ev["em"])
        self._gravar(temporada_id, user_id, novo)
        return novo

    def decair_todos(self, temporada_id: str, now: int | None = None) -> None:
        """Aplica o decaimento devido a todos da Lendas Vivas (idempotente; roda antes de ordenar)."""
        now = self.now() if now is None else now
        with self.store._lock, self.db:
            linhas = self.db.execute("SELECT user_id FROM liga_jogadores WHERE temporada_id = ? AND liga >= ?",
                                     (temporada_id, motor.LENDAS)).fetchall()
            for r in linhas:
                self._decair_sem_lock(temporada_id, r["user_id"], self._ler(temporada_id, r["user_id"]), now)

    def estado(self, user_id: str, temporada: dict | None = None) -> dict[str, Any]:
        temporada = temporada or self.temporada()
        if temporada is None:
            return motor.novo_estado()
        with self.store._lock, self.db:
            atual = self._ler(temporada["id"], user_id)
            return self._decair_sem_lock(temporada["id"], user_id, atual, self.now())

    def registrar_sem_lock(self, temporada_id: str, user_id: str, resultado: str, *, origem: str, origem_id: str, now: int,
                           chave_dia: str = "", personagem_id: str | None = None) -> dict | None:
        """Aplica uma partida dentro da transação de quem chama (com o lock aberto). Uma vez só por origem_id."""
        if self.db.execute("SELECT 1 FROM liga_partidas WHERE user_id = ? AND origem_id = ?", (user_id, origem_id)).fetchone():
            return None
        estado = self._decair_sem_lock(temporada_id, user_id, self._ler(temporada_id, user_id), now)
        novo, evento = motor.aplicar(estado, resultado, now)
        self._gravar(temporada_id, user_id, novo)
        self._historico(temporada_id, user_id, origem, origem_id, evento, now, chave_dia=chave_dia, personagem_id=personagem_id)
        return evento

    def ja_valeu_hoje(self, user_id: str, chave_dia: str) -> bool:
        return bool(self.db.execute("SELECT 1 FROM liga_partidas WHERE user_id = ? AND chave_dia = ?", (user_id, chave_dia)).fetchone())

    def partida(self, user_id: str, origem_id: str) -> dict | None:
        """O que uma partida já gravada deu a este jogador (resultado, Fragmentos, escudo e as divisões)."""
        with self.store._lock:
            r = self.db.execute("SELECT * FROM liga_partidas WHERE user_id = ? AND origem_id = ?", (user_id, origem_id)).fetchone()
        if r is None:
            return None
        return {"resultado": r["resultado"], "rotulo": RESULTADO_ROTULO[r["resultado"]], "fragmentos": r["delta"], "escudo": r["escudo"],
                "antes": motor.nome_da_posicao({"liga": r["liga_antes"], "divisao": r["divisao_antes"]}),
                "depois": motor.nome_da_posicao({"liga": r["liga_depois"], "divisao": r["divisao_depois"]})}

    # ------------------------------------------------------------------ duelo ranqueado (Fase 4)
    def fechar_duelo_sem_lock(self, *, duelo_id: str, vencedor: str, lutadores: dict[str, str | None], now: int) -> dict[str, str]:
        """Fim de um duelo ranqueado com vencedor: +1 para quem venceu, -1 (pelas regras da liga) para quem perdeu.
        Contra farm: o mesmo par de jogadores vale Fragmento 1 vez por dia. Chame com o lock e a transação abertos.
        ``lutadores`` é {user_id: personagem_id}. Devolve {user_id: motivo} de quem não ganhou nem perdeu nada."""
        temporada = self.temporada(now)
        if temporada is None:
            return {uid: "A liga ainda não começou." for uid in lutadores}
        if len(lutadores) != 2 or vencedor not in lutadores:
            return {}
        chave = self.chave_do_duelo(lutadores, now)
        motivos = {}
        for uid, personagem in lutadores.items():
            if self.ja_valeu_hoje(uid, chave):
                motivos[uid] = JA_VALEU_HOJE
                continue
            self.registrar_sem_lock(temporada["id"], uid, "vitoria" if uid == vencedor else "derrota", origem="duelo",
                                    origem_id=f"duelo:{duelo_id}", now=now, chave_dia=chave, personagem_id=personagem)
        return motivos

    def chave_do_duelo(self, usuarios, now: int) -> str:
        """Contra farm: o mesmo par vale Fragmento 1 vez por dia. A chave é o par (em ordem) e o dia."""
        return f"duelo:{':'.join(sorted(usuarios))}:{self._dia(now)}"

    def em_jogo_no_duelo(self, user_id: str, adversario_id: str | None, now: int | None = None) -> dict | None:
        """Cartão 386 (Auditoria 108): a faixa da liga no duelo ranqueado em andamento. Onde você está e o que a
        vitória e a derrota valem para você, pela mesma conta do fim do duelo (motor.aplicar numa cópia; nada é
        gravado). None antes da temporada."""
        now = self.now() if now is None else now
        temporada = self.temporada(now)
        if temporada is None:
            return None
        estado = self.estado(user_id, temporada)
        liga = int(estado["liga"])
        faixa = {"liga": motor.LIGAS[liga][0], "posicaoNome": motor.nome_da_posicao(estado),
                 "fragmentos": int(estado["fragmentos"]), "fragmentosPorDivisao": motor.por_divisao(liga) or None}
        if adversario_id and self.ja_valeu_hoje(user_id, self.chave_do_duelo((user_id, adversario_id), now)):
            return {**faixa, "vale": False, "motivo": JA_VALEU_HOJE}
        _, vitoria = motor.aplicar(estado, "vitoria", now)
        _, derrota = motor.aplicar(estado, "derrota", now)
        return {**faixa, "vale": True, "vitoria": _o_que_vale(vitoria), "derrota": _o_que_vale(derrota)}

    # ------------------------------------------------------------------ mesa em grupo
    def _dia(self, now: int) -> str:
        from app.plans import day_key

        return day_key(now, int(getattr(self.settings, "day_offset_hours", -3)))

    def abrir_noite(self, dados: dict, *, ranqueado: bool, campanha, indice: int, fichas: dict, now: int) -> None:
        """Começo de uma noite: grava em dados["liga"] quem pode ganhar Fragmento nela (e por que não, para os outros)."""
        dados.pop("liga", None)
        temporada = self.temporada(now) if ranqueado else None
        if temporada is None:
            return
        elegiveis, motivos = [], {}
        for uid, ficha in fichas.items():
            motivo = motivo_sem_fragmento(ficha.sheet, campanha)
            if not motivo and len(fichas) < MIN_JOGADORES_RANQUEADA:
                motivo = f"A partida ranqueada precisa de pelo menos {MIN_JOGADORES_RANQUEADA} jogadores."
            if motivo:
                motivos[uid] = motivo
            else:
                elegiveis.append(uid)
        dados["liga"] = {"temporada": temporada["id"], "ato": indice, "inicio": now, "elegiveis": elegiveis, "motivos": motivos,
                         "herois": {uid: f.id for uid, f in fichas.items()}}

    def fechar_noite_sem_lock(self, dados: dict, *, grupo_id: str, script_id: str, resultado: str, sentados: list[str],
                              now: int) -> dict[str, dict]:
        """Fim da noite (vitória ou derrota) para quem continua sentado. Com menos de 2 na mesa, não conta.
        Chame com o lock e a transação abertos. Devolve {user_id: evento}."""
        noite = dados.get("liga") or {}
        if not noite or len(sentados) < MIN_JOGADORES_RANQUEADA:
            return {}
        eventos = {}
        chave = f"{script_id}:{noite['ato']}:{self._dia(now)}"
        for uid in sentados:
            if uid not in noite.get("elegiveis", []) or self.ja_valeu_hoje(uid, chave):
                continue
            ev = self.registrar_sem_lock(noite["temporada"], uid, resultado, origem="mesa", origem_id=f"mesa:{grupo_id}:{noite['ato']}",
                                         now=now, chave_dia=chave, personagem_id=(noite.get("herois") or {}).get(uid))
            if ev:
                eventos[uid] = ev
        return eventos

    def abandono_sem_lock(self, dados: dict, *, grupo_id: str, script_id: str, user_id: str, now: int) -> dict | None:
        noite = dados.get("liga") or {}
        if not noite or user_id not in noite.get("elegiveis", []):
            return None
        return self.registrar_sem_lock(noite["temporada"], user_id, "abandono", origem="mesa",
                                       origem_id=f"mesa:{grupo_id}:{noite['ato']}", now=now,
                                       chave_dia=f"{script_id}:{noite['ato']}:{self._dia(now)}",
                                       personagem_id=(noite.get("herois") or {}).get(user_id))

    def saguao(self, user_id: str, *, ranqueado: bool, campanha, sheet: dict | None) -> dict:
        """O que o saguão mostra: modo ligado, se a noite vale Fragmento para você e por quê."""
        temporada = self.temporada()
        motivo = ""
        if temporada is None:
            motivo = "A liga ainda não começou."
        elif ranqueado:
            motivo = motivo_sem_fragmento(sheet, campanha)
        return {"ligado": bool(ranqueado and temporada), "disponivel": temporada is not None,
                "valeParaVoce": bool(ranqueado and temporada and not motivo), "motivo": motivo}

    # ------------------------------------------------------------------ pós-partida (Fase 2)
    def tem_pendente(self, user_id: str) -> bool:
        with self.store._lock:
            return bool(self.db.execute("SELECT 1 FROM liga_partidas WHERE user_id = ? AND vista = 0 LIMIT 1", (user_id,)).fetchone())

    def pendentes(self, user_id: str, n: int = POS_PARTIDA_MAX) -> list[dict]:
        """As partidas que você ainda não viu, da mais antiga para a mais nova (no máximo as n últimas)."""
        with self.store._lock:
            rows = self.db.execute("SELECT * FROM liga_partidas WHERE user_id = ? AND vista = 0 ORDER BY em DESC, id DESC LIMIT ?",
                                   (user_id, n)).fetchall()
        saida = []
        for r in reversed(rows):
            ev = json.loads(r["evento_json"] or "{}")
            antes = ev.get("antes") or {"liga": r["liga_antes"], "divisao": r["divisao_antes"], "fragmentos": 0}
            depois = ev.get("depois") or {"liga": r["liga_depois"], "divisao": r["divisao_depois"], "fragmentos": 0}
            saida.append({"id": r["id"], "origem": r["origem"], "resultado": r["resultado"], "rotulo": RESULTADO_ROTULO[r["resultado"]],
                          "fragmentos": r["delta"], "escudo": r["escudo"], "subiu": ev.get("subiu"), "caiu": ev.get("caiu"),
                          "protecao": ev.get("protecao"), "antes": _degrau(antes), "depois": _degrau(depois), "em": r["em"]})
        return saida

    def marcar_vistas(self, user_id: str, ids: list[int] | None = None) -> int:
        """Marca como vistas as partidas mostradas e as mais antigas que elas (as que passaram do limite de cartões).
        Sem ids, marca todas. Só as suas; uma partida gravada depois da leitura continua pendente."""
        with self.store._lock, self.db:
            if ids is None:
                return self.db.execute("UPDATE liga_partidas SET vista = 1 WHERE user_id = ? AND vista = 0", (user_id,)).rowcount
            ids = [int(i) for i in ids][:50]
            if not ids:
                return 0
            return self.db.execute("UPDATE liga_partidas SET vista = 1 WHERE user_id = ? AND vista = 0 AND id <= ?",
                                   (user_id, max(ids))).rowcount

    # ------------------------------------------------------------------ leitura
    def jogadores(self, temporada_id: str) -> list[dict]:
        """Todos da temporada, já com o decaimento devido e a escada (posição absoluta)."""
        self.decair_todos(temporada_id)
        with self.store._lock:
            rows = self.db.execute(
                """SELECT j.*, u.username FROM liga_jogadores j JOIN users u ON u.id = j.user_id WHERE j.temporada_id = ?""",
                (temporada_id,)).fetchall()
        saida = []
        for r in rows:
            estado = {chave: int(r[coluna]) for coluna, chave in COLUNAS.items()}
            saida.append({"userId": r["user_id"], "usuario": r["username"], "estado": estado, "escada": motor.escada(estado)})
        return saida

    @staticmethod
    def ordenar(jogadores: list[dict]) -> list[dict]:
        """Escada desc; desempate: quem chegou primeiro, menos derrotas, mais vitórias, nome."""
        return sorted(jogadores, key=lambda j: (-j["escada"], j["estado"]["chegouEm"], j["estado"]["derrotas"],
                                                 -j["estado"]["vitorias"], j["usuario"].casefold()))

    @staticmethod
    def trono(ordenados: list[dict]) -> list[dict]:
        lendas = [j for j in ordenados if j["estado"]["liga"] >= motor.LENDAS and j["estado"]["fragmentos"] >= 1]
        return lendas[:motor.VAGAS_TRONO]

    def ultimas(self, user_id: str, temporada_id: str | None = None, n: int = ULTIMAS) -> list[dict]:
        sql = "SELECT * FROM liga_partidas WHERE user_id = ? AND origem != 'decaimento'"
        args: list = [user_id]
        if temporada_id:
            sql += " AND temporada_id = ?"
            args.append(temporada_id)
        with self.store._lock:
            rows = self.db.execute(sql + " ORDER BY em DESC, id DESC LIMIT ?", (*args, n)).fetchall()
        return [{"resultado": r["resultado"], "rotulo": RESULTADO_ROTULO[r["resultado"]], "fragmentos": r["delta"],
                 "escudo": r["escudo"], "origem": r["origem"], "em": r["em"]} for r in rows]


def _o_que_vale(evento: dict) -> str:
    """O que uma partida faria, em linguagem de tela: "+1 Fragmento e sobe para Recruta da Guilda II"."""
    n = int(evento["delta"])
    antes, depois = motor.nome_da_posicao(evento["antes"]), motor.nome_da_posicao(evento["depois"])
    if evento["resultado"] == "derrota" and n == 0:
        if evento.get("escudo") in ("usou", "usou_e_ganhou"):
            return "o escudo segura o Fragmento"
        if evento.get("protecao") == "recruta":
            return "o Recruta da Guilda não perde Fragmento"
        return "a chegada na liga protege o Fragmento"
    frase = ("+" if n > 0 else "−") + str(abs(n)) + (" Fragmento" if abs(n) == 1 else " Fragmentos")
    if depois != antes:
        frase += (" e sobe para " if n > 0 else " e cai para ") + depois
    return frase


def _evento_salvo(evento: dict) -> dict:
    """O que o pós-partida precisa do evento do motor (as divisões com os Fragmentos, subida, queda, proteção)."""
    chaves = ("liga", "divisao", "fragmentos")
    return {"subiu": evento.get("subiu"), "caiu": evento.get("caiu"), "protecao": evento.get("protecao"),
            "antes": {k: int((evento.get("antes") or {}).get(k, 0)) for k in chaves},
            "depois": {k: int((evento.get("depois") or {}).get(k, 0)) for k in chaves}}


def _degrau(pos: dict) -> dict:
    """Uma divisão em linguagem de tela: liga, nome, Fragmentos e o tamanho da barra (None nas Lendas Vivas)."""
    liga = int(pos.get("liga", 0))
    return {"liga": motor.LIGAS[liga][0], "ligaNome": motor.LIGAS[liga][1], "posicaoNome": motor.nome_da_posicao(pos),
            "fragmentos": int(pos.get("fragmentos", 0)), "fragmentosPorDivisao": motor.por_divisao(liga) or None}


def cartao(estado: dict[str, Any], *, no_trono: bool) -> dict:
    """O estado do jogador em linguagem de tela (liga, divisão, barra, escudos)."""
    liga = int(estado["liga"])
    lid, nome, por_div = motor.LIGAS[liga]
    return {
        "liga": lid, "ligaNome": nome, "divisao": motor.DIVISOES[int(estado["divisao"])] if liga < motor.LENDAS else None,
        "posicaoNome": motor.TRONO[1] if no_trono else motor.nome_da_posicao(estado),
        "trono": no_trono, "fragmentos": int(estado["fragmentos"]), "fragmentosPorDivisao": por_div or None,
        "faltam": motor.faltam(estado), "proximaPosicao": motor.proxima_posicao(estado),
        "totalTemporada": int(estado["total"]), "escada": motor.escada(estado),
        "vitorias": int(estado["vitorias"]), "derrotas": int(estado["derrotas"]), "abandonos": int(estado["abandonos"]),
        "escudos": int(estado["escudos"]), "maxEscudos": motor.MAX_ESCUDOS,
        "proximoEscudo": {"partidas": int(estado["barraEscudo"]), "de": motor.PARTIDAS_POR_ESCUDO},
        "recrutaProtegido": liga == motor.RECRUTA,
    }
