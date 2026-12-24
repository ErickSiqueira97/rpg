# Fase — Foto do herói dentro da carta da vitrine (cartão 143)

Origem: QA do Erick, 24/12/2026 13:53–13:54 (folha do jogador aberta pelos Rankings). Brief:
`brief-vitrine-foto-heroi.md` (mesa). Branch `caju/vitrine-foto-heroi`, base `b22bf7da`.

## Plano

1. `rankings.js::corpoPerfil` passa o herói (nome, nível, foto, raça, corpo) para a prévia da moldura.
2. `cosmeticos.js::previa(encaixe, visual, heroi)` — terceiro argumento opcional; sem ele (Loja, Coleção) nada muda.
3. `retrato.js` ganha `cartaDoHeroi(retrato, ctx)`: foto → gravura da raça → **capuz** (silhueta neutra em SVG de código).
   O `estudo()` não entra nesse caminho; os outros usos dele ficam como estão.
4. API: `heroiPrincipal` passa a levar `nivel` (o `valor` da linha do ranking de nível, já gravada) — o numeral da carta.
5. Provas: prints 360×640 e 412×892 (com foto: própria e de outro; sem foto), checadores dos Rankings, testes focados.

## Checkpoint

- [x] 0. Brief lido, diagnóstico conferido no código.
- [x] 1. Código (retrato.js, cosmeticos.js, rankings.js, app/rankings.py) — commits `f331101d`, `2e3e0a65`, `d4d1b2bb`.
      (Retomada: a sessão anterior morreu com o código sem commit; conferido e commitado como estava.)
- [x] 2. Teste JS da carta do herói (5 casos, inclui gravura que não carrega → capuz) + `nivel` no teste do perfil — `80d4ca69`, `d4d1b2bb`.
- [x] 3. Prints e checadores: `checar-rankings.mjs` 195 OK / 0 FALHA; prints 360×640, 412×892 e 1366×768 com foto
      (outro e próprio), sem foto com gravura e sem foto com capuz — fora do repositório, em `../vitrine-provas/`.
      Testes focados (5 arquivos Python, 4 JS) verdes; `ruff` e `catraca` limpos.
- [x] 4. RESUMO.md no worktree (fora dos commits).

## Achados registrados (sem corrigir — fora do escopo)

- O dado da vitrine ("Pedra Rúnica") fica por cima do canto da carta no celular e no desktop: a carta tem 176 px
  e a coluna do `.rk-exibidos` (`minmax(5.5rem, 1fr)`) tem 89–105 px. Já era assim antes (a prévia da Loja mede os
  mesmos 176 px); não vem desta frente.
