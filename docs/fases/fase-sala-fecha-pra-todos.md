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

- [x] Servidor: helper único `_cancelar_sala_sem_lock(grupo_id, motivo, now)` (em `ConvitesDaMesa`, ao lado de
      `_encerrar_sem_lock`): sala `cancelado` + `updated_at`; todo membro `convidado`/`aceito` → `saiu`;
      `dados_json` ganha `fechamento` (`"anfitriao"`/`"inatividade"`) e `fechamentoMesa` (ids de quem estava),
      preservando os outros campos.
- [x] Usar nos dois caminhos: `sair()` (anfitrião em `lobby`) e `_fechar_paradas()` (lobby parado > 30 min).
- [x] `ver()`: sala `cancelado` lida por quem estava na mesa no fechamento; `_resumo()` expõe `fechamento`.
- [x] Cliente: `cancelado` → `#grupo-jogadores` escondido; aviso por audiência (anfitrião / convidado+anfitriao /
      inatividade / genérico). Bump `grupo.js?v=`.
- [x] Testes: `tests/test_sala_fecha_pra_todos.py` (4 cenários do pedido + texto do cliente).
- [x] Vizinhança + `ruff check` + `scripts/catraca.py`.
- [x] Checador UX `scripts/ux/checar-sala-fecha.mjs` (360×640, 412×892, 1366×768), prints em
      `~/workspace/orquestracao-claude/prints-sala-fecha/`.
- [x] Push, PR (#370), fila de publicação.

## Divergência NOMEADA (não implementada)

No meio da campanha **ativa**, a saída do anfitrião hoje transfere a mesa pro próximo assento (desenho deliberado
da Fase 1d: pausa/retomada e o fluxo "sozinho"). A regra do Erick foi dita sobre a **sala** (o print é o saguão,
botão "Fechar a sala"). Esta frente corrige o fechamento da sala (explícito e por inatividade); mudar a
transferência no ativo é decisão de desenho separada, a levar pro Erick. Nada mudou nesse caminho.

## Checkpoint

- 22/12: doc criado, causa confirmada.
- 22/12: servidor + cliente feitos (commit "Fechar a sala tira todo mundo da mesa…"). `grupo.js?v=31` → `v=32`.
- 22/12: verificação local:
  - `tests/test_sala_fecha_pra_todos.py`: 5/5 verdes; no código antigo 4/5 falham (o da mesa única já passava,
    como o diagnóstico previa: `_exigir_mesa_unica` não era o defeito).
  - Vizinhança de mesa/grupo/sala (`test_sala_espera`, `test_mesa_*`, `test_convite_mesa`, `test_grupo*`,
    `test_bug15_grupo_ui`, `test_muitas_mesas`, `test_liga_mesa`, `test_concentracao_mesa`, `test_fase1d_marcos_grupo`,
    `test_botao_grupo_vip` + o novo): **191 passed**. Mais 40 arquivos que citam sala/grupo/cancelado: **897 passed**.
  - JS `grupo-ordem-polling` + `sala-espera-heroi`: 7/7.
  - `ruff check .`: exit 0. `scripts/catraca.py`: exit 0 (54 funções acima de 12, mypy 0), `docs/catraca.json` intacto.
  - `scripts/ux/checar-sala-fecha.mjs`: **60/60 OK** em 360×640, 412×892 e 1366×768, claro e escuro (convidado vira
    sozinho pro fim pelo polling, lista escondida, 0 selos "Na mesa", aviso certo, sem caixa dentro de caixa, sem
    vazar, sem erro de JS; anfitrião lê "Você fechou a sala."). 12 prints em `~/workspace/orquestracao-claude/prints-sala-fecha/`.
  - Paleta: nenhuma cor nova (só JS e texto).
- 22/12: push por SSH (conferido com `git ls-remote`), PR #370 aberto (não-draft) pelo conector, corpo em
  `~/workspace/orquestracao-claude/pr-sala-fecha-corpo.md`. Op `merge-370-sala-fecha` na fila
  (`aguardando_ci`); quem mergeia é o vigia, em squash, com o CI 16/16 verde no head relido.
- **Checkpoint final:** frente concluída do lado da sessão. Nada pendente além do CI e do merge pelo vigia.
  A divergência do ativo (transferência do anfitrião no meio da campanha) fica pra decisão do Erick.

## Correção pós-CI (mesa de reparos, 21/12 22:5x)

O CI do PR #370 caiu nos jobs python 3.12/3.13; a verificação local da frente (arquivo novo + vizinhança)
não pegou porque a falha mora num teste antigo: `test_saguao.py::test_sala_parada_fecha_em_30_min`.
**Causa provada:** a limpeza nova marca os membros da sala fechada como `saiu`; as rotas que resolvem o
membro ANTES de olhar o estado da sala (`_membro` levanta 404 para `saiu`) passaram a responder 404 a quem
estava na mesa, onde o contrato antigo respondia pelo estado (409) — no teste, o `aceitar` da convidada
após o fechamento por inatividade: 404 em vez de 409.
**Correção:** as sete rotas nesse formato (aceitar, adiar, sair e sozinho em `grupo_convites.py`; retomar,
trocar_heroi e chat em `grupo_mesa.py`) resolvem o membro por `_membro_ou_fechou` — o mesmo caminho que a
frente já tinha criado para o `ver()`. Fora de sala `cancelado`, o comportamento é idêntico ao de antes
(cai no `_membro` comum); quem nunca esteve na mesa segue com 404.
**Regressão:** `test_sala_fechada_responde_pelo_estado_nao_por_404` no arquivo de testes da frente cobre
aceitar/adiar/chat (409), o 404 de quem nunca esteve na mesa e o sair (200) após o fechamento.
Verificação: saguao + sala_fecha + mesa_unica + convite_mesa = 48/48; lote da família grupo/mesa (46
arquivos) re-rodado verde; ruff limpo; catraca exit 0.
