# Fase F4g — régua de leitura aplicada (auditoria anti-"cara de IA")

Branch `caju/f4-leitura` (worktree `rpg-f4g-conta2`, conta 2), rebaseada em `88792a4d` (main, #492). Sem push e sem PR: a mesa
publica. Base: `f4g-levantamento-medidas-leitura.md` (levantamento da própria conta 2, 23/12), aplicado sem token novo.

## A régua (do levantamento)

| Onde | Largura | Entrelinha |
|---|---|---|
| Narração solo e em grupo, `.cena-objetivo` | max-width 70ch | 1,65 |
| Diário | sem limite novo | 1,6 |
| `#objetivo` no painel | sem limite novo | 1,5 |
| Lore (ficha e Bestiário) | max-width 68ch | 1,55 |
| Cartas de técnica | resumo: max-width 70ch no cartão | 1,5 |

Celular: nada muda. Tudo entra num bloco só `@media (min-width: 60rem)` no fim do `static/ux.css` (60rem é o corte de
computador que a casa já usa no `celular.css` e no `ux.css`).

## Passos

- [x] 1. Documento da fase
- [x] 2. Prints e medidas ANTES (360×640, 412×892, 1366×768): `/tmp/f4g/antes5/` (script `/tmp/f4g/capturar.mjs`)
- [x] 3. CSS da régua (commit `bbd76760`, depois do rebase em `88792a4d`)
- [x] 4. Prints e medidas DEPOIS (`/tmp/f4g/depois/`): celular com as mesmas medidas; computador no teto
- [x] 5. Checadores da vizinhança e testes de CSS (ver RESUMO.md)
- [x] 6. RESUMO.md e item no mapa

## Checkpoint

Fase entregue para a mesa (sem push, sem PR). O `static/ux.css` voltou ao da branch depois da linha de base.
pytest verde (334 + 272). Checadores: nenhuma asserção falhou por esta frente; as falhas vistas acontecem igual com o
`ux.css` da main (detalhe e o que falta rodar numa máquina sem carga no `RESUMO.md`).

Decisão pendente da mesa: 70ch dá 80–89 caracteres por linha medidos (acima de 75); ~59ch na narração e ~52ch no
objetivo da cena caberiam na faixa. Ver "Exceções" no `RESUMO.md`.
