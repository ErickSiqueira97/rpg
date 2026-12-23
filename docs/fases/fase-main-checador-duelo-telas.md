# Fase: main — "testes de tela" vermelho na aba Loja/Duelos (bloqueia a Play Store)

Branch `caju/main-checador-duelo-telas`, base `ssh/main` b5d204d. Ordem do Erick (22/12 23:59): "Prioriza a Playstore".
Passo 1 do caminho crítico: sem a main verde no job "testes de tela", o #440 (privacidade/excluir conta) não fecha.

## Escopo

1. Reproduzir a falha do job na main e isolar a assertiva exata (aba Loja/Duelos do `checar-ci.mjs`).
2. Corrigir a causa (checador ou tela, pela evidência). Nenhuma asserção enfraquecida.
3. Verificação local: checador afetado + vizinhança de telas + ruff + catraca. Suíte completa só no CI.

## Checkpoint

- [x] Doc da fase.
- [ ] Reproduzir (rodada única do job inteiro: Loja verde; bateria com carga em andamento).
- [ ] Causa provada.
- [ ] Correção + verificação.

## Registro

- 23/12 03:10 — job inteiro local na main (banco fresco, porta 8871): `checar-ci` 0 falhas; Loja verde nas 4 combinações.
  A única falha (`checar-aventuras`) era do harness local (o node precisa do `DATABASE_PATH`), não da main.
- Ferramentas: `tmp-testes/duelo-main/rodada.sh <n> <worktree> <porta>` (job inteiro) e
  `tmp-testes/duelo-main/carga.sh <tag> <worktree> <porta> <paralelos>` (N `checar-ci` contra um servidor só).
