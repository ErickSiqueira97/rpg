# Fase — Varredura Visual, cartão 193: Mochila no celular baixo (360×640) sem "Ampliar" escrito e sem os nomes dos espaços

**Achado:** seção "Ficha 360" de `varredura-visual-resultado.md`. No 360×640 o botão "Ampliar"
do boneco aparecia como uma caixa larga só com o glifo ⤢, e os 9 espaços do boneco (Cabeça,
Manto, Peito…) ficavam sem nome escrito. No 412×892 tudo aparece.

## Causa (provada na varredura, conferida na base `c5be3000`)

A faixa `@media (max-width: 40rem) and (max-height: 45rem)` dispara no 360×640 e não no
412×892 (55,75rem de altura). Nela:
- `ux.css` põe o `.inv-ampliar` com largura/altura de botão e `font-size: 0`; o `gravura.css`
  pensava num botão quadrado no canto com o glifo ⤢ (`::before`). O `ux.css` vence em tamanho
  e posição: sobra uma caixa da largura do retrato, sem a palavra.
- `gravura.css` esconde `.inv-espaco-rotulo` com o padrão sr-only (clip 1 px) na mesma faixa.

## Correção (só `static/ux.css`, na mesma faixa)

- `.inv-ampliar`: `font-size: var(--fs-min)` (13 px, igual ao 412) mantendo largura/altura de
  botão; `::before { content: none }` tira o glifo.
- `.inv-espaco-rotulo`: volta ao fluxo (`position: static; width/height: auto; clip: auto;
  white-space: normal`) e reaproveita a régua de cima (até 2 linhas, `max-height: 2.2em`).
- Pin `ux.css?v=28 → 30` nos 4 HTML (só a linha do pin; o 179 usa o v29).

## Medidas (Mochila, `varredura-193-tmp/{antes,depois}`)

| régua | "Ampliar" (fonte) | rótulos visíveis | altura dos espaços | palco |
|---|---|---|---|---|
| 360×640 antes | 0 px (só ⤢) | 0/9 | 69 | 232 |
| 360×640 depois | 13 px "Ampliar" | 9/9, nenhum cortado | 76 (todos iguais) | 255 |
| 412×892 antes = depois | 13 px | 9/9 | 77 | 258 |
| 1366×768 antes = depois | 14 px | 9/9 | 83 | 482 |

"Ampliar" não cobre o retrato em nenhuma régua; largura da página = viewport; 0 erro de JS.
"Espada curta" quebra em 2 linhas no 360 (cabe na régua de 2 linhas).

## Checkpoints

- [x] Branch `caju/varredura-ficha-360` rebaseada sobre a main `c5be3000`.
- [x] Medida do ANTES (360/412/1366) com o `ux.css` da main.
- [x] Correção em `static/ux.css` + pin v30.
- [x] Medida do DEPOIS + prints (Mochila, boneco, Ficha).
- [x] Gates: pytest focado 141 arquivos (tela, inventário, ux.css) 2096 passed / 44 skipped; JS 418/418;
      stylelint de tokens 118 → 118; trava anti-IA `ux.css` 0 → 0. `checar-d2` (fora do CI) quebra
      na etapa do lobby (seletor velho, linha 79), antes da Mochila — as checagens de Mochila dele
      (Ampliar × retrato, espaços iguais) estão na medida acima.
- [x] Relatório + op `push+pr` na fila.
