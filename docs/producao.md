# Produção: PostgreSQL, backup, deploy e volta atrás

O RPG Multiverso roda no Easypanel a partir do `Dockerfile`. O banco de produção é o
PostgreSQL 16 do serviço interno `rpg-postgres-prod`, banco `rpg_prod`. O app usa
`DATABASE_URL` no Environment e uma réplica. O volume bind `rpg-data` continua
montado em `/app/persist` para preservar os snapshots do corte e permitir um
rollback planejado. Ele não é o banco ativo enquanto `DATABASE_URL` estiver definida.

## Variáveis

Configure no **Environment** do serviço e implante uma réplica após a alteração.

| Variável | Uso |
| --- | --- |
| `DATABASE_URL` | DSN interna do `rpg_prod`. Guarde como segredo; nunca cole em chat, log ou PR. |
| `DATABASE_PATH` | `/app/persist/rpg.sqlite`, somente para o caminho de rollback SQLite. |
| `RPG_SEMENTE_SEGREDO` | Segredo longo obrigatório. |
| `ADMIN_USUARIOS` | Usuários autorizados a abrir `/admin`. |
| `RPG_PROXY_IPS` | IP do proxy do Easypanel para limites por IP. |
| `RPG_MINIFICAR` | `1` em produção. |
| `RPG_LIGA_INICIO` | Início da Temporada 1 da Liga Ranqueada (`AAAA-MM-DD`, meia-noite de Brasília). Vazia, a liga não começa: o duelo ranqueado não vale Fragmento e os Rankings mostram as ligas sem jogadores (cartão 424). A data é decisão do dono. |
| chave de IA | Ao menos uma das chaves de provedor listadas em `.env.example`. |

Não use `RPG_LLM_FAKE=1`, `RPG_DEBUG=1`, `ALLOW_DEV_PLAN_TOGGLE=1` ou
`MP_SANDBOX_APROVAR=1` com credenciais reais em produção. Para pagamentos, consulte
`docs/pagamentos.md`. A política `RPG_CSP_BLOQUEAR` permanece em modo de relatório
até validar os avisos CSP em produção.

## Backup e prova de restore

Faça `pg_dump -Fc` do `rpg_prod` antes de cada deploy e diariamente. No KVM 2, o
script `/usr/local/sbin/rpg-pg-backup.sh` é executado pelo cron às **04:10 UTC**.
Ele descobre a réplica PostgreSQL, cria o dump em
`/etc/easypanel/projects/sg-knowledge-staging/rpg/volumes/rpg-data/backups-pg/`,
confere o catálogo com `pg_restore -l` e mantém sete dias de arquivos locais.
Confira o log `/var/log/rpg-pg-backup.log` e a existência/tamanho do arquivo.
Não coloque o dump no filesystem efêmero do container do jogo.

A cópia local não protege contra perda do VPS: envie cada dump para um destino
protegido fora do servidor e verifique-o. Prove periodicamente o restore em um
**banco descartável diferente de `rpg_prod`** com `pg_restore`; compare as
contagens de `users`, `messages` e as tabelas financeiras. Nunca restaure sobre
o banco ativo. O teste inicial de 18/12/2026 restaurou 76 usuários e 9.342 mensagens
em `rpg_restore_teste_20261218053354`.

Os snapshots SQLite do corte de 17/12 permanecem no bind `rpg-data`, inclusive
`final-corte-20261217T162039Z-9slxxyv0.sqlite`. O volume Docker nomeado com um
SQLite de novembro está preservado e fora de uso. Não opere sobre ele.

## Deploy

1. Confira o CI da `main` e crie/verifique um dump recente do `rpg_prod`.
2. Adicione variáveis novas no Environment sem registrar segredos no PR.
3. Implante uma réplica e confira `/api/saude`: `ok: true`, `falso: false`.
4. Confira o log de inicialização, login/lobby, um turno, Rankings, Loja e painel ADM.
5. Confira que as contagens e saldos relevantes continuam no PostgreSQL.

O app só cria tabelas e acrescenta colunas na subida; mudança de esquema precisa
ser revista antes de um deploy incompatível.

## Volta atrás

Para falha de código, implante o último commit funcional mantendo `DATABASE_URL`.
Para falha de PostgreSQL, primeiro preserve um dump atual e investigue o banco.
O retorno ao SQLite exige remover `DATABASE_URL` do Environment e redeployar
apenas após planejar a reconciliação: o SQLite do corte não contém escritas feitas
no PostgreSQL desde 17/12. Retornar diretamente a ele perderia jogadas, compras e
movimentos de carteira posteriores. Não substitua o banco ativo pelo snapshot do
corte sem validação e decisão explícita sobre esses dados.

## Onde olhar

- `/api/saude`: disponibilidade do app, banco e provedores.
- Logs do serviço no Easypanel: `ConfigError`, `Traceback` e erros do narrador.
- `/admin`: contas, pagamentos, estornos e dívidas.
- `/var/log/rpg-pg-backup.log`: execução diária do backup.
