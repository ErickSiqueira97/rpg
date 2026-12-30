# Cartão 313 (D1): o herói caído e estável que ficou sozinho na mesa não trava

Bloqueador de lançamento (playtest geral do Quati, 29/12). Dono: Conta 3. Branch `caju/cartao313-softlock`.

## Causa

- Solo (missão e saga) com mundo limpo: **não trava**. O estável a 0 PV com inimigo de pé é golpeado no chão (`golpeiam_o_caido`) e
  volta aos testes contra a morte até levantar ou cair em derrota; sem inimigo, levanta com 1 PV. Provado pela API.
- Mesa: ninguém golpeia o caído e o estável "se levanta com 1 PV quando a luta acabar" (`levantar_se_estavel`), porque
  o colega luta por ele. Quando o colega **deixa a mesa** (`grupo_membros.state = 'saiu'`), o herói dele fica de pé no
  mundo comum, então "todos caíram" nunca fecha a mesa, e quem sobrou fica estável a 0 PV para sempre, com o inimigo
  de pé. Sem ação possível; a única saída era Abandonar (e a mesa inteira acaba).

- Solo que guardou a marca da mesa (`rodadaGrupo`/`heroiChave` no mundo salvo): ninguém golpeia o caído, ninguém
  luta por ele, preso igual. Era o "preso que só o ADM destrava" de `test_bugs_v97`.

## Correção (no motor, estendendo o desenho do grupo)

- `aliados_da_mesa` diz se cada aliado presente está de pé (`dePe`); quem saiu já não estava na lista.
- `acao_vida.ninguem_luta_por_voce`: fora do duelo, ninguém golpeia o caído e nenhum aliado de pé na mesma frente.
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
- [x] Achado no CI (`3a795848`, grupo 1 e 3.13 vermelhos): `test_bugs_v97` usava "solo com `rodadaGrupo` gravado"
  como o exemplo de preso que só o ADM destrava. É o softlock solo real; a regra passa a cobrir também a marca da
  mesa no solo (`rodadaGrupo` ou `heroiChave`): fora do duelo, sem ninguém golpeando e sem aliado de pé ao lado, o
  estável levanta. Esses dois estados entram em `ESTADOS_ANTIGOS` (voltam sozinhos); o exemplo do preso de verdade
  do `destravar` vira a mesa com colega de pé que nunca age (`24bd82b1`).
- [x] CI 16/16 em `24bd82b1` (15 verdes + balanceamento pulado, só na main). Fim da frente; sem merge.
