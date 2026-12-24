# RESUMO — F3 (tokens): convite-mesa.css na escala de espaço (frente-teste do dsh)

Branch `caju/f3-dsh-convite-mesa`, commit do dsh `5c747892` (rebasado pela mesa sobre a main
pós-#491). Executada pela cadeira leve dsh (DeepSeek Harness, modelo
`nvidia/nemotron-3.5-super-vl:free` via OpenRouter) e APROVADA de primeira pela mesa, sem
correção: 13/13 mapeamentos certos, stylelint de espaço 9→1 (o resíduo é a dívida conhecida do
`calc(-1 * var())` da F3.1), testes 9/9 e 4/4, prints equivalentes. Resumo da execução:
`~/workspace/orquestracao-claude/resumo-frente-teste-dsh.md`.

## Dependência (resolvida)

A migração usa `--espaco-minimo` e `--espaco-compacto`, que não existiam: as definições da
escala entraram ANTES, no PR #491 (regra de sequência da F3: definições primeiro). Com elas na
main, os tokens resolvem e o visual confere com os prints aprovados.
