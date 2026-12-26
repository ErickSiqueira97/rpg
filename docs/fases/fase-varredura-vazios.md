# Fase — Varredura Visual, cartão 198: nenhum estado vazio sem moldura nem mensagem

**Achado:** seção "Estados vazios sem mensagem" de `varredura-visual-resultado.md`. Terceiro cartão da
cadeia `app.js`/`index.html`/JS de tela (194 → 188 → 198 → 205). Não toca `gravura.css` nem `ux.css`.
Branch empilhada sobre o 188 (que está sobre o 194): mesma cadeia, mesmo teto de peso.

## Checkpoint vivo

- [x] 1. Reprodução e causas (abaixo).
- [ ] 2. Correção.
- [ ] 3. Testes focados + checadores tocados.
- [ ] 4. Prints A/B, saldo de peso, relatório e op na fila.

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

(preenchido ao fim de cada passo)
