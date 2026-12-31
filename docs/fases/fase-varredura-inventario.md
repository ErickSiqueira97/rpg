# Fase — Varredura Visual, cartão 190: Inventário

**Achados** (`varredura-visual-resultado.md`, seção "Inventário"): painel do boneco no 360 com
faixas escuras mortas e linhas-guia tracejadas flutuando; slot fantasma da mochila (tracejado,
sem rótulo); folhas de slot vazio com linha dourada diagonal invadindo; texto duplicado nas
folhas de slot; "Descartar" fantasma; cartões da mochila ~50% mortos com selos em cantos
diferentes. Fora do escopo (outra frente): desalinhamento T05-B08 e truncamento de rótulos.

Cadeia gravura.css deste lote: **190 (este)** → 184 → 200 → 206. Base `2402e776`.
Peso da primeira tela na base: **245 758 B de 245 760 B** (folga 2 B) — todo byte novo é
compensado no mesmo cartão.

## Checkpoint

- [x] Diagnóstico reproduzido no servidor falso (3 réguas) — causas abaixo.
- [x] Correções (commit "Cartão 190: Inventário sem faixa morta…")
- [x] Prints A/B nas 3 réguas
- [x] Gates (testes focados, stylelint, peso)

## Causas (medidas na base, servidor falso `RPG_LLM_FAKE=1`)

1. **Faixas escuras no 360**: a vitrine do boneco usa a conta de altura do *hub da cidade*
   (`100dvh − barra de baixo − 23,5rem`, gravura.css "Novato, rodada 2") em qualquer lugar,
   inclusive na folha da missão, que não tem barra de baixo nem hub. No 360×640 a figura cai
   para 131 px dentro de um palco de 280 px.
2. **Linhas-guia soltas / linha dourada diagonal**: `desenharFios` (inventario.js) só pula o
   espaço que está *embaixo* do herói quando ele fica dentro da largura da figura; no celular os
   espaços das pontas da fileira (Cabeça, Pés, Acessório…) passam por "laterais" e ganham fio
   até a borda da figura. Escolhido, o fio vira linha dourada cheia atravessando o boneco.
3. **Texto duplicado na folha do espaço cheio**: o subtítulo é o nome do espaço ("Arma corpo a
   corpo"), o selo repete o tipo ("Comum · Arma corpo a corpo") e a descrição repete de novo.
4. **"Descartar" fantasma**: no item da história (Pertence pessoal) o botão aparece desbotado e
   desabilitado, com o motivo embaixo.
5. **Folha do espaço vazio**: dois filetes seguidos (cabeçalho + bloco de opções) e moldura
   tracejada.
6. **Slot fantasma da mochila**: a caixa livre única (sem limite) não tem rótulo.
7. **Cartões da mochila**: no celular a célula é uma coluna (medalhão em cima, nome embaixo)
   numa caixa de 6,2rem com metade vazia; o selo de estado (melhora/não usa) cai em cima do
   naipe e a raridade (losangos) fica embaixo no centro.

## Correção

- **Vitrine** (`gravura.css`): as duas contas de altura do hub passam a valer só em `#lobby`
  (o teste do novato segue achando `.inv-vitrine { max-width: clamp(`); no celular a vitrine da
  missão vai a 18rem e enche o palco. 360: figura 131 → 262 px num palco de 284 px; 412 igual
  (288 px); desktop igual.
- **Fios** (`inventario.js`, `desenharFios`): "lateral" passa a ser o espaço fora da **coluna**
  do herói (`.inv-centro`), não só fora da figura. Fios visíveis: 360 3 → 0; 412 0 → 0;
  desktop 9 → 9 (os laterais seguem ligando espaço e corpo).
- **Texto duplicado** (`cabecalhoItem`): o nome do espaço só entra como subtítulo se for
  diferente do tipo que o selo já mostra. "Arma corpo a corpo · Espada curta · Comum · Arma corpo
  a corpo" → "Espada curta · Comum · Arma corpo a corpo".
- **Descartar fantasma**: `.inv-det-perigo :disabled { display: none; }` no lugar do estilo
  tracejado do botão desabilitado. O botão segue no DOM, desabilitado e com `aria-describedby`
  (o teste `inventario-descarte` continua valendo); na tela fica só o motivo.
- **Folha do espaço**: `.inv-bloco-opcoes` sem o filete próprio (fica o do cabeçalho) e a
  moldura do espaço vazio sem tracejado.
- **Mochila**: a caixa livre ganha o rótulo "Espaço livre"; no celular (≤30rem) a célula deita
  (medalhão à esquerda, nome e troca à direita) e cai de ~110 px para 70 px; os selos do
  medalhão ficam numa coluna só, à esquerda (naipe em cima, estado no meio, losangos de
  raridade embaixo) — antes o estado caía em cima do naipe e a raridade no centro de baixo.

## Peso (bytes gzip da primeira tela, medidos como `test_peso_do_front`)

| | gravura.css | inventario.js | total | folga |
|---|---|---|---|---|
| base `2402e776` | 35 286 | 16 819 | 245 758 | 2 |
| cartão 190 | 35 106 | 16 863 | 245 620 | 140 |

Saldo: **−138 B**. As correções custaram ~+60 B; a compensação veio de 17 regras do
boneco/medalhão inteiramente sobrescritas mais adiante pelo **mesmo seletor**, fora de `@media`
(achadas e cortadas por script: `varredura-gravura-tmp/ferr/podar.py`) — sem mudança de tela.

## Prova

Prints em `~/workspace/orquestracao-claude/auditoria-141-sprint/prints-extra/`, prefixo
`fix-inventario-{antes,depois}-{360,412,desktop}-{missao-boneco,missao-mochila,missao-slotvazio,
missao-slotcheio,missao-item,cidade-boneco,cidade-mochila}` (42) + `…-412-missao-pertence` (2).
Medidas em `auditoria-141-sprint/fix-inventario-{antes,depois}-medidas.json`.

## Gates

- `node --test tests/js/*.test.mjs`: 397/397.
- Checadores de tela do CI no servidor falso: `checar-ci` "Tudo certo" (0 FALHA), `checar-herois-tecnicas` "Tudo certo".
- pytest focado (d2, novato, peso, frases dos itens): 54 passed; vizinhança (todo teste que lê
  gravura.css/inventário, 140 arquivos menos a jornada da Guilda): **1770 passed, 44 skipped**.
- stylelint da casa em gravura.css: 1 = base (o `.banner-nevoa` conhecido); trava anti-IA: "Nenhum
  arquivo mudado piorou".
- Pins `?v=`: o servidor troca pelo hash do arquivo (`app/estaticos.py`); nada a subir à mão
  (e o index.html é da sessão irmã neste lote).
