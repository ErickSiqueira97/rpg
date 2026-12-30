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
- [ ] Causa raiz provada.
- [ ] Correção.
- [ ] Testes.
- [ ] Réguas.
- [ ] Resultado em `conta3-325-resultado.md`.
