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

### Catálogo atual do jogo

| Onde | Nome atual | Proposta | Por quê |
| --- | --- | --- | --- |
| `app/techniques.py` (`aura_onda`) | Onda de Aura | **Estrondo de Aura** | É uma onda de choque de trovão, não de mar; "onda" faria o teste de limite contar errado. |
| `app/llm.py` (narrador falso dos testes) | Viajante das Marés | **Viajante das Fendas** | Só aparece no narrador falso; troca para não dar exemplo de nome de mar. |
| `app/items.py` | Conjunto do Corvo-Marinho, Convés do Corvo-Marinho, Dados de Coral, Moldura da Maré, Lacre da Âncora, Marcador Navio | **ficam** | Cosméticos da campanha do Corvo-Marinho (história). |
| `app/items.py`, `static/diamantes.js` | Dados do Farol de Véspera | **fica** | É de Véspera. |
| `app/shop.py` | Loja do Porto (Porto de Véspera) | **fica** | É de Véspera. |
| `data/arquetipos.json` | Rã-Sombra da Correnteza | **fica** | Correnteza é rio, não está na lista de mar. |

Os nomes das técnicas das Vias, dos conjuntos de equipamento e dos 25 arquétipos da criação não têm vocabulário de mar fora do lugar.
