# A Loja vira aba da navegação principal

Documento vivo da frente. Branch `caju/loja-aba-nav`, base `main` `ce0e63f` (com #390 e #373); rebaseada na cura sobre `59c3473` (#399).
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
  #384). Um ouvinte em fase de captura na barra trata o clique na aba Loja e **não deixa o
  clique seguir** para o ouvinte geral das abas (que esconderia os painéis do lobby): guarda
  a aba ativa, marca só a Loja como selecionada e abre o diálogo, com a tela atual desenhada
  por baixo. No `close` do diálogo, a aba de origem volta (`ativarAba`). O `ativarAba` não
  mexe mais em painel `<dialog>`: antes ele punha `hidden` no `#loja-dialog` a cada troca de
  aba e a Loja passava a abrir como modal invisível (vermelho do `checar-ci`, curado em
  `a61eed7`). Quem abre a Loja por outros caminhos (Técnicas, Diamantes) não muda de aba.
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
- `scripts/ux/checar-ci.mjs`: prova o caminho pela aba (abre visível, marcada, Duelos por
  baixo; fechar volta a Duelos e a Loja reabre visível pelo botão de sempre).

## Checkpoint — cura (22/12)

- Rebase sobre a main `59c3473` feito: os 3 commits originais íntegros (range-diff só muda o
  contexto do `duelos.js?v=36` da main), mais `a61eed7` (correção do diálogo invisível).
- Conflito único: `static/index.html`, linha do `app.js` vizinha ao `duelos.js` — ficou
  `app.js?v=116` (deste PR) + `duelos.js?v=36` (da main).
- Vermelho de tela do head antigo `3c061c6` reproduzido (`checar-ci`: 4× "#loja-dialog
  aparece") e curado; vizinhança pytest (70 arquivos, 975) + JS (314) verdes; `checar-ci`,
  `checar-rankings`, `checar-hud`, `checar-herois-tecnicas`, `checar-aventuras` verdes;
  ruff e catraca exit 0. Detalhe e pins × #391 no `RESUMO.md` do worktree da cura.

## Segunda cura — "falha real em testes de tela" depois da main nova (22/12, rebase na main `4511be3`)

- Os vermelhos registrados pelo vigia (run pull_request de `a3599c3`, passo `telas`) rodaram com a main
  ainda em `59c3473`, a mesma árvore do run de push que passou: vermelho e verde na MESMA árvore → intermitente,
  não regressão do PR nem da main nova.
- Rebase sem conflito de texto, mas com **colisão silenciosa de pins**: a main tomou `gravura.css?v=115` (#386),
  `app.js?v=116` (#376) e depois `app.js?v=117` (#418); o git absorveu as trocas iguais de número. Commit de pins:
  **`app.js?v=118`** e **`gravura.css?v=116`** (index, admin, changelog, `test_ajustes_turno_v98`).
- Job de telas fiel ao `ci.yml`: `checar-ci` verde (o passo que caía), duelo, termo, aventuras, heróis verdes.
  `checar-saguao-link` teve falhas intermitentes de espera fixa (comportamento certo nas capturas) que também
  aparecem na #396 e foram registradas na main pelo #406 — fora deste PR.
- Pytest focado 118 verdes, ruff limpo, catraca exit 0.

## Aceite

- Desktop: clicar em Loja abre a Loja; fechar devolve à aba de origem, com a navegação íntegra.
- Celular (360×640 e 412×892): a barra de baixo mostra as 6 abas sem vazar para o lado e sem
  quebrar o toque das irmãs; a Loja abre e fecha do mesmo jeito.
- Checadores da casa verdes (hud, rankings, celular, ci) e pytest da vizinhança verde.
