# Fase: os chips de Ação/Bônus/Reação animam ao gastar (cartão 271)

Branch `caju/cartao271-chips-gasto`, empilhada sobre o #614 (`caju/combate-alvo-unico`). Nasceu sobre o head `a8bc6b75`;
em 27/12 foi rebaseada sobre o head verde `e40b75d4` (ver "Rebase sobre o #614 verde").
PR em draft com base na branch do #614, não na main. Segue o Plano de Animação da casa (`plano-animacao.md`).

## O pedido

Quando o jogador gasta Ação, Ação Bônus ou Reação no combate, o chip correspondente faz um pulso curto que diz "foi
consumido". Leis do plano: só transform/opacity, toque pula, `prefers-reduced-motion` desliga, sem loop decorativo.
O estado final (chip gasto) tem que ficar óbvio depois da animação: a animação não substitui o estado.

## Desenho

1. **Quando é um gasto novo.** O motor zera os três recursos no começo de cada rodada (`turno.zerar`), e cada
   mensagem é uma rodada. Duas mensagens seguidas de ataque deixam `acao.usada = true` nas duas: comparar só
   "livre → usada" no cliente perde o segundo gasto. Por isso o servidor passa a contar as rodadas
   (`world["rodadaDoTurno"]`, +1 em `turno.zerar`), e o número chega ao cliente pelo `mundo_publico` sem mudar o
   formato de `turno`. Um chip carimba quando está usado na rodada **seguinte** à do último desenho, ou quando passou de
   livre para usado na mesma rodada. Primeiro desenho (recarga, volta à missão), redesenho, recusa sem rodada
   (`semRodada`) e salto de rodada (outra missão) não carimbam. Save antigo sem o contador cai no "livre → usado".
2. **Estado primeiro.** O chip já nasce com `data-usada="true"`, a palavra "usada" e o visual de gasto. O carimbo é só
   enfeite por cima: começa em `scale 1.15 / opacity 0.35` e assenta no CSS normal (420 ms, 70 ms entre chips, teto
   560 ms).
3. **Gasto legível sem a animação.** Antes, o chip usado só trocava a sépia pela tinta e ficava *mais* forte que o livre.
   Agora o usado tem borda tracejada (na cor do texto) e tom claro da sépia (`--sepia-claro`, #765a3d sobre #eee2c6,
   contraste AA); o livre segue sólido. A palavra "· usada" continua.
4. **Onde mora.** O teto da primeira tela (240 KB gzip) tinha **30 B** de folga na base. Um keyframe CSS mais o diff no
   `app.js` somavam +421 B e estouravam o teto. A lógica foi para o `static/animar.js` (`rpgAnimar.gasto`), que baixa quando a missão
   abre, no molde do `vez` da Onda 4: Anime.js, toque pula (`encerrarTodas` no pointerdown), movimento reduzido
   (`quieto`), rede de segurança. O `app.js` ganha uma linha em `desenharCombate`, antes do retorno sem inimigos (o
   retrato anda também fora da luta, e o primeiro golpe de uma luta carimba). Peso final: +12 B (sobram 18 B).
   Sem o `animar.js` (carga falhou, ainda baixando), nada se move e o chip mostra o estado do servidor.
5. **Pins.** `animar.js?v=4`, `app.js?v=129`, `gravura.css?v=127` (as 5 páginas que o carregam). A main já usa `app.js?v=128` e `gravura.css?v=126` de outros PRs: no rebase, subir para o maior número da main mais um.
6. **Achado da prova no app real, 1: o ajudante chega depois do primeiro desenho.** A missão abre e desenha o bloco
   antes do `animar.js` terminar de baixar; sem lembrança, o primeiro ataque depois de abrir a missão não carimbava (só
   do segundo em diante). Correção: o `app.js` chama `gasto` **antes** de `combate.replaceChildren()`, e, sem lembrança,
   valem os chips ainda à vista (livre/usada, sem rodada). Limite que fica: numa missão retomada com a Ação já usada
   na última rodada, o primeiro ataque depois de abrir não carimba (usada → usada sem rodada não dá para afirmar); do
   segundo em diante, sim. Guardar a rodada no DOM custaria bytes que a primeira tela não tem.
7. **Achado da prova no app real, 2: cada resposta desenha o bloco duas vezes** (~300 ms entre o rascunho e o final). O
   segundo desenho trocava os chips e o carimbo morria no meio. Correção no molde do `descobrir` do mapa: um relógio
   por carimbo, e o redesenho com o mesmo retrato continua o carimbo nos chips novos de onde estava
   (`linhaDoTempo` adiantada). Toque ou fim encerram de vez, e o redesenho seguinte não recomeça.

## Rebase sobre o #614 verde (`e40b75d4`, 27/12)

- **Rebase limpo**, sem conflito: `git rebase --onto e40b75d4 a8bc6b75`. O #614 tirou o balão das caixinhas e o
  `.hud-alvo > .dano-flutuante` da primeira tela (`hud-missao.css?v=4`).
- **Peso: a branch sozinha passava, mas o merge com a main estourava.** Medido com `_primeira_tela(Versoes(STATIC,
  minificar=True))`. Na branch sozinha, 245.605 B (155 B de folga). No merge com a main `b1a51055`, que é o que o CI
  vai medir quando o PR for retargetado, deu **245.770 B, 10 B acima do teto** (245.760). Os conflitos dos pins foram
  resolvidos como no rebase real: `app.js?v=129` e `gravura.css?v=127` do 271, o resto da main. O #614 com a main
  fica em 245.752 B (8 B de folga), e o 271 somava +18 B (+17 no `app.js`, +1 no `gravura.css`).
- **Correção na causa, no molde do #614:** a regra do chip gasto
  (`#jogo .turno-recursos .turno-recurso[data-usada="true"]`, tracejado e sépia clara) saiu do `gravura.css` e foi para
  o `hud-missao.css`. Ela pode morar lá porque o chip só existe no combate da missão e esse CSS baixa com a saga
  (`abrirSaga` → `carregarHudMissao`), antes do primeiro gasto. O pin do `hud-missao.css` subiu de 4 para 5. O teste do
  271 lê a regra no arquivo novo e trava que ela não volte ao `gravura.css`. A animação, o teto e os outros testes
  ficaram como estavam.
- **Resultado:** merge com a main em **245.756 B (4 B de folga)**; branch sozinha em 245.593 B (167 B). Quem mexer na
  primeira tela depois disto vai precisar mover peso também.
- **Limite novo, aceito:** numa missão retomada com a Ação já usada, durante os milissegundos entre abrir e o
  `hud-missao.css` chegar, o chip mostra "Ação · usada" sólido em vez de tracejado. A palavra continua certa.
- **Prova: o detector tinha um furo de amostragem.** Na primeira rodada sobre o head rebaseado, o 412×892 falhou em
  "ataque seguido de ataque" e "toque pula". Nas rodadas seguintes, as falhas mudavam de régua. Instrumentado, o
  observador mostrou que o carimbo **acontecia** (34, 30 ou 4 quadros com `scale`). Ele rodava inteiro (~420 ms)
  enquanto a prova clicava em "Lançar", que segura até 1 s sem consultar a tela. O produto estava certo; o furo era da
  prova. A v2 (`provas-cartao271.mjs`; a v1 ficou em `provas-cartao271-v1-amostragem.mjs`) faz duas coisas: (a) o
  carimbo conta pelo registro do observador, não por uma consulta instantânea; (b) o "toque pula" dispara o
  `pointerdown` dentro da página, no quadro seguinte ao primeiro do carimbo. A v2 também exige que o chip estivesse com
  `scale` no instante do toque, e checa uma coisa nova: o redesenho seguinte não recomeça o carimbo (0 quadros com
  escala depois do toque).

## Achado para a mesa (não corrigido aqui): em 360×640 o carimbo acontece fora de vista

Medido no app real (quadros do carimbo com o chip dentro da janela **e** do recorte da `.coluna-log`): 412×892 24 de
24, 1366×768 22 de 22, **360×640 4 de 34**. No celular baixo os chips moram no topo da coluna que rola (layout do
#614). Quando a narração nova chega, a coluna rola até ela e os chips saem de vista no meio do carimbo. O estado gasto
continua certo, e quem rola para cima lê "Ação · usada" tracejado. Para o carimbo ser visto no 360, os chips
precisariam ficar fora da coluna que rola (por exemplo, na faixa fixa do HUD, ao lado da rodada). Isso é decisão de desenho e
mexe nos arquivos do #614, então fica como sugestão de cartão novo, sem entrar neste PR.

## Checkpoint

- [x] Worktree `rpg-271-chips` a partir de `a8bc6b75`; documento da fase; branch publicada; op na fila.
- [x] Testes de guarda vermelhos na base: `tests/test_cartao271_chips_gasto.py` (motor, estado, peso) e
  `tests/js/cartao271-chips-gasto.test.mjs` (diff, carimbo, toque, movimento reduzido).
- [x] Motor: `rodadaDoTurno` em `turno.zerar`.
- [x] Cliente: `rpgAnimar.gasto` (animar.js), chamada em `desenharCombate`, CSS do estado gasto, pins.
- [x] Gates: vizinhança do combate (92 arquivos, 1147 passed, 44 skipped, fora do tmpfs), suíte JS 485/485, `ruff
  check` limpo, `scripts/catraca.py` rc=0 (sem `--gravar`), 43 testes focados com `test_peso_do_front.py` 4/4 (primeira
  tela 245.744 B, teto 245.760).
- [x] Provas nas 3 réguas no app real (servidor falso, porta 8876, banco próprio): `provas-cartao271/` na pasta da
  orquestração, `provas-cartao271.mjs` com **TUDO OK**. Antes (os três livres), durante (o carimbo), depois (como o jogador vê e com
  os chips à vista), ataque seguido de ataque carimba de novo, toque pula, só transform/opacity, movimento reduzido
  com 0 quadros. Para a prova, o Boneco da Prova da Guilda ganha 30 PV, ataque que não acerta e o contador de
  rodadas da prova volta para trás (no jogo ele trava em 3 rodadas e o teste precisa de 4).
- [x] Item no mapa do que falta; corpo do PR em `pr-cartao271-chips-gasto-corpo.md` (pasta da orquestração); op
  `push-pr-cartao271-chips-gasto` na `fila-publicacao.json` (PR em draft, base `caju/combate-alvo-unico`). Não mergeado
  pela sessão: o merge é do vigia, com CI 16/16 no head relido.
- [x] Rebase sobre o #614 verde `e40b75d4` (27/12, Sasa): peso medido também no merge com a main (estourava por 10 B)
  e corrigido na causa (regra do chip gasto → `hud-missao.css?v=5`; merge com a main em 245.756 B). Gates no head
  novo: testes focados (271, peso, combate alvo único, HUD) 20/20 no merge com a main; vizinhança do combate 112
  passed; JS 485/485; `ruff check` limpo; `scripts/catraca.py` rc=0 (sem `--gravar`); trava anti-IA (stylelint
  16.26.1 + Vale 3.9.5) sem piora contra `e40b75d4`; tudo com TMPDIR fora do tmpfs. Provas v2 nas 3 réguas, 3
  rodadas seguidas com **TUDO OK** (`provas-cartao271/head-final-r{1,2,3}/`), incluindo movimento reduzido com 0
  quadros e o toque no meio do carimbo.
- [x] Push SSH (`--force-with-lease` contra `2d0d4118`; o código fecha em `bb27c3d3`) e op
  `push-pr-cartao271-chips-gasto` atualizada na fila com o head novo. Não mergeado: o merge é do vigia, depois do #614.
- [x] Rebase sobre a main `d8d150bd` (27/12, Conta 3): o #614 entrou na main por squash (`6d825263`), então só os 7
  commits do 271 foram reaplicados (`git rebase --onto ssh/main e40b75d4`). Conflitos só de pins de cache (html e
  `app.js`): valeu o pin da main e, no fim, os arquivos que esta frente muda sobem acima da main — `app.js?v=130`,
  `gravura.css?v=127` (5 html), `hud-missao.css?v=6` (a main já estava em v=5 pelo #648), `animar.js?v=4`. Os pins
  exatos de `tests/test_hud_layout_erick.py` (#648) acompanham (`hud-missao.css?v=6`, `app.js?v=130`). Gates:
  `ruff check` limpo; `scripts/catraca.py` rc=0 (sem `--gravar`); 13 arquivos focados + vizinhança (271, peso, HUD,
  combate, mesa) 124 passed; JS 514/514; primeira tela 240.084 B (main 240.093 B, teto 245.760 B); TMPDIR fora do tmpfs.
