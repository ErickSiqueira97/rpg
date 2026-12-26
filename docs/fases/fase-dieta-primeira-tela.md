# Fase — Dieta geral da primeira tela (desbloqueio do teto de peso)

Branch `caju/dieta-primeira-tela` (worktree `rpg-dieta-peso`, conta 3), a partir da main `87acbda8`.

## Objetivo

A main mede **245.760 B gzip = exatamente 240,000 KB** na primeira tela (`tests/test_peso_do_front.py::_primeira_tela`):
folga zero. Achar **≥ 400 B** de gordura real (alvo: folga ≥ 250 B) sem mudar desenho, comportamento nem texto
visível. O teto (240 KB) e o helper de medida não mudam.

## Fronteiras

Não editados: `ux.css`, `mapa.css`, `recompensa.css`, `pos-partida.*`, `rankings.css`, `app.js` e `styles.css`
(o #595 segue aberto). Remoção de regra só com prova de que nada em runtime a usa.

## Checkpoint

- [x] Worktree e branch criados; base medida: 245.760 B, folga 0 B.
- [ ] gravura.css: regras mortas removidas.
- [ ] gravura.css: compactação sem mudar a cascata.
- [ ] index.html e outros arquivos da primeira tela sem dono.
- [ ] Gates: peso, JS, testes de tela, stylelint, prints antes/depois.
- [ ] Relatório e op `push+pr` na fila.
