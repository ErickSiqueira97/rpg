# Fase: cartão 319, Diário-livro

Branch: `caju/cartao319-diario-livro` (a partir da main `a968dd19`). PR: aberto pela mesa.

## O desenho (aprovado pelo Erick, 31/12 18:42)

- O Diário é um caderno que **abre** na aba Diário, com as **folhas visíveis**.
- Escrita de **manuscrito** no tema do jogo (crônica manuscrita, não sketchbook).
- As **primeiras páginas** são a biografia escrita na criação do personagem.
- O Diário é o guardião da memória do jogo: **todas as decisões**, boas e ruins, ficam escritas nele.
- As pistas moram no Diário, numa folha própria.

## Onde (um componente, dois modos)

A aba Diário só existe na tela da missão. O componente é um só, `static/missao-tela.js`: `modeloDaMissao` (o que
a folha diz) + `desenharTelaMissao` (a marcação), usado pelo solo (`static/app.js`) e pela mesa (`static/grupo.js`).
O servidor manda os dados, a tela só compõe.

## Plano

- [x] **Servidor, biografia:** `app/biografia.py::paginas(character)` escreve a biografia a partir do que a criação
      gravou (nome, raça, classe, origem, arquétipo e o conceito do jogador, se houver), sem IA e sem inventar. Um
      mecanismo, dois chamadores: o mundo do solo (`app/narrator.py`, junto do `diarioGuilda`) e o `meuMundo` de cada
      herói na mesa (`app/grupo_mesa.py::_meu_mundo`, com a ficha de quem olha).
- [x] **Modelo:** `diarioDaMissao` abre com a seção `biografia` ("Quem sou") e ganha `decisoes` ("Decisões"): toda
      entrada de `escolhasFeitas` (a consequente, o atalho com custo, a saída padrão e o voto da mesa), na ordem em
      que aconteceram. Pistas seguem na folha delas.
- [x] **Marcação:** a aba Diário vira `.diario-livro`; cada seção é uma `section.diario-pagina` (título + texto).
- [ ] **Forma:** páginas em papel (tokens da paleta), folhas visíveis na borda da página (a página é o elemento
      folha: nada de caixa dentro de caixa, Regra 10), letra IM Fell English (já vendorizada em `static/fontes/`,
      sem peso novo na primeira tela), abertura curta ao abrir a aba (desligada com `prefers-reduced-motion`).
      Celular: uma página por vez, em coluna. Computador: a mesma coluna do painel.
- [ ] **Testes:** pytest da biografia (solo e mesa pelo mesmo mecanismo); `node --test` do modelo (biografia primeiro,
      decisões boas e ruins, pistas na folha delas) e da marcação (páginas, sem borda aninhada).
- [ ] **Medição** em 360×640, 412×892 e 1366×768 (Chromium, servidor local).
- [ ] Gates: ruff, catraca, `node --test`, pytest da vizinhança. Mapa do que falta.

## Checkpoint

- Servidor (biografia + decisões da mesa no formato do Diário da Guilda), modelo e marcação prontos e testados
  (`tests/test_cartao319_diario_livro.py`, `tests/js/missao-tela.test.mjs`). Próximo passo: a forma (CSS do caderno)
  e a medição nas três telas.
- Decisão: a página "Decisões" lê `diarioGuilda` (tipo `decisao`) nos dois modos; no solo o bloco do Diário da Guilda
  (`app.js::desenharDiarioDaGuilda`) fica só com "Quem você conhece", para a decisão não aparecer duas vezes.
- Nota de merge: o 390 também mexe em `_meu_mundo` (linha depois de `no_mundo_do_heroi`); o 319 entra numa linha
  antes dela, e a busca da ficha fica num método próprio (`_biografia`). Merge conferido limpo.
