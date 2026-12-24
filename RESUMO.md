# RESUMO — F3 (tokens): gravura.css, bloco 3, o último (cartão 108)

Branch `caju/f3-gravura-css-bloco3` (worktree `rpg-f3-conta3-gravura-b3`), base `e6eb36cc` (main pós-#504), **não
empilhada** sobre as branches dos blocos 1/2. Ordem do Erick de 24/12 09:06 (todos na varredura). **Sem push e sem PR**:
a mesa publica, na sequência 1 → 2 → 3. Só mudam `static/gravura.css` (linhas 2531–3864, do "Auditoria de UX, lote de
arte" ao "UX5-03"), `docs/fases/fase-f3-tokens-gravura-bloco3.md` e este RESUMO.

**Stylelint (config da casa), medido hoje: arquivo 1.011 → 758; bloco 3 330 → 77** (espaço 286 → 34, raio 28 → 27,
cor 16 → 16, fonte 0 → 0). Blocos 1 e 2 intactos (291 e 390 antes e depois, porque esta branch parte da main, sem os
blocos 1/2). Com os três blocos publicados, o arquivo fica em **1.011 − 229 (bloco 1) − 284 (bloco 2) − 253 (bloco 3)
≈ 245**, se os números dos blocos irmãos não mudarem no rebase. Dos 77 que ficam no bloco 3, **14 são falso positivo
da F3.1** (`var()` em `calc()`, `color-mix()` só de `var()`/`currentColor`, `em`) mais **13 `50%`** (círculo), e **50 são
literais com motivo** (tabelas abaixo). Visual: só espaço muda, até 1,6 px por valor nas 51 vistas medidas. **O S6 não
migra**: as duas cores ficam acima do limite ΔE00 ≤ 3 (divergência 1). **O peso da primeira tela sobe 152 B gzip**
(divergência 2).

## Checkpoint

- [x] 1. Stylelint antes: arquivo **1.011** (896 espaço, 42 raio, 58 cor, 15 fonte); bloco 3 **330** (286 espaço,
      28 raio, 16 cor, 0 fonte), igual ao mapa da frente do bloco 2.
- [x] 2. Espaço, um commit por seção (15; a seção "Regressão no celular" não tem valor na escala): `557a6bf2` lote de
      arte, `e62889f0` Arte de IA aprovada, `2469697f` Ajustes de UI, `a5dbce17` Correções do teste manual, `e2d71c48`
      Loja, inventário e itens, `4b9f65fc` Espaços, fios e ícones, `8ff0d5c1` Boneco de pé, `d6885ce5` Hub de Técnicas,
      `9d013818` Novato no celular, `3bc10d23` Novato item 4, `3329c12d` Novato rodada 2, `e35bd912` Novato rodada 3,
      `5f9ad59e` Amigos e saguão do grupo, `80c803f8` Responsividade, `48981611` UX5-03.
- [x] 3. Raio `e1dd335a` (1 valor igual a token). Cor S6: nada migra (ΔE00 > 3). Fonte: o bloco já não tinha aviso.
- [x] 4. Stylelint depois: arquivo 758, bloco 3 77.
- [x] 5. A/B de estilo computado e prints, pytest focado, checadores (ramo × base), peso.
- [x] 6. RESUMO e doc da fase.

## Mapa de blocos do arquivo (pelas seções, na base)

| Bloco | Seções | Linhas | Avisos antes | Depois | Dono / estado |
|---|---|---|---|---|---|
| 1 | início → CRIAÇÃO EM ETAPAS | 1–1337 | 291 | 62 (RESUMO da Sasa, branch em voo) | Sasa, `caju/f3-gravura-css` (em voo) |
| 2 | AVENTURA (Missão 2) → Auditoria de UX, lote do HUD | 1338–2530 | 390 | 106 | conta 3, `caju/f3-gravura-css-bloco2` |
| **3** | Auditoria de UX, lote de arte → UX5-03 (fim) | 2531–3864 | **330** | **77** | conta 3, esta branch |

Nenhuma troca acrescenta ou tira linha: os números de linha dos blocos 1 e 2 não mudam com este ramo, e o diff fica
inteiro entre as linhas 2558 e 3863 (não há conflito de texto com os blocos irmãos).

## Trocas por categoria

**Espaço (286 → 34): 271 declarações, 365 valores**, passo mais perto da escala de 6. Ferramenta: a do bloco 2
(`f3-gravura-provas/bloco3/ferramentas/migrar.py`, com a guarda de literal citado por teste). Log por seção em
`logs/sec01…16.txt`.

| Antes | Depois | Quantos | Deriva |
|---|---|---|---|
| 0.15rem | `--espaco-minimo` | 15 | +1,6 px |
| 0.2rem | `--espaco-minimo` | 24 | +0,8 |
| 0.22rem | `--espaco-minimo` | 2 | +0,5 |
| 0.25rem | `--espaco-minimo` | 14 | 0 |
| 0.3rem | `--espaco-minimo` | 33 | −0,8 |
| 0.35rem | `--espaco-compacto` | 19 | +0,4 |
| 0.4rem | `--espaco-compacto` | 42 | −0,4 |
| 0.45rem | `--espaco-grupo` | 16 | +0,8 |
| 0.5rem | `--espaco-grupo` | 51 | 0 |
| 0.55rem | `--espaco-grupo` | 14 | −0,8 |
| 0.6rem | `--espaco-grupo` | 37 | −1,6 |
| 0.65rem | `--espaco` | 2 | +1,6 |
| 0.7rem | `--espaco` | 23 | +0,8 |
| 0.75rem | `--espaco` | 17 | 0 |
| 0.8rem | `--espaco` | 12 | −0,8 |
| 0.85rem | `--espaco` | 2 | −1,6 |
| 0.9rem | `--espaco-amplo` | 13 | +1,6 |
| 1rem | `--espaco-amplo` | 22 | 0 |
| 1.1rem | `--espaco-amplo` | 2 | −1,6 |
| 1.2rem | `--espaco-amplo` | 2 (`.corpo-escolha` gap de coluna, `.retomar-estado` recuo) | −3,2 (divergência 3) |
| 1.3rem | `--espaco-largo` | 1 (`#jogo .dicas-primeiro-turno ol`, recuo da lista) | +3,2 (divergência 3) |
| 1.4rem | `--espaco-largo` | 1 | +1,6 |
| 1.5rem | `--espaco-largo` | 1 | 0 |

Negativos viraram `calc(-1 * var(--token))` (l. 3278, 3361, 3423, 3488, 3533). Dentro de `calc()` sem `var()` o rem
também foi para o token (as folgas `calc(… + env(safe-area-inset-*))` da folha de Técnicas e das telas inteiras do
novato). Nenhum `16px` no bloco. O segundo passo mais perto não foi preciso em nenhum lugar: os checadores das telas
tocadas ficaram verdes com o passo mais perto (tabela das provas).

**Raio (28 → 27):** `.gravura .inventario .inv-novo` (selo "novo" da mochila, l. 3578) `0.6rem` → `var(--cartao-raio)`
(0,6rem, valor igual; regra das frentes aprovadas).

**Cor (16 → 16):** nada migra. O S6 está nas l. 2956–2957 e as duas cores passam do limite da casa (divergência 1).

**Fonte (0 → 0):** o bloco não tinha aviso: todos os `font-size` já estavam em `--fs-*` e todas as famílias (também nas
abreviadas `font:`) já usavam `var(--texto)`, `var(--titulo)` e `var(--titulo-italico)`. Os dois
`var(--texto, Georgia, serif)` do aviso rápido (l. 2864, 2879) já são token, com fallback, e ficam como estão.

## Literais que ficam (com motivo)

**Espaço (34):**

| Quantos | Motivo | Onde (linha) |
|---|---|---|
| 15 | Abaixo de 0,15rem (ajuste fino livre, F3.0): 0,05/0,1/0,12rem | 2539, 2676, 2751, 2769, 2824 ×2, 2951, 3057, 3241, 3263, 3283, 3354, 3430, 3578, 3644 |
| 10 | `var()` dentro de `calc()` (falso positivo F3.1): os 5 negativos e as 5 folgas `+ env(safe-area-inset-*)` | 3278, 3325, 3326, 3361, 3423, 3488 ×2, 3506, 3513, 3533 |
| 2 | px ≠ 16: `.inv-pips` (`padding: 1px 3px`, `gap: 1px`, os losangos da medalha) | 2545 ×2 |
| 2 | Acima de 1,5rem: `padding-right: 3.25rem` da cena com a bússola (reserva da bússola) e `padding-bottom: 4.5rem` do rodapé do login (sob o botão flutuante do grupo) | 2742, 3700 |
| 2 | Equidistante de 1 e 1,5rem: `padding: 1.25rem` do aviso da aventura na loja e `gap: 1.25rem` das colunas de Técnicas | 2796, 3390 |
| 1 | `%`: `padding: 14%` do ícone do cadeado (relativo à caixa) | 3169 |
| 1 | `em` (falso positivo F3.1): `margin: 0 0.4em 0 0.1em` do marco por fazer | 3587 |
| 1 | Literal citado por teste: `#lobby #hub > .hub-barra { margin-top: 0.25rem; }` está escrito assim em `tests/test_novato_fluxo_2.py:19` (já é o valor de `--espaco-minimo`; trocar exige mudar o teste junto — fica para a mesa) | 3570 |

**Cor (16):** 3 falsos positivos da F3.1 (`color-mix()` só de `var()` em `.inv-naipe` l. 2541 e `.amigo-cartao.amigo-online`
l. 3721; `color-mix(in srgb, currentColor 45%, transparent)` em `.hist-ato` l. 3586). E 13 literais, ΔE00 medido contra
os 43 `--fixo-*` do `styles.css` (`f3-gravura-provas/bloco3/de00.txt`, ferramenta `ferramentas/de00.py`, que dá 2,3 para
o `#8a6420` → `--fixo-ocre` do bloco 2, o mesmo número de lá):

| Linha | Regra | Valor | Mais perto (ΔE00) | Por que fica |
|---|---|---|---|---|
| 2956 | `.troca-marca[data-delta="1"]` (**S6**, melhora) | `#2f5a2a` | `--fixo-verde-escuro` 5,2; `--fixo-verde-musgo` 5,9 | S6, mas acima do limite 3 (divergência 1) |
| 2957 | `.troca-marca[data-delta="-1"]` (**S6**, piora) | `#7a1f24` | `--fixo-carmim` 4,0 | S6, mas acima do limite 3 (divergência 1) |
| 2867 | `.aviso-rapido[data-tipo="erro"]` filete | `#e07a7f` | `--fixo-rosa` 9,6 | fora de S6; é o vermelho de estado oficial do inventário de 23/12 (#E07A7F), sem token |
| 2934 | `.inv-aro-cravo` stroke | `#1a120a` | `--fixo-noite` 1,6 | fora de S6: perto — **candidato para a mesa** |
| 2935 | `.inv-aro-gema` stroke | `#f0d9a0` | `--fixo-areia` 6,9 | fora de S6; arte fixa do aro |
| 2988 | `.inv-espaco-rotulo` (prancha escura) | `#c9b48a` | `--fixo-ouro-areia` 7,8 | fora de S6; arte fixa (o mesmo rótulo do bloco 2 está em `#a8956f`) |
| 2990 | `.inv-espaco-rotulo.inv-espaco-item` | `#e7d3a4` | `--fixo-areia` 4,3 | fora de S6 |
| 3048 | `.inv-dica-sub` (tooltip escura) | `#d8c398` | `--fixo-areia` 4,8 | fora de S6 |
| 3049 | `.inv-dica-linha[data-delta="1"]` | `#a9d39a` | `--fixo-verde-claro` 1,2 | fora de S6: perto — **candidato para a mesa** (é o S6 da tooltip, mas a ordem nomeia só `.troca-marca`) |
| 3050 | `.inv-dica-linha[data-delta="-1"]` | `#f0a59a` | `--fixo-rosa` 5,5 | fora de S6 |
| 3172 | `.tec-cadeado .tec-ico` | `#4e3620` | `--fixo-sepia` 3,3 | fora de S6; e 0,3 acima do limite |
| 3292 | `.tec-dado-face` fill | `color-mix(in srgb, #fff 30%, var(--papel))` | `#fff` → `--fixo-neve` 6,6 | fora de S6 (o branco puro do realce da face do dado) |
| 3689 | `#auth .auth-grupo-flutuante` texto | `#fff` | `--fixo-neve` 6,6 | fora de S6; branco sobre o `--fixo-verde` do botão do grupo |

Os fundos do S6 (`rgb(74 124 64 / 14%)`, `rgb(140 28 34 / 11%)` e os do tema escuro) não são medidos pelo portão (só
`background-color` é, e é `background:`) e ficam; o do vermelho já é o `--fixo-carmim` com alfa. No escuro o S6 já
usa `--fixo-verde-claro`/`--fixo-rosa`.

**Raio (27):** 13 `50%` (círculo, falso positivo F3.1; não muda); 2 `999px` e 1 `99px` (pílula/alça: sem token de
pílula, como em #493/#500/#503); 5 `2px`, 3 `3px` (selos e campos do login, quinas quase retas), `12px 12px 0 0` (topo
da folha de Técnicas) e 2 `50% 50% 4px 4px / 38% 38% 4px 4px` (silhueta do medalhão): nenhum token com o mesmo valor.

## Regras respeitadas

- **Papel pautado (F4f):** os dois `repeating-linear-gradient` do bloco (l. 3032 `.inv-medalha:not([data-arte="ia"])`, o ícone de reserva em papel creme, e
  l. 3225 `.tec-vaga-livre`, a vaga da mão em Técnicas) ficaram intocados. As duas regras não têm valor de espaço, então nada mudou nelas.
- **F4a–F4g:** o bloco já vem com a F4e (miniatura da loja só com a moldura de filetes, l. 2570; espaço escolhido com
  filete de 2 px sem halo, l. 3000) e essas declarações não mudaram. O trabalho partiu do estado atual da main.
- **Hub de Técnicas:** só valores do `gravura.css`; `arvore.css` e `ux.css` intocados.
- Seletores e especificidade: nenhum mudou (o diff só troca valores dentro das declarações). Nada de JS, pins,
  `ux.css`, `rankings.css` nem dos blocos 1/2.

## Provas (pasta persistente `~/workspace/orquestracao-claude/f3-gravura-provas/bloco3/`)

- **Stylelint** (`stylelint-antes.json` → `stylelint-depois.json`, contagem em `stylelint-contagem.txt`): arquivo
  1.011 → 758 {espaço 896 → 644, cor 58 → 58, fonte 15 → 15, raio 42 → 41}; bloco 3 330 → 77; bloco 1 291 → 291;
  bloco 2 390 → 390.
- **Estilos computados e prints** (`ferramentas/capturar.mjs`, servidor falso, Chrome headless do pw-avr): mesma página
  e mesmo estado, troca só o `<link>` do `gravura.css`: A (base) → B (ramo) → A' (base), em 360×640, 412×892 e 1366×768.
  12 telas no servidor normal (login/cadastro, criação do novato, lobby Heróis, hub do herói com o boneco de pé,
  detalhe do espaço, Técnicas (Árvore), carta da Árvore, loja Equipamentos, item da loja, Amigos com amigo e convite,
  saguão do grupo, missão) e 5 do **hub de Técnicas antigo** (o das regras `.tec-*` deste bloco, que só desenha com
  `FEATURE_ARVORE=0`; terceiro servidor): Técnicas, Trilha, Mestres e o detalhe da carta. **51 vistas, 47.022 nós;
  48 estáveis (A = A')**. As 3 instáveis são o saguão: o `fill: url(#ar…)` muda porque o SVG gera ids novos a cada
  desenho; não é CSS. **3.533 propriedades diferentes, todas de padding/margin/gap**, fora esses 6 `fill`. **0 em cor,
  fundo, borda, tamanho/família de fonte e raio.** Maior desvio: 1,6 px. Nenhuma página rola de lado (A e B). Prints
  em `antes/` e `depois/` (os `06-tecnicas-*` são do hub antigo; a Árvore deu 0 diferença), números em
  `medidas-ab.json`, `medidas-ab-tecnicas.json` e `comparacao.txt`.
  Na Árvore, na missão e na criação no desktop não muda nada: as regras do bloco que valem ali têm só valores fora da
  escala ou já em token.
- **pytest** (101 arquivos de `tests/` que leem `gravura.css`, `styles.css`, `ux.css`, paleta e tokens, mais os de
  Técnicas, novato, amigos/saguão, loja, inventário e `fechar-x`; lista em `logs/testes-alvo.txt`): **1.314 passed,
  19 skipped** (`logs/pytest-ramo.log`). `test_peso_do_front` + `test_mesa_entrega`: **11 passed** (`logs/pytest-peso.log`).
- **Checadores de tela** (ramo na 8881, base `e6eb36cc` na 8882, mesmo script, `ferramentas/rodar-checadores.sh`):

  12 de 12 rodados nos dois lados (logs em `checadores-ramo/` e `checadores-base/`, resumo em
  `logs/checadores-{ramo,base}.txt`). Os 7 do fecho rodaram com `ferramentas/fechar-checadores.sh`, que sobe o servidor e
  roda o mesmo `rodar-checadores.sh` no mesmo processo (o `celular` da primeira rodada tinha parado no meio quando o
  servidor caiu, e foi refeito do zero).

  | Checador | Ramo (OK / FALHA) | Base (OK / FALHA) | Leitura |
  |---|---|---|---|
  | `ci` | 199 / 0 | 199 / 0 | igual |
  | `herois-tecnicas` | 108 / 0 | 108 / 0 | igual |
  | `loja-nav` | 281 / 0 | 281 / 0 | igual |
  | `loja-respiro` | 83 / 0 | 83 / 0 | igual |
  | `loja-diamantes` | 159 / 0 | 159 / 0 | igual |
  | `celular` | 105 / 4 | 104 / 5 | **já existia** + 1 intermitência da base: as 4 FALHA do ramo (`duelos` e `treino` a 360 e 412, `button.link "Ver o perfil de Taro"` 38×44 < 44/48 px) caem iguais na base. A 5ª da base, `412x892 jogo-dados` ("bandeja de dados ausente ou alta demais (0 px)"), passa no ramo: é a base que oscila, não a migração. Fora isso, a única diferença de texto é a altura do `loja-dialog`, 1.026 → 1.027 px a 360 e 1.104 → 1.105 px a 412 (o espaço migrado, dentro do ≤ 1,6 px do A/B). |
  | `criacao` | 104 / 0 | 104 / 0 | igual |
  | `saguao-link` | 99 / 0 | 99 / 0 | igual |
  | `saguao` | 1 / 0, rc=1 | 1 / 0, rc=1 | **já existia**: quebra igual nos dois lados na linha 42 (`document.querySelector("#tela-tab-…")` é `null`; a aba que o checador procura não existe mais no saguão). Não chega a medir nada, nem na base. |
  | `ux5-icones` | 47 / 26 | 47 / 26 | **já existia**: as mesmas linhas, OK e FALHA, nos dois lados (`diff` vazio); é um dos checadores `ux5-*` fora do CI que já falham na base (avatar de Amigos, cabeças da Campanha, pílula/contadores das abas). |
  | `combate-celular` | 175 / 0 | 175 / 0 | igual |
  | `jogo` | 2 / 1, rc=1 | 2 / 1, rc=1 | **já existia**: o mesmo FALHA nos dois lados ("card do próximo objetivo tem 'Seguir para cá'") e o mesmo `TimeoutError` esperando `#missao-mapa .mp-expandir` ficar visível e estável. A semente (`semear.py`) saiu certa nos dois lados (`semente-jogo.json`). |

  **Nenhuma divergência atribuível à migração**: 8 iguais; `celular`, `saguao`, `ux5-icones` e `jogo` falham igual na base
  `e6eb36cc` (a única diferença, `jogo-dados`, falha na base e passa no ramo).

- **Peso** (método do `test_peso_do_front`, minificado + gzip, `peso.txt`): primeira tela **243.550 → 243.702 B
  (+152)**; `gravura.css` 36.335 → 36.488 B. Teto 245.760 B (sobram 2.058). **Sobe**: divergência 2.

## Divergências (nomeadas)

1. **S6 não migra.** A ordem manda levar o S6 para o token mais perto respeitando ΔE00 ≤ 3. O verde de melhora
   `#2f5a2a` fica a 5,2 do `--fixo-verde-escuro` (e 5,9 do `--fixo-verde-musgo`, que é o nome do comentário da regra);
   o vinho de piora `#7a1f24` fica a 4,0 do `--fixo-carmim`. Os dois ficam literais, como o `#f0c66b` do S22 no bloco 2.
   Candidatos para a mesa: `--fixo-verde-musgo` (o nome que a regra já usa) e `--fixo-carmim` (o fundo da piora já é o
   carmim com alfa), ou um token novo de estado. Os dois vizinhos perto do limite, fora de S6, também ficam para a
   mesa: `#a9d39a` → `--fixo-verde-claro` (1,2) e `#1a120a` → `--fixo-noite` (1,6).
2. **O peso da primeira tela sobe 152 B gzip** (243.550 → 243.702; 0,06 %; o teto de 245.760 B segue com 2.058 B de
   folga e o `test_peso_do_front` passa). A causa é a própria troca: `var(--espaco-compacto)` tem mais bytes que
   `0.4rem`, e aqui não há família de fonte literal para compensar (no bloco 2 as famílias longas viraram `var()` e o
   saldo deu −1 B). Medi a única redução que não muda nada na tela: tirar os atalhos que a migração deixou repetidos
   (`padding: var(--espaco) var(--espaco)` → `var(--espaco)`, 13 casos) devolve só 16 B. Não apliquei: o ganho é
   pequeno e acrescentaria uma mudança fora do padrão das frentes. A mesa decide se aceita o +152 B ou se quer a redução
   (`ferramentas/colapsar.py`).
3. **Três derivas de 3,2 px** (o passo mais perto, a regra manda): `.corpo-escolha` gap de coluna 1,2rem → `--espaco-amplo`,
   `.retomar-estado` recuo 1,2rem → `--espaco-amplo`, `#jogo .dicas-primeiro-turno ol` recuo 1,3rem → `--espaco-largo`.
   Nenhuma das três apareceu nas 51 vistas (o diálogo de retomar e as dicas do 1º turno ficam fechados; a escolha de
   corpo é do boneco antigo). O resto fica em até 1,6 px.
4. **Literal fixado por teste** (l. 3570, `margin-top: 0.25rem` do `.hub-barra`): fica, porque o teste cita a
   declaração inteira. O valor já é o de `--espaco-minimo`; a troca pede mudar o teste junto, o que esta frente não faz.
5. A seção "Regressão no celular" não teve commit: não tem valor de espaço na escala. São 15 commits de espaço para as
   16 seções.
