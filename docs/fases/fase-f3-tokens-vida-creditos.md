# Fase F3 — tokens de CSS: `vida-nivel.css` e `creditos.css`

Frente F3 do plano anti-cara-de-IA (`refatoracao-sem-cara-de-ia-23-12/plano.md`, seção F3, ordem 1 — pacote pequeno).
Esta é a fatia que faltava: `onboarding.css` e `celular.css` já foram nos PRs #477 e #479.

Branch: `caju/f3-vida-creditos` (base `main` 16c02097). Sem push e sem PR: a mesa publica.

## Regras da migração

1. Só migra valor com token que **já existe** em `static/styles.css`.
2. Nenhum token novo, nenhuma escala nova (a escala de espaço é decisão pendente do Erick, F3.0).
3. Não são deriva: `border-radius: 50%`, `calc()` com `var()`, `clamp()`, tamanhos acima de 2rem, `em` e `px` de SVG.
4. Visual idêntico: estilos computados antes/depois em 360×640, 412×892 e 1366×768.

## Checkpoint

- [x] Passo 1 — inventário dos literais das duas folhas (ver RESUMO).
- [x] Passo 2 — estilos computados "antes" (`tmp-testes/f3vida/antes.json`, 6 combinações tela × tema).
- [x] Passo 3 — migração + pin: `b5b330bf` (`min-height: 2.75rem` → `var(--toque)`; `vida-nivel.css?v=3`).
- [x] Passo 4 — depois: 0 diferenças em 199.974 propriedades (318 nós) e caixas iguais.
- [x] Passo 5 — node 6/6, pytest focado 35 passed, ruff ok, catraca ok.
- [x] Passo 6 — `RESUMO.md` (migrados, preservados com motivo, provas, divergências).

**Estado: concluído.** Falta só a mesa publicar (push + PR).
