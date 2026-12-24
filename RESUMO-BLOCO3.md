# RESUMO — F3 (tokens): `ux.css`, bloco 3 de 3 (cartão 108)

Branch local `caju/f3-ux-css-bloco3` (worktree `rpg-f3-conta2-ux`, conta 2), criada do head final do bloco 2
(`4d880842`, branch `caju/f3-ux-css-bloco2`). **Sem push e sem PR**: a mesa publica e rebaseia depois dos blocos 1–2.
Checkpoint da fase: `docs/fases/fase-f3-tokens-ux-bloco3.md`. Os blocos 1 e 2 continuam em `RESUMO.md` e `RESUMO-BLOCO2.md`
(não mexi neles). Provas (persistentes): `~/workspace/orquestracao-claude/f3-ux-provas/bloco3/`.

Commits (um por seção): `53e327c2` UX5-05 · `227c94e7` UX5-06 · `b012795e` retestes de 10/12 e do staging · `993d0f9f`
Aparência em abas · `05f8feb1` Fase 4.1 (Aventuras) · `d3b1a985` Heróis e Técnicas · checkpoints e este RESUMO.
Só `static/ux.css` muda (+ doc da fase e este arquivo).

## Mapa de blocos (final)

Stylelint (`stylelint-tokens.config.cjs`, `ferramentas-ia/stylelint-env`) no head do bloco 2: **318** avisos.

| Bloco | Linhas | Antes | Depois | Estado |
|---|---|--:|--:|---|
| 1 | 1–901 | 233 | 45 | feito (`caju/f3-ux-css`) |
| 2 | 902–1936 | 210 | 60 | feito (`caju/f3-ux-css-bloco2`) |
| **3** | **1937–fim** | **213** (191 espaço, 16 raio, 5 cor, 1 fonte) | **48** (26 espaço, 16 raio, 5 cor, 1 fonte) | **feito** |

**Global: 318 → 153** (468 no início do bloco 1). Blocos 1 (45) e 2 (60) iguais. As linhas não mudaram de número.

Por seção do bloco 3 (antes → depois): UX5-05 (1937) 41 → 14 · UX5-06 (2100) 37 → 12 · retestes de 10/12 e do staging
(2298) 84 → 12 · Aparência em abas (2667) 18 → 5 · Fase 4.1 Aventuras (2722) 8 → 0 · Heróis e Técnicas (2754) 25 → 5 ·
F4g (2951) 0 → 0 (congelada, nenhuma linha tocada).

## Trocas do bloco 3, por categoria

**Espaço: 169 declarações, 200 valores** (UX5-05 28, UX5-06 25, retestes 75, Aparência 13, Fase 4.1 8, Heróis/Técnicas 20
declarações), passo mais perto. Tabela linha a linha: `bloco3/plano-sec{1..6}.txt` (saída do `ferramentas/migrar.py`).

| De → para | Valores | Desvio |
|---|--:|--:|
| 0,25rem → `--espaco-minimo` | 24 | 0 |
| 0,15 / 0,2 / 0,3rem → `--espaco-minimo` | 1 / 23 / 17 | +1,6 / +0,8 / −0,8 px |
| 0,35 / 0,4rem → `--espaco-compacto` | 18 / 22 | +0,4 / −0,4 px |
| 0,5rem → `--espaco-grupo` | 22 | 0 |
| 0,45 / 0,6rem → `--espaco-grupo` | 4 / 18 | +0,8 / −1,6 px |
| 0,75rem → `--espaco` | 17 | 0 |
| 0,7 / 0,8 / 0,85rem → `--espaco` | 3 / 4 / 1 | +0,8 / −0,8 / −1,6 px |
| 1rem → `--espaco-amplo` | 12 | 0 |
| 0,9 / 1,1rem → `--espaco-amplo` | 9 / 1 | +1,6 / −1,6 px |
| **1,2rem → `--espaco-amplo`** | **1** | **−3,2 px** (ver divergência 1) |
| 1,5rem → `--espaco-largo` | 3 | 0 |

Negativos viraram `calc(-1 * var(--token))`: l. 2376 `.tec-voltar` (−0,5rem → `--espaco-grupo`, 0), l. 2612
`.bestiario-aviso` (−0,3rem → `--espaco-minimo`, −0,8 px).

**Raio: 0 dos 16.** `999px` ×9 (pílula, sem token) e `50%` ×2 (círculo, falso positivo F3.1) ficam. Sem token de mesmo
valor (`--botao-raio` 0,5rem, `--cartao-raio` 0,6rem): l. 1962 `2px` (barra de XP), 1968 `0.55rem` (chip do HUD, fixado por
`test_hud_chips.py`), 2233 `1rem`, 2234 `0.75rem`, 2581 `0.25rem`. Precedente dos blocos 1–2: raio só migra com valor igual.

**Cor: 0 dos 5.** l. 2144 e 2149 `#fff` dos botões de marca (Discord/WhatsApp): o `--fixo-*` mais perto é `--fixo-neve`
`#fff8ea`, **ΔE00 6,58** (limite 3; `ferramentas/de00.py`). l. 2138 (×2, `color` e `border-color`) e 2178: `color-mix()` só de
`var()` (`--tinta`, `--papel`, `--evento-cor`) — precedente da Árvore, fica. Nenhuma é D1–D12.

**Fonte: 0 do 1.** l. 2464 `0.6875rem` (11 px): não há `--fs-*` de mesmo valor (`--fs-xs` = 0,75rem).

Sem commit de categoria para raio/cor/fonte: nada a trocar.

## Literais que ficaram no bloco 3 (48 avisos), com motivo

- **Espaço (26):**
  - **fixado por teste (6):** l. 1964 `gap: 0.3rem`, 1968 `gap: 0.45rem` e `padding: 0 0.85rem`, 2004 `padding: 0 0.15rem`
    (`test_hud_chips.py`); l. 1993 `gap: 0.2rem` (`test_saldo_moeda.py`); l. 2404 `padding-left: 1.5rem` (`test_tecnicas_desktop.py`).
    Não mexi nos testes;
  - falso positivo F3.1, já no token: `calc(-1 * var(…))` l. 2376, 2612; `calc(var(--espaco) * 2)` l. 2069, 2081;
    `0.4em` l. 2581 (em, não rem);
  - equidistantes 1 / 1,5rem: `1.25rem` l. 2408, 2541, 2700, 2703, 2810, 2828;
  - acima de 1,5rem: l. 2094 `3rem`/`2.5rem` (login no computador), l. 2910 `calc(4.6rem + env(safe-area-inset-bottom))`;
  - abaixo de 0,15rem: l. 1993 `0.12rem`, 2003, 2234, 2473, 2510, 2852 `0.1rem`.
- **Raio (16), cor (5), fonte (1):** acima.

Intocado de propósito: **F4g** (l. 2951–2965, régua de leitura) sem nenhuma troca; **F4f** (faixa de 4 px da cor do rank,
l. ~2179 e ~2737): a borda e a cor ficaram, só o espaço das mesmas regras seguiu a régua (precedente F4e do bloco 2).
Nenhum `rankings.css`, `gravura.css`, JS, teste ou pin tocado.

## Provas

- **stylelint** (`bloco3/stylelint-antes.json` → `stylelint-depois.json`): global 318 → 153; bloco 3 213 → 48.
- **Estilos computados e prints** (`bloco3/ferramentas/capturar-b3.mjs`, servidor falso porta 8861, Chrome headless do
  pw-avr, `TMPDIR` em `bloco3/tmp`): login (UX5-05/06), saguão/Heróis, Hub → Mochila, Hub → Técnicas, Aventuras (Fase 4.1,
  vista "todas", rank E), Duelos, Amigos, Loja → Visuais, menu da conta, Aparência → Visual e → Dados, missão, folha da missão
  (só celular) × 360×640, 412×892, 1366×768 = **38 vistas**. Mesma página e estado, troca só o `<link>` do ux.css:
  A (`4d880842`) → B (ramo) → A'. **38/38 estáveis**; 21.845 nós; **1.037 propriedades diferentes, todas de
  padding/margin/gap**; **0 em cor, fonte, família e raio**; nenhuma página rola de lado (A e B). Maior desvio num valor
  computado: 1,6 px, fora uma margem `auto` (`#abrir-loja.hud-moedas`, −4,06 px em 20 vistas), que absorve a folga do HUD
  quando os chips ao lado mudam alguns décimos. `bloco3/comparacao.txt`; prints em `antes/`, `depois/`, `lado-a-lado/`.
  Lacuna: na aba Técnicas o jogo abre a Árvore em tela cheia; a lista `.tecnicas-hub` não sai no print (pixels iguais) e fica
  com o checador `herois-tecnicas`. A missão não muda (0 propriedades): o bloco 3 não tem regra que a alcance nesse estado.
- **Peso** da primeira tela (método do `test_peso_do_front`, minificado + gzip): **243.576 → 243.666 B (+90 B)**; ux.css
  30.357 → 30.447 B. Abaixo do teto (240 KB = 245.760 B, folga 2.094 B). Ver divergência 2.
- **pytest**: os 42 arquivos focados do bloco 2 (`test_ux*`, os que leem `ux.css`, `test_csp_estilo`, `test_peso_do_front`,
  `test_cota_estaticos`, `test_paleta_fixa`, `test_design_d*`, `test_hud_chips`, `test_saldo_moeda`, `test_tecnicas_desktop`,
  `test_fase41_aventuras`, `test_herois_tecnicas_redesenho`…): **344 passed** (`bloco3/logs/pytest.log`); os arquivos de `tests/`
  que leem `static/` ou `.css`: **1.247 passed, 3 skipped** (`logs/pytest-css.log`).
- **Checadores de tela** (ramo × base, mesmo script, servidor falso e banco próprios de cada lado; tabela abaixo).

| Checador (`scripts/ux/`) | Seções do bloco 3 | Ramo | Base `4d880842` | Leitura |
|---|---|---|---|---|
| `checar-hud` | UX5-05 (topo), retestes (HUD) | r1 106/16 · r2 100/22 · **r3 122 OK, 0 falha** | r1 119/3 · r2 115/7 · **r3 122 OK, 0 falha** | r1–r2 com a máquina carregada (outra sessão rodando checadores; load 7 em 4 núcleos): o herói não chega ao HUD nos 2,7 s fixos do script (print do topo em branco) e a missão não abre. Falhas do mesmo tipo dos dois lados; na r3, máquina leve, **verde e igual** |
| `checar-hud-missao` | retestes (HUD da missão) | 229 OK, 0 falha | 229 OK, 0 falha | igual, verde |
| `checar-caixa-acao` | retestes (campo de ação) | r1 99/12 · **r2 111 OK, 0 falha** | r1 e r2 111 OK, 0 falha | r1 do ramo sob carga ("a caixa não avança sobre a história" no grupo); r2 verde e igual |
| `checar-herois-tecnicas` | Heróis e Técnicas | 108 OK, 0 falha | 108 OK, 0 falha | igual, verde (cobre a lista `.tecnicas-hub` que o print não mostra) |
| `checar-aventuras` | Fase 4.1 | 342 OK, 0 falha | 342 OK, 0 falha | igual, verde |
| `checar-loja-nav` | UX5-06 (abas da Loja) | 281 OK, 0 falha | 281 OK, 0 falha | igual, verde |
| `checar-loja-respiro` | UX5-06, Loja | r1 80/3 · r2 80/3 · **r3 83 OK, 0 falha** | r1 82/1 · r2 83/0 · **r3 83 OK, 0 falha** | a falha é o `#loja-aviso-aventura` (borda) entre cabeçalho e abas: ele só aparece quando a Loja abre **antes** de o herói ser escolhido (JS `planoDaLoja`, "fora da cidade"). Estado, não espaço: a base teve a mesma falha na r1; r3 verde e igual |
| `checar-duelos` | retestes (Duelos) | 114 OK, 0 falha | 114 OK, 0 falha | igual, verde |
| `checar-tablet` | UX5-05 | 756 OK, 26 falhas | 796 OK, 25 falhas | as mesmas 25 dos dois lados; a 26ª do ramo é "roteiro parou" em 1024×768 (`waitForFunction` 45 s, carga) |
| `checar-celular` | todas no celular | 105 OK, 4 falhas | 105 OK, 4 falhas | as mesmas 4 (duelos/treino, 360 e 412) do bloco 2 → já existia |
| `checar-prova-aviso` | retestes (Prova) | 69 OK, 1 falha | 69 OK, 1 falha | igual ("Iniciar" confirma, 1440) → já existia |
| `checar-ux5-visual` | UX5-06 | 16 OK, 1 falha | 16 OK, 1 falha | igual (pílulas do hub "(null)") → já existia, mesmo do bloco 2 |
| `checar-ux5-layout` | UX5-05 | 3 OK, 0 falha + para | igual | para no início nos dois lados (bloco 2 idem) |
| `checar-treino` | retestes (Pátio de Treinamento) | r1 11 OK + para · r2 0 + para | r1 27 OK + para · r2 0 + para | para com `waitForFunction` 45 s nos dois lados; nenhuma falha de medida |
| `checar-saguao`, `checar-hub-titulo` | Heróis / saguão | param (`null.click`) | igual | já existia |

r1 = ramo e base em paralelo, banco novo cada; r2 = só os 4 divergentes, banco novo, ramo e depois base; r3 = `hud` e
`loja-respiro` de novo, máquina leve. Logs: `checadores-{ramo,base}/` (última rodada de cada checador), `rodada1-{ramo,base}/`
(r1 inteira), resumos em `logs/checadores-{ramo,base}{,-r2,-r3}.txt`. Ferramenta: `ferramentas/rodar-checadores-b3.sh`.
**Nada que o ramo faz falhar e a base não**, com a máquina leve.

## Divergências (nomeadas)

1. **Um desvio de 3,2 px** (l. 2512, `#lobby #duelos .treino-caderno-lista`, `padding-left: 1.2rem` → `--espaco-amplo`).
   1,2rem fica entre 1rem e 1,5rem, mais perto de 1rem; a régua (passo mais perto, só o equidistante fica) manda trocar, e o
   bloco 3 é o primeiro a ter um valor assim (nos blocos 1–2 o maior desvio foi 1,6 px). É o recuo de um `<ol>` de até 10
   itens; o marcador fica fora da caixa (`list-style-position` padrão), no recuo. Não medi o "10." com 10 linhas: o caderno
   não aparece em nenhuma vista do print e o `checar-treino` para antes dele nos dois lados. Se a mesa preferir não arriscar,
   é reverter uma troca (ou trocar por `--espaco-largo`, +4,8 px).
2. **O peso subiu 90 B** (nos blocos 1–2 caiu): `var(--espaco-compacto)` é mais longo que `0.4rem` e o gzip não compensa
   em 200 valores. Continua dentro do teto.
3. **Checadores instáveis sob carga** (`hud`, `caixa-acao`, `loja-respiro`): a 1ª rodada deu mais falhas no ramo; repeti
   até a máquina ficar leve e os dois lados deram verde e igual. Os scripts usam esperas fixas (1,5 s + 1,2 s) antes de medir.
   Não mexi neles (outra frente).
4. **Raio, cor e fonte: 0 trocas** (o brief previa olhar 16 / 5 / 1): nenhum tem token de mesmo valor ou ΔE00 ≤ 3.

Base num worktree temporário em `4d880842` (`bloco3/rpg-base`, removido no fim). Servidores falsos parados.
