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
- Pin `arvore.js?v=9` → `v=11` (não volta a `v=8`: quem já baixou a `v=9` esticada tem cache de um ano dela).
- `tests/js/arvore-larga.test.mjs` passa a provar o contrário do #637: em tela larga os nós ficam no `x` do servidor,
  os anéis são círculos e o espaço entre vizinhos é o mesmo do celular em pé.
- `scripts/ux/checar-arvore-larga.mjs`: mesma régua, critério novo (nós idênticos ao servidor em todas as réguas).

## Checkpoint

- [x] Branch sobre a main `12983788` e este documento
- [x] Branch publicada por SSH; PR: conector GitHub sem permissão nesta sessão → op `push-pr-cartao287-ajuste-espacamento` na fila de publicação
- [x] `arvore.js` sem o esticar (byte a byte igual ao de antes do #637, `456160f5`) + pin `v=11` (ver divergências)
- [x] Teste JS focado reescrito: na main 0/2, aqui 2/2
- [x] Checador adaptado + prints nas 3 réguas (+ 640×360 e 1920×1080): correção TUDO OK, main 10 FALHAS
- [x] ruff ok + catraca exit 0 + `node --test` 480/480 + vizinhança pytest 513 passed (21 arquivos, fora do tmpfs)
- [x] Peso da 1ª tela: merge com a main `9536ecdf` = 245.702 B (teto 245.760, folga 58 B; +3 B da troca do pin)
- [x] Push por SSH; abertura do PR registrada na fila (`push-pr-cartao287-ajuste-espacamento`)

## Resultado (checar-arvore-larga, servidor próprio, contas semeadas novas)

| Régua | Vizinho mais próximo (média, mundo): main | Correção | Anéis (largura/altura na tela): main → correção |
|---|---|---|---|
| 360×640 | 121,4 | 121,4 | 1,00 → 1,00 |
| 412×892 | 121,4 | 121,4 | 1,00 → 1,00 |
| 640×360 | 175,7 | 121,4 | 2,08 → 1,00 |
| 1366×768 | 167,8 | 121,4 | 1,91 → 1,00 |
| 1920×1080 | 166,0 | 121,4 | 1,87 → 1,00 |

Na vista inicial do 1366×768 a teia já ocupa a largura toda com os ícones próximos; só afastada ao máximo sobram as
laterais. Provas: `~/workspace/orquestracao-claude/provas-cartao287-ajuste/{main,depois}/`.

## Divergências e observações

- **Pin `v=11`, não `v=10`.** O PR #645 (cartão 288, outra frente) também mexe no `arvore.js` (trechos diferentes,
  nenhum do esticar) e sobe o pin para `v=10`. Se os dois usassem `v=10`, o segundo a entrar passaria sem conflito e o
  jogador com a `v=10` do primeiro em cache (um ano) não receberia o JS do segundo. Com `v=11` a linha do pin conflita
  de propósito: quem rebasear por último sobe para o número seguinte.
- **A tela larga não enche na largura.** Uma teia redonda não preenche 16:9 sem afastar vizinhos (o #637) ou cortar em
  cima e embaixo. Ficou como antes do #637: afastada ao máximo, o círculo enche a altura; o palco segue cobrindo a tela
  e o jogador aproxima com o zoom/arraste.
- A catraca avisa que 3 itens melhoraram (vêm da main, não deste PR); não rodei `--gravar` para não misturar frentes.
