# Cartão 316, rodada 2: a recompensa paga com 1/4 (o caminho do Quati)

Dono: Conta 2. Branch `caju/cartao316-furo`, de `ssh/main` `365bfda3`. PR em draft, sem merge.
A rodada 1 (PR #724) fica intocada.

## A especificação (o print do Quati)

Tela de recompensa de "A Cicatriz do Multiverso" (Ato I): +270 XP e +75 Runas. Na mesma tela, os marcos em 1/4 e
"Falta: Confrontar os relatos". Saldos: XP +288 (270 da missão + 18 do Chamado do dia), Runas +75.

Contas que fecham com o motor (app/progressao.py):

- Runas 75 = 50 (rank E) × 1,5 (saga): primeira vez, sem repetição. Logo, foi o pagamento da conclusão
  (`pagar_conclusao`), tipo saga.
- XP 270 = 360 (180 × 2,0 da saga) × 0,75. O 0,75 sai de um passo narrativo pulado (corte 0,25) ou do teto do dia
  (orçamento 300 no nível 1 com 40 já ganhos no dia: 260 + 10% de 100).

## Plano

1. Hipóteses na ordem do cartão: (a) mesa; (b) atos da Cicatriz; (c) saga × missão avulsa; (d) a interface real.
2. Achado o furo: corrigir na causa, para todo caminho que paga missão ou ato. Sem mexer no Chamado do Poço.
3. Teste que reprova na main + suíte vizinha; prova jogada se der.
4. Gates: `ruff check`, `python scripts/catraca.py`. CI do head verde.

## Checkpoint

- [ ] 1. Hipóteses exercitadas (registro abaixo)
- [ ] 2. Causa e correção
- [ ] 3. Testes
- [ ] 4. Gates e CI

## Registro

- (a) Mesa, 2 heróis, narrador ganancioso (encerra todo turno e dá todos os marcos): nada paga antes de 4/4. Na
  4ª rodada (registros e relatos na 1ª, pela insistência no marco do Lucrécio; boca na 4ª) e "Decido: levar o caderno
  à Ordem." na 5ª, a mesa fecha e paga os dois uma vez (180 XP cada, 5 de 10 turnos; 75 Runas). A trava da mesa vale.
