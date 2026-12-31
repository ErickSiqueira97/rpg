# Cartão 382 — Auditoria 108 · F6: menu ⋯, cabeçalho e busca

Branch `caju/cartao382-menu-busca` (conta 2), base `13f73a57`. Sem PR (a mesa abre). Relatório: `conta2-382-resultado.md`.

## Resultado: nada restou para corrigir

Os três itens foram conferidos na tela, contra a main atual, em 360×640, 412×892 e 1366×768, com uma conta sem herói,
com herói, com a tela do herói aberta e dentro da missão (servidor falso, Playwright). Nenhum defeito se reproduziu,
então não há mudança de código.

| Item | Situação | Evidência |
|---|---|---|
| R13: o menu ⋯ some com herói selecionado | já estava certo | Lobby: o menu da conta (`#menu-conta`) fica visível sem herói, com herói e com a tela do herói aberta. Missão: o ⋯ do HUD (`.hud-missao-mais`, componente único para solo, mesa em jogo e Torre) fica visível e abre a folha. Nos 3 tamanhos. |
| R14: o cabeçalho some sem herói | já estava certo | Sem herói, a barra de cima mostra o avatar com a inicial da conta, Diamantes, turnos e sino (`app.js` `mostrarJogador`/`atualizarAvatarTopo`). Só o chip do herói (`#hud-heroi`) sai, porque não há herói para mostrar. |
| R15: a busca da Guilda não filtra | já estava certo | Aventuras › rank E: "zzzz" deixa 0 cartões ("Nenhuma aventura com esse nome no rank E."), "farol" deixa 1 ("O sinal do farol"). Coberto por `checar-aventuras.mjs` e `tests/test_fase41_aventuras.py`. |
| R15: a busca de Amigos não filtra | não se aplica | A tela de Amigos nunca teve busca (`git log -S` sem resultado). O único campo é "Adicionar amigo › Nome de usuário", que envia um pedido de amizade. Criar um filtro da lista é recurso novo e fica para decisão. |

## Divergência

O cartão cita "auditoria 108, frente F6". No documento da auditoria, a F6 é a **Sala de espera** (R50–R55), e R13, R14 e R15
são outros achados: a ampulheta "1/60" sem legenda, a "Recompensa de retorno" para herói recém-criado e "Convide um amigo"
dentro dessa caixa. Esses achados são da frente F11 (entrada, criação e lobby). Este cartão conferiu o texto do cartão e
não mexeu na F11.

## Passos

- [x] Conferir R13, R14 e R15 na tela, nos 3 tamanhos.
- [x] Gates: `node --test tests/js/*.test.mjs` 636/636; pytest da vizinhança (25 arquivos) 248 passed.
- [x] Push e relatório.
