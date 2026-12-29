# Cartão 164 (141-A1) — painel de recompensas com valores finais e XP explicado

Fonte da verdade do andamento. Branch `caju/cartao164-recompensas`, sobre a main `38f8e523`. Conta 3.

## Pedido (Painel, triagem A, trava lançamento)

"Painel de recompensas mostra valores impossíveis e o XP vem sem explicação." Jogada da Sol na auditoria 141
(build `ede6d432`): ao concluir a Prova ou a Feira, a primeira pintura mostrou +137 XP e +35 Runas, com saldo 110, e o
painel corrigiu sozinho para +198/+50. O XP veio a 110% do cartão na Prova e a 70% na Feira, sem explicação.

## Diagnóstico (provado, 29/12)

1. **O servidor manda um valor só.** `app/recompensa.montar` grava `world["recompensa"]` uma vez, no fim de
   `pagar_conclusao`. Num teste local pela API (Jornada da Guilda), a Prova gravou `xp.ganho = 198` e `runas.ganho = 50`
   com `saldo = 50`, sem passo intermediário.
2. **Quem troca o número é a tela.** `static/recompensa.js` faz o `+N` contar de 0 até o ganho
   (`rpgAnimar.contar(c.valor, 0, ganho, ...)`, 900 ms, curva `out(3)`; na build auditada era um laço de
   `requestAnimationFrame` de 0 ao total). Por cerca de 1 s o painel mostra números parciais. Com a curva `out(3)`, um
   terço do tempo dá 70% do valor: 137/198 e 35/50 são o mesmo instante. O "saldo 110" é texto fixo, por isso
   "+35 com saldo 110" parece impossível. Corrigir sozinho é a contagem chegando ao fim.
3. **A escala do XP.** A Prova pagou 180 (o valor do cartão de rank E) + 18 do Chamado do Poço = 198 (110%). A Feira
   pagou menos pelo freio de turnos (`fator_turnos`: "poucos turnos jogados (5 de 8 para o XP cheio)" no teste local;
   o freio de repetição, de nível e o teto diário cortam do mesmo jeito). A main de hoje já lista as parcelas (cartão
   282, #639), mas em nenhum lugar a tela compara com o valor do cartão: o jogador não sabe se recebeu mais ou menos
   e por quê.

## Decisão

- Os números nascem finais e não mudam: sai a contagem do `+N` no painel de recompensas. A cascata de entrada das
  linhas (opacidade/translação) e a cerimônia do nível ficam: elas não mexem em número.
- O XP continua o do motor (o cartão mostra o valor base; Chamado do Poço e freios são regras de progressão que já
  existem). O painel ganha uma linha de escala, montada pelo servidor (`xp.escala`) em linguagem de jogador, só quando
  o ganho difere do valor do cartão: "Valor da missão: 180 XP. ..." com o que somou ou o que reduziu.

## Plano / checkpoint

1. [x] Documento da fase + PR em draft — **PR #735** (draft).
2. [x] Painel sem contagem de número (recompensa.js) + teste JS (primeira pintura = final, nenhuma troca depois).
3. [x] `xp.cartao`/`xp.escala` no servidor (`app/recompensa.py`) + teste pela API (Prova e Feira).
4. [x] Linha de escala no painel (plana, regra 10) + teste JS.
5. [x] Pins `?v=`, ruff, catraca, JS 552/552, vizinhança de 85 arquivos (2 falhas corrigidas na causa: pin do motivo e Chamado do Poço sorteado no dia).
6. [x] Push; CI do head `bf326593` pelo conector: 15 success + `balanceamento (só na main)` skipped; resultado em `conta3-164-resultado.md`. Sem merge.

## Divergências do plano / testes que mudaram

- `tests/js/recompensa-animacao.test.mjs`: dois testes fixavam a contagem do `+N` ("cada +N conta de 0 até o ganho" e
  "+0 animando, +33 no meio"), que é o defeito do cartão. Eles passam a exigir o contrário (nenhuma contagem e o
  número final desde a primeira escrita). Isso não enfraquece o teste: a regra mudou. `tests/test_fase2_frente_c.py`
  pinava `function contar(` no recompensa.js e agora exige que ele não exista.
- `rpgRecompensa.contar` saiu da API do painel (ninguém de fora usava).

## Prova na tela de verdade (Chrome, 3 réguas, com movimento)

Capturas em `../conta3-164-tmp/cap/` (fora do repositório): o painel lido a cada quadro por 1,5 s depois de nascer
(MutationObserver + rAF), Prova e Feira, 360×640, 412×892 e 1366×768.
- Main `38f8e523`: FALHA — leituras `+0 +0`, `+4 +0`, `+7 +0`… (a contagem visível), sem linha de escala.
- Branch: OK — 11 a 80 leituras por caso, todas `+198 +50` / `+112 +50`; escala à vista, dentro da tela, sem borda,
  fundo nem sombra (regra 10); sem rolagem horizontal.
