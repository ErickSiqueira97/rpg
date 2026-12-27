# Cartão 287 (ajuste) — os ícones da Árvore voltam a ficar próximos

Frente Sasa. Branch `caju/cartao287-ajuste-espacamento`, worktree `rpg-287-arvore`. Log: `sasa-287-ajuste.log`.

## Pedido (Erick jogando, 27/12 02:18)

O #637 esticou a teia pela proporção do palco: em tela larga o `x` de mundo dos nós era multiplicado por até 2,2 e os
ícones ficaram **distantes** uns dos outros. O Erick reprovou. O que ele queria era o espaçamento entre as habilidades
no ponto certo, e o defeito que ele de fato apontou era a borda preta da imagem (cartão 288, PR #645, outra frente).

1. A distância entre nós ligados volta à de antes do #637 (nada de elipse afastando vizinhos).
2. Prints nas 3 réguas (360×640, 412×892, 1366×768): em pé igual; em tela larga, a teia sem espalhar os vizinhos.
3. Testes focados + JS + `ruff check` + `python scripts/catraca.py` fora do tmpfs; peso da 1ª tela medido.

## Plano

- `static/arvore.js`: sai o fator `esticar` (nós, anéis em elipse, portões, rótulos, `zoomMin`, redesenho no giro).
  Os nós voltam ao `x` do servidor em qualquer régua; os anéis voltam a círculos. É o `arvore.js` de antes do #637.
- O palco continua cobrindo a tela inteira (isso já era assim antes do #637; o preto lateral vem do fundo do palco,
  não de uma caixa). Uma teia redonda não enche uma tela 16:9 sem afastar vizinhos ou cortar em cima e embaixo: o
  jogador aproxima com o zoom, como antes.
- Pin `arvore.js?v=9` → `v=10` (não volta a `v=8`: quem já baixou a `v=9` esticada tem cache de um ano dela).
- `tests/js/arvore-larga.test.mjs` passa a provar o contrário do #637: em tela larga os nós ficam no `x` do servidor,
  os anéis são círculos e o espaço entre vizinhos é o mesmo do celular em pé.
- `scripts/ux/checar-arvore-larga.mjs`: mesma régua, critério novo (nós idênticos ao servidor em todas as réguas).

## Checkpoint

- [x] Branch sobre a main `12983788` e este documento
- [ ] PR aberto
- [ ] `arvore.js` sem o esticar + pin `v=10`
- [ ] Teste JS focado reescrito (falha na main, passa aqui)
- [ ] Checador adaptado + prints nas 3 réguas (+ 1920×1080)
- [ ] ruff + catraca + `node --test` + vizinhança pytest (fora do tmpfs)
- [ ] Peso da 1ª tela medido
- [ ] Publicado (push + PR)

## Divergências e observações

- (nenhuma até aqui)
