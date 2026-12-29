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
- [ ] PR draft aberto
- [ ] Teste vermelho → servidor → tela
- [ ] Gates: ruff, catraca, testes focados
- [ ] Prints "depois" 360/412 + resultado em `conta3-140-resultado.md`
