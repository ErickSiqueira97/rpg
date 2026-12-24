# Fase F3 — tokens de CSS: `ux.css`, bloco 2 de 3

Frente F3 do plano anti-cara-de-IA (cartão 108), continuação direta do bloco 1 (`fase-f3-tokens-ux-bloco1.md`).
Branch: `caju/f3-ux-css-bloco2` (worktree `rpg-f3-conta2-ux`, conta 2), criada do head final do bloco 1 (`43fa93f1`).
Sem push e sem PR: a mesa publica e rebaseia depois do bloco 1. Provas: `~/workspace/orquestracao-claude/f3-ux-provas/bloco2/`.

## Regras

As do bloco 1 (espaço na escala de 6, fonte `--fs-*`, raio no token igual, `50%`/`999px` ficam), mais:
- Cor: os 5 valores medidos do bloco. Decisão D1–D12 não migra. `color-mix()` só de `var()`/`currentColor` fica
  (precedente da Árvore, `fase-f3-tokens-arvore.md` regra 2).
- F4e: o ponto `.ao-vivo::before` (l. 1577) não é tocado.

## Checkpoint

- [x] Passo 0 — stylelint antes (estado do head do bloco 1): global **468**; bloco 2 **210** (168 espaço, 36 raio,
  5 cor, 1 fonte) — bate com o mapa do bloco 1. `bloco2/stylelint-antes.json`.
- [x] Passo 1 — migração por seção (commits): `4b368396` UX-5 (35 decl./50 valores), `4394c001` D1 (1/2), `1fb57779` D2 (7/8),
  `97b24988` D3 (13/19), `6549620e` C1 (12/16), `305bde8f` UX5-01 (4/5), `2fb4fec1` UX5-02 (15/19), `339bdafa` UX5-03 (7/9),
  `093e2c37` UX5-04 (59/74); `1c212e4a` raio ×4 + S29; `5fe65b71` polegar do volume volta a −0,7rem (geometria).
- [x] Passo 2 — stylelint depois: global 468 → **318**; bloco 2 210 → **60**. `bloco2/stylelint-depois.json`.
- [ ] Passo 3 — prints / estilos computados A → B → A' (360×640, 412×892, 1366×768).
- [ ] Passo 4 — pytest focado + checadores ramo × base + peso.
- [ ] Passo 5 — RESUMO-BLOCO2.md final.
