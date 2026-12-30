# Fase: estado da aventura limpo ao abandonar (cartão 325, D9)

Conta 3 · branch `caju/cartao325-estado-abandono` · base main `52c2222a`.

## O cartão

Playtest do Quati (29/12), D9: depois de abandonar a mesa ("As Provas dos Novatos", pausada) e voltar ao lobby sem
recarregar, a tela segue com estado velho: banner da mesa e botão Voltar, "Em andamento" com Etapas 0/2 e marco 1
marcado, e o contador de avisos divergente. Só o reload limpa.

Esperado: abandonar limpa o estado da aventura na hora e a tela volta à de quem não está em missão. Entrar numa missão
nova depois mostra só o estado novo. O servidor segue o juiz das regras de abandono (combate, grupo).

## Plano

1. Reproduzir no navegador e provar a causa (servidor devolve velho × cliente não limpa × cache não invalidado).
2. Corrigir na fonte do caminho de abandono.
3. Teste automatizado do caso do cartão + entrar em missão nova sem resíduo.
4. Conferir as 3 réguas (360×640, 412×892, 1366×768), prints fora do tmpfs.
5. Gates: ruff, catraca, `node --test tests/js/*.test.mjs`, vizinhança.

## Checkpoint

- [x] Doc da fase e PR em draft.
- [x] Causa raiz provada (navegador, main 52c2222a, 412×892, mesa pausada das Provas dos Novatos e do Farol):
  - o servidor está certo: `sair` grava `saiu`, e `/api/grupos`, `em_andamento` e `ver` deixam a mesa de fora (404 "Você
    não está nesta mesa");
  - o banner "Sua mesa em grupo está rolando · Voltar para a mesa" e o contador de convites vêm de `/api/amigos/avisos`
    (`static/amigos.js`), que só era pedido ao abrir o lobby, a cada 45 s e na volta de dentro da mesa;
  - "Abandonar/Sair da mesa" pelo cartão ou pelo detalhe de Aventuras (`rpgGrupo.abandonar`) e "Recusar" na linha só
    pediam `/api/grupos`: a lista se acertava, o banner e o contador não. O "Voltar para a mesa" velho dava no 404;
  - sair de dentro da mesa (`#grupo-sair` → `#grupo-voltar`) já pedia os avisos: esse caminho estava limpo.
- [x] Correção: `amigos.js` reconfere os avisos a cada `rpg:mesas` (toda carga nova da lista de mesas), e só a resposta
  do pedido mais novo pinta (a volta de 45 s que saiu antes do Sair não reacende o banner).
- [x] Testes JS: 3 novos em `tests/js/amigos.test.mjs` (verdes no branch, vermelhos com o `amigos.js` da main).
- [x] Réguas (360×640, 412×892, 1366×768), servidor local, Provas dos Novatos pausada: cartão, detalhe, de dentro da
  mesa e solo (abandonar e entrar em outra missão) com 138 OK e 0 FALHA no branch. No A/B com o `amigos.js` da main, 6 FALHAs
  (banner velho e mesa nova com o título da antiga, nas 3 réguas). Prints em `~/workspace/orquestracao-claude/tmp-325/provas/`.
- [x] Gates: JS 555/555, vizinhança Python 301 verdes (28 arquivos), ruff limpo, catraca 0.
- [x] Resultado em `conta3-325-resultado.md`. O PR draft está na fila de publicação (`pr-cartao325-estado-abandono-conta3`)
  porque o conector não respondeu.

## Divergência

"Etapas 0/2" e "marco 1 marcado" do relato não se reproduziram. Em andamento, o ponto da aba, o sino e o detalhe batem
com o reload já na main. O que se reproduziu e foi corrigido é o banner, o "Voltar para a mesa" e o contador.
