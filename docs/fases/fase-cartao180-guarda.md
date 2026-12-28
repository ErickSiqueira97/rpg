# Fase — cartão 180 (de novo no Painel): o "Sombras" do Bestiário na fileira — prova na base e guarda

Frente do RUSH de 26/12 (Sasa, worktree `rpg-bestiario-sombras`, branch `caju/cartao180-bestiario-sombras`,
base `b81485a4`). A op de publicação nunca rodou. **Retomada em 28/12** (Sasa, worktree `sasa-180-wt`,
branch `sasa/cartao180-chip-sombras`, base `origin/main` `4c71ece6`), com os 4 commits trazidos por
cherry-pick.

## Retomada 28/12 na base `4c71ece6`

- [x] `static/bestiario.js` sem mudança desde o #592. O `ux.css` mudou, mas não nos seletores `segmentado`/`bestiario`.
- [x] Guarda `tests/js/bestiario-filtros.test.mjs`: 3/3 verdes. Com o `bestiario.js` de `87acbda8^`: 0/3.
- [x] `ruff check .` ok · `python scripts/catraca.py` ok (3 itens melhoraram, sem regressão) ·
  `node --test tests/js/*.test.mjs` **525/525** · `pytest tests/test_bestiario.py tests/test_bestiario2.py` **27 passed**
  (rodados no worktree em disco, `TMPDIR` fora do tmpfs).
- [x] Checador `checar-bestiario-filtros.mjs` nas 3 réguas (porta 8794, banco próprio): **45/45 OK, rc 0**.
  Prints: `~/workspace/orquestracao-claude/cartao180-prints/main-4c71ece6/`.
- [x] Push + PR em rascunho (número no HANDOFF do worktree). Não mergear.

## Divergência do plano (nomeada)

O pedido era diagnosticar e corrigir o "Sombras" fora da fileira de filtros. **Na base atual o defeito
não existe mais**: o cartão 180 já foi entregue no PR #592 (`87acbda8`, mergeado em 25/12 21:38,
documento `docs/fases/fase-varredura-sombras.md`). O cartão voltou ao Painel sem que o código tenha
regredido. Por isso esta frente **não mexe em `bestiario.js` nem em `ux.css`**. Ela entrega a prova
medida na base e a guarda que o #592 não deixou (o PR não trouxe teste: o único teste da tela só
procura a palavra `"Sombras"` no arquivo).

## Checkpoint

- [x] 1. Diagnóstico com evidência na base `b81485a4` (abaixo).
- [x] 2. Guarda no CI: `tests/js/bestiario-filtros.test.mjs` — 3/3 verdes na base; contra o `bestiario.js` de antes do #592 (`87acbda8^`) os 3 ficam vermelhos ("nada solto fora do segmentado").
- [x] 3. Checador da casa nas 3 réguas: `scripts/ux/checar-bestiario-filtros.mjs` — 45/45 OK na base (rc 0); com o `bestiario.js` de antes do #592 servido, rc 1 com 15 FALHAs (pai, corte, fundo ligado).
- [x] 4. Gates: `node --test tests/js/*.test.mjs` **473/473**; `pytest tests/test_bestiario.py
  tests/test_bestiario2.py` **27 passed**; `node --check` do checador ok; trava anti-IA
  (`trava_padrao.py --base b81485a4 --listar`): 0 CSS e 0 texto do Vale mudados (`precisa=false`).
  Sem Python, CSS ou arquivo da primeira tela tocados: ruff, catraca, stylelint e o peso da primeira
  tela não se aplicam (nada servido ao jogador mudou).
- [x] 5. Op `push-pr-cartao180-guarda` na fila (`fila-publicacao.json`) e resultado em
  `~/workspace/orquestracao-claude/cartao180-resultado.md`. **Não mergear pela sessão.**

Nota de ambiente: os `checar-*.mjs` importam `playwright-core` pela pasta do script; nesta máquina o
checador rodou como cópia idêntica (`cmp`) dentro de `playtest-518-tools/` e com
`CHROME=~/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome` (não há `/usr/bin/google-chrome`).

## 1. Diagnóstico (base `b81485a4`)

Onde a fileira nasce: `static/bestiario.js`, função `barra(b)` (linhas 123–144). As vistas
Seção/Mundo/Rank/Tipo e o "Sombras" (depois do `span.bestiario-separador`) vão no **mesmo**
`div.segmentado.bestiario-vistas`. Estilo: `static/ux.css` 2677–2682 (`.bestiario-filtros`, segmentado
com `flex: 1 1 auto; margin: 0`, separador de 1 px) e o componente `.segmentado` em 1791–1797/1860
(`flex-wrap: nowrap`, estado ligado pelo `[aria-pressed="true"]`).

Medido no servidor falso (`RPG_LLM_FAKE=1`, porta 8781, banco próprio, Chromium do Playwright,
`/api/bestiario` real com 2 criaturas marcadas `sombra`), desligado e ligado:

| régua | topo dos 5 botões | altura | pai do "Sombras" | segmentado (cliente/rolagem) | "Sombras" inteiro na linha | fundo ligado |
|---|---|---|---|---|---|---|
| 360×640 | um valor só (361,1) | 44 | `segmentado bestiario-vistas` | 326/326 | sim (268,1–339) | `rgb(140, 28, 34)` |
| 412×892 | um valor só (361,1) | 44 | `segmentado bestiario-vistas` | 378/378 | sim (309,7–391) | `rgb(140, 28, 34)` |
| 1366×768 | um valor só (374,1 / 387,3*) | 44 | `segmentado bestiario-vistas` | 596/596 | sim (850,1–977) | `rgb(140, 28, 34)` |

\* No computador o diálogo do perfil se centraliza de novo quando a grade cai de 16 para 2 cartas.
A fileira inteira desce junto; dentro dela continua um topo só.

O filtro funciona: a grade cai de 16 para 2 cartas ao ligar. Desligado, o fundo é transparente, igual às
vistas não selecionadas. Ligado, é o mesmo carmim da vista selecionada. Nenhuma régua rola para o lado
nem tem erro de página. Prints: `~/workspace/orquestracao-claude/cartao180-prints/`
(`base-<régua>-<desligado|ligado>[-fileira].png` e `base-medidas.json`).

## 2–3. Guarda

- `tests/js/bestiario-filtros.test.mjs` (roda no `node --test` do CI): monta `bestiario.js` no
  `dom-minimo`, com `/api/bestiario` falso, e trava a estrutura do cartão 180. A `.bestiario-filtros` tem
  um filho só, o segmentado. Dentro dele vêm, nesta ordem, Seção, Mundo, Rank, Tipo, o separador e
  Sombras. O "Sombras" não usa `botao-contorno` e alterna `aria-pressed`. Ligado, só ficam as
  criaturas-sombra.
- `scripts/ux/checar-bestiario-filtros.mjs` (manual, no molde dos `checar-*`): mede no Chrome as 3
  réguas da casa. Os 5 botões precisam ter o mesmo pai, um topo só, uma altura só, nada cortado e
  ninguém rolando para o lado. Ligado, o fundo do "Sombras" precisa ser igual ao da vista selecionada.
  Sai com código 1 se algo falhar.
