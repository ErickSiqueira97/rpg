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
- [ ] Correção + verificação.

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

## Registro

- 23/12 03:10 — job inteiro local na main (banco fresco, porta 8871): `checar-ci` 0 falhas; Loja verde nas 4 combinações.
  A única falha (`checar-aventuras`) era do harness local (o node precisa do `DATABASE_PATH`), não da main.
- Ferramentas: `tmp-testes/duelo-main/rodada.sh <n> <worktree> <porta>` (job inteiro) e
  `tmp-testes/duelo-main/carga.sh <tag> <worktree> <porta> <paralelos>` (N `checar-ci` contra um servidor só).
