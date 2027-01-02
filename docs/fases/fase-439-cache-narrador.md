# Fase 439, item 1: cache de prefixo do narrador (Sasa, 02/01/2027)

Branch `caju/cartao439-cache-narrador` (worktree `wt-sasa-439`), base `c7fee610`. A mesa abre o PR.
Escopo: só o item 1 do 439 (cache). Provedores e a dieta de turnos ficam para as próximas sessões.

## Linha de base (ANTES)

- Painel de 01/01: **0 tokens de cache em 3.073 chamadas** do narrador, em todos os modelos.

## Checkpoint

- [x] 1. Checkpoint aberto (este arquivo).
- [ ] 2. Medição local do prefixo comum entre turnos (ANTES).
- [ ] 3. Medição: as chamadas em streaming passam a pedir `usage` (`stream_options.include_usage`).
- [ ] 4. Ordem do pacote: o que não muda primeiro, o estado do turno no fim (`assemble_context`).
- [ ] 5. Teste de estabilidade do prefixo entre turnos com estados diferentes.
- [ ] 6. Gates (ruff, catraca, testes focados e vizinhança) e relatório.
