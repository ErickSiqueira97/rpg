# Cartão 198 — estados vazios de Amigos, Ideias e NPC

Origem: QA (Sol) em produção, 29/12: Amigos, Ideias e NPC abrem vazios para o jogador novo, sem dizer o que é a
tela nem o que fazer. Conta 2, branch `conta2/198-estados-vazios`, base `72ab226f`.

## Diagnóstico (servidor local falso, conta nova, 360×640 e 1366×768)

- **Amigos (aba do lobby):** a main JÁ tem estado vazio (`#amigos-vazio`: arte + "Você ainda não tem amigos.
  Adicione alguém pelo nome ou jogue junto pelo link de uma sala."). Conferido nos dois tamanhos. O bloco
  "Amigos online" da aba Heróis diz só "Ninguém online agora.", sem o próximo passo.
- **NPC (painel Missão da missão solo):** "Nenhum NPC conhecido.", sem dizer onde se encontram NPCs. Na mesa em
  grupo, a lista equivalente é "Pessoas" no Diário ("Ninguém conhecido ainda."), também sem o próximo passo.
- **Ideias (faixa de sugestões da ação):** quando a cena não traz ideia nenhuma, a faixa some inteira (missão solo,
  `atualizarAtalhos` em `static/app.js`; mesa em grupo, `desenharIdeias` em `static/grupo-ferramentas.js`).

## Padrão reutilizado

O da casa para lista vazia dentro de painel: um `<p class="muted">` com a frase (Bestiário "Nenhuma sombra erguida
ainda.", Diário do `tela-jogo.js` "Nenhuma pista ainda. Observar, perguntar e investigar revelam pistas."). Sem
componente novo, sem borda (regra 10). O `vazio-cta` com arte fica só onde já estava (Amigos do lobby).

## Passos (checkpoint)

- [x] 1. Diagnóstico e documento da fase.
- [x] 2. NPC: frase com o próximo passo (missão `static/app.js`, Pessoas da mesa `static/tela-jogo.js`). `42d5a3fe`
- [x] 3. Ideias: a faixa mostra a frase em vez de sumir (missão `static/app.js` + regra de largura em `static/ux.css`;
  mesa `static/grupo-ferramentas.js`). `2afd4a40`
- [x] 4. Amigos online (Heróis): próximo passo na frase (`static/index.html`). `579b30f0`
- [x] 5. Gates: `node --test tests/js/*.test.mjs` 534/534; pytest focado (amigos, NPCs, HUD, tela do jogo, grupo,
  CSP, peso da primeira tela e testes que leem index.html/ux.css/grupo-ferramentas/tela-jogo) 550 passed;
  `trava_padrao.py` sem piora (ux.css 0 → 0). Prints 360/412/1366 da missão (Ideias vazia e NPCs) e da aba Heróis.
- [x] 6. Push e PR draft #682.

## Não verificado

- Faixa de Ideias vazia na mesa em grupo só por leitura de código (sem print): lá a faixa é `flex-wrap` (gravura.css),
  a frase quebra na largura toda.
- Prova jogada em produção: é da mesa.
