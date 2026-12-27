# Fase: cartão 269 — no computador, a narração da missão usa a largura da caixa

Dona: Sasa. Branch `caju/cartao269-narracao-largura`, base `main` `896c1a2a` (#559).
Brief: `~/workspace/orquestracao-claude/brief-missao-largura-narracao.md`.

## Defeito (Erick jogando, 26/12 11:54, desktop, Prova da Guilda)

Na tela da missão no computador a caixa de narração ocupa a coluna, mas o texto fica numa coluna estreita no meio,
com faixas mortas dos dois lados. No celular a medida está certa e não muda.

## Diagnóstico (conferido no CSS)

`static/ux.css`, bloco F4g (`@media (min-width: 60rem)`, só computador):

```css
#jogo .log-moldura > #log > .lance, #grupo-mesa .log-moldura > #grupo-log > * { max-width: 70ch; margin-inline: auto; }
```

Cada lance da narração ganha teto de 70ch e é centralizado na moldura: as duas faixas mortas. A mesma regra serve a
narração da mesa em grupo (`#grupo-log`): mesma régua, entra no ajuste.

## Mesma régua nas caixas irmãs

- `#grupo-log` (narração da mesa em grupo): **mesma regra** (mesmo seletor), entra no ajuste.
- `#jogo .cena-objetivo` (objetivo da cena, acima da narração): **mesmo `max-width: 70ch`** da F4g, encostado à
  esquerda; deixava ~255 px mortos à direita no desktop (631 de 886 px). Pelo critério do brief (mesma classe ou mesmo
  `max-width`), entra no ajuste. A entrelinha 1,65 fica.
- Fora (outra régua, outras telas): lore da ficha e do Bestiário (68ch), resumo da carta de técnica (70ch), a lore em
  partes da ficha (38rem). Nada disso está na tela da missão.

## A correção

Só CSS, no bloco F4g do `static/ux.css`: sai o `max-width: 70ch; margin-inline: auto` dos lances da narração (solo e
grupo) e o `max-width: 70ch` do objetivo da cena. Entrelinhas ficam. Pin `ux.css?v=30 → 31` nas 4 páginas.
O celular não tinha essas regras (bloco `min-width: 60rem`), por isso não muda.

Divergência a nomear no PR: a F4g (e o padrão anti-IA, seção de leitura) fixava "narração e objetivo 70ch". O Erick
pediu a largura da caixa (regra da casa: 100% do espaço, zero espaço morto). Atualizei `docs/padrao-anti-ia.md` do
repositório; o arquivo do padrão em `~/workspace/orquestracao-claude/` é do Caju e fica para ele.
Medida no desktop: ~103 caracteres por linha na moldura de 838 px (fonte 17,6 px). Fica dentro da caixa, não além dela.

## Medidas (app real em modo falso, turnos de verdade; `~/workspace/orquestracao-claude/cartao269-provas/`)

| tela | antes: lance / largura útil / faixas | depois | objetivo antes → depois |
|---|---|---|---|
| 360×640 | 280 / 280 / 0+0 | igual (print idêntico byte a byte) | 328 → 328 |
| 412×892 | 332 / 332 / 0+0 | igual (print idêntico byte a byte) | 380 → 380 |
| 1366×768 | **591 / 838 / 123+123** | **838 / 838 / 0+0** | **631 → 886** (de 886) |

Prints: `antes/` e `depois/` (`<tela>.png`); cartão de rolagem no desktop depois da correção:
`depois-rolagem/1366x768-rapido-3-fim.png` (jogada, teste e consequências na largura toda).

## Passos

- [x] 1. Documento da fase
- [x] 2. Prints e medidas ANTES (360×640, 412×892, 1366×768)
- [x] 3. CSS: a narração usa a largura útil da caixa no computador; celular intocado
- [x] 4. Prints e medidas DEPOIS
- [x] 5. Gates: testes focados + vizinhança, ruff, catraca, peso da primeira tela
- [x] 6. Push SSH, op na fila, resultado

## Checkpoint

Entregue (empurrada, sem merge). Gates: `ruff check` limpo; `scripts/catraca.py` sem piora (2 itens melhoraram, que não
são desta frente: não gravei); JS 470/470; pytest dos 123 arquivos que leem `ux.css`, as 4 páginas ou o peso: **2124
passed, 15 skipped**; peso da primeira tela 245.347 → 245.316 B (teto 245.760), CSS tardio 10.124 B igual.
A suíte inteira de uma vez estourou o limite de 10 min da sessão e foi parada; fica com o CI.
Op `push-pr-cartao269-narracao-largura` em `fila-publicacao.json`; relatório em
`~/workspace/orquestracao-claude/cartao269-resultado.md`.

## Destravar o CI do PR #627 (Conta 3, 26/12)

O PR abriu (#627) com CI vermelho em `testes de tela (duelo)`, passo `duelo ao vivo` (o `portão do CI` só repete
esse vermelho), e ficou `dirty` contra a main.

- [x] 7. Rebase sobre a main `456160f5` (#635). Único conflito: `docs/mapa-do-que-falta.md`, linhas vizinhas dos
  cartões 268/273 e 269; ficaram as três, a do 269 com "PR #627".
- [x] 7b. Retomada (27/12): a sessão anterior morreu sem publicar (log vazio, sem push). Rebase de novo sobre a
  main `b1a51055` (#626), sem conflito.
- [x] 8. `duelo ao vivo` não reproduz. O CI vermelho rodou às 18:23 UTC de 26/12 sobre o merge com a main
  `f5e7bf82`, antes do #556. Esse mesmo merge (`f1c078f8` + `f5e7bf82`) passou 2/2 localmente, e o head novo
  passou 1/1, junto com `cabeçalho do duelo` e `termo de conduta (A1)`. A mudança é só CSS da narração
  (`ux.css` em `min-width`, desktop) e não toca o duelo. Sem o log do job (exige login), a leitura é falha do
  runner. Não mexi em teste nem em portão.
- [x] 9. Gates locais: ruff limpo; catraca sem piora (2 itens melhoraram, sem `--gravar`); JS 478/478; pytest
  focado (117 arquivos) 2348 passed, 34 skipped; grupo duelo 3/3 verde.
- [x] 10. Push SSH e op `merge-627-cartao269` com o head novo.

## Rebase depois do #626 e do #634 (Sasa, 27/12)

- [x] 11. Rebase sobre a main `d8395308` (#634). Único conflito: `docs/mapa-do-que-falta.md`, a linha do 269 e as
  duas do cartão 290 (#634) no mesmo ponto; ficaram as três (as do 290 primeiro, depois a do 269). Pin do
  `ux.css`: a main segue em `v=30` e o PR sobe para `v=31`, sem colisão.
- [x] 12. Gates locais no head rebaseado: ruff limpo; catraca exit 0 (3 itens melhoraram, sem `--gravar`); pytest
  focado (85 arquivos + `test_peso_do_front`) 1295 passed, 19 skipped. Primeira tela 245.481 B de 245.760 B
  (folga 279 B; a main `d8395308` tem 245.512 B).
- [x] 13. Push SSH com `--force-with-lease` e op `merge-627-cartao269` com o head novo. Merge é do vigia.
