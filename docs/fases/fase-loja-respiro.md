# Loja — sem linhas redundantes, abas numa linha e respiro

Fonte da verdade do andamento. Branch `caju/loja-respiro`, base `e880623` (main).

## Pedido (QA do Erick, 22/12, 2 prints anotados + esclarecimento das 15:00)

1. Tirar "Comprando para <herói>" de dentro da Loja (o topo da tela já mostra foto + nome do herói).
2. Tirar a linha divisória logo abaixo do cabeçalho da Loja (entre título/saldos e as abas).
3. Alargar o painel no computador até as abas (Visuais … Diamantes) e as sub-abas de Visuais (Tabuleiro … Conjuntos)
   caberem cada uma numa linha só, sem encolher a fonte. No celular o painel já é a tela inteira: não quebrar o que existe.
   Respiro interno um pouco maior nas margens.

Sem mudar comportamento: compras, abas, sub-abas, preços e saldos iguais.

## Onde mora

- `static/loja.js::topo`: monta `p.loja-para` ("Comprando para …"). Só lá.
- `static/index.html`: `#loja-dialog` (cabeçalho, abas, painéis).
- `static/gravura.css` / `static/ux.css` / `static/mesa/mesa.css`: largura do diálogo, cabeçalho, abas, `#mesa-filtros`.

## Plano

1. PR com este documento.
2. Medir hoje nas 3 vistas (prints "antes"): de onde vem a divisória, largura do painel, se as abas/sub-abas quebram.
3. Tirar "Comprando para" (JS + CSS morto) e a divisória.
4. Alargar no desktop até abas e sub-abas caberem numa linha; respiro lateral maior.
5. Prints "depois" nas 3 vistas + checador de painéis + testes focados + ruff (catraca só se tocar Python).

## Andamento

- [ ] 1. PR aberto
- [ ] 2. Medição "antes"
- [ ] 3. "Comprando para" e divisória fora
- [ ] 4. Largura + respiro
- [ ] 5. Provas
