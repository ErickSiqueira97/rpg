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
- [ ] `rankings.js`: a linha sai da classe do botão `rk-duelo`, então para de herdar a regra dele
- [ ] `rankings.css`: `.rk-duelo-topo` passa a ser uma linha plana (trono + texto, sem fundo, borda nem padding)
- [ ] Checador em `checar-rankings.mjs` que reprova a faixa fora do cartão ou com caixa própria
- [ ] Prints depois (360, 412)
- [ ] Gates: ruff, catraca, testes focados
