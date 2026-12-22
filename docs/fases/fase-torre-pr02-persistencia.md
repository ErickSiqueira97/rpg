# Torre Infinita — PR 02: a persistência (`app/torre_store.py`)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr02-persistencia`, base `main`
`59c3473`. Passo 2 do checklist do Astra (Missão 9), complexidade alta. Só a persistência: nada de motor de
combate, interface, rotas públicas ou comportamento visível ao jogador (PRs 03+ consomem).

## Fontes

- Desenho aprovado: `desenho-torre-infinita.md` (piloto APROVADO pelo Erick em 21/12/2026, 22:39).
- Checklist do Astra: `checklist-implantacao-astra-missao9.md`. Aqui valem os riscos R02 (marco duplicado
  Solo×Grupo), R05 (perda da subida após reinicialização), R14 (catálogo muda numa subida ativa) e R15 (virada da
  temporada duplica prêmio).
- PR 01 (catálogo, branch irmã ainda não mergeada): `RESUMO.md` da `rpg-torre-pr01`. Versão `piloto-1`, impressão
  `766d89973b4ba692`. **Este PR não importa o catálogo**: a subida guarda versão e impressão como texto.

## Plano

1. `app/torre_store.py`: `TorreStoreMixin` no `Store` (mesmo desenho dos mixins de `combate_store`,
   `carteira_store` etc.), com a migração versionada `torre_v1` em `schema_migrations` (o mecanismo das
   migrações de memória, eco e pagamentos), idempotente e igual nos dois bancos (`db_postgres` traduz).
2. Tabelas `torre_subidas`, `torre_participantes`, `torre_marcos`, `torre_recordes` e `torre_acoes`.
3. Travas no banco (não na memória): índice único parcial de participação ativa por herói e de subida ativa por
   mesa; chave única de marco temporada + herói + marco.
4. Testes `tests/test_torre_store.py`, parametrizados SQLite × PostgreSQL (o PG só no job do CI, que ganha o
   arquivo novo na lista).

## Andamento

- [x] Leitura do desenho, do checklist, do RESUMO do PR 01 e do padrão de migração/transação do `Store`.
- [ ] `app/torre_store.py` + ligação no `Store` (`app/db.py`).
- [ ] Testes.
- [ ] Verificação: testes novos + vizinhança, `ruff`, `scripts/catraca.py`.
- [ ] RESUMO.md na raiz do worktree.
