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

- [ ] P2 — ordem estável e sem corte: `messages` ganha desempate estável (coluna `seq` gravada em ordem, também no PG)
  e o `GET` da saga devolve a partida inteira.
- [ ] P3 — missão encerrada não ressincroniza: sem `sincronizar_vida_max` e com o progresso de XP gravado na
  conclusão (`recompensa.ficha`); save antigo sem o retrato deriva de `recompensa.xp.total`.
- [ ] P4 — XP itemizado: `recompensa.xp.parcelas` gravado na conclusão (missão, Chamado do Poço, outros) e o guardião
  da luta à parte; a revelação lista as parcelas. Save antigo: parcelas lidas da linha já gravada.
- [ ] P5 — carteira com o histórico completo (Diamantes e Runas), sem corte de 20.
- [ ] P6 — testes focados + vizinhança do Diário (#620), `ruff check`, `python scripts/catraca.py`.
- [ ] P7 — prova nas 3 réguas (360×640, 412×892, 1366×768): a mesma entrada no fim da missão e no Rever, idêntica.
- [ ] P8 — mapa do que falta, corpo do PR, op `push+pr` na fila.

## Checkpoint

P1 feito (diagnóstico). Próximo: P2.
