# Torre Infinita — PR 02: a persistência (`app/torre_store.py`)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr02-persistencia`, base `main`
`59c3473`. Passo 2 do checklist do Astra (Missão 9), complexidade alta. Só a persistência: nada de motor de
combate, interface, rotas públicas ou comportamento visível ao jogador (PRs 03+ consomem).

## Fontes

- Desenho aprovado: `desenho-torre-infinita.md` (piloto APROVADO pelo Erick em 21/12/2026, 22:39).
- Checklist do Astra: `checklist-implantacao-astra-missao9.md`. Aqui valem os riscos R02 (marco duplicado
  Solo×Grupo), R05 (perda da subida após reinicialização), R08 (reescala), R14 (catálogo muda numa subida ativa) e
  R15 (virada da temporada duplica prêmio).
- PR 01 (catálogo, branch irmã ainda não mergeada): `RESUMO.md` da `rpg-torre-pr01`. Versão `piloto-1`, impressão
  `766d89973b4ba692`. **Este PR não importa o catálogo**: a subida guarda versão e impressão como texto.

## Plano

1. `app/torre_store.py`: `TorreStoreMixin` no `Store` (mesmo desenho dos mixins de `combate_store`,
   `carteira_store` etc.), com a migração versionada `torre_v1` em `schema_migrations` (o mecanismo das
   migrações de memória, eco e pagamentos), idempotente e igual nos dois bancos (`db_postgres` traduz).
2. Tabelas `torre_subidas`, `torre_participantes`, `torre_marcos`, `torre_recordes` e `torre_acoes`.
3. Travas no banco (não na memória): índice único parcial de participação ativa por herói e de subida ativa por
   mesa; chave única de marco temporada + herói + marco.
4. Testes `tests/test_torre_store.py`, parametrizados SQLite × PostgreSQL (o lado PG roda no job PG do CI
   quando o arquivo entrar na lista dele pelo lote web de workflows, pendente; ver Divergências, item 2).

## Andamento

- [x] Leitura do desenho, do checklist, do RESUMO do PR 01 e do padrão de migração/transação do `Store`.
- [x] `app/torre_store.py` + ligação no `Store` (`app/db.py`: import, herança e `self._migrate_torre()` no fim
  do `__init__`, dentro do `startup()` do PG).
- [x] Testes (`tests/test_torre_store.py`): 17 casos × 2 bancos + 1 só-PG (importador SQLite→PG) = 34.
- [x] Verificação (detalhe em Resultados).
- [x] RESUMO.md na raiz do worktree. **Checkpoint: frente pronta para a mesa publicar (sem push, sem PR).**
- [x] Rebase na `main` `a47e55f` (comboio de 22/12; base na main, não nos irmãos #409–#415): sem conflitos;
  a `_migrate_torre()` continua a última do `__init__`. Focados da Torre (store, catálogo, migração PG) 57 passed com
  SQLite e PostgreSQL 16 locais, ruff limpo, catraca exit 0.

## O schema (e por quê)

Migração `torre_v1` (`TORRE_MIGRATIONS`), registrada em `schema_migrations`. Toda com `IF NOT EXISTS`: reaplicar
não quebra nem perde dado (há teste que apaga o registro e reabre). No SQLite ela roda inteira numa transação
(`BEGIN IMMEDIATE … COMMIT`, com o registro junto): é atômica e grava com um fsync só. Sem isso seriam uns 0,3 s
a mais por `Store` novo neste disco. No PG, `executescript` já roda numa transação sob o lock de escrita.

### `torre_subidas`: uma linha por subida

| campo | por quê |
|---|---|
| `id` | uuid |
| `modalidade` (`solo`/`grupo`) + `mesa_id` | CHECK: solo sem mesa, grupo com mesa. O registro já nasce distinguindo a modalidade (passo 7) |
| `anfitriao_user_id` | quem abriu (FK `users`) |
| `catalogo_versao`, `catalogo_impressao` | R14: a escada com que a subida começou. Nenhum método muda as duas; `torre_atualizar_subida` só aceita uma lista fechada de campos |
| `temporada` | texto, gravado na abertura. A regra da virada no meio da subida é a decisão 7, ainda aberta |
| `andar_atual`, `andar_maximo`, `turnos` | progresso. `turnos` é o contador próprio de turnos de combate que o ranking pede (o `turnosAto` reinicia) |
| `etapa` (`intervalo`/`combate`) | a máquina de estados do Astra. Recuo e descanso só no intervalo (a regra é do motor, o dado mora aqui) |
| `combate_json` | retrato do combate em curso: um processo novo retoma no meio da luta (R05) |
| `escala_json` | escala do grupo, gravada **uma vez só** (`AND escala_json IS NULL` na escrita; R08) |
| `estado` (`ativa`/`encerrada`) + `motivo` (`queda`/`recuo`/`conclusao`/`abandono`) | CHECK: ativa sem motivo nem `encerrada_em`; encerrada com os dois |
| `revisao` | sobe a cada escrita. Quem grava diz a revisão que leu, e escrita velha recebe `RevisaoDesatualizada` (pedido repetido ou duas abas) |
| `iniciada_em`, `ultima_acao_em`, `encerrada_em` | os tempos |

Índices: `torre_uma_subida_ativa_por_mesa` (único parcial, `mesa_id WHERE estado = 'ativa'`) e
`torre_subidas_estado`.

### `torre_participantes`: quem está na subida

PK `(subida_id, personagem_id)`, `UNIQUE (subida_id, assento)`, FK para `torre_subidas`, `characters` e `users`.
`estado` ∈ `ativo`/`caido`/`recuou`/`concluiu`/`abandonou` (CHECK: só o `ativo` não tem `saiu_em`), `andar_saida`.
Retrato de recursos para os passos 4/6: `pv`/`pv_max`, `pe`/`pe_max`, com CHECK `0 ≤ atual ≤ máximo`.
`consumiveis_entrada_json` fica como foi registrado na entrada (nenhum método escreve nele de novo; é a base da
reconciliação da mochila, R03). `consumiveis_json` guarda o estado atual.

Índice **`torre_uma_subida_ativa_por_heroi`**: único parcial, `personagem_id WHERE estado = 'ativo'`. É a trava
de participação simultânea, e ela vale para solo e grupo juntos porque o índice ignora a modalidade.

### `torre_marcos`: um marco por temporada + herói + marco

**PK `(temporada, personagem_id, marco)`, sem a modalidade** (R02). A `modalidade` e a `subida_id` de onde veio
ficam só como informação. `marco` é o número do andar-marco (5, 10, 15, 20). `estado` ∈
`alcancado`/`pendente`/`liquidado`/`perdido`, além de `runas`, `alcancado_em` e `atualizado_em`.
Transições (`TRANSICOES_MARCO`, aplicadas num `UPDATE … WHERE estado IN (origens)` atômico):
alcançado → pendente → liquidado; alcançado → liquidado; alcançado ou pendente → perdido. Liquidado e perdido são
finais. Registrar de novo um marco que já existe (em qualquer modalidade ou estado) não muda nada
(`INSERT OR IGNORE`, que no PG vira `ON CONFLICT DO NOTHING`) e devolve o registro existente.

### `torre_recordes`: o melhor por herói e por mesa

PK `(temporada, modalidade, dono_id)`: no solo o dono é o herói, no grupo é a mesa. Campos `andar`, `turnos`,
`subida_id`, `elenco_json` e `alcancado_em`. A gravação é um upsert que só substitui se o resultado novo for
melhor: andar maior, ou o mesmo andar com menos turnos. No empate total fica o mais antigo, que é o desempate
aprovado. O recorde tem que vir de uma subida da mesma modalidade, então grupo não vira recorde solo. A ordenação
do painel fica para o PR 10.

### `torre_acoes`: a trilha da subida

PK `(subida_id, seq)`, com `andar`, `personagem_id`, `tipo`, `detalhe_json`, `em` e `chave`
(`UNIQUE (subida_id, chave)`: repetir um pedido com a mesma chave devolve a ação já gravada). Abertura, saída
individual e encerramento entram sozinhos, na mesma transação. Triggers `torre_acoes_sem_update` e
`torre_acoes_sem_delete` deixam a trilha só de acréscimo, nos dois bancos (`db_postgres` já traduz esse formato).

## Travas e como foram provadas

| trava | onde mora | prova |
|---|---|---|
| herói em duas subidas ativas (solo×solo, solo×grupo, grupo×solo) | índice único parcial + checagem na transação (`ParticipacaoAtiva`) | `test_heroi_nao_sobe_duas_vezes_ao_mesmo_tempo_solo_e_grupo`; `test_trava_esta_no_banco_nao_so_na_checagem` (INSERT direto, sem passar pelo Store → `IntegrityError`) |
| mesa com duas subidas ativas | índice único parcial (`MesaComSubidaAtiva`) | os mesmos dois testes |
| quem caiu/recuou fica livre; os outros seguem presos | `estado` do participante | `test_queda_individual_no_grupo_libera_so_quem_caiu`, `test_encerrar_libera_o_heroi_e_fecha_a_subida` |
| marco único Solo×Grupo e por temporada | PK sem modalidade | `test_marco_unico_por_temporada_heroi_e_marco_solo_e_grupo` (o roteiro do Astra: Solo 5 recebe → Grupo 5 já recebido → Solo 5 já recebido → Grupo 10 recebe → temporada nova, 5 de novo); `test_marco_unico_tambem_direto_no_banco` |
| estados do marco | `UPDATE` condicional + CHECK | `test_estados_do_marco` |
| escada imutável (R14) e escala uma vez (R08) | lista fechada de campos + `escala_json IS NULL` | `test_avanco_com_revisao_e_escada_imutavel`, `test_escala_do_grupo_e_gravada_uma_vez` |
| escrita velha | `revisao` | `test_avanco_com_revisao_e_escada_imutavel` |
| recursos dentro dos limites | CHECK | `test_recursos_do_participante_e_limites`, `test_abertura_valida_dados` |
| retomada após reinício (R05) | tudo no banco | `test_retomada_com_store_novo_sobre_o_mesmo_banco` (Store e conexão novos: subida idêntica, trava, marco, idempotência da ação); `test_retomada_em_processo_novo` (subprocesso Python novo sobre o arquivo SQLite); `test_subida_sobrevive_a_migracao_sqlite_para_postgresql` (o importador `app/migrar_postgresql.py` leva a subida em andamento inteira) |
| migração idempotente | `IF NOT EXISTS` + `schema_migrations` | `test_migracao_reaplicada_e_idempotente`; a retomada reabre o Store três vezes |
| recorde | upsert condicional | `test_recorde_gravado_e_relido` |
| trilha | PK/UNIQUE + triggers | `test_trilha_de_acoes_ordenada_idempotente_e_so_de_acrescimo` |

## Resultados

- `tests/test_torre_store.py` no SQLite: **17 passed** (os casos PG pulam sem `RPG_TEST_POSTGRES_URL`, como os
  outros arquivos PG).
- **No PostgreSQL 16.2 local** (um descartável da wheel `pgserver` em `/tmp`, cluster UTF8, só para verificar;
  nada disso entrou no repositório): `tests/test_torre_store.py` com **34 passed**, nos dois bancos e com o
  importador. Com o mesmo servidor, os arquivos PG que já existiam (`test_postgresql_migration`,
  `test_postgresql_upsert`, `test_postgresql_fase1d`) deram **32 passed, 4 skipped**: as tabelas novas passam no
  importador e não quebram nada.
  - Nota do ambiente: o primeiro cluster nasceu `SQL_ASCII` e o psycopg devolvia texto como bytes (o
    `test_postgresql_fase1d` da main falhava igual). Era do ambiente, não do código. O `postgres:16` do CI é UTF8.
- Vizinhança no SQLite: `test_memoria`, `test_economia`, `test_admin_relatos`, `test_admin_herois`,
  `test_admin_contas`, `test_pagamentos`, `test_liga_mesa`, `test_bestiario2`, `test_engine` e os da Torre deram
  **151 passed, 17 skipped**.
- Cobertura de `app/torre_store.py` só com o SQLite: 95% (faltam o caminho PG da migração e alguns ramos de erro).
- `ruff check app` limpo; `tests/test_torre_store.py` limpo nas mesmas regras.
- `python scripts/catraca.py`: **exit 0** (nenhuma função nova acima de 12; mypy do motor em 0).
- A suíte completa não foi rodada: o veredito é do CI.

## Divergências do plano (nomeadas)

1. **Sem push e sem PR**, como pediu a frente (a publicação é da mesa). A regra da casa "PR primeiro" fica para
   a mesa. O documento da fase foi o primeiro commit da branch.
2. **`.github/workflows/ci.yml` NÃO muda nesta branch** (decisão da mesa, 22/12): arquivo de workflow não viaja
   em branch de PR (o app do conector não tem a permissão Workflows). A inclusão de `tests/test_torre_store.py`
   na lista do job "PostgreSQL 16 e migração" vai pelo **lote web de workflows (pendente)**, na sessão do dono.
   Até lá, no CI o arquivo roda só no lado SQLite (17 verdes) e os casos PG pulam sem URL, como os irmãos. O lado
   PG foi provado localmente num PG 16 descartável (**34 verdes**, ver Resultados). Quando a linha entrar, não cria
   job novo (continua 16/16): a base do PG do arquivo é própria (`<db>_torre`, `<db>_torre_migracao`), e o job
   segue sem xdist. A linha a acrescentar no último `run` do job `postgresql`: `tests/test_torre_store.py`.
3. **`app/db.py`**: três linhas (import, herança do mixin e a chamada `_migrate_torre()`). Nenhuma store
   existente mudou de comportamento: a única diferença é que as tabelas novas passam a existir.
4. Sem `[x]` no `docs/mapa-do-que-falta.md`: lá não há item da Torre (o PR 01 viu o mesmo). Fica para a mesa
   decidir se abre o item.

## Decisões abertas que o schema respeita sem decidir

- **Decisão 3** (marco perdido volta na mesma temporada?): hoje o registro perdido **bloqueia** um registro novo
  (a escolha conservadora, que nunca paga duas vezes). Se o Erick disser que sim, o PR 05 acrescenta a transição
  perdido → alcançado.
- **Decisão 4** (o recorde de grupo é do grupo ou de cada participante): o recorde de grupo é da mesa
  (`dono_id` = `mesa_id`, com o `elenco` gravado), como no desenho ("o recorde pertence à subida daquela mesa").
  Um dono por elenco também cabe na mesma tabela, sem migração.
- **Decisão 7** (virada da temporada no meio da subida): a temporada é gravada na abertura. Quem registra o marco
  informa a temporada, então o PR 05 decide qual vale.
- **Nota do PR 01** (a impressão cobre os ids, não os números da ficha): `combate_json` é o lugar natural para o
  PR 03 congelar a ficha do guardião no começo do andar.

## API para os PRs seguintes (`Store`)

`torre_abrir_subida`, `torre_subida`, `torre_subida_ativa_do_heroi`, `torre_subida_ativa_da_mesa`,
`torre_subidas_ativas`, `torre_atualizar_subida(revisao=…)`, `torre_encerrar_subida`,
`torre_atualizar_participante`, `torre_sair_participante`, `torre_registrar_acao`, `torre_acoes`,
`torre_registrar_marco`, `torre_mudar_marco`, `torre_marco`, `torre_marcos`, `torre_gravar_recorde`,
`torre_recorde`, `torre_recordes`. Exceções: `TorreErro`, `ParticipacaoAtiva`, `MesaComSubidaAtiva` e
`RevisaoDesatualizada`.

## Leitura concorrente da subida

- [x] `torre_subida` lê a subida e os participantes em uma consulta, por ordem de assento. Antes, a revisão
  antiga podia vir com os PV novos se outra conexão gravasse entre as leituras.
- [x] Duas conexões no SQLite e no PostgreSQL confirmam que a leitura em curso preserva os PV daquela
  revisão e que dois pedidos de queda devolvem o mesmo resultado com um só pagamento.
