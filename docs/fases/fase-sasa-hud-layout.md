# Tela da missão — novo arranjo do topo (pedido do Erick jogando, 27/12)

Frente Sasa · branch `sasa/hud-missao-layout` · worktree `hud-layout-wt` · base `origin/main` 57a8a88b.
Brief: `~/workspace/orquestracao-claude/prompt-sasa-hud-layout.md` · log: `~/workspace/orquestracao-claude/sasa-hud-layout.log`.

O Erick jogando a Prova (print de 27/12 10:04): o topo empilha PV/XP, vida do inimigo, fileira de botões, faixa
"Chamado do Poço 1/3" e uma caixa com os chips Ação/Bônus/Reação — a narração perde ~20% da tela.

## Escopo (decisão do Erick)

1. **Botões × vida do inimigo invertidos**: Missão · Mochila · Árvore · Diário sobem para logo abaixo do PV/XP; o
   bloco do alvo (nome, vida, defesa) desce para embaixo da fileira.
2. **Chamado do Poço vira botão compacto "Poço"** no lugar do antigo botão Mapa (1º da fileira), só com chamado
   ativo; tocar abre a vista do Chamado que já existe (card da aba Árvore → Seus poderes). Sai a faixa larga.
3. **Ação/Bônus/Reação saem da caixa e vão para a linha do PE**: itens compactos, sem caixa ao redor, legíveis em
   360×640.

Meta: a narração ganha o espaço; simetria; 360×640, 412×892 e 1366×768.

## Checkpoint

- [x] Branch a partir da main 57a8a88b; este documento; PR draft.
- [ ] Item 1: ordem fileira → alvo.
- [ ] Item 2: botão Poço.
- [ ] Item 3: chips na linha do PE.
- [ ] Testes/checadores do HUD atualizados; pins `?v=`.
- [ ] ruff + catraca + testes focados e vizinhança.
- [ ] Peso da 1ª tela no merge simulado com a main (teto 245.760 B).
- [ ] Prova visual nas 3 réguas.

## Divergências do plano

(nenhuma até aqui)
