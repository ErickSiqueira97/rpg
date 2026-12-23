# A Loja mantém o menu de navegação no celular

Documento vivo da frente. Branch `caju/loja-menu-navegacao`, base `ssh/main` `b5d204d` (#439), conta 3.

## Origem

- Item 6 do testador Samuel: ao entrar na Loja o menu de navegação some e fica só o X.
- Regra do Erick (23/12 00:02–00:03, com print): **"Tem que ter o menu de navegação no celular."**
  A navegação só some dentro da missão (onde manda o HUD). Nunca na Loja.
- Referência: Missão 15 do Astra (Navegação Principal do Multiverso — inferior no celular, some na missão).
  Escopo deste lote: só a Loja voltar a mostrar a navegação do jogo, com o componente que as outras telas
  já usam (a `.lobby-nav`), sem menu novo, sem caixa dentro de caixa e sem redundância.

## Causa

Desde o #394 a aba Loja abre `#loja-dialog` com `showModal()`: o diálogo entra na camada de cima, ocupa a
tela inteira no celular (0..640 em 360×640) e deixa todo o resto inerte — a barra de baixo fica coberta
e sem toque. No computador a Loja abre como janela centrada sobre a página escurecida.

## Desenho

- **Na cidade (lobby visível)** a Loja vira uma tela do lobby: o `<dialog>` é posto dentro do `#lobby`,
  depois das telas irmãs, e abre com `show()` (sem modal), em fluxo, na mesma régua das outras telas
  (`data-modo="tela"`). A aba Loja fica selecionada pelo `ativarAba` como qualquer irmã (as telas do
  lobby se escondem). Tocar noutra aba da barra fecha a Loja e vai direto para a tela tocada.
- **O X sai na tela** (redundante com a barra). O detalhe de item já tem o próprio fechar; Esc fecha só
  o detalhe aberto.
- **Fora da cidade (missão, duelo)** nada muda: o diálogo volta ao lugar de origem e abre modal, com X,
  como hoje. A barra do lobby não existe ali; o HUD manda.

## Passos

- [x] 1. Documento da fase (`331c0ca`).
- [x] 2. `app.js`: Loja em modo tela na cidade, modal fora; barra fecha a Loja; Esc/fundo (`4a180df`).
- [x] 3. CSS do modo tela (plano, sem moldura, sem X) nas 3 vistas (`4a180df`); no celular a folha do detalhe
  de item passa por baixo da barra (z 39) e reserva 4.6rem no pé (`ccd1324`).
- [x] 4. Checador `scripts/ux/checar-loja-nav.mjs` (360×640, 412×892, 1366×768), passo "Loja com a navegação"
  no job de telas do CI (`ccd1324`). 163 OK, 0 falha.
- [x] 5. Vizinhança local verde: `checar-ci` (239 OK, axe incluído), `checar-loja-respiro`, `checar-loja-diamantes`,
  `checar-herois-tecnicas`, `checar-hud`; pytest focado 406 + peso/tela 232 passaram.
- [x] 6. `ruff check .` limpo; `python scripts/catraca.py` saída 0.

- [x] 7. Base atualizada com a main `3a26f34e` (pós-#446) no merge `a8c2c51`. Conflito só em `static/app.js`
  (`abrirLoja`): o `abrirJanelaLoja` desta frente roda dentro do `try/finally` da flag `lojaAbrindo` do #443, e o
  ouvinte de `close` mantém a guarda `lojaDialog.open || lojaAbrindo`; `static/duelos.js` (adiamento com timer do
  #443) veio da main sem conflito. Conflito semântico: `/privacidade` e `/excluir-conta` (#440) chegaram com
  `ux.css?v=19`; foram para `v=20` (`f466ef8`), senão `test_arte_ia::test_paginas_usam_a_mesma_versao_dos_estaticos`
  reprova.
- [x] 8. Base atualizada com a main `dee226b2` (pós-#437) no merge `d35b647`. Conflito só no pin do gravura.css
  em `changelog`, `privacidade` e `excluir-conta`: fica o `v=120` da main (igual a index/admin). Colisão de pin:
  o #437 e esta frente subiram os dois o ux.css de 19 para 20 com conteúdos diferentes; o arquivo mesclado leva
  os dois, então o pin foi para `v=21` nas 4 páginas (`6360fdb`). Reverificado: pytest focado (Loja/lobby/saguão
  + todos os testes de pin `?v=`) 848 passaram; `ruff` limpo; catraca saída 0; `checar-loja-nav` 163 OK,
  `checar-loja-respiro` 83 OK, `checar-loja-diamantes` 97 OK, `checar-ci` 199 OK, todos com 0 falha.

## Divergências (nomear no corpo do PR)

- `checar-ci.mjs` mudou de expectativa: o trecho do #394 exigia a Loja modal "com Duelos por baixo" e o Esc
  fechando. A regra do Erick (23/12) troca esse comportamento; o trecho agora exige a barra à vista, sem modal,
  e a saída pela barra. Não é afrouxamento: é o comportamento novo, medido.
- Esc na Loja da cidade fecha só o detalhe aberto; a Loja em si sai pela barra (como as telas irmãs).
- Ponto para o Erick decidir (fora do escopo, não mexido): com a Loja como tela, o saldo do topo e os saldos
  do título da Loja aparecem juntos (antes o modal cobria o topo). São o mesmo componente (#424); o da Loja
  tem o "?" e o destaque da moeda da aba.

## Checkpoint

Frente pronta para a mesa publicar (sem push, sem PR, por ordem). Pins: app.js v120, ux.css v21, gravura.css v120 (pós-#437).
