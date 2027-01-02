# Fase 439, item 1: cache de prefixo do narrador (Sasa, 02/01/2027)

Branch `caju/cartao439-cache-narrador` (worktree `wt-sasa-439`), base `c7fee610`. A mesa abre o PR.
Escopo: só o item 1 do 439 (cache). Provedores e a dieta de turnos ficam para as próximas sessões.

## Linha de base (ANTES)

- Painel de 01/01: **0 tokens de cache em 3.073 chamadas** do narrador, em todos os modelos.

## Checkpoint

- [x] 1. Checkpoint aberto (este arquivo).
- [x] 2. Medição local do prefixo comum entre turnos (ANTES): cenário de 2 turnos seguidos (resumo +1 linha,
  vida/local/pista mudam, memória +1 evento, histórico desliza). Prefixo comum: 2.857 de 4.188 tokens (68%) no
  caminho de 2 chamadas; 3.332 de 4.662 (71%) na chamada única. Corta no resumo, e o MUNDO inteiro (~1.000
  tokens) vinha depois dele.
- [x] 3. Medição (`_pedir_usage` em `LiteLLMGateway._call`): toda chamada em streaming pede
  `stream_options.include_usage`. Provado com o LiteLLM real contra um servidor falso no formato OpenAI:
  sem a opção, 0 pedaços com `cached_tokens`; com ela, 3.063. **Este é o motivo do "0 em 3.073"**: o painel
  não via o usage de nenhuma chamada em streaming. O reenvio sem streaming também passa a guardar o usage.
- [x] 4. Ordem do pacote (`assemble_context` + `partes_do_mundo`): ROTEIRO → FICHA → MUNDO (fixo: época, saga,
  lugar, fim do roteiro, NPCs, missões) → MEMÓRIA DA SAGA → MEMÓRIA ESTRUTURADA → CENA (local, vida, itens,
  pistas, inimigos, presentes, segredos) → histórico → ação. `format_world` continua com o texto idêntico.
  DEPOIS: 3.063 de 4.188 (73%) e 3.537 de 4.662 (76%), +206 tokens de prefixo por chamada, pacote do mesmo tamanho.
- [x] 5. `tests/test_cartao439_cache_prefixo.py`: prefixo estável entre turnos com estados diferentes.
- [ ] 6. Gates (ruff, catraca, testes focados e vizinhança) e relatório.
