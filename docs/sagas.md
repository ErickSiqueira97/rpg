# Sagas

Sagas são campanhas longas em atos e ficam **separadas das missões**:
- elas têm a própria área "Saga" no lobby e a rota `/api/campanhas`;
- os atos não entram em `/api/missoes`;
- cada ato é jogado como uma aventura do tipo `saga`.

O código está em `app/sagas.py`.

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
| I — O mundo das dungeons | 1 | Véspera e Salinas | Lucrécio, receptador da Clepsidra | — |
| II — A dungeon impossível | 2 | Poço do Avesso | Agente da Fiel da Balança (se o caderno foi vendido) | Vigia Treze-Badaladas |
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

## Relatos dos jogadores

O botão **"✎ Relatar"**, no topo da página, envia um bug, uma melhoria ou uma ideia para `/api/feedback`. Se o jogador estiver numa aventura, o servidor guarda junto o título, o roteiro, o número de mensagens e o local, nunca os segredos. O limite é de 20 relatos por jogador por dia.

Para ler os relatos, no Console do Easypanel:

```sh
python -m app.feedback_admin --limite 50
python -m app.feedback_admin --tipo bug
```
