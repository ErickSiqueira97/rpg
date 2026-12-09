# Campanha em grupo

Mesa de **2 a 6 heróis** na mesma história, para jogar junto na call do Discord.

## Como funciona

| Etapa | O que acontece |
| --- | --- |
| Abrir a mesa | O anfitrião escolhe a história e o personagem e convida pelo nome de jogador (aba **Campanha**). Convite vale 48 h. |
| Aceitar | O convidado escolhe o personagem. O anfitrião pode convidar mais gente até começar. |
| Começar | Com pelo menos 2 jogadores, o anfitrião começa. O mestre narra a chegada do grupo. |
| Rodada | Cada um escreve a ação e marca **Pronto**. Dá para desmarcar e mudar até todos ficarem prontos. |
| Narração | Quando o último fica pronto, o motor resolve a ação de cada herói, na ordem dos assentos, com as rolagens de cada um, e o mestre narra a rodada inteira. O anfitrião pode **Narrar agora** só com quem está pronto. |
| Dados | Cada rolagem aparece com a mesa e o dado **de quem rolou** (cosméticos da conta dele). |
| Fim | Com os marcos cumpridos, cada herói recebe 300 XP e a recompensa de missão (Runas e Diamantes). Se todos caírem, a campanha termina. |

## Regras

- **Histórias exclusivas** do modo: `app/grupo_historias.py` registra todas (a primeira é *O naufrágio do Corvo-Marinho*); as da Fase C5 têm um módulo cada (`app/grupo_<nome>.py`). Não aparecem nas aventuras solo nem na saga.
- **Cota:** cada ação pronta gasta 1 turno de quem a enviou. Desmarcar o pronto, sair da mesa ou uma rodada que falha devolvem o turno.
- **Mundo:** o lugar, os NPCs, os inimigos e os marcos são do grupo; vida, energia, condições e mochila são de cada herói (`mundo.grupo.herois`). O inimigo final cresce com o tamanho do grupo (vida × (heróis + 1) / 2). Um chefe invocador chama um reforço por rodada (`AtoGrupo.invocado` diz qual; sem isso, o Eco do sino).
- **Narrador:** o mesmo de todos os planos, com o prompt do jogo e uma nota de mesa em grupo.
- **Atualização:** a tela consulta a mesa a cada 3 s enquanto está aberta (sem SSE).

## Histórias

| Campanha | Rank | Nível | Noites | Chefe final | Recompensa |
| --- | --- | --- | --- | --- | --- |
| O naufrágio do Corvo-Marinho | E | 1 | 1 | Caranguejo-Rei | Runas e Diamantes |
| A Grande Contenção | D | 3 | 3 | Belmiro, o Pastor de Cinzas (chama um Eco por rodada) | Sino de Bolso |
| O Leilão da Casa Ponteiro | C | 6 | 2 | Duplo do Barão Ponteiro (dá corda a um guarda por rodada) | Máscara de Lance |
| A Caçada do Cervo de Vidro | B | 9 | 2 | Ossian Verniz, o Mercador Desbotado (chama um caçador de aluguel por rodada) | Apito de Vidro |
| O Cerco do Bastião Cinzento | A | 13 | 3 | Alferes Queimado (levanta um soldado de cinza por rodada) | Flâmula do Bastião |

### O Leilão da Casa Ponteiro (Fase C5)

Golpe em grupo num baile de máscaras do Metrônomo (`app/grupo_leilao.py`). Fontes misturadas (só esqueleto): o golpe planejado em que cada um tem um papel e o plano dá errado no meio; e o baile de máscaras com um impostor no lugar do anfitrião.

- **Noite I, O lance da meia-noite (nível 6):** frentes Salão dos Lances, Galeria das Máscaras, Cofre de Engrenagens e Telhado das Polias. O mordomo de luvas brancas montou um duplo de corda do barão (NPC com segredo e pistas). Chefe: Autômato dos Lances, no cofre. Decisão: destino da Corda-Mestra.
- **Noite II, A décima terceira badalada (nível 7):** frentes Portão de Latão, Praça do Pêndulo, Galerias de Vapor e Torre do Relógio Mestre. O Duplo do Barão dá corda a um guarda por rodada até cair. Decisão: destino do duplo de corda.
- **Recompensa:** Máscara de Lance (rara, só de história).

### A Caçada do Cervo de Vidro (Fase C5)

Caçada nas colinas pintadas da Aquarela (`app/grupo_cacada.py`). Fontes misturadas (só esqueleto): a caçada a um monstro grande, com rastreio e o grupo dividido pelo terreno; e a caçada ao espírito da floresta, cuja cabeça vale ouro para quem explora a terra e cuja morte espalha a ruína.

- **Noite I, O rastro de tinta (nível 9):** frentes Bosque Borrado, Rio de Tinta, Ruínas do Ateliê e Clareira Branca. A guia Benedita Carvão trabalha para o mercador de cores (NPC com segredo e pistas). Chefe: Loba de Aguada, na clareira. Decisão: destino do filhote de vidro.
- **Noite II, O mercador desbotado (nível 10):** frentes Colina das Redes, Rio de Tinta, Ateliê em Ruínas e Vale do Cervo. Ossian Verniz, o Mercador Desbotado, chama um caçador de aluguel por rodada até cair. Decisão: destino do Cervo de Vidro.
- **Recompensa:** Apito de Vidro (raro, só de história).

### O Cerco do Bastião Cinzento (Fase C5)

Defesa de um forte na borda do Cinzário (`app/grupo_bastiao.py`). Fontes misturadas (só esqueleto): a defesa de uma fortaleza em menor número até o socorro do amanhecer, com uma fraqueza no muro vendida por alguém de dentro; e o bando de defensores que uma aldeia pobre junta, cada um com um motivo para ficar.

- **Noite I, Os que ficaram (nível 13):** frentes Muralha Norte, Portão do Bastião, Aldeia de Pedra Cinza e Cisterna Velha. O ferreiro vendeu o mapa da cisterna em troca da filha (NPC com segredo e pistas). Chefe: Batedor de Cinza, na cisterna. Decisão: destino do mapa da cisterna.
- **Noite II, A brecha (nível 13):** as mesmas frentes, com escaladores na muralha e na cisterna. Chefe: Aríete Vivo, no portão. Decisão: destino dos prisioneiros da horda.
- **Noite III, Até o amanhecer (nível 14):** frentes Muralha, Portão, Aldeia e Pátio do Estandarte. O Alferes Queimado levanta um soldado de cinza por rodada até cair. Decisão: destino do estandarte da horda.
- **Recompensa:** Flâmula do Bastião (épica, só de história).

## Discord

O botão **Entrar na call no Discord** abre o convite do servidor do jogo, configurado em `DISCORD_URL` no Easypanel. Sem a variável, o botão não aparece.

## Código

- `app/grupo.py`: serviço, tabelas (`grupos`, `grupo_membros`, `grupo_acoes`, `grupo_mensagens`) e rotas `/api/grupos/*`.
- `static/grupo.js`: aba Campanha e a mesa ao vivo (`#grupo-mesa`).
- `tests/test_grupo.py`.
