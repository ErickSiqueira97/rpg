# Prompt de implementação: poderes, magias, habilidades e itens das referências

> Cole este texto numa sessão nova do Claude Code, na pasta `C:\Users\balbi\rpg`. É um plano para implementar em etapas. Nada aqui foi implementado ainda.

---

## Contexto

Projeto **RPG Multiverso**: RPG de texto em português (FastAPI, SQLite, JS puro), comercial (Diamantes e Pro pagos). Responda sempre em pt-BR. Commits em pt-BR, num branch próprio por etapa, **nunca mesclar no `main` sem o usuário dizer "pode subir"**. Testes: `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp=<pasta temporária>`. Preview local: configuração `rpg-pix` em `.claude/launch.json` (porta 8001, narrador falso).

A base de referências fica em `docs/referencias/`. Leia antes de tudo o `README.md` (regras de inspiração) e o `arquetipos.json` (12 sistemas de poder, 15 magias, 10 habilidades e 12 itens, cada um com nome nosso e uma regra pensada para o motor).

### O que já existe (conferido em 01/12/2026 no `main` e em todos os branches)

| Referência | Situação |
| --- | --- |
| Fôlego (energia vital) | **Existe**: é o PE. Técnicas gastam PE (`app/techniques.py`, `app/engine/resolve.py`). |
| Despertar | **Parcial**: o nome aparece em `app/catalog.py` e `data/arquetipos.json`, mas sem a regra "abaixo de 25% de vida, 3 rodadas, depois exaustão". Conferir antes. |
| Afinidade (elementos) | **Parcial**: existe tipo de dano e `resistencia` em `app/engine/effects.py`; falta vulnerabilidade por elemento nos inimigos. Conferir antes. |
| Conjuntos | **Existe** (bônus por peças, `app/engine/equipment.py`, `app/items.py`). |
| O Corvo-Marinho | Só como campanha em grupo (`app/grupo_historias.py`), não como navio/montaria. |
| Água do Relento, Saco do Contador, Livro-Caixa | Existem poção, mochila/baú e o livro na missão do Mercado de Sal, mas **não** com essas regras. |
| **Todas as outras 41 entradas** | **Não implementadas** em lugar nenhum (nenhum commit em nenhum branch). O trabalho feito com outra IA não está no repositório; o único resto encontrado é um "Treino de combate" sem commit num protótipo antigo, fora do jogo atual. |

Hoje as técnicas só têm três modos (`ataque`, `cura`, `vigor`/PV temporários). Os efeitos de equipamento só aceitam `ca`, `salvaguarda`, `pericia`, `vantagem_pericia`, `desvantagem_pericia` e `resistencia`. `docs/tecnicas.md` lista o que falta: condições, área, instrutores, ruínas e chefes como fontes de descoberta, especializações por subclasse.

## Regras que não se quebram

1. **Originalidade e uso comercial.** Implementar só a ideia (o arquétipo). Os nomes são os de `arquetipos.json`. Nenhum nome de obra, golpe, personagem ou termo protegido em texto do jogo (lista no `README.md` das referências). Acrescentar esses termos ao validador de histórias e a um teste que varre `app/`, `data/` e `static/`.
2. **O motor decide, o narrador conta.** Toda regra nova é resolvida no motor (rolagem, CD, dano, condição) e chega ao narrador como fato travado. O narrador nunca inventa números.
3. **Nada pago muda número.** Poderes, magias, habilidades e itens de efeito vêm do jogo (nível, missão, saga, loja em Runas). Diamantes continuam só para visuais.
4. **Compatibilidade.** Fichas antigas continuam funcionando sem migração manual. Campo novo sempre opcional, com valor padrão.
5. **Um efeito, um lugar.** Criar um registro único de efeitos e condições no motor (não espalhar `if`s). Técnica, item e habilidade usam o mesmo registro.

## Revisão de nomes: menos mar, mais Multiverso (fazer antes da Etapa 1)

A primeira saga começa num porto (Véspera), e por isso quase todo nome das referências puxou o vocabulário de mar e litoral: sal, maré, farol, convés, gaivota, corvo-marinho. Mas o gancho do jogo é o **Multiverso**: dungeons que ligam mundos e épocas diferentes. Os nomes precisam mostrar essa variedade.

**Regras para nomear:**

1. **O nome vem da origem do poder, não da primeira cidade.** Cada poder ou item pertence a um mundo ou a uma fonte, e o nome segue esse lugar:
   - **Véspera e o Relento:** porto, maré, sal e farol, mas **só** para o que é mesmo de lá;
   - **Poço do Avesso:** inversão, eco, espelho, dobra, vazio;
   - **Metrônomo:** tempo, engrenagem, compasso, ponteiro, bronze;
   - **Aquarela:** tinta, cor, traço, moldura, borrão;
   - **Cinzário:** cinza, brasa, luto, memória, sino;
   - **O Rasgo e as dungeons:** fenda, limiar, corredor, porta errada, mapa que muda;
   - **Fontes neutras** (corpo, arma, voto, sangue, nome), sem lugar nenhum.
2. **Limite:** no máximo **1 em cada 5** nomes novos usa vocabulário de mar ou litoral. Um teste conta essas palavras (sal, maré, mar, farol, convés, gaivota, porto, cais, onda, náufrago) nos nomes do catálogo e falha acima do limite.
3. **Nomes originais e inteligentes:** nada de "Bola de Fogo do Mar". Prefira uma imagem própria que explique o efeito ("Ponteiro Parado" é um bom exemplo: tempo, Metrônomo, diz o que faz). Curto (2 a 4 palavras), fácil de falar em voz alta, sem trocadilho com nome de obra e sem nenhum termo da lista proibida.
4. **Ids neutros:** o id no código descreve a função (`cura_basica`, `contra_ataque`), não o nome. Trocar o nome depois não quebra fichas.
5. **O que é da história fica:** nomes ligados a uma história que já existe (Véspera, o Relento, o navio Corvo-Marinho da campanha, o livro-caixa do Mercado de Sal) continuam. A revisão é sobre os poderes, magias, habilidades e itens genéricos.

**O que revisar:**

- Todos os nomes das Etapas 1 a 4 e da tabela de kits da Etapa 6. Os nomes deste prompt são **provisórios**.
- O catálogo atual (`app/items.py`, `app/catalog.py`, `app/techniques.py`, `data/arquetipos.json`) e os textos de loja e de técnicas: listar os nomes de mar fora do lugar e propor troca.
- Entregar uma tabela em `docs/poderes.md` com nome atual, nome novo, mundo ou fonte de origem e o porquê. **Pedir aprovação do usuário antes de trocar.**

**Sugestões para começar** (o usuário escolhe; pode propor outras):

| Atual (mar) | Sugestão | Origem |
| --- | --- | --- |
| Sutura de Sal (cura) | Costura de Brasa / Ponto Firme | Cinzário / neutro |
| Geada de Sal (prender) | Grilhão de Geada / Compasso Preso | neutro / Metrônomo |
| Trovão de Maré (raio) | Relâmpago Avesso / Faísca de Limiar | Avesso / Rasgo |
| Leitura das Marés (adivinhação) | Leitura do Ponteiro / Folhear o Amanhã | Metrônomo |
| Círculo de Sal (ritual) | Círculo de Giz / Moldura Fechada | neutro / Aquarela |
| Grito do Convés (provocar) | Grito de Desafio / Brado de Ferro | neutro |
| Pés de Gaivota (fuga) | Passo Leve / Pés de Corredor | neutro / Rasgo |
| Muralha de Névoa (barreira) | Muralha de Vidro / Escudo de Tinta | Rasgo / Aquarela |
| Anel de Sal Negro (maldito) | Anel de Cinza Negra / Anel do Avesso | Cinzário / Avesso |
| As Sete Marés (relíquias) | Os Sete Limiares / As Sete Portas | Rasgo |
| Chave do Faroleiro | Chave do Porteiro / Chave de Qualquer Época | Rasgo |
| Lâmina do Primeiro Farol | Lâmina do Primeiro Rasgo / Lâmina sem Era | Rasgo |
| Água do Relento (poção) | pode ficar (Relento é lugar); variar com Tônico de Tinta, Elixir de Bronze | por mundo |
| Bússola que Mente | pode ficar (não é de mar); conferir | neutro |
| Língua de Mercador | pode ficar | neutro |

## Etapa 0: fundação do motor (antes de qualquer conteúdo)

Sem isso, metade das entradas não tem como funcionar.

- **Condições** com duração em rodadas, salvaguarda para sair e efeito mecânico: `caido`, `impedido` (preso), `desorientado`, `escondido`, `exausto`, `amaldicoado`, `molhado`, `provocado`, `sem_acao` (perde a próxima ação). Guardadas no `world` do herói e dos inimigos, mostradas na ficha e na campanha.
- **Reações**: ação fora da vez disparada por um evento (inimigo errou, vou ser atingido). Uma por rodada.
- **Usos limitados**: por rodada, por missão, por descanso longo e por dia, com contador no `world`.
- **Marcas**: contador narrativo por herói (pacto, bússola, forja), guardado na ficha, que a história e a memória ECHO podem ler.
- **Área e linha**: atingir até N inimigos com salvaguarda (metade do dano no sucesso).
- **Vulnerabilidade e resistência por elemento** nos inimigos, ligadas ao tipo de dano que já existe.
- **Novos modos de técnica**: `condicao`, `area`, `reacao`, `utilidade` (efeito fora de combate, sem rolagem de ataque).
- **Novos tipos de efeito de item**: `bonus_ataque`, `dano_extra`, `uso_por_missao`, `maldicao` (não sai, custo por rodada), `espaco_mochila`, `revelar_mapa`.
- Testes de unidade para cada condição e para a reação, com semente fixa.

## Etapa 1: sistemas de poder (12)

Cada sistema é uma **fonte de poder**: uma origem do poder com regra própria, escolhida na criação ou desbloqueada na história. Tudo na ficha (`sheet`), visível na aba de Técnicas.

| Nome | Regra a implementar |
| --- | --- |
| Fôlego | Já é o PE. Só revisar o texto da interface para chamar de Fôlego onde fizer sentido. |
| Voto | O jogador declara uma restrição para uma técnica (ex.: "só contra quem me feriu"). A técnica ganha +2 no teste e um dado extra. Quebrar o voto apaga a técnica até o descanso longo. O motor confere o voto pelo alvo e pelo estado. |
| Forja do Preço | Transmutar exige material de valor igual (Runas ou itens da mochila); sem material, paga com PV máximos ou com uma marca na ficha. |
| Pacto do Avesso | Técnica forte sem gasto de PE. Cada uso dá uma marca; com 3 marcas, a entidade pede um favor, que vira gancho na saga. |
| Despertar | Abaixo de 25% de vida, uma vez por missão: forma desperta por 3 rodadas (+1 dado de dano e vantagem nos ataques), depois `exausto`. |
| Marca de Linhagem | Escolhida na criação (raça/origem): ver através de ilusão, ou prever um ataque por missão (reação: o ataque erra). |
| Arma de Nome | A arma aprende o nome do herói ao subir de nível. Liberação, uma vez por missão: troca o dado de dano e ganha um efeito conforme o tipo da arma. |
| Eco Invocado | Invoca um eco, NPC aliado temporário, por 3 rodadas. Custo alto de PE. O eco pode ser um personagem da memória ECHO. |
| Afinidade | Resistência e vulnerabilidade por elemento nos inimigos, com aviso na rolagem ("vulnerável a fogo: dano dobrado"). |
| Território | Uma vez por descanso longo: por 2 rodadas o herói escolhe uma regra do lugar (luz, cobertura ou ruído) e ganha vantagem. |
| Chamado do Poço | Missões diárias curtas do Poço (objetivos simples) que dão XP extra. O texto vem como voz do mundo, sem quebrar a ficção. |
| Círculo de Sal | Ritual fora de combate que leva 10 minutos de ficção: proteção, comunicação ou abrir passagem. |

## Etapa 2: magias (15) como técnicas

Entram como técnicas das Vias certas (pergaminho, trilha ou recompensa), usando os modos novos da Etapa 0.

| Nome | Regra |
| --- | --- |
| Brasa do Relento | Área, dano de fogo, salvaguarda de Agilidade para metade; queima cordas e velas no ambiente. |
| Muralha de Névoa | Reação: +5 na CA contra um ataque; custa PE. |
| Sutura de Sal | Cura dado + Essência; não funciona em quem está `amaldicoado`. |
| Passo do Rasgo | Troca de zona sem provocar ataque; `desorientado` na rodada seguinte. |
| Ponteiro Parado | Um inimigo fica `sem_acao` (teste de Intelecto contra a CD dele); uma vez por missão. |
| Aquarela Falsa | Cria uma imagem; o NPC testa Percepção para não acreditar. Conta para vencer sem lutar. |
| Voz do Farol | Uma ordem curta a um NPC; ele resiste com Essência; não serve para fazê-lo se ferir. |
| Pergunta ao Eco | Três perguntas a um morto registrado na memória ECHO; as respostas só trazem o que ele viu. |
| Trovão de Maré | Linha, dano elétrico; vantagem contra quem está `molhado` ou na água. |
| Geada de Sal | Deixa o alvo `impedido` até ele vencer um teste de Força. |
| Manto da Penumbra | `escondido` até atacar ou falar; só em luz fraca. |
| Leitura das Marés | Uma pergunta de sim ou não sobre o futuro próximo; o motor decide a verdade e o narrador conta. |
| Pele Emprestada | Vira um animal comum por 10 minutos; perde as técnicas e ganha os sentidos do animal. |
| Lacre do Avesso | Sela uma porta, um objeto ou uma criatura abaixo de 25% de vida. |
| Peso do Poço | Empurra ou derruba (`caido`); dano extra contra parede ou queda. |

## Etapa 3: habilidades (10)

Habilidades sem PE, ligadas a classe, subclasse ou nível; algumas só na campanha em grupo.

| Nome | Regra |
| --- | --- |
| Resposta de Aço | Reação quando um inimigo erra: ataque imediato com desvantagem. |
| Golpe Pleno | Gasta a rodada carregando; na próxima, dano dobrado. |
| Lâmina na Sombra | Dano extra quando o alvo não percebeu o herói (`escondido`). |
| Grito do Convés | Na campanha: os inimigos miram em você por uma rodada (`provocado`), papel de tanque. |
| Ordem de Marcha | Na campanha: um aliado ganha vantagem no próximo teste. |
| Corrente de Golpes | Cada acerto seguido dá +1 no próximo; um erro zera. |
| Olho de Mestre | Teste de Percepção revela uma fraqueza (resistência ou próximo ataque do inimigo). |
| Pés de Gaivota | Mover sem provocar ataque e com vantagem para fugir. |
| Língua de Mercador | Vantagem para convencer quem quer dinheiro; base de vencer sem lutar. |
| Fio da Meada | Junta duas pistas já achadas para revelar uma terceira (sistema de pistas dos NPCs com segredo, `app/engine/npcs.py`). |

## Etapa 4: itens (12)

No catálogo (`app/items.py`), com raridade, descrição que conta a história (lore em itens) e os efeitos novos da Etapa 0.

| Nome | Regra |
| --- | --- |
| Bússola que Mente | +1 em um teste por dia; cada uso dá uma marca; 3 marcas mudam a decisão final da saga. |
| As Sete Marés | Sete relíquias de missão espalhadas pelas sagas; com todas, um pedido decidido no ato final. Contador na ficha e na saga. |
| Lâmina do Primeiro Farol | Só equipa quem cumpriu um feito (conquista); sobe de nível com o herói. |
| Saco do Contador | Mochila com mais espaço (`espaco_mochila`). |
| Água do Relento | Variar a poção por raridade e efeito: cura, remover condição, PE. |
| Carta que Respira | Revela um lugar escondido do mapa da missão por ato (`revelar_mapa`, `app/mapas.py`). |
| Máscara de Cera | Assume a aparência de um NPC já visto; teste para manter o disfarce. |
| Chave do Faroleiro | Abre uma porta trancada por missão, sem teste. |
| Anel de Sal Negro | +2 em ataques; não sai do dedo; perde 1 PV por rodada de combate (`maldicao`). |
| Livro-Caixa | Item de história: revela segredos de NPCs. Generalizar o uso da missão do Mercado de Sal. |
| O Corvo-Marinho | Navio/montaria nas sagas: viajar entre lugares do mapa da saga; tripulação como NPCs. |
| Conjuntos | Já existe; criar novos conjuntos ligados aos itens acima (forjados em caçadas da maré). |

## Etapa 5: fontes de poder no mundo

Hoje só se aprende pela Via e por pergaminho. Acrescentar, como já previsto em `docs/tecnicas.md`:

- **Instrutores** (NPCs de cidade que ensinam por Runas ou por missão);
- **Ruínas e chefes** como fonte de descoberta (recompensa de missão e de ato de saga);
- **Especializações por subclasse** (cada subclasse destrava 1 ou 2 itens das Etapas 1 a 3);
- **Recompensas das sagas e campanhas**: cada história nova declara quais poderes e itens pode dar, para nada ficar solto.
- Uma tabela única em `docs/poderes.md` de **onde cada poder vem**: criação, nível, Via, subclasse, pergaminho, instrutor, missão, saga ou caçada.

## Etapa 6: poderes iniciais pela busca de personagem (AniList)

**Como é hoje:** na criação, o jogador digita um personagem de referência (ex.: "Naruto"). O jogo busca no AniList (`app/anilist.py`, rota `/api/referencias/anilist`) e escolhe um dos **25 arquétipos** de `data/arquetipos.json`, pelos `aliases` e pela descrição. O arquétipo já define raça, classe, subclasse, Via e atributos. Isso funciona para qualquer personagem do AniList, porque cada um cai num dos 25 tipos.

**O que acrescentar:** cada arquétipo ganha um **kit inicial de poderes** com as entradas das Etapas 1 a 4. O kit entra na ficha automaticamente quando a criação usa o arquétipo, e aparece na tela de revisão antes de confirmar, como "Seus poderes iniciais".

Regras:

- **Kit pequeno para não desequilibrar:** 1 fonte de poder, 1 habilidade e 1 técnica ou magia de círculo baixo (e, às vezes, 1 item comum). O resto vira a **trilha do arquétipo**: poderes sugeridos que destravam por nível, pela Via ou por missão (Etapa 5).
- **A referência só escolhe o tipo.** Na ficha entram só os nossos nomes. Nunca o nome do personagem pesquisado, nem as técnicas, golpes ou termos da obra. Os `aliases` continuam só para a busca, nunca exibidos; tirar deles qualquer termo protegido do `README.md` que apareça em texto visível.
- **Sem correspondência boa**, o jogo cai no arquétipo mais próximo pelos gêneros e pela descrição (como hoje) e mostra o kit desse arquétipo. O jogador pode trocar de arquétipo na revisão e o kit troca junto.
- **Personagem criado à mão** (sem busca) escolhe o arquétipo pela classe e subclasse e recebe o mesmo kit.
- **Fichas antigas:** um botão "Receber poderes do arquétipo" na ficha, uma vez só, para quem foi criado antes.
- Validar no carregamento: todo arquétipo tem kit, e todo id do kit existe nas Etapas 1 a 4.

Tabela inicial (proposta; ajustar no balanceamento e trocar os nomes conforme a revisão de nomes aprovada):

| Arquétipo | Fonte de poder | Habilidade | Técnica/magia | Trilha (por nível/missão) |
| --- | --- | --- | --- | --- |
| Ninja Sombrio | Fôlego | Lâmina na Sombra | Passo do Rasgo | Manto da Penumbra, Despertar, Pés de Gaivota |
| Rã-Sombra da Correnteza | Fôlego | Pés de Gaivota | Trovão de Maré | Lacre do Avesso, Aquarela Falsa |
| Lâmina Dupla | Arma de Nome | Corrente de Golpes | — | Resposta de Aço, Golpe Pleno |
| Guerreiro do Despertar | Despertar | Golpe Pleno | Brasa do Relento | Corrente de Golpes, Voto |
| Mago Elemental | Afinidade | Olho de Mestre | Brasa do Relento | Geada de Sal, Trovão de Maré, Território |
| Invocador de Sombras | Eco Invocado | Ordem de Marcha | Pergunta ao Eco | Território, Lacre do Avesso |
| Vampiro Devorador | Pacto do Avesso | Lâmina na Sombra | Voz do Farol | Pele Emprestada, Anel de Sal Negro (item) |
| Arqueiro | Marca de Linhagem | Olho de Mestre | — | Pés de Gaivota, Lâmina na Sombra |
| Paladino | Voto | Grito do Convés | Sutura de Sal | Muralha de Névoa, Círculo de Sal |
| Guardião de Ferro | Voto | Grito do Convés | Muralha de Névoa | Resposta de Aço, Ordem de Marcha |
| Curandeiro | Círculo de Sal | Ordem de Marcha | Sutura de Sal | Água do Relento (item), Muralha de Névoa |
| Ladino | Fôlego | Língua de Mercador | Manto da Penumbra | Lâmina na Sombra, Chave do Faroleiro (item), Máscara de Cera (item) |
| Berserker | Despertar | Golpe Pleno | — | Corrente de Golpes, Pacto do Avesso |
| Domador de Feras | Eco Invocado | Ordem de Marcha | Pele Emprestada | Olho de Mestre, Território |
| Druida da Terra | Afinidade | Olho de Mestre | Geada de Sal | Pele Emprestada, Círculo de Sal |
| Alquimista | Forja do Preço | Fio da Meada | Sutura de Sal | Água do Relento (item), Círculo de Sal |
| Guerreiro Sagrado | Voto | Resposta de Aço | — | Lacre do Avesso, Arma de Nome |
| Monge do Relâmpago | Fôlego | Corrente de Golpes | Trovão de Maré | Pés de Gaivota, Despertar |
| Bruxa do Pacto | Pacto do Avesso | Olho de Mestre | Voz do Farol | Território, Pergunta ao Eco |
| Mago de Barreiras | Território | Olho de Mestre | Muralha de Névoa | Ponteiro Parado, Lacre do Avesso |
| Pistoleiro de Engenho | Forja do Preço | Olho de Mestre | — | Pés de Gaivota, Saco do Contador (item) |
| Duelista | Arma de Nome | Resposta de Aço | — | Golpe Pleno, Voto |
| Caçador de Monstros | Afinidade | Olho de Mestre | Geada de Sal | Círculo de Sal, Fio da Meada |
| Cavaleiro Gigante | Despertar | Grito do Convés | Peso do Poço | Golpe Pleno, Voto |
| Cozinheiro de Batalha | Forja do Preço | Língua de Mercador | Sutura de Sal | Água do Relento (item), Ordem de Marcha |

Leitura das Marés e Chamado do Poço ficam para todos: a primeira como pergaminho na loja, o segundo como sistema geral de missões diárias. Itens lendários (Bússola que Mente, As Sete Marés, Lâmina do Primeiro Farol, Carta que Respira, Livro-Caixa, O Corvo-Marinho) nunca entram no kit inicial: só vêm da história.

Testes da Etapa 6:

- buscar "ninja" e outros `aliases` cai no arquétipo certo e a ficha criada tem o kit;
- o texto visível da ficha não contém o nome pesquisado nem termos protegidos;
- trocar de arquétipo na revisão troca o kit;
- a ficha antiga recebe o kit uma vez só;
- todo arquétipo tem kit válido.

## Como entregar

- Uma etapa por branch e por pedido de "pode subir": `feat/motor-condicoes`, `feat/fontes-de-poder`, `feat/magias`, `feat/habilidades`, `feat/itens-lendarios`, `feat/fontes-no-mundo` e `feat/kit-do-arquetipo`. A Etapa 6 depende das Etapas 0 a 4; pode ir junto com a 5.
- Em cada etapa: testes do motor com semente fixa, um teste que varre os termos proibidos, a documentação atualizada (`docs/tecnicas.md`, `docs/regras.md`, `docs/equipamentos.md` e `docs/poderes.md`) e conferência no preview (aba Técnicas, mochila, uma missão e um duelo).
- **Balanceamento:** registrar em `docs/poderes.md` o custo de PE, os usos e o dano de cada entrada. Rodar `app/simular.py` (ou o equivalente) para comparar o dano por rodada antes e depois.
- **Pronto quando:** as 48 entradas de `arquetipos.json` estão implementadas (ou justificadas como "fica para depois" em `docs/poderes.md`), cada uma com fonte no mundo, os 25 arquétipos da criação dão o kit inicial automaticamente, os nomes passaram pela revisão (no máximo 1 em 5 com vocabulário de mar, aprovados pelo usuário), testes passando, nenhum termo protegido no jogo e o usuário tendo aprovado cada etapa.
