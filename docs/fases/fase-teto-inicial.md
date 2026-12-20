# Teto diário desde o nível 1: começo gradual

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/teto-inicial`, base `main` `e4c343d`.
Decisão do Erick (20/12/2026). Escopo: `app/progressao.py`, testes de progressão e conclusão, este documento.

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

## Aceite

| Cenário | Resultado |
|---|---|
| Nível 1, missão E solo (180) | +180: nível 1, 180/300 |
| Segunda missão E no mesmo dia | +126 (120 + 10% de 60): 306 XP, nível 2 |
| Nível 1, conclusão de 4.080 | +678 (300 + 10% de 3.780): nível 2 |
| Dia seguinte, nível 2, orçamento de 600 | fecha o nível 3; com 4.080, +948 e para no 3 |
| Mesa de 3, noite D (576), herói no nível 1 | +328: nível 2 |

## Simulação (`scripts/simular_progressao.py`)

| Jogador | Conteúdo | Dia do nível 20, antes | Depois | Nível aos 30 dias |
|---|---|---|---|---|
| pesado | missões curtas | 51 | **52** | 15 |
| pesado | missões-sessão | 56 | **55** | 14 |
| casual | missões curtas | 96 | 96 | 9 |
| casual | missões-sessão | depois do 120 | depois do 120 | 7 |

Tudo dentro do alvo (pesado entre os dias 50 e 75). As missões-sessão adiantam um dia apesar do começo mais lento: o
herói começa um dia a mais no nível 10, cujo orçamento (10.500) é maior que o do 11 (2.500).

## Divergências e limites (para o corpo do PR)

- **"Primeira missão continua no nível 1" só vale para o contrato E.** Um contrato D (480) paga 318 e uma saga E (360)
  paga 306: os dois chegam ao nível 2 na primeira conclusão. Segue os números do brief (4.080 também leva ao 2).
- O Chamado do Poço e o XP do Guardião (25) continuam fora do teto, como antes.
- Quem passa do nível 4 para o 5 no meio do dia fica com o orçamento do nível em que começou o dia. Antes caía no do
  nível 5, porque a faixa dele não existia. No dia seguinte vale a faixa do 5.
- No dia do deploy, o XP já ganho naquele dia por heróis de nível 1 a 4 conta no orçamento novo.
- Testes ajustados: o do "sem teto no começo" virou o da faixa nova; nas duas noites em grupo, heróis foram ao nível 3
  para medir só o prêmio, e um ficou no 1 para medir o teto; a simulação fixa 52 e 55. Dois `noqa: F811` em fixtures
  antigas, para o ruff passar no arquivo.
- Fora do escopo, ainda com o texto antigo: `docs/regras.md` (teto a partir do 5; dias 51 e 56), o comentário de
  `app/turno_etapas.py:534` e o item do teto em `docs/mapa-do-que-falta.md`.

## Passos

1. [x] Documento da fase.
2. [x] Testes do aceite, falhando antes da mudança (o da primeira missão E já passava: 180 cabe no orçamento).
3. [x] Regra em `app/progressao.py` e testes antigos ajustados.
4. [x] Simulação, suíte focada, ruff e catraca.

## Checkpoint final

Sem push e sem PR: ficam com o Caju.

| Verificação | Resultado |
|---|---|
| Progressão, simulação e recompensa (3 arquivos) | 32 passaram |
| Esses e os vizinhos que tocam XP ou conclusão (35 arquivos) | 506 passaram |
| `ruff check app` e testes tocados | limpo |
| `python scripts/catraca.py` | exit 0, nenhum teto subiu |

A suíte completa, o PostgreSQL e os testes JS não rodaram aqui: ficam para o CI.
