# Loja — Parte 2: cartões de Diamantes

Fonte da verdade do andamento. Branch `caju/loja-diamantes-cartao`, sobre `caju/loja-respiro` (Parte 1, `0eb2515`).
PR: não abrir — a mesa publica pela fila.

## Pedido (QA do Erick no celular, 22/12 15:07–15:09)

1. Abas compactas no celular (360×640 e 412×892): menos espaço entre os botões, sem apertar a leitura.
   Desktop não regride (abas numa linha, Parte 1).
2. Tirar a linha duplicada no topo do painel da aba Diamantes, sobre o banner do pacote inicial.
3. Cartões dos 4 pacotes (Punhado, Bolsa, Baú, Tesouro): imagem bem maior, mais respiro em volta, cantos arredondados;
   ordem imagem → nome → "N Diamantes" → botão. O botão vira o preço ("R$ 11,90") e é ele que compra (mesmo fluxo).
4. A arte não muda: só o design do cartão.

## Plano

1. Documento da fase (este).
2. Medir hoje nas 3 vistas (prints "antes"): altura do bloco de abas no celular, origem da linha duplicada, tamanho da imagem.
3. Abas compactas no celular.
4. Linha duplicada fora.
5. Cartão novo (imagem maior + cantos + botão-preço).
6. Checador nas 3 vistas + testes focados + ruff (catraca só se tocar Python) + pins `?v=`.

## Medição "antes" (d1582ca)

- Abas no celular: grade de 3 colunas, 3 linhas de 50 px → bloco de **167 px**, "Diamantes" sozinha na 3ª linha.
- Linha duplicada: o cartão do **Plano Pro** (logo acima do Pacote Inicial) tinha borda de 2 px **e** um anel interno
  (`.dia-pro { box-shadow: inset 0 0 0 3px … }`): duas linhas paralelas na borda.
- Cartão do pacote: arte **44×44 px** (variante de 88 px), quadrada; ordem imagem → nome → qtd → preço (texto) → "Comprar".
  No 360 os cartões caíam em 1 coluna de 299 px com a arte de 44 px no meio.
- Prints em `../prints-loja-diamantes/antes/`.

## O que mudou

- `static/ux.css` (celular ≤ 40rem): abas em flex com quebra, cada aba cresce a partir do rótulo e tem no mínimo 1/5 da
  linha → sempre 4 + 3 em 2 linhas da altura do toque (44 px). Bloco **102 px** (antes 167), fonte 14 px, rótulos inteiros.
- `static/gravura.css`: sai o `box-shadow` inset do `.dia-pro` (fica só a borda de 2 px). Cartão do pacote novo:
  cantos 0,75rem no cartão e na arte, respiro de 0,9rem, arte com `max-width: 10rem` e largura do cartão;
  2 colunas já no 360, os 4 lado a lado no computador (`auto-fit`); quantidade numa linha só (`fs-base`, `nowrap`)
  e botão-preço preso ao pé do cartão (botões alinhados na linha).
- `static/diamantes.js`: arte pela variante **256×256** (`pacote-*-256.webp`, 4–7 KB cada), `decoding=async`;
  o botão leva o rótulo `reais(precoCents)` e chama o mesmo `escolher(host, est, p)` de antes; sai o `<p class="dia-preco">`.
- `static/art/pacote-{punhado,bolsa,bau,tesouro}-256.webp`: reescala do **mesmo master aprovado em 21/12**
  (`proactivity/loja-pacotes-arte-21-12/*.webp`, 2048 px). Diferença média para o master reduzido: 1,5–3,4/255 por canal
  (só compressão). A arte não mudou.
- Pins: `gravura.css` 116→117, `ux.css` 15→16, `app.js` 118→119 (index/admin/changelog), `diamantes.js` 8→9,
  `loja.js` 12→13 (ver Divergências). `tests/test_ajustes_turno_v98.py` acompanha o pin do `app.js` (convenção do #394).
- `scripts/ux/checar-loja-diamantes.mjs`: checador novo (3 vistas, aba Diamantes).

## Divergências

- Arte no 360: **112 px** (2 colunas), não 160 px. Com 1 coluna a arte seria maior, mas os 4 pacotes virariam uma
  coluna comprida de rolagem; 2 colunas mantêm a comparação de preços à vista. 412: 138 px; computador: 160 px.
  O checador cobra ≥ 110 px (2,5× os 44 de antes).
- `loja.js?v=` 12→13: a Parte 1 mudou o `loja.js` sem subir o pin; como esta branch sai junto, subi aqui.
- As variantes de 88 px (`pacote-*.webp`) ficaram sem uso no código; não apaguei (fora do pedido, arte "não muda").
- Pacote Inicial e Pro seguem com o cartão-destaque deles (lista de benefícios + "Comprar o …"): não usam o cartão
  de pacote, então o botão-preço vale só para os 4 avulsos, como diz o pedido.
- Retomada: a sessão anterior morreu com as edições de CSS/JS feitas e sem commit; esta sessão conferiu, mediu e commitou.

## Provas

- `checar-loja-diamantes.mjs`: **antes (d1582ca) 53 falhas → depois "Tudo certo"** em 360×640, 412×892 e 1366×768
  (abas 2 linhas/102 px no celular e 1 linha no computador; sem linha dobrada; arte 112/138/160 px, raio 12 px,
  respiro ≥ 14 px; ordem imagem → nome → qtd → botão; botão = "R$ 4,90/11,90/24,90/49,90", sem "Comprar";
  botões alinhados; o clique em "R$ 11,90" abre a compra da Bolsa com o gateway falso). Prints em
  `../prints-loja-diamantes/depois/`.
- `checar-loja-respiro.mjs` (Parte 1, 3 vistas × 7 abas): tudo certo. `checar-paineis.mjs`: tudo certo.
- pytest focado (loja, loja_tela, loja_vitrine, fase1d_loja, pagamentos_mercadopago, ajustes_turno_v98, mesa_entrega,
  ux5_*, cota_*, paleta, peso_do_front, pinturas, contrapeso): **181 passaram**. ruff: limpo.
  Catraca: não se aplica (Python só no pin do teste).
- `node --test tests/js/*.test.mjs`: 314/314.

## Andamento

- [x] 1. Documento da fase
- [x] 2. Medição "antes"
- [x] 3. Abas compactas
- [x] 4. Linha duplicada
- [x] 5. Cartão novo
- [x] 6. Provas (pytest amplo dos arquivos que leem os estáticos tocados: ver abaixo)

## Retomada (pós-restart, 22/12)

A sessão anterior morreu com o item 6 marcado e o resultado do pytest amplo ainda por escrever. Conferido em `60ed785`:

- pytest amplo: os **110** arquivos de `tests/` que citam `ux.css`, `gravura.css`, `diamantes.js`, `loja.js`, `app.js`,
  `index.html`, `admin.html`, `changelog` ou `art/pacote` → **1293 passaram, 3 pulados, 0 falhas** (25 min).
- `checar-loja-diamantes.mjs` rodado de novo num servidor local falso (`RPG_LLM_FAKE=1 PAGAMENTOS_GATEWAY=falso`):
  **100 OK, "Tudo certo"** nas 3 vistas, com o clique em "R$ 11,90" abrindo a compra da Bolsa em todas.
  Observação: sem `PAGAMENTOS_GATEWAY=falso` a loja de Diamantes fica fechada e o checador só anota "clique não testado".
- ruff: limpo.
- Nada de código mudou na retomada; só este registro.
