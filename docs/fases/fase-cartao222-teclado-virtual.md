# Cartão 222 — Teclado virtual: escrever a ação sem esconder o essencial (Sasa)

Branch `caju/cartao222-teclado-virtual`. PR: a mesa abre. Estado: **pronto para PR** (31/12, 18:35).

## Causa raiz
1. **Android** (Chrome 108+, padrão `resizes-visual`): o teclado encolhe só a *visual viewport*. `100dvh` e
   `innerHeight` não mudam, então a Cena (e o diálogo da criação de herói, `height: 100dvh`) continuavam do tamanho
   da tela inteira e o navegador deslizava a página para mostrar o campo: o alto (HUD com PV, Objetivo·Falta) saía de vista.
2. O mecanismo compartilhado (`acompanharTeclado`, app.js + `body[data-teclado]`, ux.css) **escondia de propósito**
   a `.cena` inteira com o teclado aberto, levando junto a linha Objetivo·Falta.

## O que mudou
- `static/index.html`: `interactive-widget=resizes-content` no viewport — o Android encolhe a página com o teclado;
  a Cena (solo e mesa) e a criação de herói cabem acima dele sem código por tela.
- `static/ux.css`: com o teclado, some da `.cena` tudo menos `.cena-objetivo`; a `.cena` fica presa no alto da coluna
  (sticky, fundo de papel, sem borda — regra 10). PV segue no HUD e PE junto da ação (já estavam).
- `static/app.js`: no iOS (ignora `interactive-widget`), se a página deslizou (`visualViewport.offsetTop > 0`, sem zoom),
  volta ao topo; escuta também o `scroll` da visualViewport.
- `scripts/ux/checar-teclado.mjs`: checador novo (solo, mesa, chat da sala de espera; 360×640, 412×892, 1366×768;
  teclado aberto e fechado).
- `tests/test_combate_celular_campo.py`: pino da regra do teclado atualizado (a regra mudou por pedido do cartão) + teste do 222.

## Passos
- [x] Diagnóstico no app real (base: 8 falhas no checador novo)
- [x] Correção (3 arquivos do front)
- [x] Checador: 90 OK, 0 falha
- [x] Gates (JS 627/627; pytest vizinhança 29 + 1413 passed/3 skipped; ruff/catraca ok)
- [x] Relatório e comentário
