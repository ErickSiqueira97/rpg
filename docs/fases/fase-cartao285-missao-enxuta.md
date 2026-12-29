# Cartão 285 — tela da missão enxuta (itens 1, 2 e 4)

Frente Sasa · branch `caju/285-missao-enxuta` · worktree `rpg-285-missao-enxuta` · base `origin/main` 50535759.

Decisões do Erick jogando (26/12). Meta: em luta, a narração ocupa ~50% da tela (hoje ~30%), para a revelação do
texto funcionar como na mesa.

**Fora desta frente:** item 3 (botão grande do combate — cruza com o #614/212) e item 5 (quadradinho do Chamado do
Poço — forma ainda não decidida).

## Escopo

1. **Fora o botão "Mapa"** da faixa de ações da missão. O mapa continua dentro da aba Missão ("Ver em tela cheia").
2. **Faixa Missão · Mochila · Árvore · Diário FIXA**: no celular, presa logo abaixo do HUD de PV/XP enquanto a cena
   rola; com a vida do inimigo à vista, presa logo abaixo dela; sem inimigo, continua presa (não some).
3. **Menu ⋯ sem repetição**: saem Ficha, Mochila, Árvore de Habilidades, Diário e Histórico. Ficam Preferências,
   Voz, Sons, Ajuda, Voltar à Guilda e Abandonar missão.

## Diagnóstico (main 50535759, servidor falso, sonda própria)

- No celular a página não rola: quem rola é a `.coluna-log` (ux.css, "Reteste de 10/12 · 02"). O app leva a coluna
  até o fim a cada turno; em combate a narração tem mínimo de 45dvh, então a faixa sai da tela por cima
  (360×640 em combate: faixa em `top: -109px`). Fora de combate, em 360×640, ela fica no meio (y=246).
- A vida do inimigo (`#hud-contexto`) fica fora da coluna, logo abaixo do HUD: um `position: sticky; top: 0` na
  faixa, dentro da coluna que rola, a prende exatamente embaixo do que estiver acima (HUD ou vida do inimigo).
- Narração visível (fração da altura da tela) na main: 360×640 fora 18% / combate 45%*; 412×892 fora 39% /
  combate 45%*; 1366×768 fora 47% / combate 31%. (*a coluna está rolada até o fim; a faixa ficou fora da tela.)

## Divergências do plano (nomeadas também no PR)

- **Ficha e Histórico não viviam na faixa.** Para não sumirem da missão: a Ficha ganha um botão "Ficha do herói"
  na aba Missão (abre a mesma ficha); o Histórico ("Até aqui na missão") já é a "Linha do tempo" do Diário (mesmo
  resumo do servidor, sem repetir a narração) — sai do ⋯ sem perda.
- **Só a missão solo.** A mesa em grupo e o duelo usam outra faixa (`static/tela-jogo.js`) e o mesmo menu ⋯ com a
  seção "Mesa"; o cartão é da tela da missão, então a mesa e o duelo ficam como estão (menu da mesa intacto).

## Checkpoint

- [x] Worktree e branch a partir da main atual (50535759).
- [x] Diagnóstico medido nas 3 réguas (sonda fora do repo).
- [x] Este documento.
- [x] Item 1: botão Mapa fora da faixa (index.html + listener do app.js) — commit 173ae04e.
- [x] Item 2: faixa presa (ux.css) — celular, dentro e fora de combate — commit 173ae04e.
- [x] Item 4: menu ⋯ da missão solo sem a seção Aventura; Ficha na aba Missão; Ajuda atualizada — commit 7fa7e5c1.
- [x] Testes focados: `tests/test_cartao285_missao_enxuta.py` (7) + vizinhança (1144 passaram, 40 arquivos que tocam
  index.html/ux.css/HUD/faixa); `checar-hud-missao.mjs` atualizado com a decisão e com capturas da coluna rolada.
- [x] `ruff check` (limpo) + `python scripts/catraca.py` (passa; 2 itens melhoraram, catraca NÃO regravada nesta frente).
- [x] Prova visual (servidor falso na porta 8885, banco próprio): `checar-hud-missao.mjs` inteiro "Tudo certo" em
  360×640, 412×892, 768×1024, 1024×768 e 1366×768. Faixa presa com a coluna rolada até o fim: em combate, sob a vida
  do inimigo (360: y=153 sob 145; 412: y=161 sob 153; 768: y=133 sob 125); sem inimigo, sob o PV/XP (360: 64/56;
  412: 72/64; 768: 76/68). No desktop a faixa não existe (abas no painel lateral) e a Ficha abre pela aba Missão.
  Observação: no primeiro turno o cartão "Como jogar um turno" (já existente, z-index acima) cobre a faixa até o
  "Entendi" — de propósito (teste do item 2 garante a ordem).
- [x] Op push+pr registrada em `fila-publicacao.json` (`push-pr-cartao285-missao-enxuta`); corpo do PR em
  `~/workspace/orquestracao-claude/pr-cartao285-corpo.md`. O `gh` desta máquina está sem login: push e PR saem pelo vigia.

## Retomada

A VM reiniciou às 16:48 de 26/12 no meio da frente; o código dos três itens estava pronto e não commitado. A
retomada conferiu o diff, rodou testes, ruff, catraca e o checador, acrescentou as capturas da coluna rolada e
commitou em dois passos (itens 1+2, item 4). O cartão 285 não está em `docs/mapa-do-que-falta.md` (nada a marcar).
