# Fase F3 — tokens de CSS: `ux.css`, bloco 1 de 3

Frente F3 do plano anti-cara-de-IA (`refatoracao-sem-cara-de-ia-23-12/plano.md`, seção F3; cartão 108).
O `ux.css` é o maior arquivo da varredura e o plano manda 2 ou 3 PRs por bloco de tela. Este é o **bloco 1**.

Branch: `caju/f3-ux-css` (worktree `rpg-f3-conta2-ux`, conta 2), base `main` a6a274d6 (pós-#501).
Sem push e sem PR: a mesa publica. Provas: `~/workspace/orquestracao-claude/f3-ux-provas/`.

## Mapa de blocos (por seção do arquivo, medição de hoje: 656 avisos = 569 espaço, 73 raio, 10 cor, 4 fonte)

| Bloco | Seções | Linhas (base) | Avisos |
|---|---|---|--:|
| **1 (este)** | topo (mesa espelho, menu ⋯, diálogos), UX-1 missão, UX-2 criação, UX-3 saguão/hub, UX-4 secundárias | 1–901 | 233 (210 espaço, 21 raio, 2 fonte) |
| 2 | UX-5 celular, D1, D2, D3, C1 Bestiário, UX5-01…UX5-04 | 902–1936 | 210 (168 espaço, 36 raio, 5 cor, 1 fonte) |
| 3 | UX5-05 em diante (UX5-06, retestes, Aparência em abas, Fase 4.1, Heróis e Técnicas, F4g) | 1937–fim | 213 (191 espaço, 16 raio, 5 cor, 1 fonte) |

## Regras (as das frentes F3 aprovadas: #477, #479, #485, #489, #492, #493, #499, #500)

1. Espaço → passo mais próximo da escala de 6: 0,25 `--espaco-minimo`, 0,375 `--espaco-compacto`, 0,5 `--espaco-grupo`,
   0,75 `--espaco`, 1 `--espaco-amplo`, 1,5rem `--espaco-largo`. Negativo = `calc(-1 * var(--token))`. 16px = amplo.
   Ficam literais e listados: abaixo de 0,15rem, acima de 1,5rem, equidistantes (1,25 / 0,625 / 0,875), `em`, px ≠ 16,
   e `var()` dentro de `calc()`.
2. Fonte → `--fs-*` (passo mais perto); `font-family` literal → `--titulo`/`--texto`. `clamp()` e `em` ficam.
3. Raio → token equivalente existente (`--botao-raio` 0,5rem, `--cartao-raio` 0,6rem). `50%` e `999px` ficam.
4. Cor: só os 10 medidos; nenhuma decisão D1–D12. (Nenhum dos 10 está no bloco 1.)
5. Não refazer F4b/F4c/F4d/F4e/F4f/F4g. Só `static/ux.css`.

## Checkpoint

- [x] Passo 0 — stylelint antes: 656 (`f3-ux-provas/stylelint-antes.json`); bloco 1 = 233.
- [x] Passo 1 — migração por seção: `1479435e` topo+UX-1 (53 decl. + 2 raios), `43dbc40d` UX-2 (68), `7588e053` UX-3 (25), `ce18099c` UX-4 (50). Ferramenta: `f3-ux-provas/ferramentas/migrar.py` (protege literal citado por teste).
- [x] Passo 2 — stylelint 656 → 468; bloco 1: 233 → 45 (`stylelint-depois.json`, `ferramentas/contar.py`).
- [x] Passo 3 — 50 vistas (17 telas × 3 tamanhos; folha só no celular), A → B → A' no mesmo estado (troca só o
  `<link>` do ux.css): todas estáveis, 17.699 nós, 1.868 propriedades diferentes, todas de espaço e todas do
  arredondamento previsto (≤ 3,2 px); 0 em cor, fonte e raio; nada vaza. `f3-ux-provas/comparacao.txt`, `antes/`,
  `depois/`, `lado-a-lado/`.
- [x] Passo 4 — pytest focado 342 passed (42 arquivos, `pytest-p4.log`). Checadores ramo × base: criação 104/0 = 104/0,
  heróis-técnicas 108/0 = 108/0, ci 199/0, aventuras 286/0; secundárias (1 falha 768 aparência), jogo (termo cobre o mapa)
  e saguão (`null.click`) falham **igual na base** → já existiam. Peso da primeira tela 243.549 → 243.611 B (+62 B, teto
  245.760): divergência nomeada no RESUMO.
- [x] Passo 5 — `RESUMO.md` final (mapa de blocos, trocas, literais, provas, divergências). Bloco 1 encerrado; blocos 2 e 3
  ficam para os próximos PRs.
