# Fase — Varredura Visual, cartão 188: nenhum texto cru de sistema na tela

**Achado:** seção "Texto cru de sistema" de `varredura-visual-resultado.md`. Segundo cartão da
cadeia `app.js`/`index.html`/JS de tela (194 → 188 → 198 → 205). Não toca `gravura.css` nem `ux.css`.

## Checkpoint vivo

- [x] 1. Causas lidas no código (base `2402e776`).
- [ ] 2. Correção.
- [ ] 3. Testes focados + checadores de tela tocados.
- [ ] 4. Prints A/B nas 3 réguas, saldo de peso, relatório e op na fila.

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

(preenchido ao fim de cada passo)
