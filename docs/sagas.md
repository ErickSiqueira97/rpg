# Sagas

Sagas são campanhas longas em atos e ficam **separadas das missões**:
- elas têm a própria área "Saga" no lobby e a rota `/api/campanhas`;
- os atos não entram em `/api/missoes`;
- cada ato é jogado como uma aventura do tipo `saga`.

O código está em `app/sagas.py` (a Cicatriz e o motor da campanha), `app/saga_colmeia.py`, `app/saga_retrato.py`, `app/saga_urdume.py`, `app/saga_ferrugem.py`, `app/saga_areal.py`, `app/saga_eras.py` e `app/engine/sagas_motor.py` (regras de motor das sagas 2 e 3).

## Saga 1 — A Cicatriz do Multiverso

Mistério e fantasia cósmica. Várias forças tentam controlar algo que nenhuma delas compreende por inteiro.

**Decisões de mitologia:**
- A Primeira Interferência foi uma combinação de artefato, ritual e manipulação (a Costura).
- Os mundos têm histórias próprias, e alguns são conectados.
- Os protagonistas são aventureiros comuns.

### Nomes (todos com significado)

**Mitologia**

| Nome | Significado |
| --- | --- |
| Véu, Nó Primordial, Cicatriz | O tecido que separa os mundos, onde os fios se embolaram e o que ficou. |
| A Costura | A Primeira Interferência. |
| Fuso Sem-Fim | O artefato que puxa os fios do Véu. |
| Bastidor | O aro que mantém o tecido esticado. Também é "o que fica por trás da cena". |
| Desfiadora | Uma coisa feita de fios soltos que puxa e não corta. |
| Anacronte | *ana-* (contra) + *khronos* (tempo) + *arkhon* (o que governa). Só assina "A." em registros do futuro. A natureza dele fica para as próximas sagas. |

**Pessoas e grupos**

| Nome | Significado |
| --- | --- |
| Ordem do Limiar | Limiar é a soleira entre dois lugares. É a guilda que cartografa dungeons. |
| Severina Prumo | Mestra da Ordem: severa, e reta como o prumo. Em segredo, é aliada da Dama Esquadria (o prumo e o esquadro são ferramentas do que é reto). |
| Tácito Rubrica | Arquivista. Tácito é "o que se cala" e também o historiador romano. Rubrica é a assinatura que garante um registro. |
| Horácia Vau | Líder da Expedição Clepsidra. Carrega *hora* no nome, e vau é a travessia de um rio. |
| Lucrécio Dízimo e Companhia Fiel da Balança | Lucro no nome e a décima parte no sobrenome. O fiel é o ponteiro da balança, e a ironia é que eles não são fiéis. |
| Vesta Rescaldo | Bibliotecária de Cinzário. Vesta é a deusa do fogo do lar, e rescaldo é o que sobra depois do incêndio. |
| Dom Entrelinha | Emissário dos Manipuladores. A verdade dele está nas entrelinhas. |
| Dama Esquadria | Emissária dos Arquitetos. Esquadria é o ângulo reto, o corte exato. |
| Senhor Fastio | Emissário dos Devoradores. Fastio é falta de apetite, e ele está sempre com fome. |

**Lugares e criaturas**

| Nome | Significado |
| --- | --- |
| Expedição Clepsidra | A clepsidra é o relógio de água. |
| Poço do Avesso | O avesso do tecido é onde aparecem as costuras. Quem desce sente que sobe. |
| Salinas do Relento | Relento é o sereno da noite ao ar livre. |
| Vigia Treze-Badaladas | Um sino que bate uma hora que não existe. |
| Traça do Véu | A traça come pano, e esta come o tecido da realidade. |
| Metrônomo | Mundo de engrenagens em que o tempo é racionado. |
| Aquarela | Mundo em que a magia corre como água colorida. |
| Cinzário | Cinza, cenário e cinerário. Em segredo, é a Véspera de outra linha do tempo. |
| Cobrador de Horas | Cobra de cada viajante o tempo gasto no Avesso. |
| Arauto do Fastio | O mensageiro do Senhor Fastio. |

### Os seis atos (todos jogáveis)

| Ato | Nível | Lugar | Segredo (NPC com pistas) | Inimigo final |
| --- | --- | --- | --- | --- |
| I — O mundo das masmorras | 1 | Véspera e Salinas | Lucrécio, receptador da Clepsidra | — |
| II — A masmorra impossível | 2 | Poço do Avesso | Agente da Fiel da Balança (se o caderno foi vendido) | Vigia Treze-Badaladas |
| III — A realidade começa a falhar | 3 | Véspera | O pregoeiro é um Tácito de outra linha do tempo | Traça do Véu |
| IV — Os outros mundos | 4 | Metrônomo, Aquarela, Cinzário | Viajante de capa de relógios (agente de Dom Entrelinha) | Cobrador de Horas |
| V — A guerra das intenções | 4 | Véspera e o farol | Severina, aliada secreta da Dama Esquadria | Arauto do Fastio |
| VI — A primeira contenção | 5 | O Nó Primordial | — | A Desfiadora |

- Todo inimigo final pode ser vencido, contornado ou convencido.
- Cada ato exige o anterior concluído pelo mesmo personagem.
- A cena final do Ato VI traz o documento assinado "A.": "A primeira ruptura foi apenas uma tentativa. A próxima não precisará de uma dungeon."

### Segredo × visível

A **bíblia do mestre** vai só para o narrador, e o segredo de cada ato fica no NPC daquele ato. O jogador vê:
- a premissa;
- os atos liberados;
- as revelações conquistadas;
- as decisões;
- a relação com os recorrentes;
- a reputação com os grupos que já encontrou.

## Fio da Campanha: como os atos se ligam

O servidor carrega a saga de um ato para o outro. A IA não decide nada aqui: ela narra o que o motor fixou.

| Peça | O que é |
| --- | --- |
| **Elenco recorrente** | Severina, Tácito, Horácia, Lucrécio e Vesta. Cada um tem uma relação com o protagonista (de −3 a +3) e lembranças do que presenciou, vindas da Memory Engine. Só conta uma disposição que **mudou** no ato. |
| **Marcas** | Decisões lidas no fim do ato. O **estado do motor decide** (com quem o objeto ficou, NPC desmascarado, inimigo poupado ou destruído). O texto do desfecho só vale quando o estado não diz nada. |
| **Reputação** | Ordem do Limiar, Fiel da Balança, Povo de Véspera, Sobreviventes de Cinzário, Dom Entrelinha, Dama Esquadria e Senhor Fastio. |
| **Entrada** | Regras "se X aconteceu antes, então Y" ao abrir o ato: pista, recorrente presente, objeto com o protagonista, NPC rival com segredo ou nota para o narrador. |
| **Memória inicial** | As decisões anteriores entram como fatos confirmados permanentes. As lembranças dos recorrentes entram como conhecimento deles, com a origem "Ato N". |

### Escolhas e consequências

**Fim do Ato I**

| Escolha | Consequência no ato seguinte |
| --- | --- |
| Caderno com a Ordem | Tácito vai junto ao Poço, e você começa com uma pista. |
| Caderno vendido | Um agente secreto da Fiel da Balança entra no Poço antes de você. |
| Caderno com o protagonista | Você entra com ele, e ele traz uma pista. |
| Lucrécio desmascarado | A Fiel da Balança passa a ser inimiga. |

**Fim do Ato II**

| Escolha | Consequência no ato seguinte |
| --- | --- |
| Vigia poupado | Um sino bate treze vezes antes de cada falha em Véspera. |
| Vigia destruído | As falhas chegam sem aviso. |
| Registro guardado | Páginas novas aparecem nele. |
| Registro destruído | As cinzas voltam inteiras. |
| Registro com a Ordem | A Ordem já sabe do pregoeiro. |
| Horácia resgatada | Ela acompanha você daí em diante. |

**Fim do Ato III**

| Escolha | Consequência no ato seguinte |
| --- | --- |
| Avisar a cidade | O povo confia em você, mas a Ordem não. |
| Guardar segredo | Severina confia em você e te dá o mapa das dobras. |
| Isolar o cais | — |
| Atravessar o cais | Você já sabe o primeiro passo do outro lado. |
| Traça poupada | Ela mostra onde o tecido está podre. |
| Traça destruída | Os rasgos crescem: é mau presságio. |
| Pregoeiro reconhecido | Ele reconhece Cinzário. |

**Fim do Ato IV**

| Escolha | Consequência no ato seguinte |
| --- | --- |
| Promessa a Cinzário | Vesta vem ajudar. |
| Trazer refugiados | O povo de Véspera fica com medo. |
| Levar o arquivo | Cinzário vira inimigo, mas o arquivo traz o retrato das três figuras. |
| Pagar o Cobrador com tempo | Dom Entrelinha sabe quanto você pagou. |
| Desmascarar o espião | Você descobre o nome de Dom Entrelinha. |

**Fim do Ato V**

| Escolha | Consequência no ato seguinte |
| --- | --- |
| Confiar em Dom Entrelinha | Ele ajuda no Nó, com um custo escondido. |
| Confiar na Dama Esquadria | Ela ajuda no Nó, com um custo escondido. |
| Confiar no Senhor Fastio | Ele ajuda no Nó, com um custo escondido. |
| Não confiar em ninguém | Você decide sem cobrança, e os três ficam ofendidos. |
| Severina exposta | Ela desce ao Nó por conta própria. |

**Fim do Ato VI**

O destino do Nó (estabilizado, destruído, alterado ou entregue) e o destino da Desfiadora ficam gravados para a Saga 2.

### Peças novas do motor (Fase 1)

Genéricas: qualquer saga pode usar, e campos ausentes valem o padrão (nada muda na Cicatriz).

| Peça | O que é |
| --- | --- |
| **Contadores** | `campanhas[saga].contadores`: números (ou listas) que o motor soma no fim de cada ato (`app/engine/sagas_motor.atualizar_contadores`). Hoje: `enxameAprendeu`, `tintaNaPele`, `lembrancasApagadas`, `planosOuvidos`, `ouvidosCobertos`. |
| **Condições novas** | Na entrada: `{"contador": (nome, op, alvo)}` e `{"todas": (...)}`. Nas marcas: `{"mundo": (chave, valor)}` (estado do mundo no fim do ato) e `bloqueadaSe` (a marca não vale se a condição for verdadeira). |
| **Efeito `escalar`** | Na entrada do ato: soma vida e ataque a um inimigo, com teto de +30 de vida e +4 de ataque somados. |
| **`Ato.mundo`** | Estado de motor que o ato liga ao abrir: `enxame` (quais inimigos aprendem), `zonaOuvida`, `tintaDisponivel`. |
| **Grupos por saga** | `Saga.grupos`: cada saga tem os próprios grupos de reputação. |

## Saga 2 — A Colmeia de Bronze

Mistério e ficção de engrenagens no Metrônomo (`app/saga_colmeia.py`). Fontes misturadas (só esqueleto): a colônia de insetos que aprende com a presa, a herdeira que comanda o enxame e uma cidade de relógios que decide parar tudo. A rainha é uma pessoa, não um monstro: dá para negociar.

**Regra própria: o enxame aprende.** Todo inimigo do enxame guarda o tipo de dano que sofreu. No ato seguinte, o enxame inteiro resiste a esses tipos (até quatro). Quem vence sem lutar não ensina nada. A Pêndula Desperta, no Ato VI, escala por marca violenta e por enxame treinado (3 tipos ou mais).

| Ato | Nível | Lugar | Segredo (NPC com pistas) | Inimigo final | Decisão final |
| --- | --- | --- | --- | --- | --- |
| I — As ferramentas que somem | 1 | Oficina do Escapo | Tobias entrega peças ao enxame | — | Destino do aprendiz |
| II — O Fundo das Engrenagens | 2 | Fundo das Engrenagens | A batedora dos limadores | Zangão Afinador | Destino do mapa do ninho |
| III — O enxame aprende | 3 | Rua das Fundições | O fundidor que alimenta o enxame | Soldado de Mil Ofícios | Destino da fundição |
| IV — O Favo de Bronze | 4 | O Favo de Bronze | Pêndula, a herdeira | Guarda do Favo | Destino do encontro com a herdeira |
| V — A Ordem de Parar | 4 | Casa das Horas | O escrivão da Casa | Carrilhão de Guerra | Destino da Ordem de Parar |
| VI — O Selo do Compasso | 5 | O Selo do Compasso | — | Pêndula Desperta | Destino do Mecanismo-Mãe |

- **Elenco:** Ambrósio Escapo (relojoeiro mudo), Pêndula (a herdeira do enxame), Aurélio Corda (intendente da Casa das Horas), Brígida Lima (chefe dos Limadores).
- **Grupos:** Casa das Horas, Limadores, Colmeia.
- **Recompensas:** as Vestes do Compasso peça a peça (III chapéu, IV luvas e o Diário do Relojoeiro Mudo, V botas, VI casaco).
- **Escolhas que pesam no fim:** zangão, guarda ou herdeira destruídos e a Ordem cumprida deixam a Pêndula mais forte; herdeira ouvida com o enxame pouco treinado abre a negociação no Ato VI.

## Saga 3 — A Cidade Sem Retrato

Mistério e fantasia de cores na Aquarela (`app/saga_retrato.py`). Fontes misturadas (só esqueleto): a utopia em que o poder apaga quem você era, as ilhas suspensas com um falso deus que ouve tudo e a cidade de cima e de baixo com duas irmãs em lados opostos. A tinta tira memória, não sanidade.

**Regras próprias:**
- **Tinta na pele.** Nos atos II a V, "bebo a tinta" dá vantagem no próximo teste e apaga uma lembrança (fato travado, o narrador não devolve). Uma dose por ato, até 3. Com 3 doses, quebrar os potes no fim deixa de ser possível.
- **Ouvidos pintados.** Nos atos III e V, dizer um plano em voz alta perto das paredes conta para o Ouvinte. Cobrir os ouvidos pintados cala as paredes naquele ato.
- O Ouvinte, no Ato VI, escala por tinta na pele, por plano ouvido e se Tancredo foi exposto. Com as duas irmãs Vernis do lado do protagonista (relação 1 ou mais), ele pode ser convencido.

| Ato | Nível | Lugar | Segredo (NPC com pistas) | Inimigo final | Decisão final |
| --- | --- | --- | --- | --- | --- |
| I — A moedora sem nome | 1 | A Borra | Dona Guache vende pigmento adulterado | — | Destino do pigmento adulterado |
| II — O elevador de tinta | 2 | O elevador de tinta | O guarda é um grevista disfarçado | Guardião de Vitral | Destino do grevista disfarçado |
| III — As paredes ouvem | 3 | Vitrália | Íris pinta os ouvidos sem saber | Borrão Faminto | Destino dos ouvidos pintados |
| IV — A greve | 4 | A Borra e a ponte de vidro | Sépia planeja derrubar a ponte | — (sem chefe: negociar, sabotar ou fugir) | Destino da ponte de vidro |
| V — O ateliê do Ouvinte | 4 | O Ateliê do Ouvinte | Tancredo é o Ouvinte | Retrato Vivo | Destino de Tancredo |
| VI — A moldura do céu | 5 | A Moldura do Céu | — | o Ouvinte | Destino dos potes de tinta |

- **Elenco:** Íris Vernis (pintora do Ateliê), Sépia Vernis (líder da greve), Dona Guache (vendedora da Borra), Tancredo Gesso (restaurador do Ateliê).
- **Grupos:** Galeria Alta, Greve da Borra, Ateliê do Ouvinte.
- **Recompensas:** II Gibão de Borrão, IV Manual da Moldura, V a Moldura que Prende (amaldiçoada), VI Sexta Porta.

## Fase C4 — as 5 sagas do nível 5 ao 20

As cinco sagas da Fase C4 continuam a Saga 1. O documento assinado "A." dizia que a próxima ruptura não precisaria de uma dungeon: cada saga é uma tentativa nova, maior que a anterior, até o rank S. Cada uma mistura pelo menos duas fontes de `docs/referencias` (só no comentário do módulo) e passa no teste do disfarce.

**Fios entre sagas.** A entrada de um ato pode ler as marcas que o mesmo personagem deixou em outra saga: `{"outraSaga": (saga_id, marca)}`. `contexto_campanha` junta essas marcas em `outrasSagas`, só para leitura. Há também `{"nenhuma": (...)}`, o contrário de `todas`.

### Saga 4 — O Cerco de Urdume (rank C, níveis 5 a 8)

Mistério e fantasia de cerco em Urdume (`app/saga_urdume.py`). Fontes misturadas (só esqueleto): a cidade presa atrás de muralhas contra criaturas de fora, com a verdade guardada embaixo da terra e o inimigo que vira gente; e o ritual que usa uma cidade inteira, com dois irmãos tentando consertar um erro. As muralhas são tecidas com anos de vida, e os vultos da planície são moradores desfiados.

**Fio da Saga 1:** cartas assinadas "A." ensinam a Tecelã-Mor a amarrar os três anéis de muralha num nó, fazendo de Urdume uma porta entre os mundos sem dungeon. Desfiadora contida ou destruída na Cicatriz muda a entrada do Ato I; Nó destruído deixa a Urraca mais forte no Ato VI (+6 de vida); Bastidor reforçado dá uma pista.

| Ato | Nível | Lugar | Segredo (NPC com pistas) | Inimigo final | Decisão final |
| --- | --- | --- | --- | --- | --- |
| I — A fileira que desfiou | 5 | Anel de Dentro | Bento puxou a fileira para devolver os anos da irmã | — | Destino do aprendiz Bento |
| II — A Planície Cardada | 6 | Planície Cardada | O sargento visita o pai desfiado | Novelo Errante | Destino do fio de nome |
| III — Teodoro, que lembra | 6 | Portão de Fora | A escrivã apaga os nomes do Livro dos Anos | Sentinela de Fio-Duro | Destino de Teodoro |
| IV — A Adega do Novelo | 7 | Adega do Novelo | A fiandeira recebe as cartas de A. | Guardiã do Livro | Destino do Livro dos Anos |
| V — A noite da Laçada | 7 | Anel do Meio | O capitão Rufino foi pago em anos | Tear de Guerra | Destino da Laçada |
| VI — O nó sem masmorra | 8 | Praça do Fuso | — | Urraca Enovelada | Destino das muralhas |

- **Elenco:** Dália Cardoso (guarda da muralha), Bento Cardoso (aprendiz de tecelão), Urraca Fiandeira (Tecelã-Mor), Teodoro Linho (o Desfiado que lembra), Rufino Ameia (capitão da Guarda).
- **Grupos:** Tecelãs do Fuso, Guarda da Muralha, os Desfiados.
- **Poupar muda o final:** com Teodoro acolhido e a Laçada sem se completar, a Urraca pode ser desamarrada sem luta. Novelo destruído, Teodoro entregue e Laçada completa deixam a Urraca mais forte.
- **Recompensas:** a Malha de Urdume (rara, só de história), uma peça por ato do III ao VI: capuz, luvas, botas e manto, cada uma +1 numa perícia ou salvaguarda.
- **Rank:** o Ato 1 pede rank C da Guilda.

### Saga 5 — A Coroa de Ferrugem (rank B, níveis 8 a 11)

Guerra e fantasia sombria no Gume (`app/saga_ferrugem.py`). Fontes misturadas (só esqueleto): o bando de mercenários com uma líder ambiciosa, a subida e a traição que sacrifica o bando; e as casas nobres disputando o trono enquanto uma ameaça antiga desce do norte. O trono é uma coroa que enferruja quem a usa, e a neve do norte é a cinza de um mundo que ainda vai acabar.

**Fios das sagas anteriores:** "A terceira já tem coroa", dizia a carta de Urdume. Moedas riscadas com "A." pagam a Companhia e trazem o pacto. Muralhas de Urdume desfeitas ou Urraca desamarrada mudam o Ato I; Nó alterado na Cicatriz dá uma pista no Ato IV; muralhas deixadas com as Tecelãs deixam Isolda mais forte no Ato VI.

| Ato | Nível | Lugar | Segredo (NPC com pistas) | Inimigo final | Decisão final |
| --- | --- | --- | --- | --- | --- |
| I — A Companhia do Fio Rubro | 8 | Acampamento da Companhia | O porta-estandarte espiona para a Casa Varanda | — | Destino do porta-estandarte |
| II — O cerco de Pedralva | 9 | Castelo de Pedralva | O intendente é irmão bastardo do velho rei | Cavaleiro de Lingote | Destino da cidade de Pedralva |
| III — A coroa que enferruja | 9 | Cratera do Rei | O ferreiro viu o último rei enferrujar | Vulto de Ferrugem | Destino da Coroa de Ferrugem |
| IV — O Inverno sem Data | 10 | Passo da Geada | Brunilde sabe que a neve vem do futuro | Cavaleiro de Geada Futura | Destino da trégua com o Norte |
| V — O banquete das casas | 10 | Salão das Bigornas | Cosme achou a carta do pacto | Carrasco da Ferrugem | Destino do pacto de Isolda |
| VI — O eclipse rubro | 11 | Forja do Trono | — | Isolda Enferrujada | Destino final da coroa |

- **Elenco:** Isolda Rubra (capitã), Cosme Arnela (sargento), Gaspar Morgado (duque), Leonor Varanda (rainha-viúva), Brunilde (vidente do Norte).
- **Grupos:** Companhia do Fio Rubro, Casa Morgado, Casa Varanda, o Povo do Norte.
- **Poupar muda o final:** com Pedralva poupada e o pacto conversado a sós, Isolda pode ser convencida a tirar a coroa. Saque, coroa com Isolda, pacto ajudado e Carrasco destruído a deixam mais forte.
- **Recompensas:** o Arnês do Fio Rubro (raro, só de história), uma peça por ato do III ao VI: elmo, braçadeiras, grevas e capa.
- **Rank:** o Ato 1 pede rank B da Guilda.

### Saga 6 — O Herdeiro da Areia Lenta (rank A, níveis 11 a 14)

Intriga e fantasia do deserto no Areal das Horas (`app/saga_areal.py`). Fontes misturadas (só esqueleto): a família que recebe uma terra valiosa como armadilha e o herdeiro que foge para o deserto e vira líder profético; e o príncipe exilado que ganha o poder de mandar, lidera uma rebelião de máscara e tem um plano final de sacrifício. A areia é tempo, a voz é uma palavra escrita na língua, e cada ordem apaga alguém da memória do herdeiro.

**Fios das sagas anteriores:** "A quarta terá um herdeiro", dizia a moeda do Gume. Quem assina "A." escreve a Voz de Mando na língua de Ciro. Coroa quebrada ou Isolda salva no Gume mudam o Ato I; muralhas justas em Urdume dão uma pista no Ato III; Isolda rainha deixa Ciro mais forte no Ato VI; confiar em Dom Entrelinha no Nó traz uma revelação sobre quem é "A.".

| Ato | Nível | Lugar | Segredo (NPC com pistas) | Inimigo final | Decisão final |
| --- | --- | --- | --- | --- | --- |
| I — O feudo envenenado | 11 | Palácio de Vidraça | Tadeu trai a casa para salvar a filha | — | Destino de Tadeu, o traidor |
| II — A noite das areias | 12 | Muralhas de Vidraça | O guia serve aos dois lados | Capitão-Lâmina de Bragante | Destino do herdeiro |
| III — Os Errantes do Vidro | 12 | Acampamento dos Errantes | Mãe Cascalho inventou a profecia | Escaravelho das Horas | Destino da profecia |
| IV — O Sem-Rosto | 13 | Mina de Vidro Fundo | Ilda também usa a máscara | Comandante de Vidro | Destino da Voz de Mando |
| V — O Conselho dos Ponteiros | 13 | Paço dos Ponteiros | Ilda sabe do plano final | Guarda-Mor dos Ponteiros | Destino do plano final de Ciro |
| VI — A Grande Ampulheta | 14 | A Grande Ampulheta | — | Ciro, o Herdeiro Mandante | Destino da Grande Ampulheta |

- **Elenco:** Ciro Alvarenga (o herdeiro e o Sem-Rosto), Ilda Gaveta (tutora), Mãe Cascalho (Errantes do Vidro), Tadeu Grão (Mestre Ampulheiro), Leocádia Bragante (matriarca rival).
- **Grupos:** Casa Alvarenga, Casa Bragante, os Errantes do Vidro, o Conselho dos Ponteiros.
- **Poupar muda o final:** quem impediu o sacrifício e não deixou a Voz com Ciro pode trazê-lo de volta pelo último nome que ele lembra. Profecia mantida, Voz mantida, plano ajudado e Comandante morto o deixam mais forte.
- **Recompensas:** o Traje de Vidro Soprado (épico, só de história; a raridade marca a coleção, cada peça dá +1), uma peça por ato do III ao VI: lenço, luvas, sandálias e manto.
- **Rank:** o Ato 1 pede rank A da Guilda.

### Saga 7 — As Seis Eras de Véspera (rank A, níveis 14 a 17)

Mistério e fantasia do tempo em Véspera (`app/saga_eras.py`). Fontes misturadas (só esqueleto): o grupo que viaja entre eras para impedir o fim do mundo, com companheiros de outras épocas; e o vilão que junta seis peças para mudar tudo, os heróis que falham e a virada com volta no tempo e sacrifício. As peças são os seis Fios-Mestres do Véu, e o veículo é a Clepsidra Andante.

**A revelação:** Anacronte é Tácito Rubrica de uma linha do tempo que acabou, o último arquivista da Ordem do Limiar. Ele voltou do fim, ao contrário, para desfazer a Costura, e Urdume, o Gume e o Areal eram ensaios. Ele não fez a Costura: "foi feita por três". A última página aponta para o Avesso (Saga 8).

**Fios das sagas anteriores:** Bastidor reforçado na Cicatriz e Ampulheta virada no Areal mudam o Ato I; Desfiadora destruída aparece no Ato III; cada ensaio de Anacronte que deu certo (Laçada completa em Urdume, Isolda rainha no Gume, Ampulheta selada no Areal) soma +6 de vida a ele no Ato VI.

| Ato | Nível | Lugar | Segredo (NPC com pistas) | Inimigo final | Decisão final |
| --- | --- | --- | --- | --- | --- |
| I — O arquivo que lembra amanhã | 14 | Arquivo da Ordem | O guarda recebe bilhetes do futuro | — | Destino da Clepsidra Andante |
| II — A Véspera da fundação | 15 | Véspera da fundação | A fundadora esconde o Fio do Começo | Sentinela do Primeiro Dia | Destino da pedra fundamental |
| III — A Véspera que caiu | 15 | Véspera que caiu | Nina foi mandada por Anacronte | Coletor de Fios | Destino de Nina Depois |
| IV — A torre do relógio partido | 16 | Torre do Relógio Partido | Horácia sabe o preço da última viagem | Mão de Anacronte | Destino do último Fio-Mestre |
| V — O dia em que tudo parou | 16 | Véspera parada | Brás pode se apagar para o tempo voltar | Eco do Protagonista | Destino do sacrifício |
| VI — Anacronte | 17 | Arquivo do Último Dia | — | Anacronte, o Arquivista do Fim | Destino dos Fios-Mestres |

- **Elenco:** Horácia Vau (guardiã da Clepsidra, da Saga 1), Brás Ontem (escudeiro da fundação), Nina Depois (catadora da Véspera que caiu), Anacronte, Prior Cândido Esteio (prior do Arquivo da Ordem).
- **Grupos:** Ordem do Limiar, os viajantes das eras, os servos de Anacronte.
- **Poupar muda o final:** com o Eco poupado e o último Fio inteiro, Anacronte pode ser convencido a soltar os Fios. Fio do Começo levado, Nina entregue, Eco e Mão destruídos o deixam mais forte.
- **Recompensas:** o Relicário das Eras (épico, só de história), uma peça por ato do III ao VI: diadema, luvas, botas e manto.
- **Rank:** o Ato 1 pede rank A da Guilda.

### Saga 8 — O Avesso da Costura (rank S, níveis 17 a 20)

Fantasia cósmica e decisão final, no Avesso e em Véspera (`app/saga_avesso.py`). Fecha o arco do "A.". Fontes misturadas (só esqueleto): o reino em ruína depois que uma ordem quebrou, com senhores que guardam fragmentos, a história contada pelos itens e a escolha do fim; e as ameaças únicas que chegam uma de cada vez, com a organização que protege a cidade escondendo um plano próprio. Os fragmentos são do Fuso Sem-Fim, os senhores são os três emissários da Saga 1 e as ameaças são os Arautos do Avesso.

**A revelação:** a Costura foi feita pelos Manipuladores, Arquitetos e Devoradores, e a mentira foi de Dom Entrelinha: disse aos outros dois que o ritual fecharia o Véu, e ele o abriu. A Guilda do Arremate foi fundada por um conselho secreto para dar o último ponto e fechar o Véu para sempre. No fim, o protagonista decide o destino do Véu: descosturar (os mundos se misturam), arrematar (cada mundo fica sozinho) ou recoser com folga (as travessias continuam, só com consentimento).

**Fios das sagas anteriores:** Anacronte poupado ou os Fios com a Ordem mudam o Ato I; os favores dados aos emissários no Nó da Cicatriz mudam os Atos II a IV; as Muralhas desfeitas em Urdume aparecem no banquete; Ciro salvo no Areal ajuda nos Atos II e VI; a Coroa quebrada no Gume manda a Companhia do Fio Rubro; os Fios com Anacronte somam +6 de vida à Costura Viva.

| Ato | Nível | Lugar | Segredo (NPC com pistas) | Inimigo final | Decisão final |
| --- | --- | --- | --- | --- | --- |
| I — O primeiro Arauto | 17 | Guilda do Arremate | O escrivão serve ao Conselho do Arremate | — | Destino da página de Anacronte |
| II — A corte das Entrelinhas | 18 | Corte das Entrelinhas | O copista passou a limpo a mentira da Costura | Arauto das Entrelinhas | Destino do primeiro fragmento do Fuso |
| III — A cidade em esquadro | 18 | Cidade em Esquadro | A aprendiz sabe o preço do recorte | Arauto do Esquadro | Destino do segundo fragmento do Fuso |
| IV — O banquete sem fim | 19 | Banquete sem Fim | O convidado sabe por que Fastio tem fome | Arauto da Fome | Destino do terceiro fragmento do Fuso |
| V — O plano do Arremate | 19 | Cofre dos Fundadores | Quitéria leu o livro do Conselho | Balança de Aferição Desperta | Destino do plano do Arremate |
| VI — A Costura | 20 | Nó Primordial | — | A Costura Viva | Destino do Véu e do Fuso |

- **Elenco:** Quitéria Alinhavo (atendente do balcão da Guilda), Dom Entrelinha, Dama Esquadria e Senhor Fastio (os emissários da Saga 1), Tácito Rubrica (o arquivista desta linha do tempo).
- **Grupos:** Guilda do Arremate, os Manipuladores, os Arquitetos, os Devoradores.
- **Poupar muda o final:** com os três Arautos poupados e sem apoio ao arremate, a Costura Viva aceita ser mexida sem luta. Cada Arauto destruído, o apoio ao arremate e os Fios com Anacronte a deixam mais forte.
- **Recompensas:** o Arremate do Avesso (épico, só de história), uma peça por ato do III ao VI: luvas, capuz, botas e manto.
- **Rank:** o Ato 1 pede rank S da Guilda. O Ato 6 leva o herói ao nível 20, o teto do jogo.

### Mapas e validador

- Cada saga tem o próprio mapa (`MAPA_DA_SAGA` em `app/mapas.py`: `saga-1`, `saga-colmeia-de-bronze`, `saga-cidade-sem-retrato` e um `saga-<id>` por saga da Fase C4) e cada ato tem `data/mapas/missao-<roteiro>.json`.
- `app/validar_historias.py` confere todo roteiro antes de publicar: campos obrigatórios, um marco final que cita o objeto da decisão, inimigo final na faixa do nível (vida de 4×nível a 10×nível+2; CA de 10 a 12+nível), marcas apontando para elenco e grupos que existem, mapa completo e nenhum termo protegido de `docs/referencias/README.md` (via `app/termos.py`).
- Ensaio automático: `tests/test_fase1_sagas_api.py` joga as Sagas 2 e 3 inteiras pela API, ato por ato, com o narrador falso, e `tests/test_sagas_c4.py` faz o mesmo com as sagas da Fase C4. `tests/test_fase1_regras.py` cobre as regras novas.

## Relatos dos jogadores

O botão **"✎ Relatar"**, no topo da página, envia um bug, uma melhoria ou uma ideia para `/api/feedback`. Se o jogador estiver numa aventura, o servidor guarda junto o título, o roteiro, o número de mensagens e o local, nunca os segredos. O limite é de 20 relatos por jogador por dia.

Para ler os relatos, no Console do Easypanel:

```sh
python -m app.feedback_admin --limite 50
python -m app.feedback_admin --tipo bug
```
