# RESUMO — F3 (tokens): `ux.css`, bloco 1 de 3 (cartão 108)

Branch local `caju/f3-ux-css` (worktree `rpg-f3-conta2-ux`, conta 2), base `a6a274d6` (main pós-#501).
**Sem push e sem PR**: a mesa publica. Checkpoint da fase: `docs/fases/fase-f3-tokens-ux-bloco1.md`.
Provas (persistentes): `~/workspace/orquestracao-claude/f3-ux-provas/`.

Commits (um por seção): `4a2c3563` doc da fase · `1479435e` topo + UX-1 (missão) · `43dbc40d` UX-2 (criação) ·
`7588e053` UX-3 (saguão e hub) · `ce18099c` UX-4 (telas secundárias) · checkpoints e este RESUMO. Só `static/ux.css` muda
(+ o doc da fase e este arquivo).

## Mapa de blocos

Medição de hoje na base (stylelint, `stylelint-tokens.config.cjs`): **656** avisos = 569 espaço, 73 raio, 10 cor, 4 fonte
(o plano media 659 = 572/73/10/4; as F4 tiraram 3 de espaço).

| Bloco | Seções (ordem do arquivo) | Linhas | Antes | Depois | Estado |
|---|---|---|--:|--:|---|
| **1** | topo (mesa espelho, menu ⋯, diálogos), **UX-1** missão, **UX-2** criação, **UX-3** saguão e hub, **UX-4** secundárias (login, rodapé SRD, Aparência, Loja, Runas, Perfil, Ficha da aventura, Changelog, Privacidade) | 1–901 | 233 (210 espaço, 21 raio, 2 fonte) | **45** (24 espaço, 19 raio, 2 fonte) | **feito** |
| 2 | UX-5 celular, D1, D2, D3, C1 Bestiário, UX5-01, UX5-02, UX5-03, UX5-04 | 902–1936 | 210 (168 espaço, 36 raio, 5 cor, 1 fonte) | — | a fazer |
| 3 | UX5-05, UX5-06, retestes de 10/12 e do staging, Aparência em abas, Fase 4.1 (Aventuras), Heróis e Técnicas, F4g | 1937–fim | 213 (191 espaço, 16 raio, 5 cor, 1 fonte) | — | a fazer |

**Global: 656 → 468.** Os 10 valores de cor medidos estão todos nos blocos 2 (5) e 3 (5): nenhum no bloco 1.
As linhas não mudaram de número (a migração troca valor dentro da linha), então os intervalos valem para a próxima conta.

## Trocas do bloco 1, por categoria

**Espaço: 196 declarações, 258 valores** (topo+UX-1 53/74, UX-2 68/86, UX-3 25/37, UX-4 50/61), passo mais perto:

| De → para | Valores | Desvio |
|---|--:|--:|
| 0,25rem → `--espaco-minimo` | 20 | 0 |
| 0,2rem / 0,15rem / 0,3rem → `--espaco-minimo` | 20 / 9 / 8 | +0,8 / +1,6 / −0,8 px |
| 0,35rem / 0,4rem → `--espaco-compacto` | 20 / 33 | +0,4 / −0,4 px |
| 0,5rem → `--espaco-grupo` | 26 | 0 |
| 0,45 / 0,55 / 0,6rem → `--espaco-grupo` | 8 / 4 / 26 | +0,8 / −0,8 / −1,6 px |
| 0,75rem → `--espaco` | 14 | 0 |
| 0,65 / 0,7 / 0,8 / 0,85rem → `--espaco` | 2 / 10 / 11 / 3 | +1,6 / +0,8 / −0,8 / −1,6 px |
| 1rem → `--espaco-amplo` | 27 | 0 |
| 0,9 / 1,15 / 1,2rem → `--espaco-amplo` | 5 / 1 / 2 | +1,6 / −2,4 / −3,2 px |
| 1,5rem → `--espaco-largo` | 7 | 0 |
| 1,4rem → `--espaco-largo` | 2 | +1,6 px |

Negativos viraram `calc(-1 * var(--token))` (l. 211, 281, 414, 595). Dentro de `calc(… + env(safe-area-inset-bottom))`
sem `var()` o literal também migrou (l. 171, 272, 316), como no #500. Tabela linha a linha: `f3-ux-provas/plano-sec{1..4}.txt`
(saída do `ferramentas/migrar.py`).

**Raio: 2.** `.tj-mapa` (l. 291) e `.tj-tecnica` (l. 294): `0.5rem` → `var(--botao-raio)` (o mesmo valor; desvio 0).
**Fonte: 0** (os 2 avisos são falso positivo, abaixo). **Cor: 0** (nenhum dos 10 está neste bloco).

## Literais que ficaram no bloco 1 (45 avisos), com motivo

- **Falso positivo F3.1, o portão ainda não aceita `var()` dentro de função (7):** l. 171, 272, 316 (`calc(var(--espaco-…) + env(…))`)
  e l. 211, 281, 414, 595 (`calc(-1 * var(--espaco-…))`). Já estão no token.
- **Literal fixado por teste (3), não mexi no teste (precedente do #499):** l. 121 `margin: 0 0 0.4rem; padding: 0.35rem 0`
  (`test_mesa_espelho_topo.py`), l. 782 `gap: 0.5rem` da `.aparencia-painel` (`test_ux4_secundarias.py`). Podem migrar num
  PR que atualize esses testes junto.
- **Acima de 1,5rem (5):** l. 21 `padding-bottom: 3rem`, l. 55 e 834 `padding-right: 2.75rem` (= altura do "×"; candidato a
  `var(--toque)`, mas isso é troca semântica, fora da regra), l. 633 `padding: 1.6rem`, l. 883 `gap: 2rem`.
- **Equidistantes de 1 e 1,5rem (3):** l. 257 `1.25rem` (o resto da declaração migrou), l. 361 `gap: 1.25rem`, l. 579 `padding-top: 1.25rem`.
- **Abaixo de 0,15rem (5):** l. 298 `0.1rem`, 355, 385, 464, 578 `0.1rem` (ajuste fino livre pela F3.0).
- **px ≠ 16 (1):** l. 832 `margin: -1px` (encosto do sublinhado da aba).
- **Raio (19):** `50%` ×9 (círculo, falso positivo F3.1) e `999px` ×10 (pílula). Conferi: não existe token de pílula
  em `styles.css` (só `--botao-raio` e `--cartao-raio`); o `rankings.css` tem `.rk-pilula` mas sem token. Nada duplicado.
- **Fonte (2):** l. 93 `clamp(1.1rem, 1.2rem + 0.6vw, 1.7rem)` e l. 421 `0.9em` (falsos positivos F3.1). Nenhum
  `font-family` literal no bloco.
- `var(--respiro, 1rem)` (l. 869, 890, 892, 897): fallback de token, o portão não acusa; ficou.

Intocado de propósito: F4b (`text-wrap`), F4c (foco sem shift), F4d (`.carta-status`), F4e (ponto `.ao-vivo`), F4f (faixa do
rank), F4g (bloco de leitura no fim) — todos fora das linhas trocadas ou sem valor de espaço.

## Provas

- **stylelint** (`stylelint-antes.json` → `stylelint-depois.json`, contagem por bloco em `ferramentas/contar.py`):
  global 656 → 468; bloco 1 233 → 45; blocos 2 e 3 iguais (210 e 213).
- **Estilos computados e prints** (`ferramentas/capturar.mjs`, servidor falso porta 8841, Chrome headless do pw-avr):
  17 telas do bloco 1 — acesso (entrar e criar conta), changelog, privacidade, saguão/Heróis, Aventuras, Loja, Aparência,
  Perfil, criação etapas I, II, IV e V (conta sem herói), missão, folha da missão (só celular), Ficha da aventura, mapa em
  tela cheia — × 360×640, 412×892, 1366×768 = **50 vistas**. Na mesma página e no mesmo estado, troca só o `<link>` do
  ux.css: A (base) → B (ramo) → A' (base de novo). **50/50 estáveis (A = A')**; 17.699 nós; **1.868 propriedades
  diferentes, todas de padding/margin/gap e todas do arredondamento da tabela acima (≤ 3,2 px)**; **0 em cor, fonte,
  família e raio**; nenhuma página rola de lado (A e B). `comparacao.txt`; prints em `antes/`, `depois/`, `lado-a-lado/`.
  A maior diferença visível: `.auth-comunidade` sobe 3,2 px (margem 1,2 → 1rem) no login.
- **pytest**: os 68 arquivos de `tests/` que leem CSS (`test_ux1…ux5*`, `test_design_d1–d3`, `test_mesa_espelho_topo`,
  `test_peso_do_front`, `test_csp_estilo`, `test_paleta_fixa`, `test_cota_estaticos`, …): **751 passed** (`pytest-css.log`).
- **Checadores de tela** (ramo × base, mesmo script, servidor falso de cada um): ver tabela abaixo.
- **Peso**: primeira tela (método de `test_peso_do_front`, minificado + gzip) **243.549 → 243.611 B (+62 B)**; ux.css
  30.329 → 30.392 B. Teto 240 KB (= 245.760 B) segue respeitado. Ver divergência 1.

  Passo 4 (rodada focada de novo, sobre o head `127c8900`): os 42 arquivos `test_ux*` + os que leem `ux.css` +
  `test_csp_estilo` + `test_peso_do_front` + os de estáticos: **342 passed** (`pytest-p4.log`, lista em `logs/pytest-p4-arquivos.txt`).

| Checador (`scripts/ux/`) | Telas do bloco 1 | Ramo | Base `a6a274d6` | Leitura |
|---|---|---|---|---|
| `checar-criacao` | UX-2 | 104 OK, 0 falha | 104 OK, 0 falha | igual |
| `checar-herois-tecnicas` | UX-3 (saguão/Heróis) | 108 OK, 0 falha | 108 OK, 0 falha | igual |
| `checar-ci` | topo, mesa, UX-1 | 199 OK, 0 falha | — | verde |
| `checar-aventuras` | UX-3 (Aventuras, mesa) | 286 OK, 0 falha | — | verde |
| `checar-secundarias` | UX-4 | 90 OK, 1 falha | 90 OK, 1 falha | **mesma falha nos dois**: "768x1024 aparência: abre pelo menu da conta e não cobre o avatar nem a aba Loja" → já existia |
| `checar-jogo` | UX-1 (missão) | 2 OK, 1 falha + para | 2 OK, 1 falha + para | **igual nos dois**: "card do próximo objetivo tem 'Seguir para cá'" e o diálogo do termo (`dialog.termo`) cobre o `.mp-expandir` → o checador não aceita o termo, já existia |
| `checar-saguao` | UX-3 | 1 OK e para | 1 OK e para | **igual nos dois**: `null.click` na l. 42 (seletor que não existe mais) → já existia |

Servidor falso de cada lado (`RPG_LLM_FAKE=1`, `CADASTRO_MAX_POR_IP=100`, banco e `TMPDIR` em `f3-ux-provas/`), Chrome
headless padrão do Playwright (pw-avr). Logs em `checadores-ramo/` e `checadores-base/` (a 1ª rodada, que caiu com a sessão,
em `rodada1/`); resumo em `logs/p4-{ramo,base}.txt` e `logs/checadores-{ramo,base}.txt`. Na 1ª tentativa do passo 4,
secundárias e jogo estouraram `goto` de 6 s nos dois lados porque o pytest rodava junto; repeti sem concorrência. O
`semear.py` reusa a conta `ux_jogador1` e quebra (`KeyError: 'id'`) no 2º uso do mesmo banco; semeei com conta nova
(`ux_p4_ramo`/`ux_p4_base`). **Nada que o ramo faz falhar e a base não.** `ci` e `aventuras` não foram repetidos na base
porque já passaram limpos no ramo.

## Divergências (nomeadas)

1. **O peso da primeira tela sobe 62 B (gzip).** A ordem pedia "não sobe". `var(--espaco-compacto)` é mais longo que
   `0.35rem` por natureza, e o ux.css está na primeira tela; não há como migrar 258 valores sem crescer. Mesma situação do
   #489 (+24 B). Folga até o teto: ~2,1 KB.
2. **3 literais fixados por teste ficaram** (l. 121 ×2, l. 782). Mudar os testes seria outra frente; seguir o #499.
3. **`0.5rem` de cartão → `--botao-raio`** (l. 291, 294): é o único token com o mesmo valor; o `--cartao-raio` (0,6rem)
   mudaria o desenho em 1,6 px. A mesa pode preferir `--cartao-raio` pela semântica.
4. **Desvios maiores que 1,6 px** (o passo mais perto manda): 1,15rem → amplo (−2,4 px, botão "Agir" no computador,
   l. 208) e 1,2rem → amplo (−3,2 px: `#jogo .diario-linha` l. 238 e `.auth-comunidade`).
5. A medição de hoje (656) difere da do plano (659) em 3 avisos de espaço que as F4 já tiraram.
6. **Três checadores não dão verde nem na base** (`secundarias` 1 falha, `jogo` e `saguao` param no meio). O defeito está
   no checador ou na tela de antes, não neste PR. Não mexi neles: consertar é outra frente.
