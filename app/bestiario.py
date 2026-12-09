"""Bestiário (Fase C1): o catálogo das criaturas que já existem no jogo e o registro de quem cada jogador encontrou.

- O catálogo não inventa criatura nem número: cada ficha sai do mesmo roteiro que monta o inimigo no mundo
  (final_enemy e final_enemy_stats, os inimigos de frente das campanhas em grupo e o Boneco da Prova). O que o
  roteiro não diz vem do mesmo padrão que o motor usa (+4 para acertar e 1d6+2 contundente).
- Encontrar é coisa do motor: a criatura entra no bestiário quando o combate com ela começa (ativo), quando ela
  já levou dano, ou quando foi superada ou recuou. Abrir a missão não conta. A IA não escreve nesta tabela.
- A API devolve a ficha inteira só das encontradas; as outras vêm como "?", sem nome, número nem mundo.
- Os inimigos das rotinas ficam fora: são gerados por rank e lugar, não são criaturas únicas.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from app.engine.combat import DANO_NOMES

# Padrão do motor para o inimigo sem ficha própria (app/engine/resolve.py, ataque do inimigo).
PADRAO = {"ataque": 4, "dado": 6, "qtdDados": 1, "danoMod": 2, "tipoDano": "contundente"}

GRUPOS = (("guilda", "Guilda do Arremate"), ("sagas", "Sagas"), ("campanha", "Campanhas em grupo"),
          ("missoes", "Missões"))

TABELA = """
CREATE TABLE IF NOT EXISTS bestiario (
    user_id TEXT NOT NULL,
    criatura TEXT NOT NULL,
    encontrada_em INTEGER NOT NULL,
    derrotada INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, criatura)
)
"""

# Mundo pelo nome do lugar; o primeiro que aparecer no texto vale.
_MUNDOS = (("Aquarela", ("aquarela", "vitralia", "borra")),
           ("Metrônomo", ("metronomo", "engrenagens", "escapo", "casa das horas", "favo de bronze")),
           ("Urdume", ("urdume", "planicie cardada", "casa do fuso", "adega do novelo")),
           ("Gume", ('gume', 'pedralva', 'cratera do rei', 'passo da geada', 'salao das bigornas', 'forja do trono')),
           ("Areal das Horas", ('areal', 'vidraca', 'paco dos ponteiros', 'grande ampulheta', 'vidro fundo', 'errantes do vidro')),
           ("Cinzário", ("cinzario",)),
           ("Avesso", ("avesso",)),
           ("o Rasgo", ("rasgo",)),
           ("Véspera", ("vespera", "relento")))


def _fold(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(c for c in normal if not unicodedata.combining(c))


def mundo_do_lugar(lugar: str, padrao: str = "Véspera") -> str:
    f = _fold(lugar)
    achados = [(f.find(chave), nome) for nome, chaves in _MUNDOS for chave in chaves if chave in f]
    return min(achados)[1] if achados else padrao


@dataclass(frozen=True)
class Criatura:
    id: str
    nome: str
    grupo: str
    vida: int
    ca: int
    ataque: int
    dado: int
    qtd_dados: int
    dano_mod: int
    tipo_dano: str
    resistencias: tuple[str, ...]
    mundo: str
    onde: str
    nivel: int | None = None
    rank: str | None = None
    # Outros ids do mesmo bicho no mundo (o Afogado aparece um por frente).
    ids: tuple[str, ...] = ()
    nota: str = ""

    def dano_texto(self) -> str:
        mod = f"+{self.dano_mod}" if self.dano_mod > 0 else (str(self.dano_mod) if self.dano_mod else "")
        return f"{self.qtd_dados}d{self.dado}{mod} {DANO_NOMES.get(self.tipo_dano, self.tipo_dano)}"

    def ficha(self) -> dict:
        return {
            "id": self.id, "nome": self.nome, "grupo": self.grupo, "pv": self.vida, "ca": self.ca,
            "ataque": f"+{self.ataque}", "dano": self.dano_texto(),
            "resistencias": [DANO_NOMES.get(r, r) for r in self.resistencias],
            "mundo": self.mundo, "onde": self.onde, "nivel": self.nivel, "rank": self.rank, "nota": self.nota,
        }


def _da_ficha(cid: str, nome: str, vida: int, ca: int, stats: dict, **resto) -> Criatura:
    s = {**PADRAO, **stats}
    return Criatura(id=cid, nome=nome, vida=int(vida), ca=int(ca), ataque=int(s["ataque"]), dado=int(s["dado"]),
                    qtd_dados=max(1, int(s.get("qtdDados") or 1)), dano_mod=int(s["danoMod"]),
                    tipo_dano=str(s["tipoDano"]), resistencias=tuple(s.get("resistencias") or ()), **resto)


# Onde o lugar engana: o Ninho Raso fica nas Salinas de Véspera, mas o que mora nele veio do Avesso.
_MUNDO_DO_ROTEIRO = {"contrato-ninho-raso": "Avesso"}


def _do_roteiro(script, grupo: str, onde: str, mundo_padrao: str = "Véspera", **resto) -> Criatura | None:
    from app.story import ficha_do_chefe

    if not script or not script.final_enemy:
        return None
    cid, nome, vida, ca = script.final_enemy
    return _da_ficha(cid, nome, vida, ca, ficha_do_chefe(script.final_enemy_stats or ()), grupo=grupo, onde=onde,
                     mundo=_MUNDO_DO_ROTEIRO.get(script.id) or mundo_do_lugar(script.place, mundo_padrao),
                     nivel=script.recommended_level, **{"rank": script.rank_minimo, **resto})


def _montar() -> tuple[Criatura, ...]:
    from app.engine.prova import BONECO_ID, BONECO_NOME, boneco
    from app.grupo_historias import HISTORIAS
    from app.missions import CATALOG
    from app.sagas import SAGAS

    lista: list[Criatura | None] = []
    b = boneco(1)
    lista.append(_da_ficha(BONECO_ID, BONECO_NOME, b["vida"], b["ca"], b, grupo="guilda", onde="A Prova da Guilda",
                           mundo="Véspera", nivel=1,
                           nota="Cresce com o nível do herói; a ficha é a do nível 1. A luta não mata."))
    for mid, script in CATALOG.items():
        if script.contrato:
            lista.append(_do_roteiro(script, "guilda", f"Contrato rank {script.rank_minimo}: {script.title}"))
    padrao_saga = {"cicatriz-do-multiverso": "Véspera", "colmeia-de-bronze": "Metrônomo", "cidade-sem-retrato": "Aquarela",
                   "cerco-de-urdume": "Urdume", "avesso-da-costura": "Avesso", "seis-eras-de-vespera": "Véspera", "herdeiro-da-areia-lenta": "Areal das Horas", "coroa-de-ferrugem": "Gume"}
    for saga in SAGAS.values():
        for numero, ato in enumerate(saga.atos, 1):
            lista.append(_do_roteiro(ato.script, "sagas", f"{saga.titulo}, Ato {numero}",
                                     padrao_saga.get(saga.id, "Véspera")))
    for h in HISTORIAS.values():
        # Inimigos de frente com o mesmo nome (um por frente, ou repetidos em outra noite) são uma criatura só.
        extras: dict[str, list] = {}
        for numero, ato in enumerate(h.atos, 1):
            for extra in getattr(ato, "inimigos_frente", ()) or ():
                extras.setdefault(extra["nome"], []).append((numero, extra))
        mundo_h = mundo_do_lugar(h.place)
        for numero, ato in enumerate(h.atos, 1):
            onde = h.title if len(h.atos) == 1 else f"{h.title}, noite {numero}"
            lista.append(_do_roteiro(ato.script, "campanha", onde, rank=h.rank_minimo))
            for nome, ocorrencias in extras.items():
                if ocorrencias[0][0] != numero or ocorrencias[0][1] not in ato.inimigos_frente:
                    continue
                if any(e["nome"] == nome for e in ato.inimigos_frente[:ato.inimigos_frente.index(ocorrencias[0][1])]):
                    continue
                extra = ocorrencias[0][1]
                base = re.sub(r"_" + re.escape(str(extra.get("frente") or "")) + r"$", "", extra["id"])
                ids = tuple(e["id"] for _n, e in ocorrencias)
                lista.append(_da_ficha(base, nome, extra["vida"], extra["ca"], extra, grupo="campanha",
                                       onde=onde, mundo=mundo_h, nivel=h.recommended_level, rank=h.rank_minimo,
                                       ids=ids))
    # Missões solo (fora dos contratos): o Farol, o Livro do Sal e as da Fase C6.
    for script in CATALOG.values():
        if not script.contrato and script.final_enemy:
            lista.append(_do_roteiro(script, "missoes", script.title))
    return tuple(c for c in lista if c)


CRIATURAS: tuple[Criatura, ...] = _montar()
_POR_ID: dict[str, Criatura] = {i: c for c in CRIATURAS for i in (c.id, *c.ids)}


def criatura_do_inimigo(inimigo: dict) -> Criatura | None:
    return _POR_ID.get(str((inimigo or {}).get("id") or ""))


def encontrou(inimigo: dict) -> bool:
    """O motor já pôs a criatura diante do herói: combate começado, ferida, superada ou recuando."""
    if not isinstance(inimigo, dict):
        return False
    vida, vida_max = int(inimigo.get("vida") or 0), int(inimigo.get("vidaMax") or inimigo.get("vida") or 0)
    return (inimigo.get("ativo") is True or vida < vida_max or bool(inimigo.get("superado"))
            or bool(inimigo.get("recuou")))


def derrotou(inimigo: dict) -> bool:
    return bool(inimigo.get("superado")) or int(inimigo.get("vida") or 0) <= 0


def registrar(db, user_ids, world: dict | None, now: int) -> None:
    """Grava os encontros do mundo para cada usuário. Usa a conexão e a transação de quem chamou.
    A data é a do primeiro encontro; "derrotada" só passa de 0 para 1."""
    if not world:
        return
    achados = []
    for inimigo in world.get("inimigos") or []:
        criatura = criatura_do_inimigo(inimigo) if isinstance(inimigo, dict) else None
        if criatura and encontrou(inimigo):
            achados.append((criatura.id, 1 if derrotou(inimigo) else 0))
    if isinstance(user_ids, str):
        user_ids = (user_ids,)
    for uid in user_ids:
        for cid, venceu in achados:
            db.execute(
                """INSERT INTO bestiario (user_id, criatura, encontrada_em, derrotada) VALUES (?, ?, ?, ?)
                   ON CONFLICT(user_id, criatura) DO UPDATE SET derrotada = MAX(derrotada, excluded.derrotada)""",
                (uid, cid, int(now), venceu))


def visao(db, user_id: str) -> dict:
    """O bestiário do jogador: ficha das encontradas, "?" das outras (sem nome, número nem mundo)."""
    linhas = db.execute("SELECT criatura, encontrada_em, derrotada FROM bestiario WHERE user_id = ?",
                        (user_id,)).fetchall()
    meus = {r[0]: (int(r[1]), bool(r[2])) for r in linhas}
    grupos = []
    for gid, rotulo in GRUPOS:
        itens = []
        for c in CRIATURAS:
            if c.grupo != gid:
                continue
            if c.id in meus:
                itens.append({**c.ficha(), "encontrada": True, "encontradaEm": meus[c.id][0],
                              "derrotada": meus[c.id][1]})
            else:
                itens.append({"encontrada": False})
        grupos.append({"id": gid, "rotulo": rotulo, "itens": itens})
    total = len(CRIATURAS)
    return {"total": total, "encontradas": sum(1 for c in CRIATURAS if c.id in meus), "grupos": grupos}
