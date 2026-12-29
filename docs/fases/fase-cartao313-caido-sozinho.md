# Cartão 313 (D1): o herói caído e estável que ficou sozinho na mesa não trava

Bloqueador de lançamento (playtest geral do Quati, 29/12). Dono: Conta 3. Branch `caju/cartao313-softlock`.

## Causa

- Solo (missão e saga): **não trava**. O estável a 0 PV com inimigo de pé é golpeado no chão (`golpeiam_o_caido`) e
  volta aos testes contra a morte até levantar ou cair em derrota; sem inimigo, levanta com 1 PV. Provado pela API.
- Mesa: ninguém golpeia o caído e o estável "se levanta com 1 PV quando a luta acabar" (`levantar_se_estavel`), porque
  o colega luta por ele. Quando o colega **deixa a mesa** (`grupo_membros.state = 'saiu'`), o herói dele fica de pé no
  mundo comum, então "todos caíram" nunca fecha a mesa, e quem sobrou fica estável a 0 PV para sempre, com o inimigo
  de pé. Sem ação possível; a única saída era Abandonar (e a mesa inteira acaba).

## Correção (no motor, estendendo o desenho do grupo)

- `aliados_da_mesa` diz se cada aliado presente está de pé (`dePe`); quem saiu já não estava na lista.
- `acao_vida.ninguem_luta_por_voce`: na rodada da mesa, nenhum aliado de pé na mesma frente.
- `levantar_se_estavel`: com inimigo de pé, só espera o fim da luta se alguém luta por ele. Sozinho, o estável se
  levanta com 1 PV (no 3º sucesso ou na ação seguinte) e volta à luta. Colega de pé presente: tudo igual.

## Checkpoint

- [x] Reproduzido: `tests/test_caido_sozinho_na_mesa.py` reprova na main (3 de 4; 40 ações a 0 PV).
- [ ] Correção no motor + textos do caído sozinho.
- [ ] Prova jogada pela mesa (API): colega sai, herói cai, estabiliza e volta a atacar.
- [ ] Gates (ruff, catraca, testes focados), push, PR draft, resultado.
