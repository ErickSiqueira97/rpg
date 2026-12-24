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
- [ ] Passo 1 — migração por seção (commits).
- [ ] Passo 2 — stylelint depois.
- [ ] Passo 3 — prints e estilos computados A/B/A'.
- [ ] Passo 4 — pytest, peso, checadores ramo × base.
- [ ] Passo 5 — `RESUMO-BLOCO3.md`.
