# Guilda do Arremate — balanceamento e playtest (Fase 5)

Feito em 08/12/2026, sobre o `main` com as Fases 1 a 4 da Guilda, os 9 contratos (PR #65), o XP por rank (PR #62) e os contratos de rotina (PR #64).

## Resultado

- **Um herói novo chega de E até A jogando pela API**, só com o motor decidindo: Prova, contratos de cada rank, rotina e reavaliações, subindo uma letra por vez. O teste é `tests/test_guilda_jornada.py`.
- **Nenhum número precisou mudar.** Pontos, faixas, travas de nível e de feitos, e chefes dos contratos fecham com as fichas e o conteúdo que existem.
- **Um bug achado e corrigido:** na Prova, se o jogador convencia o Boneco de Aferição (o árbitro trata como acordo), o motor aceitava o inimigo como superado, mas a Prova ficava parada na etapa de combate para sempre. Agora isso conta como vencer a segunda prova (2 pontos), a mesma regra de qualquer inimigo final ("lutar não é obrigatório").

## A conta da progressão (XP do SRD 5.2, XP por rank do PR #62)

| Rank | Nível mínimo | XP do nível | Como o herói chega lá |
|---|---|---|---|
| D | 3 | 900 | 2 contratos E (ou a Saga 1 até o Ato 2) |
| C | 5 | 6.500 | contratos D e atos D das sagas |
| B | 8 | 34.000 | todo o conteúdo C mais uns 3 dias de rotina |
| A | 11 | 85.000 | os 2 contratos B mais uns 9 dias de rotina de rank B |

- **Jogando tudo (sagas, grupo, missões e contratos, na ordem do nível):** rank A no nível 11, com 12 dias de rotina (36 contratos de rotina).
- **Só contratos e rotina (o teste de jornada):** rank A com 63 contratos de rotina em 21 dias.
- **Sem rotina:** o herói para no nível 7, rank C. Falta conteúdo de nível 8 a 10 para chegar a B sem rotina.
- **Do nível 8 ao 11 tudo vem da rotina.** Só existem 2 contratos B, e o XP entre os níveis 8 e 11 (51.000) é quase todo rotina B (1.700 cada).

## Fichas reais na Balança

- Ficha de nível 1 de qualquer arquétipo: 8 a 10 pontos (Espadachim e Furioso não têm técnica no nível 1, por isso ficam 2 abaixo).
- Caminho mínimo de feitos, sem pontos da Prova e com a ficha mais fraca: D, B, A e S fecham com folga. C fica 1 ponto abaixo no nível 5, mas todo contrato real dá também o feito de chefe (+1 a +2), então isso não acontece jogando.
- Os pontos nunca travam antes do nível: a trava que manda é sempre o nível mínimo ou o feito obrigatório.

## O que fica para depois

- **5 contratos que faltam** (o plano pede 14): de preferência 2 B, 2 A e 1 S, para o trecho do nível 8 ao 16 não depender só da rotina.
- **Rank S é inalcançável hoje:** pede 2 contratos A diferentes e um chefe A, e só existe 1 contrato A.
- **Espadachim e Furioso** começam com 2 pontos de ficha a menos. Não muda nenhum rank hoje; vale olhar quando as técnicas marciais forem revistas.
