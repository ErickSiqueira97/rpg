# Fase — Varredura Visual, cartão 194: o detalhe de aventura vira uma folha única e limpa

**Achado:** seção "Detalhe de aventura" de `varredura-visual-resultado.md` (prints
`detalhe-aventura_*` c16/c23/c24/c32/c34 e `_fim`). Primeiro cartão da cadeia
`app.js`/`index.html`/JS de tela (194 → 188 → 198 → 205). Não toca `gravura.css` nem `ux.css`.

## Checkpoint vivo

- [x] 1. Reprodução no servidor falso (porta própria, banco novo): conta com sala de espera +
      partida solo sem turnos do Farol — mesmo estado do print `_fim`.
- [ ] 2. Correção em `static/aventuras.js` (o CSS da janela mora nele) e `static/grupo.js`
      (só a confirmação de sair/fechar chamada de Aventuras).
- [ ] 3. Testes focados + checador de aventuras.
- [ ] 4. Prints A/B nas 3 réguas, saldo de peso, relatório e op na fila.

## Causas (lidas no código, base `2402e776`)

- **Abas vazando acima da folha:** no celular a janela tinha `calc(100dvh - 1rem)` com uma
  "fresta" de 8 px à volta; pelo véu de 65% as abas da lista apareciam cortadas no meio.
- **"IR PARA A SALA" duplicado / "ABANDONAR" 2× / título 2×:** com mais de uma partida, o
  `blocoDaAcao` punha no rodapé a ação da 1ª partida **e** a lista de partidas repetia a
  mesma ação na linha dela; cada linha levava o título da aventura (o mesmo do topo) e os dois
  botões de sair diziam "Abandonar", embora um feche a sala e o outro descarte a partida solo.
- **Duas confirmações:** "Abandonar" da sala de espera (Aventuras) e "Fechar a sala" (dentro da
  sala) faziam a mesma coisa com títulos e textos diferentes.
- **Objetivos de formulário:** lista numerada com fio pontilhado por linha.
- **Recompensa em texto corrido:** `textoRecompensa` juntava tudo com " + ".
- **"Terra incógnita 1/2":** a prévia do mapa desenhava o número de cada ponto sob a névoa e
  deixava os nós como botões sem efeito (o crawler leu "Terra incógnita 11").
- **"Abrir mapa" cortado (360):** o botão vinha numa linha própria abaixo da prévia e caía na
  dobra, atrás do rodapé preso.
- **X com aparências diferentes:** o `outline-offset: -4px` da janela desenhava o foco *dentro*
  do círculo do ×, um anel duplo carmim que só ele tinha.

## Correção

(preenchido ao fim de cada passo)
