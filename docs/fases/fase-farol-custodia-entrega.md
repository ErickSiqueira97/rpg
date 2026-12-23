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
2. [ ] Teste de regressão que falha antes da correção.
3. [ ] (a) Quem recebe responde por todos os nomes da pessoa (codinome, referência e nome real depois da revelação);
       "a quem a espera" (ou "ao destinatário", "ao dono") vai para a única pessoa presente que pode receber.
4. [ ] (b) A entrega que o motor recusou não decide o fim: sem a caixa trocar de mãos, a escolha final não credita e
       nada é pago.
5. [ ] Verificação: testes do Farol e da conclusão, vizinhança, `ruff check`, `python scripts/catraca.py`.

## Divergências

(nenhuma até aqui)
