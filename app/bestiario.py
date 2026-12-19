"""Bestiário (Fase C1): o catálogo das criaturas que já existem no jogo e o registro de quem cada jogador encontrou.

- O catálogo não inventa criatura nem número: cada ficha sai do mesmo roteiro que monta o inimigo no mundo
  (final_enemy e final_enemy_stats, os inimigos de frente das campanhas em grupo e o Boneco da Prova). O que o
  roteiro não diz vem do mesmo padrão que o motor usa (+4 para acertar e 1d6+2 contundente).
- Encontrar é coisa do motor: a criatura entra no bestiário quando o combate com ela começa (ativo), quando ela
  já levou dano, ou quando foi superada ou recuou. Abrir a missão não conta. A IA não escreve nesta tabela.
- A API devolve a ficha inteira só das encontradas; as outras vêm como "?", sem nome, número nem mundo.
- Bestiário 2 (Fase 3 do mapeamento): data/bestiario.json dá a cada criatura tipo, vulnerabilidade, imunidade,
  lore, pergunta e pista. O combate aplica vulnerabilidade e imunidade (afinidades()), então a ficha diz a verdade.
- Conhecimento em 4 etapas, sempre calculado do que o motor gravou: 0 rastro (o rank da criatura já está ao
  alcance de um herói da conta), 1 encontrada, 2 derrotada, 3 estudada (3 vitórias ou leitura bem-sucedida pelo
  Olho de Mestre ou pelo Diário do Relojoeiro). Cada vitória conta uma vez por luta (tabela bestiario_lutas).
- Os inimigos das rotinas entram como 20 "espécies comuns" (uma por modelo e lugar, não uma por rank).
- Coleção (parte B): por mundo e por tipo. Recompensas fixas, nunca sorteadas nem compráveis: vencer todas as
  criaturas de um mundo libera uma linha de lore e um material de Forja daquele mundo (uma vez por conta); estudar
  todas de um tipo dá um título no Perfil (app/profiles.py). A sombra do Pastor guarda o id da criatura de origem.
"""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.engine.combat import DANO_NOMES

# Padrão do motor para o inimigo sem ficha própria (app/engine/resolve.py, ataque do inimigo).
PADRAO = {"ataque": 4, "dado": 6, "qtdDados": 1, "danoMod": 2, "tipoDano": "contundente"}

GRUPOS = (("guilda", "Guilda do Arremate"), ("sagas", "Sagas"), ("campanha", "Campanhas em grupo"),
          ("missoes", "Missões"), ("rotina", "Espécies comuns"), ("cacadas", "Caçadas"))
RANKS = ("E", "D", "C", "B", "A", "S")
VITORIAS_PARA_ESTUDAR = 3
ARQUIVO = Path(__file__).resolve().parents[1] / "data" / "bestiario.json"


@lru_cache(maxsize=1)
def dados() -> dict:
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


def _extra(cid: str) -> dict:
    d = dados()
    srd = d.get("srd") or {}
    return d["criaturas"].get(cid) or d["rotina"].get(cid) or srd.get(cid.removeprefix("srd_")) or {}

# Recompensa de mundo completo: o material de Forja (app/items.py) e a linha de lore que se abre.
MUNDOS = {
    "Véspera": ("ferro_velho", "Véspera foi a primeira cidade costurada; cada criatura dela guarda um ponto dessa costura."),
    "Metrônomo": ("fio_de_cobre", "As engrenagens do Metrônomo contam um tempo que não é o de Véspera, e as criaturas dele sabem a diferença."),
    "Aquarela": ("resina_aquarela", "Na Aquarela, o que perde a cor não morre: espera alguém lembrar como ela era."),
    "Urdume": ("ferro_velho", "O Urdume foi tecido para segurar o mundo no lugar; seus guardiões são os nós que sobraram."),
    "Gume": ("ferro_velho", "No Gume, todo metal já foi coroa ou lâmina, e às vezes as duas coisas."),
    "Areal das Horas": ("areia_ampulheta", "Cada grão do Areal é uma hora que alguém não viveu."),
    "Cinzário": ("cinza_assentada", "A cinza do Cinzário é o que fica de um nome quando ninguém mais o diz."),
    "Avesso": ("ferro_velho", "O Avesso é o lado de dentro da costura: tudo o que mora lá viu o mundo pelo verso."),
    "o Rasgo": ("po_de_vidro", "O Rasgo não é ferida: é uma porta que ninguém lembra de ter aberto."),
}
# Título por tipo, ao estudar todas as criaturas daquele tipo.
TITULOS = {
    "aberracao": "Leitor do Impossível", "besta": "Rastreador de Feras", "celestial": "Testemunha do Alto",
    "constructo": "Desmontador de Engenhos", "corruptor": "Guarda Contra o Fastio", "dragao": "Conhecedor de Dragões",
    "elemental": "Domador das Forças", "fada": "Amigo do Povo Miúdo", "gigante": "Medidor de Gigantes",
    "humanoide": "Cronista dos Rostos", "limo": "Estudioso dos Borrões", "monstruosidade": "Catalogador de Monstros",
    "morto_vivo": "Vigia dos que Voltam", "planta": "Botânico das Sombras",
}

TABELA = """
CREATE TABLE IF NOT EXISTS bestiario (
    user_id TEXT NOT NULL,
    criatura TEXT NOT NULL,
    encontrada_em INTEGER NOT NULL,
    derrotada INTEGER NOT NULL DEFAULT 0,
    vitorias INTEGER NOT NULL DEFAULT 0,
    estudada INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, criatura)
);
CREATE TABLE IF NOT EXISTS bestiario_lutas (
    user_id TEXT NOT NULL,
    luta TEXT NOT NULL,
    PRIMARY KEY (user_id, luta)
);
CREATE TABLE IF NOT EXISTS bestiario_premios (
    user_id TEXT NOT NULL,
    premio TEXT NOT NULL,
    personagem_id TEXT NOT NULL,
    em INTEGER NOT NULL,
    PRIMARY KEY (user_id, premio)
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

    @property
    def tipo(self) -> str:
        return str(_extra(self.id).get("tipo") or "")

    def ficha(self) -> dict:
        extra = _extra(self.id)
        return {
            "id": self.id, "nome": self.nome, "grupo": self.grupo, "pv": self.vida, "ca": self.ca,
            "ataque": f"+{self.ataque}", "dano": self.dano_texto(),
            "resistencias": [DANO_NOMES.get(r, r) for r in self.resistencias],
            "vulnerabilidades": [DANO_NOMES.get(r, r) for r in extra.get("vulnerabilidades") or ()],
            "imunidades": [DANO_NOMES.get(r, r) for r in extra.get("imunidades") or ()],
            "tipo": self.tipo, "lore": extra.get("lore", ""), "pergunta": extra.get("pergunta", ""),
            "pista": extra.get("pista", ""),
            "mundo": self.mundo, "onde": self.onde, "nivel": self.nivel, "rank": self.rank, "nota": self.nota,
        }

    def ficha_por_etapa(self, etapa: int) -> dict:
        """O que o jogador vê em cada etapa. 0: silhueta, mundo, rank e pista; 1: nome, tipo, lore e onde aparece;
        2: os números e as resistências; 3: vulnerabilidades, imunidades e a pergunta."""
        f = self.ficha()
        campos = {"id", "grupo", "mundo", "rank", "pista"}
        if etapa >= 1:
            campos |= {"nome", "tipo", "lore", "onde", "nivel", "nota"}
        if etapa >= 2:
            campos |= {"pv", "ca", "ataque", "dano", "resistencias"}
        if etapa >= 3:
            campos |= {"vulnerabilidades", "imunidades", "pergunta"}
        return {k: v for k, v in f.items() if k in campos}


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
                   "cerco-de-urdume": "Urdume", "avesso-da-costura": "Avesso", "seis-eras-de-vespera": "Véspera", "herdeiro-da-areia-lenta": "Areal das Horas", "coroa-de-ferrugem": "Gume",
                   "fendas-do-chamado": "Véspera", "herdeiros-do-inverno-parado": "Gume",
                   "quatro-mestres-antes-do-ocaso": "Areal das Horas",
                   "companhia-que-bebe-a-terra": "Cinzário",
                   "dia-em-que-vespera-caiu": "Véspera",
                   "pacto-das-lanternas-acesas": "Aquarela",
                   "legiao-que-ninguem-conta": "Metrônomo",
                   "descida-das-sete-cobrancas": "Avesso"}
    for saga in SAGAS.values():
        for numero, ato in enumerate(saga.atos, 1):
            lista.append(_do_roteiro(ato.script, "sagas", f"{saga.titulo}, Ato {numero}",
                                     padrao_saga.get(saga.id, "Véspera"), rank=saga.rank_minimo or "E"))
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
    lista.extend(_especies_da_rotina())
    lista.extend(_criaturas_da_cacada())
    return tuple(c for c in lista if c)


def _criaturas_da_cacada() -> list[Criatura]:
    """SRD 5.2.1, Etapa 3: uma ficha por criatura do SRD, no rank e no lugar dela (app/cacada.py)."""
    from app import cacada
    from app.rotina import LUGARES

    lugares = {item["id"]: item["lugar"] for item in LUGARES}
    lista = []
    for cid, c in cacada.criaturas().items():
        lugar = lugares.get(str(c.get("lugar")), "Arredores de Véspera")
        lista.append(_da_ficha(cacada.inimigo_id(cid), c["nome"], c["vida"], c["ca"], c, grupo="cacadas",
                               onde=f"Caçada da Guilda: {lugar}", mundo=mundo_do_lugar(lugar), nivel=c.get("nivel"),
                               rank=c.get("rank"), nota=str(c.get("nota") or "")))
    return lista


def _especies_da_rotina() -> list[Criatura]:
    """Uma ficha por modelo e lugar da rotina, com os números do rank E; os ids de todos os ranks apontam para ela."""
    from app.rotina import LUGARES, MODELOS, ROTINAS

    especies = []
    for modelo in MODELOS:
        mid = modelo[0]
        for lugar in LUGARES:
            base = f"rotina_{mid}_{lugar['id']}"
            scripts = [ROTINAS[f"rotina-{mid}-{lugar['id']}-{r.lower()}"] for r in RANKS]
            ids = tuple(sc.final_enemy[0] for sc in scripts)
            _cid, nome, vida, ca = scripts[0].final_enemy
            from app.story import ficha_do_chefe

            especies.append(_da_ficha(base, nome, vida, ca, ficha_do_chefe(scripts[0].final_enemy_stats or ()), grupo="rotina", onde=f"Rotina da Guilda: {lugar['lugar']}",
                                      mundo=mundo_do_lugar(lugar["lugar"]), nivel=scripts[0].recommended_level,
                                      rank="E", ids=ids, nota="Espécie comum: cresce com o rank do trabalho; a ficha é a do rank E."))
    return especies


CRIATURAS: tuple[Criatura, ...] = _montar()
_POR_ID: dict[str, Criatura] = {i: c for c in CRIATURAS for i in (c.id, *c.ids)}
# As coleções por mundo e por tipo (e os prêmios delas) contam só as criaturas de antes da Etapa 3: as da Caçada
# têm a contagem delas à parte, e quem já completou uma coleção não perde nada.
COLECIONAVEIS: tuple[Criatura, ...] = tuple(c for c in CRIATURAS if c.grupo != "cacadas")


def criatura_do_inimigo(inimigo: dict) -> Criatura | None:
    return _POR_ID.get(str((inimigo or {}).get("id") or ""))


def afinidades(inimigo_id: str) -> dict:
    """Vulnerabilidades e imunidades do bestiário para o inimigo montado no mundo (só as chaves que existem)."""
    c = _POR_ID.get(str(inimigo_id or ""))
    extra = _extra(c.id) if c else {}
    return {k: list(extra[k]) for k in ("vulnerabilidades", "imunidades") if extra.get(k)}


def encontrou(inimigo: dict) -> bool:
    """O motor já pôs a criatura diante do herói: combate começado, ferida, superada ou recuando."""
    if not isinstance(inimigo, dict):
        return False
    vida, vida_max = int(inimigo.get("vida") or 0), int(inimigo.get("vidaMax") or inimigo.get("vida") or 0)
    return (inimigo.get("ativo") is True or vida < vida_max or bool(inimigo.get("superado"))
            or bool(inimigo.get("recuou")))


def derrotou(inimigo: dict) -> bool:
    return bool(inimigo.get("superado")) or int(inimigo.get("vida") or 0) <= 0


def registrar(db, user_ids, world: dict | None, now: int, luta: str = "") -> None:
    """Grava os encontros do mundo para cada usuário. Usa a conexão e a transação de quem chamou.
    A data é a do primeiro encontro; "derrotada" e "estudada" só passam de 0 para 1. Com `luta` (a saga ou a mesa),
    cada vitória soma uma vez só: a chave é luta + roteiro + id do inimigo."""
    if not world:
        return
    achados = []
    for inimigo in world.get("inimigos") or []:
        criatura = criatura_do_inimigo(inimigo) if isinstance(inimigo, dict) else None
        if criatura and encontrou(inimigo):
            chave = f"{luta}:{world.get('roteiroId') or ''}:{inimigo.get('id')}" if luta else ""
            achados.append((criatura.id, 1 if derrotou(inimigo) else 0, 1 if inimigo.get("lidoOk") else 0, chave))
    if isinstance(user_ids, str):
        user_ids = (user_ids,)
    for uid in user_ids:
        for cid, venceu, lida, chave in achados:
            db.execute(
                """INSERT INTO bestiario (user_id, criatura, encontrada_em, derrotada, estudada) VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(user_id, criatura) DO UPDATE SET derrotada = MAX(bestiario.derrotada, excluded.derrotada),
                   estudada = MAX(bestiario.estudada, excluded.estudada)""",
                (uid, cid, int(now), venceu, lida))
            if venceu and chave:
                nova = db.execute("INSERT OR IGNORE INTO bestiario_lutas (user_id, luta) VALUES (?, ?)", (uid, chave))
                if nova.rowcount:
                    db.execute("UPDATE bestiario SET vitorias = vitorias + 1 WHERE user_id = ? AND criatura = ?",
                               (uid, cid))


def etapa(registro: tuple | None, rank: str | None, rank_conta: int) -> int:
    """-1 nada; 0 rastro; 1 encontrada; 2 derrotada; 3 estudada. registro = (encontrada_em, derrotada, vitorias, estudada)."""
    if registro is None:
        alcance = rank is None or (rank in RANKS and RANKS.index(rank) <= max(0, rank_conta))
        return 0 if alcance else -1
    _em, derrotada, vitorias, estudada = registro
    if estudada or vitorias >= VITORIAS_PARA_ESTUDAR:
        return 3
    return 2 if derrotada or vitorias else 1


def _fichas_da_conta(db, user_id: str) -> list[dict]:
    try:
        linhas = db.execute("SELECT sheet_json FROM characters WHERE user_id = ?", (user_id,)).fetchall()
    except sqlite3.OperationalError:  # banco só com o bestiário (testes)
        return []
    fichas = []
    for (bruto,) in linhas:
        try:
            ficha = json.loads(bruto or "{}") or {}
        except (TypeError, ValueError):
            continue
        if isinstance(ficha, dict):
            fichas.append(ficha)
    return fichas


def _rank_da_conta(fichas: list[dict]) -> int:
    """O maior rank da Guilda entre os heróis da conta (-1 sem rank)."""
    ranks = [RANKS.index(r) for r in ((f.get("guilda") or {}).get("rank") for f in fichas) if r in RANKS]
    return max(ranks, default=-1)


def _sombras_da_conta(fichas: list[dict]) -> set[str]:
    """Criaturas cuja sombra algum Pastor da conta já ergueu (sheet["sombrasErguidas"])."""
    return {str(c) for f in fichas for c in (f.get("sombrasErguidas") or []) if c}


def _premios(db, user_id: str) -> set[str]:
    try:
        return {r[0] for r in db.execute("SELECT premio FROM bestiario_premios WHERE user_id = ?", (user_id,))}
    except sqlite3.OperationalError:
        return set()


def _colecao(meus: dict, rank_conta: int, premios: set[str]) -> tuple[list[dict], list[dict]]:
    """Coleção por mundo (vencidas/total, lore e material quando completo) e por tipo (estudadas/total, título)."""
    from app.items import ITEMS

    mundos, familias = [], []
    for mundo, (material, lore) in MUNDOS.items():
        delas = [c for c in COLECIONAVEIS if c.mundo == mundo]
        vencidas = sum(1 for c in delas if etapa(meus.get(c.id), c.rank, rank_conta) >= 2)
        completo = bool(delas) and vencidas == len(delas)
        item = {"mundo": mundo, "total": len(delas), "vencidas": vencidas, "completo": completo,
                "material": ITEMS[material]["nome"], "resgatado": f"mundo:{mundo}" in premios}
        if completo:
            item["lore"] = lore
        mundos.append(item)
    for tipo, titulo in TITULOS.items():
        delas = [c for c in COLECIONAVEIS if c.tipo == tipo]
        if not delas:
            continue
        estudadas = sum(1 for c in delas if etapa(meus.get(c.id), c.rank, rank_conta) == 3)
        familias.append({"tipo": tipo, "total": len(delas), "estudadas": estudadas, "titulo": titulo,
                         "completa": estudadas == len(delas)})
    return mundos, familias


def _meus(db, user_id: str) -> dict:
    linhas = db.execute("SELECT criatura, encontrada_em, derrotada, vitorias, estudada FROM bestiario WHERE user_id = ?",
                        (user_id,)).fetchall()
    return {r[0]: (int(r[1]), bool(r[2]), int(r[3] or 0), bool(r[4])) for r in linhas}


def visao(db, user_id: str) -> dict:
    """O bestiário do jogador, por etapa: o que ainda está fora de alcance vem só como "?"."""
    meus = _meus(db, user_id)
    from app.caca import avistadas

    sinais = avistadas(db, user_id)  # percebida por rastro ou sinal numa missão (Fase 4.2+4.4)
    fichas = _fichas_da_conta(db, user_id)
    rank_conta = _rank_da_conta(fichas)
    sombras = _sombras_da_conta(fichas)
    grupos = []
    for gid, rotulo in GRUPOS:
        itens = []
        for c in CRIATURAS:
            if c.grupo != gid:
                continue
            reg = meus.get(c.id)
            e = etapa(reg, c.rank, rank_conta)
            if reg is not None:
                itens.append({**c.ficha_por_etapa(e), "encontrada": True, "etapa": e, "encontradaEm": reg[0],
                              "derrotada": e >= 2, "vitorias": reg[2], "sombra": c.id in sombras})
            elif e == 0:
                itens.append({**c.ficha_por_etapa(0), "encontrada": False, "etapa": 0, **({"avistada": True} if c.id in sinais else {})})
            else:
                itens.append({"encontrada": False, "etapa": -1, **({"avistada": True} if c.id in sinais else {})})
        grupos.append({"id": gid, "rotulo": rotulo, "itens": itens})
    mundos, familias = _colecao(meus, rank_conta, _premios(db, user_id))
    total = len(CRIATURAS)
    return {"total": total, "encontradas": sum(1 for c in CRIATURAS if c.id in meus),
            "estudadas": sum(1 for c in CRIATURAS if c.id in meus and etapa(meus[c.id], c.rank, rank_conta) == 3),
            "grupos": grupos, "mundos": mundos, "familias": familias,
            # Etapa 3: a coleção da Caçada, à parte das de mundo e tipo (sem prêmio por enquanto).
            "cacadas": {"total": sum(1 for c in CRIATURAS if c.grupo == "cacadas"),
                        "vencidas": sum(1 for c in CRIATURAS if c.grupo == "cacadas"
                                        and etapa(meus.get(c.id), c.rank, rank_conta) >= 2)}}


def estudadas_por_tipo(db, user_id: str) -> dict[str, int]:
    """Para as conquistas do Perfil: quantas criaturas de cada tipo a conta já estudou."""
    meus = _meus(db, user_id)
    rank_conta = _rank_da_conta(_fichas_da_conta(db, user_id))
    contagem = {tipo: 0 for tipo in TITULOS}
    for c in COLECIONAVEIS:
        if c.tipo in contagem and etapa(meus.get(c.id), c.rank, rank_conta) == 3:
            contagem[c.tipo] += 1
    return contagem


def total_por_tipo() -> dict[str, int]:
    contagem: dict[str, int] = {}
    for c in COLECIONAVEIS:
        if c.tipo:
            contagem[c.tipo] = contagem.get(c.tipo, 0) + 1
    return contagem


def resgatar_mundo(db, user_id: str, mundo: str, personagem_id: str, now: int) -> str | None:
    """Marca o prêmio do mundo como entregue (uma vez por conta). Devolve o id do material, ou None se o mundo não
    está completo ou já foi resgatado. Quem chama põe o material na mochila, na mesma transação."""
    if mundo not in MUNDOS:
        return None
    meus = _meus(db, user_id)
    rank_conta = _rank_da_conta(_fichas_da_conta(db, user_id))
    delas = [c for c in COLECIONAVEIS if c.mundo == mundo]
    if not delas or any(etapa(meus.get(c.id), c.rank, rank_conta) < 2 for c in delas):
        return None
    nova = db.execute("INSERT OR IGNORE INTO bestiario_premios (user_id, premio, personagem_id, em) VALUES (?, ?, ?, ?)",
                      (user_id, f"mundo:{mundo}", personagem_id, int(now)))
    return MUNDOS[mundo][0] if nova.rowcount else None
