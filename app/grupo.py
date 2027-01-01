"""Mesa em grupo: 2 a 8 heróis na mesma história, jogando juntos na call.

Ritmo (decisão do jogo): a cada rodada, todos escrevem a ação e marcam "pronto". Quando o último
fica pronto (ou o anfitrião manda narrar com quem já está pronto), o motor resolve a ação de cada
herói, na ordem dos assentos, com as rolagens de cada um, e o mestre narra a rodada inteira.

- As campanhas são exclusivas do modo (app/grupo_historias.py) e podem ter vários ATOS (noites):
  ao concluir um ato, a mesma mesa passa ao próximo com os mesmos heróis.
- Toda missão também abre como mesa (Fase 4.2+4.4, app/mesa_missoes.py): é a mesma história do solo, num ato só,
  com os inimigos e o prêmio escalados pelo número de heróis (app/mesa_escala.py) e a escolha da missão decidida
  por votação (app/grupo_votos.py).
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

Plano de melhoria de 15/12, item 4: o módulo foi dividido. As constantes, o esquema e as funções puras estão em
app/grupo_comum.py, as rotas em app/grupo_rotas.py, e o GrupoService junta cinco partes (mixins): convites
(app/grupo_convites.py), rodada (app/grupo_rodada.py), narração (app/grupo_narracao.py), votação
(app/grupo_votos.py) e tela (app/grupo_mesa.py). Este arquivo reexporta tudo, então `from app.grupo import ...` continua valendo.
"""

from __future__ import annotations

from app.grupo_historias import CampanhaGrupo, historia_por_id
from app.grupo_comum import (  # noqa: F401  (importações antigas continuam valendo)
    CAMPANHA_INATIVA_SEGUNDOS,
    CHAT_GUARDAR,
    CHAT_MAX,
    CHAT_POR_MINUTO,
    CONVITE_NEUTRO,
    CONVITE_SEGUNDOS,
    ECOS_RESERVA,
    GRUPO_NOTA,
    GrupoErro,
    LINK_SEGUNDOS,
    MAX_INVOCADOS,
    MAX_JOGADORES,
    MAX_MESAS_ABERTAS,
    MIN_JOGADORES,
    PAUSA_CONVITE_SEGUNDOS,
    RECONVITE_SEGUNDOS,
    SALA_INATIVA_SEGUNDOS,
    SALA_TOQUE_SEGUNDOS,
    SCHEMA,
    VITAIS,
    _INVOCADO_SINO,
    _cena_de_reserva,
    _copia,
    _devolver,
    _eco,
    _narracao_de_reserva,
    _paragrafos,
    _prompt_arbitro,
    _prompt_narrador,
    _sem_repeticao,
    _teto_narracao,
    _visao,
    migrar_assentos,
)
from app.grupo_convites import ConvitesDaMesa
from app.grupo_links import LinksDaMesa
from app.grupo_mesa import TelaDaMesa
from app.grupo_narracao import NarracaoDaMesa
from app.grupo_rodada import RodadaDaMesa
from app.grupo_salas import SalasDaMesa
from app.grupo_rotas import _rotas_aviso_convite, instalar_rota_ranqueado, instalar_rotas  # noqa: F401
from app.grupo_votos import VotacaoDaMesa
from app.mesa_missoes import e_missao, recusa
from app.plans import day_key


class GrupoService(ConvitesDaMesa, RodadaDaMesa, NarracaoDaMesa, VotacaoDaMesa, LinksDaMesa, SalasDaMesa, TelaDaMesa):
    def __init__(self, store, narrator, settings, now):
        self.store, self.narrator, self.settings, self.now = store, narrator, settings, now
        self.db = store._db
        self._ocupado: set[str] = set()
        self.amigos = None  # AmigosService (app/amigos.py) liga isto: bloqueio no convite e "Adicionar amigo"
        self.liga = None  # LigaService (app/liga.py) liga isto: modo ranqueado, Fragmentos no fim de cada noite
        self.vozes = None  # Vozes (app/voz_servidor.py) liga isto: pré-síntese da narração para o bot do Discord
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
            if "nome_heroi" not in {r[1] for r in self.db.execute("PRAGMA table_info(grupo_chat)").fetchall()}:
                self.db.execute("ALTER TABLE grupo_chat ADD COLUMN nome_heroi TEXT")
            migrar_assentos(self.db)  # mesa de até 8 (Fase 4.2+4.4)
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
            raise GrupoErro(404, "historia", "Aventura desconhecida.")
        return campanha

    @staticmethod
    def _que(grupo) -> str:
        """Como os avisos chamam esta mesa: "campanha" (feita para grupo) ou "missão"."""
        return "missão" if e_missao(historia_por_id(grupo["script_id"])) else "campanha"

    @staticmethod
    def _lugares(campanha: CampanhaGrupo | None) -> int:
        """Quantos heróis cabem na mesa desta aventura (até 8; a missão pode declarar menos)."""
        return min(MAX_JOGADORES, campanha.maximo) if campanha is not None else MAX_JOGADORES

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

    def _nome_na_mesa(self, grupo_id: str, user_id: str | None, *, inicio: bool = True, generico: str = "um herói") -> str:
        """Como a mesa chama esta conta: o nome do herói sentado, ou o genérico ("Um herói"; "Um convidado" para quem só foi chamado).

        Auditoria de UX de 23/12 (A10): o login da conta ("r2hmy0f8y027218") nunca aparece no lugar do herói,
        nem nas mensagens de sistema da sala ("… pausou a campanha", "… deixou a mesa", "Faltam: …")."""
        generico = generico[:1].upper() + generico[1:] if inicio else generico
        if not user_id:
            return generico
        rows = self._rows("SELECT character_id FROM grupo_membros WHERE grupo_id = ? AND user_id = ?", (grupo_id, user_id))
        character_id = rows[0]["character_id"] if rows else None
        ficha = self.store.get_character(user_id, character_id) if character_id else None
        return (ficha.name if ficha and ficha.name else "") or generico

    def _dono_adm(self, user_id: str) -> bool:
        """A conta dona do herói (o membro da mesa) é ADM: joga livre, para o playtest (decisão do Erick, 20/12)."""
        from app.admin import eh_admin

        dono = self._usuario(user_id)
        return dono is not None and eh_admin(self.settings, dono.username)

    def _personagem(self, user_id: str, character_id: str, historia_id: str | None = None, *, abrindo: bool = False):
        ficha = self.store.get_character(user_id, str(character_id or ""))
        if ficha is None:
            raise GrupoErro(404, "personagem", "Escolha um dos seus personagens.")
        if self.store.character_dormant(user_id, ficha.id, self.now()):
            from app.plans import dormant_message

            raise GrupoErro(403, "personagem_adormecido", dormant_message())
        from app.eventos import missao_de_evento_no_ar

        campanha = historia_por_id(historia_id) if historia_id else None
        no_ar = campanha is not None and missao_de_evento_no_ar(self.settings, self.now(), campanha.id)
        adm = campanha is not None and self._dono_adm(user_id)
        if campanha is not None and e_missao(campanha):
            # Missão em mesa: o porteiro do solo, por assento (rank, atos anteriores da saga, rotina do dia).
            barrada = recusa(ficha, campanha.id, abrindo=abrindo, dia=day_key(self.now(), self.settings.day_offset_hours),
                             adm=adm, evento_no_ar=no_ar)
            if barrada is not None:
                raise GrupoErro(409, *barrada)
        elif campanha is not None:
            # Guilda: régua única por membro (sem rank, o portão); a conta ADM dona do herói joga livre.
            # Mesa de evento NO AR: abre para todos os ranks enquanto o evento está no ar (decisão do
            # Erick, 22/12/2026) — vale para o anfitrião e para o convidado, que passam os dois por aqui.
            from app.guilda import acesso

            ac = acesso(ficha.sheet or {}, campanha.rank_minimo, attributes=ficha.attributes, alvo="campanha",
                        roteiro_id=campanha.id, adm=adm,
                        evento_no_ar=no_ar)
            if not ac["liberada"]:
                raise GrupoErro(409, "rank_insuficiente", ac["motivo"])
        return ficha

    def _mensagem(self, grupo_id: str, rodada: int, role: str, user_id: str | None, texto: str, now: int) -> None:
        self.db.execute("INSERT INTO grupo_mensagens (grupo_id, round, role, user_id, content, created_at) VALUES (?,?,?,?,?,?)",
                        (grupo_id, rodada, role, user_id, texto, now))

    def _expirar(self, grupo_id: str) -> None:
        limite = self.now() - CONVITE_SEGUNDOS
        with self.store._lock, self.db:
            # O próprio convite de quem abriu a sala não vence: a sala fecha antes, por inatividade (cartão 147).
            self.db.execute("UPDATE grupo_membros SET state = 'recusado' WHERE grupo_id = ? AND state = 'convidado' AND invited_at < ? "
                            "AND user_id != (SELECT host_user_id FROM grupos WHERE id = ?)", (grupo_id, limite, grupo_id))

