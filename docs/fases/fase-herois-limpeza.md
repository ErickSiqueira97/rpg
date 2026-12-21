# Limpeza da tela do herói (hub do personagem)

Fonte da verdade do andamento. Branch `caju/herois-limpeza`, base `c9cf53a` (main, conferida com `git fetch`).

## Pedido (Erick, 21/12 17:20–17:25, prints da tela de Heróis no desktop)

1. Sai o bloco repetido de nome e título do herói no painel principal (`#hub-nome`/`#hub-classe`). Zero redundância:
   o cartão da esquerda e a barra superior já nomeiam o herói.
2. A faixa da Guilda perde o título "Guilda do Arremate" (`#guilda-faixa-titulo`). **Nada é renomeado**: a decisão
   de lore nº 1 segue com o Erick; só essa exibição sai. Status, achado e botões ficam.
3. A barra de ações do herói tem só 3 botões, mesmo peso, mesma faixa: **Inventário** (era "Mochila"), **Técnicas**
   e **Ficha** (sai do canto superior direito e entra na barra, como botão de ação, não aba).
4. O ⋯ do painel sai; entra uma **lixeira** em cada cartão de personagem, que reusa `apagarPersonagem(ficha)`
   (com a confirmação `rpgConfirmar`). Nunca exclusão de um toque.
5. Sai a linha vertical entre "Seus heróis" e o painel (o `border-left` de `#hub`); o respiro fica.

## Onde mora

- `static/index.html`: `<section id="hub">` (cabeçalho, faixa da Guilda, tablist `.abas-pilula`).
- `static/app.js`: preenchimento de `#hub-nome`/`#hub-classe`, selo do rank, `#hub-apagar`, `#hub-perfil`,
  `carregarFichas()` (cartões), teclado do tablist.
- `static/gravura.css`, `static/ux.css`, `static/styles.css`: regras do cabeçalho, do ⋯ e da divisória.
- Testes Python que leem o cabeçalho/⋯ e scripts de tela em `scripts/ux/`.

## Plano

1. [x] Documento da fase + PR aberto.
2. [x] Itens 1 e 2 (HTML + app.js + acessibilidade por `aria-label`).
3. [x] Item 3 (barra com Inventário/Técnicas/Ficha; Ficha fora do tablist de setas).
4. [x] Item 4 (lixeira no cartão, ⋯ removido).
5. [x] Item 5 (divisória vertical) + CSS morto do cabeçalho.
6. [ ] Testes e scripts de tela atualizados para a nova realidade.
7. [ ] Verificação: pytest focado, `node --test`, ruff + catraca, telas nas 3 resoluções.
8. [ ] Push, PR pronto, fila de publicação.

## Andamento

- PR #357 aberto (rascunho) com este documento.
- Itens 1–5 no código (`static/index.html`, `static/app.js`, `static/ux.css`, `static/gravura.css`, `static/styles.css`).
  - Ficha: a barra virou `div.abas-pilula.hub-barra` com um `div[role=tablist].hub-barra-abas` (Inventário, Técnicas) e o
    botão `#hub-perfil.hub-barra-acao` ao lado. As regras `#hub > [role="tablist"]` passaram a `#hub > .hub-barra`.
  - Larguras iguais: padding lateral zerado nos 3 itens (o padding entrava na base do flex e a Ficha saía 19 px maior).
  - Lixeira: `button.ficha-apagar` absoluto no canto do cartão, SVG por `createElementNS` (o projeto não usa
    `innerHTML`), `stopPropagation` e `apagarPersonagem(ficha)`.
  - Divisória: saiu de 3 regras (gravura ≥62rem, ux Técnicas, ux ≥64rem); o `padding-left` (24 px) ficou.
- `scripts/ux/checar-herois-tecnicas.mjs` ganhou as conferências dos 5 itens: 55/55 OK nas 3 telas.
- Próximo: testes Python e demais scripts de tela que liam o cabeçalho/⋯/`#hub > [role=tablist]`.
