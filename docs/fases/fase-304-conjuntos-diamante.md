# Fase 304: a gema do Diamante no "Faltam N" da Loja > Visuais

Relato do Erick (29/12 00:37): em Conjuntos, "na parte de comprar tem aquele losango estranho... seria interessante
colocar o diamante, o desenho do diamante".

## Checkpoint

- [x] Achado: `static/mesa/colecao.js:16`, `botaoFaltam()`, o texto `Faltam ${falta} ◆`. É a mesma peça para
      Conjuntos (`cartaoConjunto`) e para todas as outras abas de Visuais (`botoesDe`). As duas chamadas usam
      essa função, então uma troca cobre as duas.
- [x] Ícone certo: `static/art/moeda-diamante.svg`, a gema do saldo (`.moeda-saldo[data-moeda="diamantes"]`) e do
      "?" de Diamantes (`.loja-moeda-ajuda`, 1.25rem) na mesma janela.
- [x] Troca: o `◆` sai; entra um `<img>` dessa arte, 20 px (1.25rem), `alt=""` (o `aria-label` do botão já diz
      "Faltam N Diamantes para comprar"). Tudo fica em `colecao.js` (import dinâmico, fora do peso da primeira tela).
      O cache do módulo sobe de `?v=18` para `?v=19` em `app.js`.
- [x] Teste: `tests/test_ux4_secundarias.py` fixava o `◆`; agora confere a gema e que o `◆` saiu.
- [x] PR #700 (draft), aberto pelo conector.
- [ ] CI verde.

## Outros pontos de compra

Os selos de preço ("N Diamantes") e as confirmações já usam texto, sem losango. O `◆` que resta em `app.js`
(glifos do motor), `gravura.css` (marcador de lista do inventário) e `ux.css` (comentários) não fica em nenhuma
compra.
