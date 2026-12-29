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

- [x] 1. Hipóteses exercitadas (registro abaixo). **Não reproduzido**: nenhum caminho pagou com marco aberto.
- [ ] 2. Causa e correção: sem causa achada, sem mudança de código (nada de trava "no escuro").
- [ ] 3. Testes: nenhum novo (não há caminho que reprove na main).
- [x] 4. PR #730 (draft) só com este documento.

## Registro

- (a) Mesa, 2 heróis, narrador ganancioso (encerra todo turno e dá todos os marcos): nada paga antes de 4/4.
  Registros e relatos na 1ª rodada (relatos pela insistência no marco do Lucrécio), boca na 4ª. Com
  "Decido: levar o caderno à Ordem." na 5ª, a mesa fecha e paga os dois uma vez: 180 XP cada (5 de 10 turnos), 75
  Runas, Chamado +18 para quem tinha "Conclua uma missão". Antes disso, a mesa recusa com "Ainda não dá para
  encerrar. Falta: …". A trava da mesa vale (`terminou` = concluída e `recompensaElegivel`).
- Solo pela API, caça aleatória: o narrador manda status, marcos, pistas, local e inimigos ao acaso, e o jogador
  escolhe ações ao acaso entre 20 (examinar, confrontar Lucrécio, atacá-lo, decidir antes da hora, encerrar, o
  botão "Encerrar"). O d20 também é sorteado. 5 sequências chegaram ao pagamento, todas com os 4 marcos cumpridos e
  nenhum pulado. A rodada ficou curta: a máquina estava com carga 24 a 40 em 4 núcleos.
- (b) Atos: o ato da Cicatriz tem um único pagamento, `turno_etapas.pagar_conclusao` (tipo saga). Ele chama
  `registrar_conclusao` e `conceder_recompensas` por dentro. Não há pagamento por ato com checagem própria.
- (c) Saga × avulsa: a Cicatriz só existe como saga (`kind="saga"`); não há missão avulsa dela nos dados. A mesa
  embrulha o mesmo roteiro e paga pela mesma função.
- (d) Interface: o painel de recompensa pede `objetivoStatus == "concluida"` e `mundo.recompensa`
  (`app.js` `atualizarFimMissao`). A dica "Falta: …" (`dicaPendente`) só existe com status ativa ou desviada
  (`desfecho.expor_dica`). As duas saem do mesmo `mundo` no mesmo desenho: **uma resposta do servidor não produz as
  duas**. No mapa, o nó de um marco **pulado** guarda o texto pendente ("Confrontar os relatos", estado "Pulado").
- Contas: com o motor de hoje, 270 XP e 75 Runas saem de dois jeitos.
  - Fim liberado com só os relatos pulados (corte de 0,25). O mapa fica em 3/4, com "Confrontar os relatos · Pulado".
    Isso é recompensa parcial desenhada (Fase 1d, `desfecho.py`). Para liberar, o Lucrécio teria de cair ou fugir sem
    ser desmascarado.
  - Teto do dia: 40 XP já ganhos no dia, no nível 1 ou 2. Aí os 4 marcos estavam cumpridos no pagamento.

  Nenhum dos dois dá 1/4.

## O que falta para reproduzir

O print (ou o relato D2 com ele) e dois dados de produção do herói do Quati:

1. `SELECT source_id, amount, created_at FROM wallet_transactions WHERE owner_type='personagem' AND owner_id=?
   AND currency='runas' AND idempotency_key LIKE 'recompensa:missao:%' ORDER BY created_at DESC LIMIT 5`.
   `source_id` = id da aventura (solo) ou `grupo:<id>:<usuário>` (mesa).
2. O `world_json` dessa aventura (`sagas`) ou da mesa (`grupos`): `progressoConclusao`, `marcosOrdem` (turno e
   "cumprido/pulado" de cada marco), `fimLiberado`, `xpGanho` e `recompensa.xp.motivo`. O motivo diz qual corte
   deu o 270: "passos pulados (…)" ou "teto do dia".
