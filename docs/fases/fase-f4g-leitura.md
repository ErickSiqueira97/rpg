# Fase F4g — régua de leitura aplicada (auditoria anti-"cara de IA")

Branch `caju/f4-leitura` (worktree `rpg-f4g-conta2`, conta 2), saída de `23576e97` (main). Sem push e sem PR: a mesa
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
- [ ] 3. CSS da régua
- [ ] 4. Prints e medidas DEPOIS, celular idêntico
- [ ] 5. Checadores da vizinhança e testes de CSS
- [ ] 6. RESUMO.md e item no mapa

## Checkpoint

Passos 1 e 2 feitos. Próximo: passo 3 (CSS).
