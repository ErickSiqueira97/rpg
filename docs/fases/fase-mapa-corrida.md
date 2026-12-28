# Fase: corrida do voltar no mapa em tela cheia (`static/mapa.js`)

Frente paralela da Conta 2, achada na frente das Aventuras (#668). Base: `ssh/main` `af51209f`.
Branch: `conta2/mapa-corrida`.

## O problema
`fecharTelaCheia(true)` chama `history.back()`, que só chega numa tarefa seguinte. Se o mapa reabre antes disso (fechar
e tocar "Abrir mapa" no celular lento, ou `rpgMapa.abrir` com um mapa já aberto, que fecha o anterior por dentro), o
`abrir` novo empilha o passo dele e registra o `popstate`. Aí o popstate atrasado do fechamento anterior chega e fecha
o mapa novo. O histórico fica um passo atrás, então o próximo voltar sai da página.

## A correção (o mesmo padrão do #668)
- `fecharTelaCheia`: antes do `history.back()`, guarda `voltaPendente`, uma promessa que resolve no próximo `popstate`
  (teto de 1 s, para nenhuma abertura ficar presa). Só volta se este mapa chegou a empilhar o passo dele (`t.empilhado`).
  Assim, fechar um mapa reaberto antes do voltar anterior chegar não volta duas vezes.
- `abrir`: o mapa abre na hora (síncrono, `abrir` ainda devolve a instância). Só o `pushState` e o ouvinte do
  `popstate` esperam `voltaPendente`, e só se este ainda for o mapa aberto.
- Diferente do #668: lá a abertura inteira espera. Aqui só o passo do histórico espera, porque `abrir` é síncrono
  e os chamadores (app.js, aventuras.js, grupo-ferramentas.js) não esperam promessa.

## Checkpoint
- [x] Teste `tests/js/mapa-corrida-voltar.test.mjs` (histórico falso com `back()` assíncrono). Na main: 2 de 3 falham.
- [x] Correção em `static/mapa.js`. Teste: 3/3. JS inteiro (`node --test tests/js/*.test.mjs`): 533/533.
- [x] Prova no Chromium real (`scripts-conta2/repro-mapa/repro.mjs`, fora do repo; página mínima que carrega o
      `mapa.js` da main e o do ramo). Fechar pelo × e reabrir na mesma tarefa, em 360×640 e 1366×768:
      - main: FALHA nas duas telas. O mapa reaberto fecha, `history.state = null` e o voltar seguinte sai da página.
      - ramo: OK nas duas telas. O mapa reaberto fica, `history.state = {rpgMapa}` e o voltar o fecha sem sair da página.
- [x] Gates locais (TMPDIR fora do tmpfs): `ruff check .` ok · `python scripts/catraca.py` exit 0 ·
      pytest focado (testes que citam `mapa.js`/`rpgMapa`, `?v=` e `test_csp_estilo`): 364 + 64 passed.
- [x] Push feito. O PR não foi aberto: o conector GitHub negou permissão à Conta 2. Título e corpo estão em
      `conta2-mapa-resultado.md`, e a op `merge-mapa-corrida` está na fila (`aguardando_ci`).
- [ ] Abrir o PR em draft, esperar o CI 16/16 verde e fazer o merge (cabe à fila).

## Não feito
- O `checar-mapa.mjs` (servidor + semente) não ganhou um caso novo. A prova de navegador é o repro acima.
