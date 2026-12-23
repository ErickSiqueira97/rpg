# Torre Infinita — PR 05: marcos e pagamento sazonal (`app/torre_marcos.py`)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr05-marcos`, empilhada no head do
PR 04 (`8ec05dc`: PR 01 catálogo + PR 02 persistência + PR 03 combate solo + PR 04 continuidade). Passo 5 do
checklist do Astra (Missão 9), complexidade alta. Sem interface e sem rota pública (PR 11). Sem push e sem PR: a
publicação é da mesa.

## Fontes

- Desenho aprovado (`desenho-torre-infinita.md`, piloto APROVADO pelo Erick em 21/12/2026, 22:39), checklist do
  Astra (`checklist-implantacao-astra-missao9.md`), RESUMOs e docs dos PRs 01–04.
- Riscos que valem aqui: **R02** (marco duplicado Solo×Grupo), **R15** (virada da temporada duplicar prêmio),
  R05 (retomada depois de reiniciar), R14 (escada da subida imutável).
- A economia: `app/carteira_store.py` (`_wallet_apply`: lançamento com chave de idempotência única, dentro da
  transação de quem paga; o mesmo padrão de `retorno_registrar` e das compras).

## Plano

1. **Alcançar** (`torre_marcos.alcancar`): os marcos do catálogo da subida com andar ≤ `andar_maximo` viram
   registro `alcancado` para cada herói de pé (`torre_registrar_marco`, PK sem modalidade). Derivado de estado
   gravado (o `andar_maximo`), então é idempotente e se recupera de uma queda de processo: o motor chama depois
   de cada vitória e de novo antes do encerramento.
2. **Quando liquidar** (leitura do desenho): na **saída do herói**, não no alcance. O desenho diz "encerrar a subida
   e guardar as recompensas" e "morrer encerra a subida com metade das recompensas de marco"; o grupo, "recuar
   sozinho e guardar 100% dos marcos". Marco alcançado fica em risco até o herói sair.
3. **Liquidar** (store, uma transação): `alcancado`/`pendente` → `liquidado` por `UPDATE` condicional + lançamento
   de Runas pelo `_wallet_apply` (chave `torre:marco:<temporada>:<herói>:<marco>`) + trilha `marco_liquidado`.
   Tudo ou nada. Só para herói que já saiu da subida. Sem multiplicador de mesa: paga as Runas do registro.
4. **Saídas** (na transação que tira o herói de `ativo`, como a mochila do PR 04): recuo e conclusão liquidam;
   queda e abandono só estacionam os marcos em `pendente` (nada pago, nada perdido) — a perda de metade é do PR 06.
5. **Perder**: `torre_marcos.liquidar(..., perder=[...])` marca os escolhidos `perdido` e liquida o resto, na
   mesma transação. Quem escolhe a metade (e o arredondamento, decisão 2) é o PR 06. Marco perdido bloqueia novo
   registro na temporada: **provisório** (decisão 3 do Erick).
6. **Título e troféu**: o direito fica no marco liquidado (catálogo da subida + trilha). O que falta para exibir
   fica nomeado para o PR 11.
7. Testes em `tests/test_torre_marcos.py`.

## Andamento

- [x] Leitura: CLAUDE.local, RESUMOs 01–04, desenho, checklist, `torre_store`/`torre_motor`/`torre_catalogo`,
  `carteira_store` (`_wallet_apply`), `profiles.py`/`vitrine.py` (títulos), `db_postgres` (trava de escrita).
- [x] `app/torre_marcos.py` + liquidação transacional no store (`65b572c`).
- [x] Motor: alcance depois da vitória, ao abrir o andar e antes do encerramento (`598f443`).
- [x] Testes: `tests/test_torre_marcos.py`, 12 casos × SQLite/PG + 1 do motor (`598f443`).
- [x] Conferência contra o brief depois do restart do ambiente: nenhuma peça faltando.
- [x] Verificação refeita depois do restart (22/12/2026), com PG 16 descartável: marcos 25, Torre ×4 83,
  economia/pagamentos 69 (tudo verde, 0 pulados); `ruff` limpo; `scripts/catraca.py` exit 0.
- [x] RESUMO.md reescrito para esta frente. **Checkpoint: frente concluída**, aguardando a mesa (sem push, sem PR).
- [x] **Rebase de 23/12 sobre o #410 atualizado** (`caju/torre-pr04-continuidade` @ `8591b937`, já na main
  `6f5d5d2e`): `git rebase --onto caju/torre-pr04-continuidade 8ec05dc4`. Backup do head antigo:
  `backup/torre-pr05-pre-rebase-39ababb5`. Conflito só no `RESUMO.md` (o do PR 05 em cima, o do PR 04 + #417
  intactos embaixo); código da frente byte a byte igual ao `39ababb5`. Verificação (só SQLite: o ambiente de hoje
  não tem PostgreSQL): Torre ×5 79 verdes / 29 pulados (PG), economia/pagamentos 69 verdes, `ruff check .` limpo,
  `catraca.py` exit 0. **Checkpoint: rebaseado, sem push** (a mesa publica na ordem da cadeia).
