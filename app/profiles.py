"""Perfil do jogador, perfil do personagem e conquistas. Também instala as rotas de duelo.

Conquistas são derivadas de fatos já gravados (missões concluídas, duelos, gemas,
nível, dias jogados). O desbloqueio é gravado uma vez por jogador (PK), com a data.
"""

from __future__ import annotations

_ROMANOS = ("", " II", " III", " IV", " V", " VI", " VII", " VIII", " IX", " X")


def rotular_personagens(lista: list[dict]) -> list[dict]:
    """Acrescenta "rotulo" a cada personagem (na ordem de criação): o nome, com II, III... quando repete.

    Fonte única do rótulo mostrado nos cards, nos seletores de duelo e no perfil; o nome guardado não muda.
    """
    vistos: dict[str, int] = {}
    for item in lista:
        chave = " ".join(str(item.get("nome") or "").casefold().split())
        n = vistos.get(chave, 0)
        vistos[chave] = n + 1
        item["rotulo"] = str(item.get("nome") or "") + (_ROMANOS[n] if n < len(_ROMANOS) else f" {n + 1}")
    return lista

import json
from datetime import date, timedelta

from fastapi import Request
from fastapi.responses import JSONResponse

from app import termo_conduta, torre_marcos
from app.pvp import DuelError, DuelService

# (id, título, descrição, raridade, métrica, alvo)
def _titulos_do_bestiario() -> tuple:
    from app.bestiario import TITULOS, total_por_tipo

    totais = total_por_tipo()
    return tuple((f"bestiario_{tipo}", titulo, f"Estudar todas as criaturas do tipo {tipo.replace('_', '-')} no bestiário.",
                  "EPICA" if totais[tipo] >= 5 else "RARA", f"bestiario_{tipo}", totais[tipo])
                 for tipo, titulo in TITULOS.items() if totais.get(tipo))


def _titulos_da_torre() -> tuple:
    from app.torre_marcos import conquistas_do_catalogo

    return conquistas_do_catalogo()


ACHIEVEMENTS = (
    ("primeira_missao", "Primeiro Chamado", "Concluir uma missão.", "NORMAL", "missoes", 1),
    ("tres_missoes", "Veterano de Véspera", "Concluir três missões.", "RARA", "missoes", 3),
    ("pacifista", "Palavra Antes da Lâmina", "Superar o inimigo final de uma missão sem lutar.", "EPICA", "pacifista", 1),
    ("primeiro_duelo", "Luvas na Arena", "Terminar um duelo.", "NORMAL", "duelos", 1),
    ("primeira_vitoria", "Primeiro Sangue", "Vencer um duelo.", "NORMAL", "vitorias", 1),
    ("dez_vitorias", "Campeão da Arena", "Vencer dez duelos.", "EPICA", "vitorias", 10),
    ("gema_lapidada", "Gema Lapidada", "Vencer um duelo ranqueado.", "RARA", "vitorias_ranqueadas", 1),
    ("prata", "Brilho de Prata", "Vencer 15 duelos ranqueados numa temporada.", "RARA", "gemas_max", 15),
    ("ouro", "Coroa de Ouro", "Vencer 30 duelos ranqueados numa temporada.", "EPICA", "gemas_max", 30),
    ("mestre", "Mestre da Arena", "Vencer 75 duelos ranqueados numa temporada.", "LENDARIA", "gemas_max", 75),
    ("nivel5", "Forjado em Batalha", "Levar um personagem ao nível 5.", "RARA", "nivel", 5),
    ("nivel10", "Lenda Viva", "Levar um personagem ao nível 10.", "EPICA", "nivel", 10),
    ("dias7", "Constância", "Jogar sete dias seguidos.", "RARA", "dias", 7),
    ("dias30", "Devoção", "Jogar trinta dias seguidos.", "LENDARIA", "dias", 30),
    # Bestiário 2 (Fase 3): estudar todas as criaturas de um tipo dá o título daquele tipo.
    *_titulos_do_bestiario(),
    # Torre Infinita (PR 11): o título «Vigia do 10º Andar» e o troféu do 20 (os direitos dos marcos do PR 05).
    *_titulos_da_torre(),
)
FRAMES = ("simples", "ouro", "carmim")
BIO_MAX = 160


class ProfileService:
    def __init__(self, store, duels: DuelService, now):
        self.store = store
        self.duels = duels
        self.now = now

    def _rows(self, sql, args=()):
        with self.store._lock:
            return self.store._db.execute(sql, args).fetchall()

    def _row(self, sql, args=()):
        with self.store._lock:
            return self.store._db.execute(sql, args).fetchone()

    # ------------------------------------------------------------ métricas
    def _missions(self, user_id: str, character_id: str | None = None) -> tuple[int, int]:
        sql = "SELECT world_json FROM sagas WHERE user_id = ?" + (" AND character_id = ?" if character_id else "")
        args = (user_id, character_id) if character_id else (user_id,)
        done = peaceful = 0
        for row in self._rows(sql, args):
            try:
                world = json.loads(row["world_json"])
            except (TypeError, ValueError):
                continue
            if world.get("objetivoStatus") != "concluida":
                continue
            done += 1
            if venceu_sem_lutar(world):
                peaceful += 1
        return done, peaceful

    def _duel_stats(self, user_id: str, character_id: str | None = None) -> dict:
        extra = " AND p.character_id = ?" if character_id else ""
        args = (user_id, character_id) if character_id else (user_id,)
        rows = self._rows(
            f"""SELECT d.kind, d.winner_user_id FROM duels d JOIN duel_participants p ON p.duel_id = d.id
                WHERE p.user_id = ? AND d.state = 'encerrado'{extra}""",
            args,
        )
        wins = [row for row in rows if row["winner_user_id"] == user_id]
        return {
            "duelos": len(rows),
            "vitorias": len(wins),
            "derrotas": sum(1 for row in rows if row["winner_user_id"] and row["winner_user_id"] != user_id),
            "vitoriasRanqueadas": sum(1 for row in wins if row["kind"] == "ranqueado"),
        }

    def _best_gems(self, user_id: str) -> int:
        row = self._row(
            "SELECT MAX(g) AS g FROM (SELECT SUM(amount) AS g FROM ranked_gem_awards WHERE user_id = ? GROUP BY season_id) AS totais",
            (user_id,),
        )
        return int(row["g"] or 0) if row else 0

    def _day_streak(self, user_id: str) -> tuple[int, int]:
        days = sorted({row["day"] for row in self._rows("SELECT day FROM daily_turns WHERE user_id = ? AND turns > 0", (user_id,))})
        best = current = 0
        previous = None
        for key in days:
            try:
                today = date.fromisoformat(key)
            except ValueError:
                continue
            current = current + 1 if previous is not None and today == previous + timedelta(days=1) else 1
            best = max(best, current)
            previous = today
        return best, current

    def _metrics(self, user_id: str) -> dict:
        missions, peaceful = self._missions(user_id)
        stats = self._duel_stats(user_id)
        levels = [int((c.sheet or {}).get("nivel") or 1) for c in self.store.list_characters(user_id)]
        best_streak, current_streak = self._day_streak(user_id)
        return {
            "missoes": missions,
            "pacifista": peaceful,
            "duelos": stats["duelos"],
            "vitorias": stats["vitorias"],
            "derrotas": stats["derrotas"],
            "vitorias_ranqueadas": stats["vitoriasRanqueadas"],
            "gemas_max": self._best_gems(user_id),
            "nivel": max(levels or [1]),
            "dias": best_streak,
            "dias_atual": current_streak,
            **{f"bestiario_{tipo}": n for tipo, n in self.store.bestiario_por_tipo(user_id).items()},
            **torre_marcos.metricas_da_conta(self.store, user_id),
        }

    # ----------------------------------------------------------- conquistas
    def achievements(self, user_id: str, metrics: dict | None = None) -> list[dict]:
        metrics = metrics or self._metrics(user_id)
        now = self.now()
        with self.store._lock, self.store._db:
            for key, _title, _desc, _rarity, metric, target in ACHIEVEMENTS:
                if int(metrics.get(metric) or 0) >= target:
                    self.store._db.execute(
                        "INSERT OR IGNORE INTO achievement_unlocks (user_id, achievement_id, created_at) VALUES (?, ?, ?)",
                        (user_id, key, now),
                    )
        unlocked = {row["achievement_id"]: row["created_at"] for row in self._rows(
            "SELECT achievement_id, created_at FROM achievement_unlocks WHERE user_id = ?", (user_id,)
        )}
        return [
            {
                "id": key, "titulo": title, "descricao": desc, "raridade": rarity,
                "progresso": min(int(metrics.get(metric) or 0), target), "alvo": target,
                "desbloqueada": key in unlocked, "em": unlocked.get(key),
            }
            for key, title, desc, rarity, metric, target in ACHIEVEMENTS
        ]

    # --------------------------------------------------------------- perfil
    def _prefs(self, user_id: str) -> dict:
        profile = self.store.user_prefs(user_id).get("perfil")
        return profile if isinstance(profile, dict) else {}

    def _frames(self, achievements: list[dict], metrics: dict) -> list[str]:
        frames = ["simples"]
        if sum(1 for item in achievements if item["desbloqueada"]) >= 5:
            frames.append("ouro")
        if metrics.get("vitorias_ranqueadas"):
            frames.append("carmim")
        return frames

    def player(self, username: str, viewer_id: str) -> dict:
        user = self._row("SELECT id, username, created_at FROM users WHERE username = ? COLLATE NOCASE", (username.strip(),))
        if user is None:
            raise DuelError(404, "nao_encontrado", "Jogador não encontrado.")
        metrics = self._metrics(user["id"])
        achievements = self.achievements(user["id"], metrics)
        prefs = self._prefs(user["id"])
        title = next((a["titulo"] for a in achievements if a["id"] == prefs.get("titulo") and a["desbloqueada"]), None)
        frames = self._frames(achievements, metrics)
        characters = [
            {
                "id": c.id, "nome": c.name, "arquetipo": c.archetype,
                "nivel": int((c.sheet or {}).get("nivel") or 1),
                "racaId": (c.sheet or {}).get("racaId"), "classeId": (c.sheet or {}).get("classeId"),
                "retrato": (c.sheet or {}).get("retrato"),
            }
            for c in self.store.list_characters(user["id"])
        ]
        mine = user["id"] == viewer_id
        return {
            "usuario": user["username"],
            "voce": mine,
            "membroDesde": user["created_at"],
            "titulo": title,
            "tituloId": prefs.get("titulo") if title else None,
            "moldura": prefs.get("moldura") if prefs.get("moldura") in frames else "simples",
            "bio": str(prefs.get("bio") or ""),
            "estatisticas": {
                "missoesConcluidas": metrics["missoes"],
                "duelos": metrics["duelos"],
                "vitorias": metrics["vitorias"],
                "derrotas": metrics["derrotas"],
                "diasSeguidos": metrics["dias_atual"],
                "melhorSequencia": metrics["dias"],
            },
            # Liga Ranqueada (Painel de Rankings): a divisão nova, de Recruta da Guilda ao Trono Vazio. As gemas dos
            # duelos ficam por baixo até a Fase 4 e não aparecem mais na tela.
            "ranqueada": self._liga(user["id"]),
            "conquistas": achievements,
            "personagens": rotular_personagens(characters),
            "opcoes": {
                "titulos": [{"id": a["id"], "titulo": a["titulo"]} for a in achievements if a["desbloqueada"]],
                "molduras": frames,
            } if mine else None,
        }

    def _liga(self, user_id: str) -> dict:
        from app.liga import LigaService, cartao

        liga = getattr(self, "liga", None)
        temporada = liga.temporada() if liga is not None else None
        if temporada is None:
            return {"temporada": "", "divisao": "Liga ainda não começou", "fragmentos": 0}
        trono = {j["userId"] for j in LigaService.trono(LigaService.ordenar(liga.jogadores(temporada["id"])))}
        c = cartao(liga.estado(user_id, temporada), no_trono=user_id in trono)
        return {"temporada": temporada["nome"], "divisao": c["posicaoNome"], "fragmentos": c["fragmentos"]}

    def update(self, user, body: dict) -> dict:
        current = self.player(user.username, user.id)
        prefs = self._prefs(user.id)
        if "titulo" in body:
            wanted = body.get("titulo") or None
            if wanted and wanted not in {item["id"] for item in current["opcoes"]["titulos"]}:
                raise DuelError(400, "titulo", "Esse título ainda não foi conquistado.")
            prefs["titulo"] = wanted
        if "moldura" in body:
            if body.get("moldura") not in current["opcoes"]["molduras"]:
                raise DuelError(400, "moldura", "Essa moldura ainda não foi liberada.")
            prefs["moldura"] = body["moldura"]
        if "bio" in body:
            bio = " ".join(str(body.get("bio") or "").split())
            if len(bio) > BIO_MAX:
                raise DuelError(400, "bio", f"A bio pode ter até {BIO_MAX} caracteres.")
            prefs["bio"] = bio
        self.store.update_user_prefs(user.id, {"perfil": prefs})
        return self.player(user.username, user.id)

    def character(self, character_id: str) -> dict:
        row = self._row("SELECT * FROM characters WHERE id = ?", (character_id,))
        if row is None:
            raise DuelError(404, "nao_encontrado", "Personagem não encontrado.")
        with self.store._lock:
            character = self.store._character(row)
        sheet = character.sheet or {}
        missions, peaceful = self._missions(character.user_id, character.id)
        stats = self._duel_stats(character.user_id, character.id)
        owner = self._row("SELECT username FROM users WHERE id = ?", (character.user_id,))
        return {
            "id": character.id,
            "nome": character.name,
            "dono": owner["username"] if owner else None,
            "arquetipo": character.archetype,
            "conceito": character.concept,
            "nivel": int(sheet.get("nivel") or 1),
            "racaId": sheet.get("racaId"),
            "classeId": sheet.get("classeId"),
            "subclasse": sheet.get("subclasse"),
            "retrato": sheet.get("retrato"),
            # Guilda: rank e Crônica (as escolhas que a Guilda registrou) são públicos, como o resto do perfil.
            "guilda": _guilda_do_perfil(sheet),
            "estatisticas": {
                "missoesConcluidas": missions,
                "semLuta": peaceful,
                **stats,
            },
        }


def venceu_sem_lutar(world: dict) -> bool:
    """Inimigo final superado de pé (acordo, truque, teste social). Derrubado a 0 PV é luta, mesmo marcado
    "superado" (a Prova da Guilda marcava assim antes; fichas antigas passam a contar certo sem migração)."""
    from app.engine import prova

    if isinstance(world.get("prova"), dict) and not prova.venceu_sem_lutar(world):
        return False
    return any(isinstance(e, dict) and e.get("final") and e.get("superado") and int(e.get("vida") or 0) > 0
               for e in world.get("inimigos") or [])


def _guilda_do_perfil(sheet: dict) -> dict:
    from app.guilda import GUILDA, estado

    atual = estado(sheet)
    return {"guilda": GUILDA, "rank": atual["rank"], "motivo": atual["motivo"],
            "cronica": [c.get("texto") for c in atual["cronica"][-10:] if c.get("texto")]}


# ---------------------------------------------------------------------------
# Rotas HTTP de duelos, ranqueada e perfis
# ---------------------------------------------------------------------------
def install_pvp_routes(app, store, narrator, *, authenticate, error, read_body) -> tuple[DuelService, ProfileService]:
    duels = DuelService(narrator)
    profiles = ProfileService(store, duels, narrator.now)
    app.state.duels = duels
    app.state.profiles = profiles

    def fail(exc: DuelError):
        return error(exc.status, exc.code, exc.message)

    async def run(request: Request, action):
        user = authenticate(request, store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return await action(user)
        except DuelError as exc:
            return fail(exc)

    _rota_usar_no_duelo(app, duels, run, read_body)

    @app.get("/api/duelos")
    async def listar_duelos(request: Request):
        async def act(user):
            return {"duelos": duels.list(user), "limiteAmistosos": 5}
        return await run(request, act)

    @app.post("/api/duelos")
    async def desafiar(request: Request):
        async def act(user):
            body = await read_body(request)
            return duels.invite(user, str(body.get("adversario") or ""), str(body.get("personagemId") or ""))
        return await run(request, act)

    @app.get("/api/duelos/{duel_id}")
    async def ver_duelo(duel_id: str, request: Request):
        async def act(user):
            return duels.view(user, duel_id)
        return await run(request, act)

    @app.post("/api/duelos/{duel_id}/aceitar")
    async def aceitar(duel_id: str, request: Request):
        async def act(user):
            body = await read_body(request)
            return duels.accept(user, duel_id, str(body.get("personagemId") or ""))
        return await run(request, act)

    @app.post("/api/duelos/{duel_id}/recusar")
    async def recusar(duel_id: str, request: Request):
        async def act(user):
            return duels.decline(user, duel_id)
        return await run(request, act)

    @app.post("/api/duelos/{duel_id}/turno")
    async def turno(duel_id: str, request: Request):
        async def act(user):
            termo_conduta.exigir(duels.store, user.id, DuelError)  # Fase 2, item 24: sem o aceite, nada de turno
            body = await read_body(request)
            return await duels.turn(user, duel_id, str(body.get("texto") or ""))
        return await run(request, act)

    @app.post("/api/duelos/{duel_id}/render")
    async def render(duel_id: str, request: Request):
        async def act(user):
            return duels.surrender(user, duel_id)
        return await run(request, act)

    @app.get("/api/ranqueada")
    async def ranqueada(request: Request):
        async def act(user):
            return duels.ranked_status(user)
        return await run(request, act)

    @app.post("/api/ranqueada/fila")
    async def entrar_fila(request: Request):
        async def act(user):
            body = await read_body(request)
            return duels.join_queue(user, str(body.get("personagemId") or ""))
        return await run(request, act)

    @app.post("/api/ranqueada/sair")
    async def sair_fila(request: Request):
        async def act(user):
            return duels.leave_queue(user)
        return await run(request, act)

    @app.get("/api/perfil")
    async def meu_perfil(request: Request):
        async def act(user):
            return profiles.player(user.username, user.id)
        return await run(request, act)

    @app.post("/api/perfil")
    async def editar_perfil(request: Request):
        async def act(user):
            return profiles.update(user, await read_body(request))
        return await run(request, act)

    @app.get("/api/perfil/{username}")
    async def perfil_publico(username: str, request: Request):
        async def act(user):
            return profiles.player(username, user.id)
        return await run(request, act)

    @app.get("/api/personagens/{character_id}/perfil")
    async def perfil_personagem(character_id: str, request: Request):
        async def act(user):
            return profiles.character(character_id)
        return await run(request, act)

    return duels, profiles


def _rota_usar_no_duelo(app, duels: DuelService, run, read_body) -> None:
    """D&D: o herói usa os próprios consumíveis no duelo (Fase 0, plano de 15/12)."""
    @app.post("/api/duelos/{duel_id}/usar")
    async def usar_no_duelo(duel_id: str, request: Request):
        async def act(user):
            body = await read_body(request)
            return duels.use_item(user, duel_id, str(body.get("item") or ""), str(body.get("chave") or ""))
        return await run(request, act)
