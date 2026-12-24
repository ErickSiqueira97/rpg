# RESUMO — custo em US$ por chamada do narrador (frente de turnos, cartão 72)

Branch `caju/turnos-custo-instrumentacao` (conta 3, worktree `rpg-turnos-custo`), base `main` f13ace88.
Sem push e sem PR (a mesa publica). Checkpoint: `docs/fases/fase-turnos-custo-instrumentacao.md`.

## O que foi instrumentado

Toda tentativa do narrador que passa por `LiteLLMGateway._entrada`/`_fechar` (turno ao vivo, `stream` sem ao vivo,
`complete_json`) agora tem o custo em dinheiro, sem mudar nada no pedido: mesmo prompt, mesma ordem de provedores,
mesmos limites, mesmo fallback.

- **Por tentativa (`USO_DO_TURNO`):** campos novos `modeloLiteLLM` (o id do LiteLLM, que é a chave do mapa de
  preços), `custoUsd` (float em US$ ou `None`) e `custoFonte`. Os campos que já existiam (provedor, slot, modelo,
  motivo, segundos, tokens de entrada/saída/cache) continuam iguais. Assim cada tentativa tem slot, modelo, tokens e $.
- **Por dia × slot (`narrador_uso`):** colunas novas `custo_micro_usd` (soma do custo em micro-dólares) e
  `sem_custo` (sucessos sem custo calculável). `narrador_uso_do_dia` devolve `custoMicroUsd` e `semCusto`.

## Onde o custo nasce

`app/llm_custo.py`, chamado pelo gateway:

| Caminho | Fonte (`custoFonte`) |
|---|---|
| Resposta sem stream (`_live_sem_stream`, fallback sem stream do `_one`, `complete_json`) | `response._hidden_params["response_cost"]` → `"litellm"`; se não vier e houver usage, `litellm.completion_cost(completion_response=...)` → `"completion_cost"` |
| Streaming (o caminho normal do turno ao vivo) | os pedaços não trazem custo; com o usage do último pedaço, `litellm.cost_per_token(model, prompt, completion, cache_read_input_tokens)` → `"cost_per_token"` (o cache sai mais barato pelo mapa) |
| Sem custo | `None` + motivo: `"sem_usage"` (provedor não informou tokens, ou a chamada falhou antes da resposta), `"fora_do_mapa"` (`ModelNotMappedError`), `"indisponivel"` (LiteLLM não carregado: gateway de teste), `"erro"` |

A medição é observadora. As funções de `llm_custo` nunca levantam. `medir_tentativa` engole qualquer erro (até o
do contador) e marca `custoFonte="erro"`. A medição nunca importa o LiteLLM: ela usa o `app.llm._LITELLM` que já foi
carregado, porque o import leva segundos e congelaria o laço (v99, item 4).

Conferido no mapa local do LiteLLM instalado: `gemini/gemini-2.5-flash`, `groq/openai/gpt-oss-120b` e
`groq/openai/gpt-oss-20b` têm preço. `openrouter/google/gemma-4-26b-a4b-it:free` e o Cloudflare
`@cf/meta/llama-3.1-8b-instruct-fast` **não estão no mapa**: esses entram como `fora_do_mapa`/`sem_custo`.

**Leitura do número:** é o preço de tabela do mapa do LiteLLM, não a fatura. No pool grátis o provedor não cobra até
a cota. O valor diz quanto aquela chamada custaria pagando pelo mesmo modelo. É a "leitura secundária" da Fase 0 D;
a régua oficial continua sendo tokens-no-limite.

## Desenho escolhido e a alternativa descartada

- **Escolhido:** coluna nova na `narrador_uso` + campos novos nas tentativas do `USO_DO_TURNO`, como o brief sugeria.
  O custo vai em **micro-dólares inteiros**. Com isso o contador continua só de inteiros: a mesma assinatura
  `contador(slot, evento, quantidade:int)`, o mesmo upsert `coluna = coluna + excluded.coluna` e o mesmo caminho do
  `ALTER ... INTEGER` (que vira `BIGINT` no PostgreSQL). A soma fica exata nos dois bancos. A resolução de 1 µUS$ sobra:
  um turno típico (~5 mil tokens) custa centenas de µUS$ nos modelos com preço.
- **`sem_custo` separado:** um 0 no custo não pode parecer "grátis". `sucessos − sem_custo` = quantos sucessos têm
  custo medido. O custo soma **toda tentativa com custo conhecido**, inclusive a falha de formato, que também gastou.
  Os tokens do dia continuam contados só no sucesso, como antes.
- **Descartado:** coluna `REAL` em dólares. Ela exigiria um contador com quantidade float (mudaria a assinatura que a
  fábrica, a fila e os testes usam), e somas de float no upsert acumulam erro. Também descartado: uma tabela nova de
  preços da casa. O LiteLLM já traz o mapa (`LITELLM_LOCAL_MODEL_COST_MAP=True`), e manter uma tabela paralela seria
  outra fonte de verdade.
- **Não usado:** o `Router` do LiteLLM. Também não se pediu `stream_options={"include_usage": True}`, porque isso
  mudaria o pedido. Onde o provedor não manda usage no stream, o custo fica `sem_usage`.

## Arquivos

- `app/llm_custo.py` (novo): `custo_da_resposta`, `custo_dos_tokens`, `micro_usd`, `medir_tentativa`.
- `app/llm_respostas.py`: `Piece.cost_usd` / `Piece.cost_source`.
- `app/llm_gateway.py`: `_entrada` (campos novos), `_fechar` (chama `medir_tentativa`), custo da resposta nos três
  caminhos sem stream. 786 linhas, abaixo do teto de 800 do `test_modulos_divididos`.
- `app/db.py`: migração aditiva das duas colunas, eventos `custo`/`sem_custo`, leitura no `narrador_uso_do_dia`.
- `tests/test_custo_narrador.py` (novo, 21 testes) e `tests/test_postgresql_upsert.py` (+1, roda nos dois bancos).

## Testes rodados

- `tests/test_custo_narrador.py`, que cobre os quatro pontos do brief: (a) `response_cost` pronto, sem recalcular e
  gravado no dia; (b) `completion_cost` com usage, mais um teste com o **LiteLLM de verdade** (mapa local, sem rede)
  que confere a assinatura real e que `completion_cost` = `cost_per_token`; stream com usage no fim e desconto do
  cache; (c) stream sem usage, erro do mapa, modelo fora do mapa, LiteLLM não carregado (sem importar), respostas
  estranhas (None, NaN, negativo, texto) e contador que levanta: o turno segue com o vazio explícito; (d) o contador
  soma custo/sem_custo por slot, um banco antigo ganha as colunas sem perder o uso, e o gateway ligado num `Store`
  real acumula o custo de dois turnos.
- Pytest focado (custo, llm, narrador_v99, fila_provedores, fila_multimodelo, ajustes_narrador, cota_narrador,
  grupo_narrador_reserva, modulos_divididos, postgresql_upsert, painel_provedores, narrador_lentos, narrador_testes,
  comparar_narradores): **217 passed, 20 skipped** (os skips são os casos PostgreSQL sem URL).
- PostgreSQL 16 descartável (pgserver): `test_postgresql_upsert.py` + `test_postgresql_migration.py` = **30 passed,
  4 skipped**, com o `ALTER` das colunas novas rodando de verdade. Cluster parado e apagado depois.
- `ruff check` nos arquivos tocados: limpo. `python scripts/catraca.py`: saída 0. A 1ª rodada acusou `_fechar` com
  complexidade 13; a causa foi corrigida (a busca no `Piece` foi para `medir_tentativa`), sem mexer na catraca.
- Observação: numa rodada com a máquina carregada (load ~6), `test_carregamento_responde_enquanto_um_turno_espera_a_ia`
  falhou por tempo (`/api/missoes` levou 1,1 s, com limite de 1,0 s). O teste usa um gateway falso que não passa pelo
  código novo. Rodado de novo 2× na branch e 2× na `main` f13ace88 (worktree temporário, já removido), passou nas 4.

## Divergências do brief (seguido o código)

1. `requirements.txt` está em `litellm==1.114.1`; a Fase 0 A.1 diz 1.113.2. A API de custo usada existe na versão
   instalada (o teste com o LiteLLM real prova isso).
2. O brief fala do `response_cost` como a fonte principal. No turno ao vivo, que usa streaming, ele não vem nos
   pedaços: a fonte real ali é o `cost_per_token` sobre o usage. O `response_cost` vale para os caminhos sem stream.
3. `complete_json` e o fallback sem stream do `_one` já não liam os tokens da resposta, e continuam sem ler (mudar
   isso alteraria a soma de tokens do painel). Agora leem o custo pelo `response_cost`/`completion_cost`.
4. `testar_provedores` (botão do ADM) não passa por `_entrada`: continua fora do contador e sem custo, como antes.
5. `fila_provedores.py`: o custo não passa por lá (a fila só vê slot, pausa e tokens/minuto). Não foi tocado.
   `CAMPOS_USO`/`repartir_uso` também não levam o custo, de propósito: assim o JSON do painel não muda nesta fase.
6. `docs/mapa-do-que-falta.md` não tem item desta frente (cartão 72), então não havia `[x]` a marcar.

## O que falta para o PR-1 (linha por turno) usar isso

- **Somar o custo do turno:** em `app/narrator.py::TemposDoTurno.uso_da_ia` (e no mesmo ponto de
  `app/grupo_narracao.py`), somar `custoUsd` das tentativas em `custoIA` e contar as tentativas com
  `custoUsd is None` em `semCustoIA`, ao lado de `tokensApiEntrada/Saida`. Os dados já estão no `USO_DO_TURNO`.
- **Persistir a linha por turno:** com complexidade, rota, modelo final, chamadas, tokens, `custoUsd` somado e a
  lista de `custoFonte`. O `custoUsd` por tentativa já está pronto para ir inteiro.
- **Painel ADM (`admin_tokens.py`):** não mexi, porque mudaria o payload e a tela do cartão. É trivial depois:
  `_somar` lê também `custoMicroUsd`/`semCusto` de `narrador_uso_do_dia`, e `_linha` ganha `custoUsd` e
  `custoPorTurno` (micro ÷ 1e6 ÷ sucessos), mais a nota "N sucessos sem preço no mapa".
- **Se a mesa quiser custo no streaming de quem hoje não manda usage:** avaliar
  `stream_options={"include_usage": True}`. Isso muda o pedido, então é decisão separada, fora desta medição.
