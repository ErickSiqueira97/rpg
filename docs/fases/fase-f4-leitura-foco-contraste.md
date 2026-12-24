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
- [ ] 5. Verificação (refazer depois do rebase; provas em `~/workspace/orquestracao-claude/f4bc-provas/`): medição no navegador (360×640, 412×892, 1366×768), testes focados, ruff, catraca.
- [ ] 6. RESUMO.md.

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

### Verificação

- **Antes do rebase (base `2fbb217c`, ainda com F4d):**
- `ruff check .`: limpo. `python scripts/catraca.py`: verde (exit 0).
- pytest focado (todo teste que lê `gravura.css`/`ux.css`/`mapa.css` + `test_csp_estilo` + `test_cota_estaticos`,
  inclui `test_peso_do_front` e `test_paleta_fixa`): **506 passed**.
- Checadores de tela: ver abaixo.
