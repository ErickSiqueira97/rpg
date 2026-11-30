# Painel de administração (`/admin`)

Página em `https://<seu-domínio>/admin`. Por enquanto tem uma aba, **Relatos**: os bugs, melhorias e
ideias que os jogadores mandam pelo botão "Relatar", com data, jogador, tipo, texto, página/aventura de
contexto e status (`novo`, `visto`, `resolvido`). Os relatos antigos entram como `novo`; nada é apagado.

## Quem é admin

Só os nomes de usuário listados na variável de ambiente `ADMIN_USUARIOS`, separados por vírgula
(maiúsculas não importam):

```
ADMIN_USUARIOS=erick,outro_admin
```

Sem a variável (ou vazia), **ninguém** é admin. Toda rota `/api/admin/*` responde 401 sem login e 403
para qualquer conta fora da lista. A página usa o mesmo login do jogo: entre no jogo com a conta de admin
e abra `/admin` no mesmo navegador.

## Como definir no Easypanel

1. Abra o serviço do jogo no Easypanel e vá em **Environment**.
2. Adicione a linha `ADMIN_USUARIOS=seu_usuario` (o nome com que você entra no jogo).
3. Salve e clique em **Implantar** para o serviço subir com a variável nova.

Para tirar o acesso de alguém, remova o nome da lista e implante de novo.

## Rotas

- `GET /api/admin/relatos?tipo=bug|melhoria|ideia&status=novo|visto|resolvido&pagina=1` — 30 por
  página, mais novos primeiro.
- `POST /api/admin/relatos/{id}/status` com `{"status": "visto"}`.

O script de linha de comando `python -m app.feedback_admin` continua funcionando no Console.
