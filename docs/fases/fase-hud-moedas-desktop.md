# HUD: pílulas de moeda em todas as telas e um pouco maiores

Origem: relato do Erick (dono), 21/12 16:56, desktop em produção: os botões das moedas da barra superior (Diamantes e
Runas, `#abrir-loja.hud-moedas`) só aparecem no celular; no desktop não saem. E pede aumentar um pouco (estão pequenos).

Branch: `caju/hud-moedas-desktop`, a partir da main `77b593c1`. Frente separada da `caju/previa-mapa-nevoa` (prévia do mapa):
só `static/ux.css`, `static/app.js`, `scripts/ux/checar-hud.mjs` e `tests/test_hud_chips.py`.

## Passos (checkpoint vivo)

- [x] 0. Documento da fase (este arquivo)
- [ ] 1. Reproduzir no desktop (1366×768) e nos celulares (360×640, 412×892)
- [ ] 2. Corrigir o que deixa as moedas escondidas
- [ ] 3. Chips maiores, com a barra simétrica (min-height 3.5rem, toque 44 px, nada sobreposto)
- [ ] 4. `checar-hud.mjs` de volta a funcionar (semente desatualizada) e com 1366
- [ ] 5. Verificação: pytest focado, node --test, ruff, catraca, telas
- [ ] 6. Corpo do PR e fila de publicação

## Achados

(preenchido a cada passo)
