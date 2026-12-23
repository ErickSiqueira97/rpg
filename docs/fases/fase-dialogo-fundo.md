# Fase — Fundo sólido da janela de detalhes (lapidação visual, 22/12)

Achado da conferência de produção de 22/12 02:27 (desktop): o diálogo de detalhes da mesa
em Aventuras (conferido na mesa do Krampus) apareceu **semitransparente** — os cartões da
lista atrás dele transparecendo pelo painel, com títulos de outras aventuras visíveis por
trás do texto. Achado menor no mesmo print: o painel do sininho aberto cobre parte da aba
"Todas" de Aventuras.

## Diagnóstico (provado, não estimado)

- A janela `#aventura-janela` **não declara fundo próprio**: o bloco de estilo dela
  (`static/aventuras.js`, `ESTILO`) só dá tamanho, posição e animação. O fundo sólido vem
  emprestado da regra compartilhada `dialog.perfil` (`static/gravura.css`), e a cor do
  `::backdrop` também.
- Medido no código atual (servidor local, Playwright): com tudo carregado certo, o fundo
  computado é sólido nos dois temas — `rgb(238, 226, 198)` no claro e `rgb(36, 27, 18)` no
  escuro, opacidade 1. Ou seja: o defeito não é o valor do fundo; é a janela **depender** dele.
- Reprodução do sintoma: injetando `dialog.perfil { background: transparent }` (o que
  qualquer divergência da regra compartilhada faz — ex.: `gravura.css` velho/divergente no
  cache, modo de falha já provado neste projeto no #388), o fundo computado da janela vira
  `rgba(0, 0, 0, 0)` e o print fica igual ao da conferência: texto da janela sobre os
  cartões da lista, títulos de outras aventuras legíveis por trás. A regra emprestada tem
  especificidade maior que a regra-base `dialog` do `styles.css`, então nem a base salva.
- Varredura dos diálogos principais: sofrem do mesmo empréstimo (regra própria sem fundo,
  fundo vindo de `dialog.perfil`) a **Loja** (`#loja-dialog`, classes `perfil loja`; a regra
  própria em `static/mesa/mesa.css` também não declara fundo) e as **confirmações**
  (`dialog.confirmar`, incl. o termo). Declaram fundo próprio e estão sólidos por construção:
  ficha (`#ficha-dialog`), folha de baixo (`dialog.folha-baixo`), folha de técnicas
  (`dialog.tec-folha`), pós-partida (`dialog.pp`) e os diálogos de Rankings (`dialog.rk-*`).

## Correção (só legibilidade; sem mudar layout nem comportamento)

1. `static/aventuras.js` (`ESTILO`): a janela declara o próprio fundo —
   `background-color: var(--papel); background-image: var(--grao); color: var(--tinta)` —
   e o próprio `::backdrop` (`rgb(27 18 10 / 65%)`, a cor que já vinha do `dialog.perfil`).
   Como o seletor é por id, nenhuma regra compartilhada tira o fundo dela de novo.
   Sobe a versão do módulo: `aventuras.js?v=4` → `?v=5` em `static/app.js`.
2. `static/mesa/mesa.css`: a Loja declara o próprio fundo pela regra do id dela
   (`#loja-dialog`, com as reservas que o arquivo já usa) — pelo id, como a janela, para a
   garantia não depender de ordem de cascata. Sobe `mesa.css?v=22` → `?v=23` em
   `static/index.html` e `static/mesa-prototipo.html` (régua de versão única por estático).
3. Confirmações/termo: nomeados, sem mudança neste PR — a regra própria e a emprestada
   moram no mesmo arquivo (`gravura.css`), sem a divergência entre arquivos que atinge a
   janela e a Loja (cada uma com folha de estilo própria, carregada tarde e versionada à
   parte).

## Sininho — veredito

Medido nos 3 tamanhos: o painel é `position: fixed; top: 3.25rem; right: 0.5rem`
(`static/ux.css`) — nasce em 52 px, pendurado na barra do topo (a caixa do sino mede
~66 px de altura e a barra inteira ~72 px, porque a linha de navegação vive no mesmo
elemento; o painel sobrepõe ~14 px da faixa de baixo dessa linha, como um menu suspenso
encostado em quem o abriu). Ele cobre parte da linha de abas enquanto aberto — no
desktop, o canto da aba "Histórico" e a aba "Todas" — e fecha ao clicar fora (conferido:
o `<details>` fecha) e ao apertar Esc. Cobrir conteúdo enquanto aberto é o comportamento
normal de um painel suspenso: **sem correção** — mexer na âncora não é lapidação, é outro
desenho. O checador desta fase trava as propriedades do desenho (topo fixo na faixa da
barra, painel dentro da tela, fecha ao clicar fora) para não regredir em silêncio.

## Verificação

- `scripts/ux/checar-dialogo-fundo.mjs` (novo): nos 3 tamanhos (360×640, 412×892,
  1366×768) e nos 2 temas, confere o fundo sólido (alfa 1) da janela de detalhes e da Loja,
  **também com a regra compartilhada neutralizada** (a simulação que reproduz o sintoma),
  a âncora e o fecha-ao-clicar-fora do sininho, e guarda as capturas.
- `scripts/ux/checar-aventuras.mjs` (a tela dona da janela) e a suíte JS da casa.
  Nota de controle (22/12): o `checar-aventuras` tem uma falha **pré-existente e
  intermitente** no passo "abandonar" ("o cartão em andamento tem Abandonar à vista
  (undefined)"), reproduzida em corrida de controle na main pura (`ce0e63f`, sem esta
  correção) — ora em 360×640, ora em 1366×768, com o script morrendo no clique seguinte.
  Não é regressão desta fase; fica nomeada para a frente dona do checador.

## Checkpoint

- [x] Diagnóstico com reprodução do sintoma (sondas locais, 22/12).
- [x] Correção aplicada (janela + Loja, fundo pelo seletor de id nos dois).
- [x] Checador novo verde nos 3 tamanhos × 2 temas (43 asserções, TUDO CERTO);
  `checar-aventuras.mjs` com a falha pré-existente do "abandonar" (controle na main pura
  reproduz — não é regressão desta fase).
- [x] PR #396 aberto e operação `merge-396-dialogo-fundo-solido` registrada na fila de publicação.

## Cura do CI vermelho (22/12, rebase na main `59c3473`)

- Causa do vermelho: **duas falhas determinísticas do próprio PR**, reproduzidas local em 3.13
  (não era flake nem dependência de ordem/ambiente):
  - `test_fase41_aventuras::test_painel_baixa_so_quando_abre` ainda exigia `aventuras.js?v=4`
    (o PR subiu para v=5) → repinado em v=5, mesmo contrato.
  - `test_arte_ia::test_paginas_usam_a_mesma_versao_dos_estaticos`: `mesa-prototipo.html`
    ficou em `mesa.css?v=22` enquanto o `index.html` subiu para 23 → a página acompanha (23).
- Rebase sem conflitos; a main trouxe `sigla` em `aventuras.js` (#397) — preservada junto do fundo.
- Pós-rebase: vizinhança 1452 passed, JS 314/314, `checar-dialogo-fundo.mjs` 43/43 TUDO CERTO,
  `catraca.py` exit 0.
- [x] Cura aplicada; publicação com a mesa.

## Segunda cura — "falha real em testes de tela" depois da main nova (22/12, rebase na main `4511be3`)

- O vermelho registrado pelo vigia (run pull_request de `761be88`, passo `painel Aventuras (4.1)`) rodou com a
  main ainda em `59c3473`, a mesma árvore do run de push que passou: intermitente. A causa da família foi provada e
  curada na main pelo #406 (`checar-aventuras`: teto de cadastro e esperas), que este rebase traz.
- Rebase sem conflitos; pins sem colisão (`mesa.css` 22→23 e `aventuras.js` 4→5 continuam livres na main).
- Job de telas fiel ao `ci.yml`: aventuras verde (o passo que caía), `checar-ci`, duelo, termo, heróis verdes.
  `checar-saguao-link` teve falhas intermitentes de espera fixa (comportamento certo nas capturas), as mesmas do
  #394 e já registradas na main pelo #406 — fora deste PR.
- Pytest focado 118 verdes, ruff limpo, catraca exit 0.
