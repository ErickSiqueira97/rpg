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

## Fatia: resíduo do `styles.css` (cartão 119, conta 2)

Branch `caju/f3-styles-residuo` (base main `74034f48`). Sem push e sem PR: a mesa publica.

**Antes 8 → depois 0** achados do stylelint da casa no `static/styles.css`.

- **Migrado:** nada. O brief previa `#cfa94a` → `var(--ouro)` no `.carregando`, mas `--ouro` não é
  igual nos dois temas: `#a8822a` no claro (`:root`), `#cfa94a` só no escuro. A tela de carregamento
  é paleta escura fixa nos dois temas, então a troca escureceria a tinta no tema claro. Nenhum
  `--fixo-*` vale `#cfa94a`. Pela regra 1 do brief, virou exceção (§ S5).
- **Exceções registradas** (bloco `excecoesStyles` em `scripts/anti-ia/stylelint-tokens.config.cjs`,
  só `**/styles.css`; motivos em `scripts/anti-ia/excecoes-styles.md`):
  - S1 `.arquetipo-opcoes span` `font-size: 0.85em`: medida em `em` (exceção da régua).
  - S2 `.visually-hidden` `margin: -1px`: técnica sr-only, funcional.
  - S3 `.card-personagem h3` `padding-right: 2.6rem`: reserva pro botão do cartão, acima da escala.
  - S4 `.detalhamento ul` `padding-left: 1.25rem`, `.milestone-track` `padding-left: 1.7rem`,
    `.carregando` `gap: 1.25rem`: sem passo a ≤1,6px (4px e 3,2px).
  - S5 `.carregando` `color: #cfa94a`, `.carregando-frase` `color: #e6cf94`: tinta fixa da tela de
    carregamento; sem token igual nos dois temas.
- **Pin:** não subiu (`styles.css?v=14` fica). O `static/styles.css` não mudou um byte
  (`git diff 74034f48 -- static/` vazio), então não há cache a quebrar. Desvio do brief, nomeado.

### Provas

- stylelint da casa no `static/styles.css`: **0**. Nos 17 CSS de `static/`, a contagem por arquivo
  é idêntica à da config base, tirando o styles.css (272 → 264, os 8 do styles.css).
- Controle negativo: um `styles.css` de teste com `gap: 0.85em`, `margin: -2px`,
  `padding-right: 1.25rem`, `padding-left: 2.6rem`, `outline-color: #e6cf94`, `font-size: 0.9em`,
  `background-color: #cfa94a` acusa 7/7 (só `color: #cfa94a` passa); com outro nome de arquivo, 8/8.
- `trava_padrao.py --base 74034f48`: verde ("nenhum CSS nem texto coberto mudou").
- pytest `tests/test_carregando.py` + todos os `tests/` que citam `styles.css` (16 arquivos):
  **154 passed**. `ruff check .`: limpo. `catraca.py`: 54 / mypy 0 (sem piora).
- `scripts/ux/checar-carregando.mjs` (servidor falso na 8791): **53 OK, 0 falha**, "Tudo certo".

### Checkpoint

- [x] Inventário (8 achados conferidos nas linhas do brief).
- [x] Exceções na config + registro `excecoes-styles.md` (commit `1d51cd7d`).
- [x] Gates locais todos verdes.
- [x] Este documento.
