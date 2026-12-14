# Produção: variáveis, backup, deploy e volta atrás

Guia curto para pôr o jogo no ar e tirar dele com segurança. O jogo roda no **Easypanel**, a partir do
`Dockerfile` deste repositório. A lista completa de variáveis, com o que cada uma faz, está no
`.env.example`; aqui ficam só as que importam para produção e a ordem dos passos.

## Como o container funciona

- Imagem `python:3.12-slim`, código em `/app`, porta `8000` (`PORT`).
- O banco é um arquivo SQLite no volume **`rpg-data`**, montado em `/app/persist`. Use
  `DATABASE_PATH=/app/persist/rpg.sqlite`. Tudo que não está no volume some a cada deploy.
- `deploy/entrada.sh` acerta o dono da pasta do banco (e dos arquivos `-wal` e `-shm`) e troca para o
  usuário `rpg`: o app nunca roda como root.
- O próprio container se testa a cada 30 s em `GET /api/saude`. Resposta esperada:
  `{"ok": true, "falso": false, ...}`. Se `falso` vier `true`, o servidor está com a IA de mentira
  (`RPG_LLM_FAKE=1`) e não deve ficar assim em produção.

## Variáveis

Definidas no Easypanel, em **Environment** do serviço. Toda mudança só vale depois de **Implantar**.

### Obrigatórias em produção

| Variável | Valor | Por quê |
| --- | --- | --- |
| `DATABASE_PATH` | `/app/persist/rpg.sqlite` | Fora do volume, o banco é apagado no próximo deploy. |
| `RPG_SEMENTE_SEGREDO` | segredo longo (ver abaixo) | Sem ele o servidor **não sobe** (desde o PR #204): quem soubesse o id da saga calcularia o próximo d20. |
| `ADMIN_USUARIOS` | `erick` | Quem vê o painel `/admin`. Vazio: ninguém. |
| `RPG_PROXY_IPS` | IP do proxy do Easypanel | Para ler o IP real do jogador (limite de cadastros por IP). |
| `RPG_MINIFICAR` | `1` | JS e CSS minificados, menos da metade do tamanho. |
| pelo menos uma chave de IA | `GEMINI_API_KEY`, `GROQ_API_KEY`, `HF_TOKEN`, `OPENROUTER_API_KEY`, `CLOUDFLARE_API_TOKEN` ou `ZAI_API_KEY` | Sem nenhuma, o narrador não tem quem chamar. |

Gere o segredo da semente uma vez e guarde num gerenciador de senhas:

```
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Trocar esse segredo não quebra nada salvo, mas um turno refeito passa a rolar outros dados.

### Pagamentos (só quando a loja abrir)

| Variável | Valor |
| --- | --- |
| `PAGAMENTOS_GATEWAY` | `desligado` (padrão) até o piloto; depois `mercadopago` |
| `MP_ACCESS_TOKEN`, `MP_WEBHOOK_SECRET` | segredos do Mercado Pago; **de teste** até o piloto |
| `MP_PUBLIC_KEY`, `MP_CONTA` | chave pública e nome da conta que recebe |
| `MP_SANDBOX_APROVAR` | `1` **só** com credenciais de teste; nunca em produção |

O aviso do Mercado Pago vai para `POST /api/diamantes/aviso` (tópico **Order**). Detalhes em
`docs/pagamentos.md`.

### Ligar depois de conferir

| Variável | Quando |
| --- | --- |
| `RPG_CSP_BLOQUEAR` | Fica `0` (a política de segurança só relata, linhas `CSP:` no log). Passe para `1` depois de alguns dias sem relatório estranho. |
| `RPG_LIGA_INICIO` | Data de início da Temporada 1 (`AAAA-MM-DD`). Vazio: a liga ranqueada fica desligada. |

### Nunca em produção

`RPG_LLM_FAKE=1` (IA de mentira), `RPG_DEBUG=1` (deixa subir sem a semente secreta),
`ALLOW_DEV_PLAN_TOGGLE=1` (troca de plano sem pagar) e `MP_SANDBOX_APROVAR=1` com credenciais reais.

## Backup do banco

O banco inteiro é um arquivo. Faça backup **antes de todo deploy** e, sempre, antes de um deploy que
mexa em senha, carteira ou pagamento.

**Com o app no ar** (cópia consistente, sem parar o jogo). No Easypanel, abra o **Console** do serviço e
rode:

```
python -c "import sqlite3, time; o=sqlite3.connect('/app/persist/rpg.sqlite'); d=sqlite3.connect('/app/persist/backup-'+time.strftime('%Y%m%d-%H%M')+'.sqlite'); o.backup(d); d.close(); print('ok')"
```

O arquivo `backup-AAAAMMDD-HHMM.sqlite` fica no próprio volume. Leve uma cópia para fora do servidor
(um backup que só existe no mesmo disco não salva de um disco perdido) e apague os backups velhos do
volume de vez em quando.

**Com o app parado** (o jeito mais simples): pare o serviço e copie juntos `rpg.sqlite`,
`rpg.sqlite-wal` e `rpg.sqlite-shm`. Copiar só o `.sqlite` com o app rodando pode perder as últimas
jogadas, que ainda estão no `-wal`.

**Teste o backup** de vez em quando, abrindo a cópia:

```
python -c "import sqlite3; c=sqlite3.connect('backup-AAAAMMDD-HHMM.sqlite'); print(c.execute('PRAGMA integrity_check').fetchone(), c.execute('SELECT COUNT(*) FROM users').fetchone())"
```

Tem que sair `('ok',)` e o número de contas.

## Deploy

1. Confira que o CI do `main` está verde.
2. Faça o backup (seção acima).
3. Se o PR pede variável nova, adicione em **Environment** antes.
4. No Easypanel, clique em **Implantar**. A imagem é montada do `Dockerfile` (instala o
   `requirements.txt`). O container fica marcado como saudável quando responde `/api/saude`.
5. Confira:
   - `https://<seu domínio>/api/saude` responde `"ok": true` e `"falso": false`;
   - o log não tem `ConfigError` nem `Traceback` na subida;
   - entre no jogo, abra uma aventura e jogue um turno;
   - com a loja aberta, abra **Pagamentos** no painel ADM.

O servidor acerta o banco sozinho ao subir: só **cria** tabelas e **acrescenta** colunas (com valor
padrão). Nada é apagado nem renomeado.

## Volta atrás

Se o deploy novo der problema:

1. No Easypanel, implante de novo o **commit anterior** (o último que funcionava). Como a migração só
   acrescenta tabelas e colunas, o código antigo roda com o banco novo e ignora o que não conhece.
2. Se a variável nova foi a causa, tire-a de **Environment** e implante.
3. **Só se o banco estragou** (raro): pare o serviço, troque `rpg.sqlite` pelo backup de antes do deploy,
   apague `rpg.sqlite-wal` e `rpg.sqlite-shm` e suba de novo. Tudo que os jogadores fizeram depois do
   backup se perde, então isso é o último recurso.

## Onde olhar quando algo der errado

- `/api/saude`: o servidor está de pé e com que provedores.
- Log do serviço no Easypanel: `ConfigError` (variável faltando), `CSP:` (relatórios da política de
  segurança), erros do narrador.
- Painel `/admin`: contas, pagamentos, estornos e dívidas (aviso no topo quando há chargeback novo).
