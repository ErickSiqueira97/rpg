# RESUMO — F3 (tokens): mapa.css nos tokens do jogo (cartão 108)

Branch `caju/f3-mapa-css` (worktree `rpg-f3-conta2-mapa`), base `d75aaacf` (main pós-#499). Ordem do Erick de 24/12
(todos no anti-IA). **Sem push e sem PR**: a mesa publica. Só `static/mapa.css` e este RESUMO mudam.

**Stylelint (config da casa): 79 → 36. Espaço 36 → 5, fonte 9 → 6, cor 29 → 20, raio 5 → 5.** Dos 36 que ficam,
**12 são falso positivo da F3.1** (`var()` dentro de `calc()`/`max()`/`color-mix()`, e os 3 `50%`), **6 são `font-size`
de `<text>` do SVG** (exceção do plano) e **18 são literais com motivo** (tabela abaixo). Visual: o que muda de verdade é
a linha de rumor (violeta → carmim da carta, ordem S9), a fonte dos botões de zoom (Georgia → EB Garamond, S18) e
derivas de 0,4 a 4,8 px por espaço. Checadores da vizinhança verdes.

## Checkpoint

- [x] 1. Stylelint antes: **79** (36 espaço, 29 cor, 5 raio, 9 fonte). O plano mediu 80 (30 cor); ver divergência 1.
- [x] 2. Prints antes (38 estados, servidor falso 18831).
- [x] 3. Espaço: `59411d77` (29 trocas). Fonte: `ca6d2692`. Cor: `b0ca5116`. Painel: `acdb6639`.
- [x] 4. Stylelint depois: **36**.
- [x] 5. Prints depois, diferença de pixels e de estilo computado nó a nó.
- [x] 6. Testes focados, JS, checadores da vizinhança, peso.
- [x] 7. RESUMO final.

## Trocas por categoria

**Espaço (36 → 5), escala de 6 passos, passo mais perto:**

| Antes | Depois | Onde | Deriva |
|---|---|---|---|
| 0.15rem | `--espaco-minimo` | `.mp-lugar` margem de cima | +1,6 px |
| 0.2rem | `--espaco-minimo` | `.mp-estado` gap de coluna, legenda da tela cheia no celular (gap de linha) | +0,8 |
| 0.25rem | `--espaco-minimo` | `.mp-objetivos` gap, `.mp-gente` margem | 0 |
| 0.3rem | `--espaco-minimo` | `.mp-zoom` gap, gap do Enquadrar/Expandir, legenda (linha), `.mp-estado` margem, `.mp-objetivos` margem, contador da bússola (lateral) | −0,8 |
| 0.35rem | `--espaco-compacto` | `.mp-legenda li` gap, `.mp-nota`, `.mp-requisito` | +0,4 |
| 0.4rem | `--espaco-compacto` | `.mp-abrir`, laterais e base de `.mp-tela-corpo` no celular | −0,4 |
| 0.5rem | `--espaco-grupo` | `.mp-esquerda` gap, `.mp-objetivos`, `.prep-mapa`, topo da tela cheia (inclusive o `calc(0.5rem)` e o `max(0.5rem, …)`) | 0 |
| 0.6rem | `--espaco-grupo` | botão do painel, `.mp-tela-corpo`, `.mp-subtitulo` | −1,6 |
| 0.7rem | `--espaco` | legenda da tela cheia no celular (gap de coluna) | +0,8 |
| 0.75rem | `--espaco` | `.mp-tela-topo` gap | 0 |
| 0.8rem | `--espaco` | `.mp-painel` em cima e embaixo | −0,8 |
| 0.85rem | `--espaco` | laterais do Enquadrar e do Expandir | −1,6 |
| 0.9rem | `--espaco-amplo` | `.mp-arranjo` gap, laterais do topo da tela cheia, topo da folha do painel no celular | +1,6 |
| 0.9rem | **`--espaco`** | laterais do `.mp-painel` (ver divergência 3) | −2,4 |
| 1rem | `--espaco-amplo` | folha do painel no celular (inclusive dentro do `calc(… + env(safe-area-inset-bottom))`), `.mp-tela-fechar`, legenda (coluna) | 0 |
| 1.1rem | `--espaco-amplo` | recuo de `.mp-objetivos li` e de `.mp-gente` | −1,6 |
| 1.3rem | `--espaco-largo` | recuo de `.mp .mp-painel .mp-objetivos li` (o que vale no painel) | +3,2 |

**Fonte (9 → 6), famílias:** `"IM Fell English SC", Georgia, serif` → `var(--titulo)` (5×: letreiros título e terra,
rótulo dos pontos, título do painel, título da tela cheia); `"IM Fell English", "EB Garamond", Georgia, serif` dos
letreiros → `var(--titulo-italico)` (a mesma face; ver divergência 2); `"EB Garamond", serif` e `"EB Garamond", Georgia,
serif` nas abreviadas `font:` → `var(--texto)` (12×); `Georgia, serif` dos botões de zoom (**S18**) → `var(--texto)`.
Nenhum `font-size` em rem estava fora de token (o arquivo já usava `--fs-*`).

**Cor (29 → 20).** Paleta fixa (`--fixo-*`) porque a carta e a tela cheia têm o mesmo desenho nos dois temas (S19: o
painel da tela cheia é papel claro também no escuro); os tokens de tema (`--papel`, `--tinta`…) virariam escuros.
Regra: hex igual → token; ΔE00 ≤ 3 (CIEDE2000, `ferramentas/cores.py`) → o token mais perto; acima disso, literal
listado. Transparência vira `color-mix(in srgb, var(--token) N%, transparent)`, que dá o mesmo pixel.

| Antes | Depois | Onde | ΔE00 |
|---|---|---|---|
| `#e6d8bb` | `--fixo-pergaminho-escuro` | cor do texto da tela cheia, título da tela cheia | 0 |
| `#120d08`, `#3a2f22`, `#8f7440` | `--fixo-breu`, `--fixo-couro-claro`, `--fixo-bronze` | fundo e filete da tela cheia, borda do Fechar e da bússola, moldura da carta | 0 |
| `#2b1d12`, `#5a3f27`, `#eee2c6` | `--fixo-tinta`, `--fixo-sepia`, `--fixo-papel` | painel claro da tela cheia (**S19**), subtítulo da cartela | 0 |
| `#8c1c22` | `--fixo-carmim` | `--mp-acento`, contador da bússola | 0 |
| `#2e2014` | `--fixo-couro` | `--mp-tinta` (as tintas carmim/violeta/rosa seguem trocando, regra mais forte) | 0 |
| `#e9dbb8` | `--fixo-pergaminho-escuro` | papel da carta (`.mp-papel`, **S17**) | 2,0 |
| `#f3e7c9` | `--fixo-papel` | `--mp-papel` (véu, anel, vazado, legenda) | 1,2 |
| `#e6d4ad` | `--fixo-areia` | fundo do `.mp-quadro` (**S17**; fica sob o SVG) | 2,6 |
| `#1d150d` | `--fixo-noite` | fundo do quadro na tela cheia | 1,1 |
| `#fff3e0` | `--fixo-creme` | número do contador da bússola (8,3:1 → 8,1:1 no carmim) | 1,5 |
| `#f6ecd2` | `--fixo-linho` | contorno do ícone de NPC, plaqueta dos nomes (86%) | 1,3 |
| `#3d352c` | `--fixo-couro-claro` | número da terra incógnita (contraste sobe: 5,9 → 6,4:1) | 3,0 |
| `rgb(… / N%)` | `color-mix()` do mesmo token | losango (`--mp-cinza` 35%), halo do rótulo (`--fixo-papel` 92%), alvo em foco (`--fixo-carmim` 12%, `--mp-ouro-vivo` 16%), perigo (`--fixo-carmim` 16%) | 0 |
| `#5e2d8c` (`--mp-violeta`) | `var(--mp-carmim)` | linha de **rumor** (**S9**, "o roxo que restou") | troca de tom, de propósito |

A linha de rumor segue distinta pelo **padrão** (pontilhado 1/6, 2,4 de espessura), não pela cor: a fechada é tracejada
e a aberta é sólida. `--mp-carmim` segue a tinta, então quem escolheu a tinta Violeta (D12) ainda vê o rumor roxo. Com o
rumor fora do violeta, `--mp-violeta` ficou sem uso e saiu; `--mp-carmim: #b3302a` também saiu da linha 2, porque a
regra `.mp { --mp-carmim: var(--mp-acento); }` mais abaixo sempre o sobrescrevia (o `#b3302a` nunca chegava à tela).

Fora do contador, mas mexidas porque o hex é igual ao token: os `#8f7440` da moldura (`box-shadow`, `color-mix`) e
as bordas abreviadas (`border: 1px solid …`) da tela cheia e da bússola.

**Raio (5 → 5):** nada muda (ver abaixo).

## Literais que ficaram, com motivo (36)

| Linha | Valor | Motivo |
|---|---|---|
| 33, 42, 45, 187, 203, 206 (fill) | `color-mix(in srgb, var(--token) N%, transparent)` | Falso positivo da F3.1 (`var()` dentro de função). Era `rgb()` literal; agora sai do token |
| 180, 206 (stroke) | `color-mix(… var(--carmim, #8c1c22) …)`, `color-mix(… var(--mp-tinta) …)` | Falso positivo da F3.1, já estavam assim |
| 85, 104 | `calc(var(--espaco-amplo) + env(…))`, `max(var(--espaco-grupo), env(…))` | Falso positivo da F3.1: o `1rem` e o `0.5rem` viraram token dentro da função |
| 62, 77, 119 | `border-radius: 50%` | Falso positivo da F3.1 (círculo) |
| 50, 122 | `border-radius: 999px` | Pílula (zoom, contador da bússola); não há token de pílula. O plano manda conferir depois do #455/#460 (A79) |
| 122 | `padding: 0.1rem …` | Abaixo de 0,15rem: livre pela regra da escala (`styles.css`) |
| 248 | `calc(3.5rem + env(safe-area-inset-top))` | Acima de 1,5rem: livre (é a folga do × fixo) |
| 190 | `margin: -1px` | Padrão "só para leitor de tela"; px fica |
| 43, 130–134 | `font-size` 20/19/12/21/17/12 px | `<text>` do SVG: exceção do plano (régua da Árvore). Em unidade da carta, não da página |
| 50, 107, 120 | `color: #e3c873` (S18) | Mais perto: `--fixo-ouro-areia` `#d8b86a`, ΔE00 **4,3** (dá para ver o ouro mais apagado). Contraste segue alto (11,8 → 10,1:1). **Candidato para a mesa** |
| 106, 111 | `color: #b9a57f` | Mais perto: `--fixo-ouro-claro`, ΔE00 7,8. Sem token perto |
| 44 | `fill: #5a4f43` (nome do ponto bloqueado) | Mais perto: `--fixo-sepia`, ΔE00 9,2. Sem token perto |
| 132 | `fill: #2f4a4f` (letreiro do mar) | Verde-azulado; nenhum token nessa família (ΔE00 ≥ 17,7) |
| 133 | `fill: #6b4a2c` (letreiro da terra) | Mais perto: `--fixo-sepia`, ΔE00 **4,7** (o letreiro fica mais escuro, contraste 5,8 → 7,0:1). **Candidato** |
| 214, 216 | `#e9f0dc`, `#e4ead3` (fundo do selo "visitado") | Verde-claro; o mais perto é `--fixo-osso` (ΔE00 6,6–6,7), que tira o verde do estado |
| 214, 215 | `#4f6b3a`, `#3f5a2c` (verdes da carta, **S17**) | Mais perto: `--fixo-verde-musgo` `#2f6b2f`, ΔE00 6,1 e 7,4 (verde mais vivo). **Candidato** |

Também fora do contador e sem mudança: as definições `--mp-ouro: #c79a45` (mais perto `--fixo-ouro-claro`, ΔE00 4,0),
`--mp-ouro-vivo: #d9a93c` (`--fixo-ouro-palido`, 4,8: o "vivo" é o anel do "Você está aqui" e o foco, e o passo mais
perto é o ouro pálido) e `--mp-cinza: #7d7366` (`--fixo-cinza-pedra`, 5,8); as tintas `:root[data-tinta=…] .mp`
(espelho das tintas de `styles.css`, decisão D12); o `Georgia` do `.mp-reticencias` (glifo "…" de `<text>` do SVG); e
os hex do tema escuro e das sombras em propriedades abreviadas (`box-shadow`, `background` com gradiente).

## Provas (tudo em `~/workspace/orquestracao-claude/f3-mapa-provas/`)

- **Stylelint** (`ferramentas/stylelint-tokens.config.cjs`, cópia exata da config da casa; `ferramentas/contar.sh`):
  `stylelint-antes.txt` **79** {espaço 36, cor 29, raio 5, fonte 9} → `stylelint-depois.txt` **36** {espaço 5, cor 20,
  raio 5, fonte 6}.
- **Prints** antes/depois: `antes/` e `depois/`, 38 cada, com `medidas.json` (caixa e 19 propriedades computadas de
  cada nó do mapa). Gerados por `ferramentas/capturar.mjs` (servidor falso `RPG_LLM_FAKE=1`, porta 18831, mesmo banco
  e mesma semente `semente.json` do `scripts/ux/semear_mapa.py`; Chromium headless do Playwright 1243; espera de rede
  ociosa e `document.fonts.ready` antes de cada print). Em **360×640, 412×892 e 1366×768**, temas **claro e escuro**:
  - **mapa da missão** (A muralha de Brumal): cena com a bússola (celular), mapa embutido na aba Missão e com um
    ponto escolhido (1366), tela cheia e tela cheia com o painel do ponto;
  - **mapa-múndi** (A Cicatriz do Multiverso, no detalhe de Aventuras): prévia só de leitura, tela cheia, tela cheia
    com o painel do ponto.
  - A rodada "antes" usou o `mapa.css` da base `d75aaacf` no mesmo worktree (troca temporária, restaurada pelo git).
    Uma 1ª rodada sem a espera de rede pegou a prévia de 1366 sem a gravura carregada e foi descartada.
- **Diferença** (`ferramentas/comparar.py` → `comparacao.txt`, máscaras em `diferencas/`, `lado-a-lado/`):
  - Cena com a bússola: **0 px** nos 4 estados do celular (a bússola só troca hex por token igual).
  - Prévia do mapa-múndi: 0,25–0,69% dos pixels, quase tudo abaixo de 15/255 (papel da carta 2,0 ΔE00 e a fonte de
    reserva). Mapa embutido (1366): ~10% de pixels com diferença baixa, 0,9–1,5% forte (o rumor e os botões de zoom).
  - Tela cheia: 26–56% dos pixels mudam pouco porque a **carta inteira anda 0,8 px (celular) a 1,6 px (1366)**: o
    `.mp-tela-corpo` passou de 0,6 para 0,5rem e a gravura é reamostrada. O forte (> 15/255) fica em 3,3–7% na missão
    e 6–18% no mapa-múndi (a carta da Cicatriz tem muito traço fino, e o rumor muda de cor).
  - Caixas: maior deriva por nó de **4,8 px** (painel do ponto: padding + recuo dos objetivos); o "· Pendente" do último
    objetivo no painel do mapa-múndi de 1366 anda 49,6 px porque **subiu para a linha de cima** (o painel ficou 4,8 px
    mais largo por dentro e "decidido" coube). Botões de zoom na tela cheia de 1366: o grupo fica 13 px mais estreito
    (EB Garamond é mais estreita que Georgia no "Enquadrar", e os vãos 0,3 → 0,25rem); continuam no canto, dentro do mapa.
  - Propriedades computadas que mudaram: só as previstas (lista no fim de `comparacao.txt`): stroke do rumor
    `rgb(94,45,140)` → `rgb(140,28,34)`, papel `rgb(243,231,201)` → `rgb(238,226,198)`, `font-family` com a pilha do
    token, e os espaços da tabela acima.
- **Testes focados**: os 80 arquivos de `tests/` que leem CSS (`test_mapas`, `test_design_d3`, `test_fase2_frente_f`,
  `test_peso_do_front`, `test_ux5_celular`, `test_tela_jogo_desktop`, `test_balanceamento`, …) mais `test_csp_estilo`:
  **854 passed** depois da cor e de novo na versão final (`logs/pytest-focados.log`). `node --test
  tests/js/*.test.mjs`: **343/343** (`logs/node-js.log`; o `mapa-nevoa.test.mjs` lê a regra do `.mp-veu`). ruff não
  se aplica (só CSS).
- **Checadores da vizinhança** (servidor falso com `CADASTRO_MAX_POR_IP=100`, `CHARACTERS_FREE=3`; logs em `logs/`,
  capturas em `checadores-ramo/`):
  | Checador | Resultado no ramo |
  |---|---|
  | `checar-mapa` (tela cheia, embutido, Aventuras, zoom, rótulos dentro, Enquadrar sem corte) | **73 OK, 0 FALHA** |
  | `checar-hud-missao` (tela da missão, solo e mesa) | **229 OK, 0 FALHA** |
  | `checar-aventuras` (detalhe com o mapa de cada missão/noite) | **342 OK, 0 FALHA** |
- **Peso** (`peso.txt`): a primeira tela não muda (**243.543 B gzip, 237,8 KB ≤ 240**; o `mapa.css` é tardio e não
  entra nela). O próprio `mapa.css` minificado + gzip: **4.163 → 4.122 B** (−41 B; o cru cresce 728 B, mas os
  `var(--…)` repetidos comprimem melhor). CSS tardio total: 10.126 B (≤ 10 KB do `test_css_tardio_nao_engorda`).
- Sem pin para trocar: `app/estaticos.py` troca o `?v=` pelo hash do conteúdo. O pin do `index.html` não foi tocado.

## Divergências e notas

1. **79, não 80.** A medição de hoje na base `d75aaacf` dá 29 cores (o plano contou 30). A diferença deve ser o F4d
   (#488): `git show 74b367eb -- static/mapa.css` tira exatamente um `fill: #fff8e8` (o creme do "0/1", que passou
   à tinta da carta) antes desta frente.
2. **"IM Fell English" foi para `--titulo-italico`, não para `--texto`.** O plano dizia "--titulo e --texto", mas
   `--texto` é EB Garamond: os letreiros do mar e da escala trocariam de face. `--titulo-italico` é exatamente
   "IM Fell English", Georgia, serif (já existe em `styles.css`). Só a reserva muda (sai o EB Garamond do meio).
3. **Laterais do painel no 2º passo mais perto.** 0,9rem → `--espaco-amplo` fazia o título "Ato 1: O mundo das
   masmorras" quebrar com uma palavra sozinha no painel de 18rem (1366, tela cheia do mapa-múndi; print em
   `lado-a-lado/` da 1ª rodada, corrigido em `acdb6639`). Com `--espaco` (0,75rem) nos dois eixos o título fica numa
   linha. Fora isso, todos os espaços foram para o passo mais perto.
4. **S17 e S18 só em parte.** A ordem era "as cores da carta migram para o token mais perto". Fiz isso até ΔE00 3
   (diferença que só se vê lado a lado). Acima disso o tom muda à vista, então os verdes da carta (6,1 e 7,4), o ouro
   dos botões de zoom `#e3c873` (4,3), o `--mp-ouro` (4,0), o `--mp-ouro-vivo` (4,8) e o letreiro da terra (4,7) ficaram
   literais e estão na tabela como **candidatos para a mesa** (cada um é um valor numa linha). A fonte do S18 (Georgia)
   foi migrada.
5. **S9 é a única troca de tom de propósito:** rumor violeta → `--mp-carmim`. É o token mais perto fora da família
   violeta (ΔE00 31,9; a família violeta é D3/D12). Precisa do olho do Erick: os prints estão em `lado-a-lado/*mundi*`
   (a carta da Cicatriz tem 5 linhas de rumor).
6. **Protocolo, por ordem do Caju:** sem `docs/fases/fase-*.md` e sem marcar `docs/mapa-do-que-falta.md` ("NÃO toque
   em nenhum outro arquivo"). O checkpoint vivo foi este RESUMO. Se a mesa quiser o item marcado, é uma linha no PR.
7. Ambiente: o Chrome completo (`CHROME=…/chrome-linux64/chrome`) aborta com "Socket path too long" quando o `TMPDIR`
   fica dentro da pasta de provas; os checadores rodaram com o Chromium headless padrão do Playwright (o mesmo das
   capturas).
