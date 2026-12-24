# RESUMO: F4b + F4c — quebra de linha e foco parado (refatoração "sem cara de IA")

Branch local `caju/f4-leitura-foco-contraste` (worktree `rpg-f4-conta2`, conta 2), rebaseada em 24/12 sobre
`16033360` (main, #494). **Sem push e sem PR**: a mesa publica. Checkpoint da fase:
`docs/fases/fase-f4-leitura-foco-contraste.md`. Só CSS: `static/ux.css`, `static/gravura.css`, `static/mapa.css`.

## F4d descartado

O commit de contraste desta branch (`daca4109`, F4d) foi **descartado** no rebase. A versão válida do F4d é a do
**PR #488**; nenhum conteúdo de contraste entra aqui. O nome da branch ainda diz "contraste" por histórico; o escopo é
só F4b + F4c. Backup local do estado antes do rebase: `backup/f4bc-pre-rebase`.

## Commits

| Commit | O quê |
|---|---|
| `8ab3fa99` | F4b: `p, dd, li` sem palavra sozinha na última linha; título da carta equilibrado |
| `e6b5706c` | F4c: foco dos campos por sombra interna (sem mudar borda/margem); nó do mapa destaca pela cor, não pelo negrito |
| `93d01be3` | Checkpoint da fase (passos 1–4) |
| `1778a787` | F4b: propriedade longa `text-wrap-style` em vez do atalho `text-wrap` |
| `0886c070` | Checkpoint depois do rebase (F4d descartado, hashes novos) |
| `a2852137` | Checkpoint com as provas de 24/12 |
| (último) | Checadores de tela no checkpoint e este RESUMO |

## O que muda

**F4b — quebra de linha (`static/ux.css`)**
- `p, dd, li { text-wrap-style: pretty; }` na fundação do `ux.css`: o parágrafo não termina com uma palavra sozinha.
  Seletor de tipo (especificidade mínima): qualquer regra própria vence.
- `#lobby .carta-titulo` ganha `text-wrap-style: balance`: título de carta em 2 linhas quebra equilibrado.
- Propriedade longa de propósito: o atalho `text-wrap: pretty` também zera o `text-wrap-mode`, e um `li`/`p` que herda
  `white-space: nowrap` voltava a quebrar. Navegador sem suporte ignora e quebra como antes.

**F4c — foco que não mexe na caixa (`static/gravura.css`, `static/mapa.css`)**
- Campos da gravura (`input/select/textarea:focus-visible`): antes a borda de baixo ia a 2 px com `margin-bottom: -1px`
  (o campo e tudo embaixo andavam 1 px). Agora a borda fica em 1 px (só muda de cor) e o traço grosso é
  `box-shadow: inset 0 -1px 0 var(--foco)`. A textarea perdeu o `margin: 0` que só compensava a regra antiga.
  O login (`#auth-form`) e a busca de técnicas zeram a sombra (têm `outline` próprio / são sem linha).
- Nó do mapa (`.mp-no` em foco ou escolhido): o nome destaca por cor (`--mp-carmim`), não por negrito — o negrito
  alargava o texto para fora da plaqueta medida.

## Provas (24/12, em `~/workspace/orquestracao-claude/f4bc-provas/`)

Antes = main `16033360`, depois = esta branch, servidor falso por lado, Chromium headless, 360×640, 412×892 e
1366×768. Prints em `antes/` e `depois/` (`saguao-*`, `aventuras-cartas-*`, `criacao-etapa1-*`,
`criacao-foco-kit-*`, `acesso-foco-*`, `mapa-foco-*`), números em `*/medidas.json`, script em `script/provas.mjs`.

**Palavra sozinha na última linha** (parágrafos com 2+ linhas):

| Tela | 360×640 | 412×892 | 1366×768 |
|---|---|---|---|
| Saguão | 1 → 0 | 2 → 0 | 0 → 0 |
| Aventuras (rank E) | 2 → 0 | 3 → 0 | 1 → 0 |
| Criação (etapa I) | 1 → 0 | 3 → 0 | 0 → 0 |
| Acesso | 0 → 0 | 0 → 0 | 0 → 0 |

**Título da carta** (largura da última linha ÷ primeira, títulos em 2 linhas): 360×640 `0,27 / 0,80 / 0,37` →
`0,66 / 1,10 / 1,50`; 1366×768 `0,34 / 0,27 / 0,80 / 0,37` → `0,92 / 0,66 / 1,10 / 1,50`. Em 412×892 nenhum quebra.

**Campos que mexem no foco**: acesso (`#usuario`, `#senha`, `#senha2`) 3/3 → 0/3; criação (`#arma-inicial`,
`#kit-fonte`, `#kit-habilidade`, `#kit-tecnica`) 4/4 → 0/4, nas 3 telas. Antes o vizinho de baixo subia 1 px
(49,8 → 48,8 no acesso; 53,6 → 52,6 na criação) e os campos da criação iam de borda 1 a 2 px; depois, tudo igual.

**Nó do mapa** ("A muralha de Brumal"): o nome em foco passa de negrito 700 para peso 400 em carmim
`rgb(140, 28, 34)`. Nós com nome visível que crescem no foco: 0 → 0 (neste mapa o negrito não chegou a vazar a
plaqueta; a troca é preventiva). Nós com nome escondido que crescem ~49 px: 4 → 4 em 360/412 (divergência 2).

**Verificação**
- `ruff check .`: limpo. `python scripts/catraca.py`: exit 0 (venv-verif no PATH, `TMPDIR` próprio).
- pytest focado (53 arquivos que leem os 3 CSS + `test_csp_estilo` + `test_cota_estaticos`): **506 passed**.
  Suíte completa: só no CI.
- stylelint da casa (`stylelint-tokens.config.cjs`), arquivos tocados: gravura 1012 → 1011, ux 656 → 656,
  mapa 80 → 80. Sem piora.
- Checadores de tela da vizinhança contra a branch: 6/6 verdes, 0 FALHA — `checar-mapa` 73 OK, `checar-aventuras` 342, `checar-herois-tecnicas` 108, `checar-termo-a1` 33, `checar-ci` 199, `checar-criacao` 104 (cópia com `BASE` do ambiente; o original fixa a 8765). Logs em `f4bc-provas/logs/`.

## Divergências do plano (com motivo)

1. **F4d fora**: o plano previa F4b + F4c + F4d nesta branch; o F4d ficou com o PR #488 e o commit daqui foi descartado.
2. **Nó do mapa, caso (b) mantido**: no zoom de longe, o nome dos pontos secundários (escondido) aparece quando o ponto
   ganha foco por teclado, e o nó cresce ~49 px. É o que diz ao jogador de teclado qual ponto está em foco, e é
   sobreposição dentro do SVG — nada da página se move. Trocar o `display: none` por `visibility` mudaria a colisão de
   rótulos do `mapa.js` (que mede só os visíveis): fora do escopo "só correções".
3. **Propriedade longa** `text-wrap-style` em vez do `text-wrap` do plano: o atalho reseta o `text-wrap-mode` e
   desfazia `nowrap` herdado.
4. **Mapa do que falta**: não há linha de F4b/F4c em `docs/mapa-do-que-falta.md`, então nada a marcar; o rebase não
   teve conflito ali (nem em pins `?v=` ou RESUMO).
