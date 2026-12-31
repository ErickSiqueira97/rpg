# Fase: cartão 203, estouro "27/2 · faltam −25" na carta da liga

Checkpoint vivo (fonte da verdade desta frente).

## Causa
`app/engine/liga.py::faltam` fazia `por_divisao - fragmentos` sem trava. Com a barra cheia ou estourada no
estado gravado (ex.: Recruta com 27), saía `-25` junto de `proximaPosicao = "Recruta da Guilda II"`, e
`static/rankings.js` exibia "faltam -25 para ...". O motor sozinho não gera esse estado (`_subir` zera a barra);
ele vem de dado gravado fora da conta do motor.

## Passos
- [x] Reprodução: `tests/test_liga_motor.py::test_faltam_nunca_negativo_quando_ja_passou_da_divisao` (vermelho antes).
- [x] Correção na causa: `faltam` devolve `None` quando o resultado é ≤ 0. As telas que leem `faltam` (duelos,
      pós-partida, rankings) já tratam `None` como "sem próximo degrau".
- [x] Defesa na tela: `rankings.js` só mostra a linha do "faltam" com `meu.faltam > 0`.
- [x] Gates locais: ruff, catraca, testes de liga/rankings (59 passaram).
- [ ] CI 16/16 verde.

## Fora do escopo
O 27/2 do trilho de pips continua aparecendo se o estado gravado vier estourado. Descobrir de onde vem esse
estado é outra frente.
