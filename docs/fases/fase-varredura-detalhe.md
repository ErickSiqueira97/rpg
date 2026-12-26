# Fase — Varredura Visual, cartão 194: o detalhe de aventura vira uma folha única e limpa

**Achado:** seção "Detalhe de aventura" de `varredura-visual-resultado.md` (prints
`detalhe-aventura_*` c16/c23/c24/c32/c34 e `_fim`). Primeiro cartão da cadeia
`app.js`/`index.html`/JS de tela (194 → 188 → 198 → 205). Não toca `gravura.css` nem `ux.css`.

## Checkpoint vivo

- [x] 1. Reprodução no servidor falso (porta própria, banco novo): conta com sala de espera +
      partida solo sem turnos do Farol — mesmo estado do print `_fim`.
- [x] 2. Correção em `static/aventuras.js` (o CSS da janela mora nele) e `static/grupo.js`
      (só a confirmação de sair/fechar) — commit `1753373b`.
- [x] 3. Testes focados + checador de aventuras (verdes, abaixo).
- [x] 4. Prints A/B nas 3 réguas, saldo de peso, relatório e op na fila.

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

Só `static/aventuras.js` e `static/grupo.js` (nenhuma linha de `gravura.css`/`ux.css`).

- **Cada ação uma vez:** com mais de uma partida (ou um convite), o rodapé fica vazio e cada
  partida tem a sua linha, sob o título "Suas partidas" ("Seu convite"). A linha se chama pelo
  que é — **Mesa em grupo** / **Partida solo** — quando o nome seria o mesmo do topo. A linha
  solo tem a mesma forma da linha da mesa: nome, estado ("Ainda não começou", "Em andamento"…) e
  herói; sai o metadado cru "Solara · Sem turnos · 25/12/2026" (item 4 do cartão 188, que mora
  nesta mesma linha).
- **Botão de sair diz o que acontece:** "Fechar a sala" / "Sair da sala" / "Sair da mesa" para a
  mesa, "Abandonar" para a solo (também no `#prep-abandonar` do rodapé de partida única).
  O cartão da lista segue com "Abandonar" (o checador de Aventuras pina).
- **Uma pergunta por ação:** `perguntaSair(m)` em `grupo.js` é a única confirmação de sair da
  mesa — a mesma pelo Abandonar de Aventuras e pelo botão de dentro da sala (antes eram duas, com
  títulos e textos diferentes para fechar a mesma sala). A solo pergunta "Abandonar a partida
  solo?" (não se confunde com o "Fechar a sala?" da mesma aventura).
- **Objetivos como trilha:** um marco redondo por objetivo ligado ao próximo por um fio, sem
  número visível nem fio pontilhado de formulário; cumprido = marco cheio em ouro. O número
  segue no leitor de tela (`.etapa-numero` vira texto só para leitor).
- **Recompensa como prêmios:** "Recompensa" (ou "Você ganhou") com cada prêmio por si
  (**180** XP · **50** Runas · Água do Relento…), sem o "+" de texto corrido.
- **Mapa:** a prévia vira um alvo só — tocar nela abre o mapa; "Abrir mapa" mora no canto da
  prévia (não cai mais na dobra atrás do rodapé no 360); o número dos pontos sob a névoa não
  aparece na miniatura.
- **Abas vazando:** no celular a fresta à volta da janela continua (tocar nela fecha — o
  checador pina), mas o véu passou de 65% para 94%: as abas da lista não aparecem mais cortadas
  acima da janela. (A 1ª tentativa, janela em tela cheia, tirava o fundo de tocar e reprovava o
  checador; trocada, sem mexer no teste.)
- **X único:** saiu o `outline-offset: -4px` que desenhava o foco dentro do círculo (anel duplo);
  o × usa o foco do padrão `.fechar-x`.

## Prova (servidor falso `RPG_LLM_FAKE=1`, Chromium headless, base `2402e776`)

- Prints A/B: `auditoria-141-sprint/prints-extra/fix-detalhe-{antes,depois}-{360,412,1366}_{topo,meio,fim,confirma1,confirma2}.png`.
  Botões da folha, mesmo estado (sala de espera + partida solo do Farol):
  antes `× · Abrir mapa · Ir para a sala · Abandonar · Continuar · Abandonar · Ir para a sala`;
  depois `× · Abrir mapa · Ir para a sala · Fechar a sala · Continuar · Abandonar` (nada repetido).
- Testes focados: 44 arquivos pytest que leem `aventuras.js`/`grupo.js` = 547 verdes; JS
  397/397; `test_peso_do_front.py` 4/4; catraca exit 0.
- `scripts/ux/checar-aventuras.mjs` nas 3 réguas: 345 OK, 0 FALHA.
- Peso da primeira tela (gzip, minificado): base 245.758 B → 245.742 B (**−16 B**; teto 245.760 B).
  `aventuras.js` não entra na primeira tela (baixa ao abrir Aventuras).

## Fora deste cartão (registrado para a mesa)

- **Sala de espera** (7 vagas "Convidar" para grupo de 1): já corrigida pelo cartão 197
  (`caju/varredura-mesa-sala`, op na fila). Não toquei o bloco dos assentos de `grupo.js`.
- **"Começar missão" hachurado:** é o `:disabled` global zebrado de `ux.css` (~:2215) — cartão 204.
- **Saldos 0/0 na sala:** é o saldo real da conta nova (0 Diamantes, 0 Runas), não defeito de tela.
- **Mapa em tela cheia:** o nome "Terra incógnita N" e o número no marco são decisão pinada
  (`tests/test_mapas.py`, `tests/test_nevoa.py`, `tests/js/mapa-nevoa.test.mjs`); o painel do nó
  com altura vazia é da folha do mapa — cartão 196. Aqui só a miniatura do detalhe mudou.
- **Pins `?v=`:** trocados pelo hash do conteúdo ao servir (`app/estaticos.py`); não subi
  `grupo.js?v=` à mão para não colidir com a mesma linha que o 197 sobe.
