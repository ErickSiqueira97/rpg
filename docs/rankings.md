# Painel de Rankings

Plano em 5 fases, um PR por fase. A Fase 0 (motor e API, sem tela) foi aprovada pelo Erick em 13/12/2026.

Lore: o trono está vazio porque a gema que o coroava se partiu no Rasgo, e os pedaços se espalharam pelas mesas do multiverso. Os pontos da liga são esses pedaços, os **Fragmentos**. Quem junta Fragmentos sobe de liga; quem chega ao top 10 senta no **Trono Vazio**.

## Onde está no código

- `app/engine/liga.py`: a conta pura (sem banco, sem sorteio, o "agora" vem de fora).
- `app/liga.py`: temporadas, estado de cada jogador, histórico e o modo ranqueado da mesa em grupo.
- `app/rankings.py`: os 6 rankings, recortes, foto do dia, perfil público e as rotas `/api/rankings/...`.
- `app/grupo.py`: a coluna `grupos.ranqueado`, a rota `POST /api/grupos/{id}/ranqueado` e os ganchos no começo e no fim de cada noite.
- Testes: `tests/test_liga_motor.py`, `tests/test_liga_mesa.py`, `tests/test_rankings_api.py`.

## Ligas e Fragmentos

| Liga | Divisões | Fragmentos por divisão | Acumulado até sair dela |
|---|---|---|---|
| Recruta da Guilda | III, II, I | 2 | 6 |
| Andarilho dos Mundos | III, II, I | 3 | 15 |
| Guardião das Fendas | III, II, I | 3 | 24 |
| Veterano da Guilda | III, II, I | 4 | 36 |
| Mestre de Mesa | III, II, I | 4 | 48 |
| Lendas Vivas | sem divisão | total de Fragmentos de Lenda | — |
| Trono Vazio | as 10 maiores posições da Lendas Vivas com pelo menos 1 Fragmento de Lenda | — | — |

- Vitória +1, derrota −1. Encheu a divisão, sobe na hora e começa com 0. Perdeu com 0, desce de divisão com a barra cheia menos 1.
- Recruta da Guilda: a derrota não tira (e não gasta escudo).
- Chegada protegida: nas 3 primeiras partidas numa liga nova, a derrota com 0 não derruba de liga. Quem cai de liga não ganha essa proteção na de baixo.
- Lendas Vivas: abaixo de 0, volta para Mestre de Mesa I com 3.
- Escudo: 1 a cada 3 partidas seguidas jogadas até o fim, máximo 2, gasto sozinho na derrota que tiraria Fragmento.
- Abandono: −1 sempre (também no Recruta e na chegada), o escudo não protege e a barrinha do próximo escudo volta a 0.
- Mesa encerrada por 30 minutos sem ação: derrota para quem estava sentado.
- Decaimento (só Lendas Vivas): 7 dias sem partida ranqueada tira 1, e mais 1 a cada 7 dias; para em 0.

## Partida ranqueada (mesa em grupo)

- O anfitrião liga o modo no saguão, antes de começar. Sem o modo, nada muda.
- Cada **noite** é uma partida. Noite concluída: vitória. Todos caíram: derrota. Saiu no meio: abandono só para quem saiu.
- Pelo menos 2 jogadores na mesa no começo e no fim da noite; quem fica sozinho não ganha nem perde.
- Contra farm: só ganha Fragmento quem tem herói de rank de Guilda até 1 letra acima do rank da campanha, e a mesma noite da mesma campanha vale 1 vez por dia por jogador.
- O resultado e os Fragmentos são gravados na mesma transação que fecha a noite, uma vez só por jogador e noite.
- Temporada de 8 semanas a partir de `RPG_LIGA_INICIO`; sem a data, a liga não começou. O reinício suave e as recompensas são da Fase 3.

## Os 6 rankings

Uma linha por jogador. Nível e Poder mostram o melhor herói da conta naquele critério; os outros mostram o herói principal (o de maior nível).

| Ranking | Valor | Desempates, em ordem |
|---|---|---|
| Liga Ranqueada (por temporada) | posição na escada | quem chegou primeiro, menos derrotas, mais vitórias, nome |
| Nível e XP | nível | XP total, herói criado antes, nome |
| Poder | Pontos de Aferição da Guilda | nível, pontos de feitos, XP total, nome |
| Conquistas | pontos de honra (Normal 10, Rara 25, Épica 50, Lendária 100) | mais conquistas, quem fez a última antes, nome |
| Bestiário | espécies registradas | mais estudadas, mais vencidas, quem registrou a última antes, nome |
| Duelos | vitórias em duelos entre jogadores | menos derrotas, mais vitórias ranqueadas, nome |

- Recortes: `mundo:<nome>` (Metrônomo, Aquarela, Cinzário, Avesso, Rasgo; o mundo do herói é onde ele concluiu mais conteúdo entre esses 5), `guilda:<E a S>` e `amigos` (os amigos e você).
- As linhas ficam prontas em `ranking_linhas`: as suas são refeitas a cada leitura sua, as de todos quando passam de 10 minutos.
- Variação desde ontem: `ranking_fotos` guarda a posição geral no começo do dia (Brasília). A variação aparece só no recorte geral.
- Quem tem 0 num ranking não aparece na lista, menos a sua própria linha.

## API

- `GET /api/rankings/temporada`: temporada, os 6 rankings, os mundos e os ranks dos recortes.
- `GET /api/rankings/ligas`: o carrossel das 7 ligas (jogadores em cada, Fragmentos por divisão, os nomes do Trono, onde você está).
- `GET /api/rankings/{ranking}?recorte=...&limite=100`: lista ordenada e a sua linha (`eu`, com `euForaDoTopo`).
- `GET /api/rankings/eu`: a sua liga (divisão, "faltam", total, escudos, últimas 5) e a sua posição nos 6.
- `GET /api/rankings/perfil/{nome}`: perfil público. Nunca atributos, itens nem poderes.
- `POST /api/grupos/{id}/ranqueado` com `{"ligado": true|false}`: só o anfitrião, só no saguão.

## Ficou para as próximas fases

- A Ranqueada de duelos que já existe (gemas, Bronze a Mestre, `ranked_seasons`) continua como está até a Fase 4.
