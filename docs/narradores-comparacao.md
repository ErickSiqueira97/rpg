# Comparação dos provedores do narrador (plano de 15/12, item 8)

`scripts/comparar_narradores.py` joga **as mesmas 20 ações** de O sinal do farol com cada provedor do narrador,
um por vez, pela API do jogo. Ele usa um banco temporário e, em cada rodada, só aquele provedor no pool, sem rota
paga. Os dados saem todos no máximo, para o herói não morrer no meio e todos os provedores narrarem as mesmas
jogadas. Nada vai para `data/rpg.sqlite`, e nenhuma chave aparece no relatório.

## Como rodar

No servidor ou numa máquina com o `.env` de produção (as chaves dos provedores):

    python scripts/comparar_narradores.py --saida docs/narradores-comparacao-resultado.md --json /tmp/turnos.json

- Sem `--provedores`, o script usa as entradas de `NARRADOR_PROVEDORES` ou, se ela estiver vazia, todo provedor
  com chave. Para escolher, use por exemplo `--provedores gemini,groq,cloudflare:@cf/qwen/qwen3-30b-a3b-fp8`.
- Cada provedor gasta 21 chamadas de turno da cota grátis (a abertura e as 20 ações), com 4 s de pausa entre os
  turnos (`--pausa`). Com 4 provedores, a rodada leva uns 10 minutos.
- `--falso` roda sem rede, com o narrador falso, só para conferir o script (é o que o teste faz).

## Rodar só com as chaves no ambiente (sem o `.env` do servidor)

O script lê as chaves das variáveis de ambiente; as que você exporta valem mais que as do `.env`. Não precisa de
`RPG_SEMENTE_SEGREDO`: a rodada usa um segredo descartável (banco temporário e dados no máximo). Defina só as
chaves dos provedores que quer comparar:

| Provedor | Variável |
|---|---|
| gemini | `GEMINI_API_KEY` |
| groq | `GROQ_API_KEY` |
| openrouter | `OPENROUTER_API_KEY` |
| cloudflare | `CLOUDFLARE_API_TOKEN` e `CLOUDFLARE_ACCOUNT_ID` |
| zai | `ZAI_API_KEY` |
| huggingface | `HF_TOKEN` (só com crédito; cada turno custa) |

No Windows (PowerShell), na pasta do repositório, com as dependências instaladas (`pip install -r requirements.txt`):

    $env:GEMINI_API_KEY="..."; $env:GROQ_API_KEY="..."; $env:OPENROUTER_API_KEY="..."
    $env:CLOUDFLARE_API_TOKEN="..."; $env:CLOUDFLARE_ACCOUNT_ID="..."
    python scripts/comparar_narradores.py --provedores gemini,groq,openrouter,cloudflare --saida docs/narradores-comparacao-resultado.md --json turnos.json

No Linux ou no terminal do Easypanel:

    GEMINI_API_KEY=... GROQ_API_KEY=... OPENROUTER_API_KEY=... CLOUDFLARE_API_TOKEN=... CLOUDFLARE_ACCOUNT_ID=... \
      python scripts/comparar_narradores.py --provedores gemini,groq,openrouter,cloudflare \
      --saida docs/narradores-comparacao-resultado.md --json /tmp/turnos.json

Tire da lista de `--provedores` quem você não tiver chave. Com 4 provedores leva uns 10 minutos; o relatório sai
na tela e em `docs/narradores-comparacao-resultado.md`, sem nenhuma chave nele.

## O que o relatório mostra

Uma linha por provedor:

- turnos narrados por ele e turnos que caíram na narração de reserva;
- erros;
- tempo até o primeiro texto e tempo do turno inteiro (média e p90, medidos pelo servidor);
- tamanho médio da narração em palavras;
- termos protegidos que apareceram na narração;
- marcos fechados no fim e em que turno a missão foi concluída.

Os motivos de falha vêm logo abaixo da tabela. A qualidade da narração é lida por gente: o relatório traz os
turnos 1, 10 e 20 de cada provedor, e o `--json` guarda todos.

## Resultado

Ainda não rodado com as chaves de verdade. Quando rodar, grave o relatório ao lado deste arquivo e cite a data.
