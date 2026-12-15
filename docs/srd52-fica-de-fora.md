# SRD 5.2.1: o que fica de fora por enquanto

Reserva do filtro de 15/12/2026 (`data/srd52/filtro.json`, status `fora`). Nada daqui entra no jogo agora. Fica guardado para rever no futuro: para trazer qualquer item de volta, o Erick pede, e ele passa a ser tratado como `adaptado`, com o motivo atualizado no `filtro.json` no mesmo PR.

## Direção futura: depois do nível 20

Pedido do Erick (15/12/2026): esta lista não é descarte. Ela vai ser pensada para entrar no futuro, numa progressão
depois do nível 20 (os monstros acima do ND 20, as magias acima do círculo 5, os itens que passam do teto e as
características que dependem de regras que o jogo ainda não tem). Nada disso se implanta agora: o teto continua
nível 20 e círculo 5, e o desenho dessa fase vai ser um plano próprio, aprovado pelo Erick antes de codar.

O texto de cada registro está no catálogo (`app/srd.py`, `buscar(tipo, index)`). Os nomes em português são os da tradução comunitária e são provisórios.

| Tipo | Fica de fora |
| --- | --- |
| Itens mágicos | 23 |
| Equipamento | 3 |
| Monstros | 12 |
| Magias | 47 |
| Características de classe | 6 |
| Tabelas de nível | 287 |
| Tendências | 10 |
| Idiomas | 19 |
| Escolas de magia | 8 |
| **Total** | **415** |

## Itens mágicos (23)

- Depende dos planos do D&D; o Multiverso tem mundos próprios. Amuleto dos Planos (Muito raro) `amulet-of-the-planes`; Portal Cúbico (Lendário) `cubic-gate`; Óleo de Forma Etérea (Raro) `oil-of-etherealness`; Armadura de Placas da Forma Etérea (Lendário) `plate-armor-of-etherealness`; Poço dos Muitos Mundos (Lendário) `well-of-many-worlds`.
- Talismã do Bem Puro (Lendário) `talisman-of-pure-good`: Fala de bem e mal; a tendência ficou de fora.
- Talismã do Mal Supremo (Lendário) `talisman-of-ultimate-evil`: Fala de bem e mal; a tendência ficou de fora.
- Ferraduras do Zéfiro (Muito raro) `horseshoes-of-a-zephyr`: Ferradura para montaria; montaria ficou de fora.
- Ferraduras da Velocidade (Raro) `horseshoes-of-speed`: Ferradura para montaria; montaria ficou de fora.
- Esfera da Aniquilação (Lendário) `sphere-of-annihilation`: Apaga o que toca sem salvaguarda; passa do teto do jogo e quebraria o balanceamento.
- Orbe do Dragão (Artefato) `dragon-orb`: Artefato que controla dragões; passa do teto do jogo e quebraria o balanceamento.
- Baralho Misterioso (Lendário) `mysterious-deck`: Cartas com efeitos enormes (desejos, perder tudo); passa do teto do jogo e quebraria o balanceamento.
- Talismã da Esfera (Lendário) `talisman-of-the-sphere`: Controla a esfera que apaga tudo; passa do teto do jogo e quebraria o balanceamento.
- Manual dos Golems (Muito raro) `manual-of-golems`: Fabrica um golem em dias de trabalho; o tempo entre aventuras (downtime) ficou de fora.
- Conta de Nutrição (Comum) `bead-of-nourishment`: Fome e sede ficaram de fora das regras.
- Vela de Invocação (Muito raro) `candle-of-invocation`: Ligada a deuses e tendência, que ficaram de fora.
- Elmo de Compreender Idiomas (Incomum) `helm-of-comprehending-languages`: O jogo não usa idiomas como barreira.
- Espelho de Aprisionar Vidas (Muito raro) `mirror-of-life-trapping`: Prende criaturas para sempre; o chefe tem de ser vencido no motor.
- Poção de Longevidade (Muito raro) `potion-of-longevity`: Rejuvenesce; a idade não pesa nas regras do jogo.
- Elmo do Teletransporte (Raro) `helm-of-teleportation`: Teleporte de longa distância; pula a viagem e o mapa da saga.
- Bastão da Ressurreição (Lendário) `rod-of-resurrection`: Traz mortos de volta; a morte nas sagas tem o Julgamento.
- Anel dos Três Desejos (Lendário) `ring-of-three-wishes`: Três desejos; passa do teto do jogo e quebraria o balanceamento.
- Aparato do Caranguejo (Lendário) `apparatus-of-the-crab`: Veículo submarino; combate submerso e veículos ficaram de fora.

## Equipamento (3)

- Rações `rations`: Fome e sede ficaram de fora das regras.
- Odre `waterskin`: Fome e sede ficaram de fora das regras.
- Lança de Montaria `lance`: Arma para montaria; combate montado ficou de fora.

## Monstros (12)

- Desafio 21, acima do teto do jogo (nível 20, rank S); só voltaria como chefe de saga em grupo, com os números refeitos. Dragão Negro Ancião (ND 21) `ancient-black-dragon`; Dragão de Cobre Ancião (ND 21) `ancient-copper-dragon`; Lich (ND 21) `lich`; Solar (ND 21) `solar`.
- Desafio 23, acima do teto do jogo (nível 20, rank S); só voltaria como chefe de saga em grupo, com os números refeitos. Dragão Azul Ancião (ND 23) `ancient-blue-dragon`; Kraken (ND 23) `kraken`; Dragão de Prata Ancião (ND 23) `ancient-silver-dragon`.
- Dragão de Bronze Ancião (ND 22) `ancient-bronze-dragon`: Desafio 22, acima do teto do jogo (nível 20, rank S); só voltaria como chefe de saga em grupo, com os números refeitos.
- Dragão Verde Ancião (ND 22) `ancient-green-dragon`: Desafio 22, acima do teto do jogo (nível 20, rank S); só voltaria como chefe de saga em grupo, com os números refeitos.
- Dragão de Ouro Ancião (ND 24) `ancient-gold-dragon`: Desafio 24, acima do teto do jogo (nível 20, rank S); só voltaria como chefe de saga em grupo, com os números refeitos.
- Dragão Vermelho Ancião (ND 24) `ancient-red-dragon`: Desafio 24, acima do teto do jogo (nível 20, rank S); só voltaria como chefe de saga em grupo, com os números refeitos.
- Tarrasque (ND 30) `tarrasque`: Desafio 30, acima do teto do jogo (nível 20, rank S); só voltaria como chefe de saga em grupo, com os números refeitos.

## Magias (47)

- Depende dos planos do D&D; o Multiverso tem mundos próprios e a viagem entre eles é da história. Projeção Astral (nível 9) `astral-projection`; Semiplano (nível 8) `demiplane`; Forma Etérea (nível 7) `etherealness`; Portal (nível 9) `gate`; Aliado Planar (nível 6) `planar-ally`; Viagem Planar (nível 7) `plane-shift`.
- Passa do teto do jogo (círculo 5, nível 20) e quebraria o balanceamento. Muralha Prismática (nível 9) `prismatic-wall`; Alterar Forma (nível 9) `shapechange`; Tempestade da Vingança (nível 9) `storm-of-vengeance`; Parar o Tempo (nível 9) `time-stop`; Metamorfose Verdadeira (nível 9) `true-polymorph`; Encarnação Fantasmagórica (nível 9) `weird`.
- Pula a viagem e o mapa da saga de uma vez; a viagem do jogo tem regra própria. Teletransporte (nível 7) `teleport`; Teletransporte por Árvores (nível 6) `transport-via-plants`; Caminhar no Vento (nível 6) `wind-walk`; Palavra de Recordação (nível 6) `word-of-recall`.
- Traz de volta um morto; a morte nas sagas tem o Julgamento, que uma magia anularia. Reviver os Mortos (nível 5) `raise-dead`; Reencarnação (nível 5) `reincarnate`; Ressurreição (nível 7) `resurrection`; Ressurreição Verdadeira (nível 9) `true-resurrection`.
- Convocar Montaria (nível 2) `find-steed`: Montaria e combate montado ficaram de fora das regras (só se uma saga pedir).
- Montaria Fantasmagórica (nível 3) `phantom-steed`: Montaria e combate montado ficaram de fora das regras (só se uma saga pedir).
- Compreender Idiomas (nível 1) `comprehend-languages`: O jogo não usa idiomas como barreira; o narrador já entende todo mundo, então a magia não teria o que fazer.
- Idiomas (nível 3) `tongues`: O jogo não usa idiomas como barreira; o narrador já entende todo mundo, então a magia não teria o que fazer.
- Chuva de Meteoros (nível 9) `meteor-swarm`: 40d6 em quatro áreas; o jogo já tem o Selo do Sol Nascente no círculo 5. Passa do teto do jogo (círculo 5, nível 20) e quebraria o balanceamento.
- Globo de Invulnerabilidade (nível 6) `globe-of-invulnerability`: Anularia todas as técnicas até o círculo 5, que é o teto do jogo.
- Antipatia/Simpatia (nível 8) `antipathy-sympathy`: Atrai ou afasta tipos de criatura de um lugar por dias; não tem uso no ritmo de missões.
- Repouso Tranquilo (nível 2) `gentle-repose`: Conserva um corpo para ressurreição; a ressurreição fica de fora.
- Clone (nível 8) `clone`: Cria um corpo reserva do herói; anula a morte e bagunça a progressão.
- Simulacro (nível 7) `simulacrum`: Cria uma cópia do herói; bagunça a progressão e o inventário.
- Cura Completa em Massa (nível 9) `mass-heal`: Cura até 700 PV; a Cura em Massa (nível 5) já faz o papel. Passa do teto do jogo (círculo 5, nível 20) e quebraria o balanceamento.
- Palavra de Poder: Curar (nível 9) `power-word-heal`: Cura total sem rolar; passa do teto do jogo (círculo 5, nível 20) e quebraria o balanceamento.
- Contato Extraplanar (nível 5) `contact-other-plane`: Depende dos planos do D&D; o Multiverso tem mundos próprios e a viagem entre eles é da história. Divinação e Comunhão já cobrem o papel de perguntar.
- Âncora Planar (nível 5) `planar-binding`: Depende dos planos do D&D; o Multiverso tem mundos próprios e a viagem entre eles é da história. Prende um servo por até um ano.
- Círculo de Teletransporte (nível 5) `teleportation-circle`: Depende dos planos do D&D; o Multiverso tem mundos próprios e a viagem entre eles é da história. Pula a viagem e o mapa da saga de uma vez; a viagem do jogo tem regra própria.
- Isolamento (nível 7) `sequester`: Esconde alguém em sono sem fim; não tem uso no ritmo de missões.
- Desejo (nível 9) `wish`: Faz qualquer coisa; passa do teto do jogo (círculo 5, nível 20) e quebraria o balanceamento.
- Criar Alimentos (nível 3) `create-food-and-water`: Fome e sede ficaram de fora das regras; a magia não teria uso.
- Contingência (nível 6) `contingency`: Guarda uma técnica para disparar sozinha; o jogo resolve uma ação por mensagem e não tem gatilho guardado.
- Mansão Magnífica (nível 7) `magnificent-mansion`: Mansão fora do mundo; o jogo já tem a Casa do herói.
- Palavra de Poder Matar (nível 9) `power-word-kill`: Mata sem teste; passa do teto do jogo (círculo 5, nível 20) e quebraria o balanceamento.
- Controlar o Clima (nível 8) `control-weather`: Muda o clima de uma região por horas; o mundo e o clima são da história.
- Miragem (nível 7) `mirage-arcane`: Muda o terreno por dias; mexe no mapa de um jeito que o motor não acompanha.
- Loquacidade (nível 8) `glibness`: Mínimo 15 nos testes de Essência; quebra os testes sociais e o chefe, que só se convence com 20 natural.
- Recipiente Arcano (nível 6) `magic-jar`: O herói sai do corpo e possui outra criatura; quebra a ficha e o controle do personagem.
- Aprisionamento (nível 9) `imprisonment`: Prende para sempre; o chefe sempre tem de aparecer e ser vencido no motor.
- Sexto Sentido (nível 9) `foresight`: Vantagem em tudo por 8 horas; passa do teto do jogo (círculo 5, nível 20) e quebraria o balanceamento.

## Características de classe (6)

- Druídico `druid-druidic`: Idioma secreto; o jogo não usa idiomas.
- Gíria de Ladrão `rogue-thieves-cant`: Idioma secreto; o jogo não usa idiomas.
- Intervenção Divina Maior `cleric-greater-divine-intervention`: Concede um desejo; passa do teto do jogo.
- Contatar Patrono `warlock-contact-patron`: Fala com o patrono por Contatar Outro Plano; depende dos planos do D&D.
- Montaria Fiel `paladin-faithful-steed`: Montaria ficou de fora das regras.
- Intervenção Divina `cleric-divine-intervention`: Pede um milagre a um deus e lança qualquer magia; deuses ficaram de fora e o pedido livre quebra o teto.

## Tabelas de nível (287)

- Todas as 287 tabelas de nível das 12 classes. Tabela de nível da classe do D&D; o jogo tem a sua (PE, técnicas por círculo, marcos nos níveis 5 e 11). O bônus de proficiência já entrou.

## Tendências (10)

- Tendência ficou de fora das regras do jogo. Leal e Bom `lawful-good`; Neutro e Bom `neutral-good`; Caótico e Bom `chaotic-good`; Leal e Neutro `lawful-neutral`; Neutro `neutral`; Caótico e Neutro `chaotic-neutral`; Leal e Mau `lawful-evil`; Neutro e Mau `neutral-evil`; Caótico e Mau `chaotic-evil`; Imparcial `unaligned`.

## Idiomas (19)

- O jogo não usa idiomas como barreira; o narrador já entende todo mundo. Comum `common`; Língua de Sinais Comum `common-sign-language`; Dracônico `draconic`; Anão `dwarvish`; Élfico `elvish`; Gigante `giant`; Gnômico `gnomish`; Goblin `goblin`; Halfling `halfling`; Orc `orc`; Abissal `abyssal`; Celestial `celestial`; Dialeto Subterrâneo `deep-speech`; Druídico `druidic`; Infernal `infernal`; Primordial `primordial`; Silvestre `sylvan`; Gíria de Ladrão `thieves-cant`; Subcomum `undercommon`.

## Escolas de magia (8)

- O jogo agrupa as técnicas por Via, não por escola de magia. Abjuração `abjuration`; Conjuração `conjuration`; Adivinhação `divination`; Encantamento `enchantment`; Evocação `evocation`; Ilusão `illusion`; Necromancia `necromancy`; Transmutação `transmutation`.

Fonte: This work includes material from the System Reference Document 5.2.1 (“SRD 5.2.1”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
