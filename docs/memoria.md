# Multiverso Memory Engine 2.0

**Regra de ouro:** o motor determina o que aconteceu. A memória preserva o que aconteceu. Os NPCs sabem aquilo que descobriram. O narrador conta a história respeitando tudo isso.

## Onde está cada parte

| Parte | Arquivo |
| --- | --- |
| Tabelas, migração e consultas | `app/memory_store.py` (mixin do `Store` em `app/db.py`) |
| Extração, recuperação, validação e migração gradual | `app/memory.py` |
| Objetos da cena, peso e alcance de diálogo (motor) | `app/engine/objetos.py` |
| Percepção, consciência e segredos dos NPCs da missão | `app/engine/npcs.py` (ver [npcs.md](npcs.md)) |
| Integração no turno | `app/narrator.py` |
| Bloco "MEMÓRIA ESTRUTURADA" no contexto | `app/story.py` |

## Banco (SQLite existente)

A migração é versionada em `schema_migrations` (`memory_engine_2_v1`). Ela é idempotente e só cria tabelas e índices novos, sem tocar em nenhuma tabela antiga.

| Tabela | O que guarda |
| --- | --- |
| `memory_events` | Memória episódica. Cada evento tem ordem, turno, tipo, descrição, local, participantes, testemunhas, entidades, origem, confirmação, importância (1 a 5), consequências, evento anterior, estado e `dedup`. A dupla (saga, `dedup`) é única e garante a idempotência. |
| `memory_facts` | Memória semântica. Cada fato tem entidade, chave, categoria, conteúdo, origem, confiança e os eventos que o sustentam. O estado pode ser `ativo` ou `substituido`, e `substitui_id` aponta o fato anterior. Só existe um fato ativo por (entidade, chave). O antigo vira histórico e nunca é apagado. |
| `npc_knowledge` | Memória individual. Cada item tem NPC, tipo (`presenciado`, `recebido`, `conhecimento`, `suspeita`, `crenca`), conteúdo, evento de origem e de quem veio (`origem`). |
| `memory_diagnostics` | Métricas de recuperação e resultado das validações, por turno. |

Toda operação recebe o `saga_id`, e a rota já validou que a saga é do usuário. A memória de um turno grava **na mesma transação** que as mensagens, o mundo e o turno (`save_turn(memoria=...)`): ou grava tudo, ou nada.

## Origem e confirmação

| Origem | Confirmação | Exemplo |
| --- | --- | --- |
| `motor` | `confirmado` | Rolagem, pista liberada, objeto pego, inimigo derrotado, marco cumprido, mudança de local validada. |
| `jogador` | `informado` | O que o jogador declarou. |
| `narrador` | `narrado` | O `beat` e as pistas narradas, só se a narração passou na validação. |
| `migracao` | `nao_verificado` | Eventos e resumo de campanhas anteriores a esta versão. |

Uma inferência da IA nunca vira fato confirmado. A IA não grava evento mecânico.

## Importância (critério estruturado, sem IA)

| Nível | O que entra |
| --- | --- |
| 5 | Promessa, traição, morte, identidade revelada, missão encerrada ou derrota. |
| 4 | Escolha, mudança de relação, descoberta do motor, marco cumprido ou inimigo derrotado. |
| 3 | Descoberta narrada, abandono de objeto ou mudança de local. |
| 2 | Narrado comum e reações. |
| 1 | Rolagens e a ação declarada. |

Eventos de nível 4 e 5 entram no "REGISTRO DE FATOS IMPORTANTES" de toda recuperação, mesmo depois de centenas de turnos. O resumo (`update_summary`) pode ser compactado à vontade, porque deixou de ser a única fonte de continuidade.

## Recuperação (`memory.recuperar`)

Hierarquia, do mais forte ao mais fraco:
1. estado atual do motor;
2. eventos confirmados;
3. estado salvo;
4. eventos;
5. fatos;
6. resumo;
7. histórico de mensagens;
8. inferências.

As seções entram nesta ordem até acabar o orçamento:
1. **Estado atual** de objetos e NPCs, lido do mundo do motor, que vence qualquer fato salvo.
2. **Relacionado à ação**: consulta indexada pela saga com os termos da ação, os objetos e os NPCs citados.
3. **Acontecimentos recentes.**
4. **Registro de fatos importantes.**
5. **O que cada NPC presente sabe**, com o lembrete "não sabe de mais nada".

O orçamento é `MEMORY_MAX_TOKENS` (padrão 450) e cabe no `MAX_CONTEXT_TOKENS` atual. As métricas registradas são: recuperadas, descartadas, tokens, conflitos (dois fatos ativos na mesma chave, e vale o mais recente) e eventos relevantes.

## Memória dos NPCs

| Termo | Significado |
| --- | --- |
| Memória | O que o NPC sabe de antes (`npc_knowledge`). |
| Percepção | O que ele detecta agora (`npcs.percebe`, luz, distância, alerta). |
| Consciência | O que ele está considerando (`estado` e `suspeita`). |

- **Só quem estava na cena testemunha.** Ou seja, o NPC está no mesmo local que o protagonista e o protagonista não está escondido.
- **Ouvir o protagonista** gera `recebido` com origem no protagonista.
- **Transmissão** acontece só quando o narrador a declara (`transmissoes: [{de, para, sobre}]`) e o motor valida: os dois NPCs estão presentes e quem conta sabe do assunto. A origem fica registrada, e não existe conhecimento global.
- **Local do NPC** é onde ele foi visto pela última vez. Ele só muda se acompanhar o protagonista ("acompanha", ou "com Bento" na ação) ou se o narrador disser que ele chegou ("chegou"). `presente` = mesmo local do protagonista.
- **Diálogo** com um NPC conhecido que está em outro local não acontece. O motor responde "🗣️ Bento não está aqui para ouvir você".

## Objetos e peso

`mundo.objetos` guarda nome, termos, local, portador e histórico de cada objeto. Pegar e largar saem da ação do jogador:
- só se pega o que está no mesmo local, ou o que um NPC presente entrega;
- o objeto largado fica no local;
- objeto volumoso carregado dá Desvantagem em Furtividade e Acrobacia.

Os objetos da missão não entram na mochila da ficha, então a economia não muda.

## Validador de narração (`memory.validar`)

Ele roda depois das guardas que já existiam (RESULTADO_TRAVADO/`contradicts`, segredos de NPC e sermão) e verifica:

| Verificação | O que barra |
| --- | --- |
| Mecânica | Número de dado diferente do rolado. Missão "concluída" quando o motor não aceitaria encerrar, pela mesma regra de `validate_narrator_patch`. |
| Inventário | Dizer que o protagonista carrega um objeto que está em outro lugar. |
| Objetos | Pegar objeto que não está no local. |
| Percepção e alcance | NPC fora de cena falando com o protagonista. |
| Conhecimento | NPC falando de objeto que não viu nem ouviu (e que não está à vista). |

O fluxo:
1. O motor resolve e a rolagem trava.
2. A memória é recuperada.
3. O narrador escreve.
4. O validador confere.
5. Se houver contradição, o servidor pede uma reescrita, que não muda o dado.
6. O servidor valida de novo.
7. Se a contradição persistir, o servidor usa uma **cena segura**, fiel ao resultado do motor. O `<estado>` da narração é descartado, então nenhuma mudança inválida é gravada, e a falha fica registrada em `memory_diagnostics`.

**Streaming:** o texto que chega aos poucos aparece como rascunho, em tom apagado e com "confirmando a cena…". Só o evento `done`, enviado depois da validação, mostra a versão definitiva. Se algo mudou, o evento `troca` substitui o rascunho antes. A mesa de dados continua animando antes da prosa.

## Campanhas antigas

Na primeira jogada depois da atualização, `semear_campanha_antiga` registra os eventos do mundo, as linhas do resumo e as pistas como `nao_verificado`, mais os fatos atuais do motor. É idempotente e não inventa conhecimento de NPC: os NPCs começam sem memória registrada. Nada antigo é apagado ou reescrito.

## Homologação e deploy seguro

1. **Backup antes de implantar:** copie o banco do volume `rpg-data`, por exemplo o arquivo `.sqlite` junto com o `-wal` e o `-shm`, de preferência com o app parado. A migração só **cria** tabelas, então voltar ao código anterior funciona com o mesmo banco, porque as tabelas novas são ignoradas.
2. **Homologue numa cópia do banco**, nunca no de produção. Abra o app apontando `DATABASE_PATH` para a cópia, jogue uma missão do Sal e uma do farol, e confira `memory_diagnostics` (`SELECT tipo, dados_json FROM memory_diagnostics ORDER BY created_at DESC LIMIT 20`).
3. **Ajuste fino** por variável de ambiente, sem código: `MEMORY_MAX_TOKENS`.

---

# ECHO — o mundo que aprende com você

O ECHO é uma camada sobre a Memory Engine 2.0. Ele não é uma segunda memória: usa as mesmas tabelas e a mesma transação do turno. Tudo é determinístico e não faz nenhuma chamada extra de IA.

**Código:**

| O quê | Onde |
| --- | --- |
| Lógica | `app/echo.py` |
| Persistência | `app/echo_store.py` |
| Administração | `app/echo_admin.py` |
| Testes | `tests/test_echo.py` |

**Fluxo do turno:**
1. O jogador age.
2. O motor resolve a ação.
3. A Memory Engine registra o evento.
4. O ECHO calcula:
   - escolhas;
   - percepção de cada NPC;
   - memórias individuais;
   - relações;
   - rumores a caminho;
   - rumores entregues e reações das facções;
   - consequências.
5. Tudo grava junto com o turno (`save_turn`).
6. Na jogada seguinte, a recuperação leva ao narrador só o que importa para a cena.

## Conceitos (separados de propósito)

| Conceito | O que é | Onde fica |
| --- | --- | --- |
| Acontecimento | O que o motor executou | `memory_events`, campo `executado` da escolha |
| Escolha | Ação relevante do jogador, com declarado, executado, narrado, quem percebeu e estado | `echo_choices` |
| Percepção | O que cada NPC captou agora: viu, ouviu ou nada | `echo.percepcao` (calculada, não salva) |
| Memória / conhecimento | O que cada NPC lembra, com origem e confiabilidade | `npc_knowledge` (ampliada) |
| Suspeita | Ouviu algo sem ver quem foi (confiabilidade 40%) | `npc_knowledge.tipo = suspeita` |
| Rumor | Chegou por terceiros e não é fato | `npc_knowledge.tipo = rumor` e `echo_transmissions` |
| Relação | Nove dimensões por NPC (ou facção), com histórico | `echo_relations` e `echo_relation_history` |
| Reputação da saga | A mesma de antes (`sheet.campanhas`). O ECHO só ajusta quando uma facção da saga fica sabendo de algo. | `sagas.ajustar_reputacao` |
| Consequência | Mudança persistente no mundo, com origem, escopo, estado e histórico | `echo_consequences` |

## Escolhas

Uma escolha só é registrada quando tem um tipo reconhecido. Frase comum não vira escolha.

| Tipo | Vem de |
| --- | --- |
| furto, roubo, homicídio | `mundo.ultimoCrime` |
| matar, poupar, vencido rendido, ataque | estado dos inimigos e rolagem |
| ameaça, mentira, persuasão | rolagem social |
| entrega, pegar | objetos que mudaram de mão |
| desmascarar | NPC com segredo revelado |
| promessa, ajuda, acusação, traição | atos de fala |

Os estados possíveis são `confirmada`, `tentativa_falhou` e `declarada`. Uma tentativa de roubo que falhou nunca vira roubo.

## Conhecimento dos NPCs

- **Estar no local não basta.** Quem dorme ou está desacordado não percebe. Com o protagonista escondido, NPC comum não vê nada, e NPC da missão segue o `percebe` do motor. Distraído só ouve.
- **Quem viu** lembra do fato. **Quem só ouviu** fica com uma suspeita, sem saber quem foi. Quem não percebeu não sabe de nada.
- **Crime que ninguém notou** (furtividade do motor) não deixa testemunha, só evidência.
- **Memórias** são guardadas por personagem e campanha, então atravessam os atos de uma saga. Exemplo: Tácito viu algo no Ato I e lembra no Ato II.
- **Reação** de cada NPC depende do temperamento, que vem dos dados dele (papel, personalidade, perfil). Não é sorteio.

| Temperamento | Diante de um crime |
| --- | --- |
| Honesto | Denuncia |
| Corrupto | Chantageia |
| Rival da vítima | Acoberta |
| Vítima | Denuncia |

## Relações

As dimensões são: confiança, respeito, medo, afinidade, rivalidade, gratidão, ressentimento, dívida e lealdade, de −10 a +10.

- Elas só mudam por uma escolha que o NPC **percebeu**, com motivo registrado no histórico.
- Não crescem com o tempo nem com a presença do NPC.
- Reprocessar o mesmo turno não soma de novo, porque o histórico tem chave única.
- Uma tentativa que falhou só afeta quem sofreu a tentativa.

## Facções e rumores

As facções são dados com regiões, membros, interesses, aliados, rivais, reações e escopo:
- **Guarda de Véspera**, **Companhia Fiel da Balança** (rede de mercadores, alcance amplo) e **Povo de Véspera**: escopo pessoal. Lembram do personagem em qualquer aventura na região.
- **Ordem do Limiar**: escopo de campanha.

As rotas válidas de um rumor são:
1. **Membro → própria facção:** atraso de 2 turnos.
2. **Quem denuncia → facção que cuida disso na região:** atraso de 1 turno.
3. **Facção → aliado:** atraso de 2 turnos, perde 20% de confiabilidade, até 3 saltos. Pode sofrer distorção determinística: exagero ou identidade imprecisa.

Regras gerais:
- Sem rota, a informação não anda. Nada é instantâneo: a entrega acontece num turno posterior do personagem.
- A facção registra a informação como `recebido` (fonte direta, confiável) ou `rumor`, nunca como fato. Cada fonte fica registrada com a origem. O evento original e a escolha nunca mudam.

A reação da facção segue os interesses dela:
- ignora o que prejudica um rival;
- reage em dobro quando atingem um dos seus;
- com informação fraca ou identidade incerta, começa investigando; com informação forte e identificada, persegue.

A opinião da facção muda uma vez por fato. Facções da saga refletem a mudança na reputação da campanha.

## Consequências

- A **chave** é um aspecto do mundo, por exemplo `guarda:situacao`. A nova consequência substitui a anterior, que fica no histórico, ou a encerra. Só existe uma ativa por chave.
- **Regras atuais:**
  - **Guarda:** investiga, depois manda prender (procurado). A busca acaba quando a confiança da Guarda volta por fatos que chegaram até ela.
  - **Fiel da Balança:** recompensa por informação, ameaça ou negócio.
  - **Povo:** desconfia, hostiliza ou acolhe.
  - **Ordem:** desconfia, afasta, confia ou recruta.
- **A IA não aplica consequências.** Chaves como "relacoes", "reputacao" e "consequencias" no `<estado>` são ignoradas.

## Escopos e isolamento

| Escopo | Chave | Quem vê |
| --- | --- | --- |
| Pessoal | `character_id` + `campanha = 'pessoal'` | Só esse personagem, em qualquer aventura da região. |
| Campanha | `character_id` + `saga:<id>` ou `missao:<saga_id>` | Só aquela campanha. |
| Multiverso | `escopo = 'multiverso'` | Todos. Só recebe por autorização explícita (`python -m app.echo_admin multiverso --chave ... --descricao ... --autorizado-por ...`). Nenhum turno grava aqui. |

Nada do ECHO vai ao navegador. O jogador percebe o ECHO pela narração.

## Para o narrador

O ECHO entra na MEMÓRIA ESTRUTURADA logo depois do estado do motor, **dentro do mesmo orçamento** (`MEMORY_MAX_TOKENS`, que não foi aumentado). Ele manda quatro seções:
1. consequências ativas da região;
2. o que cada NPC presente lembra, com rótulos (LEMBRA, SOUBE, RUMOR, SUSPEITA, PROMESSA, PRETENDE) e o lembrete de que fora disso o NPC não sabe nada;
3. o que as facções da região sabem;
4. as escolhas importantes da campanha.

O validador também bloqueia NPC que afirma como fato algo que só suspeita, ouviu como rumor ou não sabe, por exemplo "Você roubou!". Insinuar ou perguntar continua permitido.

## Migrações (todas aditivas e idempotentes)

| Migração | O que faz |
| --- | --- |
| `echo_a_v1` | Cria `echo_choices` e `echo_clock`. |
| `echo_b_v1` | Adiciona colunas em `npc_knowledge` (`character_id`, `campanha`, `escolha`, `confiabilidade`, `meio`) e cria `echo_relations` e `echo_relation_history`. |
| `echo_c_v1` | Cria `echo_transmissions`. |
| `echo_d_v1` | Cria `echo_consequences`. |

Os registros antigos continuam valendo. Os de `npc_knowledge` ficam com as colunas novas vazias e seguem funcionando por saga.

## Limites de desempenho

- **Por turno:** uma consulta de relações para todos os NPCs presentes, uma consulta de memória por NPC presente (até 6), uma por facção da região, uma de consequências (até 6), uma de escolhas (até 5) e as entregas devidas (até 20).
- **Em escala:** o teste com 300 turnos recupera em menos de 0,5 s e respeita o orçamento.

## Homologação

1. Numa cópia do banco, jogue uma missão em Véspera:
   - furte alguém diante de um guarda, depois jogue mais dois turnos;
   - confira que nasceu a consequência `guarda:situacao` e a opinião da Guarda.
2. Comece outra missão em Véspera com o mesmo personagem. A busca da Guarda deve aparecer no contexto, porque o escopo é pessoal.
3. Com outro personagem, nada disso deve aparecer.
4. Para inspecionar: `python -m app.echo_admin consequencias --personagem <id>`.

**Limitação atual:** facções e regras de consequência cobrem Véspera e a primeira saga. Regiões e facções novas entram como dados em `FACCOES` e `CONSEQUENCIAS`.
