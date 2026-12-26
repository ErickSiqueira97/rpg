# Fase: cartão 269 — no computador, a narração da missão usa a largura da caixa

Dona: Sasa. Branch `caju/cartao269-narracao-largura`, base `main` `896c1a2a` (#559).
Brief: `~/workspace/orquestracao-claude/brief-missao-largura-narracao.md`.

## Defeito (Erick jogando, 26/12 11:54, desktop, Prova da Guilda)

Na tela da missão no computador a caixa de narração ocupa a coluna, mas o texto fica numa coluna estreita no meio,
com faixas mortas dos dois lados. No celular a medida está certa e não muda.

## Diagnóstico (conferido no CSS)

`static/ux.css`, bloco F4g (`@media (min-width: 60rem)`, só computador):

```css
#jogo .log-moldura > #log > .lance, #grupo-mesa .log-moldura > #grupo-log > * { max-width: 70ch; margin-inline: auto; }
```

Cada lance da narração ganha teto de 70ch e é centralizado na moldura: as duas faixas mortas. A mesma regra serve a
narração da mesa em grupo (`#grupo-log`): mesma régua, entra no ajuste.

## Passos

- [ ] 1. Documento da fase (este)
- [ ] 2. Prints e medidas ANTES (360×640, 412×892, 1366×768)
- [ ] 3. CSS: a narração usa a largura útil da caixa no computador; celular intocado
- [ ] 4. Prints e medidas DEPOIS
- [ ] 5. Gates: testes focados + vizinhança, ruff, catraca, peso da primeira tela
- [ ] 6. Push SSH, op na fila, resultado

## Checkpoint

Passo 1 em andamento.
