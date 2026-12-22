# Saldo com os ícones da Loja (topo = Loja)

Fonte da verdade do andamento. Branch `caju/saldo-icones-loja`, base `6b1d522` (main).

## Defeito

QA do Erick (22/12, 2 prints): no topo o saldo "ainda está como botão" — placas com glifo genérico de traço
(diamante vazado e um R num círculo). Dentro da Loja o mesmo saldo aparece com a gema facetada roxa
(`static/art/moeda-diamante.svg`) e a moeda de runa (`static/art/moeda-runa.svg`), e o da Loja é mais bonito.

## Onde mora (antes)

- Topo: `static/index.html` `#abrir-loja` com dois `.hud-chip` e SVG de traço inline; estilo em `static/ux.css`
  (`.hud-chip`, `.hud-icone`, `.hud-chip[data-moeda]`).
- Loja: `static/index.html` `.loja-moeda-chip > #loja-saldo.loja-saldo` / `#loja-saldo-runas.loja-saldo-runas`;
  estilo em `static/gravura.css` (pílula escura + `::before` com a arte), em dois blocos separados.
- Valores: `static/app.js` (`atualizarHudMoedas`, `atualizarMoedasLoja`, `contarNumero`) e
  `static/mesa/colecao.js` (saldo de Diamantes da Loja).
- Ficha e mesa: não têm saldo próprio; a mesa em grupo, a aventura e o duelo usam a mesma barra de cima.

## Plano

1. PR com este documento.
2. Componente único `.moeda-saldo[data-moeda]` (marcação + CSS num bloco só em `ux.css`): pílula da Loja com a
   arte rica no `::before`. Topo e Loja usam a mesma classe; os blocos antigos saem.
3. Topo: troca os SVG de traço pelo componente; cliques, ids, contador e `aria-label` iguais.
4. Loja: `#loja-saldo` e `#loja-saldo-runas` viram `.moeda-saldo`; "?" e destaque da moeda ativa iguais.
5. Testes de texto atualizados para a decisão nova + checador de tela (`checar-hud.mjs` e prints da Loja) em
   360×640, 412×892 e 1366×768.

Fora do escopo: os "?" da Loja, os Turnos (seguem `.hud-chip`), valores e regras de saldo.

## Andamento

- [x] 1. PR aberto.
