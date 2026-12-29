# Fase — Varredura Visual, cartão 180: o chip "Sombras" do Bestiário na fileira

**Achado:** nº 3 do dono na Varredura Visual (`varredura-visual-resultado.md`, seção 1.3).
O "Sombras" nascia fora do segmentado das vistas, como `botao-contorno` solto, e destoa da
fileira: componente, fundo, posição e estado ligado diferentes das vistas.

## Causa (provada, medida no servidor falso)

`static/bestiario.js` criava as vistas (Seção/Mundo/Rank/Tipo) dentro de
`.segmentado.bestiario-vistas` e o "Sombras" fora dele, como
`button.botao-contorno.bestiario-so-sombras`. "Sombras" é filtro liga/desliga
(`soSombras`, filtra `c.sombra`), não vista. Em `static/ux.css` o estado ligado era um
remendo (`box-shadow: inset 0 0 0 2px var(--carmim)`) que nem aparecia no estilo computado
final (o `box-shadow` do `.botao-contorno` vencia).

Medidas do ANTES (360×640 / 412×892 / 1366×768, Chromium headless, `/api/bestiario`
simulado com 2 criaturas-sombra):

- 360: "Sombras" caía numa **segunda linha** (topo 430,1 px contra 361,1 px das vistas).
- 412 e desktop: topo deslocado **+6 px** em relação às vistas.
- Fundo bege (`color(srgb 0.8795 0.7776 0.6864)`) e texto carmim — nada a ver com o
  segmentado (transparente/tinta-suave; selecionado em carmim cheio).
- Ligado: o fundo **seguia bege** — o estado ligado não era o padrão do selecionado.

## Correção

Um conjunto só, sem remendo novo:

- `bestiario.js`: o "Sombras" nasce **dentro** do `.segmentado.bestiario-vistas`, depois de
  um separador sutil (`span.bestiario-separador`, fio de 1 px em `--filete`, 36 px de
  altura) que marca a diferença de natureza (liga/desliga × vista) sem quebrar a fileira.
  Ganha `title` de filtro ("Filtro: mostra só as criaturas-sombra"). Sai a classe
  `botao-contorno`; fica `bestiario-so-sombras` como identificação.
- `ux.css` (só o bloco dos filtros do Bestiário): sai o remendo do `box-shadow`; o
  segmentado ocupa a linha (`flex: 1 1 auto; margin: 0` — some a margem própria do
  componente, que desalinhava a fileira) e o separador ganha a sua regra. O estado ligado
  passa a vir da regra que já existe no segmentado (`[aria-pressed="true"]` em carmim
  cheio), idêntico ao da vista selecionada.

## Prova (servidor falso `RPG_LLM_FAKE=1`, Chromium headless)

Prints em `~/workspace/orquestracao-claude/auditoria-141-sprint/prints-extra/`, prefixo
`fix-sombras-`: antes/depois × 360/412/desktop × desligado/ligado, tela cheia e recorte da
fileira (24 arquivos). Medidas do DEPOIS, nas três réguas:

- Os 5 botões com o **mesmo pai** (`segmentado bestiario-vistas`), o **mesmo topo** (um
  valor só por régua) e a **mesma altura** (44 px).
- Desligado: fundo transparente e texto tinta-suave, igual às vistas não selecionadas.
- Ligado: fundo `rgb(140, 28, 34)` (carmim) e texto `rgb(251, 241, 220)`
  (carmim-tinta) — **idêntico** ao da vista selecionada ("Seção").
- O filtro segue funcionando: grade de 6 criaturas cai para as 2 sombras ao ligar.

## Gates

- `pytest tests/test_bestiario.py tests/test_bestiario2.py`: **27 passed**.
- `node --test tests/js/*.test.mjs`: **397/397**.
- Stylelint da casa (`scripts/anti-ia/stylelint-tokens.config.cjs`) em `static/ux.css`:
  **0** (rc 0).
- `ruff check`: limpo. `python scripts/catraca.py`: exit 0 (sem tocar Python; a nota de
  "2 itens melhoraram" é o estado da base, baseline não regravada).
- `node --check static/bestiario.js`: ok.
