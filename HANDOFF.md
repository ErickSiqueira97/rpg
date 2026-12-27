# HANDOFF — PR #655 (Torre, PR-A da interface) · CI vermelho → corrigido

**Branch:** `caju/torre-interface` · **worktree:** `torre-interface-wt` · **PR:** #655 (segue draft, não mergeado)

## Jobs vermelhos no head `cb005deb` (API pública, check-runs)
| job | causa | tipo |
|---|---|---|
| padrão anti-IA | `static/torre.css` (arquivo novo) com 2 valores fora de token: `padding-left: 1.1rem` (l.13) e `padding: … calc(var(--espaco-largo) + env(safe-area-inset-bottom))` (l.19) → catraca 0 → 2 | **defeito real** |
| portão do CI | agrega o anterior | consequência |

Os outros 13 (python 3.12 g1/g2, 3.13, cobertura, telas ci/duelo/painéis, js, lint, auditoria, docker, PostgreSQL,
mudanças) estavam verdes. O flake do "painel Aventuras (4.1)" NÃO apareceu neste ciclo. Nada era flake.

## Alteração não commitada encontrada
`docs/fases/fase-torre-interface.md`: seção "Fechamento (27/12)" — checkpoint legítimo da sessão anterior
(suíte inteira 7.268 ok, só `test_carga` local). Incorporada em commit próprio.

## Correções
1. Merge de `ssh/main` (`d8d150bd`, inclui #641 #633 #631 #658 #659), sem conflito.
2. `torre.css`: `1.1rem` → `var(--espaco-amplo)` (recuo da lista, 1,6 px a menos).
3. O `calc(token + env(safe-area-inset-bottom))` do `#torre` ficou (tirar deixa o pé da subida sob a barra do
   iPhone): exceção nomeada só para `**/torre.css` em `scripts/anti-ia/stylelint-tokens.config.cjs`
   (`excecoesTorre`) + registro em `scripts/anti-ia/excecoes-torre.md` (origem gravura § B7, mesmo molde do
   `tecnicas.css`/#643).

## Gates locais (TMPDIR em /home/hatch/workspace/.tmp-torre)
- Catraca anti-IA (stylelint 16.26.1 + Vale 3.9.5, base = ssh/main): torre.css 0 → 0, gravura 1 → 1, hud-missao 25 → 25. "Nenhum arquivo mudado piorou."
- `ruff check .`: All checks passed.
- `python scripts/catraca.py`: ok (3 itens melhoraram; NÃO gravei `--gravar`).
- pytest focado + vizinhança (37 arquivos: torre*, hud_missao, saguao, design_jogo, csp_estilo, peso, tudo que cita torre/primeira tela): **491 passed, 99 skipped** (skips = PostgreSQL).
- JS `node --test tests/js/*.test.mjs`: **499/499**.
- Peso da 1ª tela (`test_peso_do_front`): **235,0 KB** gzip ≤ 240 — 5 passed.

## Head final
`aaf3cd74` (fix) + commit do checkpoint/HANDOFF por cima — veja `git log -1`. Push feito em `ssh/caju/torre-interface`.

## Próximo passo (mesa/Caju)
- Conferir o ciclo novo do CI no head final. Se só o "painel Aventuras (4.1)" ficar vermelho, é o flake conhecido: re-disparar, não mexer em código.
- Tirar de draft e mandar à fila quando 16/16 verde.
- Não validei os checadores de tela (`checar-torre.mjs`) nesta rodada: o CSS mudou só o recuo da lista (1,6 px).
