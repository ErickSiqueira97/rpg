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
- [ ] 2. NPC: frase com o próximo passo (missão e Pessoas da mesa).
- [ ] 3. Ideias: a faixa mostra a frase em vez de sumir (missão e mesa).
- [ ] 4. Amigos online (Heróis): próximo passo na frase.
- [ ] 5. Testes focados + peso da primeira tela + prints 360/412/1366.
- [ ] 6. Push e PR draft.
