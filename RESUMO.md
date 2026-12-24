# RESUMO — F3 (tokens): miolo de `ux.css` (cartão 108)

Branch `opencode/f3-ux-miolo`, base `e6eb36cc` (`cadeira-opencode`). Escopo: **`static/ux.css`, linhas 1937–2752**
(de `UX5-05 — layout do desktop e espaços`, inclusive, até imediatamente antes de `Redesenho de Heróis e Técnicas`).
Só esse arquivo e este RESUMO mudam: nenhum seletor, especificidade, `rankings.css`, `gravura.css`, JS ou pin foi tocado.
**Push feito:** `opencode/f3-ux-miolo` publicada em `origin` em `cdd07d6d` (sem PR; a mesa publica).

> **Stylelint (config da casa, contador local calibrado): arquivo 656 → 505; trecho 190 → 39.**
> Trecho: espaço 172 → 22, fonte 1 → 0, cor 2 → 2, raio 15 → 15.
> Arquivo: espaço 575 → 425, fonte 2 → 1, cor 6 → 6, raio 73 → 73.
> Foram **183 trocas** (182 valores de espaço + 1 `font-size`) em **155 declarações / 128 linhas**,
> todas pelo passo mais perto, com desvio máximo de **±1,6 px por valor migrado**.

## Medição antes/depois

O CLI `stylelint` e o arquivo `config/stylelint-tokens.config.cjs` **não existem neste checkout** (`npx --no-install stylelint`
falta o pacote; não há config com esse nome no repo nem nos worktrees). Para não inventar números, usei um contador local
que reproduz as regras documentadas da config da casa (`declaration-strict-value` sobre
`margin`/`padding`/`gap`/`scroll-margin`/`scroll-padding`/`font-size`/`font-family`/`border-radius`/`color`/
`background-color`/`border-color`, 1 aviso por declaração, ignorando `0`, `auto`, `none`, palavras-chave,
`var(...)` simples, `color-mix`, `clamp` e gradientes). Calibração: **admin.css 91 → 15** e **ux.css 656** no estado
base, idênticos aos números publicados nos RESUMOs das frentes anteriores (`e6eb36cc`, `3316b8e0`). Os números
abaixo são, portanto, equivalentes aos do stylelint da casa, medidos com o mesmo critério nos dois lados.

| Escopo | Antes (`e6eb36cc`) | Depois (`cdd07d6d`) | Δ |
|---|---:|---:|---:|
| `static/ux.css` inteiro (2835 linhas) | **656** (espaço 575, raio 73, cor 6, fonte 2) | **505** (espaço 425, raio 73, cor 6, fonte 1) | −151 |
| Trecho UX5-05 → antes de Heróis e Técnicas (1937–2752) | **190** (espaço 172, raio 15, cor 2, fonte 1) | **39** (espaço 22, raio 15, cor 2, fonte 0) | −151 |

## Checkpoint

- [x] 1. Inventário de tokens (`--espaco-*`, `--fs-*`, `--titulo`, `--texto`, `--botao-raio`, `--cartao-raio`, paleta fixa) e medição ANTES do arquivo e do trecho.
- [x] 2. Migração em commits pequenos **por seção** (11 commits de espaço + 1 de fonte), só valores.
- [x] 3. Contagem DEPOIS, tabela de trocas e lista de todos os literais restantes com motivo.
- [x] 4. Validação de sintaxe do CSS e testes focados que não dependem de `rcssmin`.
- [x] 5. `RESUMO.md` e push da branch.

## Trocas por categoria

### Espaço — 182 valores em 127 declarações (`--espaco-*` pelo passo mais perto)

Escala: `0,25rem = --espaco-minimo`, `0,375rem = --espaco-compacto`, `0,5rem = --espaco-grupo`,
`0,75rem = --espaco`, `1rem = --espaco-amplo`, `1,5rem = --espaco-largo`.
Negativos viraram `calc(-1 * var(--token))`. Desvio máximo por valor: **1,6 px** (`0,6rem → 0,5rem`,
`0,85rem → 0,75rem`, `0,15rem → 0,25rem`, `0,9rem → 1rem`, `1,1rem → 1rem`).

| Antes | Depois | Valores | Δ por valor | Algumas linhas |
|---|---|--:|--:|---|
| `-0,5rem` | `calc(-1 * var(--espaco-grupo))` | 1 | 0,0 px | 2376 |
| `-0,3rem` | `calc(-1 * var(--espaco-minimo))` | 1 | +0,8 px | 2612 |
| `0,15rem` | `--espaco-minimo` | 2 | +1,6 px | 2004, 2445 |
| `0,2rem` | `--espaco-minimo` | 20 | +0,8 px | 1956, 1957, 1993, 2029, 2309, 2310, 2672… |
| `0,25rem` / `.25rem` | `--espaco-minimo` | 23 | 0,0 px | 1942, 1945, 2000, 2001, 2031, 2330, 2376, 2719… |
| `0,3rem` | `--espaco-minimo` | 15 | −0,8 px | 1959, 1964, 2028, 2125, 2307, 2643 (3×)… |
| `0,35rem` | `--espaco-compacto` | 16 | +0,4 px | 1954, 1977, 1987, 2039, 2286, 2506, 2731… |
| `0,4rem` | `--espaco-compacto` | 21 | −0,4 px | 1942, 2001, 2040, 2295, 2383, 2448, 2512… |
| `0,45rem` | `--espaco-grupo` | 5 | +0,8 px | 1954, 1968, 1993, 2452, 2545 |
| `0,5rem` | `--espaco-grupo` | 20 | 0,0 px | 1977, 2011, 2126, 2159 (2×), 2272, 2731… |
| `0,6rem` | `--espaco-grupo` | 17 | −1,6 px | 2029, 2041, 2196, 2376, 2452, 2612… |
| `0,7rem` | `--espaco` | 3 | +0,8 px | 1987, 2545, 2551 |
| `0,75rem` | `--espaco` | 12 | 0,0 px | 2036, 2095, 2293, 2438, 2671, 2747… |
| `0,8rem` | `--espaco` | 4 | −0,8 px | 2143, 2157, 2582, 2601 |
| `0,85rem` | `--espaco` | 2 | −1,6 px | 1968, 2702 |
| `0,9rem` | `--espaco-amplo` | 5 | +1,6 px | 1954, 2036, 2294, 2524, 2680 |
| `1rem` | `--espaco-amplo` | 12 | 0,0 px | 1977, 2010, 2063 (2×), 2097, 2408, 2685… |
| `1,1rem` | `--espaco-amplo` | 1 | −1,6 px | 2611 |
| `1,5rem` | `--espaco-largo` | 2 | 0,0 px | 2399, 2404 |

### Fonte — 1 → 0 no trecho

- Linha 2464 (aba do lobby ≤ 26rem): `font-size: 0,6875rem` → `var(--fs-xs)` (`0,75rem`, **+1 px**, o passo mais
  perto: `--fs-xs` fica a 1 px e `--fs-sm` a 3 px). `font-family` do trecho já estava todo em `var(--titulo)` /
  `var(--texto)`; `clamp()` e `em` não aparecem em `font-size` no trecho.

### Cor — 2 → 2 (nada migra)

- Linhas 2144 e 2149: `color: #fff` nos botões de marca (Discord / WhatsApp). É cor de decisão de produto
  (branco puro sobre a cor da marca), sem hex igual na paleta; `--fixo-osso`/`--fixo-nata`/`--fixo-neve` tingiriam
  o texto de creme. Fica literal e listado abaixo.

### Raio — 15 → 15 (nada migra)

Não há no trecho nenhum `border-radius` igual a `--botao-raio` (`0,5rem`) ou `--cartao-raio` (`0,6rem`) fora dos
que já usam o token. O `0,55rem` do chip (`1968`) fica a 0,8 px de ambos (ponto médio, sem equivalente).

## Literais que ficaram, com motivo (39 no stylelint do trecho)

### Espaço (22 declarações)

| Linha | Valor | Motivo |
|---|---|---|
| 1993 | `padding: … 0 0.12rem` | Abaixo de 0,15rem: livre |
| 2003, 2234, 2473, 2510 | `0.1rem` (gap / margin) | Abaixo de 0,15rem: livre |
| 2069, 2081 | `column-gap: calc(var(--espaco) * 2)` | `var()` dentro de `calc()`: livre pela F3.1 |
| 2089 | `scroll-margin-bottom: calc(4.5rem + env(safe-area-inset-bottom, 0px))` | Acima de 1,5rem e `calc()` com `env()` |
| 2089 | `scroll-margin-top: 3.5rem` | Acima de 1,5rem |
| 2094 | `column-gap: 3rem`; `margin: 3rem auto 2.5rem` | Acima de 1,5rem |
| 2354 | `scroll-padding-bottom: calc(var(--acao-altura, 7.5rem) + 0.5rem)` | `var()` dentro de `calc()` |
| 2376 | `margin: 0 0 0 calc(-1 * var(--espaco-grupo))` | `var()` dentro de `calc()` (era `-0.5rem`) |
| 2408, 2541, 2700, 2703 | `1.25rem` | Equidistante de `1rem` e `1,5rem`: livre |
| 2512 | `padding-left: 1.2rem` (lista do Caderno de Treino) | **Divergência 1** (ver abaixo) |
| 2531 | `scroll-padding-bottom: calc(var(--barra-baixo, 0px) + 1rem)` | `var()` dentro de `calc()` |
| 2581 | `padding: 0 0.4em` | `em`: livre |
| 2612 | `margin: calc(-1 * var(--espaco-minimo)) 0 0` | `var()` dentro de `calc()` (era `-0.3rem`) |
| 2706 | `scroll-margin-top: 5rem` | Acima de 1,5rem |

### Cor (2 declarações)

| Linha | Valor | Motivo |
|---|---|---|
| 2144, 2149 | `color: #fff` | Branco puro dos botões de marca (Discord, WhatsApp): decisão de produto, sem token de mesmo hex |

### Raio (15 declarações)

| Linha | Valor | Motivo |
|---|---|---|
| 1962 | `border-radius: 2px` | `px ≠ 16`, barra de XP de 3 px de altura; sem token |
| 1968 | `border-radius: 0.55rem` | Sem token equivalente (ponto médio entre `--botao-raio` e `--cartao-raio`, 0,8 px de cada) |
| 1977, 2126, 2196, 2203, 2208, 2480, 2672, 2674 | `border-radius: 999px` | Pílula: não existe token de pílula (#455/#460, A79) |
| 2233 | `border-radius: 1rem` | Sem token equivalente (abas da Loja) |
| 2234 | `border-radius: 0.75rem` | Sem token equivalente (aba da Loja) |
| 2482, 2687 | `border-radius: 50%` | Círculo: falso positivo da F3.1 |
| 2581 | `border-radius: 0.25rem` | Sem token equivalente (selo de rank) |

Fora do contador e sem mudança: hex em `color-mix()`, `linear-gradient()`, `box-shadow`, `text-shadow` e `filter`
(`#fff`, `#000`, `#241538`, `#e8a81c`, `#efe4cc`), e `font:` abreviado com `var(--fs-*)`.

## Divergências e ressalvas

1. **Linha 2512 (`padding-left: 1.2rem`):** fica literal de propósito. O passo mais perto é `1rem`
   (`--espaco-amplo`, −3,2 px), acima da tolerância de ±1,6 px por valor, e se trata da indentação dos marcadores
   de lista do Caderno de Treino — reduzir 3,2 px pode encostar o marcador no texto. Mesma exceção documentada
   no RESUMO do admin (`0,15rem`, linha 60).
2. **Linha 2464 (`font-size: 0,6875rem → --fs-xs`):** +1 px no rótulo da aba a ≤ 26rem. É o passo mais perto pela
   regra de fonte; o comentário da regra ("o rótulo encolhe um pouco para caber inteiro") e o checador
   `checar-rankings.mjs` (que testa rótulos cortados em 360×640) devem ser conferidos na mesa com navegador.
3. **Medição com contador local:** o stylelint da casa não estava instalado neste checkout; o contador foi calibrado
   contra os totais publicados, mas a reprodução exata do `stylelint-tokens.config.cjs` deve ser confirmada pela mesa
   ao rodar o config oficial (`ferramentas/stylelint-tokens.config.cjs` das frentes anteriores).

## Provas

- **Commits (12, todos em `static/ux.css`, um por seção + 1 de fonte):** `0b5bc1c5` UX5-05, `158f9108` UX5-06,
  `7ef080ca` Reteste 10/12 HUD, `54a34824` Reteste 10/12 · 04, `3b34ea4c` Ajuste 10/12 · 01,
  `31a458b1` Ajuste 10/12 · 02, `216d0c34` Staging · 02, `ae6243ce` Staging · 03,
  `c2145bf0` Staging 14c5fb7 polimentos, `402f402a` Aparência em abas, `021d6e50` Fase 4.1,
  `cdd07d6d` rótulo da aba em `--fs-xs`. As seções "Reteste de 10/12 · 02" e "Reteste do staging · 04" não
  tinham literais de espaço/fonte/raio/cor dentro do contador.
- **Sintaxe:** chaves `1706 { / 1706 }`, parênteses `2795 ( / 2795 )`, sem alteração de seletores ou linhas.
- **Testes focados rodáveis neste ambiente:** `pytest -q tests/test_csp_estilo.py tests/test_ux5_icones.py` →
  **7 passed**. A suíte ampla dos 37 arquivos de `tests/` que citam `ux.css` não pôde coletar neste checkout
  (201 erros de coleta por `ModuleNotFoundError: rcssmin` no `.venv`, dependência de `app/estaticos.py`), e os
  checadores de tela `scripts/ux/*.mjs` não rodaram porque `playwright` não está instalado no `node` local.
  Essas provas ficam para a mesa/CI.
- **Push:** `git push origin opencode/f3-ux-miolo` concluído; `refs/heads/opencode/f3-ux-miolo` em `cdd07d6d`.
