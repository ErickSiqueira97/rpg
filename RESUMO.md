# RESUMO: Torre Infinita, PR 05 (marcos e pagamento sazonal)

Branch `caju/torre-pr05-marcos`, empilhada no head do PR 04 (`8ec05dc`, com a pilha 01 + 02 + 03 + 04 inteira).
Commits locais, **sem push e sem PR**: a publicação é da mesa. Documento da fase:
`docs/fases/fase-torre-pr05-marcos.md`. Checkpoint: frente concluída.

Commits da frente: `a22d11f` (doc da fase), `65b572c` (`app/torre_marcos.py` + liquidação transacional na store),
`598f443` (motor alcança o marco; testes SQLite e PG), mais o commit deste RESUMO. Depois de um restart do
ambiente, conferi os 3 commits contra o brief e **refiz toda a verificação** (placares abaixo). Nenhuma peça faltava.

## Arquivos

- **Novos:** `app/torre_marcos.py`, `tests/test_torre_marcos.py` e `docs/fases/fase-torre-pr05-marcos.md`.
- **Mudaram:** `app/torre_store.py` (liquidação e estacionamento dentro da transação de saída) e `app/torre_motor.py`
  (3 chamadas a `torre_marcos.alcancar`). Nada fora da Torre mudou: a carteira é usada pelo `_wallet_apply` que já
  existe, sem alteração.

## Como funciona

- **Alcançar** (`torre_marcos.alcancar`): para cada herói da subida, os marcos do catálogo **da subida** (R14) com
  andar ≤ o alcance dele viram registro `alcancado` (`torre_registrar_marco`, PK temporada + herói + marco, **sem
  modalidade**). O alcance é derivado de estado gravado (`andar_maximo` da subida e `andar_saida` de quem já saiu).
  - Isso o torna idempotente e recuperável. O motor chama depois de cada vitória, ao abrir o andar e antes de
    encerrar. Se o processo cair entre a vitória e o alcance, a chamada seguinte recupera.
  - **Uma vez por temporada:** repetir a subida, ou cruzar o mesmo andar em grupo depois de solo (ou o contrário),
    não registra nada novo, porque o registro já existe (R02).
- **Liquidar** (o pagamento), na **transação da store que tira o herói de `ativo`** (`torre_encerrar_subida` e
  `torre_sair_participante`):
  - Recuo e conclusão **liquidam**. A transação faz o `UPDATE` condicional para `liquidado`, lança as Runas pela
    carteira (`_wallet_apply`, `source_type="torre_marco"`, chave `torre:marco:<temporada>:<herói>:<marco>`) e
    grava a trilha `marcos`. Tudo ou nada.
  - Queda e abandono **estacionam** em `pendente`: nada é pago e nada é perdido.
  - **Duas portas contra o pagamento duplo:** o `UPDATE ... WHERE estado IN (alcancado, pendente)` (só uma chamada
    vence) e a chave única da carteira. A transação cobre a queda do processo no meio.
  - **Sem multiplicador de mesa:** paga as Runas do registro (as do catálogo). O `premiar()` de `mesa_escala` não
    entra.
- **Perder** (`torre_marcos.liquidar(..., perder=[...])` → `torre_liquidar_marcos`): só depois da saída.
  - Na queda e no abandono, `perder` é obrigatório (mesmo vazio). Os escolhidos vão para `perdido` e o resto é
    liquidado, na mesma transação.
  - No recuo e na conclusão, `perder` é recusado: o herói guarda 100%.
  - Perder um marco já pago ou de outra subida é recusado. Repetir o mesmo pedido não faz nada.
- **Abertos** (`torre_marcos.abertos`): os marcos `alcancado`/`pendente` do herói nesta subida, ou seja, o que a
  queda pode tirar (insumo do PR 06).
- **Direitos** (`torre_marcos.direitos`): os marcos **liquidados**, com o prêmio além das Runas lido do catálogo da
  subida de origem: «Vigia do 10º Andar» (título) no 10 e o troféu de andar no 20.

## Leituras do desenho (com a fonte)

1. **Momento da liquidação: na saída do herói, não no alcance.** Fonte: o desenho aprovado (21/12/2026, 22:39).
   - Item 5: "entre andares, o jogador pode **encerrar a subida e guardar as recompensas**"; "morrer encerra a
     subida com **metade das recompensas de marco**".
   - Grupo, regra (b): "recuar sozinho e **guardar 100% dos marcos** dele".
   - Brief: a queda tira metade dos "**ainda não liquidados**" da subida.
   - Se pagasse no alcance, a queda não teria o que tirar. Por isso o marco alcançado fica **em risco** até a saída.
   - O checklist do Astra (item 5: "liquidação transacional"; item 6: "perda de metade dos marcos, recuo só entre
     andares com 100%") não fixa o momento e não contradiz o desenho. **Não há divergência** desenho × checklist
     neste ponto.
2. **Marcos individuais, únicos na temporada, somando os dois modos.** Fonte: desenho, grupo (c): "chegar ao 10
   sozinho e depois em grupo não paga duas vezes". A unicidade está na PK do banco (PR 02). Aqui fica a regra de
   negócio que a usa.
3. **Valores do piloto:** 5/10/15/20 → 25/50/75/100 Runas (250 no total), do catálogo do PR 01 (`torre_catalogo`).
   O desenho, no texto geral, cita "marcos de andar (10, 20, 30...)". O lote piloto aprovado e o catálogo usam
   marco a cada 5, e eu segui o catálogo.
4. **Alcance de quem saiu:** quem recuou no intervalo depois de vencer N saiu em N+1 e alcança até N. Quem caiu
   lutando no N alcança até N−1 (`alcance_do_heroi`).

## O que é PROVISÓRIO (decisões do Erick)

1. **Decisão aberta nº 3 do Astra: um marco perdido pode ser recuperado na mesma temporada?** **Não decidi.** O
   código segue a leitura conservadora do PR 02: **o marco perdido bloqueia um novo registro na temporada** (o
   `INSERT OR IGNORE` não reabre o registro).
   - A regra está nomeada na constante `torre_marcos.PERDIDO_BLOQUEIA_NA_TEMPORADA = True` e coberta por teste:
     depois de perder o 10, uma nova subida na mesma temporada que cruza o 10 só registra o 15.
   - Se o Erick disser que o marco volta, a mudança é uma transição `perdido → alcancado` na store, mais essa
     constante.
2. **Decisão aberta nº 2** (arredondamento da metade com número ímpar) e **quais** marcos se perdem: ficam com o
   PR 06. Aqui só existe a transição.
3. **Abandono estaciona em `pendente`**, como a queda: nada é pago e nada é perdido até alguém decidir. O desenho
   não diz se abandonar conta como recuo (100%) ou como queda (metade). Fica para o PR 06/10 e para a mesa.
4. **Decisão aberta nº 7:** a temporada do marco é a gravada na abertura da subida (herdada do PR 02).

## O que falta para outros PRs

- **Título e troféu (PR 11):** o jogo não tem um caminho para conceder título de fora das conquistas derivadas
  (`profiles.ACHIEVEMENTS`, calculadas de métricas). Também não tem troféu de casa. Não inventei um sistema novo.
  O direito fica no marco liquidado (`torre_marcos.direitos`), e o PR 11 precisa de uma destas duas coisas:
  - (a) uma conquista derivada que leia `torre_marcos` (por exemplo, `torre_vigia_10`), para o título entrar na
    vitrine/perfil pelo caminho de hoje;
  - (b) uma vitrine própria da Torre.
- **PR 06 (queda):** chama `torre_marcos.abertos` → escolhe a metade → `torre_marcos.liquidar(..., perder=[...])`.
- Não há item da Torre no `docs/mapa-do-que-falta.md`, então não há `[x]` para marcar.

## Divergências e observações

- Não há divergência entre desenho e checklist no momento da liquidação (veja a leitura 1).
- Desenho × catálogo nos andares de marco (10/20/30 no texto geral × a cada 5 no piloto): segui o catálogo/lote
  aprovado (leitura 3).
- O alcance é chamado em 3 pontos do motor (vitória, abrir andar, encerrar), e não só na vitória. É de propósito,
  para recuperar uma queda do processo entre gravar a vitória e registrar o marco.
- Observação de passagem, fora desta frente: o lote piloto (linha 67) diz "PE regenera 1 por andar vencido" e
  "mochila travada". O PR 04 deixou os dois nomeados como não implementados (itens 4 e 5 do RESUMO dele), e
  continuam assim.
- Não fiz teste de mutação nesta frente.

## Verificação (refeita em 22/12/2026, depois do restart do ambiente)

Ambiente: `../venv-verif/bin` no PATH. PostgreSQL 16 descartável (pgserver, cluster UTF8) em
`RPG_TEST_POSTGRES_URL`, então os casos PG **rodaram** (0 pulados em todos os conjuntos).

- `pytest tests/test_torre_marcos.py`: **25 verdes** (12 casos × SQLite e PG + 1 do motor). Cobrem:
  - os valores do catálogo piloto: 25/50/75/100 = 250;
  - o alcance uma vez só: repetir a subida não duplica;
  - Solo × Grupo no mesmo marco: um alcance e um pagamento;
  - a mesa de 8 paga o mesmo que o solo (75 ao chegar ao 10), sem multiplicador;
  - liquidar de novo não paga de novo, e o herói de pé não liquida;
  - **chamada dupla simultânea** (duas conexões, com barreira): paga uma vez;
  - **queda do processo** (`os._exit` depois do lançamento e antes do commit) seguida de retomada: nada ficou
    gravado, e a retomada paga uma vez;
  - um erro no meio desfaz tudo, inclusive a saída;
  - o alcance perdido numa queda do processo é recuperado;
  - a transição para `perdido` e o bloqueio provisório na temporada;
  - o recuo guarda tudo e recusa perda;
  - os direitos de título e troféu;
  - o motor: a vitória no 5 alcança, e só a saída paga.
- Torre ×4 (`test_torre_catalogo`, `test_torre_store`, `test_torre_motor`, `test_torre_continuidade`): **83
  verdes**.
- Vizinhança (`test_economia`, `test_pagamentos`, `test_pagamentos_cartao`, `test_pagamentos_estorno`,
  `test_pagamentos_mercadopago`): **69 verdes**.
- `ruff check .`: limpo.
- `python scripts/catraca.py`: **exit 0** (54 funções acima de 12, nenhuma nova; mypy do motor com 0 erros).
- A suíte completa não foi rodada: o veredito completo é o CI.
