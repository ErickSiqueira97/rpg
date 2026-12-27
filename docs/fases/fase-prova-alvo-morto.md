# Fase: Prova da Guilda — o Boneco não volta como "Alvo" depois da prova de combate

Origem: print do Erick jogando em produção (27/12, 09:59). A narração dizia que a prova de combate já tinha sido
superada, mas a tela seguia com "Alvo Boneco de Aferição — 9/20 PV · Def 12" no topo e oferecia
"Atacar o Boneco de Aferição", "Técnica de Aura" e "Esconder-me".

## Causa raiz

- **Servidor (certo):** `app/engine/prova.py` `depois()` — quando a prova de combate termina sem derrubar o boneco
  (aguentou as 3 rodadas ou caiu de joelhos), o boneco fica `ativo: false` + `recuou: true`, com a vida que sobrou.
  O motor (`app/engine/acao_comum._active_enemy`, `app/story_progresso.enemy_engaged`) não conta quem recuou: sem
  alvo ativo, sem `opcoesCombate`.
- **Tela (o vazamento):** `static/app.js` `inimigosEmCombate()` só descartava quem tinha 0 PV ou `superado`. A regra de
  compatibilidade "ferido = esteve na luta" (para saves antigos sem a marca `ativo`) trazia de volta o boneco ferido e
  inativo. Essa lista alimenta a faixa "Alvo" (`contextoDaCena`), a caixa "Em combate" e as sugestões; sem
  `opcoesCombate` do servidor, as sugestões caíam no ramo genérico Atacar/Técnica/Esconder-me (o print). A mesa
  (`static/grupo-ferramentas.js`) usa a mesma função.
- **Ponto comum:** não é só a Prova. Qualquer inimigo que recua ferido (`combate_vivo.py` na fuga, `mesa_escala.py`)
  vazava do mesmo jeito. O `static/tutorial.js` já usava o critério certo.

## Correção

- `inimigosEmCombate()` passa a descartar `recuou`, igual ao `_active_enemy` do servidor. Uma condição; narração e
  texto da Prova intocados.

## Testes

- `tests/js/prova-alvo-morto.test.mjs`: boneco que recuou ferido ⇒ fora de combate, sem faixa "Alvo", mesa sem
  sugestão contra o boneco; controles com o boneco ainda na luta. Falha nos 3 sem a correção (conferido).
- `tests/test_prova_alvo_morto.py`: o contrato do servidor (resistiu e caiu ⇒ `ativo: false`, `recuou: true`, ferido,
  sem inimigo ativo, sem opções de combate; atacar na etapa da decisão não reativa o boneco).

## Checkpoint

- [x] Causa raiz provada
- [x] Correção + testes de regressão
- [x] `ruff check` + `python scripts/catraca.py` verdes
- [x] JS inteiro (`node --test tests/js/*.test.mjs`): 483/483
- [x] Peso da 1ª tela: 245.742 B (teto 245.760, folga 18 B)
- [x] Vizinhança Python (17 arquivos: Prova, HUD, combate, peso): 171 passed
- [x] Push por SSH (branch `conta3/prova-alvo-morto`)
- [ ] PR em DRAFT contra main: aberto pelo vigia (op `push-pr-prova-alvo-morto` na fila de publicação)

## Fora do escopo (anotado, não mexido)

- `app/memory.py` `_inimigos_de_pe` (contexto do narrador) também ignora `recuou`. O brief proíbe mexer na narração,
  e o narrador já contou certo neste caso.
