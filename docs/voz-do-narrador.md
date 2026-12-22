# Plano de voz do narrador no RPG Multiverso

Pedido do Erick em 11/12/2026: adicionar um narrador com voz ao jogo, criar uma voz própria
e o que mais couber (comando de voz, sons, voz na live). Este plano cobre tudo, em fases,
no padrão do projeto: plano aprovado antes de codar, um PR por fase, nada de merge sem o
"pode subir", mapa (`docs/mapa-do-que-falta.md`) atualizado no mesmo PR de cada fase.

## Princípios

1. **Voz é camada opcional.** Nunca bloqueia o jogo: se a voz falhar, atrasar ou acabar a
   cota, o texto continua e o turno não trava. O servidor continua sendo o juiz; a voz só
   lê o que o motor e o narrador já decidiram.
2. **Grátis primeiro, pago só com teto.** O gargalo conhecido do jogo é cota gratuita do
   narrador de texto. A voz não pode virar um segundo gargalo nem uma conta surpresa:
   toda fase paga tem limite duro por jogador e por mês, com queda automática para a voz
   gratuita do navegador.
3. **Mobile primeiro.** Maioria dos ~10 jogadores é celular (360×640 e 412×892). Nada de
   autoplay sem toque do jogador (o navegador bloqueia e o jogador odeia). Botão grande,
   parar é sempre um toque.
4. **Peso da primeira tela.** Hoje 273 KB gzip com teto de 275 KB no CI. Código de voz e
   sons entram sob demanda (só quando o jogador liga a voz), fora do caminho inicial.

## Os caminhos e o custo real (preços conferidos em 11/12/2026)

Volume de referência: uma narração de turno tem algo como 600–1.200 caracteres. Com
100 turnos narrados por dia a ~800 caracteres, são ~2,4 milhões de caracteres/mês.

| Caminho | Custo | Voz | Observação |
|---|---|---|---|
| Voz do navegador (Web Speech API) | R$ 0, sem cota | A do aparelho de cada jogador, pt-BR no Android/Chrome | Qualidade varia por aparelho; não é uma voz "do jogo" |
| Google Cloud TTS WaveNet | 4 milhões de caracteres grátis/mês; depois US$ 4 por milhão | Vozes pt-BR boas e consistentes para todo mundo | Exige ativar faturamento (cartão) e o excedente cobra sozinho — precisa de teto e alerta de orçamento |
| Google Cloud TTS Neural2 / Chirp 3 HD | 1 milhão grátis/mês; depois US$ 16 / US$ 30 por milhão | Mais natural e expressiva | A cota grátis cobre parte do volume; o resto cai para WaveNet ou navegador |
| ElevenLabs (API) | US$ 0,04–0,08 por mil caracteres (US$ 40–80 por milhão) | A melhor qualidade e desenho/clonagem de voz | Caro demais para narrar todo turno (~US$ 96/mês no volume de referência); serve para desenhar a voz do Mestre Brejo e gerar falas curtas fixas |

Conclusão do plano: **navegador grátis para todos, Google dentro da cota grátis como voz
oficial do jogo, ElevenLabs só se um dia quiser desenhar a voz do Brejo** — e mesmo assim
para clipes curtos, não para a narração de cada turno.

## Fase 0 — Narrador lendo em voz alta (voz do navegador, grátis)

O jogador liga a voz e o jogo lê a narração de cada turno.

- Botão de voz no HUD e na tela da missão: ligar/desligar, pausar/continuar, parar.
- Lê **só a narração** (não lê HUD, botões nem números de dado soltos). Frases chegam pelo
  streaming (SSE) e são enfileiradas por frase, para começar a falar sem esperar o texto
  inteiro; se o jogador avançar de tela ou mandar outra ação, a fala para na hora.
- Escolha de voz pt-BR entre as do aparelho, velocidade (0,8×–1,3×) e tom, salvos nas
  preferências da conta.
- Limpeza do texto antes de falar: tirar marcações, emojis e símbolos; números e nomes
  próprios lidos de forma natural (ex.: "d20" vira "dê vinte" só na fala, sem mudar o texto).
- Sem voz pt-BR no aparelho: avisa e mantém o jogo normal, sem erro.
- Testes: fila de frases, limpeza de texto e parar ao trocar de tela, com `speechSynthesis`
  simulado; teste de tela no CI continua verde.

Entrega: todo jogador já pode ouvir o narrador, custo zero, sem tocar no servidor.

## Fase 1 — Comando de voz (o jogador fala a ação)

- Botão de microfone no campo de ação: fala, o navegador transcreve em pt-BR
  (SpeechRecognition) e o texto cai no campo **editável** — o jogador confere e só então
  envia. Nunca envia sozinho.
- Permissão de microfone pedida só no primeiro toque; negada, o botão some sem insistir.
- Onde não há reconhecimento (parte dos navegadores), o botão nem aparece.
- Privacidade: o áudio vai para o serviço de reconhecimento do próprio navegador; o jogo
  não grava nem guarda áudio. Isso fica escrito na tela, em linguagem simples.

Entrega: jogar falando, bom para live e para quem digita devagar no celular.

## Fase 2 — Sons do jogo (dado, combate e ambiente)

- Sons curtos gerados no aparelho (WebAudio, sem baixar arquivo pesado): rolar dado,
  acerto, crítico, erro crítico, dano sofrido, subir de nível, rank subindo, item raro,
  abrir baú, vitória e derrota.
- Ambiente por mundo em loop bem baixo (vento em Véspera, engrenagem no Metrônomo, água na
  Aquarela, silêncio e cinza no Cinzário, sussurro no Avesso) — gerado ou sample livre
  leve, carregado sob demanda, nunca na primeira tela.
- Controles separados: voz, efeitos e ambiente, cada um com volume e mudo; tudo desligado
  por padrão até o jogador ligar.
- Respeita o modo silencioso do aparelho na medida do possível e para ao sair da missão.

Entrega: o jogo ganha corpo sonoro sem custo e sem peso.

## Fase 3 — A voz oficial do jogo (servidor, dentro da cota grátis)

A mesma voz para todo mundo, com identidade — o narrador do Multiverso.

- Servidor gera o áudio da narração (Google Cloud TTS, voz pt-BR escolhida pelo Erick
  entre WaveNet e Neural2) e entrega junto do turno; o cliente toca em fila, por frase.
- **Cache por texto:** falas fixas (Prova da Guilda, aberturas de saga, tutoriais) são
  geradas uma vez e reutilizadas; narração única de turno não entra em cache longo.
- **Tetos duros:** caracteres por jogador por dia e teto mensal do servidor; ao bater o
  teto, cai automaticamente para a voz do navegador (Fase 0) sem o jogador perceber erro.
  Alerta de orçamento no Google Cloud configurado antes de ligar.
- Chave do serviço só no servidor (`.env`), nunca no cliente; CSP ajustado para o áudio
  do próprio domínio (`media-src 'self'`), sem abrir para terceiros.
- Painel ADM: caracteres gerados no dia/mês, quantos turnos caíram para a voz do
  navegador e custo estimado — na mesma aba Narrador das métricas de reserva.
- Quem tem Pro pode ter teto maior; Diamantes continuam só cosmético (voz não é poder).

Entrega: identidade sonora do jogo, custo zero dentro da cota, sem risco de conta surpresa.

## Fase 4 — A voz do Mestre Brejo (personagem e live)

- Desenhar a voz do Brejo: velho sapo mago, voz rouca e calorosa, ritmo de contador de
  histórias ("Senta no brejo que lá vem história"). Candidatas geradas e aprovadas pelo
  Erick antes de qualquer uso — mesmo padrão da tabela de nomes.
- Usos curtos e fixos: saudação ao abrir o jogo, início da Prova, subida de rank, tela de
  derrota/vitória e a cutscene de abertura quando ela existir. Clipes gerados uma vez e
  guardados como arquivo do jogo (aqui o ElevenLabs pode entrar, pelo desenho da voz,
  sem custo por turno).
- **Live sem rosto:** página de overlay para o OBS/TikTok que lê a narração com a voz
  oficial e mexe a boca do avatar pelo volume do áudio (substituindo o abrir/fechar
  idêntico de hoje), com o jogo em tela cheia e o Brejo no canto.

Entrega: o Brejo vira personagem de verdade, no jogo e na live.

## Ordem e dependências

0 → 1 → 2 são independentes e grátis; podem ir em qualquer ordem, mas a 0 é a que o
jogador sente primeiro. A 3 depende da 0 (a fila e os controles são os mesmos; muda a
fonte do áudio). A 4 depende da 3 para a live ler com a voz oficial, mas os clipes fixos
do Brejo podem vir antes.

## O que fica de fora por enquanto

- Diálogo por voz em tempo real com o narrador (conversar falando e ouvindo sem turno):
  muda o desenho do jogo e o custo; só com decisão nova do Erick.
- Voz diferente para cada NPC: bonito, mas multiplica custo e complexidade; a Fase 3 já
  deixa a porta aberta (voz por personagem nas falas marcadas).
- Clonar a voz do Erick: só se ele pedir, com consentimento e uso definidos.

## Prompt da Fase 0 para o Claude Cloud (colar quando aprovar)

> Fase 0 do plano de voz (`docs/` ou arquivo do plano): narrador lendo a narração em voz
> alta com a voz do navegador (Web Speech API), sem custo e sem tocar no servidor.
> Antes de codar, apresente só o plano desta fase e aguarde minha aprovação. Um PR só,
> sem merge nem deploy até eu dizer "pode subir". Regras: voz é camada opcional e nunca
> trava o turno; lê só a narração, por frases conforme o streaming chega; parar é um
> toque e trocar de tela para a fala; escolha de voz pt-BR, velocidade e tom salvos nas
> preferências; limpeza do texto só para a fala, sem mudar o texto exibido; sem voz
> pt-BR no aparelho, avisar sem erro; código de voz fora do peso da primeira tela
> (teto de 275 KB no CI continua valendo); simetria no celular (360×640 e 412×892) e no
> desktop, no padrão visual atual; testes da fila, da limpeza e do parar, com
> `speechSynthesis` simulado; atualizar `docs/mapa-do-que-falta.md` no mesmo PR.

## Fase 0 — como ficou no código (PR #174)

- `static/voz.js` (módulo, fora da primeira tela): limpeza só para a fala, divisão em frases, escolha da voz
  pt-BR e a fila do narrador. O `app.js` só o baixa com `import()` quando a voz liga ou o painel Aparência
  abre; a primeira tela ganhou só o botão, a faixa, os ajustes e o CSS deles.
- **Botão de alto-falante** no cabeçalho da missão (entre o título e a Ficha), no padrão dos outros botões
  do cabeçalho. Só aparece se o navegador fala. Desligado por padrão.
- **Faixa "Narrador lendo"** acima do campo de ação com Pausar/Continuar e Parar (44 px), só enquanto fala.
- **Ajustes** no painel Aparência, abaixo de "Som dos dados": voz (só as pt-BR do aparelho; o português de
  Portugal fica de fora), velocidade 0,8× a 1,3×, tom 0,5 a 1,5 e "Ouvir exemplo".
- **Preferências na conta**: `POST /api/eu/preferencias` aceita `voz: {ligada, voz, velocidade, tom}`
  (validado em `app/rotas_comum.py::validar_voz`); o `/api/eu` devolve a voz com o padrão desligado. O nome
  da voz é de cada aparelho: em outro aparelho, o jogo escolhe a melhor pt-BR que houver lá.
- **Streaming**: cada `token` manda o texto acumulado (rascunho) e a voz lê as frases já completas; a frase
  pela metade espera. No `done`, o texto final (sem as linhas do motor) é comparado com o que já saiu: se
  igual, segue; se uma frase mudou, a voz corta e retoma da primeira frase que mudou. `troca` com rascunho
  (o narrador recomeça) e `erro`/`cota` param a voz.
- **Parar**: mandar outra ação, sair da missão (o `#jogo` escondido), esconder a aba ou fechar a página.
  Abrir Mapa, Mochila ou Diário não para (continua na missão).
- **Pausar** é próprio (cancela e lembra a frase da vez), porque o `pause()` do Android não volta.
- **Safari/iOS**: ao ligar, uma fala vazia dentro do próprio toque libera a voz; com a voz já ligada no
  perfil, o primeiro toque na página faz o mesmo.
- **Sem voz pt-BR**: aviso na barra de status ("Este aparelho não tem voz em português. A narração segue em
  texto.") e no painel; nada quebra. Sem Web Speech: o botão e os ajustes nem aparecem.
- **Limpeza da fala**: tira emojis, glifos do motor e marcações; "1d20+3" vira "1 dê 20 mais 3", "+2" vira
  "mais 2", "12/20" vira "12 de 20", PV, PE, CA, CD e XP por extenso, travessão vira pausa. Frase com mais de
  220 caracteres é quebrada na vírgula (o Chrome corta falas longas).
- **Testes**: `tests/js/voz.test.mjs` (speechSynthesis simulado: fila, limpeza, rascunho trocado, pausa,
  parar, sem voz pt-BR, erro do navegador) e `tests/test_voz_narrador.py` (preferências, módulo fora da
  primeira tela, o turno nunca espera a voz).
- **Fora desta fase**: a campanha em grupo (não usa streaming; dá para ligar depois) e as Fases 1 a 4.

### Ajuste depois do deploy (12/12)

No deploy, a voz "não apareceu". O botão só existia dentro da missão e sumia por inteiro nos navegadores sem
Web Speech, como os que abrem dentro do Discord e do WhatsApp. Agora:
- o botão de alto-falante da missão fica sempre à vista e, sem voz no navegador, o toque explica: "Este
  navegador não lê em voz alta. Abra o jogo no Chrome ou no Safari para ouvir o narrador.";
- o menu da conta tem **Voz do narrador**, que abre o painel Aparência já na parte da voz;
- o painel tem a caixa **Ler a narração em voz alta**, ligada ao mesmo estado do botão.

## Fase 3 em teste — vozes do servidor (PR #178, 12/12)

A Sasa achou a voz do aparelho robótica e pediu para comparar três vozes gratuitas, escolhidas em Aparência > Voz do narrador > De onde vem a voz:

- **Microsoft Edge** (`edge-tts`): Francisca, Antônio e Thalita. É a mais natural. Usa o serviço de leitura do Edge, que não é uma API oficial e pode parar sem aviso.
- **Kokoro** (`kokoro-onnx`, modelo int8 de ~90 MB): Dora, Alex e Santa. Roda na CPU do servidor, cerca de 1 s por frase com onnxruntime 1.32.
- **Piper** (`piper-tts`, modelos medium de ~60 MB): Faber, Cadu e Jeff. Roda na CPU do servidor. É GPL, o que não pesa por rodar só no servidor.

Como ficou no código:

- `app/voz_servidor.py` e `app/rotas_voz.py`: `POST /api/voz/falar` devolve MP3. Tem cache por texto e voz, limite diário por jogador (`RPG_VOZ_LIMITE_DIA`), no máximo `RPG_VOZ_SIMULTANEAS` sínteses ao mesmo tempo e tempo máximo por frase. `GET /api/voz/motores` lista o que está instalado e baixado.
- Os modelos baixam uma vez, em segundo plano, para a pasta `vozes` ao lado do banco (ou `RPG_VOZES_DIR`). Até lá, e em qualquer falha, a frase sai na voz do aparelho.
- `static/voz.js`: busca a próxima frase enquanto a atual toca e usa um único `<audio>`, o mesmo que o toque libera no iPhone.

Depois do teste, a Sasa escolhe uma fonte para ser a voz padrão, e as outras saem.

### Emoção na leitura (12/12)

A Sasa escolheu o Kokoro (voz Santa) e pediu entonação e emoção, sem custo. O Kokoro não tem controle de emoção, então a emoção vem de fora da voz:

- **Dramatização por frase** (`dramatizar` em `static/voz.js`): exclamação acelera e sobe o tom, pergunta sobe o tom, reticências desaceleram e alongam a pausa. Palavras de tensão (sangue, grito, explode, espada…) aceleram; palavras de mistério (silêncio, sombra, névoa, devagar…) desaceleram, descem o tom e alongam a pausa. Os fatores multiplicam a velocidade e o tom do jogador.
- **Pausas entre frases**, de 120 a 800 ms, conforme a pontuação e o clima.
- **Falas de personagens em outra voz**: diálogo com travessão (no começo da linha ou depois de um fim de frase) ou entre aspas sai separado da narração. Em "Voz dos personagens", o padrão é a voz do mesmo motor que mais contrasta com a do narrador (Santa → Alex). Também dá para usar a mesma voz, que fica com o tom um pouco mais alto. Na voz do aparelho, a fala só muda de tom.
- **Tom no Kokoro e no Piper**: antes era ignorado. Agora o áudio é reamostrado, e a síntese é pedida com a velocidade compensada, para a duração não mudar.
- A caixa "Dar emoção à leitura" desliga tudo isso (fica salva na conta como `dramatizar`; a voz dos personagens fica como `vozFalas`).

### Santa (narrador) como voz padrão (12/12)

A Sasa comparou seis variações da Santa e escolheu a mistura com o Onyx. Também apontou que "a porta explode" soava robótico.

- **Santa (narrador)** (`santa_narrador`): 70% Santa e 30% Onyx, a média dos vetores de estilo do Kokoro (`KOKORO_MISTURAS` em `app/voz_servidor.py`). Passa a ser a voz padrão de quem nunca escolheu outra (`fonte: kokoro`). Quem já escolheu outra voz continua com ela.
- **Causa do trecho robótico:** a frase acelerava 13% e subia o tom ao mesmo tempo. No Kokoro e no Piper, subir o tom é feito por reamostragem, que soa como fita acelerada. Agora a dramatização nesses motores mexe só no ritmo e nas pausas, e o ritmo fica entre -10% e +8%. O tom escolhido pelo jogador continua valendo.
- **Aberturas de suspense** ("De repente,", "Então,", "Nesse instante,"…) viram uma frase própria, com uma pausa antes do que vem depois.

### Ajuste do dado e da fila (21/12, relato do Erick jogando o evento)

Três defeitos achados em jogo real, com causa no código:

- **O dado não era narrado.** O evento `dados` só animava a mesa na tela; no `done`, as linhas da
  rolagem eram retiradas do texto da voz (a regra "o resultado aparece uma vez só" era da tela) e,
  por cima, toda linha de mecânica (🎲/⚔️) é filtrada da fala. Quem ouve não sabia do dado.
  Correção: o **gancho do dado** (`ganchoDoDado` em `static/voz.js`) — uma frase de narrador montada
  do resumo estruturado do motor (rótulo, natural, total, alvo, desfecho), falada quando a mesa
  termina de rolar, antes da prosa. O tema vai na pontuação (crítico com exclamação, 1 natural com
  reticências), que é o que a dramatização lê. Ataque extra: um gancho por golpe.
- **Falas demorando a começar.** Na voz do servidor, a síntese leva ~1s por frase e o
  pré-carregamento era de uma frase só: frase curta acabava antes de a próxima ficar pronta.
  Correção: a fila se aquece com **até 3 frases à frente** (`preaquecer`), já na chegada do texto.
  No navegador, a fala seguinte agora acorda o `speechSynthesis` pausado do Chrome (`resume()`).
- **Voz do aparelho robótica.** Dentro da fonte "navegador", a escolha da voz (`escolherVoz`)
  agora prefere as vozes de rede (Google/Microsoft online) à voz local padrão do aparelho, que é a
  compacta e metálica. É o teto da fase: a prosódia é a do TTS do aparelho — naturalidade de verdade
  é a voz do servidor (Kokoro/Edge), que já é o padrão de quem nunca escolheu fonte.
