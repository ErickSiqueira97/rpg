# Balanceamento pelo motor das missões (fase 1)

A régua antiga (`scripts/balanceamento.py`) mede a luta rápida da arena, onde todos só atacam com a arma. Esta régua (`scripts/balanceamento_motor.py`) mede o jogo das missões: a ficha padrão de cada classe luta pelo `resolve_action` com Via, técnicas, PE, kit do arquétipo e marcos de classe contra o inimigo padrão de cada rank. Ela não muda nada do jogo; o CI só mostra o resultado no resumo.

Números de 13/12/2026, 30 lutas por célula, sementes fixas.

## Como ler

- **Ficha padrão:** humano, no nível típico do rank (E 1, D 3, C 6, B 9, A 13, S 18), distribuição 16, 14, 14, 12, 12, 10 no atributo da classe, no da Via e no Vigor, melhorias de atributo no atributo da classe. Sem arma, armadura nem item mágico.
- **Inimigo padrão:** a mediana das criaturas do rank no bestiário, sem resistências.
- **Ação:** a de maior dano esperado entre a arma e as técnicas que o PE paga; com menos de 35% da vida, cura se puder.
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
| furioso | 93% · 1.9 · 93% | 93% · 4.8 · 60% | 100% · 3.7 · 75% | 100% · 5.4 · 50% | 73% · 6.7 · 34% | 57% · 8.4 · 24% |
| punho_de_aura | 93% · 1.4 · 90% | 83% · 3.7 · 64% | 97% · 4.2 · 60% | 87% · 5.6 · 30% | 60% · 7.2 · 26% | 57% · 8.2 · 19% |
| sombra | 100% · 1.7 · 93% | 93% · 3.4 · 78% | 100% · 5.4 · 59% | 87% · 9 · 48% | 33% · 11.5 · 42% | 0% · — · 0% |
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
- rank E: furioso vence 93% em 1.9 rodadas (mediana 1.4)
- rank E: cacador vence 100% em 1.8 rodadas (mediana 1.4)
- rank E: sentinela vence 93% em 2.0 rodadas (mediana 1.4)
- rank E: idolo vence 97% em 1.8 rodadas (mediana 1.4)
- rank D: furioso vence 93% em 4.8 rodadas (mediana 3.7)
- rank D: cacador vence 90% em 5.1 rodadas (mediana 3.7)
- rank D: sentinela vence 93% em 5.9 rodadas (mediana 3.7)
- rank C: sombra vence 100% em 5.4 rodadas (mediana 4.2)
- rank C: grimorista vence 100% em 3.0 rodadas (mediana 4.2)
- rank C: alquimista vence 97% em 6.4 rodadas (mediana 4.2)
- rank C: devoto vence 100% em 5.8 rodadas (mediana 4.2)
- rank C: cozinheiro_de_batalha vence 93% em 8.4 rodadas (mediana 4.2)
- rank C: artifice vence 67% em 6.8 rodadas (mediana 4.2)
- rank B: sombra vence 87% em 9 rodadas (mediana 4.9)
- rank B: grimorista vence 90% em 3.6 rodadas (mediana 4.9)
- rank B: cozinheiro_de_batalha vence 73% em 11.8 rodadas (mediana 4.9)
- rank A: espadachim vence 100% em 4.7 rodadas (mediana 6.550000000000001)
- rank A: sombra vence 33% em 11.5 rodadas (mediana 6.550000000000001)
- rank A: sentinela vence 60% em 9 rodadas (mediana 6.550000000000001)
- rank A: exorcista vence 20% em 5 rodadas (mediana 6.550000000000001)
- rank A: alquimista vence 83% em 8.8 rodadas (mediana 6.550000000000001)
- rank A: desperto vence 20% em 5.2 rodadas (mediana 6.550000000000001)
- rank A: idolo vence 20% em 6.2 rodadas (mediana 6.550000000000001)
- rank A: cozinheiro_de_batalha vence 0% em None rodadas (mediana 6.550000000000001)
- rank S: sombra vence 0% em None rodadas (mediana 7.85)
- rank S: sentinela vence 43% em 10.5 rodadas (mediana 7.85)
- rank S: exorcista vence 10% em 6 rodadas (mediana 7.85)
- rank S: desperto vence 0% em None rodadas (mediana 7.85)
- rank S: invocador vence 30% em 7 rodadas (mediana 7.85)
- rank S: devoto vence 70% em 10.7 rodadas (mediana 7.85)
- rank S: idolo vence 17% em 7.2 rodadas (mediana 7.85)
- rank S: cozinheiro_de_batalha vence 0% em None rodadas (mediana 7.85)

## O que a régua mostra

1. **Fim de jogo:** todo mundo perde mais no S, porque a ficha padrão não tem item nenhum e o inimigo padrão S tem 150 PV e CA 20. O que vale é a comparação entre as classes, não o número absoluto.
2. **Mais fortes no A e no S:** Espadachim, Devoto e Alquimista. Os dois últimos se curam; o Espadachim já ataca 3 vezes por rodada no nível 18.
3. **Mais fracas no A e no S:** Cozinheiro de Batalha e Sombra (0% no S, perdem por tempo: o dano não acompanha a vida do inimigo), Desperto (0% no S), Ídolo e Exorcista (10 a 20%).
4. **A régua da arena errava o sentido:** nela o Grimorista vence 4% no S; aqui vence 43%, e o Sentinela cai de 82% para 43%.

## Limites desta régua

- A luta é um contra um. Área, controle e condições pesam menos do que numa missão com vários inimigos.
- O Sombra não se esconde antes de atacar, então o golpe oculto quase não entra. A fase 2 tem que tratar disso, na régua e na arena.
- Desperto e Ídolo não têm arquétipo no catálogo e lutam com as técnicas de Energia.
