# Fase — Anime.js, Onda 1: recompensas da missão e subida de nível

Ordem do Erick (25/12 18:41): a frente de animação é a prioridade de todas as cadeiras; a Onda 1 é a primeira a codar.
Branch `caju/animejs-onda1-recompensas`, empilhada sobre `caju/animejs-pr1` (head `f1ddb228`). A mesa publica (sem push,
PR nem merge daqui).

Documentos que mandam: `brief-animejs-onda1-sessao.md`, `plano-animacao.md` (as 7 leis), `padrao-anti-ia.md` e a fase do
PR 1 (`docs/fases/fase-animejs-pr1.md`). O ajudante `window.rpgAnimar` (`static/animar.js`) é a única porta de animação.

## Escopo (só estes dois momentos)

1. **Recompensas itemizadas** (`#fim-recompensa`, `static/recompensa.js`): as linhas do que o jogador ganhou (XP, Runas,
   Diamantes, cada item) entram em cascata curta, com a disciplina da cascata de Aventuras (45 ms entre linhas, teto de
   600 ms). Os números contam até o valor que o servidor mandou em `world.recompensa`.
2. **Subida de nível** (o cartão `.rec-nivel` do mesmo painel): uma coreografia só, em sequência: (a) o selo "Nível N!"
   aparece; (b) a barra de XP do HUD da missão enche até o ponto final do servidor; (c) as linhas do que o nível destravou
   (lista do servidor, `nivel.destravou`) acendem uma a uma.

Fora: rolagem em tela cheia (Onda 2), narração (Onda 3), mapa, árvore, mesa viva, o selo de nível no meio da missão
(`rpgCelebrar`, toast CSS: fica como está, é MICRO no plano) e a correção do A1 (cartão 164, outra frente).

## Decisões de desenho

- **Estado primeiro.** `revelar()` pinta o painel inteiro de uma vez, já no estado final (números finais, todos os itens, o
  cartão do nível, o eco e o convite com o botão). Hoje cada item espera 450 ms e o botão do convite só nasce no fim; isso
  sai. A animação vem por cima, e o toque, a rede de segurança ou o fim dela devolvem o mesmo estado final.
- **Contagem = troca de texto.** O texto final do servidor é escrito primeiro; a contagem (ajudante novo
  `rpgAnimar.contar`) só reescreve o texto do início ao fim e termina sempre escrevendo o valor final. Os dois extremos vêm
  do servidor (o "+N" parte de 0, nada ganho ainda, e para no `ganho` que o servidor mandou). O "saldo N" das Runas não
  conta: o valor de antes dele exigiria conta na tela (saldo − ganho).
- **Nunca reencenar uma correção (lição do A1).** Se `world.recompensa` mudar depois da primeira pintura (o painel se
  redesenha), o redesenho vem no estado final, sem animação: a animação roda só na primeira revelação de cada missão, e
  qualquer animação em curso é encerrada antes de repintar.
- **Cerimônia = uma linha do tempo** (`rpgAnimar.sequencia`, ajudante novo sobre `createTimeline`), um item só na lista de
  animações em curso: o toque, a aba em segundo plano ou a rede de segurança levam tudo ao fim de uma vez.
- **Barra de XP com `scaleX`** (nunca `width`): a largura da barra é a do servidor e não muda; a escala parte de
  `xp.antes / xp.total` (os dois do servidor) e volta a 1. Sem HUD à vista, o passo (b) não existe e a sequência segue.
- **Carga:** a mesma do PR 1, sob demanda. A tela da missão pede o ajudante (`prepararAnimacao`) ao abrir o fim da missão,
  em paralelo com o `recompensa.js`; se o motor não chegou a tempo, o painel aparece no estado final, sem esperar.

## Divergências do plano (nomeadas)

1. **O painel deixa de revelar item a item.** Hoje cada item espera 450 ms, o nível mais 400 ms, e o eco e o botão do
   convite só nascem no fim (~3 s com 2 itens e nível). A Lei 1 (estado primeiro, nenhum controle esperando animação)
   manda o contrário: agora tudo nasce de uma vez e a cascata de 600 ms vem por cima. O efeito "um a um" fica, mais curto.
2. **A mola dos itens épicos ou maiores saiu.** O CSS dava aos itens épico, lendário e mítico uma entrada mais longa, com
   mola (F4e: mola só na cerimônia). Com um caminho só de animação, todas as linhas ganhas entram na mesma cascata; a mola
   (`outBack`) ficou só na cerimônia do nível, que é a cerimônia. O destaque por raridade (borda, cor) não mudou.
3. **Os tons não seguem mais cada item.** Antes, um tom por item, espaçados pelos 450 ms. Agora um tom para os itens ("raro"
   se houver épico ou maior, senão "recompensa") e o tom de nível 400 ms depois, sem segurar nada da tela.
4. **Contagem do "+N" e não do saldo.** O brief fala em saldos de Runas e XP contando do valor anterior ao final. O painel
   mostra o ganho ("+70") e o saldo das Runas como texto ("saldo 130"); o servidor manda o ganho e o saldo, não o saldo de
   antes das Runas. Conta o "+N" de 0 (nada ganho) ao ganho do servidor; o saldo fica parado no valor final, porque o
   valor de antes dele seria conta feita na tela (saldo − ganho).
5. **Selo = o cartão "Nível N!" inteiro.** O título é um `<strong>` inline, que não aceita transform; animar só ele exigiria
   mudar o `display` (e o layout do estado final). O cartão inteiro (bloco) faz o selo, sem elemento novo.
6. **Barra de XP = a do HUD da missão.** O painel não tem barra própria; a única barra de XP da tela é a do HUD no topo.
   Ela enche por `scaleX` (nunca `width`) e só se o HUD estiver à vista; nenhum elemento novo.
7. **Ponto de técnica = as linhas do que o nível destravou.** Não há ponto de técnica desenhado como elemento próprio; o
   servidor manda a lista `nivel.destravou` (Vida, PE, círculo de técnicas, atributo, rito). Cada linha acende, e só elas.
8. **Fora: o selo de nível no meio da missão** (`rpgRecompensa.nivel` → `rpgCelebrar`). É o toast CSS do plano (MICRO); a
   cerimônia da Onda 1 vive no painel do fim, onde estão o selo, a barra e o que destravou.

## Tensões registradas

- **A1 (cartão 164): a causa não está no painel.** O painel só lê `world.recompensa` (montado uma vez por
  `app/recompensa.py::montar`). Não procurei a origem dos valores errados da primeira pintura (outra frente). O que esta
  fase garante: o último texto é sempre o do servidor, e um segundo `world.recompensa` na mesma missão (o painel se
  redesenha quando a chave muda) aparece pronto, sem contar de novo — a animação não reencena a correção. Um indício para a
  frente do A1: `atualizarFimMissao` tira do texto do fim as linhas `ganhosDaConclusao` cobertas pelo painel e o painel só
  nasce quando o `recompensa.js` chega; se a primeira pintura vier com um `world` intermediário, o painel desenha o que veio.
- **Primeiro quadro sem o CSS do painel (já existe na base).** O `recompensa.css` é pedido pelo `revelar()` na hora; no
  screencast, o primeiro quadro mostra o título "Recompensas" ainda sem o estilo. Não muda nesta fase.
- **Aparelho afogado.** Com a máquina carregada (load 26–40), a revelação disputou quadro com o redesenho da missão; o motor
  do Anime.js começa a contar o tempo no primeiro quadro que consegue, então a animação ainda aparece inteira depois do
  engasgo. O teste no celular de verdade continua sendo da Sasa.
- **A cerimônia pode rodar por baixo do momento do dado de vida.** Se o nível novo deixar PV por rolar, o diálogo de
  `vida-nivel.js` abre por cima do fim da missão; a cerimônia roda atrás e termina sozinha (rede de segurança), sem mudar o
  estado final.
- **Recarregar uma missão concluída anima de novo** (como hoje, que conta de novo a cada abertura) se o motor já estiver
  baixado; vindo direto da recarga, o motor quase nunca chega antes e o painel abre pronto.

## Item 2b — Vitória na ranqueada (emenda do Erick, 25/12 18:48)

Segundo bloco da onda, na mesma branch, commits próprios depois do fecho dos itens 1–2. A tela é a que o jogo já mostra
depois de uma partida ranqueada: o cartão do pós-partida (`static/pos-partida.js` + `pos-partida.css`, dados de
`/api/rankings/pos-partida`: `antes` e `depois` com liga, nome da posição e Fragmentos, `fragmentos` = o delta,
`subiu`/`caiu`).

### Decisões de desenho (2b)

- **Estado primeiro, também aqui.** Hoje o cartão nasce com a frase do Fragmento escondida (350 ms), o selo e os extras
  escondidos até o fim da animação, e na troca de divisão desenha o **antes** (emblema, nome, barra) e só troca pelo
  depois ~1,3 s depois, por `setTimeout`. Agora o cartão nasce inteiro no estado do servidor (`depois`): emblema, nome
  da posição, barra, frase, selo e extras de uma vez. A animação vem por cima e nada espera por ela.
- **Um caminho só:** a sequência de `setTimeout` + classes CSS (`pp-entra`, `pp-pip-acende`, `pp-pip-racha`,
  `pp-subindo`/`pp-subiu`, `pp-caindo`/`pp-caiu`, `pp-lenda-sobe`/`-cai`, a entrada do selo) sai; a vitória anima pelo
  ajudante (`rpgAnimar.contar` e `rpgAnimar.sequencia`), sem segundo caminho. Fica só a entrada do diálogo
  (`pp-abre`, 260 ms, MICRO de folha).
- **Vitória sem troca de divisão:** uma linha do tempo: a frase "+1 Fragmento" sobe até o lugar; a posição sobe na
  escada: o segmento novo da barra acende (opacidade e escala, sem `filter`) e o contador da barra ("1/3", ou o número
  das Lendas Vivas) conta de `antes.fragmentos` até `depois.fragmentos`, os dois do servidor.
- **Contagem, a lei:** só conta o saldo quando os extremos fecham com o servidor (mesma divisão e
  `depois − antes = fragmentos`). Senão (troca de divisão, ou partida antiga sem o `antes` gravado, que o servidor
  devolve com 0), o saldo fica parado no final e conta o "+N" da frase de 0 até o delta do servidor (precedente da
  divergência 4).
- **Promoção de divisão ou de liga = a posição nova subindo + a cerimônia completa do item 2**, numa sequência só:
  a frase e a linha da posição nova (emblema e nome) sobem até o lugar juntas, já legíveis (a opacidade parte de 0,35:
  nada some para depois aparecer); então (a) o selo "Subiu para …!" / "Nova liga: …!" aparece (a mola `outBack` fica
  aqui, na cerimônia); (b) a barra de Fragmentos da divisão nova se abre por `scaleX` (de 0,2, sem sumir); (c) os
  segmentos da barra nova acendem um a um. (Na primeira versão a posição e a barra partiam de opacidade 0 / `scaleX` 0
  e ficavam invisíveis ~0,9 s na espera da linha do tempo; a prova por quadro pegou, e a correção é o commit
  `1fb961cb`.)
- **Derrota, abandono, decaimento: estado final seco.** Nenhuma animação (nem a racha, nem a queda de antes): o cartão
  nasce pronto e para.
- **Carga:** o pós-partida já é sob demanda. O ajudante é pedido pela mesma função do `app.js`
  (`window.rpgPrepararAnimacao`): pelo duelo ranqueado em andamento (`duelo-tela.js`), pelo `rankings-entrada.js` junto do
  `import` do pós-partida, e pelo próprio cartão ao abrir. Ninguém espera por ele: chegou tarde, o cartão fica parado no
  estado final. Com movimento reduzido, o Anime.js nem baixa (`rpgAnimar.preparar`).

### Divergências do item 2b (nomeadas)

9. **"Painel de posições" = a escada do cartão, não uma tabela.** O cartão do pós-partida não tem lista de jogadores, e
   o servidor não manda posição na tabela de antes/depois da partida (só a variação do dia, contra a foto de ontem).
   O plano ainda diz "Rankings: tabela não se move". A posição que o cartão mostra é a da escada da liga (nome da
   posição + barra de Fragmentos), e é ela que sobe: o segmento novo acende e conta; na promoção, a linha da posição
   nova sobe até o lugar. Nenhum elemento novo.
10. **O teste "subiu de divisão: mostra o antes e troca na animação" muda de sentido.** Ele fixava o desenho antigo
    (antes primeiro, troca no fim), que a emenda do Erick proíbe ("a posição final é a do servidor desde a primeira
    pintura"). Passa a exigir o `depois` desde o início; os outros dois casos do mesmo arquivo ficam.
11. **Derrota perde a racha e a queda animadas.** A emenda pede derrota/empate sem animação e estado final seco; a racha
    do segmento e a queda de divisão também seguravam o estado (frase escondida, posição velha na tela).
12. **O brilho (`filter: brightness`) do segmento e do emblema sai.** Lei 2: só transform/opacity.
13. **A posição sobe antes do selo.** A emenda lista a posição subindo e, na promoção, a cerimônia selo → barra →
    ponto. As duas convivem: a posição nova sobe primeiro (é a informação; fica legível do primeiro quadro), e a
    cerimônia segue na ordem do item 2 logo depois.
14. **Um arquivo fora da tela do pós-partida: `duelo-tela.js`** (uma linha). Na prova em 1366 o primeiro cartão nasceu
    parado porque o motor chegava depois dele; o duelo ranqueado agora pede o ajudante durante a partida (sob demanda,
    uma vez). Versões em cadeia: `duelo-tela.js` v7, `duelos.js` v38.

## Checkpoint

- [x] Documento da fase (este arquivo).
- [x] Ajudante: `contar` e `sequencia` no `static/animar.js`, com teste (commit `b4d69dac`).
- [x] Recompensas: estado final de uma vez, cascata das linhas e contagem pelo ajudante (commit `3a589aa8`).
- [x] Subida de nível: a cerimônia em sequência (mesmo commit `3a589aa8`, a função `cerimonia` do `recompensa.js`;
  o `transform-origin` da barra no `hud-missao.css`). A entrada CSS antiga (`rec-entra`) saiu (commit `ffcdff3b`).
- [x] Testes novos: `tests/js/recompensa-animacao.test.mjs` (9) e 2 novos em `tests/js/animar.test.mjs` (commit `2eaff199`).
- [x] Gates:
  - [x] `node --test tests/js/animar.test.mjs tests/js/recompensa-animacao.test.mjs`: **19/19**.
  - [x] pytest núcleo (`test_peso_do_front`, `test_animar_vendor`, `test_paleta_fixa`, `test_fase2_frente_c`,
    `test_xp_teto_recompensa`): **19 passed**.
  - [x] pytest da vizinhança (117 arquivos que citam `app.js`, `recompensa`, `hud-missao`, `animar`, `vendor`, `ux.css`,
    `index.html`): **1315 passed, 3 skipped**, 0 falha (32 min com `-n 4`).
  - [x] ruff: nenhum `.py` tocado nesta fase.
  - [x] `python scripts/catraca.py`: exit 0 (complexidade 54 acima de 12, mypy no motor 0: os tetos da base, sem piora).
  - [x] stylelint 16.26.1 + `trava_padrao.py --base f1ddb228`: `recompensa.css` 0 → 0, `hud-missao.css` 26 → 26;
    "Nenhum arquivo mudado piorou".
  - [x] Peso da primeira tela: **244.871 → 244.885 B** (239,13 → 239,15 KB gzip, +14 B, as 4 linhas do `app.js`; teto 240).
    Sob demanda: `recompensa.js` 1.784 → 2.285 B, `animar.js` 1.091 → 1.399 B, `recompensa.css` 984 → 809 B,
    `hud-missao.css` 3.087 → 3.101 B (gzip).
- [x] Prova do movimento nas 3 telas + movimento reduzido (`animejs-onda1-provas/movimento/`, roteiro
  `provas-onda1.mjs`, logs `prova-final-*.log`): **TUDO OK nas 3 telas** — a contagem anima e nunca passa do valor do
  servidor, as linhas entram em cascata, a barra do HUD enche por `scaleX` (largura parada), os pontos acendem, a
  cerimônia segue selo → barra → pontos em todos os quadros, "Voltar à cidade" visível em todos os quadros, o toque no
  meio leva tudo ao fim na hora, movimento reduzido no fim já no primeiro quadro sem baixar o Anime.js, e com o Anime.js
  barrado o painel aparece pronto. Prints A–F por tela.
- [x] Prints A/B do estado final (base `f1ddb228` na porta 8782 × ramo na 8781, servidor falso, banco próprio por lado,
  mesma semente, uma tela por processo; `animejs-onda1-provas/ab/`, lado a lado em `ab/diff/`). Diferença: **1,94 % /
  1,12 % / 1,52 %** dos pixels (360 / 412 / 1366), só dentro dos cartões dos itens: o mesmo texto, com antisserrilhado
  diferente. Causa medida: na base, a entrada CSS `rec-entra` termina deixando `transform: matrix(1, 0, 0, 1, 0, 0)` nos
  `.rec-item` (camada própria → texto em tons de cinza); no ramo eles terminam em `transform: none`. Valores, ordem,
  cartão do nível, eco, botão e layout idênticos. Nota de receita: no celular o print do elemento `#fim-missao` falha
  por "não estável" nos dois lados; ali o print é da tela com o fim da missão no topo (igual na base e no ramo). A
  corrida anterior do A/B não tinha chegado a rodar (variável `BASE` partida pelo laço do shell).
- [x] **Achado no fecho (causa nova, provada): as versões `?v=` não tinham subido.** `app/factory.py`
  (`CacheDosEstaticos`) serve todo `/static/...?v=N` com `max-age=31536000, immutable` ("a versão sobe a cada
  mudança"). Os commits da Onda 1 mudaram `animar.js`, `recompensa.js`, `recompensa.css` e `hud-missao.css` sem subir a
  versão: quem tivesse o `animar.js?v=1` do PR 1 em cache receberia o `recompensa.js` novo chamando
  `rpgAnimar.contar`, que não existe na cópia velha (TypeError no meio do `revelar`, painel pela metade). Subiram:
  `animar.js` v1 → v2, `recompensa.js` v4 → v5, `recompensa.css` v4 → v5, `hud-missao.css` v2 → v3. Os dois testes que
  fixam a URL do `recompensa.js` (`test_fase2_frente_c`, `test_xp_teto_recompensa`) acompanham a versão, como no #455.
  Testes: os 4 do núcleo **17 passed**; node **19/19**.
- [x] Item 2b, vitória na ranqueada (seção "Item 2b" acima):
  - [x] Desenho e divergências 9–12 (commit `a18bd1c4`).
  - [x] Código: `pos-partida.js` (`desenhar`, `animarVitoria`, `contagem`), `pos-partida.css` (só a entrada do
    diálogo), `window.rpgPrepararAnimacao` no `app.js`; versões `pos-partida.js` v7, `pos-partida.css` v5,
    `rankings-entrada.js` v12 (commit `7a764304`).
  - [x] Testes: `tests/js/pos-partida-animacao.test.mjs` (10) e `pos-partida-barra.test.mjs` com 2 dos 3 casos no
    sentido novo (divergências 10 e 11) (commit `45a7c778`). `node --test tests/js/*.test.mjs`: **389/389**. pytest
    da liga e vizinhos (`test_fase1d_rank_liga`, `test_liga_duelo`, `test_raio_unico`, `test_peso_do_front`,
    `test_animar_vendor`, `test_paleta_fixa`): **24 passed**.
  - [x] stylelint 16 + `trava_padrao.py --base f1ddb228`: `pos-partida.css` 2 → 2, `recompensa.css` 0 → 0,
    `hud-missao.css` 26 → 26; "Nenhum arquivo mudado piorou". `python scripts/catraca.py`: exit 0 (54 acima de 12,
    mypy no motor 0: os tetos da base). ruff: nenhum `.py` tocado na onda.
  - [x] Peso da primeira tela: **244.871 → 244.897 B** (239,13 → 239,16 KB gzip, +26 B: as versões `?v=` e a linha
    do `rpgPrepararAnimacao`; teto 240). Sob demanda: `pos-partida.js` 3.241 → 3.711 B, `pos-partida.css`
    1.666 → 1.348 B (gzip).
  - [x] Correção pela prova: posição e barra legíveis o tempo todo na promoção (commit `1fb961cb`); motor pedido mais
    cedo (commit `50878cfe`). node **389/389** depois das duas.
  - [x] Prova do movimento da ranqueada nas 3 telas (`animejs-onda1-provas/movimento-ranqueada/`, roteiro
    `provas-ranqueada.mjs`, servidor falso na porta 8783 com banco próprio e `RPG_LIGA_INICIO=2026-12-01`; as partidas
    são duelos ranqueados de verdade pela API, jogados com a página já aberta): **28/28 OK por tela, TUDO OK nas 3**.
    Vitória: o contador vai de 0/2 a 1/2 (antes e depois do servidor) e nunca passa, o segmento novo acende, a frase
    sobe legível, sem selo; promoção: posição nova (Recruta da Guilda II, 0/2) e selo do servidor desde o primeiro
    quadro, selo, posição subindo, barra abrindo e segmentos acendendo com quadros em movimento, em sequência em todos
    os quadros, posição/emblema/frase/barra legíveis em todos os quadros; botão visível em todos os quadros; derrota
    seca em todos os quadros; toque no meio da cerimônia = estado final na hora; movimento reduzido = estado final no
    primeiro quadro, sem baixar o Anime.js; Anime.js barrado = estado final. Prints A–J por tela e quadros do
    screencast (`*-vitoria-quadros/`, `*-promocao-quadros/`).
  - [x] Vizinhança depois da última mudança de código: pytest de 114 arquivos que citam `duelo-tela`, `duelos.js`,
    `rankings-entrada`, `pos-partida`, `index.html` ou `app.js`: **1320 passed, 3 skipped**, 0 falha (15 min, `-n 4`).
    Checador da casa `scripts/ux/checar-pos-partida.mjs` (360/412/1280, claro e escuro): **36/36 OK**. Peso final da
    primeira tela: **244.914 B = 239,17 KB gzip** (base 244.871; +43 B).
- [x] Item 2b fechado.
- [x] Relatório (`~/workspace/orquestracao-claude/animejs-onda1-resultado.md`), com a quebra em dois blocos: itens 1–2
  até `565957cf`, item 2b de `a18bd1c4` em diante, na mesma branch empilhada.
