# A história do herói em partes (item 19 do testador Samuel)

Branch `claude/friendly-mayer-tdfa4n`, base `main` `cfc57f9` (#449).

## Diagnóstico

- A história aparece num lugar só: a ficha (`#ficha-aventura`, seção "Origem e história"), a mesma na cidade, na
  missão e na mesa. O Diário mostra a missão (linha do tempo e pistas), não a história do herói: não mudou.
- Cada campo virava uma linha corrida ("Passado: … · definido."), em 16 px e tinta suave; motivações e
  acontecimentos iam emendados por vírgula e ponto e vírgula.
- O servidor juntava o Passado numa linha só ao salvar: os parágrafos do jogador se perdiam antes de chegar à tela.

## O que mudou

- `static/lore.js`: cada campo é uma parte com título. Dentro do texto, subtítulo só quando há marca
  (`## Infância`, `**Infância**`, `Infância:` em linha própria, ou dois ou mais rótulos "Infância: …" no texto corrido).
  Sem marca, valem os parágrafos; texto corrido quebra em blocos de frases inteiras de até 240 letras. Nenhuma palavra muda.
- `static/ux.css`: corpo igual ao da narração (`--fs-lg`, 17,6 px, entrelinha 1,65, tinta cheia); título de parte 20 px.
- `app/rotas_comum.py`: o Passado guarda uma quebra por parágrafo. O limite de 500 letras é o mesmo. Os heróis já
  criados seguem como estão no banco (sem migração) e caem na quebra em blocos.

## Divergências

- A Procedência passa a vir antes do Passado, como no formulário de criação.
- Saiu o sufixo "· definido" dos campos; o estado continua no "Objetivo atual".
- "Personalidade e relações" não entrou: o pedido é a história.

## Provas

`scripts/ux/checar-lore.mjs` (360×640, 412×892, 1366×768; claro e escuro), `tests/js/lore.test.mjs`,
`tests/test_lore_em_partes.py`.
