# Fase — corrida de janelas em Aventuras (caminho do jogador)

Frente da conta 2, aberta a partir do achado da retomada do #655 (o checador tinha a corrida; o jogador também).

## Defeito
Num celular lento, fechar a janela de detalhes e tocar outro cartão logo em seguida fechava a janela nova sozinha.
Duas corridas em `static/aventuras.js`, as duas do fechamento anterior desfazendo a abertura nova:

1. **`close` do `<dialog>`**: `dialog.close()` dispara o evento `close` numa tarefa seguinte. Se outra janela abriu nesse
   meio-tempo, o ouvinte via `aberto` preenchido e chamava `fecharDetalhe()` de novo, fechando a nova.
2. **`popstate` do `history.back()`**: o fechamento volta um passo no histórico (assíncrono). Se a nova janela abria antes,
   ela empilhava o passo dela e registrava o ouvinte; o `popstate` atrasado do fechamento anterior chegava com
   `history.state = null` e fechava a nova (a mesma assinatura vista no #655).

## Correção
- O ouvinte do `close` só age se o diálogo estiver de fato fechado (`!dialogo.open`).
- `fecharDetalhe` guarda a promessa do voltar pendente (resolve no `popstate`, teto de 1 s); `abrirDetalhe` espera por ela
  antes de abrir e de empilhar o passo novo. O `abrindo` continua decidindo que o último toque vence.

## Prova
- Reprodução: fechar pelo × e tocar o cartão na mesma tarefa (caso-limite do celular lento), 360×640 e 1366×768.
  - main: 2/2 FALHA (janela nova fechou; `history.state` = `rpgAventura`, culpa do `close`).
  - só com a correção do `close`: 2/2 FALHA com `history.state = null` (culpa do `popstate`).
  - com as duas: 2/2 OK, e o voltar do celular ainda fecha a janela nova e fica em Aventuras.
- O caso entrou no `scripts/ux/checar-aventuras.mjs` (bloco "Celular lento (28/12)").

## Checkpoint
- [x] worktree de origin/main (`22e270df`), mapa do padrão, reprodução, correção
- [x] JS da casa: 529/529
- [x] checador do painel Aventuras inteiro com a correção: 348 OK, 0 FALHA (o caso novo verde em 360, 412 e 1366)
- [x] 28/12 tarde: reaplicado limpo sobre a main `28b26a43` (branch `conta2/aventuras-janelas`, worktree `conta2-aventuras-wt`;
  a `conta2/aventuras-corrida` antiga fica parada). Refeito na base nova: ruff + catraca limpos, JS 529/529, pytest focado
  424 passaram, checador do painel Aventuras 348 OK / 0 FALHA
- [x] PR #668 em draft pelo conector; op de merge na fila (`merge-aventuras-janelas`, aguardando CI)
- [x] 28/12 noite: CI do head `4a339f88` voltou vermelho em `python 3.12 · grupo 1` (o `portão do CI` só agrega).
  Diagnóstico: flake, não o diff. O diff não toca Python; a `python 3.13` roda a suíte INTEIRA no mesmo head e passou;
  a main `90da68c8` (#656) caiu no mesmo job sem relação com Aventuras. Local, grupo 1 igual ao CI (`--splits 2 --group 1`):
  3355 passaram, 1 falha = `test_carga::test_cem_jogadores_simultaneos` (p95 < 30 s), que falha também na main `3db30f12`
  nesta máquina (p95 60 s, carga 6,7 em 4 núcleos). Log do job não legível daqui (API pede admin, conector negado).
  Sem correção de código; este commit de checkpoint dispara um CI novo.
- [x] CI 16/16 verde no head `ca3a84ea` (15 success + `balanceamento` skipped, só roda na main), mesmo código do head vermelho
- [ ] sair do draft e merge pelo vigia

## Fora do escopo (nomeado)
- `static/mapa.js` tem o mesmo desenho (passo `rpgMapa` + `history.back()` ao fechar) para o mapa em tela cheia. Não tocado
  aqui: frente própria se aparecer no playtest.
