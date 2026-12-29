# Fase 183 — Losango ◆: uma régua só

Cartão 183 (Varredura Visual, §2 de `varredura-visual-resultado.md`). Branch `conta2/183-losango`, base `ssh/main` `f7333ffb`.

## Problema

`--marca` (máscara de losango, `static/styles.css`) virou sinal com cinco significados: expandir (carmim, gira),
selecionado/conquistado (ouro, às vezes carmim ou tinta), ornamento de `h2`, marcador de linha/lista e enfeite da
barra de cima. Vaza ainda no ⋯ dos cartões de Amigo ("◆ ⋯").

## Régua única

| Uso | Sinal |
| --- | --- |
| É seu / conquistado / selecionado / ativo / efeito bom | **◆ ouro** (`--marca`, `--ouro`) |
| Número de Diamantes em texto ("Faltam 150 ◆") | ◆ literal, só com número |
| Expandir (`details > summary`) | **›** em `--tinta-suave`, gira 90° aberto |
| Cabeçalho de seção | sem ◆ (o ornamento de seção é o frisão) |
| Marcador de linha/lista, aviso, erro | **–** traço, cor da linha |
| Botões da barra de cima, ⋯ do Amigo | sem sinal |

## Passos

- [x] PR #699 em draft com este documento.
- [x] Aplicar a régua em `static/gravura.css` e `static/ux.css` (comentário da régua em `styles.css`).
- [x] Ajustar `tests/test_design_d2.py` (a barra deixa de ter o losango por decisão deste cartão) + trava nova
  `tests/test_losango_regua.py` (todo `--marca` mascarado é ouro; expandir é ›; ⋯ do Amigo sem sinal).
- [x] Gates: ruff ok · catraca ok · pytest focado 53/53 · trava anti-IA (stylelint) igual nos 3 CSS.
- [ ] Prints nas 3 réguas (não tirados nesta passada) — conferir no CI de telas e no celular.

## Fora do escopo

- Glifos do log da mecânica (`app.js` `trocarGlifos`, ✨→◆ e emoji sem glifo → ◆): sistema tipográfico próprio
  (`.glifo` já é ouro); fica para um cartão do log, se o Erick quiser.
