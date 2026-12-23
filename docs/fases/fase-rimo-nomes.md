# Rimo-Pardo: trava de nomes do narrador (cartão 103)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/rimo-nomes`, base `main` `556ede3e`.
Itens 1, 2 e 4 do memorando do Duet (23/12). Só contexto do narrador: nada em `static/`, nada nos dados da
Longa Geada, nada em `app/desfecho.py`, `validate_narrator_patch` ou `parse_narration`.

## O caso

O narrador chamou o NPC Gerlo Cardo de "Rimo-Pardo", o nome do chefe da mesma missão. O contexto juntava roteiro,
NPCs e inimigos sem amarrar nome → papel; a trava de nomes do `SYSTEM_PROMPT` só valia para o protagonista; a linha
do chefe em `format_world()` dizia só "Rimo-Pardo: fora de combate (em outro ponto do mapa)".

## Passos

- [x] 1. `SYSTEM_PROMPT`: trava de nomes estendida a NPCs e inimigos.
- [ ] 2. `format_world()`: inimigo com espécie, papel e local canônico; NPC com o nome do ator (`nomePublico`).
- [ ] 3. Teste de regressão "Gerlo × Rimo-Pardo".
- [ ] 4. Provas (testes focados, ruff, catraca) e `RESUMO.md`.

## Fora de escopo

Item 3 do memorando (juiz do servidor na validação do patch): a mesa sequencia depois da frente da Geada.
