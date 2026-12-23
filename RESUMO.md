# RESUMO: Torre Infinita, PR 05 (marcos e pagamento sazonal)

Branch `caju/torre-pr05-marcos`, empilhada no head do PR 04 (`8ec05dc`, com a pilha 01 + 02 + 03 + 04 inteira).
Commits locais, **sem push e sem PR**: a publicação é da mesa. Documento da fase:
`docs/fases/fase-torre-pr05-marcos.md`. Checkpoint: frente concluída.

Commits da frente: `a22d11f` (doc da fase), `65b572c` (`app/torre_marcos.py` + liquidação transacional na store),
`598f443` (motor alcança o marco; testes SQLite e PG), mais o commit deste RESUMO. Depois de um restart do
ambiente, conferi os 3 commits contra o brief e **refiz toda a verificação** (placares abaixo). Nenhuma peça faltava.

## Rebase de 23/12 (sobre o #410 atualizado)

- **Base:** `caju/torre-pr04-continuidade` @ `8591b937` (o PR 04 rebaseado na main `6f5d5d2e`). Feito com
  `git rebase --onto caju/torre-pr04-continuidade 8ec05dc4`: só os 4 commits do PR 05 foram reaplicados. Backup:
  `backup/torre-pr05-pre-rebase-39ababb5`.
- **Conflitos:** só o `RESUMO.md` (o previsto no RESUMO do PR 04). Os dois lados ficaram: este em cima, e o do PR 04
  (com o do #417 dentro) intacto no fim. Código: nenhum conflito. Os 5 arquivos da frente estão byte a byte
  iguais ao `39ababb5`.
- **Verificações:** Torre ×5 (marcos + catálogo, store, motor, continuidade) só com SQLite: 79 verdes e 29 pulados
  (os casos PG: hoje o ambiente não tem PostgreSQL local, e o CI cobre). Vizinhança (economia + 4 de pagamentos):
  69 verdes. `ruff check .`: limpo. `catraca.py`: exit 0 (54 acima de 12, nenhuma nova; mypy do motor 0).
- **O que destrava:** o PR 06 (`caju/torre-pr06-queda-recuo`) sobe com
  `git rebase --onto caju/torre-pr05-marcos 39ababb5 caju/torre-pr06-queda-recuo`.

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

---

<!-- RESUMO anterior, vindo da main f3ee9fca (Bambu A3, #527), preservado sem alteração no replay do PR 05 de 25/12 -->

# RESUMO — Bambu A3: PE dos botões genéricos de técnica (cartão 114)

Branch local `caju/bambu-pe-botoes-genericos` (worktree `rpg-f3-conta2-ux`, conta 2), base `8ec38442` (main).
**Sem push, sem PR, sem merge**: a mesa revisa, publica e faz o playtest. Checkpoint: `docs/fases/fase-bambu-a3-pe-botoes.md`.

Commits:
- `3a2e8e97` testes que reproduzem o defeito (falham sem a correção);
- `5110cb89` a correção (`app/engine/acao_fontes.py`);
- o commit seguinte: este RESUMO e o checkpoint da fase.

## O fio, do botão ao PE

1. **Tela** (`static/app.js:6304-6331`): na luta, o botão de técnica é "Usar técnica" ou "Técnica de <Via>". Ele
   **não cita técnica nenhuma pelo nome**: envia `{ texto: "Uso uma técnica contra o Rato." }` (o texto vem do
   servidor, `app/engine/combate_vivo.py:259`, `opcoes_de_combate`) ou `"Uso uma técnica de Aura contra o Rato."`
   (ramo sem `opcoesCombate`, `static/app.js:6330`). A técnica nomeada do painel Técnicas escreve
   `"Uso Impacto Concentrado contra o Rato."` (`static/tela-jogo.js:29`).
2. **Servidor**: o árbitro (IA, `app/narrator.py` `ARBITER_PROMPT`) classifica o texto em `tipo` (ataque, técnica,
   perícia, salvaguarda, nenhum). Para "uso uma técnica contra o Rato", em plena luta, ele não tem regra que mande
   dizer `tecnica`: ataque, perícia ou técnica saem conforme o dia.
3. **Sanidade da intenção** (`app/engine/resolve.py:571-573` → `_force_risky` → `_sanity_intent`).
4. **Ação principal** (`app/engine/resolve.py` `_acao_principal`): só `tipo == "tecnica"` chega a
   `acao_tecnicas._technique`, que escolhe a técnica do deck (`techniques.escolher`), confere bloqueios, **cobra o PE**
   (`_pagar_tecnica`) e **rola o efeito**. Qualquer outro tipo nunca passa por ali.

## Causa raiz

`app/engine/acao_fontes.py`, `_sanity_intent` (antes da correção, linhas 32-49):

- linha 32: árbitro disse **ataque** e o texto não tem verbo de ataque (`ATTACK_WORDS`: ataco, golpeio...) →
  a intenção vira `nenhum` (`corrigido: ataque_sem_pedido`). "Uso uma técnica contra o Rato" não tem verbo de ataque.
- linha 48: a intenção só é **promovida a técnica** quando o texto **cita uma técnica do deck pelo nome** (`cita_deck`).
  O botão genérico não cita: nunca é promovido.

Resultado: com o árbitro dizendo ataque, a ação cai em `_sem_teste` — "⏳ Sua vez passou sem ataque nem teste", o
inimigo age, **PE intacto e nenhum dano**. Com o árbitro dizendo perícia ou salvaguarda, vira um teste comum
(Investigação, Resistência), também sem PE e sem efeito de técnica. A técnica nomeada escapava porque `cita_deck`
a promovia de qualquer um desses tipos — é exatamente onde os dois caminhos se separam.

Reproduzido antes da correção (herói Kong de `tests/test_bug05_tecnicas.py`, 6 PE, Rato 60 PV, mesmo seed):

| texto | árbitro | PE depois | Rato | o que saiu |
|---|---|---|---|---|
| Uso uma técnica contra o Rato. | ataque | 6 | 60 | "Sua vez passou sem ataque nem teste" |
| Uso uma técnica contra o Rato. | perícia | 6 | 60 | teste de Investigação |
| Uso uma técnica contra o Rato. | salvaguarda | 6 | 60 | Resistência de Essência |
| Uso uma técnica contra o Rato. | nenhum / técnica | 4 | 48 | ✨ Impacto Concentrado, -2 PE |
| Uso Impacto Concentrado contra o Rato. | qualquer um | 4 | 48 | ✨ Impacto Concentrado, -2 PE |

**"Não cobra" e "não aplica" são um defeito só, não dois**: o PE é cobrado dentro de `_technique`, logo antes do
efeito. A ação genérica nunca entra em `_technique`, então as duas metades somem juntas. Quando entra (árbitro dizendo
`tecnica` ou `nenhum` → `_force_risky` força técnica), cobra e fere normalmente — daí o defeito parecer intermitente.

Evidência de que é o mesmo defeito, já visto antes: `static/duelo-tela.js:378` (Fase 1d) — "antes era 'uso uma
técnica', sem nome, e o árbitro lia um teste qualquer". O duelo foi contornado **só na tela** (um atalho por técnica
nomeada); a missão manteve o texto genérico e o motor seguiu sem entender o pedido.

## A correção (e por que é a causa, não sintoma)

`app/engine/acao_fontes.py`: nova regra `PEDIDO_DE_TECNICA` — verbo de uso (uso, lanço, conjuro, solto, aplico,
canalizo) com "técnica", "magia" ou "feitiço" de objeto. Em `_sanity_intent`, o pedido de técnica sem nome passa a
valer como a técnica citada pelo nome: `pede_tecnica = cita_deck or PEDIDO_DE_TECNICA`, e é ele que promove a
intenção a técnica (dos mesmos tipos de antes: nenhum, ataque, perícia, atributo, salvaguarda).

É a causa porque o texto do jogador já pedia a técnica e a sanidade — cuja regra declarada é "o texto do jogador
manda, não o palpite do árbitro" — não lia esse pedido. A correção não mexe na cobrança, no efeito nem no botão: com a
intenção certa, a ação entra no mesmo `_technique` da técnica nomeada e herda a cobrança, os bloqueios (PE
insuficiente, teto de PE por turno, uma técnica de círculo por turno) e o efeito. Vale para todo texto equivalente
digitado à mão, para a missão solo, a saga, a mesa em grupo e o duelo (todos passam por `resolve_action`).

Fica de fora de propósito: a técnica nomeada (sem mudança — `cita_deck` segue igual, `TECNICA_JA_ATIVA` segue só para
a nomeada), "observo a técnica do Rato" (segue Investigação), "falo da técnica dela" (segue social), poção de cura.

## Provas

- `tests/test_bambu_a3_tecnica_generica.py`, 26 casos:
  - botão genérico (texto tirado de `opcoes_de_combate`) cobra 2 PE e fere, com o árbitro em ataque, perícia,
    salvaguarda, nenhum e técnica;
  - o mesmo para "Técnica de <Via>" ("Uso uma técnica de Aura contra o Rato.");
  - técnica nomeada segue cobrando e ferindo nos 5 tipos (sem regressão);
  - PE insuficiente (1 PE, o botão ainda é oferecido porque `pe > 0`): genérica e nomeada recusam igual,
    "PE insuficiente (1/2).", nada gasto, Rato intacto, sem rolagem;
  - unidade de `_sanity_intent` e 4 casos negativos (ataque com punhos, observar/falar da técnica, poção).
- **Antes da correção** (`app/engine/acao_fontes.py` de `HEAD~1` copiado por cima, sem `git stash`):
  **9 failed, 17 passed** — exatamente os casos genéricos com árbitro em ataque/perícia/salvaguarda, os 2 de PE
  insuficiente genéricos (ataque/perícia) e a unidade. **Depois: 26 passed.**
- Vizinhança: 98 arquivos de teste (todo teste que usa `resolve_action`, `_sanity_intent`, `acao_fontes`,
  `intencao`, `opcoes_de_combate`, `_technique` ou `escolher`, mais técnicas, magias, Fase 1d e duelos; fora os de
  navegador e PostgreSQL) — **2046 passed** em 2 min 24 s (`pytest -n 6`).
- `ruff check .` — All checks passed. `python scripts/catraca.py` — saída 0 (complexidade 54 funções acima de 12,
  mypy no motor 0 erros; sem função nova acima do teto).
- Suíte completa: só no CI.

Padrão Anti-IA: correção **só de motor**. Nenhum texto de jogador, CSS ou tela mudou. `docs/mapa-do-que-falta.md` não
tem item deste defeito (o A3 vive no plano do Bambu), então não foi marcado.

## Desvios e defeitos vizinhos (só registrados, não corrigidos)

1. **Genérico só escolhe técnica de modo "ataque"** (`app/techniques.py` `escolher`, `quer = {"ataque"}`): um deck
   só com área ou condição recebe "Nenhuma técnica preparada serve para isso" no botão, que o servidor oferece mesmo
   assim (`opcoes_de_combate` só olha `pe > 0`). Os decks iniciais de todas as Vias têm técnica de ataque (conferido),
   então não é a causa do reteste; aparece em deck montado à mão.
2. **Com a Árvore ligada, o genérico escolhe só do deck** (`escolher` usa `deck(sheet)`, não `citaveis`): o nó aceso
   fora do deck não entra na escolha sem nome. É a fatia restante do A18 ("motor sem deck").
3. **O botão é oferecido com PE abaixo do custo** (`pe > 0`): com 1 PE, o toque gasta a mensagem e recebe "PE
   insuficiente (1/2)." O painel Técnicas já desliga o "Usar" nesse caso (`static/tela-jogo.js:85`); o atalho da luta
   não. Não gasta PE nem a ação da rodada (`_gastar_acao` só gasta com rolagem), mas é um toque morto; se ele conta
   no limite de turnos da missão é assunto do A2 (turno cobrado em falha/bloqueio).
4. **O árbitro não tem regra para técnica sem nome** (`ARBITER_PROMPT`): com a correção o motor não depende mais disso;
   registrar só se a mesa quiser o prompt alinhado.
5. `acao_testes._check` quebra com `KeyError` se o árbitro mandar uma perícia fora de `SKILLS` (ex.:
   "arcanismo") — `_parse_intent` já filtra isso no caminho real; só aparece chamando o motor com intenção crua.
