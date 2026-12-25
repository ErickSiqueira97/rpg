# Exceções registradas do `static/rankings.css`

F3 rankings, PR de espaço/medidas: fecha a varredura F3 (o `rankings.css` era o único arquivo grande que
ainda não tinha passado por ela). Mesmo molde do `excecoes-gravura.md`. Desenho não se migra: ele se
classifica e se registra aqui como exceção intencional, com o motivo. Este registro não autoriza copiar o
valor pra outro lugar (Padrão anti-IA, §6).

Há dois registros, e os dois valem:

1. **Este documento**: a lista completa, por grupo, com a função, a contagem, os seletores e o motivo.
2. **O override da trava**: `scripts/anti-ia/stylelint-tokens.config.cjs`, bloco `excecoesRankings`,
   aplicado só a `**/rankings.css`. Ele cobre os grupos que o stylelint de tokens acusa (§ R1–R6).
   Cada bloco de lá aponta pra seção daqui. A exceção é **um valor nomeado por propriedade**: um valor
   fora da lista continua acusando, mesmo numa propriedade vizinha.

Os grupos de geometria que a config de tokens **não mede** (dimensões, fios, posição, traço de SVG,
filtros) não viram alerta. Por isso entram só aqui, na seção G.

## Como as contagens foram medidas

As contagens vêm do fonte `static/rankings.css` no head da frente. O inventário da Sol mediu a folha
servida, que não reflete a main. A régua é o stylelint da casa no fonte.

- **Partida** (main `87986fc1`): **106 achados**: gap 50 · padding 20 · padding-inline 6 ·
  padding-bottom 4 · padding-top 2 · margin 3 · margin-top 2 · margin-bottom 1 · border-radius 5 ·
  color 6 · fill 4 · border-color 2 · stroke 1.
- **Pedaço**: o plugin acusa só o 1º valor fora do token em cada declaração. A cada rodada, os pedaços
  migrados ou exceptuados saíram e o stylelint rodou de novo, até não aparecer pedaço novo.
- **Seção G**: literais numéricos diferentes de zero, contados fora de `var()`, `color-mix()`, `rgb()`,
  `env()` e `url()`, sem hex, sem as custom properties (`--*`) e sem os números sem unidade de
  `repeat()`/`fr`. Ferramenta (fora do repositório):
  `rankings-medidas-provas/ferramentas/geometria.py`.

**Fechamento:** os 93 achados de espaço/medida da partida são 93 declarações. 78 saíram só com
migração pra token (troca direta com desvio ≤1,6px e micro-espaço que sobe pra `--espaco-minimo` sem
deformar). As outras 15 levam 16 pedaços de exceção nos § R1–R6. Duas delas (o respiro do painel e a
reserva das setas) tiveram os demais pedaços migrados. Rodando o stylelint da casa no arquivo, saem **13 achados, todos de cor e todos com dono**
(ver "Fora do registro").

## Grupos que o stylelint acusa (override da trava, § R1–R6)

| § | Grupo | Pedaços | Declarações | Valores nomeados |
|---|---|---:|---:|---|
| R1 | fio de desenho | 4 | 3 | `padding` `0.1rem` `0.05rem`, `gap` `2px` |
| R2 | 1,25rem de componente (com dono) | 1 | 1 | `gap` `1.25rem` |
| R3 | reserva de layout | 1 | 1 | `padding-bottom` `2.4rem` |
| R4 | proporção de layout | 2 | 2 | `padding-inline` `7%` `4%` |
| R5 | token composto | 3 | 3 | `clamp()`/`calc()` só com tokens, `vw` e `env()` |
| R6 | círculo | 5 | 5 | `border-radius` `50%` |
| | **total no override** | **16** | **15** | |

### R1 · fio de desenho

- **Função:** o fio entre o emblema ou a letra e a borda do chip, e o vão entre desenhos encostados.
- **Seletores:** `.rk-chip` (`padding: 0.1rem var(--espaco-grupo) 0.1rem var(--espaco-minimo)`, 2 pedaços),
  `.rk-opcao-selo` (`padding: 0.05rem var(--espaco-grupo)`), `.rk-escudos` (`gap: 2px`).
- **Motivo:** o valor fica abaixo do menor passo (`--espaco-minimo`, 4px), e subir até ele muda 2,4px ou
  mais, acima do teto de 1,6px. No chip da liga, a altura soma na linha da lista (emblema de 1,25rem +
  fio): subir engorda a linha inteira. Os escudos são uma fileira desenhada, que se lê como uma figura só.
- **Ficaram de fora deste grupo** (decisão da mesa, viraram token): a nota da temporada, o selo, o vão de
  Minha posição, o do número da lista e o da placa do perfil, todos `0.1rem` → `--espaco-minimo`.

### R2 · 1,25rem de componente (com dono)

- **Seletor:** `.rk` no computador (`@media (min-width: 64rem)`), `gap: 1.25rem var(--espaco-largo)`. É o
  vão entre a fileira das ligas e o par Minha posição/lista.
- **Motivo:** 20px fica a 4px de `--espaco-amplo` e de `--espaco-largo`, sem passo a ≤1,6px.
  Arredondar seria mudança visual. É o mesmo caso do § B3 da gravura e fica com dono até a mesa
  decidir. O vão entre as colunas já migrou (`--espaco-largo`).

### R3 · reserva de layout

- **Seletor:** `.rk-perfil-topo` (`padding-bottom: 2.4rem`).
- **Motivo:** é o espaço guardado sob o banner pro avatar de 4,5rem que pendura nele. A medida segue a
  do avatar, não um passo de espaçamento, e passa de 1,5rem (Padrão §1). Na prévia da vitrine, o mesmo
  papel coube na escala (`1.6rem` → `--espaco-largo`, desvio de 1,6px).

### R4 · proporção de layout

- **Seletores:** `#lobby .rk-ligas .carrossel:not([data-grade]) .carrossel-trilho`, com `padding-inline: 7%`
  e `4%` (no `@media (max-width: 26rem)`).
- **Motivo:** é a espiada dos cartões vizinhos no carrossel, medida em fração da largura. Em 360px, o 4%
  é o que deixa o texto do cartão caber em 220px. Trocar por um passo fixo mudaria a espiada conforme o
  aparelho.

### R5 · token composto

- **Seletores:** `#lobby #tela-rankings` (`padding: … clamp(var(--espaco), 3vw, var(--espaco-largo)) …`),
  `#lobby .rk-ligas .carrossel-bolinhas` no celular (`padding-inline: calc(var(--toque) + var(--espaco-minimo))`,
  a reserva das setas) e `.rk-vitrine-rodape` (`padding-bottom: calc(var(--espaco-grupo) + env(safe-area-inset-bottom))`).
- **Motivo:** só tokens, `vw` e área segura do aparelho (Padrão §1: `var()` dentro de `calc()`). O plugin
  acusa toda função (`ignoreFunctions: false`), por isso cada string fica nomeada.

### R6 · círculo

- **Seletores:** `.rk-assento-botao`, `.rk-vd-bola`, `.rk-avatar`, `.rk-foto-opcao`, `.rk-recorte-mascara`.
- **Motivo:** `border-radius: 50%` é a exceção de círculo do Padrão §1.

## G · Grupos fora do stylelint (só registro documental)

A config de tokens não mede estas propriedades, então elas não viram alerta. Ficam registradas pra quem
vier depois não "migrar" desenho por engano.

| G | Grupo | Literais | Exemplos |
|---|---|---:|---|
| G1 | dimensão de desenho | 118 | emblemas 6/4,5/3,5rem, avatares 2,25–5rem, pódio (degraus 2–3,6rem), lasca e trono 1–3,5rem, banner 6/3,5rem, colunas da linha (2rem 2,25rem) |
| G2 | fio e anel | 58 | bordas de 1px/1,5px/2px, anel do avatar (`0 0 0 2px`/`4px`), foco (`3px` + `2px`), véu do recorte (`999px`) |
| G3 | posição | 26 | arco das cadeiras (`translateY(0.5rem/0.18rem)`), emblema do pódio (`-0.9rem`/`-0.5rem`), âncora (`4.4rem` + área segura), `top: 4rem` da coluna presa |
| G4 | traço de SVG e letra do dado | 8 | `stroke-width` 0,7–1,6, `font: 400 7px` (unidade do viewBox do dado) |
| G5 | filtro e brilho | 29 | sépia dos emblemas, `drop-shadow`, opacidades dos vizinhos e do vazio |

### G1 · dimensão de desenho: o que é toque e o que é proporção

- **Altura de toque real já em token:** `.rk-jogar`, as abas e pílulas, `.rk-placa`, `.rk-opcao`, o
  `summary` da vitrine, `.rk-foto-enviar`, `.rk-foto-opcao` e `.rk-pilula-hub` usam `min-height: var(--toque)`.
- **`.rk-assento-botao` (cadeira do Trono):** o círculo de 1,9rem é proporção do arco (5 cadeiras por
  fileira num cartão de 220px) e fica. O alvo do dedo, não: um `::after` leva a área de toque a `--toque`
  (medido: 30,4px de desenho, ~44px de toque). Entre as duas fileiras, as áreas se sobrepõem em até
  ~6px, e a fileira de baixo ganha nessa faixa.
- **Proporção que não migra:** os avatares (lista 2,25rem, duelo 2rem, pódio 3,5/4,25rem e 4/5rem no
  computador, perfil 4,5rem, prévia 3,25rem, galeria 2,75rem), os emblemas, a lasca, o trono, o banner e
  os degraus do pódio (2,6/3,6/2rem).
- **Medida de componente que não é toque nem passo:** a linha da lista (`min-height: 3.25rem`), o selo
  (`min-height: 1.6rem`, não é clicável), o ponto do carrossel no celular (`width: 2rem`: 7 pontos e 2
  setas de `--toque` precisam caber em 360px) e o pip (`height: 0.85rem`).

## Fora do registro (segue acusando, com dono)

Os **13 achados de cor** ficam acusando de propósito. O dono é a frente de cor dos Rankings, que entra
depois do merge do #541 (Dourado), porque os dois mexem nos mesmos acionáveis:

- `color: #1b140d` ×6: `.rk-fita-voce`, `.rk-assento-botao`, `.rk-vd-bola[data-resultado="vitoria"]`,
  `.rk-jogar`, `.rk-podio-degrau`, `.rk-foto-enviar`;
- `border-color` ×2: `#a8822a` (`.rk-pip-cheio`; é exatamente `--fixo-ouro`, mas não está numa declaração de
  espaço) e `#7d6247` (`.rk-vd-bola` vitória);
- `fill` ×4: `#cfa94a` (`.rk-escudo-cheio`, ouro vivo sem token exato) e as misturas
  `color-mix(… var(--ouro) 30% …)` (`.rk-lasca-corpo`), `color-mix(… var(--tinta) 8% …)` (`.rk-lasca-apagada`) e
  `color-mix(… var(--sepia) 25% …)` (`.rk-dado-corpo`), que podem virar § de mistura só de tokens na frente de cor;
- `stroke: #7d6247` ×1 (`.rk-escudo-cheio`).
