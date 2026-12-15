# Balanceamento pelo motor das missões (fase 1)

A régua antiga (`scripts/balanceamento.py`) mede a luta rápida da arena, onde todos só atacam com a arma. Esta régua (`scripts/balanceamento_motor.py`) mede o jogo das missões: a ficha padrão de cada classe luta pelo `resolve_action` com Via, técnicas, PE, kit do arquétipo e marcos de classe contra o inimigo padrão de cada rank. Ela não muda nada do jogo; o CI só mostra o resultado no resumo.

Números de 13/12/2026, depois da fase 2, 30 lutas por célula, sementes fixas.

## Como ler

- **Ficha padrão:** humano, no nível típico do rank (E 1, D 3, C 6, B 9, A 13, S 18), distribuição 16, 14, 14, 12, 12, 10 no atributo da classe, no da Via e no Vigor, melhorias de atributo no atributo da classe. Sem arma, armadura nem item mágico.
- **Inimigo padrão:** a mediana das criaturas do rank no bestiário, sem resistências.
- **Ação:** a de maior dano esperado entre a arma e as técnicas que o PE paga; com menos de 35% da vida, cura se puder. O Furioso entra em fúria no primeiro ataque; o Sombra se esconde e ataca com o golpe oculto quando isso rende mais que agir já.
- **Limite:** 15 rodadas. Quem não vence até lá conta como derrota.

Ficha padrão de cada classe (Via, técnicas, PE, kit e marcos) contra o inimigo padrão de cada rank (mediana do bestiário). Cada célula: vitória % · rodadas para vencer · vida que sobra %.

| Inimigo | E | D | C | B | A | S |
|---|---|---|---|---|---|---|
| Vida | 8 | 26 | 45 | 74 | 111 | 150 |
| CA | 12 | 13 | 15 | 16 | 18 | 20 |
| Ataque | 4 | 4 | 6 | 8 | 10 | 12 |
| Dano | 1d8+1 | 1d8+2 | 1d8+5 | 2d8+6 | 3d8+7 | 4d8+8 |

| Classe | E | D | C | B | A | S |
|---|---|---|---|---|---|---|
| espadachim | 90% · 1.7 · 86% | 90% · 4.6 · 70% | 100% · 3.4 · 76% | 97% · 4.3 · 55% | 100% · 4.7 · 59% | 100% · 6.0 · 39% |
| furioso | 100% · 1.8 · 92% | 100% · 4.0 · 82% | 100% · 3.1 · 90% | 100% · 4.3 · 82% | 100% · 6.2 · 69% | 100% · 7.8 · 63% |
| punho_de_aura | 93% · 1.4 · 90% | 83% · 3.7 · 64% | 97% · 4.2 · 60% | 87% · 5.6 · 30% | 60% · 7.2 · 26% | 57% · 8.2 · 19% |
| sombra | 100% · 1.7 · 93% | 93% · 3.4 · 78% | 100% · 5.4 · 59% | 87% · 9 · 48% | 0% · — · 0% | 0% · — · 0% |
| cacador | 100% · 1.8 · 97% | 90% · 5.1 · 78% | 100% · 4.0 · 85% | 97% · 5.3 · 62% | 83% · 7 · 40% | 43% · 9.2 · 20% |
| sentinela | 93% · 2.0 · 88% | 93% · 5.9 · 65% | 100% · 4.4 · 75% | 97% · 6.0 · 52% | 60% · 9 · 26% | 43% · 10.5 · 22% |
| exorcista | 90% · 1.1 · 99% | 93% · 3.5 · 55% | 67% · 4.1 · 44% | 57% · 4 · 46% | 20% · 5 · 30% | 10% · 6 · 26% |
| grimorista | 87% · 1.4 · 83% | 80% · 3.2 · 52% | 100% · 3.0 · 60% | 90% · 3.6 · 34% | 63% · 5.1 · 19% | 43% · 6.2 · 12% |
| alquimista | 97% · 1.6 · 88% | 100% · 4.1 · 66% | 97% · 6.4 · 54% | 97% · 4.8 · 53% | 83% · 8.8 · 43% | 43% · 8.8 · 40% |
| desperto | 80% · 1.3 · 88% | 77% · 3.5 · 49% | 80% · 4.0 · 56% | 60% · 4.1 · 34% | 20% · 5.2 · 18% | 0% · — · 0% |
| invocador | 100% · 1.3 · 94% | 83% · 3.6 · 70% | 97% · 3.7 · 52% | 100% · 4.5 · 51% | 50% · 6.3 · 25% | 30% · 7 · 20% |
| devoto | 97% · 1.2 · 96% | 100% · 3.3 · 76% | 100% · 5.8 · 57% | 100% · 4.9 · 59% | 100% · 7.5 · 48% | 70% · 10.7 · 39% |
| idolo | 97% · 1.8 · 81% | 73% · 4 · 63% | 80% · 4.3 · 51% | 97% · 4.9 · 27% | 20% · 6.2 · 11% | 17% · 7.2 · 12% |
| cozinheiro_de_batalha | 97% · 1.4 · 95% | 100% · 4.2 · 72% | 93% · 8.4 · 52% | 73% · 11.8 · 48% | 0% · — · 0% | 0% · — · 0% |
| artifice | 100% · 1.3 · 95% | 93% · 3.4 · 69% | 67% · 6.8 · 39% | 77% · 4.8 · 45% | 43% · 6.4 · 40% | 47% · 7.5 · 21% |

**Fora da régua (só aviso):** 32. Régua: vencer ao menos 35% e levar até 25% a mais ou a menos de rodadas que a mediana do rank.
- rank E: furioso vence 100% em 1.8 rodadas (mediana 1.4)
- rank E: cacador vence 100% em 1.8 rodadas (mediana 1.4)
- rank E: sentinela vence 93% em 2.0 rodadas (mediana 1.4)
- rank E: idolo vence 97% em 1.8 rodadas (mediana 1.4)
- rank D: cacador vence 90% em 5.1 rodadas (mediana 3.7)
- rank D: sentinela vence 93% em 5.9 rodadas (mediana 3.7)
- rank C: furioso vence 100% em 3.1 rodadas (mediana 4.2)
- rank C: sombra vence 100% em 5.4 rodadas (mediana 4.2)
- rank C: grimorista vence 100% em 3.0 rodadas (mediana 4.2)
- rank C: alquimista vence 97% em 6.4 rodadas (mediana 4.2)
- rank C: devoto vence 100% em 5.8 rodadas (mediana 4.2)
- rank C: cozinheiro_de_batalha vence 93% em 8.4 rodadas (mediana 4.2)
- rank C: artifice vence 67% em 6.8 rodadas (mediana 4.2)
- rank B: sombra vence 87% em 9 rodadas (mediana 4.8)
- rank B: sentinela vence 97% em 6.0 rodadas (mediana 4.8)
- rank B: cozinheiro_de_batalha vence 73% em 11.8 rodadas (mediana 4.8)
- rank A: espadachim vence 100% em 4.7 rodadas (mediana 6.3)
- rank A: sombra vence 0% em None rodadas (mediana 6.3)
- rank A: sentinela vence 60% em 9 rodadas (mediana 6.3)
- rank A: exorcista vence 20% em 5 rodadas (mediana 6.3)
- rank A: alquimista vence 83% em 8.8 rodadas (mediana 6.3)
- rank A: desperto vence 20% em 5.2 rodadas (mediana 6.3)
- rank A: idolo vence 20% em 6.2 rodadas (mediana 6.3)
- rank A: cozinheiro_de_batalha vence 0% em None rodadas (mediana 6.3)
- rank S: sombra vence 0% em None rodadas (mediana 7.65)
- rank S: sentinela vence 43% em 10.5 rodadas (mediana 7.65)
- rank S: exorcista vence 10% em 6 rodadas (mediana 7.65)
- rank S: desperto vence 0% em None rodadas (mediana 7.65)
- rank S: invocador vence 30% em 7 rodadas (mediana 7.65)
- rank S: devoto vence 70% em 10.7 rodadas (mediana 7.65)
- rank S: idolo vence 17% em 7.2 rodadas (mediana 7.65)
- rank S: cozinheiro_de_batalha vence 0% em None rodadas (mediana 7.65)

## O que a régua mostra

1. **Fim de jogo:** todo mundo perde mais no S, porque a ficha padrão não tem item nenhum e o inimigo padrão S tem 150 PV e CA 20. O que vale é a comparação entre as classes, não o número absoluto.
2. **Fortes demais:** Furioso (100% em todos os ranks depois que a régua passou a entrar em fúria, com 63% de vida sobrando no S) e Espadachim (100% no A e no S).
3. **Mais fracas no A e no S:** Cozinheiro de Batalha e Sombra (0% no A e no S, perdem por tempo: o dano não acompanha a vida do inimigo), Desperto (0% no S), Ídolo e Exorcista (10 a 20% no S).
4. **A régua da arena errava o sentido:** antes da fase 2, nela o Grimorista vencia 4% no S; aqui vence 43%.

## Limites desta régua

- A luta é um contra um. Área, controle e condições pesam menos do que numa missão com vários inimigos.
- Esconder gasta o turno inteiro no motor. Por isso o Sombra quase sempre prefere as técnicas de Fôlego ao golpe oculto. No SRD, o ladino se esconde com a ação bônus; vale discutir isso na fase 3.
- Desperto e Ídolo não têm arquétipo no catálogo e lutam com as técnicas de Energia.

## A arena depois da fase 2

A luta rápida da arena e do Professor (`app/engine/duel.py`) agora usa o golpe principal de cada classe: a técnica de ataque que rende mais que a arma enquanto o PE paga, a fúria do Furioso (dano extra e metade do dano físico), o golpe oculto do Sombra (esconde-se num turno e ataca com vantagem no seguinte) e os marcos de ataque, dano e crítico. A base da catraca (`docs/balanceamento.json`) foi gravada de novo. Classe contra as outras 14:

| Classe | E | D | C | B | A | S | Dano/rodada no S |
|---|---|---|---|---|---|---|---|
| espadachim | 52% | 55% | 75% | 73% | 90% | 90% | 23.0 |
| furioso | 66% | 71% | 98% | 90% | 94% | 96% | 21.4 |
| punho_de_aura | 53% | 51% | 47% | 30% | 35% | 56% | 15.7 |
| sombra | 57% | 63% | 39% | 17% | 29% | 30% | 12.9 |
| cacador | 55% | 54% | 68% | 52% | 54% | 58% | 14.8 |
| sentinela | 59% | 57% | 68% | 54% | 46% | 61% | 14.0 |
| exorcista | 45% | 40% | 24% | 43% | 41% | 38% | 16.2 |
| grimorista | 44% | 38% | 48% | 47% | 39% | 38% | 18.4 |
| alquimista | 50% | 53% | 27% | 63% | 60% | 53% | 18.7 |
| desperto | 34% | 28% | 33% | 33% | 30% | 22% | 14.1 |
| invocador | 51% | 52% | 59% | 65% | 66% | 57% | 17.2 |
| devoto | 55% | 57% | 38% | 55% | 52% | 46% | 15.5 |
| idolo | 37% | 35% | 42% | 44% | 35% | 37% | 15.2 |
| cozinheiro_de_batalha | 42% | 41% | 26% | 27% | 15% | 8% | 9.9 |
| artifice | 59% | 64% | 66% | 59% | 58% | 66% | 18.0 |

Na arena, as classes de técnica ficaram quase todas entre 35 e 65%. Seguem fora: Furioso (96% no S) e Espadachim (90%) por cima, e Cozinheiro de Batalha (8%), Desperto (22%) e Sombra (17% a 30% do B ao S) por baixo. A fase 3 ajusta os números dessas classes.

## Fase 3: ajuste fino

Mudanças (detalhe em `docs/regras.md`, "Ajuste fino do balanceamento"): técnicas sem Via com atributo mental, Olho na Brecha do Sombra, Golpe Temperado do Cozinheiro, marco do nível 9 do Espadachim e do Furioso trocado por perícia, e Fúria pelo SRD (dura a luta, 2 a 6 usos por descanso longo).

Vitória no rank S, antes e depois:

| Classe | Arena antes | Arena depois | Motor antes | Motor depois |
|---|---|---|---|---|
| sombra | 30% | 43% | 0% | 50% |
| cozinheiro_de_batalha | 8% | 50% | 0% | 7% |
| desperto | 22% | 25% | 0% | 30% |
| idolo | 37% | 43% | 17% | 60% |
| espadachim | 90% | 81% | 100% | 93% |
| furioso | 96% | 95% | 100% | 100% |
| sentinela | 61% | 71% | 43% | 57% |
| grimorista | 38% | 28% | 43% | 43% |
| exorcista | 38% | 30% | 10% | 10% |

A régua mede uma luta só, então a Fúria pelo SRD não aparece nela: o efeito é ao longo das lutas de uma missão. Ficam para depois: Furioso e Espadachim ainda acima de 65% na arena, Sentinela em 71%, Exorcista com 10% no motor no S, e o Cozinheiro no S, que não morre no motor mas bate no limite de 15 rodadas com 37% da vida.

## Fase 4: todas as classes na faixa

Mudanças em `docs/regras.md` ("Fase 4 do balanceamento"). Busca automática dos marcos e números por classe e rank, depois simplificada em regras do motor, e uma segunda rodada para o que tinha ficado de fora (Furioso no C, Espadachim no A, Exorcista no C).

Arena (vitória contra as outras 14 classes, meta 35% a 65%):

| Classe | E | D | C | B | A | S |
|---|---|---|---|---|---|---|
| espadachim | 47% | 47% | 48% | 37% | 65% | 48% |
| furioso | 43% | 46% | 62% | 50% | 45% | 45% |
| punho_de_aura | 49% | 44% | 39% | 45% | 49% | 57% |
| sombra | 53% | 57% | 39% | 42% | 52% | 55% |
| cacador | 50% | 46% | 50% | 39% | 38% | 51% |
| sentinela | 59% | 57% | 52% | 46% | 40% | 56% |
| exorcista | 49% | 48% | 49% | 53% | 59% | 47% |
| grimorista | 48% | 46% | 52% | 50% | 45% | 38% |
| alquimista | 58% | 60% | 62% | 62% | 62% | 57% |
| desperto | 49% | 53% | 51% | 56% | 53% | 42% |
| invocador | 47% | 48% | 45% | 50% | 48% | 42% |
| devoto | 50% | 52% | 53% | 58% | 56% | 46% |
| idolo | 55% | 53% | 55% | 61% | 55% | 51% |
| cozinheiro_de_batalha | 43% | 40% | 44% | 46% | 54% | 63% |
| artifice | 58% | 59% | 50% | 45% | 39% | 58% |

Todas as 90 combinações de classe e rank dentro da faixa (antes 24 fora). Entre as raças, ficam fora o Rochoso no A (71%) e no S (67%) e o Oni no E (66%), como antes desta fase: o teste de raça é um espelho de Espadachim contra Espadachim humano, e a Robustez do Rochoso (+1 PV por nível, SRD) pesa muito nesse espelho.

**Plano de 15/12, item 7:** a Robustez do Rochoso passou a valer só até o nível 10 e o teste de raça passou a 640 lutas por célula (antes 160). Com isso, o Rochoso fica em 62% no A e no S, e o Oni em 62% no E, sem mudar a regra dele: com 160 lutas o erro de amostra passava de 4 pontos, e os 66% eram efeito da semente (a média de 8 sementes dava 63%). Todas as raças ficam entre 45% e 62% em todos os ranks.

Missões no rank S (vitória contra o inimigo típico): todas as classes 60% ou mais (antes de 7% a 100%). O Furioso segue em 100% porque a régua mede uma luta só; os usos da Fúria limitam ele ao longo da missão.
