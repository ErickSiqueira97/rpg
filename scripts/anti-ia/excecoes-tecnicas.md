# Exceções registradas do `static/tecnicas.css`

Folha do hub de Técnicas, criada pelo PR #643 (folga da primeira tela; `docs/fases/fase-folga-primeira-tela.md`).
Ela não traz desenho novo. As regras `.tec-*` saíram do `gravura.css` e do `ux.css` para baixar junto com o
`tecnicas.js`, e os valores fora de token que vieram com elas já estavam registrados como exceção nesses dois
arquivos. A exceção da trava vale por arquivo (`files: ["**/gravura.css"]`), então a régua não os seguia na
mudança. Sem este registro, a catraca acusava 23 achados num arquivo novo (`0 → 23`).

O override da trava (`scripts/anti-ia/stylelint-tokens.config.cjs`, bloco `excecoesTecnicas`, aplicado só a
`**/tecnicas.css`) nomeia **só os valores que vieram**, por propriedade. O resto das listas do gravura/ux não
vale aqui: um valor novo no hub continua acusando. Este registro não é brecha para copiar o valor em outro
lugar (Padrão anti-IA, §6). O motivo de cada um está na seção de origem.

| origem | propriedade | valor | seletor no `tecnicas.css` |
|---|---|---|---|
| gravura § B1 | `padding`, `margin`, `gap` | `0.1rem` | `.tec-filtros`, `.tec-chamado li`, `.tec-fatos dd`, `.tec-no-alvo` |
| gravura § B7 | `padding` | `calc(var(--espaco-amplo) + env(safe-area-inset-bottom))` | `.tec-folha-corpo` |
| gravura § B7 | `padding` | `calc(var(--espaco-minimo) + env(safe-area-inset-bottom))` | `.tec-folha .tec-det-acoes` |
| gravura § B7 | `margin` | `calc(-1 * var(--espaco-minimo))`, `calc(-1 * var(--espaco-compacto))` | `.tec-det-topo .fechar-detalhe`, `.tec-srd`, `.tec-voltar` |
| gravura § B7 | `margin-left` | `calc(-1 * var(--espaco-grupo))` | `.tec-voltar` |
| gravura § B7 | `gap` | `calc(var(--espaco-amplo) + var(--espaco-minimo))` | `.tec-colunas` |
| gravura § B8 | `padding` | `14%` | `.tec-medalha > img.tec-gravura` |
| gravura § B9 | `border-radius` | `50%` | medalha, vaga, selo de ok, requisitos, retrato |
| gravura § B10 | `border-radius` | `/`, `38%`, `4px` (arco `50% 50% 4px 4px / 38% 38% 4px 4px`) | `.tec-retrato` |
| gravura § B13 | `fill` | `color-mix(in srgb, #fff 30%, var(--papel))` | `.tec-dado-face` |
| ux § U7 | `margin` | `calc(-1 * var(--espaco-grupo))` | `.tec-topo .tec-voltar` |
| ux § U7 | `padding` | `calc(var(--espaco-amplo) + var(--espaco-minimo))` | `.tecnicas-hub .tec-col-detalhe` |
| ux § U2 | `gap` | `1.25rem` | `.tecnicas-hub .tec-colunas` (desktop) |

Cartão 380 (auditoria 108, R72) tirou duas linhas daqui: a alça da folha (`99px`) passou a `var(--raio)` (numa
caixa de 4,5 px de altura o navegador reduz o raio à metade da altura, o desenho é o mesmo) e o cadeado (`#4e3620`)
passou a `var(--tinta-suave)`, redeclarada no `.tec-cadeado` com o valor do tema claro (a medalha é papel claro fixo).

As contagens das seções B*/U* em `excecoes-gravura.md` e `excecoes-ux.md` foram medidas antes da mudança e
ainda incluem esses seletores `.tec-*`. Elas não foram medidas de novo neste PR.

Conferência: `python3 scripts/anti-ia/trava_padrao.py --base <base do PR> --stylelint <bin> --basedir <node_modules>
--vale <bin>` dá `static/tecnicas.css 0 → 0`.
