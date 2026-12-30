# Cartão 318: tela da missão dividida pelo tempo (Cena · Missão · Diário)

Base: `main` `52c2222a` (#736). Branch `caju/cartao318-tela-tempo`. Conta 3. Sem merge.

Desenho fechado pelo Erick (playtest de 29/12; aceite = print das 18:01, combate com o Guardião do Segundo Fundo):

- **Cena (principal) = presente:** narração dona da tela + UMA linha de direção (Objetivo · Falta) + em combate a faixa
  do alvo (nome/PV/Def) e o PE com Ação/Bônus/Reação.
- **Missão = futuro:** mapa + o que dá pra fazer (caminhos, escolhas, decisões), 3–4 visíveis e o resto rola.
- **Diário = passado:** pistas, marcos e fatos consumados (o cartão 319 é o dono do Diário; aqui só entra o que sai da
  principal).
- Saem da principal: a caixa "Nova pista", a caixa "Falta:" separada, a caixa ◆ do evento de PV (repete o PV da faixa
  do alvo) e a linha divisória acima das caixas. Pista e evento aparecem uma vez na cena e moram no Diário.
- Substitui a pergunta do #714 (cartão 307) onde houver conflito.

## Checkpoint

- [x] Doc da fase + PR #738 (draft) — `647289e0`.
- [x] Antes medido nas 3 réguas (missão longa e combate) num servidor da main `52c2222a` (worktree à parte, porta
  8794); prints e JSON em `~/workspace/orquestracao-claude/318-tmp/prints/antes-*` (fora do tmpfs).
- [x] Cena: linha única de direção (a primeira frase do que falta — decisão final ou dica do marco — ou o objetivo),
  também em combate; o aviso do desfecho acima do campo virou essa linha (fica só para leitor de tela) — `09394693`.
- [x] Cena: o lance não repete Vida (HUD), PV do inimigo (faixa do alvo), PE em combate (linha do PE) nem a dica (linha
  de direção); consequências em linhas planas, sem caixa; sai a linha por cima da ação no celular — `09394693`.
- [x] Missão: `#atalhos` no alto do painel ("O que fazer agora"), uma coluna, 3 a 4 à vista e o resto rola; escolher
  fecha a folha no celular — `64250ed0`.
- [x] Diário: já recebe as pistas ("Pistas achadas") e os marcos ("Objetivos da história"); nada a mudar aqui (o 319
  é o dono do Diário).
- [x] Depois medido nas 3 réguas (missão longa e combate) — `../318-tmp/prints/depois-*`.
- [ ] Checadores de tela afetados ajustados ao desenho novo + rodados.
- [ ] Testes focados + vizinhança, ruff, catraca, stylelint, peso.
- [ ] Push + CI do head + resultado em `conta3-318-resultado.md`.

## Medidas (área da narração = do que fica preso acima até a ação, % da altura útil abaixo do HUD)

| cena | 360×640 | 412×892 | 1366×768 |
|---|---|---|---|
| combate (print do Erick) | 242 px 41% → 344 px **59%** | 398 px 48% → 588 px **71%** | 456 px 65% → 538 px **77%** |
| missão longa | 218 px 37% → 435 px **74%** | 462 px 56% → 679 px **82%** | 439 px 63% → 605 px **86%** |

Caixas no lance em combate: 3 (Nova pista, Falta, PV do Guardião) → 1 linha plana (Nova pista). Escolhas na tela
principal: 4–6 → 0 (todas no painel Missão). Vazamento horizontal: 0 nas 3 réguas.

## Notas

- Sonda: `318-tmp/sonda.mjs` (conta nova por régua; o combate é o turno do print: golpe acerta o Guardião 90 → 72,
  pista nova e dica do que falta; a longa tem 4 lances, objetivo comprido, 2 escolhas, 3 "Ir:" e 1 "Seguir").
- Mesa em grupo fora: segue com as escolhas na bandeja dela (frente própria se o Erick quiser o mesmo desenho lá).
