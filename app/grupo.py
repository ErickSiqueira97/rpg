"""Campanha em grupo: 2 a 6 heróis na mesma história, jogando juntos na call.

Ritmo (decisão do jogo): a cada rodada, todos escrevem a ação e marcam "pronto". Quando o último
fica pronto (ou o anfitrião manda narrar com quem já está pronto), o motor resolve a ação de cada
herói, na ordem dos assentos, com as rolagens de cada um, e o mestre narra a rodada inteira.

- As histórias são exclusivas do modo (app/grupo_historias.py) e podem ter vários ATOS (noites):
  ao concluir um ato, a mesma mesa passa ao próximo com os mesmos heróis.
- FRENTES: num ato com frentes, cada herói está num lugar (cais, salinas, torre...) na mesma rodada.
  O motor resolve cada ação com a visão daquele lugar (só os inimigos daquela frente) e o mestre
  narra em cortes, frente por frente.
- ECOS: na Grande Contenção, os mortos que cada herói derrubou nas próprias histórias (memória
  ECHO: escolhas "matar" confirmadas) voltam como inimigos; perdoar ou provocar cada Eco vale
  para os atos seguintes (perdoados ajudam, provocados atrapalham).
- INVOCADOR: um inimigo final pode chamar um reforço por rodada até cair (o sino).
- Mundo compartilhado e números de cada herói em ``mundo["grupo"]["herois"][userId]``.
- Cada ação pronta gasta 1 turno da cota de quem a enviou (devolvido se a rodada falhar ou se a
  pessoa desmarcar o pronto antes da narração).
- A mesa de dados de cada rolagem leva o visual de quem rolou (cosméticos da conta dele).
- A tela consulta a mesa a cada poucos segundos (sem SSE), como os duelos.
"""

from __future__ import annotations

import json
import secrets
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import Request
from fastapi.responses import JSONResponse

from app.engine.equipment import grant_starting_kit
from app.engine.resolve import format_locked, fresh_world, parse_intent, resolve_action
from app.engine.sheet import grant_xp, recompute_pe
from app.engine.world import apply_satchel
from app.grupo_historias import CampanhaGrupo, historia_por_id, historias_publicas
from app.items import item_por_id
from app.limite_ia import limite_do_jogador, mensagem_limite
from app.gate import GateFull, GateTimeout
from app.llm import (USO_DO_TURNO, NarratorUnavailable, log_narrator_failure, mensagem_ocupado, player_failure_text,
                     resumo_da_ia)
from app.mesa_cosmeticos import equipada as mesa_equipada
from app.plans import daily_limit, day_key, effective_plan, llm_route
from app.story import (apply_engine_updates, apply_patch, format_sheet, format_world, moralizes, parse_narration,
                       repete_abertura, strip_moralizing, validate_narrator_patch, progresso_do_turno)
from app.wallet import pagar_recompensa

MIN_JOGADORES, MAX_JOGADORES = 2, 6
CONVITE_SEGUNDOS = 48 * 3600
MAX_MESAS_ABERTAS = 3  # mesas em lobby que uma conta pode ter abertas ao mesmo tempo
# Mesma resposta para nome inexistente e para quem não pode ser convidado: não revela se a conta existe.
CONVITE_NEUTRO = "Não deu para convidar {nome}. Confira o nome exato do jogador."
MAX_INVOCADOS = 5
# O que o sino da Grande Contenção chama a cada rodada (modelo padrão de AtoGrupo.invocado).
_INVOCADO_SINO = {"nome": "Eco chamado pelo sino", "vida": 8, "ca": 12, "ataque": 3, "dado": 6, "danoMod": 1,
                  "tipoDano": "necrotico", "eco": True, "anuncio": "O sino toca: um Eco se levanta {onde}.",
                  "chamada": "um Eco"}
# Saguão (a mesa em lobby): sala parada fecha sozinha; código de convite para mandar no WhatsApp; chat curto.
SALA_INATIVA_SEGUNDOS = 30 * 60
CAMPANHA_INATIVA_SEGUNDOS = 30 * 60  # campanha em jogo sem nenhuma ação por 30 min é encerrada (não fica "zumbi")
SALA_TOQUE_SEGUNDOS = 60  # quem está olhando a sala mantém ela aberta (no máximo 1 gravação por minuto)
CODIGO_SEGUNDOS = 24 * 3600
CODIGO_LETRAS = "ABCDEFGHJKLMNPQRSTUVWXYZ"  # sem I e O, que confundem com 1 e 0
CODIGO_TAMANHO = 6
CODIGO_TENTATIVAS, CODIGO_JANELA = 10, 600  # erros de código por conta a cada 10 min
CODIGO_NEUTRO = "Código inválido ou expirado. Peça um novo para quem abriu a sala."
CHAT_MAX, CHAT_POR_MINUTO, CHAT_GUARDAR = 300, 5, 50
# Aviso de convite na tela do amigo (contra spam): "Agora não" conta como recusa e a pessoa não recebe convite
# de ninguém por 5 min; "Recusar" segura um novo convite do mesmo anfitrião por 5 min. "Convidar de novo",
# para convite ainda não visto, no máximo 1 vez por minuto.
PAUSA_CONVITE_SEGUNDOS = 5 * 60
RECONVITE_SEGUNDOS = 60
# Números de cada herói: ficam fora do mundo comum ("local" é a frente onde ele está).
VITAIS = ("vida", "vidaMax", "vidaTemp", "dadosVida", "pe", "peMax", "energia", "energiaMax", "exaustao", "condicoes",
          "condicaoRodadas", "condicaoSalvar", "condicaoFonte", "usos", "reacaoUsada", "morte", "morto", "causaMorte", "inventario", "equipados", "formas", "zona", "runas",
          "kitInicial", "maiorUsada", "descansoCurto", "elixir", "membroTravado", "local")
# Ecos de reserva para quem ainda não derrubou ninguém (personagem novo).
ECOS_RESERVA = (
    ("Contrabandista de Sal", "caiu no armazém alagado do cais"),
    ("Guardião do Farol de Véspera", "foi superado diante do farol"),
    ("Afogado sem nome", "morreu no naufrágio de anos atrás"),
    ("Caranguejo-Rei do Corvo-Marinho", "caiu no porão do Corvo-Marinho"),
)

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
CREATE TABLE IF NOT EXISTS grupo_chat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    grupo_id TEXT NOT NULL REFERENCES grupos(id),
    user_id TEXT,
    texto TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS grupo_chat_grupo ON grupo_chat(grupo_id, id);
CREATE INDEX IF NOT EXISTS grupo_membros_user ON grupo_membros(user_id, state);
CREATE TABLE IF NOT EXISTS grupo_pausas (
    de_user_id TEXT NOT NULL,
    para_user_id TEXT NOT NULL,
    ate INTEGER NOT NULL,
    motivo TEXT NOT NULL DEFAULT 'recusou',
    PRIMARY KEY (de_user_id, para_user_id)
);
CREATE INDEX IF NOT EXISTS grupo_mensagens_grupo ON grupo_mensagens(grupo_id, id);
"""

GRUPO_NOTA = """
MESA EM GRUPO
- Há vários protagonistas: o GRUPO listado abaixo, cada um com o nome da própria ficha. Narre a rodada inteira: a ação de cada herói, na ordem dada, com o RESULTADO_TRAVADO de cada um, e o que a cena faz em resposta.
- Chame cada herói pelo nome. Não decida o que nenhum deles faz depois; termine com a cena aberta para a próxima rodada do grupo.
- Heróis podem se ajudar, discordar e agir em lugares diferentes da mesma cena. Respeite o que cada um declarou.
- FRENTES: quando os heróis estão em frentes diferentes, narre em cortes, um parágrafo por frente ("No cais, ..."; "Enquanto isso, nas salinas, ..."). Quem está na mesma frente aparece junto. Inimigos de uma frente só agem nela.
- ECOS: são mortos que voltaram com a lembrança de como caíram. Um Eco só sabe o que viveu e a cena da própria queda. Quando um herói perdoa, provoca ou destrói um Eco, registre no <estado> "ecos": {"nome do Eco": "perdoado" | "provocado" | "destruido"}.
- No <estado>, "beat" resume a rodada com os nomes. Não mande "local": a frente de cada herói é escolha do jogador.
- Prosa de 2 a 5 parágrafos curtos, ritmo de mesa ao vivo.
"""


class GrupoErro(Exception):
    def __init__(self, status: int, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.status, self.codigo, self.mensagem = status, codigo, mensagem


def _copia(valor):
    return json.loads(json.dumps(valor))


def _visao(mundo: dict, heroi: dict) -> dict:
    """O mundo como o motor vê para um herói: o comum, os números dele e só os inimigos da frente dele."""
    v = _copia({k: val for k, val in mundo.items() if k != "grupo"})
    v.update(_copia(heroi))
    frente = heroi.get("local") or ""
    if (mundo.get("grupo") or {}).get("frentes"):
        v["inimigos"] = [i for i in v.get("inimigos") or [] if not i.get("frente") or i.get("frente") == frente]
        if frente:
            v["local"] = frente
    return v


def _devolver(mundo: dict, heroi_id: str, resolvido: dict, frente: str) -> None:
    """Depois da ação: os números voltam para o herói, os inimigos vistos voltam ao mundo comum (por id) e o resto
    (marcos, objetos, NPCs) fica com o mundo comum."""
    grupo = mundo["grupo"]
    antes = grupo["herois"].get(heroi_id) or {}
    novo = {k: resolvido[k] for k in VITAIS if k in resolvido}
    if grupo.get("frentes"):
        novo["local"] = antes.get("local") or frente  # a frente é escolha do jogador, não do motor
    grupo["herois"][heroi_id] = novo
    vistos = {i.get("id"): i for i in resolvido.get("inimigos") or [] if isinstance(i, dict)}
    comuns = []
    for inimigo in mundo.get("inimigos") or []:
        comuns.append(vistos.pop(inimigo.get("id"), inimigo))
    for novo_inimigo in vistos.values():  # surgiu na ação: fica na frente de quem agiu
        if grupo.get("frentes") and not novo_inimigo.get("frente"):
            novo_inimigo["frente"] = frente
        comuns.append(novo_inimigo)
    for k, val in resolvido.items():
        if k not in VITAIS and k not in {"grupo", "inimigos"}:
            mundo[k] = val
    mundo["inimigos"] = comuns


def _eco(nome: str, como: str, heroi: str, nivel: int, frente: str, seq: int, importancia: int = 3) -> dict:
    vida = 6 + 2 * max(1, nivel)
    return {"id": f"eco_{seq}", "nome": f"Eco de {nome}", "origem": nome, "como": como, "heroi": heroi,
            "vida": vida, "vidaMax": vida, "ca": 12, "ataque": 2 + max(1, nivel) // 2, "dado": 6, "danoMod": 1,
            "tipoDano": "necrotico", "ativo": False, "frente": frente, "eco": True, "importancia": importancia}


class GrupoService:
    def __init__(self, store, narrator, settings, now):
        self.store, self.narrator, self.settings, self.now = store, narrator, settings, now
        self.db = store._db
        self._ocupado: set[str] = set()
        self.amigos = None  # AmigosService (app/amigos.py) liga isto: bloqueio no convite e "Adicionar amigo"
        self.liga = None  # LigaService (app/liga.py) liga isto: modo ranqueado, Fragmentos no fim de cada noite
        self._erros_codigo: dict[str, list[int]] = {}
        with store._lock:
            self.db.executescript(SCHEMA)
            colunas = {r[1] for r in self.db.execute("PRAGMA table_info(grupos)").fetchall()}
            if "ato" not in colunas:
                self.db.execute("ALTER TABLE grupos ADD COLUMN ato INTEGER NOT NULL DEFAULT 0")
            if "dados_json" not in colunas:
                self.db.execute("ALTER TABLE grupos ADD COLUMN dados_json TEXT NOT NULL DEFAULT '{}'")
            if "codigo" not in colunas:
                self.db.execute("ALTER TABLE grupos ADD COLUMN codigo TEXT NOT NULL DEFAULT ''")
                self.db.execute("ALTER TABLE grupos ADD COLUMN codigo_expira INTEGER NOT NULL DEFAULT 0")
            if "ranqueado" not in colunas:  # Liga Ranqueada: 0 por padrão, o jogo de hoje não muda
                self.db.execute("ALTER TABLE grupos ADD COLUMN ranqueado INTEGER NOT NULL DEFAULT 0")
            membros = {r[1] for r in self.db.execute("PRAGMA table_info(grupo_membros)").fetchall()}
            if "visto_at" not in membros:
                # visto_at: quando o convidado abriu a sala (antes disso o saguão mostra "Convite pendente").
                self.db.execute("ALTER TABLE grupo_membros ADD COLUMN visto_at INTEGER NOT NULL DEFAULT 0")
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

    def _campanha(self, grupo) -> CampanhaGrupo:
        campanha = historia_por_id(grupo["script_id"])
        if campanha is None:
            raise GrupoErro(404, "historia", "História de campanha desconhecida.")
        return campanha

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

    def _personagem(self, user_id: str, character_id: str, historia_id: str | None = None):
        ficha = self.store.get_character(user_id, str(character_id or ""))
        if ficha is None:
            raise GrupoErro(404, "personagem", "Escolha um dos seus personagens.")
        if self.store.character_dormant(user_id, ficha.id, self.now()):
            from app.plans import dormant_message

            raise GrupoErro(403, "personagem_adormecido", dormant_message())
        campanha = historia_por_id(historia_id) if historia_id else None
        if campanha is not None:
            # Guilda: cada membro precisa do rank mínimo da campanha (herói antigo não perde acesso).
            from app.guilda import acesso

            ac = acesso(ficha.sheet or {}, campanha.rank_minimo, attributes=ficha.attributes, alvo="campanha")
            if not ac["liberada"]:
                raise GrupoErro(409, "rank_insuficiente", ac["motivo"])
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
        campanha = historia_por_id(historia_id)
        if campanha is None:
            raise GrupoErro(404, "historia", "História de campanha desconhecida.")
        self._personagem(user.id, character_id, historia_id)
        nomes = []
        for nome in convidados or []:
            nome = " ".join(str(nome or "").split())
            if nome and nome.casefold() not in {n.casefold() for n in nomes} and nome.casefold() != user.username.casefold():
                nomes.append(nome)
        # Sem convidado vale: a sala abre e o anfitrião chama amigos com 1 clique ou manda o código.
        if len(nomes) > MAX_JOGADORES - 1:
            raise GrupoErro(400, "lotada", f"Uma mesa tem até {MAX_JOGADORES} jogadores.")
        self._fechar_paradas()
        abertas = self.db.execute(
            "SELECT COUNT(*) FROM grupos WHERE host_user_id = ? AND state = 'lobby'", (user.id,)
        ).fetchone()[0]
        if abertas >= MAX_MESAS_ABERTAS:
            raise GrupoErro(409, "mesas_abertas",
                            f"Você já tem {abertas} mesas esperando jogadores. Comece ou feche uma antes de abrir outra.")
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
            self.db.execute("INSERT INTO grupos (id, host_user_id, script_id, state, created_at, updated_at) VALUES (?,?,?,?,?,?)",
                            (gid, user.id, campanha.id, "lobby", now, now))
            self.db.execute("INSERT INTO grupo_membros (grupo_id, user_id, seat, character_id, state, invited_at) VALUES (?,?,?,?,?,?)",
                            (gid, user.id, 0, str(character_id), "aceito", now))
            for i, alvo in enumerate(alvos, start=1):
                self.db.execute("INSERT INTO grupo_membros (grupo_id, user_id, seat, state, invited_at) VALUES (?,?,?,?,?)",
                                (gid, alvo.id, i, "convidado", now))
        # O código de 6 letras já nasce com a sala: o anfitrião entra no saguão com ele no topo, sem clique extra.
        return self.gerar_codigo(user, gid)

    def convidar(self, user, grupo_id: str, nome: str) -> dict:
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só quem abriu a mesa convida.")
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", "A campanha já começou.")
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
                raise GrupoErro(429, "pausa", f"{alvo.username} não quer jogar agora. Dá para chamar de novo em {minutos} min.")
            raise GrupoErro(429, "pausa", f"{alvo.username} recusou. Esse jogador pode ser convidado daqui a {minutos} min.")

    def _pausar_sem_lock(self, de_id: str, para_id: str, motivo: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO grupo_pausas (de_user_id, para_user_id, ate, motivo) VALUES (?,?,?,?)",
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
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "lobby" or membro["state"] != "convidado":
            raise GrupoErro(409, "estado", "Esse convite não está mais aberto.")
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_membros SET state = 'recusado' WHERE grupo_id = ? AND user_id = ?", (grupo_id, user.id))
            self._pausar_sem_lock(self.TODOS, user.id, "agora_nao")
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (self.now(), grupo_id))
        self._chat_sistema(grupo_id, f"{user.username} não quer jogar agora.")
        return {"ok": True, "minutos": PAUSA_CONVITE_SEGUNDOS // 60}

    def convites_novos(self, user) -> dict:
        """Convites de amigos ainda não vistos, para o aviso na tela (fora os adiados por "Agora não")."""
        self._fechar_paradas()
        now = self.now()
        rows = self._rows(
            """SELECT g.*, m.invited_at AS convidado_em FROM grupo_membros m JOIN grupos g ON g.id = m.grupo_id
               WHERE m.user_id = ? AND m.state = 'convidado' AND m.visto_at = 0
                 AND g.state = 'lobby' AND m.invited_at >= ? ORDER BY m.invited_at DESC LIMIT 5""",
            (user.id, now - CONVITE_SEGUNDOS))
        fichas = [f for f in self.store.list_characters(user.id) if not self.store.character_dormant(user.id, f.id, now)]
        saida = []
        for g in rows:
            if self.amigos is None or self.amigos.relacao(user.id, g["host_user_id"]) != "amigo":
                continue  # convite por nome de quem não é amigo fica só na aba Campanha
            campanha = historia_por_id(g["script_id"])
            if campanha is None:
                continue
            host = self._usuario(g["host_user_id"])
            ativos = [m for m in self._membros(g["id"]) if m["state"] in {"convidado", "aceito"}]
            herois = []
            for f in fichas:
                try:
                    self._personagem(user.id, f.id, g["script_id"])
                except GrupoErro:
                    continue
                herois.append({"id": f.id, "nome": f.name, "nivel": int((f.sheet or {}).get("nivel") or 1)})
            saida.append({"id": g["id"], "convite": int(g["convidado_em"]), "anfitriao": host.username if host else "",
                          "titulo": campanha.title, "rank": campanha.rank_minimo or "",
                          "naMesa": len(ativos), "maxJogadores": MAX_JOGADORES, "herois": herois})
        return {"convites": saida}

    def _sentar(self, grupo_id: str, alvo_id: str, visto: bool = False) -> None:
        """Põe a conta como convidada no primeiro assento livre (convite por nome, por amigo ou por código)."""
        membros = self._membros(grupo_id)
        ativos = [m for m in membros if m["state"] in {"convidado", "aceito"}]
        if any(m["user_id"] == alvo_id for m in ativos):
            raise GrupoErro(409, "ja_na_mesa", "Esse jogador já está na mesa.")
        if len(ativos) >= MAX_JOGADORES:
            raise GrupoErro(400, "lotada", f"Uma mesa tem até {MAX_JOGADORES} jogadores.")
        livres = sorted(set(range(MAX_JOGADORES)) - {m["seat"] for m in ativos})
        now = self.now()
        with self.store._lock, self.db:
            self.db.execute("DELETE FROM grupo_membros WHERE grupo_id = ? AND user_id = ?", (grupo_id, alvo_id))
            self.db.execute("DELETE FROM grupo_membros WHERE grupo_id = ? AND seat = ? AND state IN ('recusado', 'saiu')",
                            (grupo_id, livres[0]))
            self.db.execute("INSERT INTO grupo_membros (grupo_id, user_id, seat, state, invited_at, visto_at) VALUES (?,?,?,?,?,?)",
                            (grupo_id, alvo_id, livres[0], "convidado", now, now if visto else 0))
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ? AND state = 'lobby'", (now, grupo_id))

    def aceitar(self, user, grupo_id: str, character_id: str) -> dict:
        self._expirar(grupo_id)
        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", "A campanha já começou.")
        if membro["state"] != "convidado":
            raise GrupoErro(409, "estado", "Você já está nesta mesa.")
        self._personagem(user.id, character_id, grupo["script_id"])
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_membros SET state = 'aceito', character_id = ? WHERE grupo_id = ? AND user_id = ?",
                            (str(character_id), grupo_id, user.id))
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (self.now(), grupo_id))
        return self.ver(user, grupo_id)

    def sair(self, user, grupo_id: str) -> dict:
        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        now = self.now()
        encerrou = recusou = False
        with self.store._lock, self.db:
            if grupo["host_user_id"] == user.id and grupo["state"] == "lobby":
                self.db.execute("UPDATE grupos SET state = 'cancelado', updated_at = ? WHERE id = ?", (now, grupo_id))
            else:
                novo = "recusado" if membro["state"] == "convidado" else "saiu"
                recusou = novo == "recusado" and grupo["state"] == "lobby"
                if recusou:  # o anfitrião espera 5 min para chamar de novo
                    self._pausar_sem_lock(grupo["host_user_id"], user.id, "recusou")
                self.db.execute("UPDATE grupo_membros SET state = ? WHERE grupo_id = ? AND user_id = ?", (novo, grupo_id, user.id))
                if grupo["state"] == "ativo":
                    self._mensagem(grupo_id, grupo["round"], "sistema", None, f"{user.username} deixou a mesa.", now)
                    if self.liga is not None and membro["state"] == "aceito":
                        self.liga.abandono_sem_lock(self._dados(grupo), grupo_id=grupo_id, script_id=grupo["script_id"],
                                                    user_id=user.id, now=now)
                    restantes = self.db.execute(
                        "SELECT user_id FROM grupo_membros WHERE grupo_id = ? AND state = 'aceito' ORDER BY seat", (grupo_id,)
                    ).fetchall()
                    if not restantes:
                        # O último saiu: a campanha termina e sai do contador do painel (não fica "zumbi").
                        self._encerrar_sem_lock(grupo_id, grupo["round"], "abandonada",
                                                "Todos deixaram a mesa. A campanha foi encerrada.", now)
                        encerrou = True
                    else:
                        if grupo["host_user_id"] == user.id:  # o anfitrião saiu: o próximo assento assume
                            self.db.execute("UPDATE grupos SET host_user_id = ? WHERE id = ?", (restantes[0]["user_id"], grupo_id))
                            novo_host = self._usuario(restantes[0]["user_id"])
                            if novo_host:
                                self._mensagem(grupo_id, grupo["round"], "sistema", None, f"{novo_host.username} agora é o anfitrião.", now)
                        self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (now, grupo_id))
        for acao in self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ? AND pronto = 1",
                               (grupo_id, grupo["round"], user.id)):
            self.store.refund_turn(user.id, acao["turno_dia"])
        with self.store._lock, self.db:  # a ação de quem saiu não entra mais na rodada
            self.db.execute("UPDATE grupo_acoes SET pronto = 0, turno_dia = '' WHERE grupo_id = ? AND round = ? AND user_id = ?",
                            (grupo_id, grupo["round"], user.id))
        if recusou:
            self._chat_sistema(grupo_id, f"{user.username} recusou. Esse jogador pode ser convidado daqui a um tempo.")
        if encerrou:
            self._devolver_prontos(grupo_id, int(grupo["round"]))
        return {"ok": True}

    async def depois_de_sair(self, grupo_id: str) -> None:
        """Quem saiu era o único que faltava: a rodada segue com quem ficou (a mesa não trava)."""
        grupo = self._grupo(grupo_id)
        if grupo["state"] != "ativo" or grupo_id in self._ocupado:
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
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "ativo" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", "Esta mesa não está em jogo.")
        if len(self._jogando(grupo_id)) != 1:
            raise GrupoErro(409, "nao_sozinho", "Ainda há outros jogadores na mesa.")
        now = self.now()
        if escolha == "encerrar":
            with self.store._lock, self.db:
                self._encerrar_sem_lock(grupo_id, grupo["round"], "encerrada", f"{user.username} encerrou a campanha.", now)
            self._devolver_prontos(grupo_id, int(grupo["round"]))
            return self.ver(user, grupo_id)
        if escolha != "continuar":
            raise GrupoErro(400, "escolha", "Escolha encerrar ou continuar.")
        dados = self._dados(grupo)
        dados["sozinho"] = user.id
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET dados_json = ?, host_user_id = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(dados, ensure_ascii=False), user.id, now, grupo_id))
            self._mensagem(grupo_id, grupo["round"], "sistema", None, f"{user.username} segue sozinho na campanha.", now)
        return self.ver(user, grupo_id)

    def _encerrar_sem_lock(self, grupo_id: str, rodada: int, resultado: str, texto: str, now: int) -> None:
        """Encerra a campanha (status finalizada). Chame com store._lock e a transação abertos."""
        self.db.execute("UPDATE grupos SET state = 'encerrado', resultado = ?, updated_at = ? WHERE id = ? AND state = 'ativo'",
                        (resultado, now, grupo_id))
        self._mensagem(grupo_id, rodada, "sistema", None, texto, now)

    def _devolver_prontos(self, grupo_id: str, rodada: int) -> None:
        """Campanha encerrada sem narrar a rodada: a cota de quem já tinha marcado pronto volta."""
        for acao in self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1", (grupo_id, rodada)):
            self.store.refund_turn(acao["user_id"], acao["turno_dia"])
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_acoes SET pronto = 0, turno_dia = '' WHERE grupo_id = ? AND round = ?", (grupo_id, rodada))

    # ------------------------------------------------------------------ Ecos (memória ECHO)
    def _ecos_de(self, ficha) -> list[tuple[str, str, int]]:
        """Até 2 NPCs que ESTE herói derrubou (escolhas "matar" confirmadas), mais importantes primeiro."""
        vistos, saida = set(), []
        escolhas = sorted(self.store.echo_choices(ficha.id, limite=80, importancia_min=3),
                          key=lambda e: -int(e.get("importancia") or 0))
        for e in escolhas:
            alvo = str(e.get("alvo") or "").strip()
            if e.get("tipo") != "matar" or not alvo or e.get("estado") not in {"confirmada", "confirmado"} or alvo.casefold() in vistos:
                continue
            vistos.add(alvo.casefold())
            saida.append((alvo, str(e.get("executado") or f"{alvo} caiu diante de {ficha.name}"), int(e.get("importancia") or 3)))
            if len(saida) == 2:
                break
        return saida

    def _preparar_ecos(self, fichas: dict, ordem: list[str]) -> dict:
        ecos, reserva = {}, list(ECOS_RESERVA)
        for i, uid in enumerate(ordem):
            proprios = self._ecos_de(fichas[uid])
            if not proprios:  # personagem novo: um morto da cidade no lugar
                nome, como = reserva[i % len(reserva)]
                proprios = [(nome, como, 2)]
            ecos[uid] = [{"nome": n, "como": c, "importancia": imp, "estado": ""} for n, c, imp in proprios]
        return ecos

    # ------------------------------------------------------------------ montar um ato
    def _montar_ato(self, campanha: CampanhaGrupo, indice: int, fichas: dict, ordem: list[str], dados: dict,
                    herois_antes: dict | None = None) -> dict:
        ato = campanha.atos[indice]
        script = ato.script
        from app.narrator import new_saga_world

        mundo = new_saga_world(fichas[ordem[0]], script)
        for k in VITAIS:
            mundo.pop(k, None)
        # Ecos de ganchos (app/ganchos.py): decisões que qualquer herói da mesa tomou sozinho em outro conteúdo.
        from app.ganchos import ecos_para

        recebidos = list(dict.fromkeys(e for uid in ordem for e in ecos_para(fichas[uid].sheet, script.id)))
        if recebidos:
            mundo["ecosRecebidos"] = recebidos
        else:
            mundo.pop("ecosRecebidos", None)
        frentes = [f for f, _nome in ato.frentes]
        n = len(ordem)
        nivel = max(1, round(sum(int((fichas[u].sheet or {}).get("nivel") or 1) for u in ordem) / max(1, n)))
        # O inimigo final cresce com o grupo (2 heróis = 1,5x; 6 heróis = 3,5x) e fica na frente dele.
        for inimigo in mundo.get("inimigos") or []:
            vida = int(inimigo.get("vida") or 1) * (n + 1) // 2
            inimigo["vida"] = inimigo["vidaMax"] = max(int(inimigo.get("vida") or 1), vida)
            if ato.final_frente:
                inimigo["frente"] = ato.final_frente
            if ato.final_invocador and inimigo.get("final"):
                inimigo["invocador"] = True
        from app.bestiario import afinidades

        for extra in ato.inimigos_frente:
            mundo.setdefault("inimigos", []).append({**afinidades(extra.get("id")), **_copia(extra),
                                                     "vidaMax": extra["vida"], "ativo": False})
        # Heróis: números cheios a cada noite (descansaram de dia); mochila e equipamento seguem.
        herois = {}
        for i, uid in enumerate(ordem):
            ficha = fichas[uid]
            proprio = fresh_world(ficha, script.place, script.objective)
            apply_satchel(proprio, ficha.satchel)
            grant_starting_kit(proprio, str((ficha.sheet or {}).get("classeId") or ""), ficha.attributes)
            heroi = {k: proprio[k] for k in VITAIS if k in proprio}
            if herois_antes and uid in herois_antes:
                heroi["inventario"] = herois_antes[uid].get("inventario", heroi.get("inventario"))
            if frentes:
                heroi["local"] = frentes[i % len(frentes)]
            herois[uid] = heroi
        # Ecos pessoais: cada herói encontra os seus, na frente onde ele começa.
        seq = 0
        if ato.ecos == "pessoais":
            for uid in ordem:
                for eco in (dados.get("ecos") or {}).get(uid) or []:
                    seq += 1
                    mundo["inimigos"].append(_eco(eco["nome"], eco["como"], fichas[uid].name, nivel,
                                                  herois[uid].get("local", ""), seq, eco["importancia"]))
            campeao = max(((e, uid) for uid in ordem for e in (dados.get("ecos") or {}).get(uid) or []),
                          key=lambda par: par[0]["importancia"], default=None)
            final = next((i for i in mundo["inimigos"] if i.get("final")), None)
            if campeao and final:
                final["nome"] = f"Eco de {campeao[0]['nome']}, o Campeão"
                final["como"] = campeao[0]["como"]
                final["origem"] = campeao[0]["nome"]
                final["eco"] = True
        if ato.ecos == "aliados":
            provocados = [(uid, e) for uid in ordem for e in (dados.get("ecos") or {}).get(uid) or [] if e.get("estado") == "provocado"]
            for uid, eco in provocados:
                seq += 1
                mundo["inimigos"].append(_eco(eco["nome"], eco["como"], fichas[uid].name, nivel, frentes[0] if frentes else "", seq))
            dados["aliadosRestantes"] = sum(1 for uid in ordem for e in (dados.get("ecos") or {}).get(uid) or []
                                            if e.get("estado") == "perdoado")
        mundo["grupo"] = {"herois": herois, "ordem": list(ordem), "frentes": [list(f) for f in ato.frentes]}
        return mundo

    # ------------------------------------------------------------------ começar
    async def iniciar(self, user, grupo_id: str) -> dict:
        self._expirar(grupo_id)
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só quem abriu a mesa começa a campanha.")
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", "A campanha já começou.")
        aceitos = [m for m in self._membros(grupo_id) if m["state"] == "aceito"]
        campanha = self._campanha(grupo)
        if len(aceitos) < max(MIN_JOGADORES, campanha.minimo):
            raise GrupoErro(400, "poucos", f"Precisa de pelo menos {max(MIN_JOGADORES, campanha.minimo)} jogadores que aceitaram.")
        fichas = {m["user_id"]: self._personagem(m["user_id"], m["character_id"]) for m in aceitos}
        ordem = [m["user_id"] for m in aceitos]
        dados = {"rodadaInicioAto": 1, "escolhas": {}, "invocados": 0}
        if any(a.ecos for a in campanha.atos):
            dados["ecos"] = self._preparar_ecos(fichas, ordem)
        mundo = self._montar_ato(campanha, 0, fichas, ordem, dados)
        now = self.now()
        self._liga_abrir(grupo, dados, campanha, 0, fichas, now)
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET state = 'ativo', round = 1, ato = 0, world_json = ?, dados_json = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(mundo, ensure_ascii=False), json.dumps(dados, ensure_ascii=False), now, grupo_id))
            self.db.execute("UPDATE grupo_membros SET state = 'recusado' WHERE grupo_id = ? AND state = 'convidado'", (grupo_id,))
            self._mensagem(grupo_id, 1, "sistema", None, "A campanha começou: " + ", ".join(f.name for f in fichas.values()) + ".", now)
        try:
            await self._narrar(grupo_id, abertura=True)
        except GrupoErro:
            pass  # sem a abertura, a mesa segue: a primeira rodada abre a cena
        return self.ver(user, grupo_id)

    # ------------------------------------------------------------------ rodada
    async def acao(self, user, grupo_id: str, texto: str, pronto: bool, frente: str = "") -> dict:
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
        if frente:
            self._mudar_frente(grupo, user.id, frente)
        rodada = int(grupo["round"])
        atual = self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ?", (grupo_id, rodada, user.id))
        ja_pronto = bool(atual and atual[0]["pronto"])
        now = self.now()
        dia = atual[0]["turno_dia"] if ja_pronto else ""
        if pronto and not ja_pronto:
            recusa = await self.narrator.moderator.check(texto, "input")
            if recusa:
                raise GrupoErro(400, "moderacao", recusa)
            # Limite diário de turnos com narrador (opção A): no limite, a ação não entra na rodada, nada é
            # gasto e a mesa segue sem esperar este jogador (_todos_prontos o deixa de fora).
            aviso = self._aviso_limite_ia(user.id)
            if aviso is not None:
                raise GrupoErro(429, "limite_ia", aviso["mensagem"])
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
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (now, grupo_id))  # houve ação: não está parada
        if pronto and self._todos_prontos(grupo_id, rodada):
            await self._rodada_completa(grupo_id)
        return self.ver(user, grupo_id)

    def _mudar_frente(self, grupo, user_id: str, frente: str) -> None:
        mundo = json.loads(grupo["world_json"] or "{}")
        validas = {f for f, _n in (mundo.get("grupo") or {}).get("frentes") or []}
        if frente not in validas:
            raise GrupoErro(400, "frente", "Essa frente não existe neste ato.")
        heroi = mundo["grupo"]["herois"].get(user_id)
        if heroi is None or heroi.get("local") == frente:
            return
        heroi["local"] = frente
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo, ensure_ascii=False), grupo["id"]))

    async def narrar_agora(self, user, grupo_id: str) -> dict:
        """O anfitrião narra com quem já está pronto (alguém saiu da call ou demorou)."""
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só o anfitrião pode narrar antes de todos ficarem prontos.")
        prontos = self._rows("SELECT 1 FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1", (grupo_id, grupo["round"]))
        if not prontos:
            raise GrupoErro(400, "ninguem_pronto", "Ninguém marcou pronto nesta rodada.")
        await self._rodada_completa(grupo_id)
        return self.ver(user, grupo_id)

    async def _rodada_completa(self, grupo_id: str) -> None:
        resultado = await self._narrar(grupo_id)
        if resultado == "proximo_ato":
            try:
                await self._narrar(grupo_id, abertura=True)
            except GrupoErro:
                pass

    def _todos_prontos(self, grupo_id: str, rodada: int) -> bool:
        mundo = json.loads(self._grupo(grupo_id)["world_json"])
        de_pe = [uid for uid in self._jogando(grupo_id) if int((mundo["grupo"]["herois"].get(uid) or {}).get("vida") or 0) > 0]
        no_limite = {uid for uid in de_pe if self._aviso_limite_ia(uid) is not None}
        prontos = {r["user_id"] for r in self._rows("SELECT user_id FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1",
                                                     (grupo_id, rodada))}
        # Quem está no limite de turnos com narrador não trava a mesa: a rodada segue sem a ação dele.
        prontos |= no_limite
        return bool(prontos - no_limite) and all(uid in prontos for uid in de_pe)

    # ------------------------------------------------------------------ limite de turnos com narrador
    def _limite_ia(self, user_id: str) -> int | None:
        """NARRADOR_TURNOS_IA_DIA para este jogador; None = sem limite (admin, conta de teste, 0)."""
        dono = self._usuario(user_id)
        return limite_do_jogador(self.store, self.settings, dono, self.now()) if dono else None

    def _aviso_limite_ia(self, user_id: str) -> dict | None:
        """O aviso do solo (mensagem_limite) quando o jogador já usou os turnos com narrador de hoje."""
        limite = self._limite_ia(user_id)
        if limite is None:
            return None
        now = self.now()
        if self.store.turnos_ia_do_dia(user_id, day_key(now, self.settings.day_offset_hours)) < limite:
            return None
        texto, reset = mensagem_limite(limite, now, self.settings.day_offset_hours)
        return {"mensagem": texto, "limite": limite, "resetEm": reset}

    def _contar_turnos_ia(self, quem: list[str]) -> None:
        """Rodada narrada com IA: 1 turno com narrador para cada um (sem repetir; admin e teste ficam fora)."""
        dia = day_key(self.now(), self.settings.day_offset_hours)
        for uid in dict.fromkeys(quem):
            if self._limite_ia(uid) is not None:
                self.store.contar_turno_ia(uid, dia)

    def _jogando(self, grupo_id: str) -> list[str]:
        return [m["user_id"] for m in self._membros(grupo_id) if m["state"] == "aceito"]

    def _contexto_ecos(self, ato, dados: dict, nomes: dict) -> str:
        ecos = dados.get("ecos") or {}
        if not ecos or not ato.ecos:
            return ""
        linhas = []
        for uid, lista in ecos.items():
            for e in lista:
                estado = f" [{e['estado']}]" if e.get("estado") else ""
                linhas.append(f"- Eco de {e['nome']} (derrubado por {nomes.get(uid, 'um herói')}): {e['como']}{estado}")
        titulo = "ECOS PESSOAIS" if ato.ecos == "pessoais" else "ECOS (perdoados ajudam como ECOS ALIADOS; provocados lutam contra)"
        return f"\n\n{titulo}\n" + "\n".join(linhas)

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
        barradas = [a for a in acoes if self._aviso_limite_ia(a["user_id"]) is not None]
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
            rolagens, travados = [], []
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
                    _devolver(mundo, uid, resolvido["mundo"], frente)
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
            texto = parsed.narrative.strip()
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
            # Desfecho e fim liberado, como no jogo solo (app/desfecho.py): sem isso a mesa nunca via os chips
            # da decisão final nem saía de um passo do meio travado.
            from app.desfecho import atualizar as atualizar_desfecho

            atualizar_desfecho(mundo, mundo_antes, updates)
            mundo["lugar"] = mundo.get("lugar") or historia.place
            terminou = mundo.get("objetivoStatus") == "concluida" and mundo.get("recompensaElegivel")
            caidos = all(int(h.get("vida") or 0) <= 0 for h in mundo["grupo"]["herois"].values())
            proximo = indice + 1 if terminou and indice + 1 < len(campanha.atos) else None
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
                for linha in linhas_sino:
                    self._mensagem(grupo_id, rodada, "sistema", None, linha, now)
                estado, final, ato_novo = "ativo", "", indice
                if proximo is not None:
                    self._mensagem(grupo_id, rodada, "sistema", None,
                                   f"Fim da noite{': ' + campanha.resumo_atos[indice] if indice < len(campanha.resumo_atos) else ''}. Cada herói recebe XP e Runas.", now)
                    self._liga_fechar(grupo, dados, "vitoria", now)
                    mundo = self._montar_ato(campanha, proximo, fichas, ordem, dados, mundo["grupo"]["herois"])
                    self._liga_abrir(grupo, dados, campanha, proximo, fichas, now)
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
                                  mundo=mundo)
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

    def _recompensar(self, grupo_id: str, fichas: dict, now: int, indice: int, campanha: CampanhaGrupo, *, ultimo: bool,
                     dados: dict, mundo: dict | None = None) -> None:
        """XP na ficha e Runas/Diamantes na carteira de cada herói, uma vez por ato (chaves idempotentes).
        No fim da campanha, o item de recompensa vai para a mochila e as escolhas sobre os Ecos para a ficha."""
        sufixo = f":{indice}" if len(campanha.atos) > 1 else ""
        item = item_por_id(campanha.recompensa_item) if ultimo and campanha.recompensa_item else None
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
                                             vezes_concluido(ficha.sheet or {}, chave_ato), pulados)
            # Teto diário: um nível por dia; passando disso, 10% (app/progressao.py).
            xp_pago, sheet, _motivo = aplicar_teto_diario(ficha.sheet or {}, premio["xp"],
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
            ficha.sheet = sheet
            self.store.update_character_sheet(ficha)
            pagar_recompensa(self.store, character_id=ficha.id, user_id=uid, tipo="missao", missao_id=f"grupo:{grupo_id}:{uid}{sufixo}", now=now,
                             runas=premio["runas"])
            if item is not None:
                def entregar(mochila, nome=item["nome"]):
                    inventario = list(mochila.get("inventario") or [])
                    if nome in inventario:
                        return {"ok": True, "repetida": True}
                    mochila["inventario"] = inventario + [nome]
                    return {"ok": True}
                self.store.mutate_satchel(uid, ficha.id, entregar)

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
                "vida": h.get("vida"), "vidaMax": h.get("vidaMax"), "pe": h.get("pe"), "peMax": h.get("peMax"),
                "frente": h.get("local") if frentes else None, "frenteNome": nome_frente.get(h.get("local") or "", ""),
                "pronto": bool(acoes.get(m["user_id"]) and acoes[m["user_id"]]["pronto"]),
                # Sem turnos com narrador hoje: a mesa não espera por ele ("Faltam" não o lista).
                "limiteIa": grupo["state"] == "ativo" and m["state"] == "aceito" and self._aviso_limite_ia(m["user_id"]) is not None,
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
        from app.mapas import objetivo_do_marco

        roteiro = str(mundo.get("roteiroId") or "")
        marcos = [{"rotulo": m.get("rotulo"), "feito": bool(progresso.get(m.get("id"))),
                   "objetivo": objetivo_do_marco(roteiro, str(m.get("id") or ""), str(m.get("rotulo") or ""))}
                  for m in mundo.get("marcosConclusao") or []]
        meus_ecos = [{"nome": e["nome"], "como": e["como"], "estado": e.get("estado", "")}
                     for e in (dados.get("ecos") or {}).get(user.id) or []]
        ia = dados.get("ia") or {}
        aceitos = [j for j in jogadores if j["estado"] == "aceito"]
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
            "meuMundo": self._meu_mundo(grupo, user.id),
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
            "limiteIa": self._aviso_limite_ia(user.id) if grupo["state"] == "ativo" else None,
            # Liga Ranqueada: há resultado de noite ranqueada que você ainda não viu (a tela abre o pós-partida).
            "ligaPendente": bool(self.liga is not None and self.liga.tem_pendente(user.id)),
            **self._saguao(user, grupo),
        }

    # ------------------------------------------------------------------ saguão (sala de espera)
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
        Campanha em jogo sem ninguém na mesa, ou sem nenhuma ação por 30 min, é encerrada (sai do painel)."""
        now = self.now()
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET state = 'cancelado', codigo = '' WHERE state = 'lobby' AND updated_at < ?",
                            (now - SALA_INATIVA_SEGUNDOS,))
            paradas = self.db.execute(
                """SELECT g.id, g.round, g.updated_at,
                          (SELECT COUNT(*) FROM grupo_membros m WHERE m.grupo_id = g.id AND m.state = 'aceito') AS jogando,
                          (SELECT MAX(a.updated_at) FROM grupo_acoes a WHERE a.grupo_id = g.id) AS ultima_acao
                   FROM grupos g WHERE g.state = 'ativo'""").fetchall()
            encerradas = []
            for g in paradas:
                if g["id"] in self._ocupado:
                    continue  # o mestre está narrando agora
                ultima = max(int(g["updated_at"] or 0), int(g["ultima_acao"] or 0))
                if int(g["jogando"] or 0) == 0:
                    self._encerrar_sem_lock(g["id"], g["round"], "abandonada", "Todos deixaram a mesa. A campanha foi encerrada.", now)
                elif now - ultima >= CAMPANHA_INATIVA_SEGUNDOS:
                    self._encerrar_sem_lock(g["id"], g["round"], "inativa",
                                            "A campanha foi encerrada: 30 minutos sem nenhuma ação na mesa.", now)
                    # Liga: mesa parada conta como derrota para quem estava sentado (ninguém foge da derrota assim).
                    parada = self.db.execute("SELECT * FROM grupos WHERE id = ?", (g["id"],)).fetchone()
                    self._liga_fechar(parada, self._dados(parada), "derrota", now)
                else:
                    continue
                encerradas.append((g["id"], int(g["round"])))
        for gid, rodada in encerradas:
            self._devolver_prontos(gid, rodada)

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
        dados["removidos"] = sorted(set(dados.get("removidos") or []) | {alvo.id})  # o mesmo código não serve mais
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
        rows = self._rows("SELECT * FROM grupos WHERE codigo = ? AND codigo_expira > ? AND state = 'lobby'", (codigo, now)) \
            if len(codigo) == CODIGO_TAMANHO else []
        grupo = rows[0] if rows else None
        if grupo is None or self._bloqueia(user.id, grupo["host_user_id"]) or user.id in (self._dados(grupo).get("removidos") or []):
            self._erro_codigo(user.id)
            raise GrupoErro(404, "codigo", CODIGO_NEUTRO)
        membro = next((m for m in self._membros(grupo["id"]) if m["user_id"] == user.id), None)
        if membro is not None and membro["state"] in {"convidado", "aceito"}:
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
        return {"salasAbertas": int(contagem.get("lobby", 0)), "campanhasGrupo": int(contagem.get("ativo", 0))}


def _paragrafos(texto: str) -> list[str]:
    return [p.strip() for p in str(texto or "").split("\n") if p.strip()]


def _sem_repeticao(texto: str, anteriores: list[str]) -> str:
    """Tira da narração nova os parágrafos que repetem a abertura ou uma cena anterior do ato (o mesmo
    texto ou o mesmo com pequenas variações). O resto da cena fica como veio."""
    if not anteriores:
        return texto
    antigos = [p for t in anteriores for p in _paragrafos(t)]
    if any(repete_abertura(texto, t) for t in anteriores):
        # A cena inteira reconta a abertura (mesmo texto com variações): compara parágrafo a parágrafo
        # abaixo e fica só o que for novo de verdade.
        antigos += [" ".join(_paragrafos(t)) for t in anteriores]
    import difflib

    from app.story import _fold_text

    def igual(a: str, b: str) -> bool:
        fa, fb = " ".join(_fold_text(a).split()), " ".join(_fold_text(b).split())
        if not fa or not fb:
            return False
        if fa == fb:
            return True
        if min(len(fa), len(fb)) < 60:
            return False
        return difflib.SequenceMatcher(None, fa, fb, autojunk=False).ratio() >= 0.75

    novos = [p for p in _paragrafos(texto) if not any(igual(p, a) for a in antigos)]
    return "\n".join(novos).strip()


def _narracao_de_reserva(travados: list[tuple[str, str, str]], resolvidos: list[dict], antes: dict) -> str:
    """Nenhum provedor narrou a rodada: uma frase por herói com o que o motor resolveu (acerto, dano, teste),
    no formato do narrador (<narrativa>), sem estado novo. A rodada segue em vez de cair."""
    from app.memory import narrativa_de_reserva

    linhas = []
    for (nome, texto, _trava), resolvido in zip(travados, resolvidos):
        quem = nome.split(" (na frente")[0]
        frase = narrativa_de_reserva(resolvido, antes, texto).strip()
        linhas.append(f"{quem}: {frase}" if frase else "")
    corpo = "\n\n".join(linha for linha in linhas if linha) or _cena_de_reserva(travados)
    return f"<narrativa>\n{corpo}\n\nO que o grupo faz agora?\n</narrativa>"


def _cena_de_reserva(travados: list[tuple[str, str, str]]) -> str:
    """Quando a narração só recontou a abertura: uma cena curta com o que o motor resolveu, sem nova chamada."""
    if not travados:
        return "A cena segue. O que o grupo faz agora?"
    nomes = ", ".join(nome.split(" (na frente")[0] for nome, _t, _r in travados)
    return f"{nomes} {'age' if len(travados) == 1 else 'agem'}, e a cena responde. O que o grupo faz agora?"


def _prompt_arbitro() -> str:
    from app.narrator import ARBITER_PROMPT

    return ARBITER_PROMPT


def _prompt_narrador() -> str:
    from app.story import SYSTEM_PROMPT

    return SYSTEM_PROMPT


def _rotas_aviso_convite(app, servico: GrupoService, run) -> None:
    """Aviso de convite na tela do amigo: convites ainda não vistos e o "Agora não (5 min)"."""
    @app.get("/api/grupos/convites-novos")
    async def grupos_convites_novos(request: Request):
        async def fn(user):
            return servico.convites_novos(user)
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/adiar")
    async def grupos_adiar(grupo_id: str, request: Request):
        async def fn(user):
            return servico.adiar(user, grupo_id)
        return await run(request, fn)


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

    _rotas_aviso_convite(app, servico, run)  # antes de /api/grupos/{grupo_id}, que pegaria "convites-novos"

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
            resposta = servico.sair(user, grupo_id)
            await servico.depois_de_sair(grupo_id)  # quem ficou não espera por quem saiu
            return resposta
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/sozinho")
    async def grupos_sozinho(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.sozinho(user, grupo_id, str(body.get("escolha") or ""))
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
            return await servico.acao(user, grupo_id, str(body.get("texto") or ""), bool(body.get("pronto")), str(body.get("frente") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/entrar-codigo")
    async def grupos_entrar_codigo(request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.entrar_codigo(user, str(body.get("codigo") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/remover")
    async def grupos_remover(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.remover(user, grupo_id, str(body.get("usuario") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/anfitriao")
    async def grupos_anfitriao(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.passar_anfitriao(user, grupo_id, str(body.get("usuario") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/heroi")
    async def grupos_heroi(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.trocar_heroi(user, grupo_id, str(body.get("personagemId") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/codigo")
    async def grupos_codigo(grupo_id: str, request: Request):
        async def fn(user):
            return servico.gerar_codigo(user, grupo_id)
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/chat")
    async def grupos_chat(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return await servico.chat(user, grupo_id, str(body.get("texto") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/narrar")
    async def grupos_narrar(grupo_id: str, request: Request):
        async def fn(user):
            return await servico.narrar_agora(user, grupo_id)
        return await run(request, fn)


def instalar_rota_ranqueado(app, servico: GrupoService, *, authenticate, error, read_body) -> None:
    """Liga Ranqueada (Painel de Rankings, Fase 0): o anfitrião liga ou desliga o modo no saguão."""
    @app.post("/api/grupos/{grupo_id}/ranqueado")
    async def grupos_ranqueado(grupo_id: str, request: Request):
        body = await read_body(request)
        user = authenticate(request, servico.store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return servico.ranqueado(user, grupo_id, bool(body.get("ligado")))
        except GrupoErro as exc:
            return error(exc.status, exc.codigo, exc.mensagem)


def _teto_narracao(settings) -> int:
    from app.narrator import teto_narracao

    return teto_narracao(settings)
