# Fase F3 — tokens de CSS: `gravura.css`, bloco 2

Frente F3 do plano anti-cara-de-IA (`refatoracao-sem-cara-de-ia-23-12/plano.md`, seção F3, ordem 11; cartão 108).
O plano divide o `gravura.css` em 3 PRs por seção. Este é o **bloco 2**.

Branch: `caju/f3-gravura-css-bloco2` (base `main` 96dfd0b9, pós-#503). Sem push e sem PR: a mesa publica
(blocos em sequência 1 → 2 → 3, rebase entre eles).

## Mapa de blocos (pelas seções, na base 96dfd0b9)

| Bloco | Seções | Linhas na base | Dono |
|---|---|---|---|
| 1 | início → CRIAÇÃO EM ETAPAS | 1–1337 | Sasa (`caju/f3-gravura-css`) |
| **2** | AVENTURA (Missão 2) → Auditoria de UX, lote do HUD | 1338–2530 | conta 3 (esta frente) |
| 3 | Auditoria de UX, lote de arte → fim | 2531–3864 | próxima |

## Regras (as das frentes F3 aprovadas, #477 … #503)

1. Espaço → passo mais perto da escala de 6 (0,25/0,375/0,5/0,75/1/1,5rem); negativo = `calc(-1 * var(--t))`;
   abaixo de 0,15rem, acima de 1,5rem, equidistantes, `em`, px ≠ 16 e `var()` em `calc()` ficam e são listados.
2. Fonte → `--fs-*` (passo mais perto); família literal → `--titulo`/`--titulo-italico`/`--texto`.
3. Raio → token que já existe; `50%` não muda; pílula só se já houver token.
4. Cor → só S6 e S22 migram. D1–D12 e raridades fora de S6/S22 ficam e são listadas.
5. Não reverter F4d (`#duelo .placar-x`), F4e (`.card-personagem` filete carmim; mola só de cerimônia).
6. Só valores; seletores intocados. Só `static/gravura.css` (bloco 2) + este doc + `RESUMO.md`.

## Checkpoint

- [x] Passo 1 — stylelint antes: arquivo **1.011** (896 espaço, 42 raio, 58 cor, 15 fonte);
      bloco 2 **390** (324 espaço, 12 raio, 41 cor, 13 fonte). `f3-gravura-provas/bloco2/stylelint-antes.json`.
- [x] Passo 3 — migração por seção: 13 commits de espaço (298 declarações, 403 valores; `8490351c` … `78f6bd90`),
      `145a6ee5` fontes (10 famílias), `a79894fd` cor S22 (1). Raio: nada muda (nenhum valor igual a token).
- [x] Passo 4 — correção pelo checador: `.dia-pacote` em `--espaco` (`0d08b3e8`; divergência 1 do RESUMO).
- [x] Passo 2 — prints antes/depois: A/B do `gravura.css` na mesma página (base × ramo), 14 telas × 3 tamanhos =
      42 vistas, 42 estáveis; 3.049 propriedades diferentes, só espaço e família; 0 em cor, raio e tamanho de fonte.
- [x] Passo 5 — stylelint depois: arquivo **727**, bloco 2 **106** (espaço 45, cor 40, fonte 9, raio 12).
- [x] Passo 6 — pytest focado 1.245 passed / 19 skipped; checadores verdes ou iguais à base; peso igual
      (primeira tela 243.721 → 243.720 B gzip).
- [x] Passo 7 — `RESUMO.md` final.

**Estado: concluído.** Falta só a mesa publicar (push + PR), depois do bloco 1. Decisões em aberto para a mesa:
S22 dos selos de sucesso/falha (estados oficiais = mudança de desenho) e `#ecdcb8` do `.hist-sub` (perto de token,
fora de S6/S22). Provas em `~/workspace/orquestracao-claude/f3-gravura-provas/bloco2/`.
