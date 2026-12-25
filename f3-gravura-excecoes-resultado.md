# F3 gravura.css · PR 3 (registro de exceções da geometria + interface disfarçado): resultado (conta 3)

**Estado: FECHADO (25/12).** Branch `caju/f3-gravura-excecoes`, base `2d54842d`. Sem push.

## Checkpoint (atualizado a cada passo)

- [x] Brief, Padrão, inventário da Sol, relatórios dos PRs 1–2, trava e config lidos.
- [x] Stylelint da casa na base: **218** (espaço 136 · cor 46 · raio 25 · fonte 11), conferido.
- [x] Mecanismo testado: `overrides` com `files: ["**/gravura.css"]` casa nos dois contextos da trava
      (cwd do worktree e cópia da base em `/tmp`); o override **substitui** as opções da regra (tem de
      repetir a lista de propriedades e a mensagem); `ignoreValues` em hash é procurado pela **string exata**
      da entrada de propriedade da lista; string simples vira regex ancorada e escapada (valor exato);
      cada pedaço do valor é checado e o 1º que falha é o achado.
- [x] Classificação dos 218 alertas = 246 pedaços / 122 pares (o plugin só mostra o 1º pedaço por declaração;
      esgotado com `../tmp-testes/exc/fer/esgotar.py`).
- [x] Parte A espaço: commit `eca97dc2` (6 trocas). Parte A toque: commit `60229ae7` (48 `min-height`).
- [x] Parte B config: commit `35a5c823`, override com 116 pares, 0 mortos; stylelint 16.26.1 e 18.3 → **2** (com dono).
- [x] Achado 3627 (`.amigo-cartao.amigo-online`, `border-color` color-mix `--ouro`/`--filete`): **resolvido** pelo override
      valor a valor (§ B15, só a string exata, só `border-color`); provado que `--ouro 60%` e `outline-color` com a
      mesma string seguem acusando. Stylelint 16.26.1 e 18.3 → **1** (`.banner-nevoa` 2250, pendência anti-spoiler, intocado).
- [x] Parte B documento `scripts/anti-ia/excecoes-gravura.md`: § B1–B15 (240 pedaços com dono + 1 `.banner-nevoa`)
      e seção G (fora do stylelint), reancorada no fonte e na base; papel pautado e faixa do rank como decididas.
- [x] Desvio: `test_regressao_celular.py:45` pina `calc(var(--grupo-acao-altura, 13rem) + 0.5rem)`; a troca desse
      `0.5rem` (Parte A, `eca97dc2`) foi **desfeita** (linha volta byte a byte à base) e a string vai pro § B5. Parte A espaço = 5 trocas.
- [x] Verificação: stylelint 218 → **1** (16.26.1 e 18.3); trava `--base 2d54842d` exit 0 (6 → 1, melhorou);
      paleta + peso 6 passed; peso 244.336 → 244.324 B (−12 B; `gravura.css` 35.457 → 35.444 B gzip); 31 arquivos
      focados 293 passed; ruff ok; catraca exit 0.
- [x] Prova visual: 42 vistas do jogo + 6 de entrada, A/B na mesma página, todas estáveis (ver § g).
- [x] Relatório fechado.

## (a) Parte A: migrações (`static/gravura.css`)

| Bloco | Commit | Trocas | Tipo | Renderizado |
|---|---|---:|---|---|
| Altura de alvo de toque | `60229ae7` | 48 | `min-height` 2,75rem (46) e 44px (1) → `--toque`, 3rem (1) → `--toque-fino`. Só em botão, link, aba, summary, campo e label que envolve input | **idêntico** (0 caixa mudou nas 48 vistas) |
| `.gravura details` | `eca97dc2` | 1 | `margin` 0.9rem → `--espaco-amplo` | 14,4 → 16px (+1,6) |
| `#jogo #acao button[type="submit"]` e `#duelo #duelo-acao button[type="submit"]` | `eca97dc2` | 2 | `padding` 1.6rem → `--espaco-largo` | 25,6 → 24px (−1,6) |
| `#jogo .marcos li` | `eca97dc2` | 1 | `padding` 0.3rem → `--espaco-minimo` | 4,8 → 4px (−0,8) |
| Moldura do log | `eca97dc2` | 1 | `calc(var(--espaco-compacto) + 6px)` → `--espaco` | 12px = 12px, **idêntico** |
| ~~Reserva da barra de ação da mesa~~ | `eca97dc2` → desfeita em `f9a2643f` | 0 | `+ 0.5rem` → `--espaco-grupo` foi revertido | a linha voltou byte a byte à base |

Total: **53 trocas** (48 de toque e 5 de espaço). Nenhuma cor nem raio migrou nesta leva. Os 46 alertas de cor
que restavam são misturas só de tokens ou cores com dono dos PRs 1–2 (§ B12–B15). Os 25 de raio são círculo,
moldura ou pílula (§ B9–B11). Nenhum fica a ≤1,6px de `--raio` (8px).

## (b) Lista completa de exceções e motivos

Fonte: `scripts/anti-ia/excecoes-gravura.md`, que tem função, exemplos de seletor e motivo por grupo. As
tabelas estão reproduzidas abaixo.

**Grupos que o stylelint acusa (override da trava):**

| § | Grupo | Pedaços | Declarações | Valores nomeados |
|---|---|---:|---:|---|
| B1 | micro-espaço de gravura | 47 | 43 | `0.05rem` `0.1rem` `0.12rem` `1px` `2px` `3px` |
| B2 | respiro 1,25rem de bloco de gravura | 13 | 13 | `1.25rem` |
| B3 | 1,25rem de componente (com dono) | 5 | 5 | `1.25rem` |
| B4 | respiro de página e cerimônia | 9 | 8 | `1.75rem` `2rem` `2.25rem` `2.5rem` `2.75rem` `-2.75rem` |
| B5 | reserva de layout | 7 | 7 | `1.75rem` `4.2rem` `5rem` `4.5rem` `55vh` `calc(4.6rem + env(...))` `calc(var(--grupo-acao-altura, 13rem) + 0.5rem)` |
| B6 | medida relativa à letra | 53 | 30 | `0.08em`–`1.2em`, `0.5lh`, `font-size` `0.7em`–`1em` |
| B7 | token composto | 27 | 26 | 17 `calc()` só com tokens, `env()` e sangria `-1 * var()` |
| B8 | proporção de arte | 2 | 2 | `padding: 14%`, `font-size: clamp(1.15rem, 5.4vw, 1.5rem)` |
| B9 | círculo | 19 | 19 | `border-radius: 50%` |
| B10 | moldura | 11 | 7 | `border-radius` `2px` `3px` `38%` `4px` `/`, `margin: -1px` |
| B11 | pílula residual (com dono) | 2 | 2 | `border-radius` `999px` `99px` |
| B12 | mistura só de tokens | 28 | 26 | 28 `color-mix()` sobre `var()`/`currentColor` |
| B13 | cor do desenho e de estado | 5 | 5 | `#4a2e16` `#1a120a` `#f0d9a0` `#e07a7f`, `color-mix(#fff 30%, --papel)` |
| B14 | cor de texto sem token | 11 | 11 | 11 hex de `color` |
| B15 | destaque de estado (presença) | 1 | 1 | `border-color: color-mix(in srgb, var(--ouro) 70%, var(--filete))` |
| | **total com dono no override** | **240** | | |

**Grupos fora do stylelint (só registro documental, geometria byte a byte):**

| Grupo | Declarações | Literais | Base `2d54842d` | Inventário da Sol (folha servida) |
|---|---:|---:|---:|---|
| G1 traço de gravura (≤3px em borda, `outline`, `stroke-width`, `text-decoration-thickness`) | 314 | 314 | 314 | px fino 496, ver nota |
| G1b traço grosso ou em outra unidade | 37 | 37 | 37 | (dentro do px fino) |
| G2 textura: sombra em camadas | 60 | 92 | 92 | — |
| G2b textura: gradação (gradientes de material) | 26 | 85 | 85 | — |
| G3 moldura: anel `inset 0 0 0 Npx` | 72 | 82 | 82 | — |
| G3b moldura: encaixe (`outline-offset`, `aspect-ratio`) | 42 | 51 | 51 | — |
| G4 brilho: fulgor `0 0 Npx` | 14 | 16 | 16 | — |
| G5 proporção de arte: dimensões (`width`/`height`/`min-*`/`max-*`/`flex-basis`) | 299 | 312 | 360 | dimensões fixas 380 |
| G5b letter-spacing tipográfico | 90 | 90 | 90 | 97 |
| G5c fonte display (`font` abreviado de cerimônia) | 11 | 21 | 21 | — |
| G6 posição (`top`/`left`/`inset`/`translate`) | 49 | 55 | 55 | — |

Os motivos, resumidos:
- B1: abaixo do menor passo; subir muda 2,4–3,2px.
- B2/B3: 1,25rem fica 4px de qualquer passo. O B3 é espaço de componente e fica com dono até a mesa decidir.
- B4: respiro acima de 1,5rem (Padrão §1).
- B5: reserva que acompanha o vizinho.
- B6: medida em `em`/`lh` (Padrão §1).
- B7: `calc()` só de tokens e `env()` (Padrão §1).
- B8: proporção da arte e fonte display em `clamp()`.
- B9: 50% (Padrão §1).
- B10: encaixe de moldura menor que `--raio`.
- B11: pílula com dono até a mesa decidir.
- B12: `color-mix()` só de tokens.
- B13/B14: cores com dono dos PRs 1–2 (E1/E6/E7).
- B15: dourado de estado que já existia.
- G1–G6: traço, textura, moldura, brilho, proporção e posição do desenho; não há token para esses grupos.

**Decididas pelo Erick:** o papel pautado (`.gravura textarea`, no G2b, e as 2 hachuras do PR 1) e a faixa
da cor do rank. A faixa tem 0 ocorrências nesta folha: mora em `ux.css`/`rankings.css`.

## (c) O formato do registro na config e como a trava o consome

- O bloco `excecoesGravura` (lista de grupos § B1–B15, cada um `{ propriedade: [valores exatos] }` com um
  comentário de grupo e motivo) fica em `scripts/anti-ia/stylelint-tokens.config.cjs`. Um `overrides` com
  `files: ["**/gravura.css"]` reaplica a mesma regra com `ignoreValues` **por propriedade concreta**: os neutros
  globais mais os valores daquele grupo.
- O mecanismo, testado: o override **troca** as opções da regra (por isso repete a lista e a mensagem). O hash
  de `ignoreValues` é procurado pela string exata da entrada de propriedade, então a lista do override expande
  as regex globais em nomes concretos e disjuntos. Uma trava na própria config dá `throw` se a expansão não
  bater com a lista global ou se um grupo nomear uma propriedade fora da régua. Uma string simples vira regex
  ancorada e escapada, ou seja, casa só o valor exato.
- Um valor novo continua acusando. Prova no arquivo de teste `tmp-testes/exc/b15/gravura.css`: a string do
  § B15 passa em `border-color`, mas `--ouro 60%` na mesma propriedade e a mesma string em `outline-color`
  acusam.
- A trava (`trava_padrao.py`, intocada) roda o stylelint com essa config no arquivo do head e numa cópia da
  base com o mesmo nome. O override casa nos dois contextos, então a catraca compara base e head sob o
  mesmo registro.

## (d) Stylelint antes/depois e a trava local

| Medição | Achados |
|---|---:|
| Base `2d54842d`, config da base | **218** (espaço 136 · cor 46 · raio 25 · fonte 11) |
| Head, config da base (só a Parte A) | 214 |
| Base com a config nova (o que a trava vê como "base") | 6 (as 5 trocas de espaço da Parte A + `.banner-nevoa`) |
| **Head, config nova** (stylelint 16.26.1, o do CI, e 18.3) | **1**: `2250 fill: #4a4238` (`.banner-nevoa`, com dono) |

Pedaços (todos os valores por declaração, esgotados): 241 em 118 pares. 240 ficam com dono no override e 1 é o
`.banner-nevoa`. **Zero achados sem dono.**

Trava local (`python3 scripts/anti-ia/trava_padrao.py --base 2d54842d --stylelint ~/.cache/stylelint-f4e/node_modules/.bin/stylelint --basedir ~/.cache/stylelint-f4e`), exit 0:

```
| ferramenta | arquivo | base | agora | situação |
|---|---|---|---|---|
| stylelint | `static/gravura.css` | 6 | 1 | melhorou |

Nenhum arquivo mudado piorou.
```

## (e) Peso da primeira tela (minificado e gzip, como no `test_peso_do_front.py`)

Base **244.336 B** → head **244.324 B** (−12 B). O `gravura.css` passou de 35.457 para 35.444 B. Teto
245.760 B, folga 1.436 B. A frente não engorda a primeira tela.

## (f) Testes

- 31 arquivos focados (o conjunto das F3 anteriores mais `test_peso_do_front`, `test_csp_estilo` e `test_ux5_visual`): **293 passed**.
  - 1ª rodada: 1 falha em `test_regressao_celular.py:45`, que pina a string `calc(var(--grupo-acao-altura, 13rem) + 0.5rem)`.
    Foi corrigida na causa: a troca foi desfeita e o teste ficou intocado (ver h).
- `tests/test_paleta_fixa.py` + `tests/test_peso_do_front.py`: 6 passed.
- `ruff check app tests`: All checks passed. `python scripts/catraca.py`: exit 0.

## (g) Prova visual (fora do repositório: `~/workspace/orquestracao-claude/f3-gravura-excecoes-provas/`)

A receita é a do bloco 2 e do PR 2: mesma página e mesmo estado, troca só o `<link>` da gravura
(A = `2d54842d`, B = head) na ordem A → B → A', medindo o estilo computado e a caixa de cada nó visível.
Servidor local próprio (porta 18877, banco descartável, já encerrado e apagado), herói `f3exc_heroi`
semeado com `scripts/ux/semear.py`.
Telas 360×640, 412×892 e 1366×768: lobby (heróis, aventuras, duelos), mochila, baú, detalhe, loja ×4,
missão, lances, mochila da missão, duelo e entrada (claro e escuro).

- `medidas-ab.json` e `logs/capturar.log`: **todas as 42 vistas estáveis (EST)**.
  - **22 sem nenhuma diferença** de estilo ou caixa: lobby ×3, mochila, baú, detalhe e duelo nas 3 telas,
    mais a mochila da missão em 360. O botão de ação do duelo não aparece na vista capturada (não é a vez
    do herói); é a mesma troca de 1,6rem provada no botão da jogada.
  - As outras só mudam `margin-top` de `details` (14,4 → 16px), `padding` do botão da jogada (25,6 → 24px) e
    `li` dos marcos (4,8 → 4px). Máximo de 1,6px, sem vazamento horizontal (`vaza 0/0`). São as 3
    aproximações da Parte A, dentro da régua.
- `comparacao-px.txt` (pixel a pixel):
  - Idênticas: lobby, baú, Diamantes (o `details` fica abaixo da dobra), duelo e as 6 da entrada (`auth/`).
  - Na loja e na missão, o pixel muda porque o conteúdo abaixo do `details` desce 1,6px.
  - Mochila e detalhe têm 2–4 px com diferença ≤15/255 e nenhuma caixa mudou: é ruído de decodificação,
    como no PR 2.
- Lado a lado: `lado-11-missao-360x640.png`, `lado-07-loja-runas-equipamentos-1366x768.png` e
  `lado-01-lobby-herois-412x892.png`. A olho nu não há diferença.
- Prints: `antes/`, `depois/`, `auth/antes/`, `auth/depois/` e máscaras em `mascaras/`.

## (h) Desvios, pendências e propostas

1. **`.banner-nevoa`** (linha 2250, `fill: #4a4238` e `font: italic 30px`): **intocado e não exceptuado**.
   É o único achado do stylelint no arquivo. Fica como **pendência da frente anti-spoiler**.
2. **Achado 3627** (`.amigo-cartao.amigo-online`): resolvido pela via 1 do brief, com a string exata no
   override (§ B15, só `border-color`). O mecanismo aceita a forma, então não há limitação a registrar. Pela
   Regra do Dourado, é um dourado de estado que já estava na base; nada novo foi dourado.
3. **Desvio da Parte A:** a troca do `0.5rem` da reserva da barra da mesa (`eca97dc2`) foi desfeita em
   `f9a2643f`, porque `test_regressao_celular.py:45` pina a string literal. Para não editar teste fora do
   escopo, a string original foi para o § B5. Alternativa para a mesa: atualizar o teste no mesmo passo e
   refazer a troca. O valor é idêntico, então não há ganho visual.
4. **Aproximações ≤1,6px:** 4 das 5 trocas de espaço movem o renderizado de 0,8 a 1,6px (`details`, o botão da
   jogada ×2, o `li` dos marcos). Isso está dentro da régua do brief-mãe, mas não é pixel idêntico. Se a mesa
   quiser zero pixel, um commit reverte as 4 e nomeia `0.9rem`, `1.6rem` e `0.3rem` no override (§ B1/B2).
5. **Com dono até a mesa decidir:** § B3 (1,25rem de componente em 5 linhas) e § B11 (pílula 999px/99px).
   Precisam de um passo novo na escala ou de arredondamento com prova visual, e isso fica para outra frente.
6. **Proposta para a trava (não implementada):** o override por arquivo exige repetir a lista de
   propriedades expandida, porque o plugin casa o hash pela string exata. Se outra folha ganhar registro, vale
   extrair a montagem (`concretas` + `ignorados`) para um helper comum na config. Outra proposta: um teste que
   rode o stylelint no `gravura.css` e exija "só achados com dono" (hoje 1). Isso trava a regressão do
   registro fora do diff.
7. Nenhum outro CSS, JS, HTML ou template mudou. Nenhum pin `?v=` mudou. `trava_padrao.py` está intocada.
   Sem push.

## Commits da frente (sobre `2d54842d`)

`eca97dc2` (A espaço) · `60229ae7` (A toque) · `35a5c823` (B config) · `1a23edc4` (B15 amigo online) ·
`6f3c86b4` (documento) · `f9a2643f` (desfaz o 0.5rem) · `b905e736` (checkpoint) · e o commit deste relatório.
