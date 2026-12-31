"""Casa do Herói (Cartão 120, Missão 33 da Astra): o sumidouro de Runas que é prestígio, nunca poder.

Desenho fechado pelo Erick (D-33.01–08, 23/12/2026):

- 4 camadas: Barraco (presente da Guilda ao concluir a 1ª missão) → Casa de Pedra 4.000 → Salão do Herói 8.000 →
  Mansão de Herói 12.000. Só se compra a camada seguinte.
- 5 cômodos com 2 níveis cada (8.000 no total), liberados pela camada.
- Teto da frente: 32.000 Runas. Nada de Diamante, Respeito, ponto de ranking ou efeito na ficha.
- A casa é o lugar das bestas adestradas: 0 vagas no Barraco, 1/2/3 subindo a casa; a Mansão NÃO dá a 4ª.
  Besta acima do rank do herói não é adestrada.
- Visita opt-in (vem fechada), só leitura.

Persistência: uma linha por herói em ``casa_heroi`` (migração versionada ``casa_v1``, no mesmo
``schema_migrations`` da Torre). A compra debita pela carteira (``_wallet_apply``) com chave fixa por degrau
(``casa:<herói>:camada:<n>`` / ``casa:<herói>:comodo:<id>:<nível>``), na mesma transação que grava a casa: o
clique duplo não cobra duas vezes e o desconto é único.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from app.frases import runas


class CasaErro(Exception):
    def __init__(self, status: int, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.status, self.codigo, self.mensagem = status, codigo, mensagem


@dataclass(frozen=True)
class Camada:
    id: str
    nome: str
    custo: int
    vagas: int  # bestas adestradas que moram no Jardim
    descricao: str


@dataclass(frozen=True)
class Comodo:
    id: str
    nome: str
    custos: tuple[int, int]  # nível 1, nível 2
    desde: int  # índice da camada que libera
    descricao: str


CAMADAS: tuple[Camada, ...] = (
    Camada("barraco", "Barraco", 0, 0, "Tábuas do cais, uma porta que range e a chave que a Guilda te deu."),
    Camada("casa_de_pedra", "Casa de Pedra", 4000, 1, "Paredes de pedra do Porto de Véspera e um quintal com cerca."),
    Camada("salao", "Salão do Herói", 8000, 2, "Pé-direito alto, lareira acesa e espaço para receber a Guilda."),
    Camada("mansao", "Mansão de Herói", 12000, 3, "A casa que o porto aponta quando conta as suas histórias."),
)
COMODOS: tuple[Comodo, ...] = (
    Comodo("trofeus", "Quarto de Troféus", (800, 1200), 0,
           "As páginas do Bestiário e os marcos da Torre que você já conquistou."),
    Comodo("galeria", "Galeria de Retratos e Títulos", (600, 900), 1,
           "O seu retrato e o título que você exibe; trocar o título troca o quadro."),
    Comodo("estandarte", "Estandarte da Guilda", (400, 600), 1, "O pano da Guilda pendurado na entrada."),
    Comodo("jardim", "Jardim", (600, 900), 2, "Canteiros, sombra e o lugar onde as bestas adestradas moram."),
    Comodo("oficina", "Oficina de Exibição das Armas", (800, 1200), 2,
           "As armas raras que você carrega, expostas sem sair do seu cinto."),
)
COMODO_POR_ID = {c.id: c for c in COMODOS}
NIVEL_MAX_COMODO = 2
VAGAS_MAX = 3
TETO_RUNAS = 32000
FONTE_RUNAS = "casa_heroi"  # source_type do lançamento na carteira
RANKS = ("E", "D", "C", "B", "A", "S")

CASA_MIGRATIONS = {
    "casa_v1": """
        CREATE TABLE IF NOT EXISTS casa_heroi (
            personagem_id TEXT PRIMARY KEY REFERENCES characters(id),
            user_id TEXT NOT NULL REFERENCES users(id),
            camada INTEGER NOT NULL DEFAULT 0 CHECK (camada >= 0 AND camada <= 3),
            comodos_json TEXT NOT NULL DEFAULT '{}',
            bestas_json TEXT NOT NULL DEFAULT '[]',
            visita_aberta INTEGER NOT NULL DEFAULT 0 CHECK (visita_aberta IN (0, 1)),
            runas_gastas INTEGER NOT NULL DEFAULT 0 CHECK (runas_gastas >= 0 AND runas_gastas <= 32000),
            concedida_em INTEGER NOT NULL,
            atualizada_em INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS casa_heroi_dono ON casa_heroi (user_id);
    """,
}


# ----------------------------------------------------------------------------- regras puras
def vagas(camada: int) -> int:
    """Vagas de bestas pela camada: 0, 1, 2, 3. A Mansão fica no teto (não há 4ª)."""
    return min(VAGAS_MAX, CAMADAS[max(0, min(camada, len(CAMADAS) - 1))].vagas)


def custo_total_camadas() -> int:
    return sum(c.custo for c in CAMADAS)


def custo_total_comodos() -> int:
    return sum(sum(c.custos) for c in COMODOS)


def proxima_camada(camada: int) -> Camada | None:
    return CAMADAS[camada + 1] if camada + 1 < len(CAMADAS) else None


def proximo_nivel(comodos: dict, comodo: Comodo) -> int | None:
    nivel = int(comodos.get(comodo.id) or 0)
    return nivel + 1 if nivel < NIVEL_MAX_COMODO else None


def gasto(camada: int, comodos: dict) -> int:
    """Runas já gastas na casa, recalculadas do estado (a coluna runas_gastas confere)."""
    camadas = sum(c.custo for c in CAMADAS[1:camada + 1])
    return camadas + sum(sum(c.custos[:int(comodos.get(c.id) or 0)]) for c in COMODOS)


def indice_rank(rank: str | None) -> int:
    """Herói sem rank (ficha antiga) conta como E, o primeiro degrau."""
    return RANKS.index(rank) if rank in RANKS else 0


def pode_adestrar(rank_criatura: str | None, rank_heroi: str | None) -> bool:
    """Adendo do Erick: besta acima do rank do herói não é adestrada."""
    return rank_criatura not in RANKS or RANKS.index(rank_criatura) <= indice_rank(rank_heroi)


# ----------------------------------------------------------------------------- persistência
def migrar(store) -> None:
    """Aplica ``casa_v1`` uma vez (SQLite numa transação só; PostgreSQL pelo tradutor do Store)."""
    db = store._db
    with store._lock:
        feitas = {row["id"] for row in db.execute("SELECT id FROM schema_migrations")}
        for nome, script in CASA_MIGRATIONS.items():
            if nome in feitas:
                continue
            if isinstance(db, sqlite3.Connection):
                try:
                    db.executescript(f"BEGIN IMMEDIATE; {script}\nINSERT OR IGNORE INTO schema_migrations "
                                     f"(id, applied_at) VALUES ('{nome}', strftime('%s','now')); COMMIT;")
                except BaseException:
                    if db.in_transaction:
                        db.rollback()
                    raise
                continue
            db.executescript(script)
            db.execute("INSERT OR IGNORE INTO schema_migrations (id, applied_at) VALUES (?, strftime('%s','now'))",
                       (nome,))
            db.commit()


def _json(bruto, padrao):
    try:
        valor = json.loads(bruto) if bruto else padrao
    except (TypeError, ValueError):
        return padrao
    return valor if isinstance(valor, type(padrao)) else padrao


def _heroi(db, personagem_id: str) -> dict | None:
    row = db.execute("SELECT id, user_id, name, sheet_json, satchel_json FROM characters WHERE id = ?",
                     (personagem_id,)).fetchone()
    if row is None:
        return None
    return {"id": row["id"], "user_id": row["user_id"], "nome": row["name"],
            "ficha": _json(row["sheet_json"], {}), "mochila": _json(row["satchel_json"], {})}


def _linha(db, personagem_id: str) -> dict | None:
    row = db.execute("SELECT * FROM casa_heroi WHERE personagem_id = ?", (personagem_id,)).fetchone()
    if row is None:
        return None
    return {"camada": int(row["camada"]), "comodos": _json(row["comodos_json"], {}),
            "bestas": [str(b) for b in _json(row["bestas_json"], [])], "visitaAberta": bool(row["visita_aberta"]),
            "runasGastas": int(row["runas_gastas"]), "concedidaEm": int(row["concedida_em"])}


def concluiu_primeira_missao(db, personagem_id: str) -> bool:
    """D-33.06: a Guilda cede o Barraco quando o herói conclui a primeira missão."""
    for row in db.execute("SELECT world_json FROM sagas WHERE character_id = ?", (personagem_id,)):
        if _json(row["world_json"], {}).get("objetivoStatus") == "concluida":
            return True
    return False


def _gravar(db, personagem_id: str, casa: dict, now: int) -> None:
    db.execute(
        """UPDATE casa_heroi SET camada = ?, comodos_json = ?, bestas_json = ?, visita_aberta = ?, runas_gastas = ?,
               atualizada_em = ? WHERE personagem_id = ?""",
        (casa["camada"], json.dumps(casa["comodos"], sort_keys=True), json.dumps(casa["bestas"]),
         1 if casa["visitaAberta"] else 0, gasto(casa["camada"], casa["comodos"]), now, personagem_id))


def _do_dono(db, user_id: str, personagem_id: str) -> dict:
    heroi = _heroi(db, personagem_id)
    if heroi is None or heroi["user_id"] != user_id:
        raise CasaErro(404, "nao_encontrado", "Herói não encontrado.")
    return heroi


def garantir(db, user_id: str, personagem_id: str, now: int) -> tuple[dict, dict | None]:
    """O herói e a casa dele. Sem casa e com a 1ª missão concluída, a Guilda entrega o Barraco agora."""
    heroi = _do_dono(db, user_id, personagem_id)
    casa = _linha(db, personagem_id)
    if casa is None and concluiu_primeira_missao(db, personagem_id):
        db.execute("INSERT OR IGNORE INTO casa_heroi (personagem_id, user_id, concedida_em, atualizada_em) "
                   "VALUES (?, ?, ?, ?)", (personagem_id, user_id, now, now))
        casa = _linha(db, personagem_id)
    return heroi, casa


def _exigir_casa(casa: dict | None) -> dict:
    if casa is None:
        raise CasaErro(409, "sem_casa", "Conclua a sua primeira missão: a Guilda te entrega o Barraco.")
    return casa


def _cobrar(store, db, personagem_id: str, custo: int, chave: str, motivo: str, now: int) -> None:
    from app.wallet import WalletError

    if db.execute("SELECT 1 FROM wallet_transactions WHERE idempotency_key = ?", (chave,)).fetchone():
        return  # degrau já pago (clique duplo): não desconta de novo
    saldo = store._balance(db, "personagem", personagem_id, "runas", now)
    if saldo < custo:
        falta = custo - saldo
        raise CasaErro(400, "saldo", f"{'Falta' if falta == 1 else 'Faltam'} {runas(falta)}.")
    try:
        store._wallet_apply(db, "personagem", personagem_id, "runas", -custo, reason=motivo,
                            source_type=FONTE_RUNAS, source_id=personagem_id, key=chave, now=now)
    except WalletError as erro:
        raise CasaErro(400, "saldo", "Saldo de Runas insuficiente.") from erro


def _passo_camada(casa: dict, personagem_id: str) -> tuple[int, str, str]:
    alvo = proxima_camada(casa["camada"])
    if alvo is None:
        raise CasaErro(409, "teto", "A Mansão de Herói é a última camada.")
    casa["camada"] += 1
    return alvo.custo, f"casa:{personagem_id}:camada:{casa['camada']}", f"Casa do Herói: {alvo.nome}"


def _passo_comodo(casa: dict, personagem_id: str, comodo_id: str) -> tuple[int, str, str]:
    comodo = COMODO_POR_ID.get(str(comodo_id or ""))
    if comodo is None:
        raise CasaErro(400, "comodo", "Esse cômodo não existe.")
    if casa["camada"] < comodo.desde:
        raise CasaErro(409, "camada", f"Este cômodo abre quando a casa vira {CAMADAS[comodo.desde].nome}.")
    nivel = proximo_nivel(casa["comodos"], comodo)
    if nivel is None:
        raise CasaErro(409, "teto", f"{comodo.nome}: já está no último nível.")
    casa["comodos"] = {**casa["comodos"], comodo.id: nivel}
    return comodo.custos[nivel - 1], f"casa:{personagem_id}:comodo:{comodo.id}:{nivel}", \
        f"Casa do Herói: {comodo.nome} (nível {nivel})"


def _degrau_atual(casa: dict, alvo: str, comodo_id: str) -> int:
    return casa["camada"] if alvo == "camada" else int(casa["comodos"].get(str(comodo_id or "")) or 0)


def melhorar(store, user_id: str, personagem_id: str, alvo: str, comodo_id: str, now: int,
             de: int | None = None) -> dict:
    """Compra a próxima camada (alvo="camada") ou o próximo nível de um cômodo (alvo="comodo"), em Runas.
    `de` é o degrau que a tela mostrava: se a casa já mudou (o 1º clique de um clique duplo já comprou), recusa
    em vez de comprar o degrau seguinte."""
    with store.transaction() as db:
        _heroi_atual, casa = garantir(db, user_id, personagem_id, now)
        casa = dict(_exigir_casa(casa))
        if de is not None and _degrau_atual(casa, alvo, comodo_id) != de:
            raise CasaErro(409, "mudou", "Essa melhoria já foi feita.")
        if alvo == "camada":
            custo, chave, motivo = _passo_camada(casa, personagem_id)
        elif alvo == "comodo":
            custo, chave, motivo = _passo_comodo(casa, personagem_id, comodo_id)
        else:
            raise CasaErro(400, "alvo", "Escolha a camada ou um cômodo.")
        if gasto(casa["camada"], casa["comodos"]) > TETO_RUNAS:  # invariante do desenho; nunca deve disparar
            raise CasaErro(409, "teto", "A casa já está completa.")
        _cobrar(store, db, personagem_id, custo, chave, motivo, now)
        _gravar(db, personagem_id, casa, now)
    return {"custo": custo, "motivo": motivo}


def abrir_visita(store, user_id: str, personagem_id: str, aberta: bool, now: int) -> None:
    with store.transaction() as db:
        _heroi_atual, casa = garantir(db, user_id, personagem_id, now)
        casa = dict(_exigir_casa(casa))
        casa["visitaAberta"] = bool(aberta)
        _gravar(db, personagem_id, casa, now)


# ----------------------------------------------------------------------------- bestas do Jardim
def bestas_adestraveis(db, user_id: str, rank_heroi: str | None) -> list[dict]:
    """Provisório (não existe sistema de adestramento no jogo): adestrada = criatura ESTUDADA no Bestiário da conta
    (etapa 3), com rank até o do herói. Trocar a regra de adestrar é trocar só esta função."""
    from app import bestiario

    try:
        meus = bestiario._meus(db, user_id)
    except sqlite3.OperationalError:
        return []
    rank_conta = bestiario._rank_da_conta(bestiario._fichas_da_conta(db, user_id))
    saida = []
    for c in bestiario.COLECIONAVEIS:
        if bestiario.etapa(meus.get(c.id), c.rank, rank_conta) == 3 and pode_adestrar(c.rank, rank_heroi):
            saida.append({"id": c.id, "nome": c.nome, "rank": c.rank, "mundo": c.mundo})
    return saida


def _rank_heroi(heroi: dict) -> str | None:
    from app.guilda import estado

    return estado(heroi["ficha"])["rank"]


def abrigar(store, user_id: str, personagem_id: str, besta_id: str, now: int) -> None:
    """Põe uma besta adestrada no Jardim, se houver vaga pela camada."""
    with store.transaction() as db:
        heroi, casa = garantir(db, user_id, personagem_id, now)
        casa = dict(_exigir_casa(casa))
        besta_id = str(besta_id or "")
        if besta_id in casa["bestas"]:
            raise CasaErro(409, "repetida", "Essa besta já mora no Jardim.")
        if len(casa["bestas"]) >= vagas(casa["camada"]):
            raise CasaErro(409, "vagas", "Sem vaga no Jardim: suba a casa para abrir outra.")
        if besta_id not in {b["id"] for b in bestas_adestraveis(db, user_id, _rank_heroi(heroi))}:
            raise CasaErro(400, "besta", "Essa besta não está adestrada por você.")
        casa["bestas"] = [*casa["bestas"], besta_id]
        _gravar(db, personagem_id, casa, now)


def soltar(store, user_id: str, personagem_id: str, besta_id: str, now: int) -> None:
    with store.transaction() as db:
        _heroi_atual, casa = garantir(db, user_id, personagem_id, now)
        casa = dict(_exigir_casa(casa))
        if str(besta_id or "") not in casa["bestas"]:
            raise CasaErro(404, "besta", "Essa besta não mora no Jardim.")
        casa["bestas"] = [b for b in casa["bestas"] if b != str(besta_id)]
        _gravar(db, personagem_id, casa, now)


# ----------------------------------------------------------------------------- troféus e exibição
def trofeus_bestiario(db, user_id: str) -> dict:
    """Só o já conquistado: mundos vencidos inteiros, famílias estudadas (títulos) e páginas obtidas."""
    from app import bestiario

    try:
        meus = bestiario._meus(db, user_id)
    except sqlite3.OperationalError:
        return {"paginas": 0, "estudadas": 0, "mundos": [], "titulos": []}
    rank_conta = bestiario._rank_da_conta(bestiario._fichas_da_conta(db, user_id))
    mundos, familias = bestiario._colecao(meus, rank_conta, set())
    return {"paginas": len(meus),
            "estudadas": sum(1 for cid, reg in meus.items() if bestiario.etapa(reg, None, rank_conta) == 3),
            "mundos": [m["mundo"] for m in mundos if m["completo"]],
            "titulos": [f["titulo"] for f in familias if f["completa"]]}


def trofeus_torre(db, personagem_id: str) -> list[dict]:
    """Marcos da Torre já liquidados (o herói os guardou) e o melhor andar solo, por temporada."""
    try:
        marcos = db.execute(
            "SELECT temporada, marco FROM torre_marcos WHERE personagem_id = ? AND estado = 'liquidado' "
            "ORDER BY temporada, marco", (personagem_id,)).fetchall()
        recordes = {r["temporada"]: int(r["andar"]) for r in db.execute(
            "SELECT temporada, andar FROM torre_recordes WHERE modalidade = 'solo' AND dono_id = ?", (personagem_id,))}
    except sqlite3.OperationalError:
        return []
    por_temporada: dict[str, list[int]] = {}
    for r in marcos:
        por_temporada.setdefault(r["temporada"], []).append(int(r["marco"]))
    return [{"temporada": t, "marcos": por_temporada.get(t, []), "melhorAndar": recordes.get(t, 0)}
            for t in sorted(set(por_temporada) | {t for t, andar in recordes.items() if andar > 0})]


def armas_expostas(heroi: dict) -> list[str]:
    """As armas acima de comum que o herói tem (equipadas ou na mochila). Exibir não desequipa nem duplica."""
    from app.engine.equipment import equipped_item
    from app.items import descrever

    mochila = heroi["mochila"] if isinstance(heroi["mochila"], dict) else {}
    nomes = [str(n) for n in mochila.get("inventario") or []]
    for slot in ("arma", "distancia"):
        item = equipped_item(mochila, slot)
        if item and item.get("nome"):
            nomes.append(str(item["nome"]))
    vistos, saida = set(), []
    for nome in nomes:
        info = descrever(nome)
        if info["categoria"] == "arma" and info["raridade"] != "comum" and nome not in vistos:
            vistos.add(nome)
            saida.append(nome)
    return saida


def _comodos_publicos(casa: dict) -> list[dict]:
    lista = []
    for c in COMODOS:
        nivel = int(casa["comodos"].get(c.id) or 0)
        prox = proximo_nivel(casa["comodos"], c)
        lista.append({"id": c.id, "nome": c.nome, "descricao": c.descricao, "nivel": nivel,
                      "nivelMax": NIVEL_MAX_COMODO, "liberado": casa["camada"] >= c.desde,
                      "abreEm": CAMADAS[c.desde].nome,
                      "proximoCusto": c.custos[prox - 1] if prox else None})
    return lista


def _camada_publica(indice: int) -> dict:
    c = CAMADAS[indice]
    return {"indice": indice, "id": c.id, "nome": c.nome, "descricao": c.descricao, "vagas": vagas(indice)}


def _bestas_publicas(casa: dict) -> list[dict]:
    from app import bestiario

    saida = []
    for bid in casa["bestas"]:
        c = bestiario._POR_ID.get(bid)
        if c is not None:
            saida.append({"id": c.id, "nome": c.nome, "rank": c.rank, "mundo": c.mundo})
    return saida


def _interior(db, heroi: dict, casa: dict, titulo: str | None) -> dict:
    """O que a casa exibe, igual para o dono e para a visita (sem saldo, inventário nem ficha)."""
    from app.guilda import GUILDA

    comodos = casa["comodos"]
    return {
        "heroi": heroi["nome"],
        "camada": _camada_publica(casa["camada"]),
        "comodos": _comodos_publicos(casa),
        "jardim": {"vagas": vagas(casa["camada"]), "bestas": _bestas_publicas(casa)},
        "trofeus": ({"bestiario": trofeus_bestiario(db, heroi["user_id"]), "torre": trofeus_torre(db, heroi["id"])}
                    if comodos.get("trofeus") else None),
        "galeria": ({"retrato": heroi["ficha"].get("retrato"), "titulo": titulo} if comodos.get("galeria") else None),
        "estandarte": GUILDA if comodos.get("estandarte") else None,
        "oficina": armas_expostas(heroi) if comodos.get("oficina") else None,
    }


def ver(store, user_id: str, personagem_id: str, now: int, titulo: str | None = None) -> dict:
    """A tela do dono: a casa, a próxima melhoria, o saldo e as bestas que podem morar no Jardim."""
    with store.transaction() as db:
        heroi, casa = garantir(db, user_id, personagem_id, now)
        saldo = store._balance(db, "personagem", personagem_id, "runas", now)
        if casa is None:
            return {"temCasa": False, "heroi": heroi["nome"], "runas": saldo,
                    "condicao": "Conclua a sua primeira missão: a Guilda te entrega o Barraco."}
        prox = proxima_camada(casa["camada"])
        moram = set(casa["bestas"])
        return {
            "temCasa": True, "runas": saldo, "visitaAberta": casa["visitaAberta"],
            "gasto": gasto(casa["camada"], casa["comodos"]), "teto": TETO_RUNAS,
            "proximaCamada": ({**_camada_publica(casa["camada"] + 1), "custo": prox.custo} if prox else None),
            "adestradas": [b for b in bestas_adestraveis(db, user_id, _rank_heroi(heroi)) if b["id"] not in moram],
            **_interior(db, heroi, casa, titulo),
        }


def visitar(store, personagem_id: str, titulo: str | None = None) -> dict:
    """Visita de outra pessoa: só leitura, só com a casa aberta. Não grava nada (nem a concessão do Barraco)."""
    with store._lock:
        db = store._db
        heroi = _heroi(db, personagem_id)
        casa = _linha(db, personagem_id) if heroi else None
        if heroi is None or casa is None or not casa["visitaAberta"]:
            raise CasaErro(404, "fechada", "Essa casa não está aberta para visitas.")
        dono = db.execute("SELECT username FROM users WHERE id = ?", (heroi["user_id"],)).fetchone()
        return {"visita": True, "dono": dono["username"] if dono else None, **_interior(db, heroi, casa, titulo)}


def dono_de(store, personagem_id: str) -> str | None:
    with store._lock:
        row = store._db.execute("SELECT u.username FROM characters c JOIN users u ON u.id = c.user_id "
                                "WHERE c.id = ?", (personagem_id,)).fetchone()
    return row["username"] if row else None
