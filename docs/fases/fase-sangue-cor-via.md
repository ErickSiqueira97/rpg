# Cor da Via Sangue: de rosa claro a rubi

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/sangue-cor-via`, base `main` `6d0bcb9`.
Frente pequena: decisão do Erick em 22/12/2026. No piloto de ícones ilustrados das Vias, o emblema da Sangue saiu em
rubi escuro e foi aprovado. A cor da Via no jogo era rosa claro (`--fixo-rosa`, `#f0a0a4`). Agora ela passa a ser
rubi, para combinar com o emblema.

## Escopo

1. `static/arvore.css`: `--via-sangue` vira rubi da família do `--fixo-carmim`, legível sobre o fundo da Árvore.
2. Usos de `--fixo-rosa` que querem dizer "Sangue" fora do token: ajustar só esses.
3. Pin `?v=` do `arvore.css` (em `arvore.js`) e do `arvore.js` (em `app.js` e `tela-jogo.js`), com teste.
4. Testes focados, ruff e `scripts/catraca.py`.

## Checkpoint

- [x] 1. Token novo: `--via-sangue: color-mix(in srgb, var(--fixo-carmim) 45%, var(--fixo-rosa))` → `#c3656a`.
- [x] 2. Varredura: nenhum outro uso de `--fixo-rosa` quer dizer "Sangue". `arvore.js` não desenha cor (os selos
  herdam `--c` do CSS). `--via-culinaria` (rosa + ouro-areia) e a `troca-marca` da `gravura.css` são rosa genérico
  e ficaram como estavam.
- [x] 3. Pins: `arvore.css?v=2` (em `arvore.js`) e `arvore.js?v=3` (em `app.js` e `tela-jogo.js`). Teste novo:
  `tests/test_arvore_cor_sangue.py` (cor, legibilidade e pins).
- [x] 4. Verificação: 224 testes focados (Árvore, cota de estáticos, pin do app.js) passam, ruff limpo, catraca 0.
  O checador da Árvore (`scripts/ux/checar-arvore.mjs`) passa inteiro em 360×640, 412×892 e 1366×768. Na captura
  com filtro na Sangue, o navegador resolve o chip, a bolinha e o rótulo em `rgb(195 101 105)`.

## Divergência do plano: mistura com rosa, não com neve

A sugestão era clarear o carmim com `--fixo-neve`, como nas outras Vias. Conta feita (sRGB, como o `color-mix`):

| Mistura | Cor | Contraste no breu / noite | Matiz | Saturação |
|---|---|---|---|---|
| rosa de antes | `#f0a0a4` | 9,45 / 8,76 | 357° | 0,73 |
| Aura (vizinha) | `#c5625e` | 4,86 / 4,50 | 2° | 0,47 |
| carmim 65% + neve | `#b46968` | 4,75 / 4,40 | 1° | 0,34 |
| carmim 70% + neve | `#ae5e5e` | 4,20 / 3,89 | 0° | 0,33 |
| **carmim 45% + rosa** | **`#c3656a`** | **4,96 / 4,60** | **357°** | **0,44** |

A neve é quente: ela puxa o carmim pro laranja e tira a saturação, e o rubi vira um rosa velho acinzentado. O rosa
tem o mesmo matiz do carmim (357°), então clareia sem desbotar. O resultado tem contraste igual ou maior que o da
Aura, a Via mais fraca hoje.

## Ponto aberto (gate criativo): Sangue e Aura ficaram vizinhas

Um rubi que dá pra ler no fundo escuro cai a 5° da Aura (`#c3656a` contra `#c5625e`). No chip, as duas bolinhas
quase não se distinguem. O nome no chip e os selos continuam diferentes. Se precisar separar mais:
(a) aceitar como está; (b) puxar a Aura pra brasa/laranja (frente própria); (c) um rubi mais escuro, como carmim 60%
+ rosa (`#b45156`, 3,6:1 no noite): serve pra traço e bolinha (≥ 3:1), mas o rótulo fica abaixo de 4,5:1.

## Rebase na main (comboio de 22/12)

- Rebase em `a47e55f` (#424). A main já tinha subido os pins da Árvore (#418: `arvore.js?v=4`, `arvore.css?v=3`),
  então os pins desta frente seguem a sequência: `arvore.css?v=4` (em `arvore.js`) e `arvore.js?v=5` (em `app.js`
  e `tela-jogo.js`); o teste dos pins acompanha. A cor (`#c3656a`, carmim 45% + rosa) ficou intacta.
- Verificação pós-rebase: 254 testes focados (Árvore, cota de estáticos, pin do app.js, tela de jogo, entrega da
  mesa) passam, ruff limpo, catraca exit 0.
- Como no PR original, o pin do `app.js` no `index.html` e o de `tela-jogo.js` não sobem nesta frente.
