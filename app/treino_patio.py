"""Pátio de Treinamento (Missão 16 do Astra, lote P0): o Treino jogável, turno a turno, no motor da ranqueada.

Antes o Treino (``/api/professor``) simulava a luta inteira na entrada e devolvia o resultado pronto (item 11 do
Samuel). Aqui a luta é a da ranqueada (``app/pvp.py``), peça por peça: a foto da ficha (``fighter_snapshot``), um
mundo por assento (``seat_world``, com o outro lutador como inimigo ``_proxy``), a ação pelo motor das missões
(``resolve_action``), a vida espelhada nos dois mundos (``_sincronizar_vidas``) e a vez passada como no duelo
(``_proxima_vez``). O assento 0 é o herói; o assento 1 é o instrutor do pátio, que o servidor joga.

Diferenças da ranqueada, todas a favor de "nada permanente muda":

- **Sem IA.** A ranqueada pede a intenção ao árbitro e a cena ao narrador (LLM, com cota). O Treino joga por cartas
  (atacar, técnica do deck, esconder-se, Inspiração): o servidor monta a intenção de cada carta e o registro da luta
  são as linhas do motor. Nenhuma chamada de LLM e nenhum ``consume_turn``.
- **Ficha em cópia.** A luta usa a foto da ficha guardada na sessão. Nada é gravado em ``characters``, carteira,
  liga, XP, bestiário ou missão. Sem consumíveis na mochila do treino (nenhum item, nem cópia, é gasto).
- **Dado nunca manipulado.** As rolagens são as do motor, com semente da sessão; nenhum bônus nem ajuste.
- **Pausa, reinício e saída** a qualquer momento, sem custo. A sessão fica guardada (``treino_sessoes``) e pode ser
  retomada por 24 h desde o último lance; depois expira.
- **Recompensa:** só a linha no Caderno de Treino (``treino_caderno``), privado do próprio jogador.

Cartão 440 (QA, 01/01): a **Arena** também luta aqui. Antes ``/api/arena`` chamava ``engine/duel.fight()``, que
simulava a luta inteira na entrada (o defeito que o Treino tinha antes do Pátio): a partida andava e terminava sem
nenhuma jogada de quem estava jogando. Agora a Arena abre uma sessão deste mesmo mecanismo, com as opções dela
(nível 5, 11 ou 17, oponente e dificuldade): a vez do herói só anda com a carta do jogador, e o servidor joga só a vez
do oponente. ``fight()`` fica para os simuladores de balanceamento (``scripts/``), sem ficha de jogador.
"""

from __future__ import annotations

import copy
import json
import uuid

from app.engine.rng import roll_die, roller

# NOME PROVISÓRIO — aguardando aprovação do Erick (Missão 16 do Astra propôs "Garran" para o instrutor).
# É o único nome de adversário do lote P0. Trocar aqui troca em todo o Treino (tela, registro e Caderno).
INSTRUTOR_NOME = "Garran"
INSTRUTOR_ID = "instrutor"

FORMATO = 1
RETOMADA_SEGUNDOS = 24 * 3600
CADERNO_LIMITE = 30
ABERTAS = ("ativa", "pausada")
LUGAR = "Pátio de Treinamento"
MAX_LANCES_DO_INSTRUTOR = 3  # rede de segurança: a vez do instrutor nunca vira laço

TREINO_SCHEMA = """
CREATE TABLE IF NOT EXISTS treino_sessoes (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id),
    character_id TEXT NOT NULL,
    adversario TEXT NOT NULL,
    estado TEXT NOT NULL CHECK (estado IN ('ativa', 'pausada', 'encerrada')),
    resultado TEXT CHECK (resultado IS NULL OR resultado IN ('vitoria', 'derrota', 'abandono', 'expirada')),
    turn_seat INTEGER NOT NULL DEFAULT 0,
    round INTEGER NOT NULL DEFAULT 1,
    revisao INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    state_json TEXT NOT NULL DEFAULT '{}'
);
CREATE UNIQUE INDEX IF NOT EXISTS treino_uma_aberta ON treino_sessoes(user_id) WHERE estado IN ('ativa', 'pausada');
CREATE TABLE IF NOT EXISTS treino_caderno (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id),
    sessao_id TEXT NOT NULL UNIQUE,
    character_id TEXT NOT NULL,
    heroi TEXT NOT NULL,
    adversario TEXT NOT NULL,
    resultado TEXT NOT NULL,
    rodadas INTEGER NOT NULL,
    reinicios INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_treino_caderno_user ON treino_caderno(user_id, created_at);
"""

# Cartão 440: as opções da Arena (as mesmas escolhas da tela, #treino-nivel, #treino-dif e #treino-tipo).
ARENA_NIVEIS = (5, 11, 17)
ARENA_DIFICULDADES = ("aprendiz", "padrao", "mestre")
ARENA_OPONENTES = {"espelho": "Espelho", "tanque": "Tanque", "dano": "Dano", "controle": "Controle",
                   "conjurador": "Conjurador", "transformador": "Transformador"}
ARENA_LUGAR = "Arena de duelos"

CARTAS = ("atacar", "atacar_inspiracao", "tecnica", "esconder", "inspiracao_usar", "inspiracao_manter")
FRASE_FIM = {
    "vitoria": "Vitória no treino.",
    "derrota": "Derrota no treino.",
    "abandono": "Treino encerrado por você.",
    "expirada": "Treino expirado (24 h sem lance).",
}


class TreinoErro(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


# ---------------------------------------------------------------------------- lutadores
def foto_do_heroi(character, nivel: int | None = None) -> dict:
    """A cópia da ficha que luta: a foto da ranqueada no nível real (ou no nível da Arena), sem consumíveis (nada é
    gasto no treino)."""
    from app.pvp import fighter_snapshot

    level = int(nivel or (character.sheet or {}).get("nivel") or 1)
    foto = copy.deepcopy(fighter_snapshot(character, level))
    foto["consumiveis"] = []
    return foto


def opcoes_da_arena(body: dict) -> dict:
    """As escolhas da Arena, conferidas como a rota antiga conferia (nível inválido é erro; o resto cai no padrão)."""
    try:
        nivel = int(body.get("nivel") or 0)
    except (TypeError, ValueError):
        nivel = 0
    if nivel not in ARENA_NIVEIS:
        raise TreinoErro(400, "arena", "A arena usa fichas no nível 5, 11 ou 17.")
    dificuldade = str(body.get("dificuldade") or "padrao")
    if dificuldade not in ARENA_DIFICULDADES:
        dificuldade = "padrao"
    oponente = str(body.get("oponente") or "espelho")
    if oponente not in ARENA_OPONENTES:
        raise TreinoErro(400, "oponente", "Oponente desconhecido.")
    return {"nivel": nivel, "dificuldade": dificuldade, "oponente": oponente}


def foto_do_oponente_da_arena(heroi: dict, opcoes: dict) -> dict:
    """O oponente que o servidor joga na Arena: o Espelho (réplica do herói no nível escolhido) ou um arquétipo da
    classe dele (os mesmos atributos de `engine.duel.ARCHETYPES`), com ficha própria e sem Inspiração."""
    from app.engine.duel import ARCHETYPES
    from app.engine.sheet import blank_sheet
    from app.pvp import fighter_snapshot
    from app.story import Character

    nome = ARENA_OPONENTES[opcoes["oponente"]]
    if opcoes["oponente"] == "espelho":
        foto = foto_do_instrutor(heroi)
        foto.update(nome=nome, conceito="Espelho da Arena")
    else:
        dados = ARCHETYPES[opcoes["oponente"]]
        attrs = {"forca": dados["forca"], "agilidade": dados["agilidade"], "vigor": dados["vigor"],
                 "percepcao": 12, "intelecto": 12, "essencia": 12}
        sheet = {**blank_sheet(dados["classe"], attrs, level=opcoes["nivel"]), "inspiracao": False}
        ficha = Character(f"arena:{opcoes['oponente']}", "", nome, "", "", "Oponente da Arena", attrs, sheet,
                          {"inventario": [], "equipados": {}})
        foto = copy.deepcopy(fighter_snapshot(ficha, opcoes["nivel"]))
        foto.update(userId=None, characterId=f"arena:{opcoes['oponente']}", consumiveis=[], retrato=None)
        foto["ca"] = int(foto["ca"]) + int(dados.get("ca_extra") or 0)
    if opcoes["dificuldade"] == "aprendiz":
        # Como fazia a simulação: no Aprendiz o oponente tem 2 de defesa a menos (mínimo 10) e o dano dele cai à
        # metade (`_metade_no_aprendiz`).
        foto["ca"] = max(10, int(foto["ca"]) - 2)
    return foto


def foto_do_instrutor(heroi: dict) -> dict:
    """O instrutor do P0: réplica da ficha do herói (mesmo nível, classe e equipamento), com o nome provisório.
    Sem Inspiração (o servidor não responde a oferta por ele) e sem consumíveis."""
    foto = copy.deepcopy(heroi)
    foto.update(userId=None, characterId=INSTRUTOR_ID, nome=INSTRUTOR_NOME, consumiveis=[], retrato=None,
                conceito="Instrutor do Pátio de Treinamento")
    foto["sheet"] = {**foto["sheet"], "inspiracao": False}
    return foto


def _estado_inicial(sessao_id: str, heroi: dict, instrutor: dict, reinicio: int,
                    arena: dict | None = None) -> tuple[dict, int]:
    """O começo da luta, sem nenhum golpe: só a iniciativa. `arena`: as opções da Arena (cartão 440), ou None no
    Pátio. O oponente fica guardado como estava (`oponenteInicial`) para o reinício voltar a ele."""
    from app.pvp import seat_world

    rng = roller(f"treino|{sessao_id}|{reinicio}|iniciativa")
    rolls = [roll_die(rng, 20) + int(heroi["iniciativa"]), roll_die(rng, 20) + int(instrutor["iniciativa"])]
    primeiro = 0 if rolls[0] >= rolls[1] else 1
    mundos = {"0": seat_world(heroi, instrutor), "1": seat_world(instrutor, heroi)}
    lugar = ARENA_LUGAR if arena else LUGAR
    for mundo in mundos.values():
        mundo.update(treino=True, lugar=lugar)
    abertura = (f"A arena se abre. {heroi['nome']} (nível {heroi['nivel']}, {heroi['vidaMax']} PV, defesa "
                f"{heroi['ca']}) encara {instrutor['nome']} (nível {instrutor['nivel']})." if arena else
                f"O pátio se abre. {heroi['nome']} (nível {heroi['nivel']}, {heroi['vidaMax']} PV, defesa {heroi['ca']}) "
                f"encara {instrutor['nome']}, instrutor do pátio.")
    linha = (f"{abertura} Iniciativa: {heroi['nome']} {rolls[0]} × {instrutor['nome']} {rolls[1]}. "
             f"{(heroi, instrutor)[primeiro]['nome']} começa.")
    aviso = (_resumo_da_arena(arena, heroi, instrutor) or {}).get("avisoNivel")
    if aviso:
        linha += f" {aviso}"
    estado = {"formato": FORMATO, "modo": "arena" if arena else "treino", "arena": arena, "lugar": lugar,
              "heroi": heroi, "instrutor": instrutor, "oponenteInicial": copy.deepcopy(instrutor), "mundos": mundos,
              "iniciativa": rolls, "primeiro": primeiro, "reinicios": reinicio, "lances": 0, "ultimaRolagem": None,
              "mensagens": [{"papel": "sistema", "assento": None, "texto": linha}]}
    return estado, primeiro


# ---------------------------------------------------------------------------- cartas
def _intencao(intencao: str, **teste) -> dict:
    from app.engine.resolve import parse_intent

    corpo = {"intencao": intencao, "teste": {"dificuldade": "medio", "vantagem": "nenhuma", **teste},
             "riscos": {"falha": "nenhum", "condicao_na_falha": None}}
    return parse_intent(json.dumps(corpo, ensure_ascii=False))


def _jogada_da_habilidade(habilidade_id: str, heroi: dict, alvo: str) -> tuple[str, dict]:
    """Nota 91 (cartão 364): a habilidade do deck único (a da criação inclusive) escreve a frase que o motor lê."""
    from app.pvp import _tecnicas_do_duelo

    hab = next((t for t in _tecnicas_do_duelo(heroi["sheet"]) if t.get("habilidade") and t["id"] == habilidade_id), None)
    if hab is None:
        raise TreinoErro(400, "habilidade", "Essa habilidade não está no seu deck.")
    if hab.get("indisponivel"):
        raise TreinoErro(400, "habilidade", f"{hab['nome']}: {hab.get('nota') or 'indisponível aqui'}.")
    texto = str(hab["texto"])
    if "{alvo}" in texto:
        return texto.replace("{alvo}", alvo), _intencao("atacar", tipo="ataque", alvo="oponente")
    return texto, _intencao("nenhum", tipo="nenhum")


def jogada_da_carta(carta: str, tecnica_id: str, heroi: dict, alvo: str) -> tuple[str, dict]:
    """(texto, intenção) de uma carta. A intenção é a que o árbitro daria para o atalho do duelo; aqui é fixa."""
    if carta == "atacar":
        return f"Ataco {alvo}.", _intencao("atacar", tipo="ataque", alvo="oponente")
    if carta == "atacar_inspiracao":
        intent = _intencao("atacar", tipo="ataque", alvo="oponente")
        return f"Ataco {alvo} usando minha inspiração.", {**intent, "usar_inspiracao": True}
    if carta == "esconder":
        return (f"Tento me esconder de {alvo}.",
                _intencao("esconder", tipo="pericia", atributo="agilidade", pericia="furtividade"))
    if carta == "inspiracao_usar":
        return "Uso minha inspiração.", _intencao("nenhum", tipo="nenhum")
    if carta == "inspiracao_manter":
        return "Mantenho o resultado e guardo a inspiração.", _intencao("nenhum", tipo="nenhum")
    if carta == "tecnica":
        from app.pvp import _tecnicas_do_duelo

        tecnica = next((t for t in _tecnicas_do_duelo(heroi["sheet"]) if t["id"] == tecnica_id), None)
        if tecnica is None:
            raise TreinoErro(400, "tecnica", "Essa técnica não está no seu deck.")
        if tecnica["contraAlvo"]:
            return (f"Uso {tecnica['nome']} contra {alvo}.",
                    _intencao("tecnica", tipo="tecnica", circulo=1, alvo="oponente"))
        return f"Uso {tecnica['nome']}.", _intencao("tecnica", tipo="tecnica", circulo=1)
    if carta == "habilidade":
        return _jogada_da_habilidade(tecnica_id, heroi, alvo)
    raise TreinoErro(400, "carta", "Carta desconhecida.")


# ---------------------------------------------------------------------------- serviço
class TreinoService:
    """Sessões do Pátio. Usa só as próprias tabelas; lê a ficha do herói uma vez, na abertura (e no reinício)."""

    def __init__(self, store, now):
        self.store = store
        self.now = now
        with self.store._lock:
            self.store._db.executescript(TREINO_SCHEMA)
            self.store._db.commit()

    @property
    def db(self):
        return self.store._db

    def _row(self, sql: str, args: tuple = ()):
        with self.store._lock:
            return self.db.execute(sql, args).fetchone()

    # -------------------------------------------------------------- leitura
    def _aberta(self, user_id: str):
        row = self._row("SELECT * FROM treino_sessoes WHERE user_id = ? AND estado IN ('ativa', 'pausada')", (user_id,))
        if row is not None and self._expirou(row):
            return None
        return row

    def _carregar(self, user, sessao_id: str):
        row = self._row("SELECT * FROM treino_sessoes WHERE id = ? AND user_id = ?", (sessao_id, user.id))
        if row is None:
            raise TreinoErro(404, "nao_encontrado", "Treino não encontrado.")
        if row["estado"] in ABERTAS and self._expirou(row):
            row = self._row("SELECT * FROM treino_sessoes WHERE id = ?", (sessao_id,))
        return row

    def _expirou(self, row) -> bool:
        """Sessão aberta sem lance há 24 h: encerra como expirada (com a linha no Caderno)."""
        if self.now() < int(row["expires_at"]):
            return False
        with self.store._lock, self.db:
            self._encerrar(row, json.loads(row["state_json"]), "expirada", self.now())
        return True

    def resumo(self, row) -> dict:
        estado = json.loads(row["state_json"] or "{}")
        heroi, instrutor = estado["heroi"], estado["instrutor"]
        mundos = estado["mundos"]
        aberta = row["estado"] in ABERTAS
        arena = estado.get("arena")
        return {
            "id": row["id"], "tipo": "treino", "modo": estado.get("modo") or "treino",
            "lugar": estado.get("lugar") or LUGAR, "arena": _resumo_da_arena(arena, heroi, instrutor),
            "estado": row["estado"], "resultado": row["resultado"],
            "pausado": row["estado"] == "pausada", "rodada": int(row["round"]),
            "suaVez": row["estado"] == "ativa" and int(row["turn_seat"]) == 0,
            "vezDoAdversario": row["estado"] == "ativa" and int(row["turn_seat"]) == 1,
            "prazo": int(row["expires_at"]) if aberta else None, "atualizado": int(row["updated_at"]),
            "reinicios": int(estado.get("reinicios") or 0), "adversario": instrutor["nome"],
            "lutadores": [_lutador(heroi, mundos["0"], 0, voce=True), _lutador(instrutor, mundos["1"], 1, voce=False)],
            "ultimaRolagem": estado.get("ultimaRolagem"), "mensagens": list(estado.get("mensagens") or []),
            "fim": FRASE_FIM.get(row["resultado"] or "") if not aberta else None,
            "semRecompensa": "Treino não dá XP, Fragmento, Respeito nem moeda, e não gasta item nem turno com narrador.",
        }

    def atual(self, user) -> dict | None:
        row = self._aberta(user.id)
        return self.resumo(row) if row is not None else None

    def ver(self, user, sessao_id: str) -> dict:
        return self.resumo(self._carregar(user, sessao_id))

    def caderno(self, user) -> list[dict]:
        self._aberta(user.id)  # expira a sessão velha antes de listar
        with self.store._lock:
            rows = self.db.execute(
                "SELECT * FROM treino_caderno WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT ?",
                (user.id, CADERNO_LIMITE)).fetchall()
        return [{"sessaoId": r["sessao_id"], "personagemId": r["character_id"], "heroi": r["heroi"],
                 "adversario": r["adversario"], "resultado": r["resultado"], "rodadas": int(r["rodadas"]),
                 "reinicios": int(r["reinicios"]), "em": int(r["created_at"])} for r in rows]

    # -------------------------------------------------------------- abrir, pausar, reiniciar, sair
    def abrir(self, user, character_id: str, arena: dict | None = None) -> dict:
        """Abre o treino do herói, ou devolve o que já está aberto com ele (retomada). Nada é resolvido aqui.

        `arena` (cartão 440): as opções da Arena (`opcoes_da_arena`). A Arena é uma sessão deste mesmo mecanismo,
        turno a turno; o que muda é o nível, o oponente e a dificuldade. Um treino aberto por vez, Pátio ou Arena."""
        aberta = self._aberta(user.id)
        if aberta is not None:
            anterior = json.loads(aberta["state_json"])
            if aberta["character_id"] != character_id or (anterior.get("arena") or None) != (arena or None):
                onde = "uma luta na Arena" if anterior.get("modo") == "arena" else "um treino"
                raise TreinoErro(409, "treino_aberto",
                                 f"Você já tem {onde} aberto com {anterior['heroi']['nome']}. Saia dele antes.")
            return self.resumo(aberta)
        character = self._heroi_do_treino(user, character_id)
        now = self.now()
        sessao_id = str(uuid.uuid4())
        heroi = foto_do_heroi(character, arena["nivel"] if arena else None)
        if arena:
            oponente = foto_do_oponente_da_arena(heroi, arena)
            arena = {**arena, "nivelReal": int((character.sheet or {}).get("nivel") or 1)}
        else:
            oponente = foto_do_instrutor(heroi)
        estado, primeiro = _estado_inicial(sessao_id, heroi, oponente, 0, arena)
        with self.store._lock, self.db:
            self.db.execute(
                """INSERT INTO treino_sessoes (id, user_id, character_id, adversario, estado, turn_seat, round,
                   created_at, updated_at, expires_at, state_json) VALUES (?, ?, ?, ?, 'ativa', ?, 1, ?, ?, ?, ?)""",
                (sessao_id, user.id, character.id, oponente["characterId"], primeiro, now, now,
                 now + RETOMADA_SEGUNDOS, json.dumps(estado, ensure_ascii=False)))
        return self.ver(user, sessao_id)

    def _heroi_do_treino(self, user, character_id: str):
        from app.plans import dormant_message

        character = self.store.get_character(user.id, character_id)
        if character is None:
            raise TreinoErro(404, "nao_encontrado", "Ficha não encontrada.")
        if self.store.character_dormant(user.id, character.id, self.now()):
            raise TreinoErro(403, "personagem_adormecido", dormant_message())
        return character

    def _aberta_do(self, user, sessao_id: str):
        row = self._carregar(user, sessao_id)
        if row["estado"] not in ABERTAS:
            raise TreinoErro(409, "estado", "Esse treino já terminou.")
        return row

    def pausar(self, user, sessao_id: str) -> dict:
        row = self._aberta_do(user, sessao_id)
        if row["estado"] == "ativa":
            self._gravar(row, json.loads(row["state_json"]), situacao="pausada")
        return self.ver(user, sessao_id)

    def continuar(self, user, sessao_id: str) -> dict:
        row = self._aberta_do(user, sessao_id)
        if row["estado"] == "pausada":
            self._gravar(row, json.loads(row["state_json"]), situacao="ativa")
        return self.ver(user, sessao_id)

    def reiniciar(self, user, sessao_id: str) -> dict:
        """Recomeça a luta do zero, na mesma sessão: mesma cópia da ficha de quando o treino abriu, PV/PE cheios,
        iniciativa nova. Não relê a ficha nem grava nada fora da sessão."""
        row = self._aberta_do(user, sessao_id)
        anterior = json.loads(row["state_json"])
        reinicio = int(anterior.get("reinicios") or 0) + 1
        heroi = anterior["heroi"]
        oponente = anterior.get("oponenteInicial") or foto_do_instrutor(heroi)
        estado, primeiro = _estado_inicial(row["id"], heroi, oponente, reinicio, anterior.get("arena"))
        self._gravar(row, estado, situacao="ativa", vez=primeiro, rodada=1)
        return self.ver(user, sessao_id)

    def sair(self, user, sessao_id: str) -> dict:
        row = self._carregar(user, sessao_id)
        if row["estado"] in ABERTAS:
            with self.store._lock, self.db:
                self._encerrar(row, json.loads(row["state_json"]), "abandono", self.now())
        return self.ver(user, sessao_id)

    # -------------------------------------------------------------- turnos
    def jogar(self, user, sessao_id: str, carta: str, tecnica_id: str = "") -> dict:
        """A vez do herói: uma carta, resolvida pelo motor. A vez passa como na ranqueada."""
        row = self._aberta_do(user, sessao_id)
        if row["estado"] == "pausada":
            raise TreinoErro(409, "pausado", "O treino está pausado. Continue para jogar.")
        if int(row["turn_seat"]) != 0:
            raise TreinoErro(409, "vez", f"Agora é a vez de {INSTRUTOR_NOME}.")
        estado = json.loads(row["state_json"])
        texto, intent = jogada_da_carta(str(carta or ""), str(tecnica_id or ""), estado["heroi"],
                                        estado["instrutor"]["nome"])
        self._lance(row, estado, 0, texto, intent)
        return self.ver(user, sessao_id)

    def vez_do_adversario(self, user, sessao_id: str) -> dict:
        """A vez do instrutor (ou do oponente da Arena): ele ataca com a arma (uma decisão só).

        Cartão 440: só joga a vez DELE. Na vez do herói não faz nada (o laço para na hora): nenhuma jogada do herói
        sai sem a carta de quem joga."""
        row = self._aberta_do(user, sessao_id)
        for _ in range(MAX_LANCES_DO_INSTRUTOR):
            if row["estado"] != "ativa" or int(row["turn_seat"]) != 1:
                break
            estado = json.loads(row["state_json"])
            texto, intent = jogada_da_carta("atacar", "", estado["instrutor"], estado["heroi"]["nome"])
            row = self._lance(row, estado, 1, texto, intent)
        return self.ver(user, sessao_id)

    def _lance(self, row, estado: dict, seat: int, texto: str, intent: dict):
        from app.engine import oferta_inspiracao
        from app.engine.resolve import resolve_action
        from app.pvp import _absorver_no_oponente, _character_from, _defesa_do_oponente, _ficha_com_inspiracao, \
            _proxima_vez, _sincronizar_vidas

        outro = 1 - seat
        fotos = {0: estado["heroi"], 1: estado["instrutor"]}
        mundos = estado["mundos"]
        world = mundos[str(seat)]
        _defesa_do_oponente(world, fotos[outro], mundos[str(outro)])
        semente = f"treino|{row['id']}|{estado.get('reinicios') or 0}|{int(estado.get('lances') or 0)}"
        vida_antes = {k: int((v or {}).get("vida") or 0) for k, v in mundos.items()}
        now = self.now()
        # Cartão 34 (fluxo de batalha): com a oferta de Inspiração aberta, a vez fica com quem rolou. Outra carta por
        # cima rolava um d20 novo na mesma vez e, errando, a oferta reabria e a vez não passava: a luta pedia dado sem
        # fim. Como no duelo (cartão 150, caso 4), a carta que não responde faz a oferta caducar e vale como "Manter o
        # resultado": a Inspiração fica guardada, a jogada que falhou fecha e a vez passa. A carta nova não sai.
        caducou = isinstance(world.get(oferta_inspiracao.CAMPO), dict) and not oferta_inspiracao.resposta(world, texto)
        linha_caducou = _linha_caducou(world) if caducou else ""
        resolved = resolve_action(character=_character_from(fotos[seat]), world=world,
                                  action=oferta_inspiracao.BOTOES[1]["texto"] if caducou else texto,
                                  intent=_intencao("nenhum", tipo="nenhum") if caducou else intent,
                                  seed=semente, mode="missao", profile="normal", abertura=False, now=now)
        if caducou:
            resolved["linhas"] = [linha_caducou]
            resolved["mundo"]["ultimaLinhas"] = [linha_caducou]
        _absorver_no_oponente(resolved, mundos[str(outro)], fotos[outro]["nome"])
        _sincronizar_vidas(estado, seat, resolved)
        if seat == 1 and (estado.get("arena") or {}).get("dificuldade") == "aprendiz":
            _metade_no_aprendiz(estado, resolved, vida_antes)
        nova = _ficha_com_inspiracao(fotos[seat], resolved)
        if nova is not None:
            estado["heroi" if seat == 0 else "instrutor"] = nova
        estado["lances"] = int(estado.get("lances") or 0) + 1
        estado["ultimaRolagem"] = {"id": semente, "assento": seat, "rodada": int(row["round"]),
                                   "mesa": resolved.get("mesa"), "vidaAntes": vida_antes}
        linhas = "\n".join(linha for linha in resolved.get("linhas") or [] if linha)
        estado["mensagens"] = [*(estado.get("mensagens") or []),
                               {"papel": "jogador", "assento": seat, "texto": texto},
                               {"papel": "narrador", "assento": seat, "texto": linhas or "Nada muda no pátio."}]
        vez, rodada = _proxima_vez(resolved, row, estado, seat)
        fim = _desfecho(estado)
        if fim:
            with self.store._lock, self.db:
                self._encerrar(row, estado, fim, now, vez=vez, rodada=rodada)
            arena = estado.get("arena")
            if arena:
                # A Arena guarda a luta na taxa de vitórias por classe (`fights`), como fazia a simulação.
                self.store.record_fight(row["user_id"], estado["heroi"]["sheet"], arena["oponente"],
                                        "jogador" if fim == "vitoria" else "oponente", "arena", now)
            return self._row("SELECT * FROM treino_sessoes WHERE id = ?", (row["id"],))
        return self._gravar(row, estado, vez=vez, rodada=rodada)

    # -------------------------------------------------------------- gravação
    def _gravar(self, row, estado: dict, *, situacao: str | None = None, vez: int | None = None,
                rodada: int | None = None):
        """Grava a sessão se ninguém gravou antes (revisão). Cada gravação renova a janela de 24 h."""
        novo_estado = situacao or row["estado"]
        now = self.now()
        with self.store._lock, self.db:
            mudou = self.db.execute(
                """UPDATE treino_sessoes SET estado = ?, turn_seat = ?, round = ?, revisao = revisao + 1,
                   updated_at = ?, expires_at = ?, state_json = ? WHERE id = ? AND revisao = ?""",
                (novo_estado, int(row["turn_seat"]) if vez is None else vez,
                 int(row["round"]) if rodada is None else rodada, now, now + RETOMADA_SEGUNDOS,
                 json.dumps(estado, ensure_ascii=False), row["id"], int(row["revisao"]))).rowcount
        if not mudou:
            raise TreinoErro(409, "mudou", "O treino mudou em outra aba. Recarregue.")
        return self._row("SELECT * FROM treino_sessoes WHERE id = ?", (row["id"],))

    def _encerrar(self, row, estado: dict, resultado: str, now: int, *, vez: int | None = None,
                  rodada: int | None = None) -> None:
        """Encerra dentro da transação do chamador e escreve a única saída do treino: a linha do Caderno."""
        estado["mensagens"] = [*(estado.get("mensagens") or []),
                               {"papel": "sistema", "assento": None, "texto": FRASE_FIM[resultado]}]
        rodadas = int(row["round"]) if rodada is None else rodada
        mudou = self.db.execute(
            """UPDATE treino_sessoes SET estado = 'encerrada', resultado = ?, turn_seat = ?, round = ?,
               revisao = revisao + 1, updated_at = ?, state_json = ? WHERE id = ? AND revisao = ?""",
            (resultado, int(row["turn_seat"]) if vez is None else vez, rodadas, now,
             json.dumps(estado, ensure_ascii=False), row["id"], int(row["revisao"]))).rowcount
        if not mudou:
            return
        self.db.execute(
            """INSERT OR IGNORE INTO treino_caderno (id, user_id, sessao_id, character_id, heroi, adversario,
               resultado, rodadas, reinicios, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (str(uuid.uuid4()), row["user_id"], row["id"], row["character_id"], estado["heroi"]["nome"],
             estado["instrutor"]["nome"], resultado, rodadas, int(estado.get("reinicios") or 0), now))


def _linha_caducou(world: dict) -> str:
    """Cartão 34: a carta jogada por cima da oferta aberta fecha a jogada que falhou, sem rolar de novo."""
    from app.engine.oferta_inspiracao import CAMPO

    rotulo = str((world.get(CAMPO) or {}).get("rotulo") or "antes")
    return (f"✨ A oferta de Inspiração caducou: vale o resultado de {rotulo} e a Inspiração fica guardada. "
            "A vez passa.")


def _metade_no_aprendiz(estado: dict, resolved: dict, vida_antes: dict) -> None:
    """Arena no Aprendiz: o dano que o oponente fez no herói cai à metade (mínimo 1), como na simulação de antes."""
    heroi, oponente = estado["mundos"]["0"], estado["mundos"]["1"]
    dano = int(vida_antes.get("0") or 0) - int(heroi.get("vida") or 0)
    if dano <= 1:
        return
    metade = max(1, dano // 2)
    heroi["vida"] = int(vida_antes["0"]) - metade
    for inimigo in oponente.get("inimigos") or []:
        inimigo["vida"] = heroi["vida"]
    linha = f"🛡️ Aprendiz: o dano de {estado['instrutor']['nome']} cai à metade ({dano} → {metade}). Vida {heroi['vida']}."
    resolved["linhas"] = [*(resolved.get("linhas") or []), linha]


def _resumo_da_arena(arena: dict | None, heroi: dict, oponente: dict) -> dict | None:
    """O que a tela mostra da Arena (cartão 440): nível da luta, oponente, dificuldade e o aviso de nivelamento."""
    if not arena:
        return None
    from app.engine.duel import aviso_de_nivelamento

    real = int(arena.get("nivelReal") or heroi["nivel"])
    nivelado = {"de": real, "para": int(arena["nivel"])} if real != int(arena["nivel"]) else None
    aviso = aviso_de_nivelamento({"nivelado": nivelado})
    return {"nivel": int(arena["nivel"]), "dificuldade": arena["dificuldade"], "oponente": arena["oponente"],
            "nomeOponente": oponente["nome"], "nivelOponente": int(oponente["nivel"]), "nivelReal": real,
            "avisoNivel": aviso}


def _desfecho(estado: dict) -> str:
    """Herói a 0 PV é derrota (mesmo que o instrutor caia junto, como na Torre); instrutor a 0 PV é vitória."""
    if int(estado["mundos"]["0"].get("vida") or 0) <= 0:
        return "derrota"
    if int(estado["mundos"]["1"].get("vida") or 0) <= 0:
        return "vitoria"
    return ""


def _lutador(foto: dict, mundo: dict, assento: int, *, voce: bool) -> dict:
    from app.engine.acao_testes import pode_rerrolar
    from app.engine.oferta_inspiracao import CAMPO as CAMPO_OFERTA
    from app.pvp import _tecnicas_do_duelo

    base = {
        "assento": assento, "voce": voce, "usuario": None, "nome": foto["nome"], "classeId": foto["classeId"],
        "racaId": foto["racaId"], "nivel": foto["nivel"], "retrato": foto.get("retrato"),
        "corpo": (foto.get("sheet") or {}).get("corpo") if voce else None,
        "vida": int(mundo.get("vida") or 0), "vidaMax": foto["vidaMax"], "ca": foto["ca"],
        "ataque": foto.get("ataque"), "ataqueOrigem": foto.get("ataqueOrigem", ""),
        "ataques": int(foto.get("ataques") or 1), "pe": mundo.get("pe"), "peMax": mundo.get("peMax"),
        "vidaTemp": int(mundo.get("vidaTemp") or 0), "furia": bool(mundo.get("furiaAtiva")),
    }
    if voce:
        sheet = foto.get("sheet") or {}
        base.update(tecnicas=_tecnicas_do_duelo(sheet), podeRerrolar=pode_rerrolar(sheet, mundo),
                    ofertaInspiracao=isinstance(mundo.get(CAMPO_OFERTA), dict),
                    inspiracao=bool(sheet.get("inspiracao")))
    return base
