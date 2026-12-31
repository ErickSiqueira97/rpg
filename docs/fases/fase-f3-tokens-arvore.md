# Fase F3 — tokens de CSS: `arvore.css`

Frente F3 do plano anti-cara-de-IA (`refatoracao-sem-cara-de-ia-23-12/plano.md`, seção F3, ordem 6; cartão 108).
Dependências do plano (#433 e #464) já mergeadas.

Branch: `caju/f3-arvore-css` (base `main` 018e4621, pós-#495). Sem push e sem PR: a mesa publica.

## Regras da migração (as mesmas das frentes F3 aprovadas, #492 e #493)

1. Espaço (padding/margin/gap) vai para o passo mais próximo da escala F3.0: 0,25 `--espaco-minimo`, 0,375
   `--espaco-compacto`, 0,5 `--espaco-grupo`, 0,75 `--espaco`, 1 `--espaco-amplo`, 1,5rem `--espaco-largo`.
   Negativo = `calc(-1 * var(--token))`. Abaixo de 0,15rem e `em` ficam literais e listados.
2. **Cores das Vias (D4) ficam fora**: nenhuma cor de Via troca. As `color-mix()` só de `var()` ficam.
3. Falso positivo da F3.1 não muda: `border-radius: 50%`, `var()` em `calc()`, `em`/`clamp()`/>2rem.
4. `font-size` em px dos `<text>` SVG é unidade do mundo da teia (escala com o zoom): exceção documentada (F6).
5. Só `static/arvore.css`.

## Checkpoint

- [x] Passo 1 — stylelint antes: 50 avisos (`f3-arvore-provas/stylelint-antes.json`).
- [x] Passo 2 — prints "antes": 15 (3 telas × teia, carta acesa, carta bloqueada, dons, Via), vista cheia, + estilos computados.
- [x] Passo 3 — migração do espaço: `8552db71` (22 declarações).
- [x] Passo 4 — stylelint 50 → 29; 371 propriedades mudaram, todas pela escala (≤ 1,6 px); a faixa de cima cresce 48,8 → 52 px (0,15 → 0,25rem) e a teia reescala 3,2 px.
- [x] Passo 5 — pytest focado 246 passed; checadores da Árvore verdes no ramo (instabilidade igual na base); primeira tela igual, arvore.css +25 B gzip.
- [x] Passo 6 — `RESUMO.md`.

**Estado: concluído.** Falta só a mesa publicar (push + PR). Decisão em aberto para a mesa: a faixa de cima +3,2 px (RESUMO, divergência 2).
