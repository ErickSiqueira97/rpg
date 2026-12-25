# Fase: cartão 169 (141-A9) — descoberta quebrada

Ordem do Erick (25/12/2026 18:36): "pode mandar tudo para correção". Branch `caju/cartao169-descoberta`, base
`origin/main` 6745ed43. Achados da jogada da Sol (auditoria 141, build ede6d432), telas T01/T03/T08/T16/T19.

## Checkpoint (fonte da verdade)

- [x] Item 3: missão derrotada fecha como derrota (servidor + lista de Aventuras), com testes que falham sem a correção.
- [ ] Item 1: menu da conta com sinal visual no cabeçalho e abertura sem cobrir a navegação.
- [ ] Item 2: entrada no lobby para cada tela que existe (T08 e T19 não existem neste build).
- [ ] Prints antes/depois (360×640, 412×892, 1366×768) em `cartao169-prints/`.
- [ ] Gates: testes focados + vizinhança, ruff, catraca, stylelint, trava do Padrão.

## Item 3 — missão derrotada

Causa: a derrota já gravava `derrota = true` e `objetivoStatus = "falhou"` (`app/engine/acao_vida.py`) e devolvia a
vida cheia (regra: o herói volta à cidade inteiro). Mas a lista de Aventuras (`static/aventuras.js`) só fechava a
partida `concluida`; `falhou` virava "Em andamento" com Continuar. O progresso da preparação
(`/api/missoes/progresso`) e o mapa das campanhas (`/api/campanhas`) também contavam a perdida como aberta, e a morte
do perfil brutal só marcava `morto`, sem status.

Correção: `objective_status()` em `app/engine/world.py` (derrota/morte = `falhou`); `list_sagas` manda
`objetivoStatus` normalizado e `encerrada`; progresso, campanhas e a lista leem `encerrada`; o selo diz "Derrota" e
a aventura volta a "Para jogar" (a derrota não conta como feita, como já era na mesa).

Testes: `tests/test_cartao169_derrota_fecha.py`, `tests/js/aventura-derrota.test.mjs`.
