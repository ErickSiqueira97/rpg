# Cor da Via Sangue: de rosa claro a rubi

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/sangue-cor-via`, base `main` `6d0bcb9`.
Frente pequena: decisão do Erick em 22/12/2026. No piloto de ícones ilustrados das Vias, o emblema da Sangue saiu em
rubi escuro e foi aprovado. A cor da Via no jogo era rosa claro (`--fixo-rosa`, `#f0a0a4`). Agora ela passa a ser
rubi, para combinar com o emblema.

## Escopo

1. `static/arvore.css`: `--via-sangue` vira rubi da família do `--fixo-carmim`, legível sobre o fundo da Árvore.
2. Usos de `--fixo-rosa` que querem dizer "Sangue" fora do token: ajustar só esses.
3. Pin `?v=` do `arvore.css` (em `arvore.js`) e do `arvore.js` (em `app.js` e `tela-jogo.js`), com teste.
4. Testes focados, ruff e `scripts/catraca.py`.

## Checkpoint

- [ ] 1. Token novo
- [ ] 2. Varredura de outros usos
- [ ] 3. Pins e teste
- [ ] 4. Verificação (testes, ruff, catraca, vistas do checador)
