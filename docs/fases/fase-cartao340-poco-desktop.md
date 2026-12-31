# Fase — Cartão 340 · Desktop: Poço solto no topo da Cena + caixa vazia

Brief: `~/workspace/orquestracao-claude/brief-340-poco-desktop.md` (diagnóstico do Codex, leva 11).
Branch `caju/cartao340-poco-desktop` (Sasa, worktree `wt-sasa-340`).

## Escopo

1. Desktop (≥ 60rem): o botão Poço sai da fileira `.jogo-folhas` (coluna da narração) e mora na navegação
   lateral (`#coluna-painel`, ao lado das abas Missão · Mochila · Árvore · Diário).
2. Fim da exceção `:has(.jogo-folha-poco)` que mantinha a fileira viva no desktop só com o Poço.
3. Fim da navegação sobreposta que deixava a caixa vazia ao lado do Diário.
4. Mobile (360×640, 412×892) não muda: Poço no começo da fileira.

Fora do escopo: cartão 350 (dois "Copiar link").

## Checkpoint

- [ ] Reproduzir no desktop (prints antes, 1366 e 1920)
- [ ] Correção CSS/JS
- [ ] Testes de tela (pytest estático + checar-hud-missao) e suíte JS
- [ ] Prints depois: 1366, 1920, 360×640, 412×892
- [ ] Push + relatório
