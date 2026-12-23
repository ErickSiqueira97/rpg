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
- [ ] 3. Componente: HTML + CSS + `carregando.js` + marca no `tema.js`
- [ ] 4. Abertura ligada ao `abrirJogo()` (com teto e queda para o login)
- [ ] 5. Trocas de tela: missão, mesa em grupo, duelo, Loja
- [ ] 6. Testes focados (Python + JS) e checador `scripts/ux/checar-carregando.mjs` com prints nas 3 vistas
- [ ] 7. ruff + catraca + RESUMO
