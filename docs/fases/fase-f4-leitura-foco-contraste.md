# F4b + F4c — quebra de linha e foco parado

Fonte da verdade do andamento. Branch `caju/f4-leitura-foco-contraste`, rebaseada em 24/12 sobre `16033360` (main, #494); base antiga `2fbb217c`.
Frente anti-"cara de IA", plano `refatoracao-sem-cara-de-ia-23-12/plano.md` (linhas F4b e F4c). Só correções.

## Escopo

- **F4b — quebra de linha:** palavra sozinha na última linha dos parágrafos (21 grupos, 47 ocorrências) e títulos da
  carta de missão desequilibrados (14). `text-wrap: pretty` em `p`, `dd`, `li`; `text-wrap: balance` em `.carta-titulo`.
- **F4c — foco que mexe no layout:** `#usuario`, `#senha`, `#senha2`, `#arma-inicial`, `#kit-fonte` mudam a margem em
  1 px no foco; o nó do mapa `g.mp-no` cresce 35–61 px no foco. Foco por `outline`/`box-shadow`, sem mudar caixa.
- **F4d — fora desta branch.** A versão válida do F4d é a do PR #488. O commit de contraste desta branch
  (`daca4109`) foi **descartado** no rebase de 24/12; nenhum conteúdo de contraste entra aqui.

Fora: `index.html` (só se inevitável), `arvore.css` (PR #484), cores novas, F4e–F4h.

## Passos

- [x] 1. Doc da fase (este arquivo).
- [x] 2. F4b — commits `8ab3fa99` e `1778a787` (antes `0c821726`, `91c063d3`).
- [x] 3. F4c — commit `e6b5706c` (antes `ddfe29ad`).
- [x] 4. ~~F4d~~ — descartado no rebase (era `daca4109`); vale o PR #488.
- [x] 4b. Rebase em `16033360` (main, 24/12), sem conflito. Backup local: `backup/f4bc-pre-rebase`.
- [x] 5. Verificação (refeita em 24/12 depois do rebase; provas em `~/workspace/orquestracao-claude/f4bc-provas/`): medição no navegador (360×640, 412×892, 1366×768), testes focados, ruff, catraca.
- [x] 6. RESUMO.md (24/12). Falta só: push/PR pela mesa, CI 16/16.

## Andamento

### F4b — quebra de linha (`static/ux.css`)

- `p, dd, li { text-wrap-style: pretty; }` na fundação do `ux.css` (regra de tipo, especificidade mínima: qualquer
  regra própria vence). `#lobby .carta-titulo` ganhou `text-wrap-style: balance`. Navegador sem suporte quebra como antes.
- **Propriedade longa, não o atalho** (`1778a787`): o atalho `text-wrap: pretty` também zera o `text-wrap-mode`, e um
  `li`/`p` que herdava `white-space: nowrap` voltava a quebrar. `text-wrap-style` só mexe no estilo da quebra.

### F4c — foco sem mexer na caixa (`static/gravura.css`, `static/mapa.css`)

- **Campos (`.gravura input/select/textarea:focus-visible`)**: antes `border-bottom: 2px` + `margin-bottom: -1px`;
  agora a borda fica em 1 px (só muda de cor) e o traço grosso é `box-shadow: inset 0 -1px 0 var(--foco)`.
  A textarea perdeu o `margin: 0` que só compensava a regra antiga. O login (`#auth-form`) e a busca de técnicas
  zeram a sombra (já têm `outline` próprio / são sem linha).
- **Medido no navegador** (360×640, 412×892, 1366×768): `#usuario`, `#senha`, `#senha2`, `#arma-inicial`,
  `#kit-fonte`, `#kit-habilidade`, `#kit-tecnica` com margem, borda e altura iguais antes e durante o foco.
- **Mapa (`g.mp-no`)**: medido o crescimento de 50 px no foco (360 e 412). Duas causas: (a) o negrito do nome no foco /
  escolhido alargava o texto para fora da plaqueta medida; (b) no zoom de longe, o nome dos pontos secundários
  (escondido) aparece quando o ponto ganha foco por teclado. **(a) corrigido**: o destaque virou cor
  (`fill: var(--mp-carmim)`). **(b) mantido de propósito**: é o que diz ao jogador de teclado qual ponto está em foco;
  é sobreposição dentro do SVG, nada da página se move. Trocar o `display: none` por `visibility` mudaria a colisão
  de rótulos do `mapa.js` (que mede só os visíveis) — fora do escopo de "só correções". **Divergência do plano.**

### Verificação (24/12, depois do rebase em `16033360`)

Provas em `~/workspace/orquestracao-claude/f4bc-provas/` (`antes/` = main `16033360`, `depois/` = esta branch;
`script/provas.mjs`, `logs/`). Servidor falso por lado (8801 antes, 8802 depois), Chromium 1243 headless.

**F4b — palavra sozinha na última linha** (p/dd/li visíveis com 2+ linhas; flex/grid fora — o stepper "1 Identidade"
empilha número e rótulo por layout):

| Tela | 360×640 antes → depois | 412×892 | 1366×768 |
|---|---|---|---|
| Saguão | 1/6 → 0/6 | 2/6 → 0/6 | 0/6 → 0/6 |
| Aventuras (rank E) | 2/8 → 0/8 | 3/6 → 0/6 | 1/8 → 0/8 |
| Criação (etapa I) | 1/8 → 0/8 | 3/8 → 0/8 | 0/7 → 0/7 |
| Acesso | 0/1 → 0/1 | 0/1 → 0/1 | 0/1 → 0/1 |

**F4b — título da carta** (largura última/primeira linha, títulos em 2 linhas): 360×640 `0,27 / 0,80 / 0,37` →
`0,66 / 1,10 / 1,50`; 1366×768 `0,34 / 0,27 / 0,80 / 0,37` → `0,92 / 0,66 / 1,10 / 1,50`; 412×892 nenhum título quebra.

**F4c — campos no foco** (largura, altura, margem, borda e distância até o vizinho de baixo):
`#usuario`, `#senha`, `#senha2`: antes 3/3 mexem (margem 0 → −1 px, vizinho sobe 1 px: 49,8 → 48,8); depois 0/3.
`#arma-inicial`, `#kit-fonte`, `#kit-habilidade`, `#kit-tecnica`: antes 4/4 (borda 1 → 2 px, margem −1 px, vizinho
53,6 → 52,6); depois 0/4. Igual nas 3 telas.

**F4c — nó do mapa** ("A muralha de Brumal", tela cheia): nome visível no foco antes negrito 700, depois peso 400 e
cor carmim `rgb(140, 28, 34)`; nós com nome visível que crescem no foco: 0 antes e 0 depois neste mapa (o negrito
não chegou a vazar a plaqueta aqui; a troca é preventiva). Nós com nome escondido que crescem ~49 px no foco: 4 em
360/412, antes e depois — é o caso (b), mantido de propósito (ver divergência acima).

- `ruff check .`: limpo. `python scripts/catraca.py`: exit 0 (venv-verif no PATH, `TMPDIR=/tmp/f4bc-tmp`).
- pytest focado (53 arquivos que leem `gravura.css`/`ux.css`/`mapa.css` + `test_csp_estilo` + `test_cota_estaticos`):
  **506 passed**. Suíte completa: só no CI.
- stylelint da casa (`stylelint-tokens.config.cjs`): gravura 1012 → 1011, ux 656 → 656, mapa 80 → 80. Sem piora.
- Checadores de tela da vizinhança contra a branch: 6/6 verdes, 0 FALHA — `checar-mapa` 73 OK, `checar-aventuras` 342, `checar-herois-tecnicas` 108, `checar-termo-a1` 33, `checar-ci` 199, `checar-criacao` 104 (cópia com `BASE` do ambiente; o original fixa a 8765). Logs em `f4bc-provas/logs/`.
