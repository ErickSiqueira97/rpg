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

## Rank da Guilda e heróis antigos

- **Herói criado na Guilda** (ficha com `guilda.criadoNaGuilda`, todo herói criado depois que a Prova entrou no jogo, PR #63 em 08/12): precisa do rank mínimo da campanha. Sem rank, todas as campanhas ficam travadas até a Prova da Guilda.
- **Herói antigo** (sem `criadoNaGuilda`, criado antes de 08/12): não perde o acesso que já tinha. Sagas, missões e campanhas seguem liberadas, e só os contratos da Guilda pedem rank. É por isso que, no reteste de 10/12, o herói de 04/12 via as 12 campanhas liberadas e conseguiu abrir a sala: a regra funcionou como foi escrita. A tela agora mostra o mesmo, porque lê o resumo do servidor.
- **Quem decide:** `app/guilda.acesso` (servidor). Ao abrir, aceitar ou entrar numa sala, ele recusa com `409 rank_insuficiente` e uma frase como "Esta campanha pede rank E da Guilda do Arremate, e você ainda não tem rank. Falta: fazer a Prova da Guilda.". Cada herói de `GET /api/personagens` traz `guilda: { rank, semRank, criadoNaGuilda, heroiAntigo }` (`app/guilda.resumo`), e a Campanha trava os cartões por ele, com a mesma conta (`rpgCarrossel.acessoRank`).
- **Na tela:** o cartão travado mostra o cadeado e "Rank X exigido", sem "Abrir sala". Sem rank, um aviso único no topo diz "Faça a Prova da Guilda para liberar N campanhas", com "Ir à Prova".

## Histórias

| Campanha | Rank | Nível | Noites | Chefe final | Recompensa |
| --- | --- | --- | --- | --- | --- |
| O naufrágio do Corvo-Marinho | E | 1 | 1 | Caranguejo-Rei | Runas e Diamantes |
| A Grande Contenção | D | 3 | 3 | Belmiro, o Pastor de Cinzas (chama um Eco por rodada) | Sino de Bolso |
| O Leilão da Casa Ponteiro | C | 6 | 2 | Duplo do Barão Ponteiro (dá corda a um guarda por rodada) | Máscara de Lance |
| A Caçada do Cervo de Vidro | B | 9 | 2 | Ossian Verniz, o Mercador Desbotado (chama um caçador de aluguel por rodada) | Apito de Vidro |
| O Cerco do Bastião Cinzento | A | 13 | 3 | Alferes Queimado (levanta um soldado de cinza por rodada) | Flâmula do Bastião |
| O Resgate da Ré | D | 4 | 2 | Juiz-Mor Salústio Pena (chama um meirinho por rodada) | Martelo Absolvido |
| A Escadaria das Doze Horas | S | 17 | 2 | Senhora da Última Hora (chama um eco de guardião por rodada) | Ponteiro da Meia-Noite |
| A Caravana do Sono Lento | B | 10 | 2 | Senhora do Sono Fundo (chama um sonâmbulo por rodada) | Cobertor do Despertar |
| A Feira que Virou Pedra | C | 7 | 2 | Mão do Sino (faz uma estátua andar por rodada) | Sininho do Sineiro |
| A Serpe Debaixo da Prata | A | 13 | 2 | Serpe de Cinza (solta uma cria de brasa por rodada) | Segundo Livro de Benedita |
| O Viveiro que Apagou o Vale | D | 4 | 2 | Conde Vermelhão (solta uma folha andante por rodada) | Lume do Viveiro |
| As Seis Lentes do Rasgo | S | 17 | 2 | Lapidador Clemente Lúzio (tira um reflexo do vidro por rodada) | Sexta Lente Rachada |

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

### O Resgate da Ré e A Escadaria das Doze Horas (Fase C6)

As duas campanhas da Fase 2 das Referências (`app/grupo_c6.py`), distintas das da Fase C5.

- **O Resgate da Ré (rank D, noites nos níveis 4 e 5):** a invasão do tribunal para salvar uma condenada cujo juiz tramou tudo, misturada com a companheira que se entregou para salvar o grupo. Noite I: frentes Muro dos Escrivães, Arquivo Selado, Pátio das Sentenças e Celas de Baixo; o escrivão copiou os livros de contas do Juiz-Mor (NPC com segredo); chefe, o Carcereiro de Ferro; decisão, destino dos livros de contas. Noite II: frentes Ponte das Correntes, Torre do Sino, Salão do Tribunal e Porta Sem Volta; o Juiz-Mor chama um meirinho por rodada; decisão, destino do Juiz-Mor.
- **A Escadaria das Doze Horas (rank S, noites nos níveis 17 e 18):** as doze casas com um guardião cada até a meia-noite, misturadas com o chefe de raide que muda a cada terço da vida (aqui só na narração; as regras do motor não mudam). Noite I: os seis primeiros patamares; a zeladora sabe quem são os guardiões (NPC com segredo); chefe, o Guardião da Sexta Hora; decisão, destino do guardião. Noite II: os seis últimos; a Senhora da Última Hora chama um eco de guardião por rodada; decisão, destino da escadaria.

### A Caravana do Sono Lento (Fase C10)

Primeira campanha em grupo da Fase C10 (`app/grupo_c10.py`). Fontes misturadas: o veículo cheio de passageiros presos em sonhos, cada herói no próprio sonho até ser chamado pelo nome; e o assalto em camadas de sonho, cada uma mais funda e mais lenta.

- **Noite I, O primeiro sono (nível 10):** frentes Carroça dos Cobertores, Boleia do Cocheiro, Carroça dos Passageiros e Carroça do Fundo. A tecelã costura fios de sono nos cobertores (NPC com segredo). Chefe: o Guardião do Primeiro Sono. Decisão: destino dos cobertores.
- **Noite II, As camadas fundas (nível 11):** frentes Camada da Estrada, Camada da Vila, Camada do Quarto e Tarde Guardada. A Senhora do Sono Fundo chama um sonâmbulo por rodada. Decisão: destino da tarde guardada.
- **Recompensa:** Cobertor do Despertar (raro, só de história).

### A Feira que Virou Pedra (Fase C10)

Segunda campanha em grupo da Fase C10 (`app/grupo_c10.py`). Fontes misturadas: a noite de festa que vira armadilha, com o protetor da cidade preso numa caixa e cada grupo segurando um bairro; e o surto que transforma gente em estátua, com uma criança imune levada através da cidade.

- **Noite I, O sino calado (nível 7):** frentes Rua dos Doces, Torre do Sino, Beco das Lanternas e Praça do Coreto. O doceiro vendeu sem saber o açúcar de pedra (NPC com segredo). Chefe: o Mascarado da Caixa. Decisão: destino da caixa de música.
- **Noite II, A menina que não vira pedra (nível 8):** frentes Ladeira das Estátuas, Ponte dos Lampiões, Mercado Fechado e Botica da Esquina. A Mão do Sino faz uma estátua andar por rodada. Decisão: destino da cura do bairro.
- **Recompensa:** Sininho do Sineiro (raro, só de história).

### A Serpe Debaixo da Prata (Fase C10)

Terceira campanha em grupo da Fase C10 (`app/grupo_c10.py`). Fontes misturadas: a mina que cava fundo demais e acorda o que dorme sobre o tesouro, com a contadora que acha a verdade nos livros; e o punhado de heróis que segura um desfiladeiro estreito enquanto o povo atravessa.

- **Noite I, O veio que respira (nível 13):** frentes Galeria Alta, Poço do Elevador, Sala dos Livros e Veio Cantante. A contadora guarda o segundo livro de contas (NPC com segredo). Chefe: a Guarda de Prata Viva. Decisão: destino do segundo livro.
- **Noite II, O passo das três fogueiras (nível 14):** frentes Boca da Mina, Ponte de Corda, Garganta do Carvoeiro e Ninho da Serpe. A Serpe de Cinza solta uma cria de brasa por rodada. Decisão: destino do Veio Cantante.
- **Recompensa:** Segundo Livro de Benedita (raro, só de história).

### O Viveiro que Apagou o Vale (Fase C10)

Quarta campanha em grupo da Fase C10 (`app/grupo_c10.py`). Fontes misturadas: as criaturas mágicas que fogem do jardim de quem as cuida e precisam ser recolhidas sem machucar; e o nobre estrangeiro que prende um vale numa estação parada por causa de um luto.

- **Noite I, As gaiolas abertas (nível 4):** frentes Viveiro de Vidro, Rua das Tintas, Moinho de Pigmento e Ateliê do Mestre. A aprendiz abriu o viveiro (NPC com segredo). Chefe: o Pavão de Tinta Escura. Decisão: destino das criaturas pintadas.
- **Noite II, O outono que não cai (nível 5):** frentes Bosque Parado, Ponte das Folhas, Estrada do Solar e Salão do Quadro. O Conde Vermelhão solta uma folha andante por rodada. Decisão: destino do quadro do outono.
- **Recompensa:** Lume do Viveiro (raro, só de história).

### As Seis Lentes do Rasgo (Fase C10)

Quinta campanha em grupo da Fase C10 (`app/grupo_c10.py`). Fontes misturadas: o conquistador que quase completa um conjunto de seis peças de poder, com a primeira noite terminando em derrota; e a magia que cobra em memória, com a cidade inteira pagando por um ritual.

- **Noite I, A cidade que paga com lembranças (nível 17):** frentes Muralha de Vidro, Praça do Ritual, Forja da Lembrança e Mirante das Lentes. A conselheira negociou a sexta lente (NPC com segredo). Chefe: o Arauto de Vidro. A noite termina com o Lapidador levando a lente. Decisão: a lembrança que a cidade paga pela Redoma.
- **Noite II, O astrolábio completo (nível 18):** frentes Ponte Partida, Escadaria de Vidro, Sala das Lembranças e Coração do Astrolábio. O Lapidador tira um reflexo do vidro por rodada. Decisão: destino das seis lentes.
- **Recompensa:** Sexta Lente Rachada (raro, só de história).

## Missões solo da Fase C6

Três missões curtas (`app/missoes_c6.py`), no catálogo junto do Farol e do Livro do Sal, com NPC de segredo, chefe que pode ser vencido sem luta e decisão final:

| Missão | Rank | Nível | Fontes (só esqueleto) | Chefe | Decisão |
| --- | --- | --- | --- | --- | --- |
| A urna da velha companhia | D | 4 | A jornada depois do fim, refazendo a rota da vitória; e a viagem para espalhar cinzas com um menino desconfiado | Sentinela de Pedra do Relento | Destino das cinzas de Celeste |
| A família de Rufino Arado | C | 7 | A busca pela filha que revela o que o pai fez; e o guerreiro que largou a espada e recusa a velha companhia | Gaudêncio Ferrete | Destino da família de Rufino |
| A hora que se repete | B | 10 | O mundo que é sonho de uma máquina; e o herói preso na mesma hora, que lembra enquanto os outros esquecem | Ponteiro Desperto | Destino do relógio que sonha |

## Discord

O botão da call vive no saguão da mesa, não na partida nem na lista de Aventuras: fica na linha de convites, ao lado do WhatsApp, para anfitrião e convidado. Com a partida rolando não há botão da call na tela nem no menu ⋯ (cartão 146, decisão do Erick de 24/12; a Info da mesa saiu junto). Fora da mesa, o Discord só aparece na tela de login (régua do Erick, 24/12). O convite vem de `DISCORD_URL` no Easypanel; sem a variável, o saguão fica com o convite fixo do HTML.

## Código

- `app/grupo.py`: serviço, tabelas (`grupos`, `grupo_membros`, `grupo_acoes`, `grupo_mensagens`) e rotas `/api/grupos/*`.
- `static/grupo.js`: aba Campanha e a mesa ao vivo (`#grupo-mesa`).
- `tests/test_grupo.py`.
