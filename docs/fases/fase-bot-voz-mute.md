# Bot do Discord: a voz da call não depende do mute do jogo

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/bot-voz-mute`, base `main` `1841c52`.
Relato do Erick (22/12 16:16, prova viva): "testado e funcionando, único problema que se eu mutar o som do meu
jogo, ele não sai no discord". Sem push nem PR por esta sessão: a mesa publica e sobe a imagem do bot.

## Diagnóstico (causa raiz)

As três hipóteses do pedido, conferidas no código dos dois lados (`app/` e `bot-discord/`, que é a mesma
base do `~/workspace/orquestracao-claude/discord-bot`, só mais nova):

- **(a) flag de som/voz salva no servidor: não existe.** `somMudo` (botão "Silenciar os sons") e `voz.ligada`
  (alto-falante do narrador) vivem só em `/api/eu/preferencias`; nem `app/rotas_bot.py`, nem
  `GrupoService.narracao_desde`, nem `Vozes.falar` leem preferência de jogador nenhum.
- **(b) fila de narração só com a voz ligada: não existe.** As mensagens `role='narrador'` são gravadas pelo
  servidor no fim do turno (`app/grupo_narracao.py`), com ou sem voz no navegador.
- **(c) o cliente alimenta o áudio do bot: é esta, de forma indireta.** O navegador não encaminha áudio, mas
  é ele quem deixa a voz do servidor **pronta** para o bot:
  1. Com a voz ligada (padrão Kokoro + Santa, velocidade 1), o navegador recebe a narração ao vivo e pede
     `POST /api/voz/falar` frase a frase **antes** de o bot consultar a mesa (o bot só lê a mensagem final,
     a cada 2,5 s). A frase neutra sai com a mesma chave do bot (`kokoro|santa_narrador|1.00|1.00|texto`),
     então o bot pega o MP3 pronto do cache do servidor: instantâneo, sem CPU **e sem gastar cota** — o
     cache responde antes de `Vozes._gastar`.
  2. Com o som do jogo mutado, ninguém aquece nada: o bot paga cada frase sozinho. Aí aparecem dois pontos
     frágeis que o navegador escondia:
     - **a primeira síntese fria trava.** Prova em produção (22/12 ~21:50 BRT, frase inédita pela rota do
       bot): o primeiro pedido Kokoro ficou **mais de 60 s sem resposta**, e pedidos triviais logo atrás
       esperaram 41 s (o servidor inteiro parado enquanto o Kokoro carregava). O bot desiste em 45 s
       (`aiohttp` total) e **pula a frase em silêncio** (`frase pulada` só no log). Depois de quente, a mesma
       rota respondeu 200 em 1,6–3,1 s.
     - **a cota do bot é a de um jogador (40.000 caracteres/dia, dia UTC).** Com o navegador ligado quase
       nada era cobrado do `bot-discord`; mutado, a sessão inteira é cobrada dele. Uma sessão longa estoura
       e, dali até 21:00 BRT (meia-noite UTC), toda frase vira 429 → pulada em silêncio.
  Resultado: com o jogo mutado, o bot fica mudo ou falha aos pedaços, sem aviso nenhum na call.

Ressalva honesta: daqui não há acesso aos logs do bot em produção. Se mesmo depois desta correção o bot
seguir mudo com o jogo mutado, o próximo suspeito é o áudio do navegador vazando pelo microfone do Erick
para a call (o que se ouvia seria o navegador, não o bot): confira o anel verde do bot no Discord.

## Correção

A voz do bot obedece só ao estado do próprio bot (`!narrar`/`!calar`):

1. Servidor: a cota do bot é dele, separada da dos jogadores (`RPG_VOZ_LIMITE_DIA_BOT`, padrão bem maior),
   para não depender do cache que o navegador paga.
2. Bot: a síntese espera o tempo do Kokoro frio e tenta de novo em erro passageiro (timeout, 502, 503
   `voz_baixando`) em vez de pular a frase; `!narrar` aquece a voz antes de dizer "Narrando" e avisa na
   call se a voz do jogo não respondeu.
3. O pipeline (ler a mesa → frases → MP3 na fila) sai do `bot.py` para `narracao.py`, sem discord.py, para
   o teste rodar o caminho real contra o app.

## Passos

- [x] 0. Diagnóstico nos dois lados + prova em produção (acima).
- [x] 1. Servidor: cota própria do bot (`RPG_VOZ_LIMITE_DIA_BOT`, padrão 400.000) + testes em `tests/test_bot_discord.py`.
- [x] 2. Bot: `narracao.py` (pipeline testável), voz com 120 s e 3 tentativas no erro passageiro, frase de
  chegada no `!narrar` (aquece e prova que quem fala é o bot), `Dockerfile` copia o módulo novo, README.
- [x] 3. Testes em `tests/test_bot_narracao.py` (pipeline do bot contra o app, anfitrião com `somMudo` e voz
  desligados, cache frio): áudio sai com `!narrar`; nada sai calado (nem com o som do jogo ligado); `!calar`
  no meio da síntese não toca depois; tempo esgotado tenta de novo; 4xx pula sem insistir. O teste do
  `!calar` no meio pegou um erro de contagem no `narracao.py`, corrigido no mesmo commit do bot.
- [x] 4. Verificação: focados (62 passaram: `test_bot_narracao`, `test_bot_discord`, `test_bot_comandos`,
  `test_vozes_servidor`), `ruff` limpo, `catraca` limpo (54 acima de 12, igual à base; mypy 0); `bot.py`
  importa no venv do bot. **Suíte inteira** (`pytest -n 12 tests/`, 23/12, basetemp em `tmp-testes/` — a 1ª
  rodada morreu com INTERNALERROR ao encher o `/tmp`, um tmpfs de 512 MB): **6020 passaram, 25 pulados,
  1 falhou** — `test_carga::test_cem_jogadores_simultaneos` (p95 < 30 s). Ela falha igual **na base `main`
  `1841c52`** num worktree temporário (p95 48,5 s; aqui, sozinha, 43,5 s), com a máquina em load ~8,8:
  é a carga da VM, não esta frente (a mesma falha registrada em 22/12). No CI ela deve passar como na main.

## Para a mesa publicar

- Servidor: nada a configurar (padrão 400.000/dia para o bot); opcional `RPG_VOZ_LIMITE_DIA_BOT`.
- Bot: subir a imagem nova (o `Dockerfile` agora copia `narracao.py`). Sem variável nova no `.env`.
- Conferência na call: no `!narrar` o bot diz "O narrador chegou à mesa." com o anel verde **dele**
  aceso, com o jogo do anfitrião mutado.

Título do PR sugerido: "Bot do Discord: a voz da call não depende do mute do jogo".
