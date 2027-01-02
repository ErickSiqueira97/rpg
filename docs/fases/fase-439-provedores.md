# Cartão 439, item 2: provedores do narrador por configuração

Documento vivo da frente. Ele é a fonte da verdade do andamento. Branch `caju/cartao439-provedores`, base `main`
`9843f07a`. Esta frente é só provedores: o cache (item 1, branch `caju/cartao439-cache-narrador`) e a dieta de turnos
(item 3) ficam fora dela. A mesa abre o PR.

## Mapa do que existe (main 9843f07a)

- `app/llm_provedores.py::_attempts_da_entrada`: um `if` por provedor (gemini, groq, huggingface, openrouter,
  cloudflare, zai). Cada um lê a chave e o modelo de um campo próprio de `Settings`. Um provedor novo hoje precisa
  de código novo em 5 lugares: o `if`, `impressao_da_chave`, `slots_do_painel`, `PROVIDER_LABELS` e `Settings`.
- `app/fila_provedores.py`: o rodízio por slot (`provedor:modelo`). O peso vem de `PESOS_PADRAO` e o teto diário de
  `RPD_PADRAO`, ambos sobrescritos pelo `.env` em `NARRADOR_PESOS` e `NARRADOR_RPD`.
- `app/llm_gateway.py::_call`: o HF e o Z.ai já usam o caminho genérico do LiteLLM (`openai/<modelo>` +
  `api_base`). O adaptador genérico usa esse mesmo caminho e não precisa de código novo no gateway.
- Medição: o contador do dia (`chamadas`, `sucessos`, `falhas*`, `tokens`) já é gravado **por slot**. Um slot novo
  aparece no painel sem mudança nenhuma.
- O Mistral não está no código da main nem na branch do 438 (#873, que ainda não foi mergeado). Ele entra aqui como
  a primeira linha do catálogo.

## Desenho

- `app/dados/provedores_compativeis.json`: uma linha por provedor com nome, rótulo, URL base, variável da chave,
  modelo, peso, teto diário, RPM e estado (`pronto` ou `fora`, com motivo).
- `app/provedores_compativeis.py`: carrega e valida o catálogo e gera o `Attempt` (`openai/<modelo>` + base).
- Desligado por padrão: um slot só entra na cadeia se estiver listado em `NARRADOR_PROVEDORES` **e** tiver chave.
  Uma linha `fora` nunca gera slot, mesmo listada.
- A base e o modelo podem ser trocados por env (`LLM_<NOME>_BASE`, `LLM_<NOME>_MODEL`) sem mexer em código.

## Passos

- [x] 1. Catálogo JSON + carregador/validador (`app/provedores_compativeis.py`)
- [x] 2. O catálogo ligado à cadeia, ao painel, à impressão da chave, aos segredos e à fila (peso, teto diário, RPM; um
  402 de crédito pausa o slot até 00h UTC)
- [x] 3. Testes (`tests/test_cartao439_provedores.py`, 23): servidor falso no formato OpenAI pelo LiteLLM real, validação
  do catálogo, e um slot desligado nunca chamado
- [x] 4. README e `.env.example`. ruff ok; catraca ok (as duas funções novas abaixo de 12)
- [x] 4b. Vizinhança do narrador/gateway (24 arquivos): 311 passed, 20 skipped (PostgreSQL), 0 falhas
- [x] 5. Relatório em `comentarios/439-sasa-provedores-20270102.md`

## Divergências (nomear no PR)

- `app/llm.py`: `litellm.disable_hf_tokenizer_download = True`. Com um modelo "llama" (SambaNova, Novita, Hyperbolic,
  Nebius, Fireworks e o Cloudflare llama de hoje), o cálculo de custo do LiteLLM baixava do HF um tokenizador de forma
  síncrona dentro do `acompletion`. Isso travava o laço do servidor. Achei o problema no teste do servidor falso,
  que ficou preso no handshake TLS do download.
- O Mistral não estava no código (nem na main, nem no #873). Ele entra como a linha 1 do catálogo.

## Estado: ENTREGUE (branch pushada; a mesa abre o PR). O que só se prova em produção está no relatório.
