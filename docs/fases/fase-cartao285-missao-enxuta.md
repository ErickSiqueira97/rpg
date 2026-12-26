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
- [ ] Item 1: botão Mapa fora da faixa (index.html + listener do app.js).
- [ ] Item 2: faixa presa (ux.css) — celular, dentro e fora de combate.
- [ ] Item 4: menu ⋯ da missão solo sem a seção Aventura; Ficha na aba Missão; Ajuda atualizada.
- [ ] Testes focados (pytest + node) e checador `checar-hud-missao.mjs` atualizado com a decisão.
- [ ] `ruff check` + `python scripts/catraca.py`.
- [ ] Prova visual: 360×640, 412×892, 1366×768, dentro e fora de combate.
- [ ] Op push+pr registrada em `fila-publicacao.json`.
