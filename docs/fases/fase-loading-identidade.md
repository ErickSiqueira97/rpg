# Tela de carregamento com a identidade do jogo

Origem: sugestão do Samuel (testador), 22/12/2026 19:50. Ao entrar no aplicativo o jogador via o formulário de
login piscar e depois uma tela vazia enquanto a cadeia de `abrirJogo()` (eu, heróis, missões, cidade, saúde, duelos,
sagas) respondia; nas trocas de tela pesadas, o conteúdo pulava. Pedido: uma animação de carregamento na abertura e
a MESMA tela reaproveitada em qualquer ação que precise carregar. Só tela: nenhuma regra, rota ou narração muda.

Branch `caju/loading-identidade`, base `main` em `dec3576` (pós-#432). Sem push e sem PR: a mesa publica pela fila.

## O desenho

1. **Um componente só** (`#carregando` no `index.html`, estilo no topo do `styles.css`, controle em
   `static/carregando.js`): fundo na paleta escura do jogo, o d20 do ícone oficial (versão leve em
   `static/img/d20-carregando.webp`) girando devagar e pulsando com brilho dourado, e uma frase curta de clima que
   varia ("O Mestre embaralha os dados…", "Acendendo as velas da Guilda…"). Plano (Regra 10): nada de caixa, só o
   dado e a frase sobre o fundo.
2. **Abertura**: o `tema.js` (síncrono no `<head>`) marca `html[data-abrindo]` quando há sessão salva; com a marca, o
   fundo escuro cobre a página desde a primeira pintura (o login não pisca). O dado e a frase só surgem depois de
   300 ms (atraso no CSS): abertura instantânea não mostra animação. Sem sessão, nada muda: o login é a tela útil.
3. **Trocas de tela** (`rpgCarregando.durante(promessa)`): entrar na missão (criar e abrir), na mesa em grupo, no
   duelo ao vivo e abrir a Loja. A tela só aparece se a espera passar de 300 ms; carga instantânea não pisca.
4. **Saída**: fade de 250 ms quando o conteúdo chega. **Teto** de 12 s: a tela some sozinha e o jogo mostra o que
   houver; na abertura, sem jogador carregado, volta o login com um aviso amigável na barra de status (o mesmo
   `say()` das outras telas). Falha de rede na abertura também volta ao login (antes ficava tudo escondido).
5. **Acessibilidade**: `role="status"`/`aria-live`, `aria-busy` no `body` enquanto carrega e, com
   `prefers-reduced-motion`, o dado não gira (só o brilho respira).

## Passos

- [x] 1. Documento da fase
- [x] 2. Arte leve do d20 (`d20-carregando.webp`, 160 px, 7.508 B, fundo do ícone recortado por inundação a partir dos cantos)
- [x] 3. Componente: HTML + CSS + `carregando.js` + marca no `tema.js`
- [x] 4. Abertura ligada ao `abrirJogo()` (com teto e queda para o login)
- [x] 5. Trocas de tela: missão (criar e abrir), mesa em grupo, duelo, Loja e também o login/cadastro
- [x] 6. Testes focados (Python + JS) e checador `scripts/ux/checar-carregando.mjs` com prints nas 3 vistas
- [x] 7. ruff + catraca + RESUMO

## RESUMO

**Feito.** Uma tela de carregamento só para o jogo todo, com o d20 do ícone oficial rolando com brilho dourado e uma
frase de clima trocando a cada 3,5 s (8 frases originais, nenhuma com vocabulário de mar), sobre o fundo escuro fixo
(`--fixo-noite` → `--fixo-breu`) nos dois temas. Plana: sem borda nem caixa (Regra 10).

- **Abertura**: o `tema.js` marca `html[data-abrindo]` quando há sessão; o fundo cobre tudo desde a primeira pintura (o
  login não pisca mais), o dado e a frase surgem depois de 300 ms e a tela sai com fade quando o saguão já está à vista.
  Sem sessão, nada muda (o login é a tela útil).
- **Trocas de tela**: `rpgCarregando.durante(promessa)` no login/cadastro, criar e abrir missão, abrir a mesa em grupo,
  abrir o duelo e abrir a Loja. Só aparece se a espera passar de 300 ms; esperas encadeadas (60 ms de emenda) viram uma
  tela só, sem apagar e acender no meio.
- **Nunca trava**: teto de 12 s. Na abertura, com o jogador já carregado, abre o saguão com o que houver; sem ele, volta o
  login com o aviso "A Guilda está demorando a responder…" na barra de status, e o saguão abre por cima quando a resposta
  chega (o aviso some). Correção de quebra: a abertura que **falhava** deixava login e saguão escondidos (tela vazia);
  agora volta ao login com "Entre de novo.".
- **Acessibilidade**: `role="status"` + `aria-live`, `aria-busy` no `body` enquanto carrega, `prefers-reduced-motion`
  tira a rolagem (só o brilho respira). O termo de conduta pendente na abertura esconde a tela antes do modal.

**Provas.**
- `node --test tests/js/*.test.mjs`: 327 ok, 0 falha (novo `tests/js/carregando.test.mjs`, 7 casos: carga instantânea
  não mostra, 300 ms mostra, fade, emenda, falha de rede, teto, abertura e rodízio das frases).
- `tests/test_carregando.py` (8, fiação) + os 106 arquivos Python que leem os estáticos mexidos: 1228 ok, 3 pulados.
- `scripts/ux/checar-carregando.mjs` (servidor em modo falso): 48 OK, 0 falha, em 360×640, 412×892 e 1366×768 —
  aparece na abertura antes do conteúdo e cobre o meio da tela, o login nunca fica à vista, some 300–360 ms depois do
  saguão aparecer, não aparece em carga instantânea de 100 ms, aparece em 900 ms, cobre a entrada na missão, dado
  centrado (desvio 0 px), 0 borda, sem erro de JS; teto de 1,5 s em 360 sai sozinho e volta ao saguão depois. Prints:
  `abertura-*`, `saguao-*`, `missao-*` e `teto-360x640`. Entrou como passo do CI (job "testes de tela").
- Regressão: `checar-ci.mjs` (com axe) e `checar-termo-a1.mjs` verdes; `ruff check .` limpo; `python scripts/catraca.py`
  verde (54 funções acima de 12, como antes; mypy do motor 0).
- Peso da primeira tela: 232,3 KB gzip (teto 240; `carregando.js` = 1,1 KB). O d20 (7,5 KB) é `loading="lazy"`: sem
  sessão, só baixa quando a tela aparece.

**Divergências do pedido (nomear no PR).**
1. `tests/test_loja_tela.py` procurava o literal `await carregarLojaJs()`; virou `await carregando(carregarLojaJs())`.
   A regra testada (o `loja.js` baixa antes de desenhar a Loja) continua a mesma.
2. `tests/js/entrada-saguao.test.mjs` recorta funções do `app.js`; passou a recortar também o ajudante `carregando`,
   do qual o `abrirSaga` agora depende.
3. Telas pesadas cobertas: missão, mesa em grupo, duelo, Loja e login. Técnicas, Rankings, Bestiário e perfis seguem
  com o carregamento próprio deles (cada um já mostra a sua tela na hora); dá para ligar com uma linha cada, se o Caju quiser.
4. A mesa em grupo e o duelo não têm cena própria no checador (montar uma mesa com dois jogadores dobraria o tempo do
   job); a fiação deles é conferida em `tests/test_carregando.py` e o comportamento é o mesmo componente provado acima.

**Commits** (sem push, sem PR): documento + d20 → componente → ganchos → checador/teste/aviso do teto → teste da Loja →
mapa + RESUMO.

## Diagnóstico do CI vermelho (23/12/2026)

- Única falha: `checar-ci.mjs`, "1280-light aba Loja: … marcada:false", só na corrida do evento PR (o merge com a main
  8985fb5); a corrida de push do mesmo commit passou. Os passos seguintes do job foram pulados, não reprovados.
- **Defeito da main, não desta fase**: o `close` atrasado do diálogo da Loja desmarcava a aba reaberta. Sonda que força
  a ordem (fechar e tocar na aba na mesma tarefa): desmarcada 5/5 na 8985fb5 sem este PR e 5/5 com ele; marcada 5/5 na
  main cfc57f97 e 5/5 aqui depois do merge. A correção é a do #443.
- Merge da main cfc57f97: três conflitos (`abrirLoja` e `abrirSaga` no `app.js`, `abrir` no `duelo-tela.js`). Ficou o
  comportamento da main (guarda `lojaAbrindo`, Loja como tela do lobby, HUD da missão, `modo` do duelo) com a espera
  passando pela tela de carregamento.
