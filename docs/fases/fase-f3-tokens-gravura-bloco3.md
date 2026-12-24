# Fase F3 — tokens de CSS: `gravura.css`, bloco 3 (o último)

Frente F3 do plano anti-cara-de-IA (`refatoracao-sem-cara-de-ia-23-12/plano.md`, seção F3, ordem 11; cartão 108).
O plano divide o `gravura.css` em 3 PRs por seção. Este é o **bloco 3**, o último do arquivo.

Branch: `caju/f3-gravura-css-bloco3` (base `main` e6eb36cc, pós-#504). Sem push e sem PR: a mesa publica
(blocos em sequência 1 → 2 → 3, rebase entre eles; esta branch NÃO está empilhada sobre as dos blocos 1/2).

## Mapa de blocos (pelas seções, na base)

| Bloco | Seções | Linhas na base | Dono |
|---|---|---|---|
| 1 | início → CRIAÇÃO EM ETAPAS | 1–1337 | Sasa (`caju/f3-gravura-css`) |
| 2 | AVENTURA (Missão 2) → Auditoria de UX, lote do HUD | 1338–2530 | conta 3 (`caju/f3-gravura-css-bloco2`) |
| **3** | Auditoria de UX, lote de arte → UX5-03 (fim) | 2531–3864 | conta 3 (esta frente) |

## Regras (as das frentes F3 aprovadas, #477 … #504, e dos blocos 1/2)

1. Espaço → passo mais perto da escala de 6 (0,25/0,375/0,5/0,75/1/1,5rem); negativo = `calc(-1 * var(--t))`;
   abaixo de 0,15rem, acima de 1,5rem, equidistantes, `em`, px ≠ 16 e `var()` em `calc()` ficam e são listados.
2. Fonte → `--fs-*`; família literal → `--titulo`/`--titulo-italico`/`--texto`.
3. Raio → token só quando o valor é igual (`--botao-raio` 0,5rem, `--cartao-raio` 0,6rem); `50%` e `999px` ficam.
4. Cor → só S6 (`.troca-marca`) migra, com ΔE00 ≤ 3; o resto fica e é listado. D1–D12 não migram.
5. Papel pautado (F4f) fica: `repeating-linear-gradient` intocado.
6. Só valores; seletores intocados. Só `static/gravura.css` (bloco 3) + este doc + `RESUMO.md`.

## Checkpoint

- [x] Passo 1 — stylelint antes (config da casa): arquivo **1.011** (896 espaço, 42 raio, 58 cor, 15 fonte);
      bloco 3 **330** (286 espaço, 28 raio, 16 cor, 0 fonte), igual ao mapa do bloco 2.
      `f3-gravura-provas/bloco3/stylelint-antes.json`.
- [x] Passo 2 — espaço, um commit por seção: 15 commits (`557a6bf2` … `48981611`; Regressão no celular não tem valor
      na escala), 271 declarações, 365 valores. Logs em `f3-gravura-provas/bloco3/logs/sec01…16.txt`.
- [x] Passo 3 — raio: `e1dd335a` (`.inv-novo` 0,6rem → `--cartao-raio`). Cor S6: nada migra (ΔE00 5,2 e 4,0 > 3;
      `de00.txt`). Fonte: o bloco já não tinha aviso.
- [x] Passo 4 — stylelint depois: arquivo **758**, bloco 3 **77** (espaço 34, raio 27, cor 16).
- [x] Passo 5 — A/B 51 vistas (48 estáveis; as 3 do saguão variam só o id do gradiente SVG), só espaço muda, ≤ 1,6 px;
      pytest 1.314 passed / 19 skipped; peso +152 B gzip (divergência 2 do RESUMO); checadores 12/12 rodados ramo × base:
      8 iguais e verdes; `celular`, `saguao`, `ux5-icones` e `jogo` falham igual na base `e6eb36cc` (já existia; a base
      ainda oscila no `412x892 jogo-dados`, que passa no ramo). Os 7 do fecho com `ferramentas/fechar-checadores.sh`.
- [x] Passo 6 — `RESUMO.md` final (tabela dos checadores no lugar do marcador).
