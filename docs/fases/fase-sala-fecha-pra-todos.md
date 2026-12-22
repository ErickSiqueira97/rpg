# Sala fecha pra todos: anfitrião fecha a sala → a mesa encerra pra TODOS

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/sala-fecha-pra-todos`, base `main` `035d6f6`.
Correção urgente do relato do Erick (21/12 21:19, com print): mesa "A Colmeia de Bronze · Ato 1", o anfitrião fechou
a sala, a tela dele diz "Esta sala fechou", mas o convidado (Rizzo) continua listado "Na mesa".

**Regra:** anfitrião fecha ou sai da sala → a mesa encerra pra todos; o convidado é retirado da mesa. Sala fechada
não lista ninguém como "Na mesa".

## Causa (confirmada lendo o código)

1. `ConvitesDaMesa.sair()` (`app/grupo_convites.py`): anfitrião saindo em `lobby` só faz
   `UPDATE grupos SET state = 'cancelado'`; as linhas de `grupo_membros` ficam `convidado`/`aceito`.
   O gêmeo `TelaDaMesa._fechar_paradas()` (`app/grupo_mesa.py`, 30 min parada) faz o mesmo.
2. `TelaDaMesa.ver()` lista todo membro `convidado`/`aceito` sem olhar o estado da sala; o cliente
   (`static/grupo.js`) só esconde `#grupo-jogadores` no `lobby` e o selo é "Na mesa" pra todo estado ≠ `ativo`.
3. (achado ao ler) `_membro()` recusa quem está `saiu`/`recusado` com 404. Encerrando os membros, o `ver()` do
   convidado (polling) e do anfitrião passaria a dar 404 "Você não está nesta mesa." em vez do aviso de fim.
   Por isso o fechamento grava em `dados_json` quem estava na mesa, e o `ver()` de sala `cancelado` aceita essa lista.

## Plano

- [ ] Servidor: helper único `_cancelar_sala_sem_lock(grupo_id, motivo, now)` (em `ConvitesDaMesa`, ao lado de
      `_encerrar_sem_lock`): sala `cancelado` + `updated_at`; todo membro `convidado`/`aceito` → `saiu`;
      `dados_json` ganha `fechamento` (`"anfitriao"`/`"inatividade"`) e `fechamentoMesa` (ids de quem estava),
      preservando os outros campos.
- [ ] Usar nos dois caminhos: `sair()` (anfitrião em `lobby`) e `_fechar_paradas()` (lobby parado > 30 min).
- [ ] `ver()`: sala `cancelado` lida por quem estava na mesa no fechamento; `_resumo()` expõe `fechamento`.
- [ ] Cliente: `cancelado` → `#grupo-jogadores` escondido; aviso por audiência (anfitrião / convidado+anfitriao /
      inatividade / genérico). Bump `grupo.js?v=`.
- [ ] Testes: `tests/test_sala_fecha_pra_todos.py` (4 cenários do pedido + texto do cliente).
- [ ] Vizinhança + `ruff check` + `scripts/catraca.py`.
- [ ] Checador UX `scripts/ux/checar-sala-fecha.mjs` (360×640, 412×892, 1366×768), prints em
      `~/workspace/orquestracao-claude/prints-sala-fecha/`.
- [ ] Push, PR, fila de publicação.

## Divergência NOMEADA (não implementada)

No meio da campanha **ativa**, a saída do anfitrião hoje transfere a mesa pro próximo assento (desenho deliberado
da Fase 1d: pausa/retomada e o fluxo "sozinho"). A regra do Erick foi dita sobre a **sala** (o print é o saguão,
botão "Fechar a sala"). Esta frente corrige o fechamento da sala (explícito e por inatividade); mudar a
transferência no ativo é decisão de desenho separada, a levar pro Erick. Nada mudou nesse caminho.

## Checkpoint

- 22/12: doc criado, causa confirmada. Próximo passo: servidor.
