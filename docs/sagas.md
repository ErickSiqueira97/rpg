# Sagas

Sagas são campanhas longas em atos e ficam **separadas das missões**:
- elas têm a própria área "Saga" no lobby e a rota `/api/campanhas`;
- os atos não entram no catálogo `/api/missoes`;
- cada ato é jogado como uma aventura do tipo `saga`.

O código está em `app/sagas.py`.

## Saga 1 — A Cicatriz do Multiverso

Mistério e fantasia cósmica. Várias forças tentam controlar algo que nenhuma delas compreende por inteiro.

### Decisões de mitologia (fechadas)

| Decisão | Escolha |
| --- | --- |
| Primeira Interferência | Combinação de artefato, ritual e manipulação, chamada "a Costura". |
| Mundos | Têm histórias próprias, e alguns têm origens conectadas. |
| Protagonistas | Aventureiros comuns, sem destino escolhido. |
| Entidade misteriosa | **Anacronte**, no lugar de "Sauleb". |

**Anacronte** vem do grego *ana-* ("contra, para trás") + *khronos* ("tempo") + *arkhon* ("o que governa"): "aquele que governa a partir de fora do tempo". Na Saga 1, ele só aparece como a assinatura "A." em registros de coisas que ainda não aconteceram. A natureza dele fica para sagas futuras.

### Nomes com significado

Os nomes seguem uma única metáfora: o tecido da realidade.

**Mitologia**

| Nome | Significado |
| --- | --- |
| Véu | O tecido que separa os mundos. |
| Costura | A Primeira Interferência. |
| Fuso Sem-Fim | O artefato que puxa os fios do Véu. |
| Nó Primordial | Onde os fios se embolaram. |
| Cicatriz | O que a costura malfeita deixou no mundo. |

**Lugares, grupos e pessoas**

| Nome | Significado |
| --- | --- |
| Ordem do Limiar | A guilda que cartografa dungeons ("limiar" é a soleira entre dois lugares). |
| Odília Prumo | Mestra da Ordem. O prumo é o fio que mostra o que está reto: ela quer ordem e números exatos. |
| Tobias Sinete | Arquivista. O sinete é o selo que garante um registro. |
| Expedição Clepsidra | A expedição desaparecida. A clepsidra é o relógio de água. |
| Mirela Vau | Líder da Clepsidra. Vau é a passagem rasa por onde se atravessa um rio. |
| Bartolo Dízimo | Da Companhia Vela Parda, que financia expedições em troca da décima parte do que se acha. Em segredo, é receptador da Clepsidra. |
| Poço Inverso | A dungeon anômala: quem desce sente que sobe. |
| Vigia do Relógio Partido | O guardião do coração do Poço, que conta horas que não existem. |

### Atos

| Ato | Estado | Conteúdo |
| --- | --- | --- |
| I — O mundo das dungeons | Jogável (nível 1) | Investigação em Porto de Véspera. Bartolo tem um segredo (NPC com pistas, sistema de [npcs.md](npcs.md)), e o caderno de Mirela é um objeto no mundo. |
| II — A dungeon impossível | Jogável (nível 2) | Setores de épocas e mundos diferentes, Mirela envelhecida, o Vigia (pode ser vencido, contornado ou convencido) e o registro do futuro. |
| III a VI | "Em breve" | Têm título, função e revelação definidos, mas ainda não têm roteiro. |

**Liberação:** cada ato exige os anteriores concluídos pelo mesmo personagem. O servidor recusa um ato travado (409).

### O que é segredo e o que é visível

- A **bíblia do mestre** (`MITOLOGIA`) vai só para o roteiro do narrador, marcada como segredo. Ela nunca aparece em `/api/campanhas`, `/api/sagas` nem no mundo enviado ao navegador.
- O jogador vê:
  - a premissa da saga;
  - o título e o resumo de cada ato liberado;
  - as revelações que já conquistou;
  - os eventos globais e as próprias decisões.

### Progresso da campanha

Ao concluir um ato (missão encerrada com os marcos cumpridos), `registrar_conclusao` grava em `sheet.campanhas[saga]`:
- o número do ato;
- a revelação do ato;
- o evento global (o que mudou no mundo principal);
- a decisão final do jogador.

A gravação é idempotente. O próximo ato recebe isso em `mundo.campanha`, e o narrador usa no bloco "CAMPANHA" para dar consequência às decisões, sem antecipar revelações.

Dentro de cada ato, a continuidade fina (quem viu o quê, objetos, promessas) fica na Memory Engine ([memoria.md](memoria.md)).

## Fio da Campanha: como os atos se ligam

O servidor carrega a saga de um ato para o outro. A IA não decide nada aqui: ela só narra o que o motor já fixou.

| Peça | O que é | Onde |
| --- | --- | --- |
| **Elenco recorrente** | Odília, Tobias, Mirela e Bartolo existem na saga inteira. Cada um tem uma relação com o protagonista (de −3 a +3) e lembranças do que presenciou em atos anteriores, vindas da Memory Engine. | `ELENCO`, `sheet.campanhas[saga].elenco` |
| **Marcas** | Decisões detectadas no fim do ato. O **estado do motor decide**, por exemplo com quem o objeto ficou. O texto do desfecho só vale quando o estado não diz nada. | `Ato.marcas` |
| **Reputação** | A relação com a Ordem do Limiar e a Companhia Vela Parda sobe ou desce com as marcas. | `GRUPOS`, `reputacao` |
| **Entrada** | Regras do tipo "se aconteceu X antes, então Y" aplicadas ao abrir o ato: pista inicial, NPC recorrente presente, objeto com o protagonista, NPC rival com segredo ou nota para o narrador. | `Ato.entrada`, `aplicar_entrada` |
| **Memória inicial** | As decisões e revelações anteriores entram como eventos confirmados de importância 4 e 5 (nunca somem do contexto). O que cada recorrente lembra entra como conhecimento dele, com a origem "Ato N". | `memoria_inicial` |

### Do Ato I para o Ato II

| Marca no fim do Ato I | Consequência no Ato II |
| --- | --- |
| Caderno com a Ordem (Ordem +1, Odília e Tobias +1) | Tobias vai junto ao Poço, e você já tem a pista da cópia do caderno. |
| Caderno vendido à Vela Parda (Ordem −1, Bartolo +1, Odília −1) | Um **Homem de luvas de couro** (agente secreto da Vela Parda, com pistas, que pode fugir ou lutar) chega ao Poço antes de você. |
| Caderno com o protagonista | Você entra com o caderno, e ele traz uma pista sobre a letra de Mirela. |
| Bartolo desmascarado (Vela Parda −2, Ordem +1) | Quem for da Vela Parda no Poço trata você como inimigo. |
| Odília com relação ≥ 1 | Ela ensinou o sinal de socorro da Ordem. |

O Ato II já registra as marcas para o Ato III: Vigia convencido ou destruído, destino do registro do futuro e Mirela resgatada. A área "Saga" mostra ao jogador as relações e a reputação, nunca os segredos.
