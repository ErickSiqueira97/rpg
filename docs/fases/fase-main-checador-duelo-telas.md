# Fase: main — "testes de tela" vermelho na aba Loja/Duelos (bloqueia a Play Store)

Branch `caju/main-checador-duelo-telas`, base `ssh/main` b5d204d. Ordem do Erick (22/12 23:59): "Prioriza a Playstore".
Passo 1 do caminho crítico: sem a main verde no job "testes de tela", o #440 (privacidade/excluir conta) não fecha.

## Escopo

1. Reproduzir a falha do job na main e isolar a assertiva exata (aba Loja/Duelos do `checar-ci.mjs`).
2. Corrigir a causa (checador ou tela, pela evidência). Nenhuma asserção enfraquecida.
3. Verificação local: checador afetado + vizinhança de telas + ruff + catraca. Suíte completa só no CI.

## Checkpoint

- [x] Doc da fase.
- [x] Reproduzir: os dois defeitos, determinísticos, na main b5d204d (sonda abaixo).
- [x] Causa provada (dois defeitos de tela, não dos checadores).
- [x] Correção + verificação focada.
- [ ] Job de telas inteiro local na correção (2 rodadas).

## Causa (provada)

Fonte do diagnóstico: comentário do PR #437 (CI no head 3294c20), conferido aqui no código e com sonda.

1. **Loja (`checar-ci`, "aba Loja: abre a Loja visível, marcada…", `marcada:false`)** — `static/app.js`: o
   evento `close` do `<dialog>` é assíncrono (tarefa na fila). Fechar a Loja e tocar na aba Loja logo em seguida faz o
   clique chegar antes do `close` atrasado; o ouvinte de `close` acha `abaAntesDaLoja` já preenchido pelo clique novo,
   devolve a aba de origem com a Loja aberta e a aba Loja fica desmarcada (e a volta certa ao fechar se perde).
   Defeito real de tela, não do checador.
2. **Duelos (`checar-duelo-ao-vivo`, "B vê o botão Aceitar na tela de duelos")** — `static/duelos.js`: abrir a aba
   Duelos de novo em menos de 1 s descarta a recarga (`Date.now() - conferidoEm < 1000 → return`). O convite novo só
   aparece na volta do vigia (até 60 s); o checador (sem pausas fixas desde o #403) desiste em 45 s. Defeito real: o
   jogador que volta rápido à aba fica até 1 min sem ver o convite.

Por que não reproduzia no job inteiro local: as duas corridas dependem de microtempo (o `close` cair depois do clique;
a segunda abertura cair dentro do 1 s). 1 rodada do job, 8 `checar-ci` em paralelo e CPU estrangulada 6× e 20×: verdes.
A sonda força a ordem e reproduz sempre.

## Provas

Sonda `tmp-testes/duelo-main/sonda.mjs` (via `sonda.sh <tag> <worktree> <porta> <vezes>`):
- Loja: na mesma tarefa, `close()` + clique na aba Loja; lê a marca 500 ms depois de aberta.
- Duelos: B abre Duelos e espera a lista chegar; A convida B pela API; B vai a Heróis e volta a Duelos a 0,7 s do
  primeiro clique; espera o Aceitar por 5 s.

| base | Loja marcada | Aceitar em 5 s |
|---|---|---|
| main b5d204d | false 4/4 | false 4/4 |
| correção 1670ff0 | true 4/4 (e a volta a Duelos ao fechar, 4/4) | true 4/4 |

## Correção (commit 1670ff0)

- `static/app.js`: o ouvinte de `close` da Loja não devolve a aba de origem se a Loja já estiver aberta de novo
  (`lojaDialog.open`) ou abrindo (`lojaAbrindo`, verdadeiro do pedido de abrir até o `showModal`, pois o loja.js pode
  estar baixando). O fechamento de verdade, depois, devolve a aba como antes.
- `static/duelos.js`: continua no máximo uma conferência por segundo, mas o pedido dentro do 1 s fica adiado para o fim
  dele (um só `setTimeout`), em vez de descartado.
- Nenhum checador nem asserção mudou.

## Verificação local

- ruff `app`: ok. Catraca: rc 0 (54 acima de 12; mypy 0).
- pytest focado (todos os `tests/*.py` que citam Loja/Duelos/primeira tela + `test_csp_estilo` + `test_mesa_entrega`): 339 passaram.
- `node --test tests/js/*.test.mjs`: 320 passaram, 0 falhas.

## Divergências / avisos para a mesa

- O diagnóstico veio do comentário do #437 (o GitHub autenticado é negado daqui; o HTML público do PR foi lido). Os dois
  defeitos foram confirmados aqui com sonda antes de corrigir.
- São **dois** defeitos (o pedido falava de um "checador de duelo na aba Loja/Duelos"): Loja no `checar-ci` e o convite
  no `checar-duelo-ao-vivo`. Os dois deixam o job vermelho; o PR corrige os dois.
- **Colisão de arquivo:** a frente `caju/loja-menu-navegacao` (conta 3, worktree `rpg-loja-nav`) mexe na Loja em
  `static/app.js` e nas asserções de Loja do `checar-ci.mjs`. Este PR toca só o ouvinte de `close` e o `abrirLoja`
  (≈15 linhas) e nada do `checar-ci`. Mergear este primeiro; a conta 3 rebaseia e mantém a guarda do `close` atrasado
  se a Loja continuar sendo um `<dialog>` com `close` assíncrono.
- A sonda determinística ficou fora do repositório (`tmp-testes/duelo-main/sonda.mjs`); não entrou como checador no CI.

## Registro

- 23/12 03:10 — job inteiro local na main (banco fresco, porta 8871): `checar-ci` 0 falhas; Loja verde nas 4 combinações.
  A única falha (`checar-aventuras`) era do harness local (o node precisa do `DATABASE_PATH`), não da main.
- Ferramentas: `tmp-testes/duelo-main/rodada.sh <n> <worktree> <porta>` (job inteiro) e
  `tmp-testes/duelo-main/carga.sh <tag> <worktree> <porta> <paralelos>` (N `checar-ci` contra um servidor só).
