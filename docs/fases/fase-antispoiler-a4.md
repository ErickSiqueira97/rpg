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
- [ ] 6. Gates locais (pytest focado + vizinhança, ruff, catraca) e resumo no worktree.
