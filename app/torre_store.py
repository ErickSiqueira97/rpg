"""Torre Infinita no Store (PR 02 do checklist do Astra, Missão 9): só a persistência.

Cinco tabelas, criadas pela migração versionada ``torre_v1`` (``schema_migrations``, o mesmo mecanismo das
migrações de memória, eco e pagamentos), iguais no SQLite e no PostgreSQL (``app/db_postgres.py`` traduz):

- ``torre_subidas``: a subida de um herói (solo) ou de uma mesa (grupo). Guarda a versão e a impressão digital da
  escada com que começou (R14: nenhum método muda as duas depois), a temporada, o andar, os turnos de combate, a
  etapa (intervalo/combate), o retrato do combate em curso e a escala congelada do grupo, o estado e o motivo do
  encerramento. ``revisao`` sobe a cada escrita: quem grava diz qual revisão leu, e escrita velha é recusada.
- ``torre_participantes``: quem sobe, o estado individual e o retrato de recursos (PV/PE da subida, consumíveis
  registrados na entrada e os atuais). A trava "um herói, uma subida ativa" é um índice único parcial no banco.
  PR 04: quando o herói sai de ``ativo`` (encerramento ou saída individual), na mesma transação, o que ele gastou
  na Torre (entrada − atuais) sai da mochila real (``characters.satchel_json``); o resto nunca saiu dela.
- ``torre_marcos``: um marco por temporada + herói + marco, SEM a modalidade na chave (R02): Solo e Grupo dividem
  o mesmo registro. Estados alcançado → pendente → liquidado, ou perdido. PR 05: na transação que tira o herói de
  ``ativo``, recuo/conclusão LIQUIDAM os marcos dele da subida (estado + Runas pela carteira, ``_wallet_apply``, com
  chave única); a queda os estaciona em ``pendente`` até a perda os resolver na mesma transação; e o abandono
  nunca fica estacionado (DECIDIDO, Erick, 25/12: entre andares liquida 100%; no meio da luta, a perda da queda
  suave). As regras ficam em ``app/torre_marcos.py``.
- ``torre_recordes``: o melhor resultado por herói (solo) e por mesa (grupo), por temporada. Ranking é do PR 10.
- ``torre_acoes``: a trilha enxuta da subida (o que, quando, em que andar), só de acréscimo.

O catálogo (``app/torre_catalogo.py``, PR 01) não é importado: a subida guarda versão e impressão como texto.
Tudo o que a subida precisa para continuar fica no banco (R05); nada mora só na memória do processo.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections import Counter

MODALIDADES = ("solo", "grupo")
MOTIVOS = ("queda", "recuo", "conclusao", "abandono")
ETAPAS = ("intervalo", "combate")
ESTADOS_PARTICIPANTE = ("ativo", "caido", "recuou", "concluiu", "abandonou")
SAIDAS_INDIVIDUAIS = ("caido", "recuou")
# Quem ainda está de pé quando a subida encerra sai com o estado do motivo.
SAIDA_POR_MOTIVO = {"queda": "caido", "recuo": "recuou", "conclusao": "concluiu", "abandono": "abandonou"}
ESTADOS_MARCO = ("alcancado", "pendente", "liquidado", "perdido")
# estado novo -> estados de onde ele pode vir. Liquidado e perdido são finais.
TRANSICOES_MARCO = {
    "pendente": ("alcancado",),
    "liquidado": ("alcancado", "pendente"),
    "perdido": ("alcancado", "pendente"),
}
# PR 05: o que cada saída faz com os marcos ainda não liquidados da subida. Recuar ou concluir guarda 100% (desenho:
# "encerrar a subida e guardar as recompensas"); cair ESTACIONA em pendente até a perda do PR 06 dizer, na mesma
# transação, quais se perdem (o resto liquida). Abandonar NÃO fica estacionado (DECIDIDO, Erick, 25/12): o
# estacionamento é só o primeiro passo da transação, que sempre resolve o abandono — com a perda que o motor
# passa (meio da luta, queda suave) ou liquidando 100% (entre andares, saída limpa).
SAIDAS_QUE_LIQUIDAM = ("recuou", "concluiu")
SAIDAS_QUE_ESTACIONAM = ("caido", "abandonou")
FONTE_RUNAS_MARCO = "torre_marco"  # source_type do lançamento na carteira
GRUPO_MIN, GRUPO_MAX = 2, 8
# Campos que o motor pode mudar numa subida ativa. Versão/impressão do catálogo, temporada e modalidade ficam de
# fora de propósito (R14): a subida nunca troca de escada.
CAMPOS_SUBIDA = {
    "andar_atual": "andar_atual", "andar_maximo": "andar_maximo", "turnos": "turnos", "etapa": "etapa",
    "combate": "combate_json", "escala": "escala_json",
}
_JSON_SUBIDA = ("combate_json", "escala_json")
_JSON_PARTICIPANTE = ("consumiveis_entrada_json", "consumiveis_json")


def _em(valores) -> str:
    return ", ".join(f"'{valor}'" for valor in valores)


TORRE_MIGRATIONS = {
    "torre_v1": f"""
        CREATE TABLE IF NOT EXISTS torre_subidas (
            id TEXT PRIMARY KEY,
            modalidade TEXT NOT NULL CHECK (modalidade IN ({_em(MODALIDADES)})),
            mesa_id TEXT,
            anfitriao_user_id TEXT NOT NULL REFERENCES users(id),
            catalogo_versao TEXT NOT NULL CHECK (catalogo_versao <> ''),
            catalogo_impressao TEXT NOT NULL CHECK (catalogo_impressao <> ''),
            temporada TEXT NOT NULL CHECK (temporada <> ''),
            andar_atual INTEGER NOT NULL DEFAULT 1 CHECK (andar_atual >= 1),
            andar_maximo INTEGER NOT NULL DEFAULT 0 CHECK (andar_maximo >= 0),
            turnos INTEGER NOT NULL DEFAULT 0 CHECK (turnos >= 0),
            etapa TEXT NOT NULL DEFAULT 'intervalo' CHECK (etapa IN ({_em(ETAPAS)})),
            combate_json TEXT,
            escala_json TEXT,
            estado TEXT NOT NULL DEFAULT 'ativa' CHECK (estado IN ('ativa', 'encerrada')),
            motivo TEXT CHECK (motivo IS NULL OR motivo IN ({_em(MOTIVOS)})),
            revisao INTEGER NOT NULL DEFAULT 0,
            iniciada_em INTEGER NOT NULL,
            ultima_acao_em INTEGER NOT NULL,
            encerrada_em INTEGER,
            CHECK ((modalidade = 'solo' AND mesa_id IS NULL) OR (modalidade = 'grupo' AND mesa_id IS NOT NULL)),
            CHECK ((estado = 'ativa' AND motivo IS NULL AND encerrada_em IS NULL)
                   OR (estado = 'encerrada' AND motivo IS NOT NULL AND encerrada_em IS NOT NULL))
        );
        CREATE UNIQUE INDEX IF NOT EXISTS torre_uma_subida_ativa_por_mesa
            ON torre_subidas (mesa_id) WHERE estado = 'ativa';
        CREATE INDEX IF NOT EXISTS torre_subidas_estado ON torre_subidas (estado, iniciada_em);
        CREATE TABLE IF NOT EXISTS torre_participantes (
            subida_id TEXT NOT NULL REFERENCES torre_subidas(id),
            personagem_id TEXT NOT NULL REFERENCES characters(id),
            user_id TEXT NOT NULL REFERENCES users(id),
            assento INTEGER NOT NULL CHECK (assento >= 1),
            estado TEXT NOT NULL DEFAULT 'ativo' CHECK (estado IN ({_em(ESTADOS_PARTICIPANTE)})),
            pv INTEGER NOT NULL CHECK (pv >= 0),
            pv_max INTEGER NOT NULL CHECK (pv_max >= 1),
            pe INTEGER NOT NULL CHECK (pe >= 0),
            pe_max INTEGER NOT NULL CHECK (pe_max >= 0),
            consumiveis_entrada_json TEXT NOT NULL,
            consumiveis_json TEXT NOT NULL,
            entrou_em INTEGER NOT NULL,
            saiu_em INTEGER,
            andar_saida INTEGER,
            PRIMARY KEY (subida_id, personagem_id),
            UNIQUE (subida_id, assento),
            CHECK (pv <= pv_max),
            CHECK (pe <= pe_max),
            CHECK ((estado = 'ativo' AND saiu_em IS NULL) OR (estado <> 'ativo' AND saiu_em IS NOT NULL))
        );
        CREATE UNIQUE INDEX IF NOT EXISTS torre_uma_subida_ativa_por_heroi
            ON torre_participantes (personagem_id) WHERE estado = 'ativo';
        CREATE TABLE IF NOT EXISTS torre_marcos (
            temporada TEXT NOT NULL CHECK (temporada <> ''),
            personagem_id TEXT NOT NULL REFERENCES characters(id),
            marco INTEGER NOT NULL CHECK (marco >= 1),
            estado TEXT NOT NULL DEFAULT 'alcancado' CHECK (estado IN ({_em(ESTADOS_MARCO)})),
            subida_id TEXT NOT NULL REFERENCES torre_subidas(id),
            modalidade TEXT NOT NULL CHECK (modalidade IN ({_em(MODALIDADES)})),
            runas INTEGER NOT NULL DEFAULT 0 CHECK (runas >= 0),
            alcancado_em INTEGER NOT NULL,
            atualizado_em INTEGER NOT NULL,
            PRIMARY KEY (temporada, personagem_id, marco)
        );
        CREATE INDEX IF NOT EXISTS torre_marcos_subida ON torre_marcos (subida_id);
        CREATE TABLE IF NOT EXISTS torre_recordes (
            temporada TEXT NOT NULL CHECK (temporada <> ''),
            modalidade TEXT NOT NULL CHECK (modalidade IN ({_em(MODALIDADES)})),
            dono_id TEXT NOT NULL CHECK (dono_id <> ''),
            andar INTEGER NOT NULL CHECK (andar >= 0),
            turnos INTEGER NOT NULL CHECK (turnos >= 0),
            subida_id TEXT NOT NULL REFERENCES torre_subidas(id),
            elenco_json TEXT NOT NULL,
            alcancado_em INTEGER NOT NULL,
            PRIMARY KEY (temporada, modalidade, dono_id)
        );
        CREATE TABLE IF NOT EXISTS torre_acoes (
            subida_id TEXT NOT NULL REFERENCES torre_subidas(id),
            seq INTEGER NOT NULL CHECK (seq >= 1),
            andar INTEGER NOT NULL,
            personagem_id TEXT,
            tipo TEXT NOT NULL CHECK (tipo <> ''),
            detalhe_json TEXT NOT NULL,
            chave TEXT,
            em INTEGER NOT NULL,
            PRIMARY KEY (subida_id, seq),
            UNIQUE (subida_id, chave)
        );
        CREATE TRIGGER IF NOT EXISTS torre_acoes_sem_update BEFORE UPDATE ON torre_acoes BEGIN SELECT RAISE(ABORT, 'A trilha da Torre so recebe acrescimos'); END;
        CREATE TRIGGER IF NOT EXISTS torre_acoes_sem_delete BEFORE DELETE ON torre_acoes BEGIN SELECT RAISE(ABORT, 'A trilha da Torre so recebe acrescimos'); END;
    """,
}


class TorreErro(Exception):
    """Pedido que a persistência da Torre recusa (dados incoerentes, subida encerrada, etc.)."""


class ParticipacaoAtiva(TorreErro):
    """Algum herói pedido já está numa subida ativa (solo ou grupo)."""

    def __init__(self, personagens: list[str]):
        super().__init__("Herói já está numa subida ativa da Torre: " + ", ".join(personagens))
        self.personagens = personagens


class MesaComSubidaAtiva(TorreErro):
    """A mesa já tem uma subida ativa."""


class RevisaoDesatualizada(TorreErro):
    """A subida mudou depois da leitura de quem quer gravar (ou não está mais ativa)."""


def _json(valor) -> str:
    return json.dumps(valor, ensure_ascii=False, sort_keys=True)


def _ler(texto):
    return None if texto is None else json.loads(texto)


def _dict(row, campos_json=()) -> dict:
    saida = {chave: row[chave] for chave in row.keys()}
    for campo in campos_json:
        saida[campo.removesuffix("_json")] = _ler(saida.pop(campo))
    return saida


# PR 08: o que a saída lê da subida (o recorde e o andar da queda moram aqui).
_CAMPOS_DA_SAIDA = "andar_atual, andar_maximo, turnos, temporada, modalidade, mesa_id, combate_json"
# PR 08: a última saída individual do grupo encerra a subida com o motivo dela.
MOTIVO_DA_ULTIMA_SAIDA = {"caido": "queda", "recuou": "recuo"}


def _andar_de_saida(row, personagem_id: str, saida: str) -> int:
    """PR 08 (o alerta do PR 07): o andar em que o herói sai da subida. Quem caiu sai no andar DA LUTA em que caiu
    (o ``combate_json`` o marca: ``caidos`` no grupo, ``quedaPendente`` no solo), mesmo que a mesa tenha vencido esse
    andar depois e o ``andar_atual`` já seja o seguinte. Quem recua, conclui ou abandona sai no ``andar_atual``.
    Sem luta gravada (saída direta pela store), o ``andar_atual``, como antes."""
    if saida == "caido":
        combate = _ler(row["combate_json"]) or {}
        caiu = personagem_id in (combate.get("caidos") or []) or bool(combate.get("quedaPendente"))
        if caiu and combate.get("andar"):
            return min(int(combate["andar"]), int(row["andar_atual"]))
    return int(row["andar_atual"])


def _sem_perda(abertos: list[int]) -> list[int]:
    """A "perda" de uma saída limpa: nenhum marco aberto se perde, todos liquidam."""
    return []


def chave_runas_marco(temporada: str, personagem_id: str, marco: int) -> str:
    """Chave de idempotência do pagamento do marco na carteira: uma por temporada + herói + marco (a PK do marco)."""
    return f"torre:marco:{temporada}:{personagem_id}:{int(marco)}"


def _validar_participante(participante: dict) -> None:
    faltam = {"personagem_id", "user_id", "pv", "pv_max", "pe", "pe_max"} - set(participante)
    if faltam:
        raise TorreErro("Participante sem " + ", ".join(sorted(faltam)))


def _validar_abertura(modalidade: str, mesa_id: str | None, participantes: list[dict]) -> None:
    if modalidade not in MODALIDADES:
        raise TorreErro(f"Modalidade desconhecida: {modalidade}")
    if (modalidade == "grupo") != bool(mesa_id):
        raise TorreErro("Subida em grupo precisa da mesa; subida solo não tem mesa")
    minimo, maximo = (1, 1) if modalidade == "solo" else (GRUPO_MIN, GRUPO_MAX)
    if not minimo <= len(participantes) <= maximo:
        raise TorreErro(f"Subida {modalidade} aceita de {minimo} a {maximo} heróis")
    for participante in participantes:
        _validar_participante(participante)
    ids = [p["personagem_id"] for p in participantes]
    if len(set(ids)) != len(ids):
        raise TorreErro("O mesmo herói não ocupa dois assentos")


def consumiveis_gastos(entrada, restantes) -> list[str]:
    """O que saiu do registro da subida: a entrada menos os restantes, unidade a unidade (pela chave do item)."""
    from app.inventory import chave_item

    sobra = Counter(chave_item(nome) for nome in restantes or [])
    gastos = []
    for nome in entrada or []:
        chave = chave_item(nome)
        if sobra[chave] > 0:
            sobra[chave] -= 1
        else:
            gastos.append(nome)
    return gastos


def tirar_da_mochila(satchel: dict, gastos: list[str]) -> tuple[list[str], list[str]]:
    """Tira da mochila real uma unidade por item gasto. Devolve (tirados, os que já não estavam lá)."""
    from app.inventory import _tirar, chave_item

    mochila = list(satchel.get("inventario") or [])
    tirados, faltaram = [], []
    for nome in gastos:
        saiu = _tirar(mochila, chave_item(nome), 1)
        (tirados if saiu else faltaram).extend(saiu or [nome])
    satchel["inventario"] = mochila
    return tirados, faltaram


class TorreStoreMixin:
    """Persistência da Torre no Store. Usa ``self._db``, ``self._lock`` e ``self.transaction()``."""

    def _migrate_torre(self) -> None:
        with self._lock:
            feitas = {row["id"] for row in self._db.execute("SELECT id FROM schema_migrations")}
            for nome, script in TORRE_MIGRATIONS.items():
                if nome in feitas:
                    continue
                if isinstance(self._db, sqlite3.Connection):
                    self._migrate_torre_sqlite(nome, script)
                    continue
                self._db.executescript(script)
                self._db.execute("INSERT OR IGNORE INTO schema_migrations (id, applied_at) VALUES (?, strftime('%s','now'))", (nome,))
                self._db.commit()

    def _migrate_torre_sqlite(self, nome: str, script: str) -> None:
        """No SQLite, a migração e o registro dela entram numa transação só: tudo ou nada, e um fsync só."""
        try:
            self._db.executescript(
                f"BEGIN IMMEDIATE; {script}\nINSERT OR IGNORE INTO schema_migrations (id, applied_at) "
                f"VALUES ('{nome}', strftime('%s','now')); COMMIT;")
        except BaseException:
            if self._db.in_transaction:
                self._db.rollback()
            raise

    # ------------------------------------------------------------------ subidas
    def torre_abrir_subida(self, *, modalidade: str, anfitriao_user_id: str, catalogo_versao: str,
                           catalogo_impressao: str, temporada: str, participantes: list[dict], now: int,
                           mesa_id: str | None = None, escala: dict | None = None) -> dict:
        """Abre a subida com os participantes na ordem dos assentos. Recusa herói já numa subida ativa.

        PR 07: ``escala`` (só no grupo) grava o ``escala_json`` NA MESMA transação da abertura, então não há subida de
        grupo sem a escala da entrada. Depois disso ela não muda mais (R08: ``torre_atualizar_subida`` só a grava sobre
        ``NULL``)."""
        _validar_abertura(modalidade, mesa_id, participantes)
        if escala is not None and modalidade != "grupo":
            raise TorreErro("Escala é da subida em grupo")
        subida_id = str(uuid.uuid4())
        try:
            with self.transaction() as db:
                self._torre_conferir_livres(db, mesa_id, [p["personagem_id"] for p in participantes])
                db.execute(
                    """INSERT INTO torre_subidas (id, modalidade, mesa_id, anfitriao_user_id, catalogo_versao,
                           catalogo_impressao, temporada, escala_json, iniciada_em, ultima_acao_em)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (subida_id, modalidade, mesa_id, anfitriao_user_id, catalogo_versao, catalogo_impressao,
                     temporada, None if escala is None else _json(escala), now, now),
                )
                for assento, participante in enumerate(participantes, 1):
                    self._torre_inserir_participante(db, subida_id, assento, participante, now)
                abertura = {"modalidade": modalidade, "catalogo": catalogo_versao,
                            "participantes": [p["personagem_id"] for p in participantes]}
                if escala is not None:
                    abertura.update(mesa=mesa_id, escala=escala)
                self._torre_acao(db, subida_id, 1, "abertura", None, abertura, None, now)
        except sqlite3.IntegrityError as erro:
            raise TorreErro("A subida não foi aberta: dados recusados pelo banco") from erro
        return self.torre_subida(subida_id)

    def _torre_conferir_livres(self, db, mesa_id: str | None, personagens: list[str]) -> None:
        marcas = ", ".join("?" * len(personagens))
        ocupados = [row["personagem_id"] for row in db.execute(
            f"SELECT personagem_id FROM torre_participantes WHERE estado = 'ativo' AND personagem_id IN ({marcas})",
            tuple(personagens)).fetchall()]
        if ocupados:
            raise ParticipacaoAtiva(sorted(ocupados))
        if mesa_id and db.execute("SELECT 1 FROM torre_subidas WHERE mesa_id = ? AND estado = 'ativa'",
                                  (mesa_id,)).fetchone():
            raise MesaComSubidaAtiva(f"A mesa {mesa_id} já tem uma subida ativa")

    @staticmethod
    def _torre_inserir_participante(db, subida_id: str, assento: int, participante: dict, now: int) -> None:
        consumiveis = _json(participante.get("consumiveis") or [])
        db.execute(
            """INSERT INTO torre_participantes (subida_id, personagem_id, user_id, assento, pv, pv_max, pe, pe_max,
                   consumiveis_entrada_json, consumiveis_json, entrou_em)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (subida_id, participante["personagem_id"], participante["user_id"], assento, int(participante["pv"]),
             int(participante["pv_max"]), int(participante["pe"]), int(participante["pe_max"]), consumiveis,
             consumiveis, now),
        )

    def torre_subida(self, subida_id: str) -> dict | None:
        """A subida com os participantes (por assento), lida inteira do banco."""
        with self._lock:
            row = self._db.execute("SELECT * FROM torre_subidas WHERE id = ?", (subida_id,)).fetchone()
            if row is None:
                return None
            participantes = self._db.execute(
                "SELECT * FROM torre_participantes WHERE subida_id = ? ORDER BY assento", (subida_id,)).fetchall()
            # Outra conexão pode encerrar a subida entre os dois SELECTs. Na solo, se o herói
            # já saiu, releia o cabeçalho para devolver a mesma saída ao pedido repetido.
            if (row["modalidade"] == "solo" and row["estado"] == "ativa" and participantes
                    and participantes[0]["estado"] != "ativo"):
                row = self._db.execute("SELECT * FROM torre_subidas WHERE id = ?", (subida_id,)).fetchone()
                if row is None:
                    return None
        subida = _dict(row, _JSON_SUBIDA)
        subida["participantes"] = [_dict(p, _JSON_PARTICIPANTE) for p in participantes]
        return subida

    def torre_subida_ativa_do_heroi(self, personagem_id: str) -> dict | None:
        """A subida ativa em que o herói ainda está de pé (solo ou grupo), para retomar."""
        with self._lock:
            row = self._db.execute(
                """SELECT s.id FROM torre_participantes p JOIN torre_subidas s ON s.id = p.subida_id
                   WHERE p.personagem_id = ? AND p.estado = 'ativo' AND s.estado = 'ativa'""",
                (personagem_id,)).fetchone()
        return self.torre_subida(row["id"]) if row else None

    def torre_ultima_saida(self, personagem_id: str) -> dict | None:
        """PR 06: a última vez que o herói saiu da Torre (o participante, com o motivo da subida), ou None."""
        with self._lock:
            row = self._db.execute(
                """SELECT p.*, s.motivo, s.modalidade, s.temporada FROM torre_participantes p
                   JOIN torre_subidas s ON s.id = p.subida_id
                   WHERE p.personagem_id = ? AND p.estado <> 'ativo'
                   ORDER BY p.saiu_em DESC, s.iniciada_em DESC LIMIT 1""", (personagem_id,)).fetchone()
        return _dict(row, _JSON_PARTICIPANTE) if row else None

    def torre_subida_ativa_da_mesa(self, mesa_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute("SELECT id FROM torre_subidas WHERE mesa_id = ? AND estado = 'ativa'",
                                   (mesa_id,)).fetchone()
        return self.torre_subida(row["id"]) if row else None

    def torre_subidas_ativas(self) -> list[dict]:
        """Todas as subidas ativas: o que um processo novo precisa para retomar depois de reiniciar."""
        with self._lock:
            ids = [row["id"] for row in self._db.execute(
                "SELECT id FROM torre_subidas WHERE estado = 'ativa' ORDER BY iniciada_em, id").fetchall()]
        return [subida for subida in map(self.torre_subida, ids) if subida]

    def torre_atualizar_subida(self, subida_id: str, *, revisao: int, now: int,
                               recursos: dict | list[dict] | None = None, **campos) -> dict:
        """Grava andar, turnos, etapa, combate ou escala de uma subida ativa, se ninguém gravou depois da leitura
        (``revisao``). A escala do grupo é gravada uma vez só (R08). Versão do catálogo não é campo daqui (R14).

        ``recursos`` (``personagem_id`` + ``pv``/``pe``/``consumiveis``) grava o participante NA MESMA transação
        (PR 04): o consumo de uma poção nunca fica gravado no combate sem estar no participante, nem o contrário.
        PR 07: no grupo, ``recursos`` é a lista de todos os participantes, gravados juntos (ou nenhum)."""
        desconhecidos = set(campos) - set(CAMPOS_SUBIDA)
        if desconhecidos or not campos:
            raise TorreErro("Campos que a subida não aceita: " + ", ".join(sorted(desconhecidos) or ["(nenhum)"]))
        valores = [_json(v) if CAMPOS_SUBIDA[k].endswith("_json") else v for k, v in campos.items()]
        sets = ", ".join(f"{CAMPOS_SUBIDA[k]} = ?" for k in campos)
        trava_escala = " AND escala_json IS NULL" if "escala" in campos else ""
        try:
            with self.transaction() as db:
                mudou = db.execute(
                    f"""UPDATE torre_subidas SET {sets}, revisao = revisao + 1, ultima_acao_em = ?
                        WHERE id = ? AND estado = 'ativa' AND revisao = ?{trava_escala}""",
                    (*valores, now, subida_id, int(revisao))).rowcount
                if mudou == 1 and recursos is not None:
                    for um in recursos if isinstance(recursos, list) else [recursos]:
                        self._torre_gravar_recursos(db, subida_id, um)
        except sqlite3.IntegrityError as erro:
            raise TorreErro("Valor recusado pelo banco na subida") from erro
        if mudou != 1:
            raise RevisaoDesatualizada("Subida inexistente, encerrada, gravada depois da leitura ou com escala já fixada")
        return self.torre_subida(subida_id)

    @staticmethod
    def _torre_gravar_recursos(db, subida_id: str, recursos: dict) -> None:
        campos = {"pv": recursos.get("pv"), "pe": recursos.get("pe"),
                  "consumiveis_json": None if recursos.get("consumiveis") is None else _json(recursos["consumiveis"])}
        campos = {k: v for k, v in campos.items() if v is not None}
        if not campos:
            return
        sets = ", ".join(f"{k} = ?" for k in campos)
        mudou = db.execute(
            f"UPDATE torre_participantes SET {sets} WHERE subida_id = ? AND personagem_id = ? AND estado = 'ativo'",
            (*campos.values(), subida_id, recursos.get("personagem_id"))).rowcount
        if mudou != 1:
            raise TorreErro("Participante não está de pé numa subida ativa")

    def torre_encerrar_subida(self, subida_id: str, *, motivo: str, now: int, pv_saida: int | None = None,
                              perda=None, recorde: bool = False) -> dict:
        """Encerra a subida (queda, recuo, conclusão, abandono). Quem estava de pé sai com o estado do motivo.

        PR 06, tudo na MESMA transação da saída (a mochila do PR 04 e os marcos do PR 05 já estão nela):
        ``pv_saida`` é o PV com que quem estava de pé sai (1 na queda); ``perda`` (na queda; no abandono, é a
        queda suave do meio da luta) recebe os marcos abertos do herói nesta subida, lidos aqui dentro, e devolve
        os que se perdem (o resto liquida); ``recorde`` grava o recorde (andar mais alto vencido + turnos; PR 08:
        no grupo, o da mesa). Ou a saída inteira grava, ou nada grava. PR 08: quem caiu sai no andar da queda
        (``_andar_de_saida``), por herói. O abandono sem ``perda`` liquida 100% (DECIDIDO, Erick, 25/12: entre
        andares é saída limpa) — marco de abandono nunca fica em ``pendente``."""
        if motivo not in MOTIVOS:
            raise TorreErro(f"Motivo desconhecido: {motivo}")
        if perda is not None and motivo not in ("queda", "abandono"):
            raise TorreErro("Só a queda e o abandono no meio da luta perdem marcos: recuo e conclusão guardam 100%")
        with self.transaction() as db:
            row = db.execute(f"SELECT {_CAMPOS_DA_SAIDA} FROM torre_subidas WHERE id = ? AND estado = 'ativa'",
                             (subida_id,)).fetchone()
            if row is None:
                raise RevisaoDesatualizada("Subida inexistente ou já encerrada")
            ativos = self._torre_ativos(db, subida_id)
            saida = SAIDA_POR_MOTIVO[motivo]
            # Quem ainda está de pé sai agora: a mochila real dele perde o que foi gasto na Torre (PR 04, R03).
            # PR 05: e os marcos dele são liquidados ou estacionados, na mesma transação. PR 06: na queda, a perda.
            # PR 08: quem caiu sai no andar DA QUEDA (``_andar_de_saida``), não no ``andar_atual``.
            # Abandono (DECIDIDO, Erick, 25/12): a mesma transação sempre resolve — com a perda (meio da luta)
            # ou liquidando 100% (entre andares); nada fica em ``pendente``.
            for pid in ativos:
                andar_saida = _andar_de_saida(row, pid, saida)
                self._torre_devolver_mochila(db, subida_id, pid, andar_saida, now)
                self._torre_marcos_na_saida(db, subida_id, pid, saida, andar_saida, now)
                if perda is not None:
                    self._torre_perder_na_queda(db, subida_id, pid, perda, andar_saida, now)
                elif motivo == "abandono":
                    self._torre_perder_na_queda(db, subida_id, pid, _sem_perda, andar_saida, now)
                db.execute(
                    """UPDATE torre_participantes SET estado = ?, saiu_em = ?, andar_saida = ?, pv = COALESCE(?, pv)
                       WHERE subida_id = ? AND personagem_id = ? AND estado = 'ativo'""",
                    (saida, now, andar_saida, pv_saida, subida_id, pid))
            detalhe: dict = {"motivo": motivo}
            if pv_saida is not None:
                detalhe["pvSaida"] = int(pv_saida)
            self._torre_fechar_db(db, subida_id, row, motivo, ativos, detalhe, recorde, now)
        return self.torre_subida(subida_id)

    @staticmethod
    def _torre_ativos(db, subida_id: str) -> list[str]:
        return [r["personagem_id"] for r in db.execute(
            "SELECT personagem_id FROM torre_participantes WHERE subida_id = ? AND estado = 'ativo' ORDER BY assento",
            (subida_id,)).fetchall()]

    def _torre_fechar_db(self, db, subida_id: str, row, motivo: str, ativos: list[str], detalhe: dict,
                         recorde: bool, now: int) -> None:
        """Dentro da transação da última saída: a subida encerra, o recorde (se pedido) e a trilha do encerramento."""
        db.execute(
            """UPDATE torre_subidas SET estado = 'encerrada', motivo = ?, encerrada_em = ?, ultima_acao_em = ?,
                   revisao = revisao + 1 WHERE id = ?""", (motivo, now, now, subida_id))
        if recorde:
            detalhe["recorde"] = self._torre_recorde_da_saida(db, subida_id, row, ativos, now)
        self._torre_acao(db, subida_id, row["andar_atual"], "encerramento", None, detalhe, None, now)

    def _torre_perder_na_queda(self, db, subida_id: str, personagem_id: str, perda, andar: int, now: int) -> dict:
        """PR 06, dentro da transação da queda: a regra (``perda``) escolhe, entre os marcos abertos lidos AQUI, quais
        se perdem; o resto liquida. Nenhum marco escapa entre ler e gravar."""
        abertos = [int(r["marco"]) for r in db.execute(
            """SELECT marco FROM torre_marcos WHERE subida_id = ? AND personagem_id = ?
               AND estado IN ('alcancado', 'pendente') ORDER BY marco""", (subida_id, personagem_id)).fetchall()]
        return self._torre_liquidar_db(db, subida_id, personagem_id, list(perda(abertos)), andar, now)

    def _torre_recorde_da_saida(self, db, subida_id: str, row, ativos: list[str], now: int) -> dict | None:
        """PR 06: o recorde solo da subida que encerra (o andar mais alto vencido e os turnos). Sem andar vencido,
        nada a registrar.

        PR 08: no grupo, o recorde é da MESA (``dono_id`` = a mesa, o caminho do PR 02) e o elenco é quem COMEÇOU a
        subida, na ordem dos assentos (desenho: "a mesa identificada pelos heróis dela, elenco que começou a
        subida"), inclusive quem caiu ou recuou no caminho. Ele não vira recorde individual de ninguém."""
        andar, turnos = int(row["andar_maximo"]), int(row["turnos"])
        if row["modalidade"] == "grupo":
            if andar <= 0:
                return None
            elenco = [r["personagem_id"] for r in db.execute(
                "SELECT personagem_id FROM torre_participantes WHERE subida_id = ? ORDER BY assento",
                (subida_id,)).fetchall()]
            novo = self._torre_recorde_db(db, temporada=row["temporada"], modalidade="grupo", dono_id=row["mesa_id"],
                                          andar=andar, turnos=turnos, subida_id=subida_id, elenco=elenco, now=now)
            return {"andar": andar, "turnos": turnos, "novo": novo, "mesa": row["mesa_id"]}
        if andar <= 0 or not ativos:
            return None
        novo = self._torre_recorde_db(db, temporada=row["temporada"], modalidade="solo", dono_id=ativos[0],
                                      andar=andar, turnos=turnos, subida_id=subida_id, elenco=ativos, now=now)
        return {"andar": andar, "turnos": turnos, "novo": novo}

    # ------------------------------------------------------------------ participantes
    def torre_atualizar_participante(self, subida_id: str, personagem_id: str, *, now: int, pv: int | None = None,
                                     pe: int | None = None, consumiveis=None) -> dict:
        """Grava PV/PE e consumíveis atuais de quem está de pé. Os consumíveis da entrada não mudam nunca."""
        campos = {"pv": pv, "pe": pe, "consumiveis_json": None if consumiveis is None else _json(consumiveis)}
        campos = {k: v for k, v in campos.items() if v is not None}
        if not campos:
            raise TorreErro("Nada para gravar no participante")
        sets = ", ".join(f"{k} = ?" for k in campos)
        try:
            with self.transaction() as db:
                mudou = db.execute(
                    f"""UPDATE torre_participantes SET {sets} WHERE subida_id = ? AND personagem_id = ?
                        AND estado = 'ativo' AND subida_id IN (SELECT id FROM torre_subidas WHERE estado = 'ativa')""",
                    (*campos.values(), subida_id, personagem_id)).rowcount
                if mudou == 1:
                    db.execute("UPDATE torre_subidas SET ultima_acao_em = ?, revisao = revisao + 1 WHERE id = ?",
                               (now, subida_id))
        except sqlite3.IntegrityError as erro:
            raise TorreErro("Recurso fora dos limites (PV/PE entre 0 e o máximo)") from erro
        if mudou != 1:
            raise TorreErro("Participante não está de pé numa subida ativa")
        return self.torre_subida(subida_id)

    def torre_sair_participante(self, subida_id: str, personagem_id: str, *, estado: str, now: int,
                                pv: int | None = None, perda=None, encerrar_se_vazia: bool = False) -> dict:
        """Um herói sai sozinho (caiu ou recuou) e a subida segue. Encerrar a subida é decisão do motor.

        PR 08 (a saída individual do grupo), tudo na MESMA transação: quem caiu sai no andar DA QUEDA (o da luta em
        que caiu, ``_andar_de_saida``), não no ``andar_atual``, que depois da vitória da mesa já é o seguinte (senão
        o alcance daria a ele o marco do andar em que caiu). ``perda`` (só na queda) é a regra da metade, como no
        ``torre_encerrar_subida``. ``encerrar_se_vazia``: se ninguém mais fica de pé, a subida encerra aqui mesmo
        (motivo da saída) com o recorde dela; a decisão "foi o último?" é lida dentro da transação, então duas saídas
        ao mesmo tempo não deixam uma subida ativa sem ninguém."""
        if estado not in SAIDAS_INDIVIDUAIS:
            raise TorreErro(f"Saída individual desconhecida: {estado}")
        if perda is not None and estado != "caido":
            raise TorreErro("Só a queda perde marcos: recuo guarda 100%")
        with self.transaction() as db:
            row = db.execute(f"SELECT {_CAMPOS_DA_SAIDA} FROM torre_subidas WHERE id = ? AND estado = 'ativa'",
                             (subida_id,)).fetchone()
            andar = None if row is None else _andar_de_saida(row, personagem_id, estado)
            if row is not None and db.execute(
                    "SELECT 1 FROM torre_participantes WHERE subida_id = ? AND personagem_id = ? AND estado = 'ativo'",
                    (subida_id, personagem_id)).fetchone():
                self._torre_devolver_mochila(db, subida_id, personagem_id, andar, now)
                self._torre_marcos_na_saida(db, subida_id, personagem_id, estado, andar, now)
                if perda is not None:
                    self._torre_perder_na_queda(db, subida_id, personagem_id, perda, andar, now)
            mudou = 0 if row is None else db.execute(
                """UPDATE torre_participantes SET estado = ?, saiu_em = ?, andar_saida = ?, pv = COALESCE(?, pv)
                   WHERE subida_id = ? AND personagem_id = ? AND estado = 'ativo'""",
                (estado, now, andar, pv, subida_id, personagem_id)).rowcount
            if mudou != 1:
                raise TorreErro("Participante não está de pé numa subida ativa")
            db.execute("UPDATE torre_subidas SET ultima_acao_em = ?, revisao = revisao + 1 WHERE id = ?",
                       (now, subida_id))
            detalhe: dict = {"estado": estado, "andarSaida": andar}
            if pv is not None:
                detalhe["pvSaida"] = int(pv)
            self._torre_acao(db, subida_id, row["andar_atual"], "saida", personagem_id, detalhe, None, now)
            if encerrar_se_vazia and not self._torre_ativos(db, subida_id):
                motivo = MOTIVO_DA_ULTIMA_SAIDA[estado]
                self._torre_fechar_db(db, subida_id, row, motivo, [], {"motivo": motivo, "ultimo": personagem_id},
                                      True, now)
        return self.torre_subida(subida_id)

    def _torre_devolver_mochila(self, db, subida_id: str, personagem_id: str, andar: int, now: int) -> None:
        """Reconciliação da mochila real (PR 04, R03), dentro da transação de quem tira o herói de ``ativo``: o que
        ele gastou na Torre (entrada − restantes) sai da mochila; o que sobrou nunca saiu dela. Como só roda para
        participante ainda ativo e a saída acontece na mesma transação, roda uma vez só (e a trilha tem chave)."""
        p = db.execute("""SELECT user_id, consumiveis_entrada_json, consumiveis_json FROM torre_participantes
                          WHERE subida_id = ? AND personagem_id = ? AND estado = 'ativo'""",
                       (subida_id, personagem_id)).fetchone()
        if p is None:
            return
        gastos = consumiveis_gastos(_ler(p["consumiveis_entrada_json"]), _ler(p["consumiveis_json"]))
        chave = f"mochila:{personagem_id}"
        if not gastos or db.execute("SELECT 1 FROM torre_acoes WHERE subida_id = ? AND chave = ?",
                                    (subida_id, chave)).fetchone():
            return  # nada gasto: a mochila real já está certa (e a trilha fica enxuta)
        row = db.execute("SELECT satchel_json FROM characters WHERE id = ? AND user_id = ?",
                         (personagem_id, p["user_id"])).fetchone()
        removidos: list[str] = []
        faltaram: list[str] = list(gastos)
        if row is not None:
            satchel = _ler(row["satchel_json"]) or {}
            satchel = dict(satchel) if isinstance(satchel, dict) else {}
            removidos, faltaram = tirar_da_mochila(satchel, gastos)
            db.execute("UPDATE characters SET satchel_json = ? WHERE id = ? AND user_id = ?",
                       (json.dumps(satchel, ensure_ascii=False), personagem_id, p["user_id"]))
        self._torre_acao(db, subida_id, andar, "mochila", personagem_id,
                         {"gastos": gastos, "removidos": removidos, "faltaram": faltaram}, chave, now)

    # ------------------------------------------------------------------ ações
    @staticmethod
    def _torre_acao(db, subida_id: str, andar: int, tipo: str, personagem_id: str | None, detalhe,
                    chave: str | None, now: int) -> int:
        seq = db.execute("SELECT COALESCE(MAX(seq), 0) + 1 AS seq FROM torre_acoes WHERE subida_id = ?",
                         (subida_id,)).fetchone()["seq"]
        db.execute(
            """INSERT INTO torre_acoes (subida_id, seq, andar, personagem_id, tipo, detalhe_json, chave, em)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (subida_id, seq, andar, personagem_id, tipo, _json(detalhe or {}), chave, now))
        return int(seq)

    def torre_registrar_acao(self, subida_id: str, *, tipo: str, now: int, personagem_id: str | None = None,
                             detalhe=None, chave: str | None = None) -> int:
        """Acrescenta uma ação à trilha da subida ativa, no andar atual. Com ``chave``, repetir não duplica:
        devolve o número da ação já gravada."""
        if not tipo:
            raise TorreErro("Ação sem tipo")
        with self.transaction() as db:
            if chave is not None:
                antiga = db.execute("SELECT seq FROM torre_acoes WHERE subida_id = ? AND chave = ?",
                                    (subida_id, chave)).fetchone()
                if antiga:
                    return int(antiga["seq"])
            row = db.execute("SELECT andar_atual FROM torre_subidas WHERE id = ? AND estado = 'ativa'",
                             (subida_id,)).fetchone()
            if row is None:
                raise TorreErro("Subida inexistente ou encerrada")
            db.execute("UPDATE torre_subidas SET ultima_acao_em = ? WHERE id = ?", (now, subida_id))
            return self._torre_acao(db, subida_id, row["andar_atual"], tipo, personagem_id, detalhe, chave, now)

    def torre_acoes(self, subida_id: str, desde_seq: int = 0) -> list[dict]:
        with self._lock:
            rows = self._db.execute("SELECT * FROM torre_acoes WHERE subida_id = ? AND seq > ? ORDER BY seq",
                                    (subida_id, int(desde_seq))).fetchall()
        return [_dict(row, ("detalhe_json",)) for row in rows]

    # ------------------------------------------------------------------ marcos
    def torre_registrar_marco(self, *, temporada: str, personagem_id: str, marco: int, subida_id: str, runas: int,
                              now: int) -> tuple[bool, dict]:
        """Registra o marco alcançado. Se já há registro da temporada para o herói e o marco (em qualquer
        modalidade, em qualquer estado), nada muda: devolve (False, registro existente)."""
        with self.transaction() as db:
            subida = db.execute(
                """SELECT s.modalidade FROM torre_subidas s JOIN torre_participantes p ON p.subida_id = s.id
                   WHERE s.id = ? AND p.personagem_id = ?""", (subida_id, personagem_id)).fetchone()
            if subida is None:
                raise TorreErro("O herói não participa dessa subida")
            novo = db.execute(
                """INSERT OR IGNORE INTO torre_marcos (temporada, personagem_id, marco, subida_id, modalidade, runas,
                       alcancado_em, atualizado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (temporada, personagem_id, int(marco), subida_id, subida["modalidade"], int(runas), now, now),
            ).rowcount == 1
        return novo, self.torre_marco(temporada, personagem_id, marco)

    def torre_mudar_marco(self, *, temporada: str, personagem_id: str, marco: int, estado: str, now: int) -> bool:
        """Leva o marco ao estado novo se a transição vale (alcançado → pendente → liquidado; alcançado ou
        pendente → perdido). Devolve False se o registro não existe ou já passou desse ponto."""
        if estado not in TRANSICOES_MARCO:
            raise TorreErro(f"Estado de marco inválido como destino: {estado}")
        origens = TRANSICOES_MARCO[estado]
        with self.transaction() as db:
            return db.execute(
                f"""UPDATE torre_marcos SET estado = ?, atualizado_em = ?
                    WHERE temporada = ? AND personagem_id = ? AND marco = ? AND estado IN ({_em(origens)})""",
                (estado, now, temporada, personagem_id, int(marco))).rowcount == 1

    # PR 05: o pagamento. Regras de negócio em ``app/torre_marcos.py``; aqui só o que tem de ser uma transação.
    def _torre_marcos_na_saida(self, db, subida_id: str, personagem_id: str, saida: str, andar: int, now: int) -> dict:
        """Na transação que tira o herói da subida: recuo/conclusão liquidam os marcos dele desta subida; a queda
        e o abandono os estacionam em ``pendente`` como primeiro passo — e a mesma transação resolve os dois:
        a queda pela perda, e o abandono pela perda (meio da luta) ou liquidando 100% (entre andares)."""
        if saida in SAIDAS_QUE_LIQUIDAM:
            return self._torre_liquidar_db(db, subida_id, personagem_id, (), andar, now)
        db.execute("""UPDATE torre_marcos SET estado = 'pendente', atualizado_em = ?
                      WHERE subida_id = ? AND personagem_id = ? AND estado = 'alcancado'""",
                   (now, subida_id, personagem_id))
        return {"liquidados": [], "perdidos": [], "runas": 0}

    def _torre_liquidar_db(self, db, subida_id: str, personagem_id: str, perder, andar: int, now: int) -> dict:
        """Dentro de uma transação: os marcos ainda abertos (alcançado/pendente) do herói NESTA subida viram
        ``perdido`` (os de ``perder``) ou ``liquidado``. Cada liquidado paga as Runas do registro pela carteira
        (``_wallet_apply``, chave única por temporada + herói + marco), sem multiplicador de mesa. O ``UPDATE``
        condicional e a chave da carteira fecham as duas portas do pagamento duplo; a transação fecha a queda do
        processo no meio (ou tudo grava, ou nada)."""
        todos = db.execute(
            """SELECT temporada, marco, runas, estado FROM torre_marcos WHERE subida_id = ? AND personagem_id = ?
               ORDER BY marco""", (subida_id, personagem_id)).fetchall()
        abertos = [r for r in todos if r["estado"] in ("alcancado", "pendente")]
        perder = {int(m) for m in perder}
        # Perder o que já está perdido é o mesmo pedido repetido (nada a fazer); perder o que já foi pago ou o que
        # não é desta subida, não.
        invalidos = perder - {int(r["marco"]) for r in todos if r["estado"] != "liquidado"}
        if invalidos:
            raise TorreErro("Só se perde marco ainda não liquidado desta subida: " + ", ".join(map(str, sorted(invalidos))))
        liquidados, perdidos, total = [], [], 0
        for r in abertos:
            destino = "perdido" if int(r["marco"]) in perder else "liquidado"
            if db.execute(f"""UPDATE torre_marcos SET estado = ?, atualizado_em = ? WHERE temporada = ?
                              AND personagem_id = ? AND marco = ? AND estado IN ({_em(TRANSICOES_MARCO[destino])})""",
                          (destino, now, r["temporada"], personagem_id, r["marco"])).rowcount != 1:
                continue  # outro pedido chegou antes: nada a fazer com este
            if destino == "perdido":
                perdidos.append(int(r["marco"]))
                continue
            transacao = None
            if int(r["runas"]) > 0:
                movimento = self._wallet_apply(
                    db, "personagem", personagem_id, "runas", int(r["runas"]),
                    reason=f"Torre Infinita: marco do {int(r['marco'])}º andar", source_type=FONTE_RUNAS_MARCO,
                    source_id=f"{r['temporada']}:{int(r['marco'])}",
                    key=chave_runas_marco(r["temporada"], personagem_id, r["marco"]), now=now)
                if movimento["aplicada"]:
                    total += int(r["runas"])
                    transacao = movimento["transacao"]["id"]
            liquidados.append({"marco": int(r["marco"]), "runas": int(r["runas"]), "transacao": transacao})
        if liquidados or perdidos:
            self._torre_acao(db, subida_id, andar, "marcos", personagem_id,
                             {"liquidados": liquidados, "perdidos": perdidos, "runas": total}, None, now)
        return {"liquidados": liquidados, "perdidos": perdidos, "runas": total}

    def _torre_saida_do_heroi(self, db, subida_id: str, personagem_id: str):
        row = db.execute("SELECT estado, andar_saida FROM torre_participantes WHERE subida_id = ? AND personagem_id = ?",
                         (subida_id, personagem_id)).fetchone()
        if row is None:
            raise TorreErro("O herói não participa dessa subida")
        if row["estado"] == "ativo":
            raise TorreErro("Marco só se liquida quando o herói sai da subida: até lá ele está em risco")
        return row

    def torre_assentar_marcos(self, subida_id: str, personagem_id: str, *, now: int) -> dict:
        """Para herói que já saiu: dá aos marcos ainda ``alcancado`` dele nesta subida o tratamento da saída
        (liquidar ou estacionar). É a retomada de um alcance gravado depois da saída; repetir não muda nada."""
        with self.transaction() as db:
            row = self._torre_saida_do_heroi(db, subida_id, personagem_id)
            if row["estado"] in SAIDAS_QUE_LIQUIDAM:
                return self._torre_liquidar_db(db, subida_id, personagem_id, (), row["andar_saida"], now)
            return self._torre_marcos_na_saida(db, subida_id, personagem_id, row["estado"], row["andar_saida"], now)

    def torre_liquidar_marcos(self, subida_id: str, personagem_id: str, *, now: int, perder=None) -> dict:
        """Liquida os marcos abertos do herói nesta subida, perdendo os de ``perder``, numa transação só.

        Só depois da saída. Na queda e no abandono, ``perder`` é obrigatório (mesmo vazio): quem decide quanto se
        perde é o PR 06 (e a decisão 2 do Erick, o arredondamento). No recuo e na conclusão nada se perde."""
        with self.transaction() as db:
            row = self._torre_saida_do_heroi(db, subida_id, personagem_id)
            if row["estado"] in SAIDAS_QUE_ESTACIONAM and perder is None:
                raise TorreErro("Saída por queda ou abandono: diga quais marcos se perdem antes de liquidar")
            if row["estado"] in SAIDAS_QUE_LIQUIDAM and perder:
                raise TorreErro("Quem recua ou conclui guarda 100% dos marcos")
            return self._torre_liquidar_db(db, subida_id, personagem_id, perder or (), row["andar_saida"], now)

    def torre_marco(self, temporada: str, personagem_id: str, marco: int) -> dict | None:
        with self._lock:
            row = self._db.execute("SELECT * FROM torre_marcos WHERE temporada = ? AND personagem_id = ? AND marco = ?",
                                   (temporada, personagem_id, int(marco))).fetchone()
        return _dict(row) if row else None

    def torre_marcos(self, personagem_id: str, temporada: str | None = None) -> list[dict]:
        filtro, params = ("", (personagem_id,)) if temporada is None else (" AND temporada = ?", (personagem_id, temporada))
        with self._lock:
            rows = self._db.execute(
                f"SELECT * FROM torre_marcos WHERE personagem_id = ?{filtro} ORDER BY temporada, marco", params).fetchall()
        return [_dict(row) for row in rows]

    # ------------------------------------------------------------------ recordes
    def torre_gravar_recorde(self, *, temporada: str, modalidade: str, dono_id: str, andar: int, turnos: int,
                             subida_id: str, elenco: list, now: int) -> bool:
        """Grava o resultado se ele é melhor que o guardado (andar maior; no mesmo andar, menos turnos; empate
        total fica o mais antigo). Solo é do herói, grupo é da mesa: a modalidade tem que ser a da subida."""
        with self.transaction() as db:
            row = db.execute("SELECT modalidade FROM torre_subidas WHERE id = ?", (subida_id,)).fetchone()
            if row is None or row["modalidade"] != modalidade:
                raise TorreErro("O recorde tem que vir de uma subida da mesma modalidade")
            return self._torre_recorde_db(db, temporada=temporada, modalidade=modalidade, dono_id=dono_id,
                                          andar=andar, turnos=turnos, subida_id=subida_id, elenco=elenco, now=now)

    @staticmethod
    def _torre_recorde_db(db, *, temporada: str, modalidade: str, dono_id: str, andar: int, turnos: int,
                          subida_id: str, elenco: list, now: int) -> bool:
        """Dentro de uma transação: grava se é melhor que o guardado (repetir o mesmo resultado não muda nada)."""
        return db.execute(
                """INSERT INTO torre_recordes (temporada, modalidade, dono_id, andar, turnos, subida_id, elenco_json,
                       alcancado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT (temporada, modalidade, dono_id) DO UPDATE SET
                       andar = excluded.andar, turnos = excluded.turnos, subida_id = excluded.subida_id,
                       elenco_json = excluded.elenco_json, alcancado_em = excluded.alcancado_em
                   WHERE excluded.andar > torre_recordes.andar
                      OR (excluded.andar = torre_recordes.andar AND excluded.turnos < torre_recordes.turnos)""",
                (temporada, modalidade, dono_id, int(andar), int(turnos), subida_id, _json(elenco), now),
            ).rowcount == 1

    def torre_recorde(self, temporada: str, modalidade: str, dono_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute(
                "SELECT * FROM torre_recordes WHERE temporada = ? AND modalidade = ? AND dono_id = ?",
                (temporada, modalidade, dono_id)).fetchone()
        return _dict(row, ("elenco_json",)) if row else None

    def torre_recordes(self, temporada: str, modalidade: str) -> list[dict]:
        """Leitura crua da temporada (sem ordem de ranking; isso é do PR 10)."""
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM torre_recordes WHERE temporada = ? AND modalidade = ? ORDER BY dono_id",
                (temporada, modalidade)).fetchall()
        return [_dict(row, ("elenco_json",)) for row in rows]
