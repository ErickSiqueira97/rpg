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
