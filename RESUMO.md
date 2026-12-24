# RESUMO — F3 (tokens): gravura.css, bloco 2 (cartão 108)

Branch `caju/f3-gravura-css-bloco2` (worktree `rpg-f3-conta3-gravura`), base `96dfd0b9` (main pós-#503). Ordem do
Erick de 24/12 09:06 (todos na varredura). **Sem push e sem PR**: a mesa publica, na sequência dos blocos 1 → 2 → 3.
Só mudam `static/gravura.css` (linhas do bloco 2), `docs/fases/fase-f3-tokens-gravura-bloco2.md` e este RESUMO.

**Stylelint (config da casa), medido hoje: arquivo 1.011 → 727; bloco 2 390 → 106** (espaço 324 → 45, cor 41 → 40,
fonte 13 → 9, raio 12 → 12). Blocos 1 e 3 intactos (291 e 330 antes e depois). Dos 106 que ficam no bloco 2, **47 são
falso positivo da F3.1** (`color-mix()` só de `var()`, `var()` em `calc()`, `50%`) e **59 são literais com motivo**
(tabelas abaixo). Visual: só derivas de espaço de até 1,6 px por valor (uma de 3,2 px, fora das telas medidas) e os
fallbacks do `--texto`/`--titulo` nas famílias. Checadores das telas tocadas verdes ou iguais à base.

## Checkpoint

- [x] 1. Stylelint antes: arquivo **1.011** (896 espaço, 42 raio, 58 cor, 15 fonte); bloco 2 **390** (324 espaço,
      12 raio, 41 cor, 13 fonte). O plano mediu 1.013 (898 espaço): 2 avisos de espaço a menos hoje (as F4 já os tiraram).
- [x] 2. Espaço, um commit por seção (13): `8490351c` AVENTURA, `1d45c454` DUELO, `1528f8ee` RARIDADES, `547bdd0c`
      MOCHILA E BAÚ, `05c7ed99` LOJA POR SEÇÕES, `d16ea736` Saga e moldura da crônica, `1e183ad9` Inventário,
      `fc3f6b65` Loja em Runas, `160ff242` Lobby como telas de jogo, `910b38e2` Acabamento da auditoria, `858450c7`
      Inventário vitruviano, `1b2dcbc3` lote rápido, `78f6bd90` lote do HUD.
- [x] 3. Fonte `145a6ee5`; cor S22 `a79894fd`; raio: nada muda.
- [x] 4. Correção pelo checador: pacote de Diamantes em `--espaco` (divergência 1), `0d08b3e8`.
- [x] 5. Stylelint depois, A/B de estilo computado e prints, pytest focado, checadores (ramo × base), peso.
- [x] 6. RESUMO e doc da fase.

## Mapa de blocos (pelas seções, na base 96dfd0b9)

| Bloco | Seções | Linhas | Avisos antes | Dono |
|---|---|---|---|---|
| 1 | início → CRIAÇÃO EM ETAPAS | 1–1337 | 291 | Sasa (`caju/f3-gravura-css`) |
| **2** | AVENTURA (Missão 2), DUELO (Missão 2), RARIDADES, MOCHILA E BAÚ, LOJA POR SEÇÕES, Saga (+ moldura da crônica), Inventário, Loja em Runas, Lobby como telas de jogo, Acabamento da auditoria, Inventário vitruviano, Auditoria de UX lote rápido e lote do HUD | 1338–2530 | **390 → 106** | conta 3 (esta frente) |
| 3 | Auditoria de UX, lote de arte → fim (inclui o S6, `.troca-marca`, l. 2956, e o pautado da F4f) | 2531–3864 | 330 | próxima |

Nenhuma troca acrescenta ou tira linha: os números de linha dos blocos 1 e 3 não mudam com este ramo.

## Trocas por categoria

**Espaço (324 → 45): 298 declarações, 403 valores**, passo mais perto da escala de 6. Ferramenta:
`f3-gravura-provas/bloco2/ferramentas/migrar.py` (a do F3 ux.css, com a guarda de literais citados por teste: nenhum
no bloco). Log por seção em `logs/sec01…13.txt`.

| Antes | Depois | Quantos | Deriva |
|---|---|---|---|
| 0.15rem | `--espaco-minimo` | 7 | +1,6 px |
| 0.2rem | `--espaco-minimo` | 30 | +0,8 |
| 0.25rem | `--espaco-minimo` | 23 | 0 |
| 0.3rem | `--espaco-minimo` | 34 | −0,8 |
| 0.35rem | `--espaco-compacto` | 19 | +0,4 |
| 0.4rem | `--espaco-compacto` | 29 | −0,4 |
| 0.45rem | `--espaco-grupo` | 21 | +0,8 |
| 0.5rem | `--espaco-grupo` | 57 | 0 |
| 0.55rem | `--espaco-grupo` | 11 | −0,8 |
| 0.6rem | `--espaco-grupo` | 42 | −1,6 |
| 0.65rem | `--espaco` | 1 | +1,6 |
| 0.7rem | `--espaco` | 22 | +0,8 |
| 0.75rem | `--espaco` | 17 | 0 |
| 0.8rem | `--espaco` | 19 | −0,8 |
| 0.85rem | `--espaco` | 7 | −1,6 |
| 0.9rem | `--espaco-amplo` | 28 (o 29º, `.dia-pacote`, foi para `--espaco`, −2,4 px: divergência 1) | +1,6 |
| 1rem | `--espaco-amplo` | 25 | 0 |
| 1.1rem | `--espaco-amplo` | 4 | −1,6 |
| 1.2rem | `--espaco-amplo` | 1 (`#lobby .saga-vinculos`, gap de coluna) | −3,2 (divergência 2) |
| 1.4rem | `--espaco-largo` | 2 | +1,6 |
| 1.5rem | `--espaco-largo` | 3 | 0 |

Negativos viraram `calc(-1 * var(--token))` (`.consequencias` da aventura e do duelo, `.credito-srd a`, um bloco do
lote do HUD). Dentro de `calc()` sem `var()` o rem também foi para o token (`calc(0.35rem + 6px)` da moldura da crônica,
os `calc(… + env(safe-area-inset-bottom))` das folhas do celular).

**Fonte (13 → 9):** as 4 `font-family: "IM Fell English SC", Georgia, serif` (`.dia-nome`, `.dia-titulo`,
`.grupo-heroi-nome`, `.hist-titulo`) → `var(--titulo)`. Também as abreviadas `font:` que o portão não mede, como nas
frentes do mapa e da mesa: `"EB Garamond", Georgia, serif` / `"EB Garamond", serif` (`.dia-selo`, `.botao-discord`,
`.hist-sub`, `.hist-selo-titulo`, `.hist-selo-legenda`) → `var(--texto)`, e `"IM Fell English", Georgia, serif` da
névoa do banner → `var(--titulo-italico)` (a mesma face). A face renderizada não muda; ganham só os fallbacks do token.

**Cor (41 → 40):** só S22. `.mesa-placar-selo[data-tom="critico"][data-lado="inimigo"]` border `#8a6420` →
`var(--fixo-ocre)` #8f6a2a (ΔE00 2,3; limite da casa 3). Os selos de sucesso/falha do S22 já estavam em
`--fixo-verde-mata`/`--fixo-rubro` desde a Fase B. O S6 (`.troca-marca`, l. 2956) mora no bloco 3.

**Raio (12 → 12):** nada muda. Nenhum valor do bloco é igual a `--botao-raio` (0,5rem) ou `--cartao-raio` (0,6rem); a
regra das frentes aprovadas (#502) só troca valor igual.

## Literais que ficam (com motivo)

**Espaço (45):**

| Quantos | Motivo | Onde (linha) |
|---|---|---|
| 22 | Abaixo de 0,15rem (ajuste fino livre, F3.0): 0,1/0,12/0,05rem | 1373, 1385, 1396, 1450, 1456, 1471, 1477, 1486, 1671 ×2, 1693, 1721, 1727, 1960, 2002, 2059, 2185, 2302, 2315, 2358, 2487, 2494 |
| 9 | `em` (relativo à fonte, F3.1): a marca ◆ antes dos rótulos (`margin: 0 0.4em 0 0.1em`) e a capitular (0,08em) | 1346, 1379, 1389, 1398, 1455, 1482, 1488, 1571, 1751 |
| 10 | `var()` dentro de `calc()` (falso positivo F3.1): os 4 negativos, as 4 folgas `+ env(safe-area-inset-bottom)`, a moldura `calc(var(--espaco-compacto) + 6px)` e `calc(var(--grupo-acao-altura, 13rem) + 0.5rem)` | 1395, 1485, 1607, 1798, 1881, 1953, 2270, 2273, 2384, 2397 |
| 1 | Acima de 1,5rem: `padding-right: 4.2rem` do topo do detalhe do item (reserva do ×) | 1711 |
| 1 | Acima de 1,5rem: `calc(4.6rem + env(...))` do rodapé sob a barra de abas do lobby | 1950 |
| 1 | `55vh` (folga da folha que sobe no Inventário do celular) | 1795 |
| 1 | `-1px` (aba do acesso encosta no filete) | 1978 |

**Cor (40):** 31 `color-mix()` só de `var()` e 1 `color: color-mix(... var(--cor-raridade))` (F3.1, o boneco e o
medalhão por raridade); 1 `rgb(0 0 0 / 28%)` (sombra do boneco, `.inv-sombra`); 7 hex que não são S6/S22, a ordem não
deixa migrar:

| Linha | Regra | Valor | Mais perto | Por que fica |
|---|---|---|---|---|
| 2455 | selo crítico do inimigo (S22) | `#f0c66b` | `--fixo-ouro-areia` ΔE00 4,9 | S22, mas acima do limite 3 da casa (o fundo `#5a0f12` nem é medido) |
| 2125 | `.inv-espaco-rotulo` (prancha escura) | `#a8956f` | `--fixo-ouro-claro` 8,8 | fora de S6/S22; arte fixa (ART-BIBLE) |
| 2157 | `.loja-runas .loja-moeda strong` | `#e3c873` | `--fixo-ouro-areia` 4,3 | fora de S6/S22 (ouro da carta, como o S17 do mapa) |
| 2228, 2229 | `.botao-discord` texto | `#fff` | — | D2 (cor de marca do Discord), não migra |
| 2305 | `.hist-sub` (subtítulo sobre o banner) | `#ecdcb8` | `--fixo-pergaminho-escuro` 2,3 | fora de S6/S22: perto, mas a ordem só deixa S6/S22 — candidato para a mesa |
| 2329 | `.banner-nevoa` | `#4a4238` | `--fixo-couro-claro` 6,5 | fora de S6/S22; arte do banner |
| 2111 | `.inv-figura .inv-peca` stroke | `#4a2e16` | `--fixo-sepia` 5,5 | fora de S6/S22; arte fixa do boneco |

RARIDADES: a seção não tem cor literal (usa `--cor-raridade`, definida fora do bloco); nenhuma cor de raridade (D3)
migrou.

**Fonte (9):** 8 `font-size` em `em` (0,82em do desfecho na aventura e no duelo, 0,7em e 1em da lista do Inventário):
relativos ao pai, um `--fs-*` absoluto mudaria o desenho dentro de cada contexto; 1 `clamp(1.15rem, 5.4vw, 1.5rem)` do
título do topo da missão (tamanho fluido, F3.1).

**Raio (12):** 4 `50%` (círculo, falso positivo F3.1); 4 `999px` (pílula: não há token de pílula, o mesmo de #493/#500/
#503; o plano manda conferir depois do #455/#460); `6px` (`.retrato-svg`), `0.75rem` ×2 (pacote e arte de Diamantes),
`0.4rem` (`.botao-discord`, D2): nenhum token com o mesmo valor.

## Regras das F4 respeitadas

- F4d `#duelo .placar-x` em `--ouro-texto`: intocado (só o `gap` de `.placar-centro`, 0,1rem, ficou literal).
- F4e `.card-personagem.selecionado` (filete carmim, sem halo) e as molas só de cerimônia: nenhuma declaração dessas
  regras mudou.
- F4f: nenhum `repeating-linear-gradient` no bloco 2.
- Seletores e especificidade: nenhum mudou (o diff só troca valores dentro das declarações).

## Provas (pasta persistente `~/workspace/orquestracao-claude/f3-gravura-provas/bloco2/`)

- **Stylelint** (`stylelint-antes.json` → `stylelint-depois.json`, contagem em `stylelint-contagem.txt`): arquivo
  1.011 → 727 {espaço 896 → 617, cor 58 → 57, fonte 15 → 11, raio 42 → 42}; bloco 2 390 → 106; bloco 1 291 → 291;
  bloco 3 330 → 330.
- **Estilos computados e prints** (`ferramentas/capturar.mjs`, servidor falso porta 8871, Chrome headless do pw-avr):
  14 telas × 360×640, 412×892, 1366×768 = **42 vistas**: lobby Heróis, Aventuras e Duelos (barra de abas), Mochila do
  herói (inventário vitruviano), Baú, detalhe de item, Loja em Runas (Equipamentos, Poções, item aberto), Loja de
  Diamantes, missão em jogo (cena, lances com mecânica e consequências, aba Mochila da missão) e duelo. Mesma página e
  mesmo estado; troca só o `<link>` do `gravura.css`: A (base) → B (ramo) → A' (base). **42/42 estáveis (A = A')**;
  18.651 nós; **3.049 propriedades diferentes, todas de padding/margin/gap (3.022) e de `font-family` (27, os fallbacks
  do `--texto` no `.dia-selo`)**; **0 em cor, fundo, borda, `fill`/`stroke`, tamanho de fonte e raio**; nenhuma página rola
  de lado (A e B). Maior desvio: −2,4 px, só no `.dia-pacote` (divergência 1); o resto ≤ 1,6 px. Na 1ª rodada o
  `margin-top: auto` do primeiro lance (`ux.css:159`) apareceu com +4 px: é a folga que sobra na coluna, não um valor do
  bloco. O log da missão fica rolado até o fim nas três folhas (senão o `scrollTop` antigo mexe as caixas).
  Prints em `antes/` e `depois/`, números em `medidas-ab.json` e `comparacao.txt`.
- **pytest** (95 arquivos de `tests/` que leem `gravura.css`, `styles.css`, `ux.css`, paleta, tokens e peso):
  **1.245 passed, 19 skipped** (`logs/pytest-ramo.log`); de novo depois da correção do `.dia-pacote`: **1.245 passed,
  19 skipped** (`logs/pytest-ramo-final.log`).
- **Checadores de tela** (ramo na 8871, base `96dfd0b9` na 8872, mesmo script, `ferramentas/rodar-checadores.sh`):

  | Checador | Ramo | Base | Nota |
  |---|---|---|---|
  | `checar-ci` | 199 OK, 0 FALHA | — | rodado de novo depois da correção do `.dia-pacote`: igual |
  | `checar-loja-nav` | 281 OK, 0 | — | idem |
  | `checar-loja-respiro` | 83 OK, 0 | — | |
  | `checar-loja-diamantes` | 159 OK, 0 | 159 OK, 0 | antes da correção: 155 OK, **4 FALHA** (arte 108 px no 360; divergência 1) |
  | `checar-herois-tecnicas` | 108 OK, 0 | — | |
  | `checar-hud-missao` | 229 OK, 0 | — | |
  | `checar-combate-celular` | 175 OK, 0 | 175 OK, 0 | |
  | `checar-celular` | 105 OK, 4 FALHA | 104 OK, 5 FALHA | as 4 do ramo também estão na base ("Ver o perfil de Taro" 38×44 em duelos/treino, 360 e 412); a base tem mais o `jogo-dados` 412 (intermitente) |
  | `checar-jogo` | 2 OK, 1 FALHA | 2 OK, 1 FALHA | a mesma: "card do próximo objetivo tem 'Seguir para cá'" (texto, não CSS) |
  | `checar-duelo-cabecalho` | 56 OK, 0 FALHA e estouro do print | estoura igual | intermitência local conhecida; na rodada com a máquina livre caiu no mesmo ponto no ramo e na base (timeout da espera, 1 OK). A tela do duelo está no A/B (14-duelo) |
- **Peso** (método do `test_peso_do_front`, minificado + gzip): primeira tela 243.721 → 243.720 B; `gravura.css`
  36.506 → 36.506 B. Não sobe (teto 245.760 B).

## Divergências (nomeadas)

1. **`.gravura .dia-pacote` 0,9rem → `--espaco` (0,75rem), não `--espaco-amplo`.** Com o passo mais perto (1rem), a arte
   do pacote de Diamantes caía de 111 para 108 px no 360 e o `checar-loja-diamantes` (mínimo 110 px) dava 4 FALHAS. Com
   o segundo passo mais perto a arte fica em 116 px (412: 142; 1366: 160, igual). Precedente: o painel do mapa (#503).
2. **`#lobby .saga-vinculos` gap de coluna 1,2rem → `--espaco-amplo` (−3,2 px)**, o único desvio acima de 1,6 px; os
   vínculos da Saga não apareceram nas 42 vistas (a conta semeada não tem vínculo).
3. **S22 só em parte.** A ordem manda migrar S22 "para o token mais perto"; o texto `#f0c66b` do selo crítico do inimigo
   fica porque o token mais perto está a ΔE00 4,9 (o limite da casa é 3, frentes do mapa e da mesa). Os selos de sucesso
   e falha já eram `--fixo-*` (Fase B): o inventário de 23/12 pede, além disso, trocar o verde/vermelho próprios pelos
   estados oficiais (#A9D79A, #E07A7F, #8C1C22). Isso é mudança de desenho (o verde claro some no papel claro), não
   troca de literal por token: fica para a mesa decidir.
4. **Famílias em `font:` abreviada** também migraram (o portão só mede `font-family`), como nas frentes do mapa e da mesa.
5. A medição de hoje (1.011) difere da do plano (1.013) em 2 avisos de espaço que as F4 já tiraram.
