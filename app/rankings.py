"""Painel de Rankings (Fase 0): os 6 rankings, os recortes, a foto do dia e o perfil público, só pela API.

Os números são todos do servidor: a liga vem de ``app/liga.py``; nível, Pontos de Aferição (``app/guilda.py``),
conquistas (``ProfileService.achievements``), bestiário e duelos vêm do que o motor já grava. O cliente só lê.

- Uma linha por jogador em cada ranking. Nível e Poder mostram o melhor herói da conta naquele critério; Liga,
  Conquistas, Bestiário e Duelos são da conta e mostram o herói principal (o de maior nível).
- ``ranking_linhas`` guarda a linha pronta de cada jogador: a do próprio jogador é refeita a cada leitura dele e
  as de todos, quando a tabela tem mais de 10 minutos.
- ``ranking_fotos`` guarda a posição geral de cada jogador no começo do dia (Brasília) para a "variação desde
  ontem"; a foto do dia é tirada na primeira leitura depois da meia-noite, antes de refazer as linhas.
- O perfil público nunca leva atributos, itens nem poderes (a ficha é privada, decisão do Erick).
"""

from __future__ import annotations

import json
import unicodedata

from fastapi import Request
from fastapi.responses import JSONResponse

from app.engine import liga as motor
from app.liga import LigaService, cartao
from app.portraits import MAX_BYTES as FOTO_MAX_BYTES
from app.portraits import is_gallery_id, remove_upload, save_upload
from app.vitrine import MOLDURAS_LIGA, TITULOS_LIGA, Vitrine, VitrineErro, foto_valida

RANKINGS = ("liga", "nivel", "poder", "conquistas", "bestiario", "duelos")
# As abas do painel: as pontuações por conta (RANKINGS, que também viram placas do perfil) e a Torre Infinita, que é
# recorde por herói (o quadro Solo de app/torre_ranking.py, cartão 215) e não vira placa.
CATALOGO = (*RANKINGS, "torre")
NOMES = {"liga": "Liga Ranqueada", "nivel": "Nível e XP", "poder": "Poder", "conquistas": "Conquistas",
         "bestiario": "Bestiário", "duelos": "Duelos", "torre": "Torre Infinita"}
# O rótulo da aba e da placa do perfil. O catálogo (/api/rankings/temporada) é a única fonte das listas: o painel
# desenha uma aba por item dele (cartão 168, auditoria 141-A10: nenhuma lista sem aba, nenhuma aba sem lista).
CURTOS = {"liga": "Liga", "nivel": "Nível", "poder": "Poder", "conquistas": "Conquistas", "bestiario": "Bestiário",
          "duelos": "Duelos", "torre": "Torre"}
MUNDOS_RECORTE = ("Metrônomo", "Aquarela", "Cinzário", "Avesso", "Rasgo")
RANKS_RECORTE = ("E", "D", "C", "B", "A", "S")
HONRA = {"NORMAL": 10, "RARA": 25, "EPICA": 50, "LENDARIA": 100}
TOPO = 100
FRESCOR_SEGUNDOS = 600
FOTOS_DIAS = 8

SCHEMA = """
CREATE TABLE IF NOT EXISTS ranking_linhas (
    ranking TEXT NOT NULL,
    user_id TEXT NOT NULL,
    valor INTEGER NOT NULL,
    d1 INTEGER NOT NULL DEFAULT 0,
    d2 INTEGER NOT NULL DEFAULT 0,
    d3 INTEGER NOT NULL DEFAULT 0,
    personagem_id TEXT,
    heroi TEXT NOT NULL DEFAULT '',
    mundo TEXT NOT NULL DEFAULT '',
    rank_guilda TEXT NOT NULL DEFAULT '',
    atualizado_em INTEGER NOT NULL,
    raca TEXT NOT NULL DEFAULT '',
    corpo TEXT NOT NULL DEFAULT '',
    moldura TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (ranking, user_id)
);
CREATE TABLE IF NOT EXISTS ranking_fotos (
    dia TEXT NOT NULL,
    ranking TEXT NOT NULL,
    user_id TEXT NOT NULL,
    posicao INTEGER NOT NULL,
    PRIMARY KEY (dia, ranking, user_id)
);
"""

# Ordem de cada ranking sobre (valor, d1, d2, d3): +1 maior primeiro, -1 menor primeiro. O nome fecha o desempate.
ORDEM = {
    "nivel": (1, 1, -1, 0),       # nível, XP total, herói criado antes
    "poder": (1, 1, 1, 1),        # Pontos de Aferição, nível, pontos de feitos, XP total
    "conquistas": (1, 1, -1, 0),  # pontos de honra, mais conquistas, quem fez a última antes
    "bestiario": (1, 1, 1, -1),   # espécies, mais estudadas, mais vencidas, quem registrou a última antes
    "duelos": (1, -1, 1, 0),      # vitórias, menos derrotas, mais vitórias ranqueadas
}


class RankingErro(Exception):
    def __init__(self, status: int, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.status, self.codigo, self.mensagem = status, codigo, mensagem


def _fold(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn").casefold().strip()


def mundo_do_recorte(nome: str) -> str:
    """'o Rasgo' -> 'Rasgo'; mundos fora dos 5 do recorte -> ''."""
    alvo = _fold(nome).removeprefix("o ")
    return next((m for m in MUNDOS_RECORTE if _fold(m) == alvo), "")


def chave_de_ordem(ranking: str, linha: dict) -> tuple:
    sinais = ORDEM[ranking]
    numeros = tuple(-s * int(linha[c]) for s, c in zip(sinais, ("valor", "d1", "d2", "d3")))
    return (*numeros, _fold(linha["usuario"]))


def _heroi(row, store) -> dict:
    ficha = store._character(row)
    sheet = ficha.sheet or {}
    return {"id": ficha.id, "nome": ficha.name, "sheet": sheet, "attributes": ficha.attributes,
            "nivel": int(sheet.get("nivel") or 1), "xp": int(sheet.get("xp") or 0), "criado": int(row["created_at"] or 0)}


class RankingService:
    def __init__(self, store, liga: LigaService, profiles, amigos, settings, now):
        self.store, self.liga, self.profiles, self.amigos, self.settings, self.now = store, liga, profiles, amigos, settings, now
        self.db = store._db
        self._ultima_geral = 0
        self.vitrine = Vitrine(store, profiles, now)
        with store._lock:
            self.db.executescript(SCHEMA)
            colunas = {r[1] for r in self.db.execute("PRAGMA table_info(ranking_linhas)").fetchall()}
            for coluna in ("raca", "corpo", "moldura"):  # Fase 1: o avatar da linha (tabela criada na Fase 0)
                if coluna not in colunas:
                    self.db.execute(f"ALTER TABLE ranking_linhas ADD COLUMN {coluna} TEXT NOT NULL DEFAULT ''")
            self.db.commit()

    def _rows(self, sql: str, args=()) -> list:
        with self.store._lock:
            return self.db.execute(sql, args).fetchall()

    def _dia(self, now: int) -> str:
        from app.plans import day_key

        return day_key(now, int(getattr(self.settings, "day_offset_hours", -3)))

    # ------------------------------------------------------------------ mundo e herói da linha
    def _mundo_do_heroi(self, user_id: str, character_id: str) -> str:
        """Onde o herói concluiu mais conteúdo entre os 5 mundos do recorte (empate: o mais recente)."""
        from app.bestiario import mundo_do_lugar
        from app.grupo_historias import historia_por_id

        contagem: dict[str, list[int]] = {}

        def contar(lugar: str, quando: int) -> None:
            mundo = mundo_do_recorte(mundo_do_lugar(lugar, ""))
            if mundo:
                atual = contagem.setdefault(mundo, [0, 0])
                atual[0] += 1
                atual[1] = max(atual[1], quando)

        for r in self._rows("SELECT world_json, updated_at FROM sagas WHERE user_id = ? AND character_id = ?", (user_id, character_id)):
            try:
                mundo = json.loads(r["world_json"] or "{}")
            except ValueError:
                continue
            if mundo.get("objetivoStatus") == "concluida":
                contar(str(mundo.get("lugar") or ""), int(r["updated_at"] or 0))
        for r in self._rows("""SELECT g.script_id, g.updated_at FROM grupos g JOIN grupo_membros m ON m.grupo_id = g.id
                               WHERE m.user_id = ? AND m.character_id = ? AND g.resultado = 'vitoria'""", (user_id, character_id)):
            campanha = historia_por_id(r["script_id"])
            if campanha is not None:
                contar(campanha.place, int(r["updated_at"] or 0))
        if not contagem:
            return ""
        return max(contagem.items(), key=lambda par: (par[1][0], par[1][1]))[0]

    def _linha_heroi(self, user_id: str, heroi: dict) -> dict:
        from app.guilda import estado

        return {"personagem_id": heroi["id"], "heroi": heroi["nome"], "mundo": self._mundo_do_heroi(user_id, heroi["id"]),
                "rank_guilda": estado(heroi["sheet"])["rank"] or "", "raca": str(heroi["sheet"].get("racaId") or ""),
                "corpo": str(heroi["sheet"].get("corpo") or "")}

    # ------------------------------------------------------------------ as linhas de um jogador
    def _calcular(self, user_id: str) -> dict[str, dict]:
        from app.guilda import avaliar

        herois = [_heroi(r, self.store) for r in self._rows(
            "SELECT * FROM characters WHERE user_id = ? AND apagado_em IS NULL ORDER BY created_at", (user_id,))]
        if not herois:
            return {}
        melhor = min(herois, key=lambda h: (-h["nivel"], -h["xp"], h["criado"]))
        principal = self._linha_heroi(user_id, melhor)
        linhas = {"nivel": {"valor": melhor["nivel"], "d1": melhor["xp"], "d2": melhor["criado"], "d3": 0, **principal}}
        poderes = []
        for h in herois:
            pontos = avaliar(h["sheet"], h["attributes"])["pontos"]
            poderes.append((pontos["total"], h["nivel"], pontos["feitos"], h["xp"], h))
        p = max(poderes, key=lambda t: t[:4])
        linhas["poder"] = {"valor": p[0], "d1": p[1], "d2": p[2], "d3": p[3],
                           **(principal if p[4] is melhor else self._linha_heroi(user_id, p[4]))}
        conquistas = [c for c in self.profiles.achievements(user_id) if c["desbloqueada"]]
        linhas["conquistas"] = {"valor": sum(HONRA.get(c["raridade"], 0) for c in conquistas), "d1": len(conquistas),
                                "d2": max((int(c["em"] or 0) for c in conquistas), default=0), "d3": 0, **principal}
        b = self._rows("""SELECT COUNT(*) AS n, COALESCE(SUM(CASE WHEN estudada > 0 THEN 1 ELSE 0 END), 0) AS est, COALESCE(SUM(CASE WHEN derrotada > 0 THEN 1 ELSE 0 END), 0) AS ven,
                                 COALESCE(MAX(encontrada_em), 0) AS ult FROM bestiario WHERE user_id = ?""", (user_id,))[0]
        linhas["bestiario"] = {"valor": int(b["n"]), "d1": int(b["est"]), "d2": int(b["ven"]), "d3": int(b["ult"]), **principal}
        d = self.profiles._duel_stats(user_id)
        linhas["duelos"] = {"valor": d["vitorias"], "d1": d["derrotas"], "d2": d["vitoriasRanqueadas"], "d3": 0, **principal}
        return linhas

    def atualizar_jogador(self, user_id: str) -> None:
        linhas = self._calcular(user_id)
        now = self.now()
        moldura = self.vitrine._salva(user_id)["moldura"]  # validada ao salvar; as de liga e de conquista não se perdem
        with self.store._lock, self.db:
            self.db.execute("DELETE FROM ranking_linhas WHERE user_id = ?", (user_id,))
            for ranking, l in linhas.items():
                self.db.execute(
                    """INSERT INTO ranking_linhas (ranking, user_id, valor, d1, d2, d3, personagem_id, heroi, mundo, rank_guilda, atualizado_em,
                                                   raca, corpo, moldura)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (ranking, user_id, int(l["valor"]), int(l["d1"]), int(l["d2"]), int(l["d3"]), l["personagem_id"], l["heroi"],
                     l["mundo"], l["rank_guilda"], now, l["raca"], l["corpo"], moldura))

    def atualizar_todos(self) -> None:
        for r in self._rows("SELECT id FROM users"):
            self.atualizar_jogador(r["id"])
        self._ultima_geral = self.now()

    def _preparar(self, user_id: str | None) -> None:
        """Foto do dia (antes de mexer nas linhas), linhas de todos se velhas, e as do próprio jogador sempre."""
        self._foto_do_dia()
        if self.now() - self._ultima_geral >= FRESCOR_SEGUNDOS:
            self.atualizar_todos()
        elif user_id:
            self.atualizar_jogador(user_id)

    # ------------------------------------------------------------------ listas ordenadas (geral)
    def _fotos_de_perfil(self) -> dict[str, dict]:
        """A foto de perfil de quem escolheu uma (Minha vitrine), numa leitura só."""
        saida = {}
        for r in self._rows("SELECT id, prefs_json FROM users WHERE prefs_json LIKE '%\"foto\"%'"):
            try:
                foto = foto_valida((json.loads(r["prefs_json"] or "{}").get("vitrine") or {}).get("foto"))
            except (ValueError, AttributeError):
                foto = None
            if foto:
                saida[r["id"]] = foto
        return saida

    def _linhas(self, ranking: str) -> list[dict]:
        if ranking == "liga":
            return self._linhas_liga()
        rows = self._rows("""SELECT l.*, u.username FROM ranking_linhas l JOIN users u ON u.id = l.user_id
                             WHERE l.ranking = ?""", (ranking,))
        fotos = self._fotos_de_perfil()
        linhas = [{"userId": r["user_id"], "usuario": r["username"], "valor": r["valor"], "d1": r["d1"], "d2": r["d2"], "d3": r["d3"],
                   "heroi": r["heroi"], "mundo": r["mundo"], "rankGuilda": r["rank_guilda"], "raca": r["raca"], "corpo": r["corpo"],
                   "moldura": r["moldura"] or "simples", "foto": fotos.get(r["user_id"])} for r in rows]
        return sorted(linhas, key=lambda l: chave_de_ordem(ranking, l))

    def _linhas_liga(self) -> list[dict]:
        temporada = self.liga.temporada()
        if temporada is None:
            return []
        principal = {r["user_id"]: r for r in self._rows("SELECT * FROM ranking_linhas WHERE ranking = 'nivel'")}
        fotos = self._fotos_de_perfil()
        ordenados = LigaService.ordenar(self.liga.jogadores(temporada["id"]))
        trono = {j["userId"] for j in LigaService.trono(ordenados)}
        for uid in trono:  # o banner "Trono Vazio" fica para sempre, mesmo depois de sair do trono
            self.vitrine.ganhar(uid, "trono")
        saida = []
        for j in ordenados:
            p = principal.get(j["userId"])
            c = cartao(j["estado"], no_trono=j["userId"] in trono)
            saida.append({"userId": j["userId"], "usuario": j["usuario"], "valor": j["escada"], "heroi": p["heroi"] if p else "",
                          "mundo": p["mundo"] if p else "", "rankGuilda": p["rank_guilda"] if p else "",
                          "raca": p["raca"] if p else "", "corpo": p["corpo"] if p else "", "moldura": (p["moldura"] if p else "") or "simples",
                          "foto": fotos.get(j["userId"]),
                          "liga": c["liga"], "posicaoNome": c["posicaoNome"], "fragmentos": c["fragmentos"], "trono": c["trono"],
                          "totalTemporada": c["totalTemporada"], "vitorias": c["vitorias"], "derrotas": c["derrotas"]})
        return saida

    # ------------------------------------------------------------------ foto do dia e variação
    def _foto_do_dia(self) -> None:
        dia = self._dia(self.now())
        if self._rows("SELECT 1 FROM ranking_fotos WHERE dia = ? LIMIT 1", (dia,)):
            return
        antigo = self._dia(self.now() - FOTOS_DIAS * 86400)
        linhas = []
        for ranking in RANKINGS:
            linhas += [(dia, ranking, l["userId"], i) for i, l in enumerate(self._linhas(ranking), start=1)]
        with self.store._lock, self.db:
            self.db.execute("DELETE FROM ranking_fotos WHERE dia < ?", (antigo,))
            # Ninguém no jogo ainda: uma linha marcadora para não refazer a foto a cada leitura do dia.
            self.db.executemany("INSERT OR IGNORE INTO ranking_fotos (dia, ranking, user_id, posicao) VALUES (?,?,?,?)",
                                linhas or [(dia, "_", "_", 0)])

    def _fotos(self, ranking: str) -> dict[str, int]:
        dia = self._dia(self.now())
        return {r["user_id"]: r["posicao"] for r in self._rows("SELECT user_id, posicao FROM ranking_fotos WHERE dia = ? AND ranking = ?",
                                                               (dia, ranking))}

    # ------------------------------------------------------------------ recortes
    def _filtro(self, recorte: str, user_id: str):
        recorte = (recorte or "geral").strip()
        if recorte == "geral":
            return None
        tipo, _, valor = recorte.partition(":")
        if tipo == "mundo":
            mundo = mundo_do_recorte(valor)
            if not mundo:
                raise RankingErro(400, "recorte", "Mundo desconhecido. Use Metrônomo, Aquarela, Cinzário, Avesso ou Rasgo.")
            return lambda l: l["mundo"] == mundo
        if tipo == "guilda":
            rank = valor.strip().upper()
            if rank not in RANKS_RECORTE:
                raise RankingErro(400, "recorte", "Rank de Guilda desconhecido. Use E, D, C, B, A ou S.")
            return lambda l: l["rankGuilda"] == rank
        if tipo == "amigos":
            ids = set(self.amigos._ids_amigos(user_id)) | {user_id} if self.amigos else {user_id}
            return lambda l: l["userId"] in ids
        raise RankingErro(400, "recorte", "Recorte desconhecido. Use geral, mundo:<nome>, guilda:<rank> ou amigos.")

    # ------------------------------------------------------------------ leitura pública
    def listar(self, user, ranking: str, recorte: str = "geral", limite: int = TOPO) -> dict:
        if ranking == "torre":
            return self._listar_torre(user, recorte, limite)
        if ranking not in RANKINGS:
            raise RankingErro(404, "ranking", "Ranking desconhecido.")
        filtro = self._filtro(recorte, user.id)
        self._preparar(user.id)
        todas = self._linhas(ranking)
        if ranking != "liga":
            todas = [l for l in todas if l["valor"] > 0 or l["userId"] == user.id]
            # A liga de cada um vai junto (emblema do pódio, chip e cor da moldura), lida da mesma ordem da Liga.
            ligas = {l["userId"]: (l["liga"], l["posicaoNome"], l["trono"]) for l in self._linhas_liga()}
            todas = [{**l, "liga": ligas[l["userId"]][0], "posicaoNome": ligas[l["userId"]][1], "trono": ligas[l["userId"]][2]}
                     if l["userId"] in ligas else l for l in todas]
        if filtro is not None:
            todas = [l for l in todas if filtro(l)]
        fotos = self._fotos(ranking) if (recorte or "geral") == "geral" else {}
        saida = []
        for pos, l in enumerate(todas, start=1):
            antes = fotos.get(l["userId"])
            saida.append({**_publica(l), "posicao": pos, "voce": l["userId"] == user.id,
                          "variacao": (antes - pos) if antes else None, "novo": bool(fotos) and antes is None})
        eu = next((l for l in saida if l["voce"]), None)
        limite = max(1, min(TOPO, int(limite or TOPO)))
        return {"ranking": ranking, "nome": NOMES[ranking], "recorte": recorte or "geral", "temporada": self.liga.temporada(),
                "total": len(saida), "linhas": saida[:limite], "eu": eu, "euForaDoTopo": bool(eu and eu["posicao"] > limite)}

    def _listar_torre(self, user, recorte: str, limite: int) -> dict:
        """A Torre Infinita: o quadro Solo da temporada (``torre_ranking.quadro``, a ordem andar → turnos → data) no
        formato das outras listas. Quem é cada herói (conta, Via/classe e nível) vem da ficha atual, como o módulo
        monta. Sem recortes: a Torre é por herói, não por conta."""
        from app import torre_ranking

        if (recorte or "geral") != "geral":
            raise RankingErro(400, "recorte", "A Torre não tem recortes: ela mostra o quadro geral.")
        limite = max(1, min(TOPO, int(limite or TOPO)))
        # shortcut: "eu" só dentro do topo 100 (o quadro é por herói, a conta pode ter vários); fora dele, sem âncora.
        q = torre_ranking.quadro(self.store, torre_ranking.SOLO, liga=self.liga, limite=limite)
        linhas = []
        for r in q["linhas"]:
            h = r.get("heroi") or {}
            linhas.append({"posicao": r["posicao"], "usuario": h.get("usuario") or "", "heroi": h.get("nome") or "",
                           "voce": bool(h.get("usuario")) and h.get("usuario") == user.username, "valor": r["andar"],
                           "andar": r["andar"], "turnos": r["turnos"], "classe": h.get("classe") or "",
                           "via": h.get("via") or "", "nivel": h.get("nivel"), "variacao": None, "novo": False,
                           # Cartão 383: a Torre é por herói, então o avatar é o dele (não a vitrine da conta).
                           "raca": h.get("racaId") or "", "corpo": h.get("corpo") or "",
                           "foto": foto_valida(h.get("retrato"))})
        eu = next((l for l in linhas if l["voce"]), None)
        return {"ranking": "torre", "nome": NOMES["torre"], "recorte": "geral", "temporada": self.liga.temporada(),
                "total": q["total"], "linhas": linhas, "eu": eu, "euForaDoTopo": False}

    def _posicoes(self, user_id: str) -> dict:
        saida = {}
        for ranking in RANKINGS:
            todas = self._linhas(ranking)
            if ranking != "liga":
                todas = [l for l in todas if l["valor"] > 0 or l["userId"] == user_id]
            fotos = self._fotos(ranking)
            pos = next((i for i, l in enumerate(todas, start=1) if l["userId"] == user_id), None)
            linha = todas[pos - 1] if pos else None
            antes = fotos.get(user_id)
            saida[ranking] = {"nome": NOMES[ranking], "curto": CURTOS[ranking], "posicao": pos, "de": len(todas), "valor": linha["valor"] if linha else None,
                              "variacao": (antes - pos) if (antes and pos) else None}
        return saida

    def _liga_do(self, user_id: str) -> dict | None:
        temporada = self.liga.temporada()
        if temporada is None:
            return None
        ordenados = LigaService.ordenar(self.liga.jogadores(temporada["id"]))
        no_trono = user_id in {j["userId"] for j in LigaService.trono(ordenados)}
        return {**cartao(self.liga.estado(user_id, temporada), no_trono=no_trono),
                "ultimas": self.liga.ultimas(user_id, temporada["id"])}

    def eu(self, user) -> dict:
        self._preparar(user.id)
        return {"temporada": self.liga.temporada(), "liga": self._liga_do(user.id), "posicoes": self._posicoes(user.id),
                "rival": self._rival(user.id)}

    def pos_partida(self, user) -> dict:
        """Pós-partida (Fase 2): as partidas ranqueadas que você ainda não viu e a sua liga agora.
        Ler não marca como visto: a tela marca com POST /api/rankings/pos-partida/visto quando mostra."""
        partidas = self.liga.pendentes(user.id)
        if not partidas:
            return {"partidas": [], "liga": None}
        return {"partidas": partidas, "liga": self._liga_do(user.id)}

    def pos_partida_visto(self, user, corpo) -> dict:
        """Marca como vistas as partidas que a tela mostrou ({"ids": [...]}; sem lista, todas)."""
        ids = corpo.get("ids") if isinstance(corpo, dict) else None
        lista = [i for i in ids if isinstance(i, int)] if isinstance(ids, list) else None
        return {"vistas": self.liga.marcar_vistas(user.id, lista)}

    def _rival(self, user_id: str) -> dict | None:
        """Quem está logo acima na Liga e quantos Fragmentos faltam para passar (empate fica com quem chegou antes: +1)."""
        todas = self._linhas_liga()
        pos = next((i for i, l in enumerate(todas) if l["userId"] == user_id), None)
        if not pos:
            return None
        acima, eu = todas[pos - 1], todas[pos]
        return {"usuario": acima["usuario"], "heroi": acima["heroi"], "raca": acima["raca"], "corpo": acima["corpo"],
                "moldura": acima["moldura"], "foto": acima["foto"], "liga": acima["liga"], "posicao": pos,
                "faltam": acima["valor"] - eu["valor"] + 1,
                "voce": {"heroi": eu["heroi"], "raca": eu["raca"], "corpo": eu["corpo"], "moldura": eu["moldura"], "foto": eu["foto"]}}

    def ligas(self, user) -> dict:
        temporada = self.liga.temporada()
        ordenados = LigaService.ordenar(self.liga.jogadores(temporada["id"])) if temporada else []
        trono = LigaService.trono(ordenados)
        meu = self.liga.estado(user.id, temporada) if temporada else None
        por_liga = [0] * len(motor.LIGAS)
        for j in ordenados:
            por_liga[j["estado"]["liga"]] += 1
        cartoes = []
        for i, (lid, nome, por_div) in enumerate(motor.LIGAS):
            cartoes.append({"id": lid, "nome": nome, "divisoes": list(motor.DIVISOES) if por_div else [],
                            "fragmentosPorDivisao": por_div or None, "jogadores": por_liga[i],
                            "voceEsta": bool(meu and meu["liga"] == i and user.id not in {j["userId"] for j in trono}),
                            "derrotaNaoTira": i == motor.RECRUTA, "recompensa": recompensa_da_liga(i)})
        cartoes.append({"id": motor.TRONO[0], "nome": motor.TRONO[1], "divisoes": [], "fragmentosPorDivisao": None,
                        "jogadores": len(trono), "vagas": motor.VAGAS_TRONO, "voceEsta": user.id in {j["userId"] for j in trono},
                        "derrotaNaoTira": False, "recompensa": {"banner": "Trono Vazio"},
                        "nomes": [{"usuario": j["usuario"], "fragmentos": j["estado"]["fragmentos"]} for j in trono]})
        return {"temporada": temporada, "ligas": cartoes}

    def perfil(self, user, nome: str) -> dict:
        """Perfil público: nunca atributos, itens nem poderes (a ficha é privada)."""
        alvo = self.store.user_by_username(" ".join(str(nome or "").split()))
        if alvo is None:
            raise RankingErro(404, "nao_encontrado", "Jogador não encontrado.")
        self._preparar(alvo.id)
        if alvo.id != user.id:
            self.atualizar_jogador(user.id)
        base = self.profiles.player(alvo.username, user.id)
        conquistas = sorted((c for c in base["conquistas"] if c["desbloqueada"]),
                            key=lambda c: (-HONRA.get(c["raridade"], 0), -(c["em"] or 0)))
        temporada = self.liga.temporada()
        liga = self._liga_do(alvo.id)
        return {
            "usuario": base["usuario"], "voce": alvo.id == user.id, "membroDesde": base["membroDesde"],
            "titulo": base["titulo"], "moldura": base["moldura"],
            "heroiPrincipal": self._heroi_principal(alvo.id),
            "vitrine": self.vitrine.atual(alvo.id),
            "liga": liga, "temporada": temporada,
            "posicoes": self._posicoes(alvo.id),
            "conquistas": [{"id": c["id"], "titulo": c["titulo"], "raridade": c["raridade"], "em": c["em"]} for c in conquistas],
            "historico": {
                "ultimasRanqueadas": self.liga.ultimas(alvo.id),
                "herois": self._herois_mais_jogados(alvo.id),
                "liga": {"vitorias": liga["vitorias"], "derrotas": liga["derrotas"]} if liga else None,
                "duelos": {"vitorias": base["estatisticas"]["vitorias"], "derrotas": base["estatisticas"]["derrotas"]},
            },
            "amizade": self.amigos.relacao(user.id, alvo.id) if self.amigos else "",
            "pedidoId": self._pedido_entre(user.id, alvo.id),
        }

    def _heroi_principal(self, user_id: str) -> dict | None:
        """O herói de maior nível: nome, rank, mundo e aparência (nada da ficha)."""
        rows = self._rows("SELECT heroi, valor, rank_guilda, mundo, raca, corpo FROM ranking_linhas WHERE ranking = 'nivel' AND user_id = ?",
                          (user_id,))
        if not rows:
            return None
        r = rows[0]
        # O nível é o valor da linha de Nível (o numeral da carta da moldura na vitrine).
        return {"nome": r["heroi"], "nivel": int(r["valor"]), "rankGuilda": r["rank_guilda"], "mundo": r["mundo"],
                "racaId": r["raca"], "corpo": r["corpo"]}

    def _pedido_entre(self, eu: str, outro: str) -> int | None:
        """O convite de amizade pendente entre os dois (para "Aceitar", "Recusar" ou "Desfazer" no perfil)."""
        rows = self._rows("""SELECT id FROM amizade_pedidos WHERE (de_user_id = ? AND para_user_id = ?) OR (de_user_id = ? AND para_user_id = ?)
                             ORDER BY id DESC LIMIT 1""", (eu, outro, outro, eu)) if self.amigos else []
        return int(rows[0]["id"]) if rows else None

    def minha_vitrine(self, user) -> dict:
        opcoes = self.vitrine.opcoes(user.id)
        self._preparar(user.id)
        return {"usuario": user.username, "heroiPrincipal": self._heroi_principal(user.id), "liga": self._liga_do(user.id),
                "atual": self.vitrine.atual(user.id, opcoes), "opcoes": opcoes,
                "limites": {"destaques": 3, "cosmeticos": 3}}

    def salvar_vitrine(self, user, pedido: dict) -> dict:
        try:
            self.vitrine.salvar(user.id, pedido if isinstance(pedido, dict) else {})
        except VitrineErro as exc:
            raise RankingErro(400, "vitrine_" + exc.peca, exc.mensagem) from exc
        self.atualizar_jogador(user.id)
        return self.minha_vitrine(user)

    def trocar_foto(self, user, foto: dict | None) -> dict:
        antiga = self.vitrine.trocar_foto(user.id, foto)
        if antiga and antiga != foto_valida(foto):
            remove_upload(self.settings.database_path, antiga)
        return self.minha_vitrine(user)

    def _herois_mais_jogados(self, user_id: str) -> list[dict]:
        """Até 3 heróis, por missões e noites jogadas. Só nome, classe e nível (nada da ficha)."""
        contas: dict[str, int] = {}
        for r in self._rows("SELECT character_id, COUNT(*) AS n FROM sagas WHERE user_id = ? GROUP BY character_id", (user_id,)):
            contas[r["character_id"]] = contas.get(r["character_id"], 0) + int(r["n"])
        for r in self._rows("""SELECT m.character_id, COUNT(*) AS n FROM grupo_membros m JOIN grupos g ON g.id = m.grupo_id
                               WHERE m.user_id = ? AND g.state IN ('ativo', 'encerrado') AND m.character_id IS NOT NULL
                               GROUP BY m.character_id""", (user_id,)):
            contas[r["character_id"]] = contas.get(r["character_id"], 0) + int(r["n"])
        herois = [_heroi(r, self.store) for r in self._rows(
            "SELECT * FROM characters WHERE user_id = ? AND apagado_em IS NULL", (user_id,))]
        herois.sort(key=lambda h: (-contas.get(h["id"], 0), -h["nivel"], h["criado"]))
        return [{"nome": h["nome"], "classe": str(h["sheet"].get("classe") or ""), "nivel": h["nivel"], "partidas": contas.get(h["id"], 0)}
                for h in herois[:3]]


def recompensa_da_liga(liga: int) -> dict:
    """O que a Minha vitrine dá a quem chega nesta liga (só visual): título e moldura. A Recruta não dá nada."""
    saida = {}
    titulo = next((nome for _tid, nome, n in TITULOS_LIGA if n == liga), None)
    moldura = next((nome for _mid, nome, n in MOLDURAS_LIGA if n == liga), None)
    if titulo:
        saida["titulo"] = titulo
    if moldura:
        saida["moldura"] = moldura
    return saida


def _publica(linha: dict) -> dict:
    """Uma linha da lista sem os ids internos de desempate."""
    return {k: v for k, v in linha.items() if k not in {"userId", "d1", "d2", "d3"}}


async def _foto_do_pedido(request: Request, database_path: str, read_body) -> tuple[dict | None, tuple[int, str] | None]:
    """A foto pedida: a imagem enviada (gravada com os retratos), uma gravura da galeria ou None para remover.
    Devolve (foto, None) ou (None, (status, mensagem))."""
    tipo = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
    if tipo.startswith("image/"):
        grande = (413, "Imagem grande demais (máximo 2 MB).")
        declarado = request.headers.get("content-length")
        if declarado and declarado.isdigit() and int(declarado) > FOTO_MAX_BYTES:
            return None, grande
        dados = bytearray()
        async for pedaco in request.stream():
            dados += pedaco
            if len(dados) > FOTO_MAX_BYTES:
                return None, grande
        foto, erro = save_upload(database_path, bytes(dados))
        return (foto, None) if foto else (None, (400, erro))
    corpo = await read_body(request)
    corpo = corpo if isinstance(corpo, dict) else {}
    if corpo.get("remover"):
        return None, None
    galeria = str(corpo.get("galeria") or "").strip()
    if not is_gallery_id(galeria):
        return None, (400, "Escolha uma gravura da galeria ou envie uma imagem.")
    return {"tipo": "galeria", "id": galeria}, None


def _rotas_pos_partida(app, servico: RankingService, run, read_body) -> None:
    """Pós-partida da liga (Fase 2): ler as partidas não vistas e marcar as que a tela mostrou."""

    @app.get("/api/rankings/pos-partida")
    async def rankings_pos_partida(request: Request):
        return await run(request, servico.pos_partida)

    @app.post("/api/rankings/pos-partida/visto")
    async def rankings_pos_partida_visto(request: Request):
        corpo = await read_body(request)
        return await run(request, lambda user: servico.pos_partida_visto(user, corpo))


def instalar_rotas(app, servico: RankingService, *, authenticate, error, read_body) -> None:
    async def run(request: Request, fn):
        user = authenticate(request, servico.store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return JSONResponse(fn(user), headers={"Cache-Control": "no-store"})
        except RankingErro as exc:
            return error(exc.status, exc.codigo, exc.mensagem)

    @app.get("/api/rankings/temporada")
    async def rankings_temporada(request: Request):
        return await run(request, lambda user: {"temporada": servico.liga.temporada(), "rankings": [
            {"id": r, "nome": NOMES[r], "curto": CURTOS[r]} for r in CATALOGO], "mundos": list(MUNDOS_RECORTE), "ranks": list(RANKS_RECORTE)})

    @app.get("/api/rankings/ligas")
    async def rankings_ligas(request: Request):
        return await run(request, servico.ligas)

    @app.get("/api/rankings/eu")
    async def rankings_eu(request: Request):
        return await run(request, servico.eu)

    _rotas_pos_partida(app, servico, run, read_body)

    @app.get("/api/rankings/vitrine")
    async def rankings_vitrine(request: Request):
        return await run(request, servico.minha_vitrine)

    @app.post("/api/rankings/vitrine")
    async def rankings_vitrine_salvar(request: Request):
        corpo = await read_body(request)
        return await run(request, lambda user: servico.salvar_vitrine(user, corpo))

    @app.post("/api/rankings/vitrine/foto")
    async def rankings_vitrine_foto(request: Request):
        """Foto de perfil: a imagem (já recortada em círculo no navegador), uma gravura da galeria ou remover.
        O servidor confere a assinatura do arquivo e o tamanho; o Content-Type do cliente não basta."""
        user = authenticate(request, servico.store)
        if isinstance(user, JSONResponse):
            return user
        foto, falha = await _foto_do_pedido(request, servico.settings.database_path, read_body)
        if falha:
            return error(falha[0], "foto", falha[1])
        return await run(request, lambda u: servico.trocar_foto(u, foto))

    @app.get("/api/rankings/perfil/{nome}")
    async def rankings_perfil(nome: str, request: Request):
        return await run(request, lambda user: servico.perfil(user, nome))

    @app.get("/api/rankings/{ranking}")
    async def rankings_lista(ranking: str, request: Request, recorte: str = "geral", limite: int = TOPO):
        return await run(request, lambda user: servico.listar(user, ranking, recorte, limite))
