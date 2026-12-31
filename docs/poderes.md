# Poderes, magias, habilidades e itens

Registro único do que vem de `docs/referencias/arquetipos.json` (12 sistemas de poder, 15 magias, 10 habilidades e 12 itens) e do plano em `docs/referencias/prompt-poderes-habilidades-itens.md`.

Situação: **revisão de nomes aprovada pelo usuário em 01/12/2026**. Os nomes propostos abaixo são os oficiais. No catálogo atual já trocados: Onda de Aura → Estrondo de Aura (o pergaminho com o nome antigo continua reconhecido) e o nome do narrador falso.

## Revisão de nomes: menos mar, mais Multiverso

Regras usadas (do plano):

- o nome vem da **origem** do poder (mundo ou fonte), não da primeira cidade;
- no máximo **1 em cada 5** nomes com vocabulário de mar ou litoral (sal, maré, mar, farol, convés, gaivota, porto, cais, onda, náufrago);
- 2 a 4 palavras, uma imagem própria que explique o efeito, sem trocadilho com obra e sem termo proibido;
- o id no código descreve a função (`cura_basica`, `contra_ataque`), então trocar o nome depois não quebra ficha;
- o que é de uma história que já existe fica (Véspera, o Relento, o Corvo-Marinho da campanha, o Livro-Caixa do Mercado de Sal).

Mundos e fontes: **Véspera/Relento** (porto, maré, sal), **Avesso** (inversão, eco, espelho, vazio), **Metrônomo** (tempo, engrenagem, bronze), **Aquarela** (tinta, cor, moldura), **Cinzário** (cinza, brasa, luto, sino), **Rasgo** (fenda, limiar, corredor, porta, mapa que muda), **neutro** (corpo, arma, voto, sangue, nome).

### Sistemas de poder (12)

| Id | Nome atual | Nome proposto | Origem | Por quê |
| --- | --- | --- | --- | --- |
| `folego` | Fôlego | **Fôlego** (fica) | neutro: corpo | Já é o PE e a Via Fôlego Interior. |
| `voto` | Voto | **Voto** (fica) | neutro: voto | Curto e diz o que é. |
| `troca_equivalente` | Forja do Preço | **Forja do Preço** (fica) | neutro | Não é de mar e explica a regra. |
| `pacto` | Pacto do Avesso | **Pacto do Avesso** (fica) | Avesso | A entidade mora no Poço do Avesso. |
| `despertar` | Despertar | **Despertar** (fica) | neutro: sangue | Já existe como forma de classe (Despertar I a III). |
| `linhagem` | Marca de Linhagem | **Marca de Linhagem** (fica) | neutro: sangue | Herança, sem lugar. |
| `arma_de_nome` | Arma de Nome | **Arma de Nome** (fica) | neutro: nome | Diz a regra (a arma aprende o nome). |
| `invocacao` | Eco Invocado | **Eco Invocado** (fica) | Avesso: eco | Liga com a memória ECHO. |
| `afinidade` | Afinidade | **Afinidade** (fica) | neutro | Termo de regra, sem lugar. |
| `territorio` | Território | **Território** (fica) | neutro | Claro em voz alta. |
| `missoes_diarias` | Chamado do Poço | **Chamado do Poço** (fica) | Avesso | O Poço é quem chama. |
| `ritual` | Círculo de Sal | **Rito do Sino** | Cinzário | Ritual lento de luto e memória: proteger, falar com quem está longe, abrir passagem. "Círculo de Giz" já é nome de conjunto de equipamento, por isso não usei. Alternativa: Círculo de Cinza. |

### Magias (15)

| Id | Nome atual | Nome proposto | Origem | Por quê |
| --- | --- | --- | --- | --- |
| `area_fogo` | Brasa do Relento | **Chuva de Brasa** | Cinzário | Fogo em área combina com o Cinzário, não com o porto. Alternativa: manter Brasa do Relento (Relento não conta como mar). |
| `barreira` | Muralha de Névoa | **Escudo de Tinta** | Aquarela | Uma parede pintada no ar no último instante. Alternativa: Muralha de Vidro (Rasgo). |
| `cura_basica` | Sutura de Sal | **Ponto Firme** | neutro | Cura de costura, sem lugar. Alternativa: Costura de Brasa (Cinzário). |
| `teleporte_curto` | Passo do Rasgo | **Passo do Rasgo** (fica) | Rasgo | Já é do Rasgo. |
| `parar_tempo` | Ponteiro Parado | **Ponteiro Parado** (fica) | Metrônomo | O exemplo do plano. |
| `ilusao` | Aquarela Falsa | **Aquarela Falsa** (fica) | Aquarela | Já é da Aquarela. |
| `ordem_mental` | Voz do Farol | **Voz de Bronze** | Metrônomo | A ordem soa como sino de relógio, curta e sem volta. Alternativa: Ordem de Compasso. |
| `eco_dos_mortos` | Pergunta ao Eco | **Pergunta ao Eco** (fica) | Avesso | Liga com a memória ECHO. |
| `raio_linha` | Trovão de Maré | **Faísca de Limiar** | Rasgo | Raio que atravessa a fenda em linha. Alternativa: Relâmpago Avesso. |
| `prender` | Geada de Sal | **Grilhão de Geada** | neutro | Diz o efeito (prende). Alternativa: Compasso Preso (Metrônomo). |
| `invisibilidade` | Manto da Penumbra | **Manto da Penumbra** (fica) | neutro | Não é de mar e explica a regra (só em luz fraca). |
| `adivinhacao` | Leitura das Marés | **Folhear o Amanhã** | Metrônomo | Ler o futuro próximo como página. Alternativa: Leitura do Ponteiro (repete "Ponteiro"). |
| `metamorfose` | Pele Emprestada | **Pele Emprestada** (fica) | neutro | Diz o efeito. |
| `selamento` | Lacre do Avesso | **Lacre do Avesso** (fica) | Avesso | Já é do Avesso. |
| `gravidade` | Peso do Poço | **Peso do Poço** (fica) | Avesso | Já é do Poço. |

### Habilidades (10)

| Id | Nome atual | Nome proposto | Origem | Por quê |
| --- | --- | --- | --- | --- |
| `contra_ataque` | Resposta de Aço | **Resposta de Aço** (fica) | neutro: arma | |
| `golpe_carregado` | Golpe Pleno | **Golpe Pleno** (fica) | neutro: corpo | |
| `ataque_furtivo` | Lâmina na Sombra | **Lâmina na Sombra** (fica) | neutro | |
| `provocar` | Grito do Convés | **Brado de Ferro** | neutro | Papel de tanque, sem navio. Alternativa: Grito de Desafio. |
| `comando` | Ordem de Marcha | **Ordem de Marcha** (fica) | neutro | |
| `combo` | Corrente de Golpes | **Corrente de Golpes** (fica) | neutro | |
| `ler_adversario` | Olho de Mestre | **Olho de Mestre** (fica) | neutro | |
| `fuga` | Pés de Gaivota | **Pés de Corredor** | Rasgo | Quem escapa dos corredores das dungeons. Alternativa: Passo Leve. |
| `labia` | Língua de Mercador | **Língua de Mercador** (fica) | Véspera | Mercado é do porto, e não tem palavra de mar. |
| `deducao` | Fio da Meada | **Fio da Meada** (fica) | neutro | |
| `desfazer` | (novo, criação livre Fase 3) | **Corte que Desfaz** | neutro: arma | Habilidade do Quebra-Encanto; sem mar. |

### Itens (12)

| Id | Nome atual | Nome proposto | Origem | Por quê |
| --- | --- | --- | --- | --- |
| `bussola_corruptora` | Bússola que Mente | **Bússola que Mente** (fica) | neutro | Não é de mar. |
| `reliquias_desejo` | As Sete Marés | **As Sete Portas** | Rasgo | Sete relíquias, cada uma abre um mundo. Alternativa: Os Sete Limiares. |
| `arma_lendaria` | Lâmina do Primeiro Farol | **Lâmina do Primeiro Rasgo** | Rasgo | Forjada quando a primeira fenda abriu. Alternativa: Lâmina sem Era. Se a saga "Os Cacos do Primeiro Farol" for escrita, dá para voltar ao nome antigo dentro dela. |
| `bolsa_funda` | Saco do Contador | **Saco do Contador** (fica) | neutro | |
| `pocao_relento` | Água do Relento | **Água do Relento** (fica) + variações **Tônico de Tinta** (remove condição, Aquarela) e **Elixir de Bronze** (recupera PE, Metrônomo) | Véspera e por mundo | O Relento é lugar; as variações espalham os mundos. |
| `mapa_vivo` | Carta que Respira | **Carta que Respira** (fica) | Rasgo | Mapa que muda é do Rasgo. |
| `disfarce` | Máscara de Cera | **Máscara de Cera** (fica) | neutro | |
| `chave_mestra` | Chave do Faroleiro | **Chave do Porteiro** | Rasgo | Quem guarda as portas entre mundos. Alternativa: Chave de Qualquer Época. |
| `anel_maldito` | Anel de Sal Negro | **Anel de Cinza Negra** | Cinzário | Luto que não sai do dedo. Alternativa: Anel do Avesso. |
| `livro_segredos` | Livro-Caixa | **Livro-Caixa** (fica) | Véspera (história) | Item da missão do Mercado de Sal. |
| `navio` | O Corvo-Marinho | **O Corvo-Marinho** (fica) | Véspera (história) | Navio da campanha em grupo. |
| `conjuntos` | Conjuntos | **Conjuntos** (fica) | | Só troca o texto "caçadas da maré" por "caçadas nas dungeons". |

**Contagem:** dos 49 nomes acima (48 entradas mais as duas variações de poção, menos "Conjuntos"), só **O Corvo-Marinho** usa palavra de mar: 1 em 49, bem abaixo do limite de 1 em 5. Por mundo: Avesso 6, Rasgo 7, Metrônomo 4, Cinzário 3, Aquarela 3, Véspera 4, neutro o resto.

## Etapa 0: motor (branch `feat/motor-condicoes`)

Pronto e testado (`tests/test_motor_condicoes.py`, semente fixa). Onde está cada peça:

| Peça | Onde |
| --- | --- |
| Condições (9 novas + as 15 do SRD num registro só) | `app/engine/condicoes.py` |
| Reações (uma por rodada) | `app/engine/reacoes.py` |
| Usos limitados e marcas | `app/engine/usos.py` |
| Área, salvaguarda de inimigo, aviso de afinidade | `app/engine/combat.py`, `_technique` em `app/engine/resolve.py` |
| Modos de técnica `condicao`, `area`, `reacao`, `utilidade` | `app/techniques.py` (`validar_tecnica`) e `_technique` |
| Efeitos de item `bonus_ataque`, `dano_extra`, `uso_por_missao`, `maldicao`, `espaco_mochila`, `revelar_mapa` | `app/engine/effects.py`, `app/inventory.py`, `app/mapas.py` |
| Tela | condições com nome e rodadas na cena, também nos inimigos em combate |

Nenhuma entrada nova de conteúdo ainda: o registro de reações começa vazio e as técnicas novas entram nas Etapas 1 a 3.

## Etapa 1: fontes de poder (branch `feat/fontes-de-poder`)

As 12 fontes ficam em `app/engine/fontes.py` (registro e regras) e na ficha em `fontes` (ids). Fôlego vem para quem tem PE e o Chamado do Poço vale para todos; as outras dez ainda não têm fonte no mundo para o jogador (chegam pelo kit do arquétipo, Etapa 6, e pela história, Etapa 5). A aba Técnicas mostra as fontes do herói, os objetivos do dia e o seletor de Voto.

| Fonte | Como se usa | Custo e usos | Efeito no motor |
| --- | --- | --- | --- |
| Fôlego | qualquer técnica | PE da técnica | é o PE |
| Voto | seletor na aba Técnicas (1 voto por vez) | sem custo | cumprido: +2 no ataque e +1 dado; quebrado: técnica apagada até o descanso longo |
| Forja do Preço | "forjo/transmuto ..." fora de combate | 20 Runas, ou -2 PV máximos na missão + marca de forja | vantagem no próximo teste |
| Pacto do Avesso | "... pelo pacto" numa técnica | 0 PE, 1 marca de pacto | +1 dado; a cada 3 marcas, favor pendente na história |
| Despertar | "desperto" abaixo de 25% da vida | 1 por missão | 3 rodadas: vantagem nos ataques e +1d6 de dano; depois Exausto 2 rodadas |
| Marca de Linhagem | reação automática | 1 por missão | o ataque que ia acertar erra; vantagem em Percepção e Investigação contra ilusão |
| Arma de Nome | "libero a arma" | 1 por missão | 3 rodadas: dado da arma +2 passos; cortante +1d4, perfurante crítico 19, contundente derruba |
| Eco Invocado | "invoco um eco" | 4 PE, 1 por missão | aliado por 3 rodadas: +4 no ataque, 1d8 + 2 necrótico (no Pastor de Sombras, vira uma sombra: veja "Sombras do Pastor de Sombras") |
| Afinidade | elemento da Via ou `elementoAfinidade` | sem custo | +2 de dano nas técnicas do elemento |
| Território | "meu território: luz/cobertura/ruído" | 1 por descanso longo (ou por missão) | 2 rodadas com vantagem em ataques e testes |
| Chamado do Poço | automático; "uso a restauração do Poço" | 3 objetivos por dia, sorteados entre 8 | cada objetivo vale 10% do XP de um contrato do rank do herói (E 18, D 48, C 108, B 204, A 282, S 432); 3/3 carrega a Restauração do Poço (veja "Chamado do Poço e traço Sistema") |
| Rito do Sino | "faço o rito do sino de proteção/comunicação/passagem" fora de combate | sem custo | proteção: nível + 4 PV temporários; comunicação e passagem viram fato travado |

Testes: `tests/test_fontes_de_poder.py` (semente fixa, mais a API da aba Técnicas).

## Sombras do Pastor de Sombras (branch `sombras-pastor-de-sombras`, feedback do Gustavo #4a)

Só para a subclasse **Pastor de Sombras** do Invocador (escolhida na criação ou no nível 3, ou com o kit do arquétipo dela). Invocador de outra subclasse, Hospedeiro e Domador seguem com o Eco Invocado acima, sem mudança. Motor em `app/engine/sombras.py`; testes em `tests/test_sombras_pastor.py`.

| Ação | Como se usa | Custo | Efeito |
| --- | --- | --- | --- |
| Erguer sombra | "ergo a sombra (do lobo)" ou o chip "Erguer sombra" | 3 PE (gasta a ação em combate) | a sombra de um inimigo derrotado (0 PV, ainda não erguido) luta até o fim do combate; do nível 3 em diante fica guardada na ficha (`sheet["sombras"]`), se couber |
| Chamar sombras | "chamo minhas sombras" ou o chip "Chamar sombras" | 2 PE, 1 vez por combate (gasta a ação) | as guardadas (até o limite na luta) e as sombras menores entram na luta |
| Mirar | "sombra, ataque o X" | ação livre | as sombras atacam X até ele cair; junto de outra ação, a outra ação segue |
| Guarda | "sombra, me proteja" | ação livre | uma sombra não ataca e absorve o primeiro golpe que acertaria o herói em cada rodada |
| Soltar | "solto a sombra do X" | sem custo | tira a sombra da ficha, para abrir espaço |
| Eco do Pastor | "invoco um eco" | 4 PE, 1 por missão (o Eco de sempre) | uma "Sombra" com os números abaixo, até o fim do combate; conta no limite da luta |

**Números.** Ataque = proficiência + modificador de Percepção. Dano 1d6 necrótico por sombra; só a primeira sombra (a que lidera) soma o mod de Percepção. Sombra menor: 1 de dano fixo. Crítico no 20 dobra os dados (a menor causa 2). Resistência e imunidade a necrótico valem. Sem ordem, a sombra ataca o inimigo com menos PV; no empate, o último que atacou o herói. As sombras não contam rodadas: somem no fim do combate (as guardadas continuam na ficha).

**Limites por nível** (os mesmos na campanha em grupo e no PvP):

| Nível | Na luta | Guardadas | Sombras menores |
| --- | --- | --- | --- |
| 1-2 | 1 (só no combate, não guarda) | 0 | 0 |
| 3-6 | 1 | 1 | 0 |
| 7-10 | 2 | 2 | 0 |
| 11-13 | 2 | 2 | 1 |
| 14+ | 2 | 2 | 2 (teto) |

**Equilíbrio** (teste automatizado, esperança analítica): combate de 3 rodadas (a duração do Eco), CA do alvo 12 + (nível + 1) / 3, Percepção +3 (nível 1-3), +4 (4-7) e +5 (8+), técnica = uma técnica de ataque do maior círculo da reserva plena, (círculo + 2)d6 + mod, crítico dobrando os dados dos dois lados. Tudo somado no limite do nível:

| Nível | Sombras + menores | Sombras por combate | Uma técnica | Razão |
| --- | --- | --- | --- | --- |
| 1 | 1 | 14,2 | 10,0 | 1,42 |
| 3 | 1 | 13,2 | 11,8 | 1,12 |
| 5 | 1 | 16,3 | 15,9 | 1,02 |
| 7 | 2 | 24,1 | 18,5 | 1,30 |
| 9 | 2 | 28,0 | 23,3 | 1,20 |
| 11 | 2 + 1 | 28,3 | 21,9 | 1,30 |
| 13 | 2 + 1 | 30,3 | 23,3 | 1,30 |
| 14+ | 2 + 2 | 30,5 | 21,9 | 1,39 |

O que mudou em relação ao pedido: com 1d8 a 4d8 + mod em cada sombra, a razão ia de 1,65x a 6,07x (a técnica para de crescer no nível 9, círculo 5, e as sombras se multiplicam). Ficou 1d6, o mod só na primeira, menores com 1 fixo e teto de 2 menores (com 3, passava de 1,5x).

**Tela e narrador.** O painel de combate mostra "Sombras: Sombra de Lobo · Sombra de Urso (guarda) → alvo"; a aba Técnicas troca o Eco por "Sombras do Pastor", com as guardadas e o limite. O narrador recebe a linha `SOMBRAS ATIVAS` no bloco do mundo (o prompt não cresceu). Fichas salvas de Pastor ganham `sombras = []` na primeira leitura; os usos da missão em andamento não são zerados.

## Chamado do Poço e traço Sistema (branch `chamado-do-poco-recompensa`, feedback do Gustavo #4b)

Motor em `app/engine/chamado.py`; testes em `tests/test_chamado_do_poco.py`. Nada disto chama IA nem custa moeda.

- **Objetivos:** 3 por dia, sorteados de 8 pela data + id do herói (`chamadoSemente`, gravada na primeira leitura da ficha): vencer um inimigo, vencer sem perder PV na luta, passar em Percepção ou Investigação, usar uma técnica, concluir uma missão, usar uma poção, passar num teste social (Persuasão, Enganação, Intimidação ou Atuação) e fugir de uma luta com sucesso. Duelo e treino não contam.
- **XP:** 10% de um contrato do rank do herói (pelo nível dele). O freio de nível de `app/progressao.py` nunca dispara, porque o rank vem do nível do próprio herói.

| Nível | Rank | Por objetivo | 3/3 no dia | 3/3 em % do próximo nível |
| --- | --- | --- | --- | --- |
| 1-2 | E | 30 | 90 | 30% (nível 1) |
| 3-4 | D | 80 | 240 | 13% (nível 3) |
| 5-7 | C | 180 | 540 | 7% (nível 5) |
| 8-10 | B | 340 | 1.020 | 7% (nível 8) |
| 11-16 | A | 470 | 1.410 | 9% (nível 11) |
| 17-20 | S | 720 | 2.160 | 5% (nível 17) |

- **Restauração do Poço:** 3/3 no dia dá 1 carga (no máximo 1 guardada; uma nova renova a validade de 7 dias). "Uso a restauração do Poço" (ou o chip "Restauração do Poço", em combate ou ferido) devolve PV e PE ao máximo e tira as condições ruins (fica o que ajuda, como Escondido e Invisível, e os níveis de Exaustão, que são do descanso longo). 1 por missão; em combate gasta a ação. Não vale em duelo/PvP, treino, Prova da Guilda, campanha em grupo nem a 0 PV.
- **Traço Sistema:** 3/3 no dia também dá Inspiração Heroica. Quem jogou um turno de missão num dia e fechou o dia com 0/3 recebe 1 nível de Exaustão no primeiro turno do dia seguinte (no máximo 1 por dia; sai no descanso longo). Quem não entrou no jogo, ou fez 1 ou 2 objetivos, não é punido.
- **Tela:** linha "Chamado do Poço 1/3" no HUD do jogo; card na aba Técnicas com os 3 objetivos, o XP de cada um, a carga e a nota do Sistema.
- **Fichas antigas:** `chamadoDia` sem `objetivos` é do dia em curso antes do deploy: segue com os 3 objetivos antigos a 25 XP até virar o dia. `xpChamadoPendente` continua sendo aplicado pelo servidor.

## Etapa 2: magias (branch `feat/magias`)

As 15 magias são técnicas em `app/techniques.py` (`MAGIAS`), todas de pergaminho (loja: círculo 1 = 100 Runas, círculo 2 = 250). Aprender pede a mesma Via, exceto Folhear o Amanhã (qualquer Via). Técnicas em `tecnicasConcedidas` (kit do arquétipo, recompensa) valem fora da Via, respeitando o círculo.

| Magia | Via | Círculo / PE | Modo | Regra no motor |
| --- | --- | --- | --- | --- |
| Chuva de Brasa | Grimório | 2 / 3 PE | área | até 3 alvos, 4d6 + mod fogo, Agilidade para metade; cordas e velas pegam fogo (fato) |
| Escudo de Tinta | Grimório | 1 / 2 PE na reação | reação | +5 CA contra um ataque que ia acertar |
| Ponto Firme | Fé | 1 / 2 PE | cura | 2d6 + Essência; não pega em Amaldiçoado |
| Passo do Rasgo | Fôlego Interior | 1 / 2 PE | utilidade | troca de zona sem oportunidade; Desorientado 2 rodadas |
| Ponteiro Parado | Grimório | 2 / 3 PE | condição | salvaguarda de Intelecto ou Sem ação; 1 por missão |
| Aquarela Falsa | Grimório | 1 / 2 PE | utilidade | quem vê testa Percepção (+2) contra a CD; fato `ilusaoCriada` |
| Voz de Bronze | Rancor | 1 / 2 PE | utilidade | o alvo resiste com Essência (+2); fato `ordemAceita`; nunca para se ferir |
| Pergunta ao Eco | Rancor | 2 / 3 PE | utilidade | 3 perguntas a um morto; só o que ele viu |
| Faísca de Limiar | Grimório | 1 / 2 PE | área (linha) | até 2 alvos, 3d6 + mod elétrico; Molhado salva com desvantagem |
| Grilhão de Geada | Grimório | 1 / 2 PE | condição | salvaguarda de Força ou Impedido (sai com Força, até 3 rodadas) |
| Manto da Penumbra | Fôlego Interior | 1 / 2 PE | utilidade | Escondido até atacar (10 rodadas); só em luz fraca |
| Folhear o Amanhã | qualquer | 1 / 2 PE | utilidade | d20 ≥ 8: resposta clara; senão, vaga |
| Pele Emprestada | Sangue | 2 / 3 PE | utilidade | 10 rodadas como animal: sem técnicas, vantagem em Percepção; "volto à minha forma" |
| Lacre do Avesso | Rancor | 2 / 3 PE | utilidade | criatura abaixo de 25%: Essência ou selada (fora da luta); fora de combate, sela porta ou objeto |
| Peso do Poço | Aura | 1 / 2 PE | condição | salvaguarda de Força ou Caído + 2d6 contundente |

Balanceamento: as de área e condição seguem o dano das técnicas de ataque do mesmo círculo (área usa salvaguarda em vez de rolagem de ataque; a linha atinge só 2). Testes: `tests/test_magias.py`.

## Etapa 3: habilidades (branch `feat/habilidades`)

As 10 habilidades ficam em `app/engine/habilidades.py` e na ficha em `habilidades` (ids). Não gastam PE. Chegam pela subclasse e pelo kit do arquétipo (Etapas 5 e 6). A aba Técnicas lista as do herói.

| Habilidade | Como se usa | Usos | Efeito no motor |
| --- | --- | --- | --- |
| Resposta de Aço | reação automática | 1 reação por rodada | inimigo errou: ataque imediato com desvantagem (1 dado da arma + mod) |
| Golpe Pleno | "carrego o golpe" | gasta a rodada | primeiro acerto da rodada seguinte com dano dobrado |
| Lâmina na Sombra | automática | 1 por ataque | +2d6 no primeiro acerto se escondido ou não visto |
| Brado de Ferro | "brado de ferro" (só campanha) | sem limite | inimigos da frente Provocados 1 rodada; só atacam quem bradou |
| Ordem de Marcha | "ordem de marcha para <aliado>" (só campanha) | sem limite | o aliado tem vantagem no próximo teste |
| Corrente de Golpes | automática | | +1 por acerto seguido (até +3); erro zera |
| Olho de Mestre | "olho de mestre" | 1 por inimigo | Percepção contra 10 + ataque do inimigo: revela resistências, fraquezas e o próximo golpe |
| Pés de Corredor | automática | | trocar de zona sem oportunidade; vantagem para fugir |
| Língua de Mercador | automática | | vantagem em Persuasão e Enganação com dinheiro na conversa |
| Fio da Meada | "junto as pistas" | 1 por pessoa na missão | com 2 pistas reveladas de alguém, revela a terceira |

Na campanha, as condições dos inimigos contam uma vez por rodada do grupo (não uma vez por herói). Testes: `tests/test_habilidades_poderes.py`.

## Etapa 4: itens (branch `feat/itens-lendarios`)

| Item | Id | Raridade | De onde vem | Regra no motor |
| --- | --- | --- | --- | --- |
| Bússola que Mente | `bussola_mente` | lendário | história | "consulto a bússola": +1 no próximo teste, 1 por dia, marca de bússola; 3 marcas = `bussolaDecisao` na ficha |
| As Sete Portas | `porta_1` a `porta_7` | mítico | história | relíquias; `portas_reunidas` conta quantas estão na mochila; com as sete, um pedido no ato final |
| Lâmina do Primeiro Rasgo | `lamina_primeiro_rasgo` | lendário | história | só equipa quem tem o feito `primeiro_rasgo` na ficha (`feitos`); d8, d10 no nível 5, d12 no 11 |
| Saco do Contador | `saco_contador` | incomum | loja (300 Runas) | `espaco_mochila` +10 (vale quando a mochila tiver limite; hoje não tem) |
| Água do Relento | `agua_relento` | incomum | loja (90) | cura 3d4 + 3 e tira uma condição ruim (Nota 91, cartão 362: acima da Poção de Cura, comum) |
| Tônico de Tinta | `tonico_tinta` | raro | loja (150) | tira todas as condições ruins |
| Elixir de Bronze | `elixir_bronze` | raro | loja (150) | recupera 1d4 + 2 PE |
| Carta que Respira | `carta_respira` | lendário | história | "abro a carta": 1 por ato, revela o próximo lugar escondido do mapa da saga (`locaisRevelados`) |
| Máscara de Cera | `mascara_cera` | raro | loja (400) e recompensa | "visto a máscara de cera e viro <NPC já visto>": Enganação CD 12 para o disfarce se sustentar |
| Chave do Porteiro | `chave_porteiro` | raro | recompensa | "uso a chave do porteiro": 1 por missão, abre uma porta trancada sem teste |
| Anel de Cinza Negra | `anel_cinza_negra` | raro | recompensa | +2 nos ataques, não sai do dedo, -1 PV por rodada de combate |
| Livro-Caixa | `livro_caixa` | épico | história | "leio o livro-caixa": 1 por missão, revela a próxima pista de alguém da cena |
| Conjuntos | `vigilia_limiar` | raro | loja (peças) | Vigília do Limiar, 5 peças: +1 Investigação, vantagem em Percepção, +1 CA |

**Feito na Fase C8 (ver o fim deste arquivo): o Corvo-Marinho como navio.** Texto original desta etapa: Precisa de um sistema de viagem entre lugares do mapa da saga (custo de tempo, encontros no caminho e tripulação como NPCs), que ainda não existe. O navio continua na campanha em grupo, como já está. Fazer junto com a próxima saga que tenha mar no mapa.

Itens lendários e relíquias nunca entram na loja nem no kit inicial. Testes: `tests/test_itens_poderes.py`.

## Etapa 5: fontes de poder no mundo (branch `feat/fontes-no-mundo`)

Tudo em `app/poderes_mundo.py`, validado por `validar()` e por `tests/test_poderes_no_mundo.py`.

- **Instrutores** (aba Técnicas, pagos em Runas): Tomé, o ferreiro das docas (Resposta de Aço, Golpe Pleno, Corrente de Golpes: 250); Ilda, do Relento (Pés de Corredor e Língua de Mercador: 200; Lâmina na Sombra: 300); Irmã Cendra, que veio do Cinzário (Rito do Sino e Voto: 400; Olho de Mestre: 250); o Cartógrafo do Rasgo (Fio da Meada e Ordem de Marcha: 250; Território: 500).
- **Especialização por subclasse**: cada uma das 45 subclasses destrava 1 poder no nível 3 (tabela `SUBCLASSE_PODERES`). É calculado, não gravado: fichas antigas ganham sem migração.
- **Recompensas de história** (`RECOMPENSAS_PODER`, pagas uma vez por roteiro ao concluir): Farol de Véspera (Água do Relento, pergaminho de Folhear o Amanhã); Livro do Sal (Fio da Meada, Livro-Caixa); Cicatriz, Ato I (Chave do Porteiro); II (Olho de Mestre, Primeira Porta); III (Território, Segunda Porta, Máscara de Cera); IV (Rito do Sino, Terceira Porta, Anel de Cinza Negra); V (Quarta Porta, Carta que Respira); VI (Quinta Porta, Bússola que Mente, feito `primeiro_rasgo` e a Lâmina do Primeiro Rasgo). A Sexta Porta sai no fim da Cidade Sem Retrato (Fase 1); a Sétima fica para as próximas campanhas. As recompensas das sagas 2 e 3 estão na seção da Fase 1, abaixo.

### Onde cada poder vem

| Poder | Kit do arquétipo (início ou trilha) | Subclasse (nível 3) | Instrutor | Pergaminho | História |
| --- | --- | --- | --- | --- | --- |
| Fôlego | todos com PE | | | | |
| Voto | Paladino, Guardião de Ferro; trilha de 4 | Caçada Noturna, Chama Interior | Irmã Cendra | | |
| Forja do Preço | Alquimista, Pistoleiro, Cozinheiro | Alq. de Combate, Construtor de Autômatos | | | |
| Pacto do Avesso | Vampiro, Bruxa; trilha do Berserker | Pacto Abissal, Alq. Proibido | | | |
| Despertar | Guerreiro do Despertar, Berserker, Cavaleiro Gigante; trilhas | Fera Interior, Ascensão | | | |
| Marca de Linhagem | Arqueiro | Caçador da Noite, Técnica Herdada, Dom Singular | | | |
| Arma de Nome | Lâmina Dupla, Duelista, Guerreiro Sagrado | Corpo-Arma | | | |
| Eco Invocado | Invocador, Domador | Hospedeiro, Pastor de Sombras | | | |
| Afinidade | Mago Elemental, Druida, Caçador de Monstros | Cadências, Afinidade Elemental, Sangue Dracônico | | | |
| Território | Mago de Barreiras; trilhas | Círculo da Terra | Cartógrafo | | Cicatriz III |
| Chamado do Poço | todos | | | | |
| Rito do Sino | Curandeiro; trilhas | | Irmã Cendra | | Cicatriz IV |
| Magias | ver kits | Mestre dos Selos, Andarilho da Bruma, Evocador, Mago de Barreiras, Alq. Médico, Mutante, Domínio da Vida, Domínio do Selo, Palco, Contador de Lendas, Armadura Motorizada | | todas (loja) | Farol de Véspera |
| Habilidades | ver kits | as demais subclasses | Tomé, Ilda, Cendra, Cartógrafo | | Livro do Sal, Cicatriz II |
| Itens | Água do Relento no kit de 3 arquétipos; outros sugeridos | | | loja: poções, Saco, Máscara | Cicatriz I a VI, Livro do Sal |

## Etapa 6: kit do arquétipo (branch `feat/kit-do-arquetipo`)

Cada um dos 25 arquétipos de `data/arquetipos.json` tem `kit`: 1 fonte, 1 habilidade, 1 técnica de círculo 1 (ou nenhuma, para quem não usa técnicas), às vezes 1 item comum ou incomum, e a trilha (destrava nos níveis 3, 5 e 7). Itens lendários nunca entram.

- Na criação, a referência só escolhe o tipo: o servidor usa o arquétipo sugerido se ele bater com a classe escolhida; senão, o da classe e da subclasse. Criar à mão dá o mesmo kit pela classe e subclasse. Trocar a classe na revisão troca o kit.
- A revisão mostra "Seus poderes iniciais"; a aba Técnicas mostra a trilha e os itens sugeridos.
- Fichas antigas: botão "Receber poderes do arquétipo" na aba Técnicas, uma vez só.
- O kit é guardado como `arquetipoKit` na ficha; os poderes são calculados dele, então ajustar a tabela não exige migração.
- **Criação livre (Fase 1, branch `criacao-livre-1-editavel`):** na revisão, fonte, habilidade e técnica do kit viram seletores. A sugestão do arquétipo vem marcada; o que o jogador troca vai para `kitPersonalizado` na ficha (só as peças trocadas) e vale no lugar da peça do arquétipo. A trilha continua sendo a do arquétipo. O motor (`validar_kit_personalizado`) recusa poder que não existe, peça no lugar errado, técnica fora dos pergaminhos de círculo 1 e, com o traço Nulo, técnica ou fonte que depende de técnica/PE (Fôlego, Voto, Pacto do Avesso, Afinidade, Eco Invocado). Ficha sem `kitPersonalizado` segue igual.
- Guerreiro Sagrado (traço Nulo): a fonte passou de Voto para Arma de Nome, e a trilha de Lacre do Avesso + Arma de Nome para Golpe Pleno, Corrente de Golpes e Despertar. O Nulo não usa técnicas, então Voto e Lacre nunca funcionavam para ele. `validar()` agora recusa arquétipo Nulo com poder que depende de técnica.
- **Criação livre (Fase 4, branch `criacao-livre-4-celular`):** tela de criação no celular. O botão do retrato agora cobre a miniatura (antes ela vazava, e o contorno carmim ficava por cima dos botões de corpo); Masculino e Feminino viram dois botões de rádio normais numa linha só, cada um com alvo de toque de 44 px; os cartões de raça, origem e traço têm a mesma altura nas duas fileiras. Regras em `static/ux.css`, conferidas com `scripts/ux/checar-celular.mjs` em 360×640 e 412×892.
- **Criação livre (Fase 3, branch `criacao-livre-3-arquetipos`):** dois arquétipos novos (27 no total) e a anti-magia no motor. Ver a seção "Anti-magia" abaixo.

### Fase 3: arquétipos novos e anti-magia

| Arquétipo | Montagem | Kit | Trilha (3, 5, 7) |
| --- | --- | --- | --- |
| Olhos do Limiar | Estelar · Punho de Aura (Palma Aberta) · Via da Aura · Nobre Decadente · Olhos Raros | Território · Olho de Mestre · Escudo de Tinta · mãos livres | Passo do Rasgo, Marca de Linhagem, Ponteiro Parado |
| Quebra-Encanto | Humano · Espadachim (Lâmina Campeã) · Aspirante a Herói · Nulo | Arma de Nome · Corte que Desfaz · sem técnica · espada longa | Golpe Pleno, Despertar, Resposta de Aço |

Apelidos que mudaram de dono: os pedidos de "barreira infinita" e "seis olhos" vão para o Olhos do Limiar (o Mago de Barreiras fica só com o próprio nome); os de "anti magia" e "sem magia" vão para o Quebra-Encanto. Duelista ganhou apelidos de espadachim de alma, Ninja Sombrio os de ninja de clã e Lutador de Aura os de lutador de aura que cresce. O nome protegido nunca é gravado na ficha.

A arma de duas mãos (Montante) do mapeamento fica de fora até combinar com a frente de itens; o Quebra-Encanto começa com a espada longa.

#### Anti-magia (`app/engine/antimagia.py`)

- **Condição de técnica.** `cond.aplicar(..., magica=True)` marca a condição em `condicaoMagica`; técnica de condição e de área marcam o que aplicam. `cond.remover` limpa a marca.
- **Traço Nulo.** Vantagem na salvaguarda para sair de condição de técnica (o que a tabela do traço já prometia). Passo da trilha que pede técnica (técnica ou fonte de Fôlego, Voto, Pacto, Afinidade, Invocação) não chega ao Nulo: sai de `poderes_da_ficha` e aparece como `bloqueado: "Nulo"` na trilha pública.
- **Inimigo que resiste.** Inimigo com `resisteTecnica` faz com vantagem a salvaguarda contra técnica de condição, de área e de lacre, e a de sair de condição de técnica.
- **Corte que Desfaz** (`desfazer`, habilidade neutra, sem PE). +1d6 de dano contra quem usa técnicas: inimigo com `usaTecnicas`, eco e, no duelo, o herói com Via ou técnica. Conta no limite de 2 fontes de dano extra. No começo da vez, teste de Força contra a CD de cada condição de técnica (12 se ela não tiver CD); no sucesso, ela sai.
- **Duelo.** O oponente leva `resisteTecnica` se é Nulo e `usaTecnicas` se tem Via ou técnica e não é Nulo.
- No PvE os inimigos ainda não lançam técnicas: por enquanto o Corte que Desfaz pega ecos, inimigos marcados no roteiro e o duelo.

### Catálogo atual do jogo

| Onde | Nome atual | Proposta | Por quê |
| --- | --- | --- | --- |
| `app/techniques.py` (`aura_onda`) | Onda de Aura | **Estrondo de Aura** | É uma onda de choque de trovão, não de mar; "onda" faria o teste de limite contar errado. |
| `app/llm.py` (narrador falso dos testes) | Viajante das Marés | **Viajante das Fendas** | Só aparece no narrador falso; troca para não dar exemplo de nome de mar. |
| `app/items.py` | Conjunto do Corvo-Marinho, Convés do Corvo-Marinho, Dados de Coral, Moldura da Maré, Lacre da Âncora, Marcador Navio | **ficam** | Cosméticos da campanha do Corvo-Marinho (história). |
| `app/items.py`, `static/diamantes.js` | Dados do Farol de Véspera | **fica** | É de Véspera. |
| `app/shop.py` | Loja do Porto (Porto de Véspera) | **fica** | É de Véspera. |
| `data/arquetipos.json` | Rã-Sombra da Correnteza | **fica** | Correnteza é rio, não está na lista de mar. |

Os nomes das técnicas das Vias, dos conjuntos de equipamento e dos 27 arquétipos da criação não têm vocabulário de mar fora do lugar.

## Fase 1: itens e habilidades das sagas novas (branch `fase-1-sagas-novas`)

Tudo só por história: nada disso vende na loja nem sai por Diamantes, e nenhum item pago muda número.

| Item | Onde sai | Regra no motor |
| --- | --- | --- |
| Vestes do Compasso (conjunto raro, 4 peças: chapéu, luvas, botas, casaco) | Colmeia III a VI | Chapéu +1 Investigação, luvas +1 Prestidigitação, botas +1 Acrobacia, casaco +1 salvaguarda de Agilidade. 2 peças: +1 iniciativa. 4 peças: +1 iniciativa a mais (teto +2) e vantagem em Investigação. `soHistoria`: a loja não mostra. |
| Diário do Relojoeiro Mudo (livro) | Colmeia IV | "Leio o diário": mostra resistências, fraquezas e o próximo golpe do inimigo à frente. Uma vez por missão. |
| Gibão de Borrão (armadura leve, CA 11) | Retrato II | Vantagem em Furtividade, desvantagem em Intimidação. |
| Manual da Moldura (livro) | Retrato IV | "Leio o manual": vantagem no próximo teste. Uma vez por missão. |
| a Moldura que Prende (acessório amaldiçoado) | Retrato V | Vantagem em Enganação; maldição: −1 PV por rodada de combate e, depois de vestida, não sai mais do espaço. Só pesa em quem escolhe vestir. |
| Sexta Porta | Retrato VI | A relíquia da série das Portas, já existente no catálogo. |

**Efeito novo:** `iniciativa` (`app/engine/effects.py`, teto +2 somando tudo), aplicado na rolagem de iniciativa.

**Arte:** os 8 itens novos ainda não têm gravura própria. Para a tela não cair no SVG, `static/arte-ia.js` aponta cada um para uma gravura parecida que já existe (por exemplo, as luvas do compasso usam a gravura das luvas do engenho). A arte própria fica para depois.

### Adaptações de regra (o plano pedia, o motor ainda não tinha o efeito)

| Plano | Como ficou | Por quê |
| --- | --- | --- |
| Vestes do Compasso, 4 peças: trocar a iniciativa com um aliado | +1 iniciativa a mais e vantagem em Investigação | O jogo solo não tem aliado na ordem de iniciativa; trocar exigiria um efeito novo de combate. |
| Gibão de Borrão: −1 de CA em luz forte | Desvantagem em Intimidação | Não há efeito de CA por luz; a desvantagem mantém o preço social do disfarce. |
| Moldura que Prende: desvantagem em salvaguardas de Essência | −1 PV por rodada de combate (maldição `custo_pv`) | É a maldição que o motor já resolve; a de salvaguarda não existe. |
| Manual da Moldura: ensinar uma técnica | Vantagem no próximo teste, uma vez por missão | O ensino de técnicas é pela aba Técnicas e por instrutor; o livro ficou como apoio. |
| Chefe com fase extra por marca | Vida e ataque a mais por marca, com teto (+30 de vida, +4 de ataque) | O motor não tem fases de chefe; a escalada dá o mesmo peso às escolhas sem mudar o combate. |
| Moldura entregue como escolha | Entregue no fim do Ato V; a maldição só vale se o herói vestir | A recompensa de história é automática; vestir é a escolha. |

## Fase C7: Referências Fase 3 (itens, habilidades e magias)

Tudo testado no motor em `tests/test_referencias_fase3.py`.

### Condições do SRD 5.2 que ganharam efeito

| Condição | Efeito no motor |
| --- | --- |
| Amedrontado | Desvantagem em ataques e testes. |
| Atordoado | Perde a próxima ação; quem o ataca tem vantagem. |
| Cego | Ataca com desvantagem; quem o ataca tem vantagem. |
| Enfeitiçado | Não ataca quem o enfeitiçou; o encanto quebra quando essa pessoa o fere. |
| Incapacitado | Perde a próxima ação. |

### Habilidades (6)

| Id | Nome | Regra | Instrutor |
| --- | --- | --- | --- |
| `esquiva_instinto` | Esquiva por Instinto | Reação: um acerto inimigo entra com metade do dano. | Ilda (300) |
| `segundo_folego` | Segundo Fôlego | Cura 1d10 + nível, uma vez por descanso longo. | Tomé (250) |
| `teimosia` | Teimosia do Vivo | Cai a 1 PV em vez de 0, uma vez por descanso longo. | Irmã Cendra (300) |
| `faro` | Faro de Rastro | Vantagem em Sobrevivência, Percepção e Investigação para seguir rastros. | Ilda (200) |
| `golpe_no_folego` | Golpe no Fôlego | No acerto, salvaguarda de Vigor ou Atordoado. Uma vez por missão. | Tomé (300) |
| `mira_paciente` | Mira Paciente | Gasta a rodada; o próximo tiro tem vantagem e +2 no dano. | Cartógrafo (250) |

### Magias (6, em pergaminho na loja)

| Id | Nome | Via | Círculo | Efeito |
| --- | --- | --- | --- | --- |
| `magia_clarao` | Clarão do Lume | Fé | 1 | Salvaguarda de Vigor ou Cego (até 2 rodadas). |
| `magia_badalada` | Badalada | Aura | 2 | Salvaguarda de Vigor ou 2d6 de trovão e Atordoado. Uma vez por missão. |
| `magia_cancao_ninar` | Canção de Ninar | Grimório | 2 | Até 3 alvos: salvaguarda de Essência ou Incapacitado. Sem dano. |
| `magia_sopro_peste` | Sopro de Peste | Sangue | 1 | Salvaguarda de Vigor ou 1d6 de veneno e Envenenado (até 3 rodadas). |
| `magia_voz_doce` | Voz Doce | Rancor | 1 | Salvaguarda de Essência ou Enfeitiçado (até 3 rodadas). |
| `magia_sede_avesso` | Sede do Avesso | Sangue | 2 | Ataque necrótico; cura metade do dano (nada se Amaldiçoado). |

### Itens

| Tipo | Itens | Regra |
| --- | --- | --- |
| Armadura (SRD 5.2) | Acolchoada (leve 11), Brunea (média 14), Cota de anéis (pesada 14), Talas (pesada 17, Força 15) | Todas com desvantagem em Furtividade, como no SRD. Preço do SRD. |
| Acessório | Anel de resistência ao frio, Anel de resistência ao veneno, Broche do Anteparo (resistência a energia), Pingente do Batedor (+2 Sobrevivência), Lente de Relojoeiro (+2 Investigação), Fita da Promessa (+1 salvaguarda de Essência) | Um efeito cada; a raridade não multiplica nada. |
| Material | Lingote de Ferro Velho, Meada de Fio de Cobre, Pó de Vidro do Rasgo, Cinza Assentada, Resina de Aquarela, Areia de Ampulheta | Um material na mochila paga a Forja do Preço no lugar das Runas ou dos PV máximos. Todos valem o mesmo. 15 Runas na aba Alquimia. |
| Livro | Os 6 pergaminhos das magias acima | Uso único em missão: ler dispara a magia uma vez, sem PE (não ensina, desde 22/12/2026). |

**Arte:** os itens e pergaminhos novos usam, por enquanto, a gravura de um item parecido (mapa em `static/arte-ia.js`). A aba "Poções" da loja passou a se chamar "Alquimia", porque agora vende também os materiais.

## Fase C8: pendências das fichas por obra

Tudo testado em `tests/test_pendencias_c8.py` (as três travessias são jogadas de ponta a ponta pela API).

### Fontes novas

| Id | Nome | Regra | De onde vem |
| --- | --- | --- | --- |
| `dom_forma` | Dom da Forma | Uma forma, escolhida uma vez ("minha forma: elástica"): Elástica (resistência a contundente, vantagem em Atletismo), de Brasa (fogo, Intimidação) ou de Areia (perfurante, Furtividade). Molhado, o Dom dorme. Nadar ou mergulhar: Impedido e Molhado. | Travessia "O fruto que não apodrece" (rank C). |
| `ambicao` | Marca de Ambição | Vontade = proficiência por descanso longo. Ver (1): o próximo ataque contra você tem desvantagem. Ferro (1): o próximo acerto soma 1d6 e ignora resistências. Coroa (2, nível 9+): cada inimigo ativo faz salvaguarda de Essência (CD 8 + proficiência + Essência) ou fica Amedrontado 2 rodadas; chefe salva com vantagem. | Travessia "O imediato partido" (rank B) e a Capitã Benedita, a bordo (800 Runas). |

Mistura de fontes: o fruto que dá forma e tira o mar, o mito da comida do outro mundo que prende quem come e a regra
antiga de que o encantado não atravessa água corrente; a vontade treinada que endurece o golpe, o olhar de soberano
das epopeias de conquista e a disciplina de quem conta cada gota de força.

### O navio como sistema (`app/engine/viagem.py`)

- Rota com dias. "Seguimos viagem" passa um dia: o motor sorteia o encontro (tempestade, cabo partido, neblina,
  destroços, calmaria ou saqueadores) com semente fixa e rola o teste.
- Falha custa vida (nunca abaixo de 1) ou um dia a mais (no máximo 2). Destroços bem revistados dão uma Poção de Cura.
- Saqueadores abordam: combate normal. Com luta a bordo, o navio não anda.
- Tripulação do Corvo-Marinho (NPCs a bordo): Capitã Benedita Brisa (Sobrevivência), Tibério Cordame (Atletismo),
  Iracema do Cesto (Percepção) e Mestre Anselmo Pena (Investigação). Cada um dá vantagem uma vez por viagem.
- A chegada marca o marco `travessiaFeita`; o narrador não consegue marcá-lo antes.

| Travessia | Rank | Rota | Dias | Chefe na chegada |
| --- | --- | --- | --- | --- |
| O livro de contas do Corvo-Marinho | E (2) | Véspera → Salinas do Relento | 2 | Vasco Ferrolho, o Contrabandista (22 / CA 12) |
| O fruto que não apodrece | C (6) | Salinas do Relento → Margem de Cinzário | 3 | Ulisses Brasão, o Colecionador (48 / CA 15) |
| O imediato partido | B (9) | Margem de Cinzário → Docas do Metrônomo | 4 | Bertoldo Quilha, o Imediato Partido (70 / CA 16) |

### Montante

Espada grande do SRD 5.2: 2d6 cortante, duas mãos, pesada, 50 Runas. Entra nas opções de arma inicial do Furioso e
da Sentinela. O motor rola todos os dados da arma (`qtdDados`) e o crítico dobra todos eles.

