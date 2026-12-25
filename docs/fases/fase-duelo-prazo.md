# Cartão 35 · Prazo do duelo

A mesa confirmou o duelo assíncrono de 24 h. O placar usa o prazo do servidor.
A troca de vez deve soar uma vez, sem alterar o treino nem as regras de vitória.

## Conferência

- Base conferida em cf56a22, com o PR 385 integrado.
- Placar e aviso ligados ao prazo da API. O tom de troca usa o volume da mesa.
- Testes locais de contagem, suspensão e vencimento. Conferência de prazo, lado e som com duas contas.
- Capturas antes e depois em 360×640, 412×892 e 1366×768. O relógio ocupa o lugar do VS, o aviso perde a moldura e o cabeçalho identifica o modo assíncrono.
- Vale sem achados no texto novo. A catraca de estilo manteve um achado anterior em gravura.css.
- A primeira execução do CI revelou que a prova sonora contava jogadas que mantêm a vez. O checador agora compara o jogador com ação disponível a cada lance e exige silêncio no encerramento.
