# A missão não conclui com a escolha final pendente (playtest do Farol, 21/12)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/conclusao-escolha-final`, base `main` `0d877695`.
Push e PR ficam com o coordenador. Evidência: playtest de produção de 21/12, achado 1.

## Diagnóstico

O Diário guardou como decisão o texto "Sigo para Topo do farol para decidir o destino da caixa". Esse texto não foi
digitado: é o que o botão "Seguir para cá" do mapa manda (`app/mapas.py::_texto_de_ir`, lugar + objetivo pendente).

Com o Guardião superado, a missão está no desfecho, e ali "qualquer verbo forte de decisão" decide
(`app/desfecho.py::decisao_no_desfecho`). O "decidir" da finalidade da viagem casava com `decid\w*`, o motor gravava o
texto da viagem em `escolhaFinal` e fechava a missão em `validate_narrator_patch`, sem depender da IA.

`contornaveis()` era a suspeita e **não é a causa**: ela só contorna marco `narrativo`, nunca o `final`. A trava que exige
o marco final já existia; o que furava era o reconhecimento da decisão.

Alcance medido (todos os roteiros com marco final, no desfecho, apertando cada botão de viagem do mapa):
**366 de 366 conteúdos concluíam sozinhos**. Um deles também por nome de lugar: "Volto para Última ponte do Rasgo"
("Rasgo" lido como o verbo rasgar).

## Regra nova

1. Viajar não decide: numa frase que só anda, a finalidade ("para decidir...", "para entregar a caixa") é intenção.
2. "Decidir" e "escolher" no infinitivo, ou "ainda não decidi", dizem que a escolha está por fazer. Não decidem.
3. Nome de lugar do mapa não é verbo de decisão.
4. Dizer a saída continua decidindo, inclusive junto da viagem: "Subo ao topo e abro a caixa".

A regra entra em `decisao_final_explicita`, por onde passam todos os caminhos da decisão: a frase do jogador, o marco
mandado pelo narrador, o encerramento pedido pelo narrador e a decisão antecipada.

## Passos

1. [x] Diagnóstico e documento da fase.
2. [x] Testes de regressão: 19 de 28 falhavam antes da correção (os outros 9 guardam o que já valia).
3. [x] Correção no motor, e a mesa em grupo.
4. [x] Vizinhança, mesa, ruff e catraca.
5. [x] Checkpoint final.

## Placares

| Verificação | Resultado |
|---|---|
| Regressão antes da correção | 19 de 28 falhavam |
| Vizinhança ampla | 1.772 testes, 0 falhas (começou antes do `0abe8b8`; não foi repetida) |
| Mesa e grupo, com os 28 testes novos, no código final (`0abe8b8`) | 323 passaram, 0 falhas |
| Ruff 0.16.9 em `app` e no teste novo, no código final | sem avisos |
| Catraca com mypy 2.3.1, no código final | passou: 55 funções acima de 12, 0 erros do mypy no motor |

A bateria da mesa cobre `test_*grupo*`, `test_*mesa*`, sala de espera, ação rápida, pista e marco, conclusão de
missões, módulos divididos e `test_conclusao_escolha_final.py`. A suíte completa e os outros jobs do CI não rodaram
aqui: quem confirma é o CI do PR.

## Checkpoint final

O que mudou:

- `app/marco_acao.py`: `sem_viagem` tira da ação o que é só viagem; `juntar_acoes` põe cada ação da mesa na sua frase.
- `app/story_progresso.py`: `decisao_final_explicita` lê a ação já sem a viagem, sem nome de lugar e sem "não decidi".
- `app/desfecho.py`: "decidir" e "escolher" no infinitivo saem dos verbos fortes de decisão.
- `app/story.py`: o nome do chefe só é retirado depois da viagem, para não cortar o nome do lugar.
- `app/grupo_narracao.py`: a mesa usa `juntar_acoes`.
- `tests/test_conclusao_escolha_final.py`: 28 testes, com os botões de viagem de todos os roteiros e o Farol pela API.
- `docs/mapa-do-que-falta.md`: item marcado; falta trocar a branch pelo número do PR.

Divergências:

- A suspeita inicial era `contornaveis()`. A causa era a leitura da decisão, e `contornaveis()` não mudou.
- A mesa entrou na frente: sem ponto entre as ações, a viagem de um jogador engolia a decisão do colega.
- O PR não foi aberto antes do código: push e PR ficam com o coordenador.

Fora desta frente:

- Outras negações ainda concluem no desfecho: "Ainda não escolhi o que fazer com a caixa" e "Não entrego a caixa a
  ninguém ainda" (conferido no código final). Os verbos já eram lidos assim antes; só "não decidi" foi tratado.
- Sagas que já concluíram pela viagem continuam concluídas: não há correção de dados salvos.
- `app/rotina.py` e `app/contratos.py` não foram tocados.
- Sem mudança de tela, então não houve validação visual.
