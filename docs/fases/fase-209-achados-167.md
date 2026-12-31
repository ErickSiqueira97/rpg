# Fase 209 — achados da frente 167

Cartão 209. Branch `conta2/209-frente167`, base `ssh/main` `f7333ffb`. Fonte: `cartao167-resultado.md`,
"O que falta" item 4 — três falhas anteriores à 167 nos checadores da Árvore.

## Os três itens, medidos na main

Servidor local falso, checadores em cópias fora do repo só com a espera em 45 s (máquina com carga ~20;
nenhuma asserção mudada).

| Item da 167 | Na main `f7333ffb` | Situação |
| --- | --- | --- |
| "Usar · grátis" invisível na missão (`checar-arvore.mjs`) | OK em 360×640, 412×892 e 1366×768 | já resolvido na main |
| Timeout do botão Técnicas da missão (`checar-arvore-responsiva.mjs`) | o checador passa pela missão em todas as vistas, sem timeout | já resolvido na main |
| Aviso do herói sem Via fora da vista (`checar-arvore-sem-via.mjs`) | 1366×768 OK; 640×360 FALHA ("descoberto": false) | **corrida do checador**, corrigida aqui |

## Causa do aviso fora da vista

O checador esperava só o cartão do herói (`#personagens .card-personagem`), que existe antes de o lobby
aparecer. Sob carga, ele tocava em Técnicas com o `#lobby` ainda `hidden`: a Árvore não abria em tela cheia
(o painel não estava à vista), montava embutida, e a montagem chamava `rpgAbrirTelaHeroi`, que rola a página para o
topo (cartão 198). Em 640×360 o aviso ficava em y=264–323, atrás da barra de navegação de baixo.
Com o lobby à vista antes do toque, a Árvore abre em tela cheia (`position: fixed`) e o aviso fica em y=52, inteiro.
Um jogador não consegue tocar numa aba de um lobby escondido: não é defeito da tela.

## Passos

- [x] Medir os três itens na main.
- [x] `scripts/ux/checar-arvore-sem-via.mjs`: espera o cartão do herói **e** o lobby à vista (condição que só a
  tela pronta desenha). Nenhuma asserção mudou.
- [x] Prova: sem Via 25 OK / 1 FALHA → 26 OK / 0 ("Tudo certo").
- [x] Gates: ruff ok, catraca ok (sem Python tocado).

## Achado novo (fora deste cartão, para a mesa)

Os emblemas WebP das 10 Vias não terminam de carregar no Chromium headless: o `<image>` fica com
`data-emblema="carregando"` (o `load` nunca dispara) e a teia mostra a gravura de reserva. O servidor entrega o
arquivo certo (`200`, `image/webp`, 256×256). São as 15 falhas atuais do `checar-arvore-responsiva.mjs`
(emblemas 0/10 e "peso servido 0 × WebP"). Conferir no celular/produção antes de abrir frente: pode ser só do
headless. À parte, o `checar-arvore.mjs` cai no bloco `respec` (`#tecnicas-hub .arv-refazer` sem caixa, TypeError),
depois de 93 OK; causa não investigada.
