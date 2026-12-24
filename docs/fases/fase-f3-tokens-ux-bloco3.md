# Fase F3 — tokens de CSS: `ux.css`, bloco 3 de 3

Frente F3 do plano anti-cara-de-IA (cartão 108), último bloco de codificação da varredura do `ux.css`.
Branch: `caju/f3-ux-css-bloco3` (worktree `rpg-f3-conta2-ux`, conta 2), criada do head final do bloco 2 (`4d880842`).
Sem push, sem PR, sem pin: a mesa publica e rebaseia depois dos blocos 1–2. Provas: `~/workspace/orquestracao-claude/f3-ux-provas/bloco3/`.

## Regras

As dos blocos 1–2 (espaço na escala de 6, negativo = `calc(-1 * var(--token))`, fonte `--fs-*` de mesmo valor, raio só com
token de mesmo valor, `50%`/`999px` ficam, literal fixado por teste fica), mais:
- Cor: literal S* migra só com ΔE00 ≤ 3 para token da paleta; `color-mix()` só de `var()` fica; D1–D12 nunca.
- F4g (fim do arquivo, l. 2951–2965): medidas de leitura congeladas. F4f (faixa de 4 px da cor do rank, l. ~2179 e ~2737):
  a borda e a cor ficam; o espaço nas mesmas regras segue a régua (precedente F4e do bloco 2).

## Mapa do bloco 3 (stylelint no head `4d880842`)

Global **318** (238 espaço, 67 raio, 9 cor, 4 fonte). Bloco 3 (l. 1937–2965) **213** (191 espaço, 16 raio, 5 cor, 1 fonte):
bate com o mapa dos blocos 1–2.

| # | Seção | Linhas |
|---|---|---|
| 1 | UX5-05 — layout do desktop e espaços | 1937–2099 |
| 2 | UX5-06 — botões e visual de jogo | 2100–2297 |
| 3 | Retestes de 10/12 e do staging (HUD, campo de ação, Missão, Técnicas, Prova, Duelos, "Seus heróis", polimentos) | 2298–2666 |
| 4 | Aparência em abas | 2667–2721 |
| 5 | Fase 4.1 — Aventuras, o painel único (F4f na l. 2737) | 2722–2753 |
| 6 | Redesenho de Heróis e Técnicas | 2754–2950 |
| 7 | F4g — régua de leitura (congelada; nenhum aviso) | 2951–2965 |

Plano a seco (`bloco3/plano-dry.txt`, `ferramentas/migrar.py`): 169 declarações / 200 valores de espaço; 23 literais ficam.
Raio 0 (nenhum dos 16 tem token de mesmo valor), cor 0 (2 `#fff` dão ΔE00 6,58 contra `--fixo-neve`; 3 `color-mix()` de
tokens), fonte 0 (`0.6875rem` = 11 px não tem `--fs-*` igual).

## Checkpoint

- [x] Passo 0 — stylelint antes: global 318, bloco 3 213. `bloco3/stylelint-antes.json`. Mapa acima.
- [x] Passo 1 — migração de espaço por seção, 6 commits (`53e327c2` UX5-05 28 decl., `227c94e7` UX5-06 25, `b012795e`
  retestes 75, `993d0f9f` Aparência 13, `05f8feb1` Fase 4.1 8, `d3b1a985` Heróis/Técnicas 20 = 169 decl./200 valores).
  Passes de raio, cor e fonte conferidos com o stylelint no head `d3b1a985`: **nada migra** (raio: 999px/50% ficam, 2px,
  0.55rem, 0.75rem, 1rem, 0.25rem sem token igual; cor: 2× `#fff` ΔE00 6,58 vs `--fixo-neve`, 3× `color-mix()` de `var()`;
  fonte: `0.6875rem` sem `--fs-*` igual). Sem commit de categoria vazia.
- [x] Passo 2 — stylelint depois: global 318 → **153**; bloco 3 213 → **48** (26 espaço, 16 raio, 5 cor, 1 fonte).
  `bloco3/stylelint-depois.json`.
- [x] Passo 3 — prints e estilos computados A/B/A' (`ferramentas/capturar-b3.mjs`, `comparacao.txt`): 13 telas × 3 tamanhos
  = **38 vistas, 38/38 estáveis**, 21.845 nós, 1.037 propriedades diferentes, todas padding/margin/gap; **0 em cor, fonte,
  família e raio**; nada rola de lado. Maior desvio declarado 1,6 px; única maior: margem `auto` de `#abrir-loja` (−4,06 px,
  absorve a folga do HUD). Lacuna: a aba Técnicas abre a Árvore em tela cheia, a lista `.tecnicas-hub` fica para o checador.
- [x] Passo 4 — peso 243.576 → 243.666 B (+90 B, teto 245.760); pytest focado 344 passed, amplo 1.247 passed/3 skipped;
  checadores ramo × base (16, 3 rodadas): com a máquina leve, nada que o ramo falhe e a base não. Tabela no RESUMO-BLOCO3.
- [x] Passo 5 — `RESUMO-BLOCO3.md` final (mapa, trocas, literais, provas, 4 divergências). Bloco 3 fechado.
