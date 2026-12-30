# Fase Sasa · Salas (cartões 351 + 349)

Branch `caju/cartao351-349-salas`. Um PR só: os dois cartões mexem nos mesmos arquivos (mesa + amigos + saguão).

## Desenho (sem tabela nova, sem migration)

- **Pública/privada** mora em `grupos.dados_json.publica` (ausente = privada). Só o anfitrião, só no saguão:
  `POST /api/grupos/{id}/publica {ligada}` (mesmo molde do `/ranqueado`).
- **Lista de salas**: `GET /api/grupos/salas` → `{salas: [{id, historiaId, titulo, rank, anfitriaoNome, naMesa, lugares, minha}]}`.
  Só mesa em `lobby`, pública e com vaga. Cheia ou começada some da lista (mesmo critério de "Em andamento":
  o que não dá para entrar não aparece). Rank = o mesmo do cartão em Aventuras (`app/aventuras.itens`).
  Quem foi removido, saiu ou tem bloqueio com alguém sentado não vê a sala.
- **Entrar**: `POST /api/grupos/{id}/entrar` — o mesmo caminho do link (`entrar_link`), sem token.
- **Pedir pra entrar (349)**: `grupos.dados_json.pedidos = {user_id: em}`; prazo `PEDIDO_SEGUNDOS` (2 min).
  - `/api/amigos` marca o amigo `sala: {id, titulo, cheia, voce}` só se ele está sentado numa sala **pública** em lobby.
    Sala privada nunca aparece (privacidade absoluta).
  - `POST /api/grupos/{id}/pedir` (amigo de alguém sentado; sala pública, lobby, com vaga).
  - `GET /api/grupos/{id}/pedido` → `{estado: pendente|aceito|recusado|expirado|comecou|fechou, mensagem}` para quem pediu.
  - O anfitrião vê `pedidos` no `ver()` do saguão; `POST /api/grupos/{id}/pedidos/aceitar|recusar {usuario}`.
  - Aceito = senta direto (mesmo caminho do link). Recusado/expirado = aviso discreto para quem pediu.

## Checkpoint

- [x] 1. Doc da fase + branch
- [x] 2. Backend 351 (publica, salas, entrar) + testes
- [x] 3. Backend 349 (pedidos) + testes
- [x] 4. Aventuras: "Todas" → "Salas" (aventuras.js, index.html, testes/checadores)
- [x] 5. Saguão: alternância pública/privada + pedidos (grupo.js)
- [x] 6. Amigos: "em sala · missão" + "Pedir pra entrar" (amigos.js)
- [x] 7. Gates: ruff, catraca, testes focados + vizinhança, JS
- [x] 8. Visual nas 3 telas + relatório `sasa-salas-resultado.md`

Código: `app/grupo_salas.py` (mixin novo), `app/grupo_rotas.py`, `app/grupo_mesa.py` (`_entrar_sentando` extraído do
`entrar_link`), `app/amigos.py`, `static/aventuras.js`, `static/grupo.js`, `static/amigos.js`, `static/index.html`, CSS.
Testes: `tests/test_salas_publicas.py` (6). Checadores de UX trocaram a visão "todas" por "jogar"/"salas".

## Divergências do plano (nomear no PR)

- Entrar no meio de uma missão começada não existe no motor (`iniciar` monta o mundo com os sentados). O pedido feito
  na sala que começa antes da resposta cai com o aviso "A missão já começou"; o anfitrião decide **antes** de começar.
- Sem "Todas", refazer o que já terminou ("Jogar de novo") passou para o Histórico: é a ação principal da janela lá,
  com o "Rever" ao lado. Antes só existia na Todas.
- Pedir só existe para sala **pública**, que já aceita entrada direta pela lista. O pedido é o atalho social pela lista
  de amigos, como no brief; quem toca a sala em Salas entra sem pedir.
- Quem pediu aparece em "Pedidos para entrar" e sai de "Chamar o grupo" enquanto o pedido vale (sem repetir a pessoa).
