# Fase F4d: contraste abaixo do WCAG AA (plano anti-cara-de-IA)

Branch `caju/f4-contraste`, base `main` `23311e71`. Plano: `proactivity/refatoracao-sem-cara-de-ia-23-12/plano.md`, F4d.
Sem push e sem PR (a mesa publica).

## Regra da frente

Nenhuma cor nova e nenhuma mudança de paleta (D1–D12 são decisão do Erick). Cada ponto passa a usar um token que já
existe. Fora do escopo: F4b, F4c, F4g e `arvore.css`.

## Os 4 pontos (conferidos no código de `23311e71`)

| # | Ponto | Onde | Hoje | Token proposto |
|---|---|---|---|---|
| 1 | `#duelo .placar-x` ("VS") | `static/gravura.css:1456` | `color: var(--ouro)` | `var(--ouro-texto)` |
| 2 | `.carta-status` concluída | `static/ux.css:1085` | papel sobre `var(--ouro)` | papel sobre `var(--ouro-texto)` |
| 3 | assento pendente (`.saguao-estado`) | `static/ux.css:2719` | `color: var(--ouro)` | `var(--ouro-texto)` |
| 4 | "0/1" do mapa (`.mp-contador`) | `static/mapa.css:41` (texto nasce em `static/mapa.js:279`) | `#fff8e8` sobre `--mp-ouro` | `var(--mp-tinta)` (a tinta da carta, como os outros contadores) |

## Checkpoint

- [x] 1. Doc da fase aberto.
- [ ] 2. Servidor falso + medidas e prints ANTES (3 larguras).
- [ ] 3. Correções (um commit por ponto).
- [ ] 4. Medidas e prints DEPOIS.
- [ ] 5. checar-ci.mjs (axe), testes focados, ruff, catraca.
- [ ] 6. RESUMO.md e mapa-do-que-falta.
