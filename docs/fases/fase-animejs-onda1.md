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

_(preenchidas ao longo da fase)_

## Tensões registradas

_(preenchidas ao longo da fase)_

## Checkpoint

- [x] Documento da fase (este arquivo).
- [x] Ajudante: `contar` e `sequencia` no `static/animar.js`, com teste (commit `b4d69dac`).
- [x] Recompensas: estado final de uma vez, cascata das linhas e contagem pelo ajudante (commit `3a589aa8`).
- [x] Subida de nível: a cerimônia em sequência (mesmo commit `3a589aa8`, a função `cerimonia` do `recompensa.js`;
  o `transform-origin` da barra no `hud-missao.css`). A entrada CSS antiga (`rec-entra`) saiu (commit `ffcdff3b`).
- [x] Testes novos: `tests/js/recompensa-animacao.test.mjs` (9) e 2 novos em `tests/js/animar.test.mjs` (commit `2eaff199`).
- [ ] Gates:
  - [x] `node --test tests/js/animar.test.mjs tests/js/recompensa-animacao.test.mjs`: **19/19**.
  - [x] pytest núcleo (`test_peso_do_front`, `test_animar_vendor`, `test_paleta_fixa`, `test_fase2_frente_c`,
    `test_xp_teto_recompensa`): **19 passed**.
  - [ ] pytest da vizinhança (117 arquivos que citam `app.js`, `recompensa`, `hud-missao`, `animar`, `vendor`, `ux.css`,
    `index.html`): rodando.
  - [x] ruff: nenhum `.py` tocado nesta fase.
  - [ ] `python scripts/catraca.py`: rodando.
  - [x] stylelint 16.26.1 + `trava_padrao.py --base f1ddb228`: `recompensa.css` 0 → 0, `hud-missao.css` 26 → 26;
    "Nenhum arquivo mudado piorou".
  - [x] Peso da primeira tela: **244.871 → 244.885 B** (239,13 → 239,15 KB gzip, +14 B, as 4 linhas do `app.js`; teto 240).
    Sob demanda: `recompensa.js` 1.784 → 2.285 B, `animar.js` 1.091 → 1.399 B, `recompensa.css` 984 → 809 B,
    `hud-missao.css` 3.087 → 3.101 B (gzip).
- [ ] Prova do movimento nas 3 telas + movimento reduzido (`animejs-onda1-provas/`).
- [ ] Prints A/B do estado final (base `f1ddb228` × ramo).
- [ ] Relatório (`animejs-onda1-resultado.md`).
