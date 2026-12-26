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
- [ ] Correções
- [ ] Prints A/B nas 3 réguas
- [ ] Gates (testes focados, stylelint, peso)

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
