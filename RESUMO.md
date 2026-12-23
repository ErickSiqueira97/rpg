# RESUMO — o bot do Discord calava quando o jogo era mutado

Base main `1841c52`, branch `caju/bot-voz-mute`. Sem push e sem PR (a mesa publica e sobe a imagem do bot).
Documento da fase: `docs/fases/fase-bot-voz-mute.md`.

## Causa raiz: hipótese (c), de forma indireta

- (a) **Não existe** flag de som/voz no servidor que o bot respeite: `somMudo` e `voz.ligada` só vivem em
  `/api/eu/preferencias`; as rotas do bot, `narracao_desde` e `Vozes.falar` não leem preferência nenhuma.
- (b) **Não existe** fila condicionada à voz: o servidor grava a narração no fim do turno, sempre.
- (c) **É esta.** O navegador não encaminha áudio, mas era ele quem deixava a voz do servidor pronta para o bot.
  Com a voz ligada, ele pede cada frase (`/api/voz/falar`) antes de o bot ler a mesa, e a frase neutra tem a mesma
  chave de cache do bot: o bot recebia o MP3 pronto, sem CPU e sem cota (o cache responde antes de cobrar). Com o
  jogo mutado, o bot pagava sozinho a síntese fria: em produção (22/12 ~21:50 BRT) a primeira frase inédita pela rota
  do bot **passou de 60 s sem resposta** e travou pedidos triviais por 41 s. O bot desistia em 45 s e **pulava a
  frase em silêncio**. Ele também passava a pagar a sessão inteira com a cota de um jogador (40.000/dia).

## Correção

- Servidor: a cota do bot é dele, `RPG_VOZ_LIMITE_DIA_BOT` (padrão 400.000/dia). `Vozes` aceita cota por usuário.
- Bot: pipeline em `bot-discord/narracao.py` (sem discord.py). A voz espera até 120 s e tenta 3 vezes no erro
  passageiro (tempo, rede, 5xx). Um 4xx pula a frase sem insistir. O `!narrar` fala "O narrador chegou à mesa.",
  que aquece a voz e prova que quem fala é o bot, e avisa no chat se a voz não respondeu. O `Dockerfile` copia o
  módulo novo.
- A voz do bot obedece só ao `!narrar`/`!calar`. O mute do jogo segue valendo só para o navegador (`static/` não
  foi tocado).

## Provas

- `tests/test_bot_narracao.py`: o pipeline do bot contra o app, com o anfitrião em `somMudo` e a voz desligada e o
  cache frio. Com `!narrar`, o áudio sai. Calado, nada sai, nem com o som do jogo ligado. `!calar` no meio não toca
  depois. Um tempo esgotado tenta de novo. Um 4xx pula a frase.
- `tests/test_bot_discord.py`: o bot fala igual com o jogo mutado e não mutado, e a cota do bot é separada da do
  jogador.
- Focados: 62 passaram. `ruff`: limpo. `catraca`: limpa (54 acima de 12, igual à base; mypy 0).
- Suíte inteira: 6020 passaram, 25 pulados, 1 falhou (`test_carga::test_cem_jogadores_simultaneos`, p95 sob carga da
  VM). Falha igual na base `main` `1841c52` (p95 48,5 s): não é desta frente.

## Ressalva

Daqui não há acesso aos logs do bot em produção. Se ele seguir mudo com o jogo mutado depois da imagem nova, o
próximo suspeito é o navegador do Erick vazando pelo microfone para a call. Nesse caso, o que se ouvia era o
navegador, não o bot. A frase de chegada com o anel verde do bot tira a dúvida.
