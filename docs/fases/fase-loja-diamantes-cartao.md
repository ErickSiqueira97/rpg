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

## Andamento

- [x] 1. Documento da fase
- [ ] 2. Medição "antes"
- [ ] 3. Abas compactas
- [ ] 4. Linha duplicada
- [ ] 5. Cartão novo
- [ ] 6. Provas
