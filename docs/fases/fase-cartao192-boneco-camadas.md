# Cartão 192 — o boneco do inventário desenha a peça errada do item vestido

Frente: Conta 3 · branch `caju/cartao192-boneco-camadas` · base `1b2580a9`.
Escopo do brief: só o boneco do inventário. Retratos da Árvore e avatar dos Rankings já conferidos, sem mexer.

## Checkpoint

- [x] 1. Reprodução local: herói com a **Azagaia** vestida → o boneco mostra a `base.webp` com a **espada** genérica
  por cima (nenhuma camada da Azagaia). Mochila, 412×892.
- [x] 2. Causa: `static/inventario.js` (`bonecoDePe`) liga a peça do espaço (`poses.espacos`: arma → `espada`,
  cabeça → `elmo`) a **qualquer** item daquele espaço. Haste, machado e cajado viram espada; capuz, chapéu, mitra
  e óculos viram elmo. A arte do boneco só tem essas peças, e o item vestido nunca aparecia com a própria cara.
- [x] 3. Correção: a peça vale só para o item que ela desenha (arma com `genero: espadas`, ou sem gênero;
  cabeça sem `forma` ou `elmo_fechado`). O item sem peça própria aparece pela **gravura dele**, no ponto do corpo
  (âncora do `poses.json`), num medalhão maior (18%) que o ícone de mãos e acessório (10%).
- [x] 4. Testes JS: 4 novos em `tests/js/inventario-boneco.test.mjs` (Azagaia nos dois corpos, espada sem
  ícone, capuz × elmo fechado, prévia de haste). Suíte JS 660/660.
- [ ] 5. Gates Python (peso da primeira tela, testes que pinam o CSS, catraca) e PR
- [ ] 6. Relatório em `comentarios/192-conta3-*.md`

## Divergências

- Uma **peça desenhada** para haste, machado, cajado e para cada tipo de chapéu é arte nova e vai para o lote de
  arte do Erick (decisão dele). Até lá, a gravura do próprio item no medalhão ocupa o lugar da espada errada.
- Manto (`faixa`, `pele`), pés (`sandalias`) e escudo (`brasao`) seguem com a peça única. A diferença é pequena
  (sandália desenhada como bota). Fica anotado para o mesmo lote de arte.
