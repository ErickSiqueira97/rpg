# Cartões 281 e 282 — o Diário mostra o que aconteceu, não regenera

Frente da Conta 3, branch `conta3/diario-281-282`, base `main` b1a51055 (26/12). Achados do trio QA jogando (26/12).

- **281 — "Rever" regenera os valores.** Rever é leitura do que ficou gravado: o que foi registrado na hora é o que
  se mostra, sempre idêntico.
- **282 — Histórico sem itemizar e sumindo com coisa antiga.** O XP ganho aparece só como total, sem as parcelas;
  entradas antigas somem da lista.

## Diagnóstico (passo 1, feito)

O "Rever" mora em Aventuras › Histórico (`static/aventuras.js::acaoDaPartida`) e reabre a partida por
`abrirSaga` → `GET /api/sagas/{id}`. Reproduzido pela API com o narrador roteirizado dos testes (Farol concluído,
depois a Prova, depois o Farol de novo):

1. **A barra de XP do Rever é a ficha de hoje.** `GET /api/sagas/{id}` monta `detalhamentoFicha` com a ficha atual e
   o HUD lê `detalhamento.progresso`: no fim do Farol a barra dizia 88/300; no Rever depois da Prova, 268/300.
2. **A vida máxima do Rever é a de hoje.** O mesmo `GET` chama `sincronizar_vida_max(mundo, ficha atual)`: depois de
   subir de nível em outra missão, a missão velha passa a mostrar o PV máximo novo.
3. **A ordem das mensagens não é estável no PostgreSQL.** Jogada e narração de um turno são gravadas com o mesmo
   `created_at` (`db.py::save_turn`), e `get_saga` lê `ORDER BY created_at DESC LIMIT 200` sem desempate. A tabela
   `messages` não ganha `rowid` no PG (`db_postgres._ROWID_TABLES`). No empate, o PG devolve o par em qualquer ordem:
   a rolagem de um turno pode aparecer debaixo da jogada vizinha. A SQLite dos testes devolve na ordem certa por
   acaso (varredura do índice ao contrário).
4. **Entradas antigas somem.** O `GET` da saga só traz as 200 mensagens mais novas: numa missão longa, o começo some
   no Rever. A carteira (`/api/carteira`) corta o histórico de Diamantes e de Runas nas 20 últimas.
5. **O XP sai sem as parcelas.** A conclusão grava a linha itemizada ("+45 XP: missão de rank E +45 …, o guardião
   deu +25 na luta") em `ganhosDaConclusao`, mas a revelação (`static/recompensa.js`) cobre essa linha e mostra só
   "XP +45". `world.recompensa.xp` não tem parcelas.

## Plano

- [x] P2 — ordem estável e sem corte: `messages.seq` (coluna nova, ALTER nas duas bases, gravada em ordem dentro da
  transação do turno); leitura por `created_at, COALESCE(seq, 0)` e, nas linhas antigas sem `seq`, jogada antes da
  narração (`db_esquema.ORDEM_DAS_MENSAGENS`, usada pelo Rever e pelo narrador). O `GET` da saga devolve a partida
  inteira (sem o `LIMIT 200`).
- [x] P3 — missão encerrada não ressincroniza (`app/rever.py`): o turno que encerra grava `world.fichaNoFim` (nível,
  XP, PV máximo; também no abandono); o `GET` de partida encerrada não chama `sincronizar_vida_max` e o progresso de XP
  (e o "PV no próximo nível") vem do retrato. Save antigo usa `recompensa.xp.total`; sem nada gravado, a barra some.
- [x] P4 — XP itemizado: `uma_linha_de_xp` grava `world.xpParcelas`; `recompensa.xp.parcelas` (soma = ganho; outra
  fonte entra como "Outros ganhos da conclusão") e `recompensa.xp.naLuta` (guardião, já somado na luta). A revelação
  lista as parcelas (`ul.rec-parcelas`, plana). Save antigo: parcelas lidas da linha gravada, só se fecharem com o ganho.
- [x] P5 — `/api/carteira` com o histórico completo (Diamantes e Runas); `wallet_history(limit=None)`.
- [x] P6 — testes focados (feito: `tests/test_cartoes281_282_rever.py` 10/10, JS `recompensa-parcelas` 3/3, PG local
  33+1 verdes; o teste novo de ordem falha na `main` nas duas bases) + vizinhança (157 arquivos: 3897 passaram, 48 pulados, 0 falhas; `test_guilda_jornada` 3/3 à parte), `ruff
  check` e `python scripts/catraca.py` verdes.
- [x] P7 — prova nas 3 réguas (360×640, 412×892, 1366×768), aberta pelo botão "Rever" de verdade, no mesmo banco
  lido logo depois do Farol e depois da Prova + PV: na `main` o HUD vai de PV 9/9 · XP 70/300 para 15/15 · 250/300;
  na branch fica 9/9 · 70/300 e todo o resto é idêntico, com as parcelas do XP à vista, sem rolagem horizontal
  (`docs/ux/capturas/cartoes281-282/`). Checador do Diário do #620: parte do Diário OK nas 3 telas; os 3 FALHA de
  "botões de confirmação" saem iguais na `main`.
- [x] P8 — mapa do que falta, corpo do PR (`~/workspace/orquestracao-claude/pr-cartoes281-282-corpo.md`) e op
  `push+pr` na fila com o head final.

## Limites nomeados

- A aba Ficha (atributos, mochila, técnicas) do Rever continua sendo o herói de hoje: é a ficha do herói, não o
  registro da missão. O que é número da partida (vida, PE, XP, recompensa, Diário, narração) vem do que foi gravado.
- Linhas antigas sem `seq` com dois turnos no mesmo segundo ficam com as jogadas antes das narrações daquele segundo
  (o banco não guarda a ordem delas). Toda linha nova tem `seq`.
- "PV por nível" e a fórmula no progresso seguem a classe e o Vigor de hoje (texto de regra, não número da partida).

## Checkpoint

P1–P8 feitos. PR #639 aberto em draft.

- [x] 27/12: rebase sobre a main f5facf28 (depois de #645, #647, #643 e #642). O único conflito foi no
  `docs/mapa-do-que-falta.md`, com duas linhas novas de lados diferentes. As duas ficam, e a dos 281/282 ganha o número
  do PR. A main não mexeu em nenhum arquivo do `app/` ou do `static/` desta frente. `ruff check` limpo, a catraca
  passa, JS 491/491.
- [x] Vizinhança (156 arquivos + `test_peso_do_front`) sobre a f5facf28: 3902 passaram, 48 pulados (PostgreSQL), 0
  falharam (24 min).
- [ ] Push e CI do PR.
