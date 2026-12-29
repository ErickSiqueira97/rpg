# Fase — Varredura Visual, cartão 188: nenhum texto cru de sistema na tela

**Achado:** seção "Texto cru de sistema" de `varredura-visual-resultado.md`. Segundo cartão da
cadeia `app.js`/`index.html`/JS de tela (194 → 188 → 198 → 205). Não toca `gravura.css` nem `ux.css`.

## Checkpoint vivo

- [x] 1. Causas lidas no código (base `2402e776`).
- [x] 2. Correção (branch empilhada sobre o 194 — ver Divergências).
- [x] 3. Testes focados + checadores de tela tocados (verdes, abaixo).
- [x] 4. Prints A/B nas 3 réguas, saldo de peso, relatório e op na fila.

## Causas

1. **Heróis — URL crua truncada** (`static/retorno.js:47-57`): o convite de amigo mostrava o link
   inteiro num `<input>` somente-leitura (`127.0.0.1:8795/?convit…`), só para servir de plano B
   do "Copiar link".
2. **Mesa — erro do "Copiar link" com o token** (`static/grupo.js:647`): quando o navegador recusa
   a área de transferência, o aviso dizia "Não deu para copiar. O link da sala é <URL com o token>".
3. **Menu do avatar — código cru** (`static/index.html:47`): o nome de usuário da conta
   (`audmy364pll1` na auditoria) aparecia sozinho no topo do menu, sem dizer o que é.
4. **Detalhe no fim — "Solara · Sem turnos · 25/12/2026"**: a linha da partida solo no detalhe
   de aventura. **Entregue no cartão 194** (`caju/varredura-detalhe`), que reescreveu essa mesma
   linha de `aventuras.js`; este cartão não toca `aventuras.js` para não conflitar.
5. **Rankings — subtítulo-espelho** (`static/rankings.js:405-406`): a 2ª linha repete o nome do
   herói quando ele já está no nome do jogador ("liga_beta / Beta", "quati / Quati").

## Correção

- **Heróis (convite de amigo, `retorno.js`):** sai o campo com a URL; fica a frase "Seu link de
  convite está pronto para enviar." ao lado do "Copiar link". Copiar tenta a área de transferência,
  depois o comando antigo num campo fora da tela (que some na hora), depois o compartilhar do
  aparelho; se nada der, o aviso é "Não deu para copiar o link aqui. Tente de novo em instantes."
- **Sala (`grupo.js`):** o erro do "Copiar link" diz só "Não deu para copiar." — sem URL e sem o
  token da sala; os botões de WhatsApp e Discord estão logo ao lado.
- **Menu da conta (`index.html`):** o nome de usuário ganha o rótulo — "Conta cru188". O `id`
  passou para o `<span>` do nome (o `textContent` dele segue igual ao usuário, como o
  `checar-topo-heroi` confere); o estilo `.menu-conta-nome` (ux.css) continua no `<p>`.
- **Rankings (`rankings.js`):** a 2ª linha com o herói só aparece quando o nome do jogador não
  contém o nome do herói ("lyra / Lyra" e "teo_rio / Rio" viram só o nome; "marta / Bento" e
  "sol / Solara" seguem com o herói).
- **Item 4:** entregue no 194 (mesma linha de `aventuras.js`).

## Prova (servidor falso, Chromium headless)

- Prints A/B nas 3 réguas: `auditoria-141-sprint/prints-extra/fix-texto-cru-{antes,depois}-{360,412,1366}_{herois-convite,herois-convite-recusa,menu-conta,sala-copiar,rankings}.png`.
  Aviso da sala com a cópia recusada: antes "Não deu para copiar. O link da sala é
  http://127.0.0.1:8842/?sala=YWQng8…" → depois "Não deu para copiar.". Menu: antes "cru188" →
  depois "Conta cru188". Rankings 4º-7º: antes `sol / Solara · lyra / Lyra · marta / Bento ·
  teo_rio / Rio` → depois `sol / Solara · lyra · marta / Bento · teo_rio`.
- Testes focados: 54 arquivos pytest (os que leem `retorno.js`/`grupo.js`/`rankings.js`/
  `aventuras.js`/menu da conta + peso, chips do HUD, layout) = 594 verdes; JS 397/397.
- Checadores: `checar-herois-tecnicas` 108 OK/0 FALHA (passo do CI), `checar-topo-heroi` 38 OK,
  `checar-rankings` 193 OK.
- Peso da primeira tela: **245.747 B** (teto 245.760). Sobre o 194 (245.742): **+5 B**; contra a
  main `2402e776` (245.758): **−11 B**.

## Divergências

1. **Branch empilhada sobre o 194** (`caju/varredura-detalhe`): sozinho, o 188 passava do teto
   (a main tem 2 B de folga e o rótulo da conta custa bytes no `index.html`); os dois cartões são
   da mesma cadeia e mexem em `grupo.js`. O PR mostra os commits do 194 até ele entrar; depois do
   squash do 194, rebasear com `git rebase --onto main b7bf3fd0`.
2. **`checar-herois-tecnicas.mjs` atualizado ao requisito novo:** ele conferia "link e Copiar link
   na mesma linha" (o campo com a URL). Agora confere a frase do link e o botão na mesma linha
   **e** que não há URL crua nem campo de URL no bloco — a mesma força, mais uma condição.
3. **Aviso da sala mais curto** ("Não deu para copiar.") para caber no teto de peso; a saída
   (WhatsApp/Discord) está à vista ao lado do botão.

## Para a mesa (fora dos meus arquivos)

- `ux.css:2874` (`#lobby .convite-amigo > input {…}`) ficou sem alvo — limpeza opcional do dono
  do `ux.css`. O teste `test_herois_tecnicas_redesenho.py` pina a regra de grade da linha 2871,
  que segue valendo (frase na coluna 1, botão na 2).
