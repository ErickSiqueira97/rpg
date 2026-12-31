# Cartão 374 — o narrador do Discord não narrou na chamada do evento do Krampus

Frente: Conta 3 · branch `caju/cartao374-discord-voz` · base `0ce07663`.

## Checkpoint (fonte da verdade)

- [x] 1. Diagnóstico de código (abaixo), com reprodução local do lado do servidor
- [x] 2. Bot entra no canal de voz de quem chamou (inclusive Palco), com o canal do `.env` como reserva (`ed5cfe14`)
- [x] 3. Voz caída não descarta áudio em silêncio: espera a reconexão do discord.py, reconecta e avisa no chat (`ed5cfe14`)
- [x] 4. Voz do servidor baixando (`503 voz_baixando`) espera o download (até ~4 min) em vez de pular a frase em 11 s;
  o `!narrar` responde em até 20 s mesmo assim (`824b4388`, `ed5cfe14`)
- [x] 5. `!status` diz a verdade sobre a call; quem não é o dono recebe uma linha em vez de silêncio (`ed5cfe14`)
- [x] 5b. `Dockerfile` copia o `chamada.py` novo; teste confere que a imagem leva todo módulo importado
- [x] 6. Gates: `ruff check .` limpo · `scripts/catraca.py` rc=0 · 144 passed (bot ×5, discord fora da partida,
  vozes do servidor, grupo do Krampus). JS não foi tocado.
- [x] 7. Relatório em `comentarios/374-conta3-*.md` com o roteiro de prova em chamada real para o Erick

## Diagnóstico

Não há log de produção do bot nesta VM: o bot roda no EasyPanel. O diagnóstico é do código, com a
reprodução do lado do jogo feita localmente.

**Lado do jogo: funciona.** Uma mesa `grupo-krampus` aberta, iniciada e jogada pela API (2 heróis, rank A)
entrega ao bot a abertura e a narração da rodada (`GET /api/bot/mesas/{id}/narracao` → 200, ids 2 e 5), pelo
id e pelo código da sala. A rota é a mesma para qualquer mesa. O Krampus não tem caminho próprio de gravação.

**Lado do bot: cinco jeitos de ficar mudo, todos em `bot-discord/bot.py`:**

1. **Canal fixo.** `ligar()` entra sempre em `DISCORD_CANAL_VOZ_ID` (o canal **Jogos**). Se a chamada do evento
   estava em outro canal de voz (o **Lobby** ou um canal/Palco do evento), o bot narrou numa sala vazia e
   respondeu "Narrando a sala na call". Se o canal era um **Palco** (`StageChannel`), o `isinstance(...,
   VoiceChannel)` falha e nem entra. A causa mais provável numa chamada de evento.
2. **Voz caída = silêncio.** `_tocar_fila()` só toca se `voz.is_connected()`. Senão, apaga o MP3 e segue, sem
   log. Depois de uma queda da voz (troca de servidor de voz, 4014/4022, rede do VPS) que o discord.py não
   recupera, toda narração some, e o `!status` continua dizendo "Narrando a sala".
3. **Voz do servidor fria depois de um deploy.** Com o modelo Kokoro baixando, a rota responde
   `503 voz_baixando`. O bot tenta 3 vezes em ~11 s (esperas de 3 s e 8 s) e pula a frase. O download do modelo
   leva minutos, então tudo o que a mesa narrou nesse tempo é perdido. Em dia de evento com vários merges,
   cada deploy do jogo pode esfriar a voz.
4. **Comando de quem não é o dono = silêncio.** Com `BOT_DONO_DISCORD_ID` preenchido no painel, o `!narrar` de
   outra pessoa é ignorado sem resposta: parece que o bot está quebrado.
5. **O código da sala some quando a partida começa.** O link (`/?sala=<código>`) só vai no payload do saguão.
   Depois de "Iniciar", nenhuma tela mostra o código, e o id interno da mesa também não. O `!narrar` precisa ter
   sido dado no saguão. Se o bot reiniciar no meio (deploy do app do bot) ou alguém der `!calar`, não há como
   religar. **Isto é desenho de tela e fica para decisão do Erick** (ver Divergências). O código colado
   antes de começar continua valendo a partida inteira.

## Divergências

- O item 5 do diagnóstico não é corrigido neste PR. Mostrar o código ou um botão "Chamar o narrador" na tela da
  missão é tela nova (Regra 10, 3 réguas) e cabe numa decisão do Erick. O caminho que funciona hoje: colar o
  link da sala no `!narrar` **no saguão, antes de Iniciar**.

## Prova em chamada real (do Erick)

O roteiro está no relatório do cartão (`comentarios/374-conta3-*.md`). Pós-merge: redeploy do app `bot-discord` no
EasyPanel (a imagem precisa do `chamada.py` novo).
