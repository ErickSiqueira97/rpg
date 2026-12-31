# Fase — Cartão 132: faixa "Você lidera a liga" vazando de Minha posição

Branch `conta2/132-faixa-liga`, base main `64428f31`. Conta 2.

## Medição (29/12, bancada local, estado montado de verdade)

Servidor falso, liga ligada (`RPG_LIGA_INICIO=2026-12-01`), duas contas na temporada ativa e a minha à frente
(`/api/rankings/eu` → `rival: null`, `posicoes.liga.posicao: 1 de 2`). Medição com
`getBoundingClientRect` da faixa `.rk-duelo-topo` contra o cartão `.rk-minha`:

| régua | cartão (L–R) | faixa (L–R) | vazamento à direita | box-sizing |
|---|---|---|---|---|
| 360×640 | 24–336 | 36–342 | **6 px** | content-box |
| 412×892 | 24–388 | 36–394 | **6 px** | content-box |
| 1366×768 | 47,2–431,2 | 59,2–437,2 | **6 px** | content-box |

Reproduz nas três. Causa: o `<p class="rk-duelo rk-duelo-topo">` herda do botão `.gravura .rk-duelo`
`width: 100%` + padding + borda, sem `box-sizing`. A mesma regra troca o `flex` da faixa por `grid` e empurra o trono
para cima do texto. Ela também é uma caixa dentro do cartão, o que fere a Regra 10.
(A mesa de 25/12 mediu 0 px em produção, provavelmente sem o estado "liderando" montado.)

## Correção (direção do Erick: a faixa aninhada some e o texto passa a fazer parte do cartão)

- [x] Medição antes (prints `antes/` nas três réguas)
- [x] `rankings.js`: a linha sai da classe do botão `rk-duelo`, então para de herdar a regra dele
- [x] `rankings.css`: `.rk-duelo-topo` passa a ser uma linha plana (trono + texto, sem fundo, borda nem padding)
- [x] Checador em `checar-rankings.mjs`: monta um líder de verdade (temporada ativa, sem rival) e reprova vazamento > 0,5 px
  ou borda/fundo próprios em 360×640 e 412×892. **Base:** 4 FALHAS (6,0 px; borda 1, fundo `rgb(36, 27, 18)`). **Ramo:** OK (−12 px, 12 px de folga dos dois lados).
- [x] Prints depois (360, 412, 1366): a faixa fica dentro do cartão, simétrica, com o trono na mesma linha do texto
- [x] Gates: ruff ok, catraca ok, 101 testes focados passam (rankings + csp_estilo), anti-IA (`rankings.css`) 0 → 0
- [x] Rebase sobre a main `55613eeb` sem conflito

## Ruído conhecido (já existia, não é deste PR)

`checar-rankings`: "bloco da Guilda com o herói sem rank" cai de forma intermitente. Caiu 2× no ramo (1 e 2 réguas) e
na **base** (3 réguas na 2ª rodada; a 1ª passou). O bloco só nasce se o `app.js` já tiver o herói escolhido quando
Rankings monta, e o checador clica 1,2 s depois do `goto`: é corrida de carga, num trecho que este PR não toca.

