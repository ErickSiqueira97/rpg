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

## Fase C2: 5 contratos novos e o rank S (09/12/2026)

Entraram 2 contratos B (níveis 8 e 10), 2 A (12 e 15) e 1 S (18), em `app/contratos.py`. Nenhum número de XP, Runas, pontos ou trava mudou.

| Rank | Nível mínimo | XP do nível | Contratos da Guilda no rank |
|---|---|---|---|
| B | 8 | 34.000 | 4: Lote sem mundo (8), Poço Segundo (9), Caderno de cinzas (10), Torres de Cinza (10) |
| A | 11 | 85.000 | 3: Cartas ao ontem (12), Fenda Rubra (13), Estalagem dos sem-nome (15) |
| S | 17 | 225.000 | 1: A caçada do Rasgo (18), que só abre para quem já é S |

- **O rank S agora é alcançável.** Ele pede 2 missões A diferentes e 1 chefe A, e existem 3 contratos A. A jornada de `tests/test_guilda_jornada.py` vai de E até S pela API.
- **Só contratos e rotina (o teste de jornada):** A com 59 contratos de rotina em 20 dias; S com 113 rotinas em 38 dias, ou seja, 18 dias do A ao S. Os dias contam também os dias em que a cota de turnos grátis acabou no meio de um contrato.
- **Do nível 11 ao 17 a rotina ainda manda.** Faltam 140.000 XP, e os 3 contratos A dão cerca de 14.000. O resto vem da rotina A (2.350 cada, 3 por dia). Para encurtar, o caminho é mais conteúdo A (sagas e campanhas novas do mapa), não mexer no XP.

## Fase 1d: XP 40% menor e teto diário por faixa (18/12/2026)

O XP por conclusão caiu 40% (E 180, D 480, C 1.080, B 2.040, A 2.820, S 4.320) e o teto diário passou a ser por faixa:
meio nível por dia do 5 ao 10 (o resto paga 10%) e um quinto de nível do 11 em diante (o resto não paga). Pontos,
travas e contratos não mudaram.

- **Só contratos e rotina (o teste de jornada):** A com 111 contratos de rotina em 38 dias; S com 214 rotinas em 74
  dias (eram 59 rotinas em 20 dias até o A e 113 em 38 dias até o S). O teste mede a tabela e o teto; o XP
  proporcional aos turnos fica de fora ali, porque o jogador de mentira fecha cada missão com o mínimo de turnos.
- O S em 74 dias fica dentro do ritmo-alvo do jogador pesado (nível 20 entre 55 e 75 dias,
  `scripts/simular_progressao.py`).

## Fichas reais na Balança

- Ficha de nível 1 de qualquer arquétipo: 8 a 10 pontos (Espadachim e Furioso não têm técnica no nível 1, por isso ficam 2 abaixo).
- Caminho mínimo de feitos, sem pontos da Prova e com a ficha mais fraca: D, B, A e S fecham com folga. C fica 1 ponto abaixo no nível 5, mas todo contrato real dá também o feito de chefe (+1 a +2), então isso não acontece jogando.
- Os pontos nunca travam antes do nível: a trava que manda é sempre o nível mínimo ou o feito obrigatório.

## O que fica para depois

- ~~5 contratos que faltam~~ e ~~rank S inalcançável~~: resolvidos na Fase C2 (acima).
- **Espadachim e Furioso** começam com 2 pontos de ficha a menos. Não muda nenhum rank hoje; vale olhar quando as técnicas marciais forem revistas.
