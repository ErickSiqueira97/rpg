# Cartão 328 — D10: camada de leitura no celular (janela Rank A e sobreposições)

Origem: playtest do Quati, fatia A–S, corrida de 29/12 11:12–11:31. Branch `caju/cartao328-d10-leitura`.

## Pedido

1. Janela do Rank A opaca e legível em 360×640, 412×892 e 1366×768, sem o fundo vazar.
2. Diálogos sem corte nas réguas do celular.
3. A voz não cobre a narração.
4. Aviso rápido (toast) completo, sem cortar a frase.

## Checkpoint (fonte da verdade)

- [x] Servidor local (modo falso, porta 8838, banco próprio em `~/tmp328`) e contas rank A nível 12.
- [x] **1. Janela Rank A.** Reproduzido na arte renderizada: a 60 ms da entrada, a janela de "A Coroa de Ferrugem"
  está translúcida e a lista aparece através do texto. Causa: `opacity: 0` no keyframe `aventura-janela-entra`
  (`static/aventuras.js`). O cartão 172 já tinha corrigido isso em `63006a9b`, mas a branch `caju/cartao172-textos`
  nunca entrou na main. Reaplicado nos quatro keyframes de entrada de janela (janela de detalhes, folha de confirmação
  do celular `ux-folha-sobe`, mapa em tela cheia `mp-abre`, pós-partida `pp-abre`): só movimento; o véu escuro
  continua entrando aos poucos. Depois: a 60 ms a janela já está opaca nas 3 réguas.
- [x] **2. Diálogos cortados.** Varri com sonda, depois de abertos, nas 3 réguas: a confirmação do deck, "Começar
  agora?", a janela de detalhes, a ficha do herói e o mapa em tela cheia. Nenhum corta: o que passa da tela rola, e nada
  vaza na largura. O corte visível vinha de dois lugares que esta frente já trata: a folha de confirmação subindo
  translúcida e deslocada (item 1) e o aviso do bestiário com reticências (item 4). **Não reproduzi** um diálogo que
  continue cortado depois de aberto. Se o Quati tiver o print, ele diz qual tela é.
- [x] **3. Voz.** Reproduzido: no computador, a faixa "Narrador lendo · Pausar · Parar" flutuava (`position:
  absolute`) sobre a última linha da narração. No celular a regra que a punha no fluxo morava no `celular.css`
  tardio, então ela também flutuava até essa folha chegar. Agora ela fica no fluxo, no alto do formulário da jogada,
  já pelo `ux.css`, em toda régua, e plana (regra 10: borda só nos botões). Sonda: 0 linhas da narração cobertas em
  360, 412 e 1366 (antes, 1 no computador).
- [x] **4. Toast.** O `rpgAviso` (aviso rápido) quebra linha certo nas 3 réguas (testado com uma frase de 3 linhas). O
  aviso que cortava a frase era o selo do bestiário: `nowrap` + reticências ("Nova entrada no bestiário: Enxame de
  Serpe…" no 360). Agora a frase quebra linha. Com uma linha, a altura líquida segue 0 e a narração não se move. Só a
  2ª linha toma espaço da coluna (24 px no 360). O selo também deixou de invadir 4 px da linha do Objetivo, falha que o
  `checar-bestiario-aviso.mjs` já acusava na main.
- [x] Testes: `tests/test_cartao328_leitura.py` (passa na branch, falha nos arquivos da main);
  `tests/test_fase1d_celular.py` exige a faixa no fluxo em toda folha (antes só no `celular.css`);
  `scripts/ux/checar-bestiario-aviso.mjs` com a regra nova (frase inteira; a narração só perde a 2ª linha) — tudo certo
  nas 3 réguas × 2 temas.
- [x] ruff limpo; catraca sem regressão; `test_peso_do_front` verde; `node --test tests/js/*.test.mjs` 552/552.
- [x] Suíte Python inteira fora do tmpfs (`-n 4`, basetemp em `~/tmp328`): 7617 passed, 126 skipped; `test_carga::test_cem_jogadores_simultaneos` deselecionado (tempo, divide a máquina).
- [x] **Ajuste pro merge (30/12).** Main atual (`17a12526`) mesclada sem conflito. A falha do job "padrão anti-IA"
  era o stylelint de tokens em `static/ux.css:2651` (`margin-bottom: -1.5rem`), não o checador do bestiário. Virou
  `calc(-1 * var(--espaco-largo))` (mesmo 1,5rem), registrada no § U7 (`excecoes-ux.md` e config); o teste do cartão
  confere a forma em token e que `--espaco-largo` vale 1,5rem. Trava local: ux.css 0→0.

## Divergências do plano

- O `checar-bestiario-aviso.mjs` exigia "cabe numa linha". Mudou para "frase inteira em até 2 linhas". O aviso curto
  continua exigindo 1 linha, e a narração continua sem se mover quando ele tem 1 linha.
- Item 2 sem reprodução própria; ver acima.
- A régua "até 2 linhas" do `checar-bestiario-aviso.mjs` aguarda confirmação do Erick (não bloqueia o merge).
