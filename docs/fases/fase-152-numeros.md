# Cartão 152 · Números
Comparar o XP pago com a recompensa e explicar a recuperação na Guilda sem alterar a ficha.

No trio de teste do Farol a missão pagou 86 XP sob o teto diário. Com 25 anteriores, o total da ficha chegou a 111 e a recompensa ficou em 86. Com 25 do guardião pagos no encerramento, o mesmo saldo agora exibe 111 ganhos, discriminando 86 e 25. O Chamado também entra na soma. Os valores creditados e a linha do solo não mudaram.

Quem caiu vê a recuperação na recompensa de vitória. Na derrota coletiva o aviso sai na crônica de encerramento. A próxima mesa abre com os PV completos. Passaram 83 testes focados e os três cenários finais do Farol. Banner conferido em Chromium nas três larguras. Reteste jogado com o trio após o merge.

Com 40 eventos, a rotação do registro também podia esconder o XP da conclusão. A cópia de pagamento passa a acumular só os eventos novos. O teste confere o total com o Poço e a preservação do histórico original. Na base atual, passaram 88 testes de grupo, progressão, missão, Liga e recompensas.

> Checkpoint de CI (28/12): a run 52379164165 do head f44b9b46 ficou pendurada mais de 1h40 no passo "sala por link" de testes de tela (paineis), sem falha. Os outros 15 jobs fecharam verdes. O diff mexe só no pagamento do fim da mesa, longe da entrada por link. Este commit só de documento dispara run nova e cancela a pendurada.

> Checkpoint de CI (29/12): o head 177d3f35 falhou em python 3.12 grupo 1 e python 3.13, e o portão só herdou essas falhas. Causa única: o CI testa o merge com a main, que ganhou a regra `anfitriao_fora` (#657). Sem o anfitrião aceito, iniciar a mesa devolve 409, e o `tests/test_farol_152.py` só fazia os convidados aceitarem. Reproduzido no merge a5dd108a (3 × `409 == 200`); no head sozinho passa. Correção no teste (ce2ea477): o anfitrião aceita antes de começar, como manda a regra. Main nova (#678) entrou em 96e7e97a.
