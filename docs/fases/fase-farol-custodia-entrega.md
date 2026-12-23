# Fase Farol: a missão concluía sem a entrega da caixa acontecer

Correção do reteste jogado do Bambu (23/12). Branch `caju/farol-custodia-entrega`, base `cfc57f97`. Sem push nesta
frente: o Caju abre o PR.

## Defeito

Na entrega final do Farol, o motor disse "Ninguém com esse nome está aqui para receber a caixa de Maíra: ela segue com
você", o narrador repetiu "desarmando o faroleiro" e, mesmo assim, a missão concluiu e pagou XP, Runas, Diamantes,
Diário 3/3 e a Prova no lobby.

## Causa raiz (reproduzida no motor puro)

1. **A conferência de quem recebe olhava um nome só.** `objetos._entregar` comparava a palavra de quem recebe com o
   nome que `npcs_presentes` mostra. Depois da revelação, esse nome é só "Elói Varela". "Entrego a caixa ao
   faroleiro" e "ao Guardião" (o codinome, a referência e o próprio nome real "Elói Varela, faroleiro e Guardião")
   falhavam com ele presente e superado.
2. **O chip do desfecho nunca entregava.** O chip "Entregar a caixa a quem a espera" envia "Decido: entregar a caixa
   a quem a espera.". A regra lia "quem" como nome de pessoa e respondia "Ninguém com esse nome está aqui". Esse é o
   caminho que o próprio jogo oferece para concluir.
3. **A conclusão não olhava o resultado da entrega.** `decisao_final_explicita` (app/story_progresso.py) só confere
   as palavras ("decido", "entrego" + "caixa"). A entrega recusada pelo motor contava como decisão final, e a missão
   fechava com a caixa ainda nas mãos do jogador.

A narração repetida vem do mesmo estado: a ação não mudou nada no mundo (a caixa não trocou de mãos), e o narrador
recontou a última cena, o desarme do Elói.

## Plano

1. [x] Reproduzir: chip, "faroleiro", "Guardião" e Elói caído em combate (ninguém pode receber).
2. [x] Teste de regressão que falha antes da correção (`tests/test_farol_entrega_conclusao.py`, commit `5d62c4cf`:
       14 de 22 falhavam na base).
3. [x] (a) Quem recebe responde por todos os nomes da pessoa (codinome, referência e nome real depois da revelação);
       "a quem a espera" (ou "ao destinatário", "ao dono") vai para a única pessoa presente que pode receber.
4. [x] (b) A entrega que o motor recusou não decide o fim: sem a caixa trocar de mãos, a escolha final não credita e
       nada é pago. O motor (`objetos.processar`) grava o veredito no objeto (`entregaRecusada: {turno}`, limpo a
       cada turno), e `decisao_final_explicita` o lê por `objetos.entrega_recusada`.
5. [x] Verificação: testes do Farol e da conclusão, vizinhança, `ruff check`, `python scripts/catraca.py`.

## Divergências

- A primeira versão de (b), que ficou sem commit quando a VM reiniciou (13:10), deduzia a recusa pela posição da caixa
  ("segue com o protagonista"). Isso quebrava `test_conclusao_escolha_final` (farol) e `test_conclusao_missoes`, que
  validam o patch sem rodar o motor: a caixa não tinha saído das mãos porque nenhum motor julgou a entrega. A regra
  passou a ler o veredito que o motor deixou no turno, e não a posição. Os dois testes ficaram como estavam.

## Provas

- `tests/test_farol_entrega_conclusao.py`: 22/22 (14 falhavam sem a correção).
- Vizinhança (farol, objetos, progresso, desfecho, conclusão, story, marcos, chefe): 441 passed.
- `ruff check .` limpo; `python scripts/catraca.py` ok (mypy no motor: 0 erros).
- Suíte inteira (`-n auto`, 36 min): 6394 passed, 42 skipped, 1 failed: `test_carga::test_cem_jogadores_simultaneos`
  (p95 < 30 s / jogadores falhando). Falha igual na base `cfc57f97` rodada sozinha nesta VM: é lentidão do ambiente,
  não desta frente.
