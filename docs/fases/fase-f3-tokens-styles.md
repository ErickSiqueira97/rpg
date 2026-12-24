# Fase F3 — tokens de CSS: `static/styles.css`

Frente F3 do plano anti-cara-de-IA (`refatoracao-sem-cara-de-ia-23-12/plano.md`, seção F3, ordem 2). É a folha que
**define** os tokens: o cuidado é dobrado. Fatias anteriores: #477 (`onboarding.css`), #479 (`celular.css`),
#485 (`vida-nivel.css` + `creditos.css`).

Branch: `caju/f3-styles` (base `main` 23311e71). Sem push e sem PR: a mesa publica.

## Regras da migração

1. Só migra literal **igual** a um token que já existe. Dentro dos blocos `:root`/`body` de definição, o literal que
   DEFINE um token fica (um token não se referencia a si mesmo, e não se troca a definição de um pelo outro).
2. Nenhum token novo, nenhuma escala nova (a escala de espaço é decisão pendente do Erick, F3.0).
3. Não são deriva: `border-radius: 50%`, `calc()` com `var()`, `clamp()`, `em` e valores acima de 2rem.
4. Visual idêntico: estilos computados antes/depois em 360×640, 412×892 e 1366×768.
5. Escopo: só `static/styles.css` e os pins `styles.css?v=` (5 HTMLs). `ux.css` e `gravura.css` são de outra cadeira.

## Checkpoint

- [x] Passo 1 — inventário: 63 avisos do stylelint (`saida/stylelint.json`) conferidos contra as linhas atuais (iguais).
- [x] Passo 2 — medidor `tmp-testes/f3styles/medir.mjs` (servidor falso na porta 8813; a 8765 é de outra sessão).
  Mesma página e mesmo estado: mede com o CSS de antes, troca o `<link>` no mesmo lugar da cascata pelo de depois,
  mede de novo e compara ali. Controle negativo (`body` 1rem → 1.01rem) acusou diferença em todas as telas.
- [x] Passo 3 — migração `d5171dff` (13 linhas) + pins `5330102e` (`styles.css?v=11` → `?v=12` nos 5 HTMLs).
- [ ] Passo 4 — estilos computados "depois" e comparação.
- [ ] Passo 5 — checar-ci.mjs, pytest focado, ruff, catraca.
- [ ] Passo 6 — `RESUMO.md` (migrados, preservados com motivo, provas, divergências).
