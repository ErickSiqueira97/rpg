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

- [ ] 1. Documento da fase (este).
- [ ] 2. `app.js`: Loja em modo tela na cidade, modal fora; barra fecha a Loja; Esc/fundo.
- [ ] 3. CSS do modo tela (plano, sem moldura, sem X) nas 3 vistas.
- [ ] 4. Checador `scripts/ux/checar-loja-nav.mjs` (360×640, 412×892, 1366×768) + ligação no CI.
- [ ] 5. Vizinhança: checadores da Loja (`checar-loja-respiro`, `checar-loja-diamantes`, `checar-ci`) e testes focados.
- [ ] 6. ruff + catraca; resumo.

## Checkpoint

Passo 1 feito.
