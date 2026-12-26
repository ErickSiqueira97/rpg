# Cartão 204: aba Diamantes (os 4 itens que sobraram da F6)

**Conta 3** · base `456160f5` (main com #635) · branch `caju/cartao204-diamantes` · 26/12/2026
Brief: `prompt-conta3-cartao204.md` (decisão do Erick, 26/12 ~16:08: aplicar as 3 recomendações da mesa).
Arquivos: `static/ux.css` (só o bloco `:disabled`, ~:2215), `static/diamantes.js` (cartão do Pacote Inicial),
`static/gravura.css` (etiqueta de canto, no bloco `.dia-*`), testes.

## Checkpoint

- [x] Documento da fase e linha no mapa.
- [ ] **1. Zebrado do `:disabled`**: sai o `repeating-linear-gradient`; o desabilitado é o mesmo botão, apagado na
  paleta oficial, padrão único do jogo. Conferir a vitrine com a venda fechada e o "Li e aceito" do Termo.
- [ ] **2. Um padrão de compra**: o Pacote Inicial passa de `botao-selo` para `botao-contorno`, como o Pro e os
  pacotes; o destaque vira uma etiqueta de canto "Inicial".
- [ ] **3. Bônus da API no cartão**: ver "Divergência" abaixo. Não entra sem a mesa responder.
- [ ] **4. Tira vazia sob as abas no computador**: medir no build atual.
- [ ] Testes focados + vizinhança, `ruff check`, `python scripts/catraca.py`.
- [ ] Prova nas 3 réguas (360×640, 412×892, 1366×768): Diamantes fechada e aberta, Termo de Conduta.

## Divergência: o item 3 (bônus)

O brief manda renderizar "+N de bônus" quando `bonus > 0` (Bolsa 10, Baú 20, Tesouro 30). Mas esse número **não
é creditado**: o pedido congela e credita só `diamantes` (`app/pagamentos.py:165`, `diamonds: pacote["diamantes"]`;
crédito em `app/pagamentos_store.py`, chave `compra:{pedido}:credito`). A auditoria do cartão 128 já o chamava de
"% só exibido" (`docs/fases/fase-diamantes-128.md:59`). E como porcentagem ele também não bate com os preços: o
Diamante por real sobe ~3 % (Bolsa), ~8 % (Baú) e ~18 % (Tesouro) em relação ao Punhado.

Na tela de compra com dinheiro real, "+10 de bônus" ao lado de "250 Diamantes" faz o jogador esperar 260, e ele
recebe 250. A Conta 3 não põe esse texto sem a mesa escolher uma das saídas:

- (a) o texto diz o que já está dentro do número (ex.: "inclui 10 de bônus") e a tabela passa a ser montada assim;
- (b) o bônus passa a ser creditado de verdade (mexe na economia e nos pagamentos: frente própria);
- (c) o campo sai da API e o item 3 fecha sem texto;
- (d) o número vira a vantagem real sobre o Punhado, calculada a partir do preço (ex.: "+3 %", "+8 %", "+18 %").

O código do cartão fica pronto para receber a linha (mesma tipografia dos benefícios, só com `bonus > 0`) assim
que a mesa responder.

## Cruzamento com a família Loja (ainda em merge)

- `static/diamantes.js`: a F6 (#629) troca a linha 106 (texto do Pro); este cartão mexe no bloco do Pacote Inicial
  (~:115–124). Blocos diferentes.
- `static/ux.css`: a F5 (#633) e a F7 (#630) mexem nas linhas 728–869, 1556–1694 e 2057; o `:disabled` fica na ~:2215.
- `static/gravura.css`: a F6 reescreve `.dia-destaques`/`.dia-destaque`/`.dia-fechado`/`.dia-destino`; a etiqueta
  entra numa regra nova logo abaixo do bloco do destaque, sem reescrever as linhas da F6.
- `docs/mapa-do-que-falta.md`: mesma linha disputada da família (ver a op `nota-conta3-ciclo-mapa-loja`).
