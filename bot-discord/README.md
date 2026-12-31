# Bot do Discord — o narrador da mesa na call

Um bot que entra no canal de voz do servidor **RPG Multiverso** e lê em voz alta as narrações da mesa
indicada, com a **voz do próprio jogo** (Kokoro, `santa_narrador` — a voz padrão do narrador), para a
call inteira ouvir o mesmo narrador ao mesmo tempo.

> **Casa nova:** este bot mora no repositório do jogo, na pasta `bot-discord/` — é daqui que o app
> dele no EasyPanel é criado. O `.env` (token e segredo) **nunca** entra no repositório: as
> variáveis vivem no painel do app.

## Estado (atualizado em 22/12/2026)

**Preenchido e provado:**
- `DISCORD_TOKEN` — gravado pelo Caju (o bot é **RPG Multiverso Narrador#0189** e já está dentro do servidor);
- `DISCORD_GUILD_ID` = `1578766210970034410` (servidor **RPG Multiverso**) e
  `DISCORD_CANAL_VOZ_ID` = `1578766211955564570` (canal de voz **Jogos**) — descobertos e gravados
  por `descoberta.py` (listagem REST). O outro canal de voz do servidor é **Lobby**
  (`1578766211955564569`); para narrar nele, troque o id no `.env`;
- `JOGO_BOT_SEGREDO` — gerado pelo Caju (falta o mesmo valor como `RPG_BOT_SEGREDO` no painel do jogo);
- Login REST e login no gateway conferidos a partir desta VM (ver a ressalva abaixo).

**Ressalva desta VM (saída só por proxy HTTP):** o `bot.py` puro **não roda aqui** — sem suporte a
proxy, ele morre no login (`ClientConnectorSSLError` tentando conexão direta). Com o proxy do
ambiente, a REST e o gateway funcionam (o gateway exige ainda normalizar o cabeçalho
`Connection: upgrade, close` que o proxy devolve no 101 — o aiohttp 3.14 só aceita exatamente
`upgrade`; o contorno está só em `descoberta.py`, não no `bot.py`). Mas a **conexão de voz não
completa nesta VM**: em duas tentativas, o bot entrou no gateway, achou o canal Jogos e a etapa de
voz (websocket de voz + UDP) nunca concluiu — UDP não atravessa proxy HTTP. Conclusão: a casa do
bot para o `start` definitivo é um host com saída direta — o natural é o **VPS, ao lado do jogo**
(mesmo passo do deploy do gancho). Rodar nesta VM exige egresso direto ou uma ponte de voz.

**Falta para o `start` definitivo:**
1. ~~Merge/deploy do gancho no jogo (**PR #390**)~~ — **feito** (mergeado na main); falta só o
   `RPG_BOT_SEGREDO` configurado no painel do jogo — lado do Caju;
2. Criar e iniciar o **app do bot no EasyPanel** a partir deste repositório (ver a seção
   **Deploy no EasyPanel** abaixo) — passo do Caju no navegador;
3. `MESA_ID` da sessão — ou `!narrar <código-da-sala>` ao vivo no dia.

## Como ele funciona

1. A cada `INTERVALO_SEGUNDOS` (2,5s), ele pergunta ao jogo: "o que a mesa narrou de novo?"
   (`GET /api/bot/mesas/{id}/narracao?desde=<último id>` — gancho do PR #390, já na main,
   atrás do segredo `RPG_BOT_SEGREDO`).
2. Cada narração nova é quebrada em frases (`frases.py`, o mesmo espírito do `static/voz.js`) e cada
   frase vira um MP3 pela rota de voz do jogo (`POST /api/bot/voz/falar`) — o mesmo motor e a mesma
   voz que o navegador usa, sem ocupar assento na mesa e sem gastar a cota de voz de nenhum jogador
   (a cota é do usuário interno `bot-discord`, própria: `RPG_VOZ_LIMITE_DIA_BOT` no servidor,
   padrão 400.000 caracteres/dia).
3. Os MP3 entram numa fila e tocam **um por vez, na ordem** — turno não atropela turno.

Ao ligar (`!narrar`), ele começa **de agora**: o que a mesa narrou antes dele entrar não é relido.
Antes da primeira narração ele fala a frase de chegada ("O narrador chegou à mesa."): ela acorda a voz
do servidor (a primeira síntese fria do Kokoro passou de 60 s em produção) e prova na call que quem
fala é o bot. Se a voz não responder, o `!narrar` avisa no chat.

**A voz da call obedece só ao `!narrar`/`!calar`.** Som, volume ou voz do navegador de qualquer
jogador — nem do anfitrião — não calam o bot. Até 22/12 calavam de forma indireta: com a voz ligada, o
navegador pedia cada frase antes do bot e deixava o MP3 pronto no cache do servidor; com o jogo
mutado, o bot pagava a síntese fria sozinho, estourava o tempo e pulava a frase em silêncio. Agora a
voz espera até 120 s e tenta de novo no erro passageiro (tempo, rede, 5xx, voz baixando); 4xx (cota,
frase inválida) pula a frase sem insistir, com `frase pulada` no log.

## Deploy no EasyPanel (VPS) — a casa definitiva do bot

A voz do Discord exige UDP, e a VM de orquestração só sai por proxy HTTP (a prova está na
**Ressalva** acima). Então o bot roda **no VPS, ao lado do jogo, como um app próprio no
EasyPanel**. O pacote está pronto nesta pasta:

- `Dockerfile` — `python:3.12-slim` + `ffmpeg` (toca os MP3) + `libopus0` (a voz), dependências
  do `requirements.txt` **travadas** nas versões provadas, e start = `python bot.py` (o bot sobe
  junto com o contêiner; sem `.env` dentro da imagem — as variáveis vêm do painel);
- Prova mecânica feita na VM: com só os arquivos da imagem e ambiente limpo, o entrypoint sobe
  os imports e sai com o aviso esperado de token vazio.

**Passo a passo (Caju, no navegador):**
1. No projeto do jogo no EasyPanel, criar um app novo **a partir do repositório do jogo**
   (`ErickSiqueira97/rpg`), com o **Dockerfile em `bot-discord/Dockerfile`** (a pasta
   `bot-discord/` é a raiz do app); nenhum domínio/porta precisa ser exposto — o bot só faz saída;
2. Preencher as variáveis de ambiente do app (tabela abaixo) e dar deploy/start;
3. Conferir no log do app a linha `bot ligado como RPG Multiverso Narrador#0189`;
4. Prova de presença: com a sessão aberta, `!narrar <código-da-sala>` num chat de texto do servidor
   e o bot entra no canal **Jogos** e narra.

**Variáveis do app no painel:**

| Campo | Valor / origem |
|---|---|
| `DISCORD_TOKEN` | O token do aplicativo no portal do Discord (o mesmo do `.env` local; vive no cofre) |
| `JOGO_BOT_SEGREDO` | **O mesmo valor** do `RPG_BOT_SEGREDO` configurado no app do jogo |
| `DISCORD_GUILD_ID` | `1578766210970034410` (servidor RPG Multiverso) |
| `DISCORD_CANAL_VOZ_ID` | `1578766211955564570` (canal **Jogos**; o **Lobby** é `1578766211955564569`) |
| `JOGO_URL` | `https://rpgmultiverso.com.br` (é o padrão do código; pode omitir) |
| `MESA_ID` | Opcional — o código da sala (ou o id da mesa); sem ele, `!narrar <código-da-sala>` na hora |
| `AUTO_LIGAR` | Opcional — `1` (com `MESA_ID` preenchido) faz ele entrar narrando ao subir |
| `VOZ_MOTOR`, `VOZ_NOME`, `VOZ_VELOCIDADE`, `INTERVALO_SEGUNDOS`, `BOT_DONO_DISCORD_ID` | Opcionais — padrões do código servem (voz `santa_narrador`) |

## Ligar e desligar (VM de desenvolvimento)

Na VM, nesta pasta:

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # uma vez só
./bot.sh start     # liga (fica em segundo plano, log em bot.log)
./bot.sh status    # confere
./bot.sh log       # o que ele anda dizendo
./bot.sh stop      # desliga
```

E no chat de texto do servidor do Discord:

- `!narrar` — entra na call e narra a mesa do `.env` (ou `!narrar <código-da-sala>` para outra mesa).
  O código da sala é o do link do saguão (botão **Copiar link**: `.../?sala=<código>`); dá para colar o
  link inteiro. Vale com a sala esperando gente ou com a partida já rolando, enquanto o link vale (24 h);
  ao ligar, o bot passa a seguir a mesa pelo id interno, então a narração não para quando o link vence;
  **A call é a de quem deu o `!narrar`** (canal de voz ou Palco; no Palco o bot sobe para falar, e sem a
  permissão "Silenciar membros" ele pede a palavra). Fora de call, ele usa o canal do `.env`
  (`DISCORD_CANAL_VOZ_ID`). Se a voz cair, a frase espera a call voltar e ele entra de novo. Se não der,
  ele avisa no chat: "Caí da call..." (cartão 374);
- `!calar` — para de narrar, limpa a fila e sai da call;
- `!status` — diz o que ele está fazendo, em que call está e se a voz caiu.

Dá para digitar com espaço depois da exclamação (`! narrar CODIGO`) e com qualquer capitalização
(`!Narrar`, `!NARRAR`). Um comando com `!` que o bot não conhece (`!narra`, `!narrar2`) ganha uma linha
com o comando certo; mensagem que não começa com `!` continua sem resposta.

Com `AUTO_LIGAR=1` no `.env`, ele entra e narra sozinho assim que liga (bom para o dia da sessão).

## Configuração (.env)

Copie `.env.example` para `.env` e preencha. Situação dos campos (detalhes na seção **Estado**):

| Campo | Quem providencia | Situação |
|---|---|---|
| `DISCORD_TOKEN` | O aplicativo/bot criado no portal do Discord (Caju, pelo cofre) | Preenchido |
| `DISCORD_GUILD_ID`, `DISCORD_CANAL_VOZ_ID` | IDs do servidor e do canal de voz (ou `descoberta.py`) | Preenchidos (servidor RPG Multiverso, canal Jogos) |
| `JOGO_BOT_SEGREDO` | O mesmo valor do `RPG_BOT_SEGREDO` no servidor do jogo (gerado pelo Caju) | Preenchido aqui; falta o par no painel do jogo |
| `MESA_ID` | O código da sala (link do saguão) ou o id da mesa | Opcional (no dia, `!narrar <código-da-sala>`) |

O bot também precisa ser **convidado** para o servidor com as permissões de ver canal, conectar e
falar no canal de voz.

## A voz

Padrão: `VOZ_MOTOR=kokoro`, `VOZ_NOME=santa_narrador` — a voz padrão do narrador do jogo.
**Divergência conhecida:** no navegador, a voz segue o gênero do herói de cada jogador (#377); na
call há uma voz só para a mesa inteira. Para a narradora feminina do Kokoro, `VOZ_NOME=pf_dora`;
para o Edge, `VOZ_MOTOR=edge` e `VOZ_NOME=pt-BR-FranciscaNeural` (ou `pt-BR-AntonioNeural`).

## Prova (sem Discord)

`prova.py` roda o pipeline inteiro contra um servidor do jogo (local ou produção) e grava os MP3
das frases em `prova/`, na ordem:

```sh
JOGO_URL=http://127.0.0.1:8123 JOGO_BOT_SEGREDO=... MESA_ID=... .venv/bin/python prova.py
```

Prova de 22/12 (servidor local da branch do gancho, mesa semeada): 2 narrações → 4 frases → 4 MP3
reais do Kokoro (2,9s, 3,7s, 2,4s, 3,7s), e o acompanhamento ao vivo entregou só a narração nova
gravada depois da partida do cursor.

## Arquivos

- `bot.py` — o bot (comandos, entrada na call, fila de reprodução);
- `narracao.py` — o pipeline sem Discord (mesa → frases → MP3 na fila, retentativa e aquecimento);
  testado no jogo por `tests/test_bot_narracao.py`;
- `jogo.py` — o cliente das rotas do bot no jogo;
- `frases.py` — a quebra da narração em frases para a fala;
- `prova.py` — a prova do pipeline sem o Discord;
- `bot.sh` — start/stop/status/log do processo.
