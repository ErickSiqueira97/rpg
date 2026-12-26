# Fase — Anime.js, Onda 4: mapa/névoa, Árvore e Mesa Viva

Plano de Animação, itens 5, 6 e 7 (ordem do Erick, 25/12 18:41), e a pendência nº 4 da Onda 3 (narração da mesa em
grupo). Branch `caju/animejs-onda4-mapa-arvore-mesa`, empilhada sobre `caju/animejs-onda3-narracao` (head `f040eab0`).
A mesa publica (sem push, PR nem merge daqui).

Documentos que mandam: `brief-sasa-onda4-mapa-arvore-mesa.md`, `plano-animacao.md` (as 7 leis),
`animejs-onda3-resultado.md`. O ajudante `window.rpgAnimar` (`static/animar.js`, fora da primeira tela) é a única porta
de animação: a Onda 4 entra nele, sem motor novo.

## Escopo

5. **Mapa e névoa** (`static/mapa.js`, missão e tela cheia): quando um ponto sai da névoa (ou uma clareira nova de
   revelação aparece) entre dois desenhos, um tufo de bruma por cima da clareira se desfaz (opacity + scale) e o ponto
   novo acende (opacity + scale). A clareira de verdade (máscara do véu) e o ponto já estão no estado final desde o
   primeiro quadro: a bruma é uma camada temporária por cima, `aria-hidden`, que sai no fim.
6. **Árvore de Habilidades** (`static/arvore.js`, baixado sob demanda): ao aprender um nó, uma luz percorre só o ramo
   tocado — os fios do selo da Via até o nó, em ordem — e o nó desbloqueado assenta (opacity + scale). A luz são cópias
   dos fios numa camada de efeito, por cima dos fios reais (que já estão acesos no estado do servidor).
7. **Mesa Viva** (`static/grupo.js`): a carta de quem a mesa espera (aceito, sem ação pronta, vivo, com turnos; fora da
   narração) ganha a borda de vez (estado, CSS, vale com movimento reduzido). Quando a vez muda (alguém fica pronto, a
   rodada nova abre), a borda da carta passa da cor de antes à de agora (só `border-color`) e o lacre de quem ficou
   pronto surge por opacity.
4b. **Narração da mesa em grupo** (pendência nº 4 da Onda 3): a cena do narrador na crônica da mesa se revela frase a
   frase pelo mesmo `rpgAnimar.revelar` (só opacity, toque/tecla pula). Duelo segue fora (pendência nomeada).

## Leis aplicadas

- Estado primeiro: todo estado final está no DOM/CSS sem a animação; a animação só parte de um "from" e reverte.
- Só transform/opacity (no item 7, borda/opacidade). Nada de layout, blur ou sombra animados.
- Toque (e tecla) pula: o ajudante já encerra tudo no `pointerdown`/`keydown`.
- `prefers-reduced-motion`: o ajudante não anima nada (e o mapa também respeita o `data-movimento="reduzido"`).
- Sem loop: cada movimento acontece uma vez, em resposta a uma mudança do servidor.
- Peso: os ganchos na primeira tela (`mapa.js`, `grupo.js`, CSS da vez) são pagos com enxugamento de CSS morto da
  própria primeira tela. Saldo líquido ≤ 0.

## Divergências do plano (nomeadas)

(preenchidas ao longo da frente)

## Checkpoint

- [x] Documento da fase
- [x] Peso da base medido: **245.740 B = 239,98 KB gzip** (head da Onda 3, `f040eab0`; teto 245.760, folga 20 B). CSS tardio: 9.968 B (teto 10.240).
- [ ] Enxugamento (CSS morto da primeira tela)
- [ ] Item 5 — mapa/névoa
- [ ] Item 6 — Árvore
- [ ] Item 7 — Mesa Viva (+ 4b narração da mesa)
- [ ] Testes focados + suíte JS
- [ ] ruff + catraca
- [ ] Peso: saldo ≤ 0
- [ ] Prova nas 3 telas
- [ ] Op `push+pr` na fila + relatório
