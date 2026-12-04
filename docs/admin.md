# Painel de administração (`/admin`)

Página em `https://<seu-domínio>/admin`. Só a conta admin vê o link **Painel ADM** no topo do lobby.
Tem três abas, todas só para ver (nesta etapa não há botão de apagar, banir, resetar senha, dar item ou
editar conta):

- **Contas**: todas as contas criadas, 50 por página, com nome, data de criação, último acesso, status
  (online agora / offline), personagem principal (nome e nível), quantidade de personagens e se é admin.
  Busca por nome e ordem por criação, último acesso ou nome. No topo: total de contas, criadas hoje (fuso
  do jogo, `PLAYER_UTC_OFFSET_HOURS`), criadas nos últimos 7 dias e online agora.
  O botão **Ver ficha** (ao lado da quantidade de personagens) abre, só para ler, a ficha de cada herói
  da conta que não foi apagado: raça, classe, nível, XP, vida (a da missão em andamento, se houver), PE,
  Runas, CA, atributos, equipamento, mochila, itens no baú, perícias, habilidades e técnicas. A ficha
  não muda nada na conta.
- **Jogando agora**: quem teve sinal do jogo nos últimos 2 minutos, onde está (cidade, lobby, loja,
  missão/saga com o título, duelo, campanha em grupo), há quanto tempo está na sessão e o último sinal.
  Atualiza sozinha a cada 10 s.
- **Narrador hoje**: por provedor grátis (Gemini, Groq, Hugging Face, OpenRouter, Cloudflare), se está
  configurado (sim/não; a chave nunca aparece), chamadas do dia, sucessos, falhas por cota, timeout e
  formato (JSON ou texto inválido), tokens (os que o provedor informa, senão estimados) e se está em
  pausa e até que horas. O botão **Testar provedores** faz 1 chamada mínima a cada provedor configurado e
  mostra ok/erro com o motivo (chave recusada, cota, modelo inexistente...), sem expor a chave: use depois
  de cada deploy para confirmar as chaves. Cada teste gasta 1 pedido da cota daquele provedor.
- **Relatos**: os bugs, melhorias e ideias que os jogadores mandam pelo botão "Relatar", com data,
  jogador, tipo, texto, página/aventura de contexto e status (`novo`, `visto`, `resolvido`).

Nada de senha, hash de senha, token ou e-mail sai do servidor (o jogo nem guarda e-mail). As consultas do
painel listam só as colunas permitidas (`app/admin_store.py`).

## Quem é admin

Só os nomes de usuário listados na variável de ambiente `ADMIN_USUARIOS`, separados por vírgula
(maiúsculas não importam):

```
ADMIN_USUARIOS=erick
```

Sem a variável (ou vazia), **ninguém** é admin. A checagem é sempre no servidor: toda rota
`/api/admin/*` responde 401 sem login e 403 para qualquer conta fora da lista, sem dados. O login do jogo
fica no navegador, então a página `/admin` em si é uma casca neutra: para quem não é admin ela mostra só
"Acesso restrito", sem título de painel nem dados.

## Como definir no Easypanel

1. Abra o serviço do jogo no Easypanel e vá em **Environment**.
2. Adicione a linha `ADMIN_USUARIOS=erick` (o nome com que você entra no jogo).
3. Salve e clique em **Implantar** para o serviço subir com a variável nova.
4. Entre no jogo com a conta `erick`: o link **Painel ADM** aparece no topo do lobby.

Para tirar o acesso de alguém, remova o nome da lista e implante de novo.

## Presença ("jogando agora")

O jogo manda `POST /api/presenca` a cada 30 s enquanto a aba está aberta e visível, só com a tela atual
e, numa aventura, o id dela. O servidor guarda o último sinal **em memória** (`app/presenca.py`) e grava o
último acesso da conta no banco no máximo a cada 5 min (além do login). Online = sinal nos últimos 2 min;
fechar a aba tira a conta em até 2 min, e **Sair** tira na hora. Depois de reiniciar o servidor, a lista
recomeça vazia e se enche de novo em até 30 s.

Isso conta com o servidor em **um processo só** (`python -m app.main`, como hoje). Se um dia houver
várias réplicas ou workers, a presença precisa ir para um lugar compartilhado.

## Contas de teste

Cada conta tem a marca `is_teste`. Contas com o prefixo `novato_` (como `novato_solo01` a `novato_solo06`)
nascem marcadas, e a migração marca as que já existiam. O filtro **Ocultar contas de teste** vem ligado:
os totais (contas, hoje, semana) e o "online" contam só jogadores reais, e o total de contas de teste
aparece separado. O admin só pode **marcar ou desmarcar** uma conta como teste (fica no log); não há
apagar, banir nem editar.

## Rotas

- `GET /api/admin/contas?busca=&ordem=criacao|acesso|usuario&direcao=asc|desc&pagina=1&ocultarTeste=1` — 50 por página.
- `GET /api/admin/online?ocultarTeste=1` — quem está jogando agora.
- `POST /api/admin/contas/{usuario}/teste` com `{"teste": true}` ou `false` — marca ou desmarca conta de teste.
- `GET /api/admin/contas/{usuario}/fichas` — fichas da conta, só leitura (404 se a conta não existe).
- `GET /api/admin/relatos?tipo=bug|melhoria|ideia&status=novo|visto|resolvido&pagina=1` — 30 por
  página, mais novos primeiro.
- `POST /api/admin/relatos/{id}/status` com `{"status": "visto"}`.
- `GET /api/admin/narrador` — uso do dia por provedor e pausas da fila (sem chave).
- `POST /api/admin/narrador/testar` — 1 chamada mínima a cada provedor configurado; não grava nada.

O script de linha de comando `python -m app.feedback_admin` continua funcionando no Console.
