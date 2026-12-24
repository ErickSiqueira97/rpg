# Fase — custo em dinheiro por chamada do narrador (frente de turnos, cartão 72)

Fonte: `proactivity/repos-turnos-jogador-24-12/fase0-medicao.md`, seções A.1/A.6/A.7.1 e D (PR-1).
Branch: `caju/turnos-custo-instrumentacao` (worktree `rpg-turnos-custo`, conta 3), base `main` f13ace88.
Sem push e sem PR: a mesa publica.

## Objetivo

Ler o custo que o LiteLLM já sabe calcular (`_hidden_params["response_cost"]`, `completion_cost`,
`cost_per_token`, com o mapa local de preços) em cada chamada do narrador e guardá-lo:

- por tentativa no `USO_DO_TURNO` (campos `custoUsd` e `custoFonte`), para o PR-1 persistir a linha por turno;
- no contador do dia (`narrador_uso`, dia × slot), em colunas novas `custo_micro_usd` e `sem_custo`.

Medição observadora: qualquer erro nela é engolido; o narrador segue idêntico (mesmo pedido, mesma ordem,
mesmos limites, mesmo fallback).

## Fora de escopo

Compressão, saída estruturada, cache explícito, roteamento, Router do LiteLLM, CSS, prompt.

## Checkpoint

- [ ] Passo 1: este documento.
- [ ] Passo 2: `app/llm_custo.py` (cálculo do custo, nunca levanta) + testes.
- [ ] Passo 3: gateway grava `custoUsd`/`custoFonte` nas tentativas e conta o custo no dia.
- [ ] Passo 4: `narrador_uso` com `custo_micro_usd` e `sem_custo` (migração aditiva) + testes do contador.
- [ ] Passo 5: testes focados + ruff + catraca; `RESUMO.md`.
