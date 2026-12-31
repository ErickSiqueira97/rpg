# Fase — Cartão 380 · Auditoria 108 · F7 Tokens (R72, R73)

Branch `caju/cartao380-tokens` · Conta 2 · base `0ce07663`.
Fonte: `auditoria-108-rodada-nova-30-12.md` (R72, R73; linha F7 da tabela de frentes).

## Escopo

- **R72 `hud-missao.css`**: 13 cores em hex cru que são os valores do tema escuro de `--tinta`
  (`#ecdfc4`), `--tinta-suave` (`#d4bb98`), `--carmim` (`#e07a7f`) e `--ouro` (`#cfa94a`).
  A faixa do HUD é escura fixa (`--fixo-noite`) nos dois temas, então `var(--tinta)` direto
  inverteria no tema claro. Correção: a raiz da faixa (`.hud-missao`) e o retrato do NPC
  (fundo `--fixo-couro`) redeclaram esses 4 tokens com o valor do tema escuro (precedente:
  `rankings.css:8`), e as regras passam a usar `var(--token)`. Pixel igual nos dois temas.
- **R72 pílulas**: `border-radius: 999px` (alça do menu, `hud-missao.css`) e `99px` (alça da
  folha, `tecnicas.css`) → `var(--raio)`. Em caixa mais baixa que 16 px o navegador reduz o raio
  à metade da altura: o desenho não muda. Sai a exceção `99px` do registro do `tecnicas.css`.
- **R72 `#4e3620`** em `tecnicas.css` (cadeado): é `--tinta-suave` do tema claro; ver nota abaixo.
- **R72 `font-size: 9px`** (`arvore.css`, letra da insígnia H/K/… do nó) → `var(--fs-xs)`,
  com o disco da insígnia acompanhando (só CSS; `arvore.js` fica de fora — é JS e é vizinho
  das frentes 202/343).
- **R73** mola que passa do ponto `cubic-bezier(.2, 1.4, .4, 1)` em `gravura.css` e
  `mesa/mesa.css` → saída suave sem overshoot.

Fora: R29 (desenho dos ícones = cartão 75), qualquer JS.

## Checkpoint

- [x] Branch no remoto com este documento. **PR não aberto**: o conector do GitHub negou a permissão
      de `create_pull_request` nesta sessão. Título e corpo prontos abaixo.
- [x] hud-missao.css: tokens no lugar do hex (13 → 0 hex cru nas regras)
- [x] pílulas → --raio (hud-missao, tecnicas); exceções `99px` e `#4e3620` saíram do registro do tecnicas
- [x] cadeado do tecnicas: `#4e3620` → `var(--tinta-suave)` redeclarada no `.tec-cadeado` (papel claro fixo)
- [x] 9px da Árvore → `var(--fs-xs)`, disco ×4/3 e letra 1 abaixo (só CSS)
- [x] R73 mola: `cubic-bezier(.2, 1.4, .4, 1)` → `cubic-bezier(.2, 1, .4, 1)` (gravura.css, mesa/mesa.css)
- [x] gates: ruff ok; catraca ok; trava anti-IA (hud-missao 25→11, tecnicas 2→0, arvore 29→28, gravura e
      mesa iguais, nenhum piorou); pytest da área 124 passed; JS 647/647
- [x] relatório em comentarios/

## Notas

- `tests/test_hud_missao.py` fixava o hex cru (`#cfa94a`, `#e07a7f`). Passou a fixar o token na regra **e** o
  valor que o token guarda (na declaração do HUD e no styles.css), e proíbe hex cru fora da declaração:
  é mais estrito que antes, não mais frouxo.
- Prova (fora do repositório, `orquestracao-claude/380-tmp/`): `prova.txt` compara o estilo calculado
  base × ramo de 15 elementos do HUD/cadeado nos temas claro e escuro: todos IGUAIS. Só o raio declarado das
  duas alças muda (999px/99px → 8px); com 5 px e 4,5 px de altura o navegador reduz os dois à metade da
  altura, mesmo desenho. `insignia-antes-depois.png`: insígnia H/K/… antes (cima) e depois (baixo).
- Divergência do plano: nenhuma. Ficaram de fora de propósito os 11 achados restantes do hud-missao.css
  (`50%` do retrato, `calc(-1 * var(--respiro))`, `1.25rem`, `0.9375rem`, `1.3rem`): não são R72 e mexer
  neles é mudança de medida, outra frente.

## PR (pronto para abrir)

Título: `Cartão 380 — Auditoria 108 · F7 Tokens (R72, R73)`

Corpo: o resumo de Escopo + Checkpoint + Notas acima.
