# Fase: anti-spoiler A4 — Ideias, objetivos e banner (cartão 159)

Fonte: jogada da Sol na auditoria 141 (onda 2, severidade "atrapalha"). Brief A4 e checklist anti-spoiler da Sol
(`briefs-correcao-onda2.md`, `checklist-anti-spoiler.md`). Telas T04/T05/T10.

Reprodução: entrar no Livro-caixa (O livro-caixa do Mercado de Sal), abrir Ideias antes da narração, ler os
objetivos, abrir a Longa Geada.

Régua: nada nomeia personagem, chefe ou solução antes da revelação na cena — nem em Ideias, nem em objetivos, nem em
banner. Depois que a cena revela, Ideias e objetivos voltam a poder nomear.

## Divergências do plano (nomeadas)

- A branch nasceu do `main` local parado no #292; o PR #516, `tests/test_krampus_sem_spoiler.py` e
  `docs/padrao-anti-ia.md` só existem no `origin/main`. A branch não tinha commit próprio: avançou por fast-forward
  até o `origin/main` (#561) antes do primeiro commit.

## Passos (checkpoint vivo)

- [x] 1. Banner da Longa Geada: a pintura do cervo fica guardada antes da revelação (commit 5c1d721c).
- [x] 2. Ideias: a escolha consequente só vira chip depois que a narração apresentou quem ela nomeia (commit 775464fc).
- [x] 3. Objetivos: o `<estado>` do narrador não troca o objetivo por um que nomeie quem/o que ainda está oculto (commit 444bf8eb).
- [x] 4. Objetivos fixos: marcos de chefe que nomeavam o chefe antes da cena ganham texto neutro + revelação (commit cf7e6d11).
- [x] 5. Portão do importador: marco de chefe não nomeia a besta antes da revelação (commit 3f82285e).
- [x] 6. Gates locais no código da correção (head d26ba21b), em 26/12: os 3 que falhavam verdes em serial
  (A03 + `test_investigacao_do_zero.py` inteiro: 5 passed); vizinhança anti-spoiler/escolhas/Livro-caixa (32 arquivos,
  incl. `test_npc_apresentado`, `test_krampus_sem_spoiler`, `test_geada_conclusao`, `test_mapas`, `test_gerar_missao`)
  685 passed / 0 failed; `ruff check` (0.16.9) limpo; `python scripts/catraca.py` exit 0 (mypy 0 erros).
- [x] 7. Correção do CI do #572 (triagem rodada 2: grupo 2 com 3 falhas reais). Causa raiz: o passo 2 prendia também a
  linha "⚖️ Escolha:" do motor a `revelada`, mas é essa linha (no topo do texto da cena, `texto_da_cena`) que apresenta
  quem a pergunta nomeia ("Tico, o aprendiz… mestra Odete"). Era circular: sem um narrador que citasse Tico, a escolha
  do livro-caixa nunca abria (IndexError no A03, `escolhaAberta` None na investigação do zero; item 18 quebrado).
  Agora a linha sai na abertura como na main, e são os chips (`aberta`) que seguem presos até o jogador ler quem
  ela nomeia. Antes de qualquer texto (a tela da missão), nenhum chip nomeia ninguém.

## Divergência da correção (nomeada)

- Os testes do passo 2 em `tests/test_npc_apresentado.py` exigiam `registrar(..., abertura=True) == []`, o que
  contradiz os contratos da main (A03 e investigação do zero). Eles passam a exigir que a linha saia, que o chip
  espere a leitura dela, e (na varredura) que a linha não libere um chip por um nome que só o chip diz.
- Comportamento anterior, igual na main e fora do escopo: a abertura grava `escolhaOferecida = 0` (falsy), então a
  linha pode sair de novo no turno 1.
- Branch 29 commits atrás da main, com conflito em `app/rotas_sagas.py`: PR dirty. A atualização contra a main fica
  com a mesa, no comboio, antes do CI 17/17. Esta sessão não fez rebase nem merge.
