"""Campanha em grupo: 2 a 6 heróis na mesma história, jogando juntos na call.

Ritmo (decisão do jogo): a cada rodada, todos escrevem a ação e marcam "pronto". Quando o último
fica pronto (ou o anfitrião manda narrar com quem já está pronto), o motor resolve a ação de cada
herói, na ordem dos assentos, com as rolagens de cada um, e o mestre narra a rodada inteira.

- As histórias são exclusivas do modo (app/grupo_historias.py).
- Mundo compartilhado (lugar, NPCs, inimigos, marcos) e vida/energia/condições de cada herói em
  ``mundo["grupo"]["herois"][userId]``. Para resolver a ação de um herói, o motor recebe a visão
  dele (mundo + os números dele) e devolve; o resto volta para o mundo comum.
- Cada ação pronta gasta 1 turno da cota de quem a enviou (devolvido se a rodada falhar ou se a
  pessoa desmarcar o pronto antes da narração).
- A mesa de dados de cada rolagem leva o visual de quem rolou (cosméticos da conta dele).
- A tela consulta a mesa a cada poucos segundos (sem SSE), como os duelos.
"""

from __future__ import annotations

import json
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse

from app.engine.resolve import format_locked, parse_intent, resolve_action
from app.engine.sheet import grant_xp, recompute_pe
from app.engine.world import apply_satchel
from app.engine.equipment import grant_starting_kit
from app.grupo_historias import historia_por_id, historias_publicas
from app.llm import NarratorUnavailable, log_narrator_failure, player_failure_text
from app.mesa_cosmeticos import equipada as mesa_equipada
from app.plans import daily_limit, day_key, effective_plan, llm_route
from app.story import (apply_engine_updates, apply_patch, format_sheet, format_world, moralizes, parse_narration,
                       strip_moralizing, validate_narrator_patch)
from app.wallet import pagar_recompensa

MIN_JOGADORES, MAX_JOGADORES = 2, 6
CONVITE_SEGUNDOS = 48 * 3600
# Números de cada herói: ficam fora do mundo comum.
VITAIS = ("vida", "vidaMax", "vidaTemp", "dadosVida", "pe", "peMax", "energia", "energiaMax", "exaustao", "condicoes",
          "condicaoRodadas", "morte", "morto", "causaMorte", "inventario", "equipados", "formas", "zona", "runas",
          "kitInicial", "maiorUsada", "descansoCurto", "elixir", "membroTravado")

SCHEMA = """
CREATE TABLE IF NOT EXISTS grupos (
    id TEXT PRIMARY KEY,
    host_user_id TEXT NOT NULL REFERENCES users(id),
    script_id TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('lobby', 'ativo', 'encerrado', 'cancelado')),
    round INTEGER NOT NULL DEFAULT 0,
    world_json TEXT NOT NULL DEFAULT '{}',
    rolagens_json TEXT NOT NULL DEFAULT '[]',
    resultado TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS grupo_membros (
    grupo_id TEXT NOT NULL REFERENCES grupos(id),
    user_id TEXT NOT NULL REFERENCES users(id),
    seat INTEGER NOT NULL CHECK (seat BETWEEN 0 AND 5),
    character_id TEXT,
    state TEXT NOT NULL CHECK (state IN ('convidado', 'aceito', 'recusado', 'saiu')),
    invited_at INTEGER NOT NULL,
    PRIMARY KEY (grupo_id, user_id),
    UNIQUE (grupo_id, seat)
);
CREATE TABLE IF NOT EXISTS grupo_acoes (
    grupo_id TEXT NOT NULL REFERENCES grupos(id),
    round INTEGER NOT NULL,
    user_id TEXT NOT NULL,
    texto TEXT NOT NULL DEFAULT '',
    pronto INTEGER NOT NULL DEFAULT 0,
    turno_dia TEXT NOT NULL DEFAULT '',
    updated_at INTEGER NOT NULL,
    PRIMARY KEY (grupo_id, round, user_id)
);
CREATE TABLE IF NOT EXISTS grupo_mensagens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    grupo_id TEXT NOT NULL REFERENCES grupos(id),
    round INTEGER NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('jogador', 'narrador', 'sistema')),
    user_id TEXT,
    content TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS grupo_membros_user ON grupo_membros(user_id, state);
CREATE INDEX IF NOT EXISTS grupo_mensagens_grupo ON grupo_mensagens(grupo_id, id);
"""

GRUPO_NOTA = """
MESA EM GRUPO
- Há vários protagonistas: o GRUPO listado abaixo, cada um com o nome da própria ficha. Narre a rodada inteira: a ação de cada herói, na ordem dada, com o RESULTADO_TRAVADO de cada um, e o que a cena faz em resposta.
- Chame cada herói pelo nome. Não decida o que nenhum deles faz depois; termine com a cena aberta para a próxima rodada do grupo.
- Heróis podem se ajudar, discordar e agir em lugares diferentes da mesma cena. Respeite o que cada um declarou.
- No <estado>, "beat" resume a rodada com os nomes. "local" só muda se o grupo (ou quem declarou) se moveu.
- Prosa de 2 a 5 parágrafos curtos, ritmo de mesa ao vivo.
"""


class GrupoErro(Exception):
    def __init__(self, status: int, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.status, self.codigo, self.mensagem = status, codigo, mensagem


def _visao(mundo: dict, heroi: dict) -> dict:
    """O mundo como o motor vê para um herói: o comum mais os números dele."""
    v = json.loads(json.dumps({k: val for k, val in mundo.items() if k != "grupo"}))
    v.update(json.loads(json.dumps(heroi)))
    return v


def _devolver(mundo: dict, heroi_id: str, resolvido: dict) -> None:
    """Depois da ação: os números voltam para o herói, o resto (inimigos, marcos, objetos) para o mundo comum."""
    grupo = mundo["grupo"]
    grupo["herois"][heroi_id] = {k: resolvido[k] for k in VITAIS if k in resolvido}
    for k, val in resolvido.items():
        if k not in VITAIS and k != "grupo":
            mundo[k] = val


class GrupoService:
    def __init__(self, store, narrator, settings, now):
        self.store, self.narrator, self.settings, self.now = store, narrator, settings, now
        self.db = store._db
        self._ocupado: set[str] = set()
        with store._lock:
            self.db.executescript(SCHEMA)
            self.db.commit()

    # ------------------------------------------------------------------ leitura
    def _rows(self, sql: str, params=()) -> list:
        with self.store._lock:
            return self.db.execute(sql, params).fetchall()

    def _grupo(self, grupo_id: str):
        rows = self._rows("SELECT * FROM grupos WHERE id = ?", (grupo_id,))
        if not rows:
            raise GrupoErro(404, "nao_encontrado", "Mesa não encontrada.")
        return rows[0]

    def _membros(self, grupo_id: str) -> list:
        return self._rows("SELECT * FROM grupo_membros WHERE grupo_id = ? ORDER BY seat", (grupo_id,))

    def _membro(self, grupo_id: str, user_id: str):
        rows = self._rows("SELECT * FROM grupo_membros WHERE grupo_id = ? AND user_id = ?", (grupo_id, user_id))
        if not rows or rows[0]["state"] in {"recusado", "saiu"}:
            raise GrupoErro(404, "nao_encontrado", "Você não está nesta mesa.")
        return rows[0]

    def _usuario(self, user_id: str):
        rows = self._rows("SELECT * FROM users WHERE id = ?", (user_id,))
        return self.store._user_from(rows[0]) if rows else None

    def _personagem(self, user_id: str, character_id: str):
        ficha = self.store.get_character(user_id, str(character_id or ""))
        if ficha is None:
            raise GrupoErro(404, "personagem", "Escolha um dos seus personagens.")
        return ficha

    def _mensagem(self, grupo_id: str, rodada: int, role: str, user_id: str | None, texto: str, now: int) -> None:
        self.db.execute("INSERT INTO grupo_mensagens (grupo_id, round, role, user_id, content, created_at) VALUES (?,?,?,?,?,?)",
                        (grupo_id, rodada, role, user_id, texto, now))

    def _expirar(self, grupo_id: str) -> None:
        limite = self.now() - CONVITE_SEGUNDOS
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_membros SET state = 'recusado' WHERE grupo_id = ? AND state = 'convidado' AND invited_at < ?",
                            (grupo_id, limite))

    # ------------------------------------------------------------------ criar e convidar
    def historias(self) -> list[dict]:
        return historias_publicas()

    def criar(self, user, historia_id: str, character_id: str, convidados: list[str]) -> dict:
        historia = historia_por_id(historia_id)
        if historia is None:
            raise GrupoErro(404, "historia", "História de campanha desconhecida.")
        self._personagem(user.id, character_id)
        nomes = []
        for nome in convidados or []:
            nome = " ".join(str(nome or "").split())
            if nome and nome.casefold() not in {n.casefold() for n in nomes} and nome.casefold() != user.username.casefold():
                nomes.append(nome)
        if len(nomes) > MAX_JOGADORES - 1:
            raise GrupoErro(400, "lotada", f"Uma mesa tem até {MAX_JOGADORES} jogadores.")
        alvos = []
        for nome in nomes:
            alvo = self.store.user_by_username(nome)
            if alvo is None:
                raise GrupoErro(404, "usuario", f"Não achei o jogador {nome}.")
            alvos.append(alvo)
        now = self.now()
        gid = str(uuid.uuid4())
        with self.store._lock, self.db:
            self.db.execute("INSERT INTO grupos (id, host_user_id, script_id, state, created_at, updated_at) VALUES (?,?,?,?,?,?)",
                            (gid, user.id, historia.id, "lobby", now, now))
            self.db.execute("INSERT INTO grupo_membros (grupo_id, user_id, seat, character_id, state, invited_at) VALUES (?,?,?,?,?,?)",
                            (gid, user.id, 0, str(character_id), "aceito", now))
            for i, alvo in enumerate(alvos, start=1):
                self.db.execute("INSERT INTO grupo_membros (grupo_id, user_id, seat, state, invited_at) VALUES (?,?,?,?,?)",
                                (gid, alvo.id, i, "convidado", now))
        return self.ver(user, gid)

    def convidar(self, user, grupo_id: str, nome: str) -> dict:
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só quem abriu a mesa convida.")
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", "A campanha já começou.")
        alvo = self.store.user_by_username(" ".join(str(nome or "").split()))
        if alvo is None:
            raise GrupoErro(404, "usuario", "Jogador não encontrado.")
        membros = self._membros(grupo_id)
        ativos = [m for m in membros if m["state"] in {"convidado", "aceito"}]
        if any(m["user_id"] == alvo.id for m in ativos):
            raise GrupoErro(409, "ja_na_mesa", "Esse jogador já está na mesa.")
        if len(ativos) >= MAX_JOGADORES:
            raise GrupoErro(400, "lotada", f"Uma mesa tem até {MAX_JOGADORES} jogadores.")
        livres = sorted(set(range(MAX_JOGADORES)) - {m["seat"] for m in ativos})
        with self.store._lock, self.db:
            self.db.execute("DELETE FROM grupo_membros WHERE grupo_id = ? AND user_id = ?", (grupo_id, alvo.id))
            self.db.execute("DELETE FROM grupo_membros WHERE grupo_id = ? AND seat = ? AND state IN ('recusado', 'saiu')",
                            (grupo_id, livres[0]))
            self.db.execute("INSERT INTO grupo_membros (grupo_id, user_id, seat, state, invited_at) VALUES (?,?,?,?,?)",
                            (grupo_id, alvo.id, livres[0], "convidado", self.now()))
        return self.ver(user, grupo_id)

    def aceitar(self, user, grupo_id: str, character_id: str) -> dict:
        self._expirar(grupo_id)
        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", "A campanha já começou.")
        if membro["state"] != "convidado":
            raise GrupoErro(409, "estado", "Você já está nesta mesa.")
        self._personagem(user.id, character_id)
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_membros SET state = 'aceito', character_id = ? WHERE grupo_id = ? AND user_id = ?",
                            (str(character_id), grupo_id, user.id))
        return self.ver(user, grupo_id)

    def sair(self, user, grupo_id: str) -> dict:
        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        now = self.now()
        with self.store._lock, self.db:
            if grupo["host_user_id"] == user.id and grupo["state"] == "lobby":
                self.db.execute("UPDATE grupos SET state = 'cancelado', updated_at = ? WHERE id = ?", (now, grupo_id))
            else:
                novo = "recusado" if membro["state"] == "convidado" else "saiu"
                self.db.execute("UPDATE grupo_membros SET state = ? WHERE grupo_id = ? AND user_id = ?", (novo, grupo_id, user.id))
                if grupo["state"] == "ativo":
                    self._mensagem(grupo_id, grupo["round"], "sistema", None, f"{user.username} deixou a mesa.", now)
        # A cota de quem saiu com ação pronta volta.
        for acao in self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ? AND pronto = 1",
                               (grupo_id, grupo["round"], user.id)):
            self.store.refund_turn(user.id, acao["turno_dia"])
        return {"ok": True}

    # ------------------------------------------------------------------ começar
    async def iniciar(self, user, grupo_id: str) -> dict:
        self._expirar(grupo_id)
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só quem abriu a mesa começa a campanha.")
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", "A campanha já começou.")
        aceitos = [m for m in self._membros(grupo_id) if m["state"] == "aceito"]
        if len(aceitos) < MIN_JOGADORES:
            raise GrupoErro(400, "poucos", f"Precisa de pelo menos {MIN_JOGADORES} jogadores que aceitaram.")
        historia = historia_por_id(grupo["script_id"])
        fichas = {m["user_id"]: self._personagem(m["user_id"], m["character_id"]) for m in aceitos}
        anfitriao = fichas[user.id]
        from app.narrator import new_saga_world

        mundo = new_saga_world(anfitriao, historia)
        for k in VITAIS:
            mundo.pop(k, None)
        # O inimigo final cresce com o grupo (2 heróis = 1,5x; 6 heróis = 3,5x).
        for inimigo in mundo.get("inimigos") or []:
            vida = int(inimigo.get("vida") or 1) * (len(aceitos) + 1) // 2
            inimigo["vida"] = inimigo["vidaMax"] = max(int(inimigo.get("vida") or 1), vida)
        herois = {}
        for m in aceitos:
            ficha = fichas[m["user_id"]]
            from app.engine.resolve import fresh_world

            proprio = fresh_world(ficha, historia.place, historia.objective)
            apply_satchel(proprio, ficha.satchel)
            grant_starting_kit(proprio, str((ficha.sheet or {}).get("classeId") or ""), ficha.attributes)
            herois[m["user_id"]] = {k: proprio[k] for k in VITAIS if k in proprio}
        mundo["grupo"] = {"herois": herois, "ordem": [m["user_id"] for m in aceitos]}
        now = self.now()
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET state = 'ativo', round = 1, world_json = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(mundo, ensure_ascii=False), now, grupo_id))
            self.db.execute("UPDATE grupo_membros SET state = 'recusado' WHERE grupo_id = ? AND state = 'convidado'", (grupo_id,))
            self._mensagem(grupo_id, 1, "sistema", None,
                           "A campanha começou: " + ", ".join(f.name for f in fichas.values()) + ".", now)
        try:
            await self._narrar(grupo_id, abertura=True)
        except GrupoErro:
            pass  # sem a abertura, a mesa segue: a primeira rodada abre a cena
        return self.ver(user, grupo_id)

    # ------------------------------------------------------------------ rodada
    async def acao(self, user, grupo_id: str, texto: str, pronto: bool) -> dict:
        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "ativo" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", "Esta mesa não está em jogo.")
        if grupo_id in self._ocupado:
            raise GrupoErro(429, "ocupado", "O mestre está narrando a rodada. Espere um instante.")
        texto = " ".join(str(texto or "").split())
        if len(texto) > 1500:
            raise GrupoErro(400, "acao_longa", "A ação pode ter até 1500 caracteres.")
        if pronto and not texto:
            raise GrupoErro(400, "acao_vazia", "Escreva o que seu personagem faz antes de marcar pronto.")
        rodada = int(grupo["round"])
        atual = self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ?", (grupo_id, rodada, user.id))
        ja_pronto = bool(atual and atual[0]["pronto"])
        now = self.now()
        dia = atual[0]["turno_dia"] if ja_pronto else ""
        if pronto and not ja_pronto:
            recusa = await self.narrator.moderator.check(texto, "input")
            if recusa:
                raise GrupoErro(400, "moderacao", recusa)
            plano = effective_plan(user.plan, user.trial_ends_at, now, user.pro_ate)
            dia = day_key(now, self.settings.day_offset_hours)
            permitido, _usados = self.store.consume_turn(user.id, dia, daily_limit(plano, self.settings))
            if not permitido:
                raise GrupoErro(402, "cota", "Seus turnos de hoje acabaram. Eles voltam no próximo reset.")
        if not pronto and ja_pronto:
            self.store.refund_turn(user.id, dia)
            dia = ""
        with self.store._lock, self.db:
            self.db.execute(
                """INSERT INTO grupo_acoes (grupo_id, round, user_id, texto, pronto, turno_dia, updated_at) VALUES (?,?,?,?,?,?,?)
                   ON CONFLICT(grupo_id, round, user_id) DO UPDATE SET texto = excluded.texto, pronto = excluded.pronto,
                   turno_dia = excluded.turno_dia, updated_at = excluded.updated_at""",
                (grupo_id, rodada, user.id, texto, 1 if pronto else 0, dia, now))
        if pronto and self._todos_prontos(grupo_id, rodada):
            await self._narrar(grupo_id)
        return self.ver(user, grupo_id)

    async def narrar_agora(self, user, grupo_id: str) -> dict:
        """O anfitrião narra com quem já está pronto (alguém saiu da call ou demorou)."""
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só o anfitrião pode narrar antes de todos ficarem prontos.")
        prontos = self._rows("SELECT 1 FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1", (grupo_id, grupo["round"]))
        if not prontos:
            raise GrupoErro(400, "ninguem_pronto", "Ninguém marcou pronto nesta rodada.")
        await self._narrar(grupo_id)
        return self.ver(user, grupo_id)

    def _todos_prontos(self, grupo_id: str, rodada: int) -> bool:
        mundo = json.loads(self._grupo(grupo_id)["world_json"])
        de_pe = [uid for uid in self._jogando(grupo_id) if int((mundo["grupo"]["herois"].get(uid) or {}).get("vida") or 0) > 0]
        prontos = {r["user_id"] for r in self._rows("SELECT user_id FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1",
                                                     (grupo_id, rodada))}
        return bool(de_pe) and all(uid in prontos for uid in de_pe)

    def _jogando(self, grupo_id: str) -> list[str]:
        return [m["user_id"] for m in self._membros(grupo_id) if m["state"] == "aceito"]

    async def _narrar(self, grupo_id: str, abertura: bool = False) -> None:
        if grupo_id in self._ocupado:
            return
        self._ocupado.add(grupo_id)
        grupo = self._grupo(grupo_id)
        rodada = int(grupo["round"])
        acoes = [] if abertura else self._rows(
            "SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1", (grupo_id, rodada))
        salvo = False
        try:
            historia = historia_por_id(grupo["script_id"])
            mundo = json.loads(grupo["world_json"])
            membros = {m["user_id"]: m for m in self._membros(grupo_id) if m["state"] == "aceito"}
            fichas = {uid: self._personagem(uid, m["character_id"]) for uid, m in membros.items()}
            por_assento = sorted(acoes, key=lambda a: membros.get(a["user_id"], {"seat": 9})["seat"])
            now = self.now()
            rota = "free"
            if por_assento:
                dono = self._usuario(por_assento[0]["user_id"])
                if dono:
                    rota = llm_route(effective_plan(dono.plan, dono.trial_ends_at, now, dono.pro_ate))
            rolagens, travados = [], []
            async with self.narrator.gate:
                for i, acao in enumerate(por_assento):
                    uid = acao["user_id"]
                    ficha = fichas.get(uid)
                    heroi = mundo["grupo"]["herois"].get(uid)
                    if ficha is None or heroi is None:
                        continue
                    visao = _visao(mundo, heroi)
                    arbitro = [
                        {"role": "system", "content": _prompt_arbitro()},
                        {"role": "user", "content": format_sheet(ficha) + "\n\n" + format_world(visao) + "\n\nAÇÃO\n" + acao["texto"]},
                    ]
                    bruto, *_ = await self.narrator._gather(rota, arbitro, expect="json", temperature=0.2)
                    resolvido = resolve_action(character=ficha, world=visao, action=acao["texto"], intent=parse_intent(bruto),
                                               seed=f"{grupo_id}|{rodada}|{uid}", mode="missao", profile="normal",
                                               abertura=False, now=now)
                    _devolver(mundo, uid, resolvido["mundo"])
                    travados.append((ficha.name, acao["texto"], format_locked(resolvido)))
                    if resolvido.get("mesa"):
                        u = self._usuario(uid)
                        visual = mesa_equipada(self.store.user_prefs(uid), self.store.owned_cosmetics(uid)) if u else {}
                        rolagens.append({"id": f"{grupo_id}|{rodada}|{uid}", "userId": uid, "nome": ficha.name,
                                         "mesa": resolvido["mesa"], "visual": visual, "ordem": i})
                historico = self._rows("SELECT * FROM grupo_mensagens WHERE grupo_id = ? ORDER BY id DESC LIMIT 10", (grupo_id,))
                nomes = {uid: f.name for uid, f in fichas.items()}
                recente = "\n".join(
                    (f"{nomes.get(m['user_id'], 'Jogador')}: " if m["role"] == "jogador" else ("Narrador: " if m["role"] == "narrador" else "Sistema: "))
                    + m["content"] for m in reversed(historico))
                grupo_txt = "\n".join(
                    f"- {f.name} ({f.archetype or (f.sheet or {}).get('classeId', '')}): vida {mundo['grupo']['herois'][uid].get('vida')}/"
                    f"{mundo['grupo']['herois'][uid].get('vidaMax')}" for uid, f in fichas.items() if uid in mundo["grupo"]["herois"])
                roteiro = (f"ROTEIRO: {historia.title} ({historia.place})\nObjetivo: {historia.objective}\n"
                           + "\n".join(f"{n}. {b}" for n, b in enumerate(historia.beats, 1)))
                if abertura:
                    pedido = f"<abertura>\n{historia.abertura}\n</abertura>"
                else:
                    pedido = "\n\n".join(f"<acao_do_jogador heroi=\"{nome}\">\n{texto}\n</acao_do_jogador>\n{trava}"
                                         for nome, texto, trava in travados)
                narracao = [
                    {"role": "system", "content": _prompt_narrador() + GRUPO_NOTA},
                    {"role": "user", "content": (f"{roteiro}\n\nGRUPO\n{grupo_txt}\n\nMUNDO\n{format_world({k: v for k, v in mundo.items() if k != 'grupo'})}"
                                                 f"\n\nÚltimos acontecimentos:\n{recente or '(início)'}\n\nRODADA {rodada}\n{pedido}")},
                ]
                bruto, *_ = await self.narrator._gather(rota, narracao, expect="prose")
            parsed = parse_narration(bruto)
            texto = parsed.narrative.strip()
            if moralizes(texto):
                texto = strip_moralizing(texto)
            if not texto:
                raise GrupoErro(503, "narrador", "O mestre não devolveu a cena. Nada foi gravado; tentem de novo.")
            recusa = await self.narrator.moderator.check(texto, "output")
            if recusa is not None:
                texto = "A cena se fecha antes de mostrar isso. Tentem outra ação."
            linhas_motor = []
            for nome, _t, trava in travados:
                linhas_motor.extend(line for line in trava.splitlines() if line.startswith(("Rolagem", "Ataque", "Dano", "Teste")))
            acoes_txt = " ".join(a["texto"] for a in por_assento)
            patch, updates = validate_narrator_patch(mundo, parsed.patch if recusa is None else {}, acoes_txt, abertura=abertura)
            protegido = {k: mundo[k] for k in ("inimigos", "progressoConclusao", "marcosConclusao", "marcosConclusaoRequeridos",
                                                "roteiroId", "recompensaElegivel", "grupo") if k in mundo}
            mundo = apply_patch(mundo, patch)
            mundo.update(protegido)
            apply_engine_updates(mundo, updates)
            mundo["lugar"] = mundo.get("lugar") or historia.place
            terminou = mundo.get("objetivoStatus") == "concluida" and mundo.get("recompensaElegivel")
            caidos = all(int(h.get("vida") or 0) <= 0 for h in mundo["grupo"]["herois"].values())
            with self.store._lock, self.db:
                atual = self.db.execute("SELECT state, round FROM grupos WHERE id = ?", (grupo_id,)).fetchone()
                if atual["state"] != "ativo" or int(atual["round"]) != rodada:
                    raise GrupoErro(409, "rodada", "A mesa mudou enquanto a rodada era narrada.")
                for acao in por_assento:
                    self._mensagem(grupo_id, rodada, "jogador", acao["user_id"], acao["texto"], now)
                self._mensagem(grupo_id, rodada, "narrador", None, texto, now)
                estado, resultado = "ativo", ""
                if terminou:
                    estado, resultado = "encerrado", "vitoria"
                    self._mensagem(grupo_id, rodada, "sistema", None, "Campanha concluída! Cada herói recebe XP e Runas.", now)
                elif caidos:
                    estado, resultado = "encerrado", "derrota"
                    self._mensagem(grupo_id, rodada, "sistema", None, "Todos os heróis caíram. Fim da campanha.", now)
                self.db.execute(
                    "UPDATE grupos SET world_json = ?, rolagens_json = ?, round = ?, state = ?, resultado = ?, updated_at = ? WHERE id = ?",
                    (json.dumps(mundo, ensure_ascii=False), json.dumps(rolagens, ensure_ascii=False),
                     rodada if abertura else rodada + 1, estado, resultado, now, grupo_id))
            salvo = True
            if terminou:
                self._recompensar(grupo_id, fichas, now)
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

    def _recompensar(self, grupo_id: str, fichas: dict, now: int) -> None:
        """XP na ficha e Runas/Diamantes na carteira de cada herói, uma vez por mesa (chaves idempotentes)."""
        for uid, ficha in fichas.items():
            ficha.sheet = recompute_pe(grant_xp(ficha.sheet or {}, 300, ficha.attributes["vigor"]), ficha.attributes)
            self.store.update_character_sheet(ficha)
            pagar_recompensa(self.store, character_id=ficha.id, user_id=uid, tipo="missao", missao_id=f"grupo:{grupo_id}:{uid}", now=now)

    # ------------------------------------------------------------------ o que a tela vê
    def listar(self, user) -> dict:
        rows = self._rows(
            """SELECT g.* FROM grupos g JOIN grupo_membros m ON m.grupo_id = g.id
               WHERE m.user_id = ? AND m.state IN ('convidado', 'aceito') AND g.state IN ('lobby', 'ativo', 'encerrado')
               ORDER BY g.updated_at DESC LIMIT 20""", (user.id,))
        return {"mesas": [self._resumo(user, r) for r in rows], "historias": self.historias(),
                "discordUrl": self.settings.discord_url or None}

    def _resumo(self, user, grupo) -> dict:
        membros = self._membros(grupo["id"])
        historia = historia_por_id(grupo["script_id"])
        eu = next((m for m in membros if m["user_id"] == user.id), None)
        nomes = {r["id"]: r["username"] for r in self._rows(
            f"SELECT id, username FROM users WHERE id IN ({','.join('?' * len(membros))})", [m["user_id"] for m in membros])} if membros else {}
        pronto = self._rows("SELECT 1 FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ? AND pronto = 1",
                            (grupo["id"], grupo["round"], user.id))
        return {
            "id": grupo["id"], "titulo": historia.title if historia else grupo["script_id"], "estado": grupo["state"],
            "rodada": grupo["round"], "resultado": grupo["resultado"], "anfitriao": grupo["host_user_id"] == user.id,
            "anfitriaoNome": nomes.get(grupo["host_user_id"], ""), "meuEstado": eu["state"] if eu else "",
            "suaVez": grupo["state"] == "ativo" and not pronto,
            "jogadores": [{"usuario": nomes.get(m["user_id"], ""), "estado": m["state"]} for m in membros if m["state"] in {"convidado", "aceito"}],
        }

    def ver(self, user, grupo_id: str) -> dict:
        self._expirar(grupo_id)
        grupo = self._grupo(grupo_id)
        self._membro(grupo_id, user.id)
        mundo = json.loads(grupo["world_json"] or "{}")
        herois = (mundo.get("grupo") or {}).get("herois") or {}
        rodada = int(grupo["round"])
        acoes = {a["user_id"]: a for a in self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ?", (grupo_id, rodada))}
        jogadores = []
        for m in self._membros(grupo_id):
            if m["state"] not in {"convidado", "aceito"}:
                continue
            u = self._usuario(m["user_id"])
            ficha = self.store.get_character(m["user_id"], m["character_id"]) if m["character_id"] else None
            h = herois.get(m["user_id"]) or {}
            jogadores.append({
                "assento": m["seat"], "usuario": u.username if u else "", "voce": m["user_id"] == user.id, "estado": m["state"],
                "nome": ficha.name if ficha else "", "classe": (ficha.sheet or {}).get("classe") if ficha else "",
                "retrato": (ficha.sheet or {}).get("retrato") if ficha else None,
                "vida": h.get("vida"), "vidaMax": h.get("vidaMax"), "pe": h.get("pe"), "peMax": h.get("peMax"),
                "pronto": bool(acoes.get(m["user_id"]) and acoes[m["user_id"]]["pronto"]),
                "anfitriao": m["user_id"] == grupo["host_user_id"],
                # Selo de pronto de cada um: os outros veem o lacre que a pessoa escolheu.
                "selo": mesa_equipada(self.store.user_prefs(m["user_id"]), self.store.owned_cosmetics(m["user_id"])).get("selo", "padrao"),
            })
        nomes = {}
        for m in self._membros(grupo_id):
            ficha = self.store.get_character(m["user_id"], m["character_id"]) if m["character_id"] else None
            nomes[m["user_id"]] = ficha.name if ficha else ""
        mensagens = [{"id": r["id"], "rodada": r["round"], "papel": r["role"], "nome": nomes.get(r["user_id"] or "", ""),
                      "texto": r["content"]}
                     for r in self._rows("SELECT * FROM grupo_mensagens WHERE grupo_id = ? ORDER BY id DESC LIMIT 60", (grupo_id,))][::-1]
        minha = acoes.get(user.id)
        progresso = mundo.get("progressoConclusao") or {}
        marcos = [{"rotulo": m.get("rotulo"), "feito": bool(progresso.get(m.get("id")))} for m in mundo.get("marcosConclusao") or []]
        return {
            **self._resumo(user, grupo),
            "lugar": mundo.get("local") or mundo.get("lugar") or "",
            "objetivo": mundo.get("objetivo") or "",
            "marcos": marcos,
            "jogadores": jogadores,
            "minhaAcao": {"texto": minha["texto"] if minha else "", "pronto": bool(minha and minha["pronto"])},
            "narrando": grupo_id in self._ocupado,
            "mensagens": mensagens,
            "rolagens": json.loads(grupo["rolagens_json"] or "[]"),
            "discordUrl": self.settings.discord_url or None,
        }


def _prompt_arbitro() -> str:
    from app.narrator import ARBITER_PROMPT

    return ARBITER_PROMPT


def _prompt_narrador() -> str:
    from app.story import SYSTEM_PROMPT

    return SYSTEM_PROMPT


def instalar_rotas(app, servico: GrupoService, *, authenticate, error, read_body) -> None:
    async def run(request: Request, fn):
        user = authenticate(request, servico.store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return await fn(user)
        except GrupoErro as exc:
            return error(exc.status, exc.codigo, exc.mensagem)

    @app.get("/api/grupos")
    async def grupos_lista(request: Request):
        async def fn(user):
            return servico.listar(user)
        return await run(request, fn)

    @app.post("/api/grupos")
    async def grupos_criar(request: Request):
        body = await read_body(request)

        async def fn(user):
            convidados = body.get("convidados") if isinstance(body.get("convidados"), list) else []
            return servico.criar(user, str(body.get("historiaId") or ""), str(body.get("personagemId") or ""), convidados)
        return await run(request, fn)

    @app.get("/api/grupos/{grupo_id}")
    async def grupos_ver(grupo_id: str, request: Request):
        async def fn(user):
            return servico.ver(user, grupo_id)
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/convidar")
    async def grupos_convidar(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.convidar(user, grupo_id, str(body.get("usuario") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/aceitar")
    async def grupos_aceitar(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.aceitar(user, grupo_id, str(body.get("personagemId") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/sair")
    async def grupos_sair(grupo_id: str, request: Request):
        async def fn(user):
            return servico.sair(user, grupo_id)
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/iniciar")
    async def grupos_iniciar(grupo_id: str, request: Request):
        async def fn(user):
            return await servico.iniciar(user, grupo_id)
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/acao")
    async def grupos_acao(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return await servico.acao(user, grupo_id, str(body.get("texto") or ""), bool(body.get("pronto")))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/narrar")
    async def grupos_narrar(grupo_id: str, request: Request):
        async def fn(user):
            return await servico.narrar_agora(user, grupo_id)
        return await run(request, fn)
