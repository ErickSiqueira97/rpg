# Cartão 200 · F5: lista inteira, sem "Mostrar mais" nem "Mais filtros" (R3, R7 do mapa da varredura, cartão 272)

**Conta 3** · base: branch `caju/cartao200-f2-textos-loja` (`1feb4917`, a F2 rebaseada), empilhada · branch
`caju/cartao200-f5-lista-inteira` · 26/12/2026

**Empilhada sobre a F2:** as duas mexem nas mesmas linhas do `static/loja.js` (contagem e grade). Merge depois da F2.

## Checkpoint

- [x] Documento da fase.
- [x] **R3** a grade mostra a lista inteira (214 de 271 em Equipamentos), sem paginação nem botão; "Só o que minha
  classe usa" e o conjunto ficam à vista numa segunda linha (saiu o `<details>` "Mais filtros" e o CSS dele).
- [x] Custo medido no celular (360, CPU 4× mais lenta, máquina ruidosa; medianas de 7):
  24 cartões 115 ms · 214 cartões de uma vez ~750 ms · com `content-visibility: auto` ~3 s (descartado) ·
  **em lotes** (24 na hora, 48 por quadro) ~100 ms de JS síncrono, a lista completa chega nos quadros seguintes.
- [x] Escolher um item não redesenha mais a grade: troca a marca (`aria-pressed`) e o detalhe no lugar. Antes cada
  toque refazia tudo (com 214 cartões custaria o mesmo que abrir a aba).
- [x] **R7** aba com até 6 itens (Serviços): sem busca nem ordem; cartão largo (medalha · nome e descrição · preço).
- [x] Testes: `tests/js/loja-textos.test.mjs` (+2: lista inteira com filtros à vista; aba curta em cartão largo).
  JS 476/476; vizinhança Python 62 arquivos + peso (597 testes) verde; trava anti-IA igual; peso 245 410 B.
- [x] Prints e medidas no jogo real (3 réguas, Equipamentos e Serviços, com detalhe): `cartao200-tmp/f5-depois/`.
- [x] `checar-loja-nav` 281 OK. `checar-loja-respiro`: FALHA só "divisória → #loja-aviso-aventura" em Visuais,
  **idêntica com os arquivos da base** (corrida R21, ver F1): não é desta frente.

## Divergências nomeadas

- Dois testes Python fixavam a paginação e o "Mais filtros" (`test_loja_tela.py`, `test_ux4_secundarias.py`); agora
  conferem o contrário (sem `POR_PAGINA`, sem "Mostrar mais", sem `loja-mais-filtros`), com teste de comportamento
  em JS. É a mudança pedida pelo padrão anti-IA (§4), não afrouxamento.
- `scripts/ux/checar-secundarias.mjs` (fora do CI) exigia o "Mais filtros" e os tipos numa linha: passa a exigir
  "minha classe" à vista e tipos em até 2 linhas no computador (casa com a F4).
- Desenho em lotes: a lista é inteira e não tem botão, mas no navegador ela termina de aparecer em ~4 quadros.
- No celular, "minha classe" e o conjunto ficam em duas linhas (numa só, o seletor cortaria "Qualquer conjunto").

## Rebase sobre a F2 rebaseada 1feb4917 (main 50535759) (26/12, Conta 3)

- [x] `git rebase --onto 1feb4917 2934d678`: o commit de código (loja.js, gravura.css, ux.css, checador e testes)
  entrou sem conflito sobre a F2 rebaseada.
- [x] Conflito só em `docs/mapa-do-que-falta.md`: união com as linhas da F1 (#623) e da F2 (#625); a linha da F5
  cita o PR #633.
- [x] Python que lê a Loja/`ux.css`/`gravura.css` (93 arquivos) 1234/1234; JS 479/479; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: publicado por SSH em 26/12; o resultado fica na op de merge da fila. Merge só depois da F2.

## Segundo rebase, sobre a main 9d8d3803 (26/12, Conta 3)

- [x] Com o #625 (F2) e o #632 (273) na main, o PR voltou a conflitar só em `docs/mapa-do-que-falta.md` (cada fase
  da Loja põe a sua linha logo abaixo da F2). União; o código juntou sem conflito.
- [x] A F2 entrou na main por squash (#625, 634b0593, árvore idêntica à F2 rebaseada 1feb4917): `git rebase --onto 9d8d3803 1feb4917` tirou os commits da F2 de dentro deste PR, que deixa de ser empilhado e passa a conter só a F5. Python que lê a Loja/`ux.css`/`gravura.css` (93 arquivos) 1234/1234; JS 480/480; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: resultado na op de merge da fila.
