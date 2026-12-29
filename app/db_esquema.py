"""As tabelas principais do banco (o primeiro ``executescript`` do ``Store._migrate``).

Saiu do ``app/db.py`` na Fase 3 do plano de melhoria. As colunas novas continuam no ``_migrate`` com
``ALTER TABLE``, e as tabelas de cada parte (pagamentos, memória, admin) continuam nos seus mixins.
"""

# Cartão 281: a ordem em que a partida se relê (Rever, narrador). Jogada e narração do turno gravam no mesmo segundo;
# `seq` é a ordem de gravação dentro da saga. Linhas de antes do `seq` (nulo) desempatam pelo papel: no turno, a
# jogada vem antes da narração. Sem isso, o PostgreSQL devolvia o empate em qualquer ordem.
ORDEM_DAS_MENSAGENS = "created_at, COALESCE(seq, 0), CASE WHEN role = 'player' THEN 0 ELSE 1 END"

ESQUEMA_BASE = """
        CREATE TABLE IF NOT EXISTS bestiario (
            user_id TEXT NOT NULL,
            criatura TEXT NOT NULL,
            encontrada_em INTEGER NOT NULL,
            derrotada INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (user_id, criatura)
        );
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            plan TEXT NOT NULL,
            trial_started_at INTEGER NOT NULL,
            trial_ends_at INTEGER NOT NULL,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tokens (
            token_hash TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id),
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS characters (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id),
            name TEXT NOT NULL,
            origin TEXT NOT NULL,
            archetype TEXT NOT NULL,
            concept TEXT NOT NULL,
            attributes_json TEXT NOT NULL,
            sheet_json TEXT,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sagas (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id),
            character_id TEXT NOT NULL REFERENCES characters(id),
            title TEXT NOT NULL,
            world_json TEXT NOT NULL,
            summary TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT 'missao',
            script_id TEXT,
            recommended_level INTEGER,
            archived INTEGER NOT NULL DEFAULT 0,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            saga_id TEXT NOT NULL REFERENCES sagas(id),
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            seq INTEGER
        );
        CREATE INDEX IF NOT EXISTS idx_messages_saga ON messages(saga_id, created_at);
        CREATE TABLE IF NOT EXISTS turns (
            id TEXT PRIMARY KEY,
            saga_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            route TEXT NOT NULL,
            model TEXT NOT NULL,
            estimated_prompt_tokens INTEGER NOT NULL,
            estimated_completion_tokens INTEGER NOT NULL,
            provider_prompt_tokens INTEGER,
            provider_completion_tokens INTEGER,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS fights (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            race TEXT NOT NULL,
            class_id TEXT NOT NULL,
            stage INTEGER NOT NULL,
            level INTEGER NOT NULL,
            opponent TEXT NOT NULL,
            result TEXT NOT NULL,
            kind TEXT NOT NULL,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS rolls (
            saga_id TEXT NOT NULL,
            turn_key TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            PRIMARY KEY (saga_id, turn_key)
        );
        -- Mesa de dados: a rolagem que já foi mostrada prende a ação daquele ponto da saga.
        -- Reescrever a frase não troca o resultado; só a mesma ação continua o turno.
        -- Cosméticos da conta (mesa de dados). Posse só: o que está em uso fica nas preferências.
        CREATE TABLE IF NOT EXISTS account_cosmetics (
            user_id TEXT NOT NULL,
            item_id TEXT NOT NULL,
            acquired_at INTEGER NOT NULL,
            source TEXT NOT NULL,
            PRIMARY KEY (user_id, item_id)
        );
        CREATE TABLE IF NOT EXISTS pending_rolls (
            saga_id TEXT NOT NULL,
            message_count INTEGER NOT NULL,
            turn_key TEXT NOT NULL,
            action TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            PRIMARY KEY (saga_id, message_count)
        );
        CREATE TABLE IF NOT EXISTS daily_turns (
            user_id TEXT NOT NULL,
            day TEXT NOT NULL,
            turns INTEGER NOT NULL,
            PRIMARY KEY (user_id, day)
        );
        CREATE TABLE IF NOT EXISTS turnos_ia (
            user_id TEXT NOT NULL,
            day TEXT NOT NULL,
            turnos INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (user_id, day)
        );
        CREATE TABLE IF NOT EXISTS narrador_uso (
            day TEXT NOT NULL,
            provedor TEXT NOT NULL,
            chamadas INTEGER NOT NULL DEFAULT 0,
            falhas_cota INTEGER NOT NULL DEFAULT 0,
            falhas_timeout INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (day, provedor)
        );
        -- Pausas de 5 min ou mais de um slot da fila do narrador (provedor:modelo): cota do dia ou do mês
        -- ("cota_diaria" etc.), chave recusada ("chave", 15 min) e respostas fora do formato ("formato",
        -- 30 min). chave_fp é a impressão da chave do slot (8 caracteres de sha256, NUNCA a chave): trocou a
        -- chave, a pausa antiga não vale mais e é apagada ao carregar.
        CREATE TABLE IF NOT EXISTS narrador_pausa (
            slot TEXT PRIMARY KEY,
            ate INTEGER NOT NULL,
            motivo TEXT NOT NULL,
            chave_fp TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS external_references (
            provider TEXT NOT NULL,
            external_id TEXT NOT NULL,
            name TEXT NOT NULL,
            url TEXT NOT NULL,
            related_json TEXT NOT NULL,
            fetched_at INTEGER NOT NULL,
            PRIMARY KEY (provider, external_id)
        );
        CREATE TABLE IF NOT EXISTS external_search_cache (
            provider TEXT NOT NULL,
            query_key TEXT NOT NULL,
            results_json TEXT NOT NULL,
            fetched_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            PRIMARY KEY (provider, query_key)
        );
        CREATE TABLE IF NOT EXISTS builds_sugeridas (
            nome_normalizado TEXT PRIMARY KEY,
            build_json TEXT NOT NULL,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS user_creations (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            kind TEXT NOT NULL CHECK (kind IN ('item', 'habilidade')),
            name TEXT NOT NULL,
            summary TEXT NOT NULL,
            effect TEXT NOT NULL,
            source_provider TEXT,
            source_id TEXT,
            created_at INTEGER NOT NULL,
            FOREIGN KEY (source_provider, source_id)
                REFERENCES external_references(provider, external_id)
        );
        CREATE INDEX IF NOT EXISTS idx_user_creations_owner
            ON user_creations(user_id, created_at);
        CREATE TABLE IF NOT EXISTS apelidos_aprendidos (
            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            nome_normalizado TEXT NOT NULL,
            arquetipo_id TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            PRIMARY KEY (user_id, nome_normalizado)
        );
"""
