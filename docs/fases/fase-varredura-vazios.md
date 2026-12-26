# Fase — Varredura Visual, cartão 198: nenhum estado vazio sem moldura nem mensagem

**Achado:** seção "Estados vazios sem mensagem" de `varredura-visual-resultado.md`. Terceiro cartão da
cadeia `app.js`/`index.html`/JS de tela (194 → 188 → 198 → 205). Não toca `gravura.css` nem `ux.css`.
Branch empilhada sobre o 188 (que está sobre o 194): mesma cadeia, mesmo teto de peso.

## Checkpoint vivo

- [x] 1. Reprodução e causas (abaixo).
- [x] 2. Correção (`f274ca4b`).
- [x] 3. Testes focados + checadores tocados.
- [x] 4. Prints A/B, saldo de peso, relatório e op na fila.

## Causas (reproduzidas no servidor falso)

1. **Sondas hub2/hub3/hub4 — telas em branco, avatar vazio, chip de Runas sumindo.** Reproduzido com
   o próprio script da sonda 4 contra o servidor desta frente: a aba Heróis fica vazia com
   `data-vista="lista"`, `#herois-fila` e `#hub` com `display:none` e o painel da Árvore marcado
   `[data-arvore-cheia]`. Causa: ativar a aba Técnicas por código com a tela do herói fechada chama
   `abrirArvoreCheia` (`static/app.js`, `arvoreDepoisDaAba`) num painel que **já nasce invisível**
   (o `#hub` some na vista "lista" do celular); o vigia da tela cheia só reage a mudança de `hidden`,
   então nada desfaz o modo tela cheia, que esconde o resto da tela. A outra chamada
   (`app.js` ~2859) já confere `painel.checkVisibility()`; esta não. Pela rota do jogador (tocar no
   herói, depois em Técnicas — ou tocar no nome do herói no topo) a tela abre normal (provado nas 3
   réguas) — é o mesmo resíduo de robustez que o diagnóstico do cartão 185 registrou.
2. **`pag-privacidade_412_c2` 100% branca:** o clique c2 foi no link `https://rpgmultiverso.com.br`
   do texto da política — navegação para outro endereço (no servidor falso, sem internet, página
   branca de 2,9 KB). Em qualquer instância que não seja a de produção o link tira o jogador do jogo.
3. **"Avisos — Nada esperando você." flutuando sobre a Loja:** é o painel do sino aberto (clique c2),
   com o estado vazio certo, mas na largura da tela e solto do sino. A posição e a largura moram em
   `ux.css:1551` e `:1594` — **não é meu arquivo**; registrado para o dono do `ux.css`.
4. **Termo de Conduta inconsistente:** o "Li e aceito" fica `disabled` enquanto o aceite vai ao
   servidor, e o `:disabled` global de `ux.css` (~:2215, cartão 204) pinta o botão zebrado — a captura
   no meio do pedido sai "hachurada", as outras "cheias". O "bloco escuro" acima é o véu da folha de
   baixo (o Termo é uma `dialog.confirmar` que sobe do pé).

## Correção

1. **Aba Heróis nunca em branco** (`static/arvore.js`, `montar()`): quando a teia do herói termina de
   montar e o painel `#tecnicas-hub` não está visível, abre-se a tela do herói
   (`rpgAbrirTelaHeroi(true)`). A guarda mora no `arvore.js` (sob demanda, 0 B na primeira tela) e não no
   `arvoreDepoisDaAba` do `app.js`: lá ela arriscava a folha da missão, e a lista é escondida pelo
   `gravura.css:3339` (aba Técnicas escolhida), que não é deste lote.
2. **Privacidade na moldura** (`static/privacidade.html`): o endereço do site no texto aponta para `/`.
   Em produção dá no mesmo lugar; em qualquer outra instância o jogador fica no jogo.
3. **"Li e aceito" sem hachura** (`static/termo.js`): o clique duplo é barrado por `aria-busy` em vez de
   `disabled`, então o `:disabled` zebrado do `ux.css` não pega no meio do envio. No erro, a trava sai.

### Para a mesa (arquivos de outros donos)

- `ux.css:1551`/`:1594`: o painel de Avisos (estado vazio certo, "Nada esperando você.") abre na largura
  da tela, solto do sino. Precisa ancorar no sino com largura de painel.
- `ux.css` ~:2215 (`:disabled` global zebrado, cartão 204): qualquer botão desligado durante um envio
  fica hachurado. O Termo já não passa por ali; outros botões ainda passam.
- O "bloco escuro" acima do Termo é o véu da folha de baixo: comportamento certo, nada a mudar.

## Prova

- Antes (código do 188) × depois, nas 3 réguas (`tmp-varredura-c3/provas/c198-{antes,depois}`): no
  celular a vista passa de "lista" com fila e hub invisíveis para "heroi" com a teia à vista; no desktop
  fica igual. Privacidade: o clique fica em `/` (antes: página de erro fora do jogo). Termo durante o envio:
  `disabled=false`, `aria-busy=true`, sem fundo zebrado. O chip de Runas fica à vista em todos os casos.
- pytest dos 7 arquivos que citam `arvore.js`/`termo.js`/privacidade + peso: 61 passaram. JS: 397/397.
- checar-termo-a1 33 OK · checar-herois-tecnicas 108 OK · checar-arvore-centro 19 OK.
- checar-arvore (26 OK, 1 falha "Usar · grátis" na missão em 360), checar-arvore-responsiva (46 OK, para
  na dica do primeiro turno tapando o toque) e checar-arvore-sem-via (1–2 falhas oscilantes em "aviso à
  vista") dão **o mesmo resultado na base do 188, sem esta mudança**: já existiam, não vêm deste cartão.
  Nenhum deles roda no CI.
- Peso da primeira tela: 245.739 B (−8 sobre o 188; os três arquivos tocados não pesam).
