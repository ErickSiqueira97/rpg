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

- **Histórias exclusivas** do modo: `app/grupo_historias.py` (a primeira é *O naufrágio do Corvo-Marinho*). Não aparecem nas aventuras solo nem na saga.
- **Cota:** cada ação pronta gasta 1 turno de quem a enviou. Desmarcar o pronto, sair da mesa ou uma rodada que falha devolvem o turno.
- **Mundo:** o lugar, os NPCs, os inimigos e os marcos são do grupo; vida, energia, condições e mochila são de cada herói (`mundo.grupo.herois`). O inimigo final cresce com o tamanho do grupo.
- **Narrador:** o mesmo de todos os planos, com o prompt do jogo e uma nota de mesa em grupo.
- **Atualização:** a tela consulta a mesa a cada 3 s enquanto está aberta (sem SSE).

## Discord

O botão **Entrar na call no Discord** abre o convite do servidor do jogo, configurado em `DISCORD_URL` no Easypanel. Sem a variável, o botão não aparece.

## Código

- `app/grupo.py`: serviço, tabelas (`grupos`, `grupo_membros`, `grupo_acoes`, `grupo_mensagens`) e rotas `/api/grupos/*`.
- `static/grupo.js`: aba Campanha e a mesa ao vivo (`#grupo-mesa`).
- `tests/test_grupo.py`.
