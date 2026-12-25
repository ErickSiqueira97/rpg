# F3 — Fechamento do cartão 119: exceções permanentes registradas

Frente de fechamento da varredura F3 de tokens (cartão 119, pareado com o
cartão 20). Base: main `c4c71a6c` (#571). Branch `caju/cartao119-excecoes`.

O inventário de valores com token EXATO esgotou nas fatias anteriores
(#555, #558, #559, #570, #571 e as fatias do Goose). Este documento registra
a decisão da mesa pra cada exceção nomeada que restou, conferida valor a
valor na main acima:

- **Espaçamento fora da escala F3** (0,25/0,375/0,5/0,75/1/1,5 rem): migrou
  pro degrau mais próximo quando a diferença ficou em ≤0,1 rem (tabela de
  migrações no relatório da frente). O que distava mais que isso virou
  exceção permanente abaixo.
- **Token exato dentro de `calc()`/shorthand que a régua não acusa**:
  migrou com Δ0 (arvore.css:77 e hud-missao.css).
- **Sem token equivalente**: exceção permanente, justificada item a item.

Exceção permanente = valor nomeado que FICA literal de propósito. Não serve
de modelo pra repetir o valor em outro lugar; valor novo fora de token
continua acusando na régua e na trava do Padrão.

## pos-partida.css

| Linha | Valor | Motivo |
|---|---|---|
| 37 | `color: #1b1006` (`.pp-selo-sobe, .pp-selo-liga`) | Nenhum token tem esse valor (vizinhos: `--fixo-breu` #120d08, `--fixo-noite` #1d160d, `--fixo-tinta` #2b1d12). Tinta escura sobre o ouro fixo do selo: o fundo não segue tema, a letra também não. |
| 48 | `color-mix(in srgb, var(--carmim) 60%, var(--fixo-neve))` | Composto só de tokens; não existe token único pro todo. Acusa só por ser função. |

## creditos.css

| Linha | Valor | Motivo |
|---|---|---|
| 4 | `margin-top: 1.75rem` (`.creditos-bloco + .creditos-bloco`) | Acima da escala; o degrau mais próximo (1,5 rem) dista 0,25 rem — acima do teto de 0,1 rem desta frente. Respiro entre blocos da página de rosto. |

A linha 3 (`padding: 0.25rem 0 1rem`) NÃO é exceção: é a fatia 2b do
cartão 20 (PR #559, aberto), que migra os dois componentes pros tokens
exatos quando mergear.

## vida-nivel.css

| Linha | Valor | Motivo |
|---|---|---|
| 4 | `padding: 1.25rem 1.25rem 1.4rem` (`dialog.vida-nivel`) | O 1,25 rem é o respiro "com dono" (§ B2/B3 do gravura, § U2 do ux, § R2 do rankings, § A3 do admin): 0,25 rem de qualquer degrau, arredondar é mudança visual. O 1,4 rem companheiro fica com a declaração. |
| 13 | `font-size: 38px` (`.vida-dado[data-estado="caiu"] .vida-dado-valor`) | A escala `--fs-*` vai até 1,25 rem (20 px); 38 px é o número do dado caído, tamanho de arte sem token. |
| 18 | `color: #e9c97b` (`.vida-nivel-face`) | Nenhum `--fixo-*` igual (vizinhos: `--fixo-ouro-areia` #d8b86a, `--fixo-ouro-palido` #d1ae5e); `--ouro` varia por tema e a face do número assenta sobre a mesa, de cor fixa. |
| 29 | `border-radius: 0.9rem` (folha no celular) | `--raio` é 0,5 rem; não há token de raio de 0,9 rem. |
| 30 | `padding-bottom: calc(1.25rem + env(safe-area-inset-bottom))` | Composto com o 1,25 rem "com dono" acima, que não tem token; não monta só de tokens. |

## convite-mesa.css

| Linha | Valor | Motivo |
|---|---|---|
| 13 | `color: #f3d58a` (`.convite-mesa-titulo strong`) | Nenhum `--fixo-*` igual (vizinhos: `--fixo-ouro-palido` #d1ae5e, `--fixo-ouro-areia` #d8b86a, `--fixo-areia` #ddd0b0). Dourado do título do convite sobre o fundo fixo do cartão. |
| 14, 15 | `color: #d9c9a6` (`.convite-mesa-meta`, `.convite-mesa-rotulo`) | Idem: nenhum `--fixo-*` igual. |
| 18 | `margin: calc(-1 * var(--espaco-minimo)) calc(-1 * var(--espaco-compacto)) 0 0` | Já é só token: o `calc()` é o mecanismo da sangria negativa. Acusa só por ser função (mesmo tratamento dos § B7/U7). |

## recompensa.css

O stylelint do arquivo é 0: os hex abaixo são **fallbacks** dentro de
`var(--token, #hex)` — o valor que vale é o do token. Ficam registrados
por completude; nenhum tem `--fixo-*` exato pra virar fallback tokenizado.

| Valor | Ocorrências | Motivo |
|---|---|---|
| `#8b1e1e` | 3 (fallback de `var(--carmim, …)`, linhas 4, 27, 28) | Vizinho `--fixo-carmim` #8c1c22 não é igual. |
| `#6e5317` | 1 (fallback de `var(--ouro-texto, …)`, linha 8) | Nenhum `--fixo-*` com esse valor. |
| `#5b4a36` | 3 (fallback de `var(--tinta-suave, …)`, linhas 9, 11, 16) | Vizinhos `--fixo-sepia` #5a3f27 e `--fixo-terra` #7d6a4c não são iguais. |
| `#f4ead3` | 1 (fallback de `var(--papel, …)`, linha 11) | Vizinhos `--fixo-papel` #eee2c6, `--fixo-pergaminho` #eadfc4 e `--fixo-osso` #f4ecd8 não são iguais. |

## hud-missao.css

| Linhas | Valor | Motivo |
|---|---|---|
| 44, 58, 76, 112, 153 | `color: #ecdfc4` | Só casa com tokens que variam por tema/paleta (`--tinta` e cia.); nenhum `--fixo-*` igual. Trocar mudaria a cor num dos temas. |
| 73, 87 | `color: #d4bb98` | Idem (`--sepia`/`--sepia-claro`/`--tinta-suave` só têm esse valor num dos temas). |
| 80, 91, 101 | `color`/`stroke: #e07a7f` | Idem (`--carmim`/`--foco` variam por paleta). |
| 85, 86, 103 | `color`/`fill`/`stroke: #cfa94a` | Idem (`--ouro`/`--ouro-texto`/`--metal`/`--liga-cor` variam por tema). |
| 69, 181, 201 | `gap`/`padding`/`margin: 1.25rem` | O 1,25 rem "com dono" (mesmo motivo do vida-nivel:4): 0,25 rem de qualquer degrau. |
| 76, 134, 200 | `font-size: 0.9375rem` | A escala `--fs-*` tem 0,95/1 rem; sem exato. |
| 155, 206 | `font-size: 1.3rem` | A escala `--fs-*` tem 1,25/1,45 rem; sem exato. |
| 152, 185 | `border-radius: 50%` e `999px` | Sem token de raio igual (`--raio` = 0,5 rem); mesmo tratamento dos § B9/B11 e § U9/U11. |
| 42, 125 | `margin: calc(-1 * var(--respiro, 1rem))` | O 1 rem é **fallback** de `var(--respiro)`, não valor solto; não é migração. |
| 174 | `padding: calc(var(--espaco-amplo) + env(safe-area-inset-bottom))` | Composto só de token + `env()`; acusa só por ser função. |

## arvore.css

| Grupo | Motivo |
|---|---|
| `color-mix()` compostos (11 achados) | Misturas das variáveis locais `--arv-*` com tokens; sem token único pro todo. |
| `font-size` em px fora da escala `--fs-*` (8) | Tamanhos da teia/nós sem passo correspondente na escala de fonte. |
| Micro-espaços 0,1 rem (linhas 271, 293) e 0,05 rem (linha 200) | Fio de desenho, abaixo do menor passo: o degrau mais próximo (0,25 rem) dista 0,15/0,20 rem — acima do teto de 0,1 rem. Mesmo tratamento do § B1 (gravura), § R1 (rankings) e § A4 (admin). |
| `border-radius: 999px` e `50%` | Sem token de raio igual; mesmo tratamento dos § B9/B11. |
| Compostos com `env()`/`max()` | Funções de layout da teia; acusam por ser função. |

A linha 77 (`padding: … calc(var(--toque) + 1rem)`) NÃO é mais exceção:
o 1 rem era o `--espaco-amplo` exato e migrou neste fechamento. O `calc()`
só de tokens segue acusando como toda função (§ B7/U7).

## mapa.css

| Grupo | Motivo |
|---|---|
| Hexes de cena: `#e3c873`, `#b9a57f`, `#5a4f43`, `#2f4a4f`, `#6b4a2c`, `#e9f0dc`, `#4f6b3a`, `#3f5a2c`, `#e4ead3` | Cores da pintura do mapa (letreiros de mar/terra, nós visitados/bloqueados) sem `--fixo-*` igual; cor com dono da cena. |
| `color-mix()` compostos (9) | Misturas sobre os tokens fixos do mapa; sem token único. |
| `font-size` em px (6) | Letreiros desenhados no SVG, fora da escala `--fs-*`. |
| `border-radius: 50%` e `999px` | Sem token de raio igual. |
| Compostos com `env()` | Área segura do aparelho; acusam por ser função. |

## gravura.css

| Linha | Valor | Motivo |
|---|---|---|
| 2250 | `.banner-nevoa { fill: #4a4238 }` | **Deliberado anti-spoiler**, com dono (frente anti-spoiler): a névoa esconde a cena até a revelação. Não tocar. |

## Stylelint antes → depois (main `c4c71a6c` → head desta branch)

| Arquivo | Antes | Depois | Nota |
|---|---|---|---|
| celular.css | 6 | 0 | todos migrados |
| onboarding.css | 9 | 0 | todos migrados |
| creditos.css | 5 | 2 | restam a linha 3 (PR #559) e o 1,75 rem permanente |
| vida-nivel.css | 8 | 5 | restam as permanentes da tabela |
| hud-missao.css | 26 | 26 | os migrados são `background`, que a régua não acusa; Δ visual 0 |
| arvore.css | 29 | 29 | o migrado é componente de `calc()`, que a régua acusa como função; o literal saiu |
| pos-partida.css | 2 | 2 | permanentes da tabela |
| convite-mesa.css | 4 | 4 | permanentes da tabela |
| recompensa.css | 0 | 0 | fallbacks registrados |
| mapa.css | 35 | 35 | permanentes da tabela |
