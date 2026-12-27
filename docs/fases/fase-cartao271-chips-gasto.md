# Fase: os chips de Ação/Bônus/Reação animam ao gastar (cartão 271)

Branch `caju/cartao271-chips-gasto`, empilhada sobre o #614 (`caju/combate-alvo-unico`, head `a8bc6b75`).
PR em draft com base na branch do #614, não na main. Segue o Plano de Animação da casa (`plano-animacao.md`).

## O pedido

Quando o jogador gasta Ação, Ação Bônus ou Reação no combate, o chip correspondente faz um pulso curto que diz "foi
consumido". Leis do plano: só transform/opacity, toque pula, `prefers-reduced-motion` desliga, sem loop decorativo.
O estado final (chip gasto) tem que ficar óbvio depois da animação: a animação não substitui o estado.

## Desenho

1. **Quando é um gasto novo.** O motor zera os três recursos no começo de cada rodada (`turno.zerar`), e cada
   mensagem é uma rodada. Duas mensagens seguidas de ataque deixam `acao.usada = true` nas duas: comparar só
   "livre → usada" no cliente perde o segundo gasto. Por isso o servidor passa a contar as rodadas
   (`world["rodadaDoTurno"]`, +1 em `turno.zerar`). Esse número já chega ao cliente pelo `mundo_publico`. Um chip anima quando
   está usado **e** a rodada mudou desde o último desenho, ou quando passou de livre para usado na mesma rodada.
   Primeiro desenho (recarga, volta à missão, sondagem da mesa sem rodada nova) não anima. Ação repetida
   (`semRodada`) não abre rodada e não anima.
2. **Estado primeiro.** O chip já nasce com `data-usada="true"`, a palavra "usada" e o visual de gasto. A animação é
   só um enfeite por cima (`data-gasto-agora`), um pulso de transform/opacity que termina em `transform: none;
   opacity: 1`.
3. **Gasto legível sem a animação.** Hoje o chip usado só troca a cor sépia pela tinta, e isso o deixa *mais* forte que o
   livre. O usado passa a ser borda tracejada e texto em tinta suave; o livre fica sólido. A palavra "· usada" continua.
4. **Toque pula.** Um toque (pointerdown) em qualquer lugar tira `data-gasto-agora` dos chips: a animação para e
   fica o estado final. `animationend` também limpa o atributo.
5. **Movimento reduzido.** O keyframe só existe dentro de `@media (prefers-reduced-motion: no-preference)`.

## Checkpoint

- [x] Worktree `rpg-271-chips` a partir de `a8bc6b75`; documento da fase (este arquivo).
- [ ] Teste de guarda vermelho na base (`tests/test_cartao271_chips_gasto.py` + teste JS do diff de gasto).
- [ ] Motor: `rodadaDoTurno` em `turno.zerar`.
- [ ] Cliente: diff de gasto em `recursosDoTurno`, CSS do pulso e do estado gasto, toque pula.
- [ ] Gates: testes focados + vizinhança do combate, `ruff check`, `scripts/catraca.py`, peso da 1ª tela.
- [ ] Provas nas 3 réguas (antes e depois do gasto), fora do repo.
- [ ] Op push+pr na `fila-publicacao.json` com corpo em arquivo próprio; item no mapa do que falta.
