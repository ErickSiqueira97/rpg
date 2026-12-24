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
- [x] Passo 3 — 47 vistas (16 telas × 3 tamanhos; folha só no celular), A (head do bloco 1) → B (ramo) → A': 47/47
  estáveis, 20.370 nós, 3.415 propriedades diferentes, todas de padding/margin/gap; 0 em cor, fonte, família e raio;
  nada vaza. Maior desvio de valor declarado 1,6 px; uma margem `auto` (`.carta-acoes`, Aventuras 1366) muda 24 px
  por absorver o resto do cartão. `bloco2/comparacao.txt`, `antes/`, `depois/`, `lado-a-lado/`.
- [x] Passo 4 — pytest focado **344 passed** (42 arquivos) e **1.247 passed, 3 skipped** (115 arquivos que leem
  `static/`); peso da primeira tela 243.611 → **243.576 B (−35 B)**. Checadores ramo × base (16): duelos 114/0 = 114/0,
  duelo-ao-vivo verde nos dois, celular as mesmas 4 falhas; os demais falham ou param igual na base (sala-espera e
  bestiário-aviso oscilam nos dois lados). Nada que o ramo faz falhar e a base não. Tabela no RESUMO.
- [x] Passo 5 — `RESUMO-BLOCO2.md` final (mapa por seção, trocas, literais, provas, divergências). Bloco 2 encerrado.

## Mapa atualizado

| Bloco | Linhas | Antes | Depois | Estado |
|---|---|--:|--:|---|
| 1 (topo, UX-1…UX-4) | 1–901 | 233 | 45 | feito (`caju/f3-ux-css`) |
| 2 (UX-5, D1, D2, D3, C1, UX5-01…04) | 902–1936 | 210 | 60 | feito (esta branch) |
| 3 (UX5-05 em diante) | 1937–fim | 213 | — | **a fazer**: próxima fatia, mesma ferramenta (`f3-ux-provas/ferramentas/migrar.py <ux.css> 1937 <fim>`) |

Global 656 (base do bloco 1) → 468 (bloco 1) → **318** (bloco 2).
