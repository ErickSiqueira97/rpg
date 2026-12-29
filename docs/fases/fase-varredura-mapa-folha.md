# Fase — Varredura Visual, cartão 196: a folha do mapa (tela cheia da missão)

**Achado:** seção "Folha do mapa → Cartão 196" de `varredura-visual-resultado.md`. No celular o
pergaminho ocupava só o terço de cima (55% de faixa morta no 412×892, 35,5% no 360×640), o título
ficava no rodapé (290 a 506 px longe da carta), os controles eram três quadrados cinza, o anel de
escolha era um círculo dourado de 12–13% da largura em volta de um marco pequeno e os redemoinhos da
névoa não tinham rótulo.

## Correção (só `static/mapa.css`, `static/mapa.js` e os pins no `index.html`)

- **Folha no celular e no tablet em pé:** título em cima, colado à carta; o pergaminho ocupa a altura
  que sobra (o papel continua além da moldura da carta, sem faixa preta); legenda inteira logo embaixo,
  numa grade de 2 colunas; o cartão do ponto entra no fluxo embaixo da legenda, sem cobri-la.
- **Controles:** uma régua só, no papel e na tinta da carta, com ícones a traço (+, −, cantos), sem
  borda nos botões (Regra 10: a borda é da régua) e 48 px de toque.
- **Anel de escolha:** `mp-escolha`, justo ao marco (raio do marco + 6), visível só no foco e na
  escolha; a área de toque (`mp-alvo`, 37) segue grande e invisível.
- **Névoa:** cada redemoinho ganha a legenda de carta antiga "terra incógnita" (letreiro `subtitulo`
  da carta, 15 px); ela entra na régua de colisão com o menor peso, então nunca tira o lugar de um nome
  de verdade e some quando não cabe.
- **2ª passada (peso):** os tetos de `tests/test_peso_do_front.py` (primeira tela 240 KB, CSS tardio
  10 KB) estavam no limite. Saíram regras mortas (sombra do quadro e halo do rótulo, ambos sobrescritos
  depois; legenda "atual" repetida; o bloco 40rem coberto pelo do cartão), a régua de zoom virou um
  laço só e saiu a camada morta do jogador no `desenhar`. Pins: `mapa.css?v=25`, `mapa.js?v=23`.

## Medidas (folha do mapa, `varredura-196-trabalho/{antes,depois}`)

| régua | faixa morta (antes → depois) | carta na tela | título → carta | anel / marco | anel % largura | névoa rotulada |
|---|---|---|---|---|---|---|
| 360×640 | 35,5% → 8,8% | 37,3% → 66,9% | 290 → 37 px | 4,11 → 1,67 | 13,3% → 5,4% | 0/2 → 2/2 |
| 412×892 | 55% → 6,3% | 30,8% → 78,1% | 506 → 37 px | 4,11 → 1,67 | 11,7% → 4,7% | 0/2 → 2/2 |
| 1366×768 | 10% → 10% | 52% → 52% | 38 → 38 px | 4,11 → 1,67 | 3,5% → 1,4% | 0/2 → 2/2 |

Legenda sem corte nas 3 telas; o cartão do ponto não cobre "Você está aqui" em nenhuma; 0 erro de JS.

## Pendências nomeadas

- **Nós num canto (defeito 6):** as posições vêm do servidor (`app/mapas.py`, coordenadas da missão);
  não foram forçadas no CSS. Redistribuir é trabalho de dados do mapa.
- **`ux.css`:** as regras antigas do título embaixo (`ux.css:322-330`, `:1701-1704`) e da legenda
  (`:1436`) seguem lá; o `mapa.css` vence repetindo a classe. Saem na faxina do `ux.css`.
- **Peso:** a primeira tela fica a 4 B do teto e o CSS tardio a 10 B. O próximo PR que engordar
  a primeira tela vai precisar enxugar ou rediscutir o teto.

## Checkpoints

- [x] Branch `caju/varredura-mapa-folha` a partir da main `c5be3000`.
- [x] Medida do ANTES (360/412/1366, começo e explorando, livre e com ponto escolhido).
- [x] Correção principal (`efc0ebc5`).
- [x] 2ª passada avaliada; a legenda da névoa, que ela apagava, voltou; commit `8430a25c`.
- [x] Medida do DEPOIS + prints.
- [x] Gates: pytest focado (15 arquivos de mapa/tela/peso) 566 passed; JS 418/418; stylelint de
      tokens `mapa.css` 35 → 33; peso primeira tela 245.756/245.760 B, tardio 10.230/10.240 B.
- [x] Relatório + op `push+pr` na fila.
