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
