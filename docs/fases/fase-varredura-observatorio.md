# Fase — Varredura Visual, cartão 179: vão morto dado→nome nos 6 tabuleiros

**Achado:** nº 1 do dono na Varredura Visual (`varredura-visual-resultado.md`, seção 1.1) —
o Observatório Estelar mostra uma faixa morta entre o dado e o nome, na grade da Loja e na
folha do tabuleiro. É sistêmico nos 6 tabuleiros; o Observatório só expõe porque a cena é lisa.

## Causa (provada na varredura, não redescoberta)

A caixa da prévia escala (`aspect-ratio: 1` na grade; `16/9` com `max-height: 40dvh` na
folha), mas o dado tem teto (`width: min(4rem, 34%)`) e `margin: auto` divide a sobra meio a
meio, com o nome pregado no fim. Vão dado→nome medido na varredura: grade 27/36/68 px,
folha 41/55/74 px (360/412/desktop).

## Correção (só `static/ux.css`, ~linha 1950)

- A prévia vira contêiner de tamanho (`container-type: size`); o dado mede
  `--mesa-dado` % da ALTURA da caixa (`cqh`): 30 na grade, 42 na folha.
- `margin-top: (52 − dado/2) cqh` deixa o dado concêntrico ao anel da mesa (os anéis de
  `mesa.css` moram em 50% 52%); o nome vem logo embaixo (`gap` + `line-height: 1.15`).
- Saem o teto em rem (`min(4rem, 34%)` / `4.5rem`) e o `margin: auto` que dividia a sobra.
- Na grade, a régua de dado da Loja (`dialog.loja … .loja-d20 { width: 4rem }`) é mais
  específica: uma linha repete a régua do tabuleiro com a mesma especificidade.
- Pin `ux.css?v=28 → 29` nos 4 HTML que o referenciam (só a linha do pin).

## Medidas (vão dado→nome, px; os 6 tabuleiros)

| régua | grade antes | grade depois | folha antes | folha depois |
|---|---|---|---|---|
| 360×640 | 18–27 | 6 | 41 | 6 |
| 412×892 | 26–36 | 6 | 56 | 6 |
| 1366×768 | 106 | 6 | 74 | 6 |

Dado: grade 43/52/64 → 43/50/97 px; folha 72/72/72 → 85/97/113 px. Centro do dado:
40–48,6% → 52% (no anel) em todos. Nome dentro da caixa em todos; 0 erro de JS.
ANTES medido na base `00ee40a8` (cópia limpa); DEPOIS remedido no head rebaseado sobre
`c5be3000` (#597 não toca `ux.css`). Medidas e prints: `varredura-179-tmp/run2` (antes) e
`varredura-179-tmp/run3` (depois).

## Checkpoints

- [x] Branch `caju/varredura-observatorio` rebaseada sobre a main `87acbda8`.
- [x] Medida do ANTES nas 3 réguas (grade e folha).
- [x] Correção em `static/ux.css`.
- [x] Medida do DEPOIS + prints.
- [x] Rebase sobre a main `c5be3000` (após o reboot da VM, 26/12) e remedida do DEPOIS.
- [x] Gates: pytest focado 46 arquivos 395 passed + 1 `disk I/O error` do sqlite
      (`test_eventos.py` sozinho: 14 passed); JS 418/418; stylelint de tokens 118 → 118;
      trava anti-IA `ux.css` 0 → 0; pin `?v=29`.
- [x] Relatório + op `push+pr` na fila.
