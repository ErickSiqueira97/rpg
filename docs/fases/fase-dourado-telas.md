# Fase — Regra do Dourado nas telas (Sasa)

**Frente:** auditoria completa de todas as telas contra a Regra do Dourado e correção, no mesmo PR,
de toda violação que for troca direta de token ou cor. Sem redesenho, sem HTML novo, sem lógica nova.

- **Branch:** `caju/sasa-dourado-telas` · **Worktree:** `rpg-sasa-dourado-telas`
- **Base:** main `2e2c05d6` (inclui #526 e #528). O brief citava `5eeb8d16`; a main andou antes do início.
- **Regra:** `astra-regra-do-dourado-24-12.md` com D-OURO.01–04 na opção A. Ouro = conquista;
  tinta pessoal (`--carmim`, por `data-tinta`) = ação e seleção; osso/obsidiana = leitura;
  cor de Via = identidade da técnica. Rankings é a referência.
- **Relatório da frente:** `dourado-telas-resultado.md` (raiz do worktree, fora do git).

## Checkpoint (fonte da verdade)

- [x] Brief, Regra e relatório parcial lidos.
- [x] Parte A — reverificar os desvios do relatório parcial no código de hoje.
- [x] Parte A — varrer todos os CSS e JS/HTML que pintam cor; classificar cada uso.
- [x] Parte B — correções por troca direta, um commit por tela/arquivo (`git log 2e2c05d6..`): Rankings, Árvore,
  Amigos/Diamantes/Loja, gravura.css, ux.css, telas menores, Vida/XP/PE.
- [x] Prints "antes" (`2e2c05d6`): 65 estados + recaptura em 360, 412 e 1366; variantes Violeta, escuro e Clássico.
- [ ] Prints "depois" (`fa8d1c67`) e lado a lado: 360 pronto; 412, 1366 e variantes rodando.
- [x] Verificação: peso 244.448 → 244.289 B; testes focados verdes; trava do Padrão sem piora; ruff e catraca limpos.
- [ ] Relatório `dourado-telas-resultado.md` (auditoria, mantidos, Parte C e verificação escritos; falta a seção da prova visual).
