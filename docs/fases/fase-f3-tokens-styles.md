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
  mede de novo e compara ali. Primeira rodada (todas as propriedades) inviável com a máquina em carga 56/4 núcleos:
  o medidor passou a ler só as longhands que o diff toca (padding, margin, gap, min-height, font-family, font-size,
  width, height) + a caixa de cada nó, e a fazer A → B → A' (só vale com A = A', página parada); `rodar.sh` roda
  uma combinação tela × tema por processo e repete a que cair.
- [x] Passo 3 — migração `d5171dff` (13 linhas) + pins `5330102e` (`styles.css?v=11` → `?v=12` nos 5 HTMLs).
- [x] Passo 4 — **0 diferenças** nos 60 estados (10 telas × 3 tamanhos × 2 temas), todos estáveis; controles negativos 1 e 2 acusam.
- [ ] Passo 5 — pytest focado **113 passed**, ruff ok, catraca ok (54 / mypy 0). checar-ci.mjs (porta 8813):
  **237 OK, 0 FALHA**, mas a aba do Chrome caiu ("Target crashed" em `emAndamento`) depois da mesa do 1440 escuro,
  com a máquina sem disco (volume do /tmp com 0 MB livres) e sem memória. **Retomar daqui:** quando houver disco,
  rodar de novo o checar-ci (comando no RESUMO) até o fim e marcar este passo.
- [x] Passo 6 — `RESUMO.md` (migrados, preservados com motivo, provas, divergências). Falta só o checar-ci no passo 5.
