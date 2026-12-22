# A Loja vira aba da navegação principal

Documento vivo da frente. Branch `caju/loja-aba-nav`, base `main` `ce0e63f` (com #390 e #373).
Pedido do Erick (22/12 01:51, print de Rankings no desktop): ele circulou o vão da barra de
navegação logo depois de Rankings e escreveu "loja?" — a Loja vira aba da barra principal.

## Contexto

- O PR #391 (na fila) tira os botões de moedas do topo — que eram a porta da Loja — e a
  consequência nomeada foi a Loja ficar só com entradas de contexto ("Ver Loja" em Técnicas,
  fluxo Pro). A resposta do Erick é a aba na navegação.
- A barra do lobby tinha 5 abas (Heróis · Aventuras · Duelos · Amigos · Rankings); no desktop
  sobrava o vão que ele circulou.

## O que muda

- `static/index.html`: botão `#tela-tab-loja` depois de Rankings, `role="tab"` e
  `aria-controls="loja-dialog"`, ícone de bolsa no mesmo traço das irmãs (grade 24, traço
  redondo, sem preenchimento). Sem `data-tela`: não é uma tela do lobby e não entra no
  `lobbyTela` salvo.
- `static/app.js`: a aba abre a mesma Loja de sempre (`abrirLoja()`, saldos no título, do
  #384). Como o ouvinte geral das abas marca a Loja como selecionada e esconde os painéis,
  um ouvinte em fase de captura na barra guarda a aba ativa antes do clique valer; no
  `close` do diálogo, a aba de origem volta (`ativarAba`) e o `aria-labelledby` do diálogo
  volta para `loja-titulo`. Quem abre a Loja por outros caminhos (Técnicas, Diamantes) não
  muda de aba: a guarda só existe quando a abertura veio da aba.
- `static/gravura.css`: no celular a barra de baixo passa de 5 para 6 colunas
  (`repeat(6, ...)`), uma por aba — mesmo peso para as seis, sem apertar as irmãs além da
  divisão igual que a barra já fazia. Os estilos da aba (pílula do ícone, rótulo só na ativa)
  são os mesmos das irmãs, porque todos miram `[role=tab]`.
- Versões de estáticos: `gravura.css?v=115` (index/admin/changelog) e `app.js?v=116`
  (index). `ux.css` não muda. Atenção ao #391: ele sobe app.js para v116 e ux.css/gravura
  um passo além na branch dele — se ele mergear antes, o vigia/mesa resolve o bump.

## Testes que mudam junto (a contagem é o comportamento novo)

- `tests/test_saguao.py`: a barra passa a ter 6 abas (a asserção da grade deriva da contagem).
- `tests/test_ajustes_turno_v98.py`: o pin do `app.js` acompanha o v116.
- `scripts/ux/checar-rankings.mjs`: a conferência da barra espera 6 abas.

## Aceite

- Desktop: clicar em Loja abre a Loja; fechar devolve à aba de origem, com a navegação íntegra.
- Celular (360×640 e 412×892): a barra de baixo mostra as 6 abas sem vazar para o lado e sem
  quebrar o toque das irmãs; a Loja abre e fecha do mesmo jeito.
- Checadores da casa verdes (hud, rankings, celular, ci) e pytest da vizinhança verde.
