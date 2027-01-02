# RPG Multiverso

RPG de texto em português. Você cria a ficha e escreve o que o personagem faz. O narrador (um modelo de linguagem) conduz a saga, a época e os NPCs. Não há mestre humano.

Além das sagas solo, há missões curtas da Guilda, campanhas em grupo, duelos, loja, mesa de dados em 3D e a compra de Diamantes (só cosméticos) e do plano Pro pelo Pix.

## Mapa do código

| Onde | O que tem |
| --- | --- |
| `app/factory.py` | Cria o app FastAPI, os middlewares e a rota do turno |
| `app/rotas_*.py` | As rotas `/api/...` por assunto: conta, personagens, sagas, loja e mesa (`rotas_comum.py` tem o que elas dividem) |
| `app/narrator.py`, `app/llm.py`, `app/fila_provedores.py` | O turno com narrador: pacote de contexto, fila de provedores e narração de reserva |
| `app/engine/` | O motor de regras: dados (`rng.py`), ação (`resolve.py`, com as partes em `acao_*.py`), combate, ficha, mundo |
| `app/db.py` e `app/*_store.py` | O banco SQLite (um arquivo), com as migrações |
| `app/pagamentos*.py`, `app/gateway_*.py`, `app/wallet.py` | Diamantes, Pix e cartão pelo Mercado Pago, carteira e estornos (`docs/pagamentos.md`) |
| `app/saga_*.py`, `app/grupo_*.py`, `app/missoes_*.py` | Conteúdo: sagas, campanhas em grupo e missões |
| `app/admin*.py` | O painel `/admin` (`docs/admin.md`) |
| `static/` | O front (HTML, CSS e JS sem build); `static/mesa/` é a mesa 3D com o three.js vendorizado |
| `data/srd52/` e `app/srd.py` | Catálogo do SRD 5.2.1 (CC BY 4.0) para consultar e adaptar magias, itens, criaturas e regras; o motor não lê (`data/srd52/ATRIBUICAO.md`, `docs/srd52-comparacao.md`) |
| `tests/` e `tests/js/` | Testes em Python (pytest) e em JS (`node --test`) |
| `docs/` | Regras, decisões e planos; `docs/arquitetura.md` mostra o caminho de um turno; `docs/producao.md` é o guia de deploy, backup e volta atrás; `docs/historico/` guarda relatórios antigos |

## O que o jogo faz

- Cadastro e login (usuário e senha). O token fica no navegador.
- Ficha com atributos (base 4, 12 pontos, máximo 10).
- Várias sagas por jogador. Dá para sair e continuar: histórico, ficha, estado do mundo e o resumo da saga ficam no SQLite.
- Narrador via [LiteLLM](https://docs.litellm.ai/) (MIT), no mesmo processo. Cada provedor entra com **um modelo fixo** e **uma chave**.
- Pool grátis, nesta ordem, só com as chaves que existirem:
  1. **Gemini Flash-Lite** (`gemini/gemini-3.5-flash-lite`)
  2. **OpenRouter**, um id fixo terminado em `:free` (não o roteador `openrouter/free`, que troca de modelo)
  3. **Cloudflare Workers AI**, Llama 3.1 8B na variante `@cf/meta/llama-3.1-8b-instruct-fast`
- Se o provedor da vez falha ou está indisponível, o LiteLLM tenta o próximo com **o mesmo pacote de contexto**. Não há segunda conta do mesmo provedor: o processo recusa chave duplicada e recusa uma rota paga com outra chave do provedor que já está no pool.
- Pacote de cada turno: prompt fixo do narrador + resumo vivo da saga + ficha + mundo/NPCs + últimas N mensagens + a ação. O resumo ganha uma frase por turno e descarta as frases antigas quando passa do teto. Isso é o que o modelo novo recebe se o fallback entrar.
- Cada turno grava uma estimativa de tokens (`tamanho do texto / 4`) e, quando o provedor devolve uso, os números dele.
- Cota diária por jogador. Conta nova fica 7 dias em `trial` (teto maior). Depois passa a `free`. Plano `paid` usa a rota paga, com outro modelo fixo (por padrão `groq/openai/gpt-oss-20b`; dá para trocar por `deepseek/deepseek-chat`).
- Ao estourar a cota grátis, a resposta pede para assinar ou esperar o reset. O reset segue o fuso `PLAYER_UTC_OFFSET_HOURS` (padrão −3).
- Compra de Diamantes e do plano Pro (30 dias) pelo Pix do Mercado Pago, com estorno automático em reembolso, chargeback e MED. O cartão à vista tem o código pronto e falta o teste no sandbox. Tudo em `docs/pagamentos.md`.
- Moderação básica na ação e na narração (bloqueia conteúdo sexual envolvendo menor, mais termos extras). Dá para desligar ou apontar um webhook.
- Pensado para cerca de 100 jogadores ao mesmo tempo **neste processo**: o estado está no banco, cada jogador só tem um turno em voo, e no máximo 20 narrações correm juntas. Quem não pega vaga em poucos segundos recebe um aviso, sem gastar o turno.

### Referências e conteúdo autoral

- A criação de fichas pode vincular um personagem público do AniList. A busca é feita pelo servidor, limitada a oito resultados e cacheada por seis horas; a ficha guarda apenas o ID e o link da referência.
- A Oficina privada permite salvar rascunhos próprios de itens e habilidades associados opcionalmente a uma referência. Esses rascunhos pertencem à conta que os criou e não alteram as regras nem os efeitos do motor de jogo.
- O AniList é uma fonte de metadados, não de regras de RPG. O projeto não importa biografias, imagens ou textos de habilidades; nomes, resumos e efeitos dos rascunhos são escritos pelo jogador.
- O catálogo externo pode ficar indisponível ou limitar buscas. Fichas, referências já selecionadas e rascunhos salvos continuam no SQLite.

## Rodar localmente com um provedor grátis

Requisito: Python 3.12. Os comandos abaixo partem da pasta do repositório.

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Se a execução de scripts estiver bloqueada, use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` e ative de novo. Coloque a chave no `.env`:

```powershell
notepad .env
```

```text
GEMINI_API_KEY=sua-chave
LLM_GEMINI_MODEL=gemini/gemini-3.5-flash-lite
```

```powershell
python -m app.main
```

Sem chave, só para ver o fluxo (o narrador é falso):

```powershell
$env:RPG_LLM_FAKE = "1"
python -m app.main
```

Para atualizar o código:

```powershell
git pull origin main
```

### Linux e macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

O caminho mais simples no pool grátis é uma chave do [Google AI Studio](https://aistudio.google.com/apikey). No `.env`:

```bash
GEMINI_API_KEY=sua-chave
LLM_GEMINI_MODEL=gemini/gemini-3.5-flash-lite
```

```bash
python -m app.main
```

Sem chave:

```bash
RPG_LLM_FAKE=1 python -m app.main
```

Abra `http://127.0.0.1:8000`. Cadastre um usuário, crie a ficha (os atributos já vêm com os 12 pontos) e clique em **Nova missão**. A cena de abertura é pedida sozinha. A resposta chega em streaming. Se o modelo recusar a chave, o motivo aparece em vermelho no chat e o erro completo (sem a chave) sai no terminal.

Em novembro de 2026, `gemini-2.5-flash-lite` ainda existe na API, mas a Google só o oferece a contas que já o usavam. Conta nova deve usar `gemini-3.5-flash-lite`, que é o padrão daqui. Se o id mudar de novo, troque só `LLM_GEMINI_MODEL`. Com `RPG_DEBUG=1` (ou com o servidor em `127.0.0.1`, que já é o padrão), a mensagem no chat inclui um motivo curto: chave inválida, modelo não encontrado ou limite atingido.

## Trocar de provedor

O app lê o ambiente na subida (e um arquivo `.env` na pasta do projeto, sem sobrescrever variável já exportada). Chaves não ficam no código.

| Variável | Função |
| --- | --- |
| `GEMINI_API_KEY`, `LLM_GEMINI_MODEL` | Principal do pool grátis |
| `LLM_GEMINI_FALLBACK_MODEL` | Reservas do Gemini com a mesma chave (o Flash-Lite vem primeiro) |
| `GROQ_API_KEY`, `LLM_GROQ_MODEL` | Plano grátis do Groq. Padrão `openai/gpt-oss-120b` |
| `HF_TOKEN`, `LLM_HF_MODEL` | Hugging Face Inference Providers, pela API compatível com OpenAI em `router.huggingface.co/v1`. Padrão `deepseek-ai/DeepSeek-V4.1-Flash:fastest`. Fora da fila padrão desde dez/2026: conta grátis não tem mais crédito mensal (o PRO tem US$ 2/mês) e crédito comprado é gasto a cada turno; para usar, ponha `huggingface` em `NARRADOR_PROVEDORES` |
| `OPENROUTER_API_KEY`, `LLM_OPENROUTER_MODEL` | OpenRouter. O id tem de terminar em `:free` |
| `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `LLM_CLOUDFLARE_MODEL` | Transbordo. Os dois segredos precisam existir juntos |
| `ZAI_API_KEY`, `LLM_ZAI_MODEL` | Z.ai (GLM grátis), API compatível com OpenAI em `https://api.z.ai/api/paas/v4`. Padrão `glm-4.7-flash`, com thinking desligado. Sem chave, o slot `zai` é ignorado |
| `MISTRAL_API_KEY`, `AI_GATEWAY_API_KEY`, `KILO_API_KEY`, `DASHSCOPE_API_KEY`, `SCALEWAY_API_KEY`, `SAMBANOVA_API_KEY`, `NOVITA_API_KEY`, `HYPERBOLIC_API_KEY`, `NEBIUS_API_KEY`, `FIREWORKS_API_KEY` | Cartão 439: provedores compatíveis com OpenAI, um por linha em `app/dados/provedores_compativeis.json` (URL base, modelo, peso conservador, teto diário, RPM). **Desligados por padrão**: o slot só entra se o nome (`mistral`, `vercel`, `kilo`, `alibaba`, `scaleway`, `sambanova`, `novita`, `hyperbolic`, `nebius`, `fireworks`) estiver em `NARRADOR_PROVEDORES` e a chave estiver definida. `LLM_<NOME>_BASE` e `LLM_<NOME>_MODEL` trocam a URL e o modelo sem PR. Cerebras, NVIDIA, Cohere e GitHub Models estão no catálogo como `fora` (motivo na linha) e nunca geram slot. Provedor novo = linha nova no JSON, sem código |
| `NARRADOR_PROVEDORES` | Fila de slots `provedor:modelo`, separada por vírgula (o modelo pode ter `/`, `@` e `:`, ex. `cloudflare:@cf/qwen/qwen3-30b-a3b-fp8`). Cada modelo do Google e do Groq tem cota grátis própria com a mesma chave, então cada slot tem pausa, minuto, dia e ocupação próprios. Item só com o provedor (`huggingface`) usa o modelo da env antiga (`LLM_HF_MODEL` etc.); o formato antigo `provedor/modelo` continua valendo. Vazio = `gemini,groq,openrouter,cloudflare` (o Hugging Face só entra se listado). `gemini` sozinho = principal + reservas |
| `NARRADOR_CHAMADA_UNICA` | `1` (padrão): árbitro e narrador numa chamada só por turno. `0`: volta às duas chamadas, sem novo deploy de código |
| `NARRADOR_ORCAMENTO_SEGUNDOS` | Tempo máximo do turno esperando a IA, todas as chamadas somadas (padrão 20). Esgotou: narração de reserva |
| `NARRADOR_RETRY_MAX_SEGUNDOS` | 429 com Retry-After até este valor: 1 retentativa curta no fim da fila (padrão 4) |
| `NARRADOR_RESERVA_SEGUNDOS` | Tempo guardado para o próximo provedor quando o atual demora a mandar o 1º texto (padrão 6) |
| `NARRADOR_PESOS` | Capacidade diária estimada (turnos/dia), peso do rodízio. Chave por slot (`gemini:gemma-4-31b-it:350`) ou por provedor (`groq:40`, vale para todos os slots dele). Ordem: slot no `.env` > provedor no `.env` > padrão do slot > padrão do provedor. Padrões: groq:openai/gpt-oss-120b 60, gemini:gemini-3.5-flash-lite 250, gemini:gemma-4-31b-it 350, groq:qwen/qwen3.8-27b 40, huggingface 90, gemini:gemini-3.1-flash-lite 250, gemini:gemma-4-26b-a4b-it 350, groq:openai/gpt-oss-20b 40, cloudflare:@cf/qwen/qwen3-30b-a3b-fp8 220, zai:glm-4.7-flash 100, openrouter 25, Flash 3.x (gemini-3.8-flash, gemini-3.6-flash) 15; fora da lista vale 100 |
| `NARRADOR_TPM` | Tokens por minuto por slot ou provedor. Padrão: Groq 8000 por modelo, Gemma 4 16000 por modelo, Flash-Lite 250000. Antes de mandar, entrada estimada + `max_tokens`; não cabendo no minuto do slot, pula para o próximo sem esperar |
| `NARRADOR_RPM`, `NARRADOR_RPD` | Pedidos por minuto e por dia por slot ou provedor. Padrão: Groq 30/min e 1000/dia por modelo. Estourou: pula para o próximo slot |
| `NARRADOR_CONCORRENCIA` | Chamadas simultâneas por slot. Padrão `zai:1` (o grátis do Z.ai aceita 1 por vez); os outros sem limite. Slot ocupado: o turno vai na hora para o próximo |
| `NARRADOR_MAX_SAIDA` | Teto de saída de cada narração (padrão 400). A resposta única usa 2 × esse valor + 200, sem passar de `NARRADOR_MAX_TOKENS_UNICA` |
| `NARRADOR_PREFERENCIA` | Folga do 1º provedor da fila (o Gemini) no rodízio, de 0 a 1 (padrão 0.25): ele vai primeiro enquanto gastou até 25 pontos percentuais a mais da capacidade do dia que os outros |
| `NARRADOR_LENTOS`, `NARRADOR_LENTO_SEGUNDOS` | Slots lentos (começo de `provedor:modelo`, separados por vírgula; padrão `gemini:gemma-`, `nenhum` desliga): vão para o fim da fila do turno, atrás de todo slot rápido livre, e têm no máximo `NARRADOR_LENTO_SEGUNDOS` (padrão 9) para o 1º texto, menos o último da fila, que fica com o resto do prazo |
| `NARRADOR_TURNOS_IA_DIA` | Turnos com IA por jogador por dia (padrão 40; `0` = sem limite). Contas de teste e admins ficam fora. Ao atingir, o jogador vê quando renova (meia-noite do jogo). Ação repetida e turno que falhou não contam. Na mesa em grupo, cada rodada narrada conta 1 turno para cada jogador que agiu nela (a abertura do ato conta para o anfitrião); quem está no limite vê o aviso, a ação dele não entra e a mesa segue sem ele. Sem cobrança nem tela de compra |
| `NARRADOR_TURNOS_IA_DIA_PRO` | O mesmo limite para quem tem o Pro ativo (plano `paid` gravado ou `pro_ate` no futuro). Padrão `0` = sem teto |
| `NARRADOR_MAX_TOKENS_UNICA`, `NARRADOR_MAX_TOKENS_CURTA` | `max_tokens` da resposta única (1100) e da narração de ação sem risco (400) |
| `LLM_PAID_API_KEY`, `LLM_PAID_MODEL`, `LLM_PAID_API_BASE` | Rota dos jogadores `paid`. `API_BASE` só se o provedor exigir URL própria |
| `NARRADOR_ROTA_RESERVA` | Rota de reserva (cartão 366). `paga`: quando todo o pool grátis está no limite (429 ou em pausa), o turno vai para a rota paga (`LLM_PAID_*`). Vazio (padrão): desligada, e o turno sem dado rolado é recusado com o aviso de limite, como antes. Gasta dinheiro da conta paga |
| `NARRADOR_ROTA_RESERVA_POR_DIA` | Teto de turnos por dia na rota de reserva (padrão 100; `0` = nenhum). Conta no processo: zera à meia-noite do jogo e num reinício |

**Fila multimodelo.** Cada slot `provedor:modelo` tem estado próprio: a pausa por 429 de um modelo não pausa os outros modelos da mesma chave. Se um slot devolver JSON inválido em 3 das 5 últimas respostas, ele fica 30 minutos em pausa ("falha de formato" no painel). O Gemma 4 não tem modo JSON documentado: o prompt pede JSON e o código valida; no Flash-Lite o JSON vem por `response_mime_type`. O thinking fica no mínimo no Gemini/Gemma, desligado no GLM e no Qwen do Groq. O prompt de sistema (regras, formato, estilo) é idêntico em todo turno e vem primeiro; o que muda vem no fim, para o cache de prefixo do Groq (tokens em cache não contam no limite). No painel ADM, aba "Narrador hoje", a tabela "Por slot" mostra chamadas, sucessos, falhas de cota/timeout/formato, tokens de hoje, minuto/dia, ocupado agora e pausado até; "Testar provedores" chama cada slot uma vez com um JSON curtíssimo e mostra modelo, tempo e se o JSON veio válido.

**Fila inteligente.** Um provedor que responde cota (429/402) fica em pausa e é pulado até a próxima janela: o `Retry-After` quando ele manda; limite diário até o reset (Gemini à meia-noite do Pacífico, 05:00 de Brasília no inverno de lá e 04:00 no horário de verão dos EUA; OpenRouter e Cloudflare 21:00 de Brasília, Groq pelo tempo que ele mesmo informa, Hugging Face no dia 1º, porque os créditos grátis são mensais); sem pista, 1 minuto. Chave recusada ou modelo inexistente: 15 minutos. Em vez de gastar o primeiro até acabar, cada pedido vai ao provedor que gastou a menor fração da capacidade do dia (`NARRADOR_PESOS`), com o Gemini preferido enquanto tem folga. As pausas de 5 minutos ou mais (cota do dia ou do mês, chave recusada) também ficam no banco (tabela `narrador_pausa`), então um reinício ou deploy não gasta chamadas redescobrindo quem está esgotado; o uso do dia também vem do banco. Com todos em pausa, nenhuma chamada é feita e o jogador vê "tente de novo em ~X min" com o tempo real (ou a narração de reserva, quando os dados já rolaram).

Provedor sem chave fica de fora da fila, sem erro. Ao receber 429 (cota), 503, timeout ou resposta ruim de um provedor, o turno passa na hora para o próximo da fila, sem esperar; se todos derem 429, há no máximo 1 retentativa curta, respeitando o `Retry-After`. Todos recebem o mesmo prompt e o mesmo formato JSON, e a resposta de qualquer um é validada do mesmo jeito. Reinicie o processo depois de editar o `.env`. As variáveis antigas (`LLM_FIRST_TOKEN_SECONDS`, `LLM_TIMEOUT_SECONDS`, `LLM_TURN_BUDGET_SECONDS`, `LLM_GEMINI_FALLBACK_MODEL`...) continuam valendo; o turno ao vivo fica, além disso, limitado a `NARRADOR_ORCAMENTO_SEGUNDOS`.

O painel `/admin` tem a aba **Narrador hoje**: chamadas à IA do dia por provedor, falhas por cota e por timeout. O log do servidor tem uma linha `turno ...` por turno com `chamadasIA`, `tentativasIA`, `provedores` (provedor:motivo de cada tentativa), `respondeu` (modelo), tokens informados pela API (`tokensApiEntrada`/`tokensApiSaida`), `motivo` da falha e o tempo de cada etapa.

A rota paga é outro modelo, fixo, de outro provedor. Exemplo com DeepSeek em vez de Groq:

```bash
LLM_PAID_MODEL=deepseek/deepseek-chat
LLM_PAID_API_KEY=sua-chave-deepseek
```

Não coloque duas chaves no mesmo campo (`chave1,chave2`). Isso é recusado de propósito.

O arquivo `deploy/litellm.proxy.example.yaml` repete o mesmo desenho para quem quiser subir o proxy do LiteLLM separado. O servidor do jogo **não** usa esse arquivo: ele chama o SDK no processo, para um comando só e streaming direto.

## Cota, teste e pagamento

- `TRIAL_DAYS=7`, `TRIAL_TURNS_PER_DAY=40`, `FREE_TURNS_PER_DAY=40`.
- `PAID_TURNS_PER_DAY=0` significa sem teto diário na rota paga. Um número positivo liga o teto.
- A compra de Diamantes e do Pro fica desligada até `PAGAMENTOS_GATEWAY=mercadopago` (ou `falso`, para testar sem dinheiro). Variáveis, estados do pedido e estornos: `docs/pagamentos.md`.
- `POST /api/billing/webhook` é um esboço antigo de assinatura e responde 501. Os avisos do Mercado Pago chegam em `POST /api/diamantes/aviso`.
- Para experimentar a rota paga na sua máquina, `ALLOW_DEV_PLAN_TOGGLE=1` liga `POST /api/dev/plano` com `{ "plano": "paid" }` ou `"free"`. Não use isso num servidor exposto.

## Segurança

- Senhas com PBKDF2-SHA256 de 600 mil rodadas; o hash antigo é refeito no próximo login.
- Limite de tentativas de login e de cadastros por IP. Atrás de proxy, ponha o IP dele em `RPG_PROXY_IPS`.
- `RPG_SEMENTE_SEGREDO` mistura um segredo nos dados, para ninguém calcular o próximo d20. Obrigatório em produção: sem ele o servidor não sobe (fora de produção, use `RPG_DEBUG=1` ou `RPG_LLM_FAKE=1`).
- Cabeçalhos de segurança em toda resposta; o CSP começa só relatando (`RPG_CSP_BLOQUEAR=1` bloqueia).

## Testes e carga

```bash
pytest -q
node --test tests/js/*.test.mjs
ruff check app
python scripts/carga.py 100
```

O CI (`.github/workflows/ci.yml`) roda a suíte em Python 3.12 (com cobertura) e 3.13, os testes JS, o `ruff` e o `pip-audit`.

Os testes não chamam provedor de verdade. O de carga sobe o app com o narrador falso e simula 100 jogadores ao mesmo tempo (cadastro, ficha, saga, dois turnos e leitura da memória). A suíte inclui esse cenário.

O de carga com provedores (`python scripts/carga.py --provedores 60`, cartão 366) sobe o app com o roteador e a fila de verdade e troca só a chamada de rede por provedores simulados com os limites das contas grátis (Groq 30 pedidos/min por modelo, Flash-Lite 15, Cloudflare 60). Mostra quantos turnos a IA narrou, quantos a reserva do motor fechou e quantos foram recusados com o aviso de limite, e as chamadas e os 429 por slot. `--reserva` liga a rota de reserva paga simulada. Nada sai para a rede e nenhuma chave de verdade é usada.

`GET /api/saude` lista os provedores configurados, sem as chaves.

Para ver se a chave e o modelo respondem, na pasta do projeto:

```powershell
python -m app.check_llm
```

```bash
python -m app.check_llm
```

O comando manda um «ok» para cada modelo configurado (o Flash-Lite, a reserva da mesma chave do Gemini, e os outros provedores que tiverem chave) e imprime a latência ou o erro. A chave não aparece.

Se o Gemini devolver 429, 503, estourar o tempo ou cair no meio do stream, o turno passa para o próximo da fila (`NARRADOR_PROVEDORES`): cada id de `LLM_GEMINI_FALLBACK_MODEL` com a mesma chave, depois Groq, OpenRouter e Cloudflare (e o Hugging Face, se listado). O padrão da lista do Gemini, em novembro de 2026, é `gemini/gemini-3.1-flash-lite,gemini/gemini-3.8-flash` (os dois no plano grátis). `gemini-3.6-flash` ficou de fora porque a resposta passava de 30 segundos. O turno ao vivo para em `NARRADOR_ORCAMENTO_SEGUNDOS` (20): se nenhum provedor respondeu, o turno fecha com a narração de reserva baseada no resultado dos dados (ou, se nada foi rolado, com o aviso de "tente de novo", sem gastar o turno). O modelo principal continua `gemini/gemini-3.5-flash-lite`. `python -m app.check_llm` testa cada modelo da fila.

## Limitações

- A cota do jogador não multiplica a cota do provedor. Gemini, OpenRouter `:free` (hoje, na casa de dezenas de pedidos por dia na conta sem créditos) e o saldo de neurons do Cloudflare acabam bem antes de 100 pessoas jogarem o dia inteiro. Quando todos falham, o jogador vê um aviso e a saga não perde o que já foi gravado.
- Um processo e um arquivo SQLite. Serve a meta de ~100 jogadores concorrentes neste desenho. Vários processos no mesmo arquivo não são o alvo; aí o banco precisaria ser outro.
- O resumo vivo guarda os fatos recentes que cabem no teto de tokens, não a saga inteira. NPCs, missões e sinais ficam no estado do mundo, se o modelo os devolver no bloco `<estado>`.
- Modelos pequenos às vezes ignoram o formato. Se não vier prosa, o turno não é gravado e a cota daquele pedido é devolvida.
- A moderação local é um gancho, não um filtro completo.
- Não há recuperação de senha.
- AI Horde ficou de fora: a rede escolhe o worker e entra numa fila. O pedido era um modelo fixo e resposta em streaming, sem fila quando houver vaga.
- GitHub Models foi encerrado em 30/07/2026, então não entra no pool.
- Os ids de modelo e os tetos grátis mudam. Os valores do `.env.example` são ponto de partida (o id `:free` do OpenRouter foi visto na lista pública em 25/11/2026), não um contrato com o provedor.
- A variante `@cf/meta/llama-3.1-8b-instruct` (sem `-fast`) foi descontinuada no Workers AI. O padrão é a variante `-fast`, que continua sendo Llama 3.1 8B. Confira o catálogo se a Cloudflare aposentar essa também.
- `gemini-2.5-flash-lite` não é mais o padrão: em novembro de 2026 a Google limita essa família a quem já usava. O padrão passou a `gemini-3.5-flash-lite`.
