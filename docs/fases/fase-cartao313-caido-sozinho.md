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
- [x] PR #723 em draft aberto antes do código.
- [x] Correção no motor + textos do caído sozinho (`1ddabb81`). Os 4 testes novos reprovam sem a correção.
- [x] Prova jogada pela mesa (API): Bia sai, Ana estável a 0 PV com o Capanga de pé → próxima rodada de pé com
  1 PV → rodada seguinte é ataque, mesa `ativo`. Sequência inteira no motor: cai, 3 sucessos, de pé, ataca.
- [x] `test_duelo_e_grupo_nao_golpeiam_o_caido` (grupo): o mundo de teste ganhou o colega de pé que a mesa real
  sempre manda em `aliadosDaMesa`; as asserções são as mesmas. `test_cartao150`: `aliados_da_mesa` traz `dePe`.
- [x] Gates: ruff e catraca verdes (3 itens melhoraram, sem `--gravar`).
- [ ] Varredura ampla (grupo/mesa/morte) e CI do PR.
