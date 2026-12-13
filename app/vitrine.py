"""Minha vitrine (Painel de Rankings, Fase 1): o que o perfil público exibe, escolhido entre o que a conta conquistou.

Só visual: foto de perfil, banner, títulos, moldura, conquistas em destaque, cosméticos exibidos e conjunto de dados. Nada daqui
é lido pelo motor de combate (raridade não multiplica poder; Diamante continua cosmético).

- O servidor confere cada peça ao salvar: o que não é da conta é recusado com o motivo e nada é gravado.
- Peças ganhas jogando mostram a condição quando ainda não foram conquistadas, sem preço. Peças da Loja só
  aparecem para quem já as tem.
- Fica em ``prefs.vitrine`` da conta. Título e moldura também vão para ``prefs.perfil`` (o perfil antigo lê lá).
- ``vitrine_ganhos`` guarda o que não dá para recalcular depois (ter sentado no Trono Vazio).
"""

from __future__ import annotations

from app.catalog import RACES
from app.engine import liga as motor
from app.portraits import FILE_NAME as FOTO_ARQUIVO
from app.portraits import gallery_portrait, is_gallery_id

MAX_DESTAQUES = 3
MAX_COSMETICOS = 3
ENCAIXES_EXIBIDOS = ("selo", "marcador", "moldura")

SCHEMA = """
CREATE TABLE IF NOT EXISTS vitrine_ganhos (
    user_id TEXT NOT NULL,
    peca TEXT NOT NULL,
    em INTEGER NOT NULL,
    PRIMARY KEY (user_id, peca)
);
"""

# Banners: (id, nome, como ganha). Os de mundo vêm do prêmio "mundo completo" do bestiário.
MUNDOS_BANNER = (("aquarela", "Aquarela"), ("metronomo", "Metrônomo"), ("cinzario", "Cinzário"), ("avesso", "Avesso"),
                 ("rasgo", "o Rasgo"))
BANNERS = (
    ("lasca", "Lasca Partida", "Todos começam com ela."),
    ("mundo_aquarela", "Aquarela", "Complete o bestiário da Aquarela."),
    ("mundo_metronomo", "Metrônomo", "Complete o bestiário do Metrônomo."),
    ("mundo_cinzario", "Cinzário", "Complete o bestiário do Cinzário."),
    ("mundo_avesso", "Avesso", "Complete o bestiário do Avesso."),
    ("mundo_rasgo", "O Rasgo", "Complete o bestiário do Rasgo."),
    ("arremate", "Selo do Arremate", "Leve um herói ao rank A na Guilda."),
    ("trono", "Trono Vazio", "Sente no Trono Vazio numa temporada."),
)
# Títulos e molduras de liga: pela maior liga alcançada em qualquer temporada.
TITULOS_LIGA = (("liga_andarilho", "Andarilho dos Mundos", 1), ("liga_guardiao", "Guardião das Fendas", 2),
                ("liga_veterano", "Veterano da Guilda", 3), ("liga_mestre", "Mestre de Mesa", 4),
                ("liga_lenda", "Lenda Viva", motor.LENDAS))
MOLDURAS_LIGA = (("fenda", "Moldura da Fenda", 2), ("mesa", "Moldura da Mesa", 4), ("lenda", "Moldura da Lenda", motor.LENDAS))
MOLDURAS_BASE = {"simples": "Simples", "ouro": "Ouro", "carmim": "Carmim"}
MOLDURAS_BASE_CONDICAO = {"ouro": "Desbloqueie 5 conquistas.", "carmim": "Vença um duelo ranqueado."}


# Foto de perfil da galeria do jogo: as gravuras de raça (e o estudo neutro). O upload fica com os retratos.
FOTOS_GALERIA = (("neutro", "Estudo"),) + tuple((f"raca:{r['id']}", r["nome"]) for r in RACES)


def foto_valida(foto) -> dict | None:
    """A foto salva, se ainda faz sentido: upload com nome conferido ou id da galeria. Qualquer outra coisa: None."""
    if not isinstance(foto, dict):
        return None
    if foto.get("tipo") == "upload" and FOTO_ARQUIVO.match(str(foto.get("arquivo") or "")):
        return {"tipo": "upload", "arquivo": foto["arquivo"], "url": f"/api/retratos/{foto['arquivo']}"}
    if foto.get("tipo") == "galeria" and is_gallery_id(str(foto.get("id") or "")):
        return gallery_portrait(str(foto["id"]))
    return None


class VitrineErro(Exception):
    def __init__(self, peca: str, mensagem: str):
        super().__init__(mensagem)
        self.peca, self.mensagem = peca, mensagem


LIGA_CURTA = {1: "Andarilho", 2: "Guardião", 3: "Veterano", 4: "Mestre", motor.LENDAS: "Lendas"}
REQUISITO_BANNER = {"arremate": "Rank A", "trono": "Trono"}
REQUISITO_MOLDURA = {"ouro": "5 conquistas", "carmim": "1 ranqueada"}


def _requisito_liga(nivel: int) -> str:
    return "Liga " + LIGA_CURTA.get(nivel, motor.LIGAS[nivel][1])


def _condicao_liga(nivel: int) -> str:
    return f"Alcance {motor.LIGAS[nivel][1]}."


class Vitrine:
    def __init__(self, store, profiles, now):
        self.store, self.profiles, self.now = store, profiles, now
        self.db = store._db
        with store._lock:
            self.db.executescript(SCHEMA)
            self.db.commit()

    # ------------------------------------------------------------------ o que a conta tem
    def ganhar(self, user_id: str, peca: str) -> None:
        with self.store._lock, self.db:
            self.db.execute("INSERT OR IGNORE INTO vitrine_ganhos (user_id, peca, em) VALUES (?, ?, ?)", (user_id, peca, self.now()))

    def _ganhos(self, user_id: str) -> set[str]:
        with self.store._lock:
            return {r[0] for r in self.db.execute("SELECT peca FROM vitrine_ganhos WHERE user_id = ?", (user_id,))}

    def maior_liga(self, user_id: str) -> int:
        with self.store._lock:
            a = self.db.execute("SELECT MAX(liga_depois) FROM liga_partidas WHERE user_id = ?", (user_id,)).fetchone()[0]
            b = self.db.execute("SELECT MAX(liga) FROM liga_jogadores WHERE user_id = ?", (user_id,)).fetchone()[0]
        return max(int(a or 0), int(b or 0))

    def _premios_bestiario(self, user_id: str) -> set[str]:
        with self.store._lock:
            return {r[0] for r in self.db.execute("SELECT premio FROM bestiario_premios WHERE user_id = ?", (user_id,))}

    def _rank_maximo(self, user_id: str) -> str:
        from app.guilda import RANKS, estado

        melhor = -1
        for ficha in self.store.list_characters(user_id):
            rank = estado(ficha.sheet or {})["rank"]
            if rank in RANKS:
                melhor = max(melhor, RANKS.index(rank))
        return RANKS[melhor] if melhor >= 0 else ""

    def _mesa(self, user_id: str) -> dict[str, list[dict]]:
        """Cosméticos da mesa que a conta tem, por encaixe (o grátis conta como de todos)."""
        from app.items import cosmeticos_da_mesa
        from app.mesa_cosmeticos import NOMES_GRATIS

        possui = self.store.owned_cosmetics(user_id)
        saida: dict[str, list[dict]] = {}
        for encaixe in (*ENCAIXES_EXIBIDOS, "aparencia"):
            gratis = NOMES_GRATIS.get(encaixe, {}).get("padrao")
            saida[encaixe] = [{"id": f"{encaixe}:padrao", "encaixe": encaixe, "visual": "padrao", "nome": gratis[0]}] if gratis else []
        for item in cosmeticos_da_mesa():
            cos = item["cosmetico"]
            if item["id"] in possui and cos["encaixe"] in saida:
                saida[cos["encaixe"]].append({"id": f"{cos['encaixe']}:{cos['visual']}", "encaixe": cos["encaixe"],
                                              "visual": cos["visual"], "nome": item["nome"]})
        return saida

    def opcoes(self, user_id: str) -> dict:
        """Tudo o que a vitrine oferece: o que é da conta (possui) e, para o que se ganha jogando, a condição."""
        conquistas = self.profiles.achievements(user_id)
        liga = self.maior_liga(user_id)
        ganhos = self._ganhos(user_id)
        premios = self._premios_bestiario(user_id)
        rank = self._rank_maximo(user_id)
        mundo_feito = {f"mundo_{bid}": f"mundo:{nome}" in premios for bid, nome in MUNDOS_BANNER}
        banners = []
        for bid, nome, condicao in BANNERS:
            possui = (bid == "lasca" or mundo_feito.get(bid, False) or (bid == "arremate" and rank in ("A", "S"))
                      or (bid == "trono" and "trono" in ganhos))
            requisito = "" if possui else REQUISITO_BANNER.get(bid, "Bestiário")
            banners.append({"id": bid, "nome": nome, "possui": bool(possui), "condicao": "" if possui else condicao, "requisito": requisito})
        def progresso(c):
            return "" if c["desbloqueada"] else f"{c['progresso']}/{c['alvo']}"

        titulos = [{"id": c["id"], "nome": c["titulo"], "possui": c["desbloqueada"],
                    "condicao": "" if c["desbloqueada"] else c["descricao"], "requisito": progresso(c)} for c in conquistas]
        titulos += [{"id": tid, "nome": nome, "possui": liga >= n, "condicao": "" if liga >= n else _condicao_liga(n),
                     "requisito": "" if liga >= n else _requisito_liga(n)} for tid, nome, n in TITULOS_LIGA]
        molduras_base = set(self.profiles._frames(conquistas, self.profiles._metrics(user_id)))
        molduras = [{"id": mid, "nome": nome, "possui": mid in molduras_base,
                     "condicao": "" if mid in molduras_base else MOLDURAS_BASE_CONDICAO.get(mid, ""),
                     "requisito": "" if mid in molduras_base else REQUISITO_MOLDURA.get(mid, "")}
                    for mid, nome in MOLDURAS_BASE.items()]
        molduras += [{"id": mid, "nome": nome, "possui": liga >= n, "condicao": "" if liga >= n else _condicao_liga(n),
                      "requisito": "" if liga >= n else _requisito_liga(n)} for mid, nome, n in MOLDURAS_LIGA]
        destaques = [{"id": c["id"], "nome": c["titulo"], "raridade": c["raridade"], "possui": c["desbloqueada"],
                      "condicao": "" if c["desbloqueada"] else c["descricao"], "requisito": progresso(c)} for c in conquistas]
        mesa = self._mesa(user_id)
        return {"fotos": [{"id": fid, "nome": nome, "possui": True} for fid, nome in FOTOS_GALERIA],
                "banners": banners, "titulos": titulos, "molduras": molduras, "destaques": destaques,
                "cosmeticos": [c for e in ENCAIXES_EXIBIDOS for c in mesa[e] if c["visual"] != "padrao"],
                "dados": mesa["aparencia"]}

    # ------------------------------------------------------------------ escolha salva
    def _salva(self, user_id: str) -> dict:
        prefs = self.store.user_prefs(user_id)
        vit = prefs.get("vitrine") if isinstance(prefs.get("vitrine"), dict) else {}
        perfil = prefs.get("perfil") if isinstance(prefs.get("perfil"), dict) else {}
        return {"banner": vit.get("banner") or "lasca", "titulo": vit.get("titulo", perfil.get("titulo")),
                "titulo2": vit.get("titulo2"), "moldura": vit.get("moldura") or perfil.get("moldura") or "simples",
                "destaques": list(vit.get("destaques") or []), "cosmeticos": list(vit.get("cosmeticos") or []),
                "dados": vit.get("dados") or "aparencia:padrao", "foto": vit.get("foto")}

    def foto(self, user_id: str) -> dict | None:
        vit = self.store.user_prefs(user_id).get("vitrine")
        return foto_valida(vit.get("foto")) if isinstance(vit, dict) else None

    def trocar_foto(self, user_id: str, foto: dict | None) -> dict | None:
        """Grava a foto de perfil (ou tira, com None) e devolve a anterior, para o upload antigo ser apagado."""
        prefs = self.store.user_prefs(user_id)
        vit = dict(prefs.get("vitrine")) if isinstance(prefs.get("vitrine"), dict) else {}
        antiga = foto_valida(vit.get("foto"))
        vit["foto"] = foto_valida(foto)
        self.store.update_user_prefs(user_id, {"vitrine": vit})
        return antiga

    def atual(self, user_id: str, opcoes: dict | None = None) -> dict:
        """A escolha salva, só com o que a conta ainda tem (o que saiu volta ao padrão, sem erro)."""
        opcoes = opcoes or self.opcoes(user_id)
        tem = {chave: {o["id"]: o for o in opcoes[chave] if o.get("possui", True)}
               for chave in ("banners", "titulos", "molduras", "destaques", "cosmeticos", "dados")}
        s = self._salva(user_id)
        titulo = tem["titulos"].get(s["titulo"] or "")
        titulo2 = tem["titulos"].get(s["titulo2"] or "")
        banner = tem["banners"].get(s["banner"]) or tem["banners"]["lasca"]
        moldura = tem["molduras"].get(s["moldura"]) or tem["molduras"]["simples"]
        dados = tem["dados"].get(s["dados"]) or tem["dados"].get("aparencia:padrao")
        return {
            "foto": self.foto(user_id),
            "banner": {"id": banner["id"], "nome": banner["nome"]},
            "titulo": {"id": titulo["id"], "nome": titulo["nome"]} if titulo else None,
            "titulo2": {"id": titulo2["id"], "nome": titulo2["nome"]} if titulo2 and titulo2 is not titulo else None,
            "moldura": {"id": moldura["id"], "nome": moldura["nome"]},
            "destaques": [{"id": d["id"], "nome": d["nome"], "raridade": d["raridade"]}
                          for d in (tem["destaques"].get(i) for i in s["destaques"][:MAX_DESTAQUES]) if d],
            "cosmeticos": [{"id": c["id"], "encaixe": c["encaixe"], "visual": c["visual"], "nome": c["nome"]}
                           for c in (tem["cosmeticos"].get(i) for i in s["cosmeticos"][:MAX_COSMETICOS]) if c],
            "dados": {"id": dados["id"], "visual": dados["visual"], "nome": dados["nome"]} if dados else None,
        }

    def salvar(self, user_id: str, pedido: dict) -> dict:
        """Confere cada peça contra o que a conta tem; qualquer peça alheia recusa tudo, com o motivo."""
        opcoes = self.opcoes(user_id)
        s = self._salva(user_id)
        novo = dict(s)

        def conferir(chave: str, campo: str, valor, rotulo: str):
            if valor in (None, ""):
                return None
            achado = next((o for o in opcoes[chave] if o["id"] == valor), None)
            if achado is None:
                raise VitrineErro(campo, f"{rotulo}: essa peça não existe.")
            if not achado.get("possui", True):
                raise VitrineErro(campo, f"{rotulo} “{achado['nome']}” ainda não é sua. {achado.get('condicao', '')}".strip())
            return valor

        if "banner" in pedido:
            novo["banner"] = conferir("banners", "banner", pedido["banner"], "Banner") or "lasca"
        for campo, rotulo in (("titulo", "Título"), ("titulo2", "Título secundário")):
            if campo in pedido:
                novo[campo] = conferir("titulos", campo, pedido[campo], rotulo)
        if novo.get("titulo") and novo.get("titulo") == novo.get("titulo2"):
            raise VitrineErro("titulo2", "Escolha um título secundário diferente do principal.")
        if "moldura" in pedido:
            novo["moldura"] = conferir("molduras", "moldura", pedido["moldura"], "Moldura") or "simples"
        if "dados" in pedido:
            novo["dados"] = conferir("dados", "dados", pedido["dados"], "Conjunto de dados") or "aparencia:padrao"
        for campo, chave, maximo, rotulo in (("destaques", "destaques", MAX_DESTAQUES, "Conquista em destaque"),
                                             ("cosmeticos", "cosmeticos", MAX_COSMETICOS, "Cosmético")):
            if campo in pedido:
                lista = pedido[campo] if isinstance(pedido[campo], list) else []
                lista = list(dict.fromkeys(str(x) for x in lista))
                if len(lista) > maximo:
                    raise VitrineErro(campo, f"Escolha no máximo {maximo}.")
                novo[campo] = [conferir(chave, campo, x, rotulo) for x in lista]
        prefs = self.store.user_prefs(user_id)
        perfil = prefs.get("perfil") if isinstance(prefs.get("perfil"), dict) else {}
        titulo_antigo = novo["titulo"] if any(c["id"] == novo["titulo"] for c in self.profiles.achievements(user_id)) else None
        perfil_novo = {**perfil, "titulo": titulo_antigo,
                       "moldura": novo["moldura"] if novo["moldura"] in MOLDURAS_BASE else perfil.get("moldura", "simples")}
        self.store.update_user_prefs(user_id, {"vitrine": novo, "perfil": perfil_novo})
        return self.atual(user_id, opcoes)
