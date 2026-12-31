# Fase — Anime.js, Onda 3: a narração se revelando

Plano de Animação, item 4 (ordem do Erick, 25/12 18:41). Branch `caju/animejs-onda3-narracao`, empilhada sobre
`caju/animejs-onda1-recompensas` (head `3c76f8b1`, PR #597). A mesa publica (sem push, PR nem merge daqui).

Documentos que mandam: `brief-sasa-onda3-narracao.md`, `brief-animejs-onda3.md`, `plano-animacao.md` (as 7 leis) e as
fases do PR 1 e da Onda 1. O ajudante `window.rpgAnimar` (`static/animar.js`) é a única porta de animação: a Onda 3
entra nele, sem motor novo.

## Escopo

A narração do turno ao vivo na **missão solo** (`#log`): a prosa do narrador aparece frase a frase, com ritmo, em vez de
cair pronta. Só isso.

Fora (pendências nomeadas, não silenciosas):
- **Mesa em grupo** (`#grupo-log .grupo-narrador`, `grupo.js`) e **duelo** (`#duelo-log`, `duelo-tela.js`): cada um tem
  o seu próprio desenho da narração, não o `renderizarNarracao` do `app.js`. Ligar os dois é um gancho de uma linha em
  cada arquivo (`rpgAnimar.revelar(nó)`), mas custaria peso na primeira tela (os dois estão nela) e ela não tem folga.
  Fica para quando houver folga ou para a Onda 4 (Mesa Viva).
- Histórico (`renderizarHistorico`, abertura gravada, turno `fechado`): é leitura, não acontece agora; fica parado.
- Linhas do motor (`.mecanica`, "Um combate começa!", consequências, recompensa): são estado do jogo; aparecem na hora.

## Decisões de desenho

- **Estado primeiro.** O texto inteiro entra no DOM do jeito de sempre; a revelação só muda `opacity` de trechos que
  já estão lá. A voz do narrador e o leitor de tela leem o texto completo desde o primeiro quadro. A caixa nasce no
  tamanho final (nada muda de altura enquanto revela).
- **Trecho = frase.** Cada frase da prosa ganha um `<span>` temporário; os nomes realçados (elementos) entram junto da
  frase em que estão. Frases surgem com `opacity` de 0 a 1 (280 ms), 110 ms entre frases, teto de 2,4 s no total (as que
  passam do teto chegam junto da última). Só `opacity`: `transform` não age em `<span>` inline, e trocar para
  `inline-block` mudaria a quebra de linha. No fim (ou no toque), os `<span>` saem e o parágrafo volta a ser idêntico
  ao de antes (`normalize`).
- **Uma revelação por lance, com relógio.** No caminho padrão (chamada única), a narração chega inteira num `token`
  (rascunho) e o `done` a troca pela versão final pouco depois. A revelação começa no rascunho (é quando o texto aparece
  pela primeira vez) e, quando o `done` troca o rascunho pelo final, continua do ponto em que estava, pelo relógio do
  lance: frase cujo horário já passou aparece pronta, as demais seguem no ritmo. Sem isso, ou o final piscaria (texto
  inteiro → some → revela) ou a revelação seria cortada no meio. No streaming (reserva), os pedaços seguintes caem no
  mesmo relógio.
- **Toque pula; ação nova pula.** Toque/clique em qualquer ponto (já era a regra do ajudante) e agora também qualquer
  tecla (o Enter que manda a ação nova, ou começar a digitar) levam a revelação ao fim; o lance fica marcado como
  revelado e o `done` que chegar depois não reencena nada. Controles livres o tempo todo: nada trava campo nem botão.
- **`prefers-reduced-motion`**: o ajudante nem embrulha as frases; o texto aparece inteiro, como hoje. Sem o Anime.js
  (falhou a carga, ainda não chegou), idem.
- **Carga:** o ajudante já baixava ao abrir Aventuras; agora também a cada turno enviado (`prepararAnimacao()` junto do
  `voz("parar")`), em cache depois da primeira vez. Ninguém espera por ele.
- **Peso:** a primeira tela está acima do teto já na base (ver Checkpoint). A lógica nova mora no `animar.js` (fora da
  primeira tela); no `app.js` entram só os ganchos, pagos com enxugamento no próprio `app.js`, saldo ≤ 0.

## Divergências do plano (nomeadas)

1. Revelação por **frase com opacity**, sem o "translate leve" que o brief permitia (motivo acima: inline).
2. A revelação começa no **rascunho** (`token`) e continua no final (`done`) pelo relógio do lance, em vez de animar só o
   texto final.
3. **Tecla** também pula (o ajudante só pulava no toque); vale para as animações das Ondas anteriores também.
4. Grupo e duelo ficam fora (pendência nomeada acima).

## Checkpoint

- [x] PR/documento da fase (`978e6bbc`)
- [x] Peso da base medido: **245.802 B = 240,04 KB gzip** — a base (Onda 1 sobre a main `87acbda8`) já estoura o teto
  em 42 B (`test_primeira_tela_nao_engorda` vermelho antes de qualquer mudança desta frente).
- [x] Ajudante `revelar` (`static/animar.js`, fora da primeira tela) + ganchos no `app.js` (`317a440c`)
- [x] Enxugamento no `app.js`, sem mudar comportamento: saiu `ESTADOS_TECNICA` (sem uso desde a F3) e 3 exports
  `window.*` sem nenhum consumidor no repositório (`rpgExigirTermo`, `rpgContarNumero`, `rpgCarregarAmigosOnline`).
  **Peso: 245.802 → 245.731 B (239,97 KB) — saldo −71 B**; o teste do peso volta a ficar verde (folga 29 B).
  Só os ganchos custariam +23 B.
- [x] Versões `?v=`: `app.js` 125 → 126 (index.html), `animar.js` 2 → 3 (`ANIMAR_JS`). *No rebase pós-merges da
  manhã: a main já estava em `app.js?v=126`, então a onda sobe para **127**.*
- [x] Testes (`ce6bcb91`): `tests/js/narracao-revelar.test.mjs` 9/9; suíte JS **427/427**.
- [x] `ruff check .` limpo; `python scripts/catraca.py` exit 0 (54 funções acima de 12, mypy do motor 0 — sem piora).
- [x] Pytest da vizinhança (111 arquivos que citam `app.js`, `animar` ou `index.html`, inclui o peso):
  **1310 passed, 3 skipped**, 0 falha.
- [x] `04f6d715`: a troca do servidor entra no mesmo relógio; o "pensando" não dispara nem gasta a revelação.
- [x] **Gates refeitos no head `04f6d715`** (retomada pós-reboot de 26/12): testes focados (`narracao-revelar` +
  `animar`) verdes; suíte JS **429/429**; `ruff check .` limpo + `python scripts/catraca.py` exit 0 (54 acima de 12,
  mypy 0); `tests/test_peso_do_front.py` 4/4. **Peso da primeira tela: 245.740 B (239,98 KB; teto 245.760, folga 20 B)
  — saldo líquido da frente −62 B contra a base (245.802 B).**
- [x] Prova nas 3 telas (`animejs-onda3-provas/movimento*.log`, roteiro `provas-onda3.mjs`, app real em modo falso,
  Chromium headless): **14/14 OK em 360×640, 412×892 e 1366×768** — revela frase a frase, texto inteiro no DOM em todos
  os quadros, caixa no tamanho final, campo nunca trava, toque e tecla completam na hora, movimento reduzido = texto
  inteiro de primeira sem baixar o Anime.js. (Cada tela cria 3 contas; o limite de 5 cadastros/IP/hora do servidor
  cortou a rodada única — 412 e desktop rodaram de novo, sozinhas, com banco novo. Nenhum limite foi mexido.)
- [x] Op `push+pr` na fila + relatório (`animejs-onda3-resultado.md`)
- [x] **Rebase pós-merges da manhã (26/12)** sobre a main `921c8188` (depois de #601, dieta, 179, 196, anti-spoiler e
  194). Os 3 commits vazios de re-disparo de CI (`a18bb4ca`, `45c2315a`, `dd5e9278`) ficaram fora; restaram os 6
  commits da onda. Um conflito, em `static/index.html` (pins): `duelos.js` v39 e `grupo.js` v36 ficam como na main (a
  onda não mexe neles); `app.js` vai para **v127**, porque a main já usava v126 com outro conteúdo. `animar.js` v3 não
  colide (a main segue em v2). `animar.js`/`app.js` rebasearam sem conflito. Gates no head novo: suíte JS **442/442**;
  `ruff check .` limpo; `python scripts/catraca.py` exit 0 (54 acima de 12, mypy 0, 2 itens melhoraram);
  `tests/test_peso_do_front.py` 4/4. **Peso: main 245.323 B → head 245.260 B, saldo −63 B** (folga 500 B sob o teto).
  Nada precisou ser enxugado.
