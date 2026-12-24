# RESUMO — F3 (tokens): mesa/mesa.css nos tokens do jogo (cartão 108)

Branch `caju/f3-mesa-css` (worktree `rpg-f3-sasa-mesa`), base `d75aaacf` (main pós-#499, já com a F4e). Ordem do
Erick de 24/12 (todos no anti-IA). **Sem push e sem PR**: a mesa publica. Só `static/mesa/mesa.css` e este RESUMO mudam.
Nenhum JS, nenhum arquivo de three.js, nenhum `gravura.css` e nenhum pin tocados.

**Stylelint (config da casa): 87 → 35.** Espaço 55 → 10, raio 5 → 4, cor 25 → 19, fonte 2 → 2. Os 35 que ficam
estão todos justificados abaixo: S20/S21/D8 (decisão do Erick), falsos positivos da escala, px e tons sem token perto.
Na medição A‑B‑A, nenhuma peça deriva mais de 6,4 px. Testes focados e checadores verdes (números abaixo).

## Checkpoint

- [x] 1. Stylelint antes: 87 (55 espaço, 25 cor, 5 raio, 2 fonte), igual à medição do plano.
- [x] 2. Prints antes: 57 (missão, duelo, vitrine e Loja × 360×640, 412×892, 1366×768).
- [x] 3. Migração, um commit por categoria: `deaa03fe` espaço, `137248c1` raio, `fa7f3c38` cor, e `781f48a9` (o vão
  do destaque no celular volta a 0,15rem, ver "Divergências").
- [x] 4. Stylelint depois: 35.
- [x] 5. Prints depois (94, 0 FALHA) e medição A‑B‑A na mesma página: 2.196 nós, 0 instáveis.
- [x] 6. Testes focados (751 passed), JS 77/77, checadores da vizinhança, peso.
- [x] 7. RESUMO final.

## Trocas por categoria

**Espaço (41 declarações, 55 → 10), escala de 6 passos, passo mais perto:**

| Antes | Depois | Onde | Deriva por valor |
|---|---|---|---|
| 16px | `--espaco-amplo` | `.mesa-2d` padding | 0 |
| 0.15rem | `--espaco-minimo` | `.mesa-2d-selo` padding, `.mesa-destaque-selo` margem | +1,6 px |
| 0.2rem | `--espaco-minimo` | `.mesa-jogo` padding de baixo, `.mesa-jogo-explica`, `.mesa-jogo-placar-item`, filtros e botões da Loja | +0,8 |
| 0.25rem | `--espaco-minimo` | `.mesa-destaque` gap, `.mesa-jogo-veredito`, abas da Loja | 0 |
| 0.3rem | `--espaco-minimo` | faixa + mesa, Pular/Ritmo (padding vertical), barra no 360, botões da Loja | −0,8 |
| 0.35rem | `--espaco-compacto` | `.mesa-jogo-barra` margem, `.mesa-jogo-resumo`, faixa no celular, `.loja-cartao` gap | +0,4 |
| 0.4rem | `--espaco-compacto` | mesa no turno, barra e barra-esquerda (gap), lista, faixa (margem e padding), filtros, botões do cartão, destaque com momento no celular | −0,4 |
| 0.45rem | `--espaco-grupo` | Pular/Ritmo no 360, destaque com momento no celular | +0,8 |
| 0.5rem | `--espaco-grupo` | `.mesa-jogo` padding, controles, Lançar, `.mesa-jogo-fim`, destaque no celular, selo 2D, abas e botões da Loja | 0 |
| 0.55rem | `--espaco-grupo` | faixa no celular (lateral) | −0,8 |
| 0.6rem | `--espaco-grupo` | `.mesa-jogo` margem de cima, Pular/Ritmo no celular, botão da Loja na barra, cabeçalho da Loja, destaque no celular | −1,6 |
| 0.7rem | `--espaco` | faixa (lateral), selo do momento no celular | +0,8 |
| 0.75rem | `--espaco` | Pular/Ritmo, nota, grade e cartão da Loja | 0 |
| 0.8rem | `--espaco` | destaque (cima), destaque no celular (lateral) | −0,8 |
| 0.9rem | `--espaco-amplo` | `.mesa-jogo` margem de baixo, destaque (baixo), painel, filtros e lateral da Loja no celular, `.mesa-colecao-previa` | +1,6 |
| 1rem | `--espaco-amplo` | cabeçalho da Loja | 0 |
| 1.2rem | `--espaco-amplo` | destaque (lateral) | −3,2 |
| 1.4rem | `--espaco-largo` | Lançar o d20 (lateral) | +1,6 |

A altura fixa da faixa (`calc(1.05em + 3 * var(--linha) + 0.8rem + 2px)`) somava à mão o padding de cima e de baixo
(2 × 0,4rem). Ela passa a somar `2 * var(--espaco-compacto)`, o mesmo token do padding, e o conteúdo continua com
exatamente 1,05em + 3 linhas. No celular o padding era 0,35rem e a soma seguia em 0,8rem (sobravam 1,6 px), e agora
fecha certo também.

**Raio (5 → 4):** `.mesa-faixa` 8px → `var(--botao-raio)` (0,5rem = 8px, mesmo valor, deriva 0). O nome diz botão e a
faixa não é botão, mas é o único token com o valor. Se a mesa preferir, é só voltar a linha.

**Cor (25 → 19), só nas neutras.** A mesa é escura nos dois temas, então só a paleta fixa (`--fixo-*`) serve: os
tokens de tema (`--tinta`, `--papel`…) ficariam escuros no tema claro. Migram as cores cujo `--fixo-*` mais perto fica a
ΔE2000 ≤ 4,3 e que não marcam resultado (ferramenta: `ferramentas/cor-perto.py`):

| Linha | Antes | Depois | ΔE2000 | Contraste sobre #1b1622 |
|---|---|---|---|---|
| 158 | `#2e6b3a` (erro do inimigo no resumo) | `--fixo-verde-mata` | 0 | igual |
| 172 | `#f4ead2` (texto da faixa) | `--fixo-linho` #f1e6cc | 1,1 | 14,8 → 14,3 |
| 183 | `#cbbf9f` ("PASSO 6 DE 9") | `--fixo-areia` #ddd0b0 | 4,3 | 9,7 → 11,6 (mais claro) |
| 205 | `#f8efd8` (texto do destaque) | `--fixo-creme` #fbf1dc | 1,1 | 15,5 → 15,8 |
| 214 | `#d8ccb0` ("contra a defesa 14") | `--fixo-areia` #ddd0b0 | 1,5 | 11,1 → 11,6 |
| 337 | `border-color: #8e2a2a` (selo da falha crítica) | `--fixo-carmim` #8c1c22 | 2,4 | a borda tem largura 0 (`.mesa-destaque-selo { border: 0 }`): invisível |

**Fonte (2 → 2):** nada muda (ver literais).

## Literais que ficaram, com motivo (35)

**Cor (19):**

| Linha | Valor | Motivo |
|---|---|---|
| 185, 187, 188, 189, 190, 191, 180 (borda), 48 | `#e9c97b`, `#8fd694`, `#ff8a7a`, `#ffd36b` | **S21: decisão do Erick.** São as cores do resultado da rolagem que o inventário lista em S21 (ouro, verde e vermelho próprios da mesa). O `#8fd694` também é fixado por `test_mesa_passos.py` |
| 58, 60 | `#f1e9ff`, `#d9ccff` | **D8: decisão do Erick** (Lance Arcano, a animação paga, dado violeta e selo) |
| 54, 56 | `#fff3c4` (20 natural no 2D), `#d6d0e4` (1 natural no 2D) | Dado 2D, vizinho da **S20** (tampo e dado roxos). Os dois marcam resultado. O `--fixo-*` mais perto fica a ΔE 6,4 e 18,2 |
| 186, 225 | `#ffb3a6` (2ª linha da faixa, dano no destaque) | Tom de resultado (dano). O mais perto é `--fixo-rosa`, a ΔE 7,5: muda a cor e o contraste cai de 10,3 para 8,7 |
| 192, 224 | `#e0a84a`, `#f0c66b` (crítico do inimigo) | Tom de resultado ("ouro velho" do crítico dele, para não parecer o seu). Mais perto: ΔE 5,7 e 4,9 |
| 333 | `#ffe39a` (título "Crítico!") | Tom de resultado. Mais perto: ΔE 10,2 |
| 337 | `#efe6e6` (texto do selo da falha crítica) | Tom decidido na Etapa 3 ("sóbrio, cinza"). Mais perto: ΔE 8,1 |
| 181 | `border-color: #b9c3ff` (faixa do veredito) | É o azul do tabuleiro Observatório (**D9**, vitrine de cosméticos). Nenhum `--fixo-*` azul perto (ΔE 28) |

As cores S20 do tampo e do dado (`--mesa-fundo: #1b1622`, `#2c2436`, `#4b3f5c`, `#2b2436`) e o fundo da faixa
(`background: #1b1622`) não entram no contador: estão em propriedade personalizada ou em `background` abreviado. Nada
disso foi tocado.

**Raio (4):** `14px` em `.mesa-dados` e `.mesa-destaque`, e `4px` em `.mesa-2d-selo` e no Lançar o d20. Nenhum token
tem o mesmo valor (`--botao-raio` 8px, `--cartao-raio` 9,6px). Trocar seria mudar o desenho, não migrar.

**Espaço (10):**

| Linha | Valor | Motivo |
|---|---|---|
| 39 | `gap: 14px` (dados 2D) | px que não é 16px: fica, pela regra do pedido |
| 266 | `margin: 0 0 -1px` (aba da Loja) | px: a aba cobre o filete de 1 px de baixo |
| 149, 151, 371 | `0.1rem` (3×) | Abaixo de 0,15rem: livre pela escala (comentário da escala em `styles.css`) |
| 369 | `gap: 0.05rem` (destaque com momento no celular) | Idem |
| 262, 265, 267 (3 avisos, 4 valores) | `1.25rem` (cabeçalho, abas e painel da Loja) | Equidistante de 1rem e 1,5rem: "intermediário sem passo perto" segue livre (mesmo caso do #499) |
| 238 | `gap: 0.15rem` (destaque no celular) | Voltou ao literal de propósito: com o token, o destaque, que já passava da borda da mesa, passaria ainda mais (ver "Divergências", item 2) |

**Fonte (2):** `font-size: 2.9rem` e `2.5rem` (número do destaque no celular). O maior passo da escala é `--fs-3xl`
1,75rem: o "passo mais perto" encolheria o número em 40%. Acima de 2rem não é deriva (regra 3 das frentes F3).

**Fora do contador e sem mudança:** a `font-family` literal só aparece dentro do `font:` abreviado (Georgia nos números
e selos do destaque e do 2D, linhas 49, 60, 212–216, 225, 332). Não existe `font-family` solta para ir a
`--titulo`/`--texto`, e trocar Georgia por EB Garamond nos números mudaria o desenho (a mesa escolheu algarismos de
Georgia). Também ficam de fora: `right: 0.6rem; bottom: 0.5rem` do selo 2D (posição, não espaço da escala) e o
`scroll-margin-bottom: 1.75rem`.

## Provas (tudo em `~/workspace/orquestracao-claude/f3-mesa-provas/`)

- **Stylelint** (`ferramentas/stylelint-tokens.config.cjs`, idêntica à da casa; `ferramentas/contar.sh`):
  `stylelint-antes.txt` 87 {espaço 55, cor 25, raio 5, fonte 2} → `stylelint-depois.txt` 35 {espaço 10, cor 19,
  raio 4, fonte 2}. `mesa-antes.css` é byte a byte o da main `d75aaacf`.
- **Prints** (`ferramentas/capturar-mesa.mjs`, servidor falso `RPG_LLM_FAKE=1` na porta 18833, Chrome chromium-1243
  do Playwright, mesa em 2D):
  - Fluxo real em 360×640, 412×892 e 1366×768: **missão** (antes do lance, faixa durante o lance, destaque, cartão
    final) e **duelo de treino** (mesa, destaque, fim).
  - **Vitrine fixa**: um `.mesa-jogo` montado por DOM num `#log` (a cascata real, com `:is(#log …)`), com cada
    variante que o mesa.css pinta: 7 faixas (herói, inimigo × sucesso/falha/crítico, veredito, vazia), 8 destaques
    (sucesso, falha, crítico, os três do inimigo, momento crítico, momento falha), dados 2D (normal, inimigo, 20, 1),
    Lance Arcano, resumos, placar e lista. Com movimento reduzido, nada anima.
  - **Loja** aberta na aba Mesa (o mesa.css também pinta a Loja).
  - `antes/` 57 prints, `depois/` 94 (os mesmos 57 e mais 37 `-B.png` tirados na mesma página depois da troca).
    **0 FALHA** nos dois lados. Diferença de pixels em `comparacao.txt` e `diferencas/`. Nos prints do fluxo, os dados
    e o tempo mudam de uma rodada para outra, então a prova que vale é a A‑B‑A.
- **Medição A‑B‑A** (no mesmo `capturar-mesa.mjs`: na mesma página, troca o `<link>` do mesa.css por um blob do
  antes, depois do depois, depois do antes, e lê caixa e estilo computado de cada nó da vitrine e da Loja):
  `depois/ab.json`, `ab-analise.txt` (relativo ao bloco) e `ab-analise-local.txt` (relativo ao pai).
  **2.196 nós, 0 instáveis (A = A').** O que se mexe, por peça:
  - Destaque no desktop: 6,4 px mais estreito (lateral 1,2 → 1rem) e 1,6 px mais alto. No celular, a altura não muda.
  - Pular e Ritmo no celular: cada botão 1,6 px mais largo e 1,6 px mais baixo de padding. A barra de 360 continua numa
    linha só, com alvos de 44 px (checadores abaixo).
  - Lançar o d20: 3,2 px mais largo.
  - Faixa: 0,8 px mais baixa e 0,4 px mais perto da barra (o conteúdo continua com 4 linhas).
  - Lista do cartão final: +4,1 px (placar e explicação com 0,25rem em vez de 0,2rem).
  - `.mesa-jogo`: 1,6 px a menos em cima e a mais embaixo.
  - Loja: só a margem de baixo dos filtros (+1,6 px). O resto da Loja vem de outras folhas.
  - A vitrine empilha 11 blocos, e a margem de cada um soma 1,1 px nos de baixo (12,6 px no fim). No jogo há uma mesa
    por turno.
- **Destaque × mesa** (`destaque-folga.txt`, pior caso por tela; negativo é o quanto passa da borda de baixo da mesa,
  cortado pela `overflow: hidden`): 360×640 −7,2 → −7,2; 412×892 +7,2 → +7,2; 1366×768 −7,5 → −8,7.
- **Testes focados**: os 68 arquivos de `tests/` que leem CSS (`test_mesa_tela`, `test_mesa_passos`,
  `test_mesa_cosmeticos`, `test_peso_do_front`, `test_paleta_fixa`, `test_ux*`, …): **751 passed**
  (`logs/pytest-focado.log`). `node --test` nos 12 testes JS da mesa (`mesa-*`, `fase0-dado-peca-unica`,
  `vida-nivel-mesa`, `chefe-so-natural`): **77/77** (`logs/node-test.log`). ruff não se aplica (só CSS).
- **Checadores da vizinhança** (`ferramentas/vizinhanca.sh`, mesmo servidor, logs em `vizinhanca/`):
  | Checador | Resultado |
  |---|---|
  | `checar-ci` (job "telas" do CI, com axe) | 239 OK, 0 FALHA |
  | `checar-duelo-ao-vivo` (CI) | 19 OK, 0 FALHA |
  | `checar-duelo-cabecalho` (CI) | 216 OK, 0 FALHA |
  | `checar-mesa-topo` | 117 OK, 0 FALHA |
  | `checar-treino` (mesa no duelo de treino) | 55 OK, 0 FALHA |
  | `checar-tablet` (inclui `loja-mesa` e `treino` em 5 vistas) | 796 OK, 25 FALHA. **Com o mesa.css da main, no mesmo servidor, as mesmas 25, linha a linha** (`vizinhanca-main/checar-tablet.log`): "Retrato e corpo" 40 px, `chip-escolha` 37 px, "Regras: SRD" 40 px, `inv-filtro` da Loja 37 px, "Colete do engenho" cortado na `loja-celula`, `arv-dons-botao` coberto na Árvore. Nenhuma é peça do mesa.css. Já falhavam na main (a frente do HUD, #499, achou as mesmas famílias) |
  | `checar-d3` | **Não roda**: está obsoleto. Procura `#tela-tab-saga`, que não existe mais no `index.html`, e cai antes de medir qualquer coisa (`vizinhanca/checar-d3.log`). Não é desta frente |
- **Peso** (`ferramentas/peso.py`, a conta do `test_peso_do_front`): a primeira tela não muda, **243.548 B gzip
  (237,8 KB ≤ 240)**, e o mesa.css não entra nela (é `data-tardio`). O mesa.css minificado + gzip: 5.365 → 5.404 B
  (+39 B, porque `var(--espaco-…)` é mais comprido que `0.5rem`). O CSS tardio soma 10.207 B, a 33 B do teto de
  10 KB do `test_css_tardio_nao_engorda` (ver "Divergências", item 4).

## Divergências e notas

1. **S21 no pedido × no inventário.** O pedido chama a S21 de "roxo do dado". No inventário
   (`inventario-padrao-visual-23-12.md`), o tampo **e** o dado roxos são a **S20**, e a **S21** são os "textos e
   resultados da rolagem" (`#D4B06A`, `#E9C97B`, `#A6A39A`, `#8FD694`, `#FF8A7A`, `#FFD36B`). O plano marca as duas como
   DECISÃO. Segui o lado mais seguro: nenhuma cor de S20, S21 ou D8 migra, e os tons de resultado vizinhos dessas
   (dano, crítico do inimigo, "Crítico!", falha crítica, 20 e 1 do 2D) também ficam. Só migram as 6 neutras da tabela.
2. **"Passo mais perto" com uma exceção: o vão do destaque no celular.** Com `--espaco-minimo` (0,15 → 0,25rem), os 4
   vãos somavam +6,4 px. O destaque, que **já passa da borda de baixo da mesa na main** (−7,2 px no 360, ver abaixo),
   passava −10,4 px, e o "5 de dano" encostava na borda. Devolvi esse `gap` ao literal (`781f48a9`). No desktop o
   destaque cresce 2,4 px (padding 0,8/0,9 → 0,75/1rem e selo +1,6 px) e o corte passa de −7,5 para −8,7 px. Deixei no
   passo mais perto porque a diferença é pequena e a causa é outra (próximo item).
3. **Achado pré-existente (não é desta frente): o destaque completo não cabe na mesa no 360×640 nem no desktop.**
   Com soma, "contra a defesa", selo e dano, ele é mais alto que a mesa (166 px no 360, 220 px no desktop). Como está a
   56% da altura e a mesa tem `overflow: hidden`, a borda de baixo e parte do "Dano" são cortadas. Isso já acontece na
   main: veja `antes/vitrine-destaque-*-360x640.png` e `depois/missao-3-destaque-360x640.png` (fluxo real, "contra a
   defesa 12" quebra em duas linhas e o "Dano 3" sai cortado). Corrigir é decisão de desenho (destaque a 50%, número
   menor no celular ou mesa mais alta com destaque), fora do escopo de tokens.
4. **Teto do CSS tardio quase no limite.** `test_css_tardio_nao_engorda` passa com 33 B de folga. Cada migração de
   token engorda um pouco o arquivo (`var(--espaco-amplo)` é mais comprido que `1rem`). A próxima frente que mexer em
   `mapa.css` ou `celular.css` vai bater no teto de 10 KB. Ou o teto sobe ou o `minificado` passa a encurtar. Decisão
   da mesa.
5. **`mesa-prototipo.html`** (página interna, S43) carrega o mesa.css **sem** o `styles.css`. Lá os tokens não existem.
   Ele já dependia dos `--fs-*` sem fallback antes desta frente, e agora os `--espaco-*` caem para 0 também. A página
   não é servida a jogador (nenhuma rota ou teste cita) e não foi tocada (o pedido proíbe pins e outros arquivos).
6. **Protocolo, por ordem do Caju:** sem PR, sem `docs/fases/fase-*.md` e sem marcar `docs/mapa-do-que-falta.md`
   ("só o mesa.css"). O checkpoint vivo foi este RESUMO, atualizado a cada passo. Se a mesa quiser o item marcado no
   mapa, é uma linha no PR.
7. **Candidatos para a mesa decidir** (cada um é um número numa linha): `1.25rem` da Loja (para 1rem ou 1,5rem), os
   raios 14px/4px (token novo ou `--cartao-raio`), os tons de resultado sem token perto (ganham `--fixo-*` próprios
   ou ficam, junto com a resposta da S21), e as cores S20/S21/D8. Com as decisões S20/S21/D8 respondidas e um token de
   raio da mesa, o arquivo cairia para os falsos positivos da escala (px, <0,15rem, >2rem).
