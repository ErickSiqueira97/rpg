# Teto diário desde o nível 1: começo gradual

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/teto-inicial`, base `main` `e4c343d`.
Decisão do Erick (20/12/2026). Escopo: `app/progressao.py`, o crédito do Chamado em `app/turno_etapas.py`, testes de
progressão e conclusão, este documento.

## O problema

Do nível 1 ao 4 não havia teto diário. Uma conclusão pesada (4.080 XP numa mesa forte) levava o herói novo do nível 1
direto ao 4.

## A regra

| Nível no começo do dia | Orçamento do dia | O que passa |
|---|---|---|
| 1 a 4 (novo) | um nível: 300, 600, 1.800 e 3.800 XP | paga 10% |
| 5 a 10 (igual) | meio nível | paga 10% |
| 11 em diante (igual) | um sexto de nível | paga 10% |

- O motivo na tela: "teto do dia nos níveis 1 a 4: um nível por dia (300 XP hoje; o resto paga 10%)".
- Vale no solo e na mesa, que já passavam por `aplicar_teto_diario`. As Runas não mudam.
- `TETO_DIARIO_FAIXAS[0]` passou a ser a faixa do nível 1. Os usos auditados são o padrão de `faixa_do_teto`,
  `TETO_DIARIO_EXCEDENTE` (10% em todas) e os campos soltos de `tabela_publica`, que nenhuma tela lê. Os níveis 5+
  acham a faixa pelo nível inicial, não pela posição.

### Ajuste: ninguém sobe de nível na primeira conclusão (Erick, 20/12, regra literal)

- Na primeira conclusão da vida do herói, o XP total para em 299 (`XP_BY_LEVEL[1] - 1`). O que passa é cortado, sem os
  10%. O limite é do total: XP que o herói já tinha (Guardião, Chamado do Poço) conta.
- Primeira conclusão = `conclusoesXp` ausente ou vazio. O teto roda antes de `marcar_conclusao` no solo e na mesa.
- Motivo na tela: "primeira missão: o nível 2 vem a partir da segunda".
- Ficha antiga sem o contador não perde nada: com 299 XP ou mais, ou já acima do nível 1, vale só o teto do dia.
- `xpDia` guarda o que foi pago. Da segunda conclusão em diante, nada muda. As Runas não mudam.

### Ajuste: o Chamado do Poço também para em 299 (Erick, 20/12 16:15, fechar o furo)

- O furo: o objetivo "Conclua uma missão" soma 18 XP logo depois do corte, fora de `aplicar_teto_diario`. Dava
  299 + 18 = 317, nível 2 na primeira conclusão.
- Onde o corte entra: `_chamado_da_conclusao` (`app/turno_etapas.py`), com o limite de
  `limite_do_chamado_na_primeira_conclusao` (`app/progressao.py`). Paga só o que cabe até 299; o resto é cortado, sem
  os 10%, e não fica pendente para o turno seguinte.
- Condição: nível 1 e **até 1** conclusão em `conclusoesXp`. É "até 1", e não "vazio", porque o Chamado paga depois de
  `marcar_conclusao`. Conta conclusões (a soma dos valores), não entradas: repetir a mesma missão deixa uma entrada só,
  de valor 2, e essa segunda conclusão paga integral.
- Solo e missão em mesa passam pelo mesmo ponto (`pagar_conclusao`). Não há outro crédito de "concluir". A campanha em
  grupo não paga o Chamado.
- O objetivo conta para o 3/3 do dia mesmo com o XP cortado. Os outros objetivos não mudam.
- A linha anuncia o que foi pago: "cumprido (+9 XP). 1/3 hoje. XP do Chamado reduzido por primeira missão: o nível 2 vem
  a partir da segunda." A linha única de XP soma o mesmo valor, e sem XP do Chamado não o cita.

## Aceite

| Cenário | Resultado |
|---|---|
| Nível 1, missão E solo (180) | +180: nível 1, 180/300 |
| Segunda missão E no mesmo dia | +126 (120 + 10% de 60): 306 XP, nível 2 |
| Nível 1, primeira conclusão de 306 (saga E), 318 (contrato D) ou 4.080 (mesa forte) | +299: nível 1 |
| Segunda conclusão no mesmo dia (180), depois dos 299 | +19 (1 + 10% de 179): 318 XP, nível 2 |
| Dia seguinte, nível 2, orçamento de 600 | fecha o nível 3; com 4.080, +948 e para no 3 |
| Primeira conclusão que chega a 299, com "Conclua uma missão" no dia | Chamado +0: 299 XP, nível 1 |
| O mesmo, com a missão chegando a 290 | Chamado +9: 299 XP, nível 1 |
| O mesmo, na segunda conclusão | Chamado +18, integral: 308 XP, nível 2 |
| Mesa de 3, noite D (576), primeira conclusão do herói | +299: nível 1 |

## Simulação (`scripts/simular_progressao.py`)

| Jogador | Conteúdo | Dia do nível 20, antes | Depois | Nível aos 30 dias |
|---|---|---|---|---|
| pesado | missões curtas | 51 | **52** | 15 |
| pesado | missões-sessão | 56 | **55** | 14 |
| casual | missões curtas | 96 | 96 | 9 |
| casual | missões-sessão | depois do 120 | depois do 120 | 7 |

Tudo dentro do alvo (pesado entre os dias 50 e 75). As missões-sessão adiantam um dia apesar do começo mais lento: o
herói começa um dia a mais no nível 10, cujo orçamento (10.500) é maior que o do 11 (2.500).

Depois do ajuste da primeira conclusão os números são os mesmos: pesado no nível 20 nos dias **52** (missões curtas) e
**55** (missões-sessão), abaixo do teto de 75. O script não chama `marcar_conclusao`, então trata como "primeira" toda
conclusão até os 299 XP. Rodado também com a marcação, como no jogo, deu a mesma tabela. O script não foi alterado.

## Divergências e limites (para o corpo do PR)

- **Fechado: o Chamado do Poço não leva mais ao nível 2 na primeira conclusão** (ver o ajuste acima). Testes em
  `tests/test_progressao.py`: corte total, corte parcial, o que cabe, segunda conclusão (outra missão e a mesma
  repetida), ficha antiga acima do nível 1 e a conclusão do farol pela API.
- Divergência do pedido: a condição é a soma das conclusões, não o número de entradas do contador (motivo acima).
- Outros XP fora do teto: o Guardião (`pagar_guardiao`, 25 XP) e o Chamado cumprido durante a missão (`app/narrator.py`)
  ou pela mochila (`app/rotas_sagas.py`). Os que entram antes da conclusão já contam nos 299. Os que entram depois dela
  podem levar ao nível 2 antes da segunda missão.
- Herói que já chega à primeira conclusão com 299 XP ou mais cai na guarda de ficha antiga e pode subir.
- Quem passa do nível 4 para o 5 no meio do dia fica com o orçamento do nível em que começou o dia. Antes caía no do
  nível 5, porque a faixa dele não existia. No dia seguinte vale a faixa do 5.
- No dia do deploy, o XP já ganho naquele dia por heróis de nível 1 a 4 conta no orçamento novo.
- Testes ajustados: o do "sem teto no começo" virou o da faixa nova; nas duas noites em grupo, heróis foram ao nível 3
  para medir só o prêmio, e um ficou no 1 para medir o teto; a simulação fixa 52 e 55. Dois `noqa: F811` em fixtures
  antigas, para o ruff passar no arquivo.
- Testes mudados pelo ajuste, porque a regra mudou: "mesa forte no nível 1 para no 2" virou "para em 299 no nível 1"; o
  do dia seguinte ganhou uma segunda conclusão no primeiro dia; na noite em grupo, Sasa recebe 299 e fica no 1.
- Dois testes falhavam desde a regra da primeira conclusão, sem terem sido notados: `test_playtest_1512.py` (a Prova
  mostra "Nível 2") e `test_fase1d_campanha_frente_a.py` (a noite seguinte usa a ficha já paga). Os heróis deles subiam
  na primeira conclusão. Ganharam uma conclusão anterior; o que os testes cobram não mudou.
- Fora do escopo, ainda com o texto antigo: o item do teto em `docs/mapa-do-que-falta.md`.

## Passos

1. [x] Documento da fase.
2. [x] Testes do aceite, falhando antes da mudança (o da primeira missão E já passava: 180 cabe no orçamento).
3. [x] Regra em `app/progressao.py` e testes antigos ajustados.
4. [x] Simulação, suíte focada, ruff e catraca.
5. [x] Ajuste da primeira conclusão: testes falhando antes, regra, simulação, ruff e catraca.
6. [x] Ajuste do Chamado do Poço: testes falhando antes, correção, vizinhos, ruff e catraca.

## Checkpoint final

Sem push e sem PR: ficam com o Caju.

| Verificação, depois do ajuste do Chamado | Resultado |
|---|---|
| Chamado do Poço, progressão e simulação (3 arquivos) | 91 passaram |
| Todos os arquivos de teste que concluem missão (53, com os três acima) | 929 passaram e 1 falhou (o da campanha, acima) |
| Os dois testes de cenário ajustado, arquivos inteiros, depois do ajuste | 20 passaram |
| Simulação | nível 20 nos dias 52 e 55 |
| `ruff check app` | limpo |
| `python scripts/catraca.py` (com mypy 2.3.1) | exit 0, nenhum teto mudou |

A suíte completa, o PostgreSQL, os testes JS e `test_gerar_missao.py` ficam para o CI.
