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
- [x] 2. Servidor falso + medidas e prints ANTES (3 larguras).
- [x] 3. Correções (um commit por ponto) + pins `gravura.css?v=122`, `ux.css?v=24`, `mapa.css?v=23`.
- [x] 4. Medidas e prints DEPOIS (tabela abaixo).

## Medidas (mesma régua antes e depois)

Servidor falso: porta **8743** (a 8765/8770/8771/8781/8797 estavam com outras sessões), `DATABASE_PATH` próprio em
`tmp-testes/f4d/rpg-f4d.sqlite`, `RPG_LLM_FAKE=1`. Script: `tmp-testes/f4d/capturar.mjs` (semente do `varrer.mjs` da
auditoria). Régua: cor computada do texto × fundo efetivo (1º ancestral com fundo opaco, com alfa misturado; no SVG, a
forma pintada sob o centro do texto). Iguais em 360×640, 412×892 e 1366×768, tema claro.

| Ponto | Antes | Depois |
|---|---|---|
| "VS" do placar do duelo | #a8822a / #eee2c6 = **2,77:1** | #6e5418 / #eee2c6 = **5,55:1** |
| Selo "Concluída" da carta | #eee2c6 / #a8822a = **2,77:1** | #eee2c6 / #6e5418 = **5,55:1** |
| "Convite pendente" do saguão | #a8822a / #ebddbe = **2,65:1** | #6e5418 / #ebddbe = **5,31:1** |
| "0/1" do mapa, sobre o ponto dourado | #fff8e8 / #c79a45 = **2,44:1** | #2e2014 / #c79a45 = **6,10:1** |
| "0/1" do mapa, borda sobre o papel (1366) | #fff8e8 / #e6d4ad = **1,38:1** | #2e2014 / #e6d4ad = **10,79:1** |

Tema escuro: `--ouro-texto` é igual ao `--ouro` (#cfa94a), então os três pontos de interface não mudam lá. O mapa tem
paleta fixa (pergaminho) nos dois temas, e a `--mp-tinta` já é a tinta dos outros contadores.

Prints (24 + 2 recortes ampliados do "0/1"): `~/workspace/orquestracao-claude/tmp-testes/f4d/prints/`
(`<ponto>-<largura>-antes|depois.png`; medidas em `medidas-antes.json` e `medidas-depois.json`). Fora do repo pelo peso.
- [ ] 5. checar-ci.mjs (axe), testes focados, ruff, catraca.
  - checar-ci.mjs (axe 4.x, `BASE=http://127.0.0.1:8743`): **saída 0, 239 OK, "Tudo certo"**. Aviso do próprio
    checador: `color-contrast` já não aparece em herois, mochila, aventuras, duelos e mesa (`docs/acessibilidade.json`).
    Conferindo na base `23311e71` (worktree temporário, porta 8744) se o sumiço é desta frente antes de mexer na lista.
    1ª tentativa na base caiu por tempo (máquina com load ~56).
  - node --test `carrossel-carta` + `campanha-bloqueio`: 9/9.
  - pytest focado (63 arquivos que citam esses CSS) + ruff + catraca: rodando (1ª tentativa cortada por tempo).
- [ ] 6. RESUMO.md e mapa-do-que-falta.
