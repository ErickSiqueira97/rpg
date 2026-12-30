# Fase: cartão 140, fechamento de sala/mesa (triagem A), Conta 3

Branch `conta3/140-fechamento-sala`, base main 64428f31. Sucede a `fase-bambu-fechamento-sala.md` (PR #528).

## Critérios do cartão
- (a) A anfitriã encerra a sala/mesa para todos.
- (b) Quando a anfitriã abandona a mesa e ela passa ao próximo assento, quem fica recebe um aviso visível na tela.

## Bancada (29/12, main 64428f31, servidor falso, 3 contas: Taro abre, Rin e Juno entram; prints 360x640)
- (a) **Não reproduz.** Na mesa em jogo, a anfitriã vê "Encerrar para todos" (fim da coluna; o PR #528 pôs o botão).
  Ela confirma, e a tela da convidada passa sozinha para "A missão foi encerrada." Na sala de espera, "Fechar a sala" já fecha para todos (PR #370).
- (b) **Reproduz em parte.** Quando Taro sai no meio, o servidor passa a mesa para Rin. Rin e Juno só veem duas
  linhas em itálico na crônica ("Taro deixou a mesa." / "Rin agora é o anfitrião."), e no celular a crônica rola para
  baixo do painel fixo. O selo "Agora você é o anfitrião" fica em Aventuras e serve só a quem assumiu. Quem fica não recebe nenhum aviso.

## Desenho (o menor que fecha o critério)
- Servidor: `sair()` grava `anfitriaoTroca` {de, para, rodada} no `dados_json` da mesa. `ver()` devolve `{de, para}`
  enquanto a rodada for a mesma e `para` ainda for o anfitrião. Se a mesa passar de novo de propósito, o aviso some.
- Tela: a linha de estado da mesa (`#grupo-status`, role=status, no painel fixo de baixo) começa com
  "Taro saiu da mesa. Agora Rin é o anfitrião." ou "… Agora você é o anfitrião.". Não entra elemento novo nem caixa (regra 10).

## Checkpoint
- [x] Bancada e prints "antes" (`conta3-140-tmp/bancada/antes`)
- [x] PR draft: o conector caiu em policy_denied. A op `pr-cartao140-fechamento-sala-conta3-29-12` está na fila de publicação.
- [x] Testes vermelhos (3, commit 75d52a79; `tests/test_bambu_fechamento_sala.py`) → servidor → tela (commit c3018626): 11/11 verdes.
- [x] `scripts/ux/checar-mesa-encerrar.mjs` ganhou o passo 3 (aviso à vista sem rolar, para quem assumiu e para quem ficou).
      Com o servidor antigo: 12 FALHAs, exatamente os passos novos (96 OK). Com a correção: 108/108 OK, em 3 tamanhos × claro/escuro.
- [x] Gates: ruff limpo, `scripts/catraca.py` exit 0, JS 536/536.
- [x] Vizinhança Python (arquivos que tocam `/api/grupos`/anfitrião): 753 passed, 102 skipped (PG), 7 min 40 s.

## Não feito (de propósito)
- O cartão de Aventuras de quem só ficou não ganha selo. O aviso fica dentro da mesa, durante a rodada da troca. Depois disso, a crônica basta.
- O `checar-mesa-encerrar` segue fora do CI, como já estava.
- O cartão 140 não tem item no `mapa-do-que-falta.md` (as linhas 275/277 são da sala de espera, já marcadas).

## CI do PR #710
- Head 5eda5f6c: 14 verdes. 'testes de tela (paineis)' caiu no passo 'painel Aventuras (4.1)', o mesmo flake do #706
  (o PR não toca `aventuras.js`). Local, no mesmo head, `checar-aventuras.mjs` deu 345/345 OK duas vezes. Re-disparado com este commit.
