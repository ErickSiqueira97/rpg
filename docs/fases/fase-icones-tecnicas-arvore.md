# Ícones das técnicas na Árvore de Habilidades

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/icones-tecnicas-arvore`, base `main` `b5d204d`.
Conta 2. Aprovação do Erick em 23/12: plugar agora os 83 ícones já gerados (família FLUX.2) na Árvore; os ajustes de arte
vêm depois, trocando só os arquivos (mesmos nomes). Sem push nem PR nesta conta: a mesa publica.

## Plano

1. [x] Doc da fase (este arquivo) — `9614c60`.
2. [x] Assets (`1d274e6`): 83 arquivos em `static/img/tecnicas/<id>.webp`, 256×256, ids conferidos contra `app/arvore_nos.json`.
3. [x] Ligação (`2c1ae00`): o nó da teia e a carta (painel de detalhe) mostram o ícone quando há arquivo; sem arquivo, o visual de hoje.
4. [x] Cache-bust (`2c1ae00`) do `arvore.js`/`arvore.css`.
5. [ ] Checadores de tela (`checar-arvore.mjs`, `checar-arvore-responsiva.mjs`) + capturas 360×640, 412×892, 1366×768.
6. [ ] Testes focados + `ruff check` + `scripts/catraca.py`.
7. [ ] Checkpoint final.
