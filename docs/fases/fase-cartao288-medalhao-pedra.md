# Cartão 288 — o medalhão da Árvore sem o círculo preto extra

Frente Conta 3. Branch `caju/cartao288-medalhao-pedra`, worktree `rpg-conta3-288`, **empilhada** sobre
`caju/cartao287-arvore-larga` (head `5ec98991`). PR em draft com base nessa branch.

## Pedido (Erick, 26/12 ~16:24)

A arte do ícone **já é um círculo com borda de pedra, e essa borda de pedra É a borda da imagem**. O defeito é o
**círculo preto extra que a interface põe em volta** (círculo dentro de círculo). Não é ícone sem fundo nem
transparente.

1. O nó da Árvore mostra o medalhão inteiro, recortado pela borda de pedra da própria arte, sem disco preto, sem anel
   e sem máscara da interface em volta. Vale para a Árvore e para a ficha onde o mesmo nó aparece.
2. Produto: a AMOSTRA para o Erick aprovar (antes/depois em 360×640, 412×892 e 1366×768, 3+ técnicas de Vias
   diferentes) em `~/workspace/orquestracao-claude/provas-cartao288/`. **O PR fica em draft e a mesa só mergeia depois
   do ok do Erick no chat.**

## Diagnóstico

- A arte (`static/img/tecnicas/<id>.webp`, 256×256, RGB) é o medalhão de pedra sobre um quadrado escuro.
- Depois do cartão 268 o nó recorta a arte no **círculo inscrito do quadrado** (`#arv-recorte-icone`, raio 0,5 da
  largura). A borda de fora da pedra fica bem mais para dentro: medida nas 74 artes da Árvore, raio **0,347 a 0,417**
  (mediana 0,374). Entre a pedra e o recorte sobra um anel do fundo escuro da pintura, ~25% do raio do nó: é o
  "círculo preto extra" em volta do medalhão.
- A carta (pergaminho do nó) tem o mesmo defeito: a `<img>` enche a caixa redonda (`.arv-carta-arte`), também no raio
  0,5.
- Como a pedra varia de 0,35 a 0,42 entre as artes, um raio único não serve: o menor come a pedra das maiores, o
  maior devolve o preto nas menores.

## Plano

- Medir uma vez o raio da borda de fora da pedra de cada arte (queda de brilho no perfil radial, fora das gemas dos
  pontos cardeais) e guardar como **dado** (`static/img/tecnicas/bordas.json`, gerado por
  `scripts/arte/medir_borda_icones.py`). Um teste refaz a medida e exige uma entrada para cada arte da Árvore.
- O servidor manda `iconeBorda` (fração da largura) junto do `icone` de cada nó (`app/arvore_tela.py`).
- Nó (`static/arvore.js`): a borda de pedra passa a ser exatamente a borda do nó (raio `r+4,5`, o mesmo tamanho do
  268). A arte cresce `0,5 / borda` e o recorte é um círculo no raio da pedra; nenhum disco, anel ou máscara a mais.
- Carta: a mesma conta em CSS (`--borda` na caixa): a imagem cresce e a caixa redonda recorta na pedra.
- Sem `iconeBorda` (arte nova ainda não medida) o nó usa o raio de hoje (0,5): nada quebra.

## Checkpoint

- [x] Diagnóstico, medida das 74 artes e plano (este documento)
- [ ] PR em draft na fila (base `caju/cartao287-arvore-larga`)
- [ ] Capturas "antes"
- [ ] Implementação (dado + servidor + nó + carta) e pins
- [ ] Testes focados
- [ ] Capturas "depois" e a amostra montada para o Erick
- [ ] ruff, catraca, `node --test`, vizinhança pytest (fora do tmpfs)
- [ ] Op push+pr atualizada na fila com o head entregue

## Divergências e observações

- (a preencher)
