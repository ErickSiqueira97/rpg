# Fase: cartão 268 — Árvore: o ícone da técnica inteiro, sem recorte

Dona: Sasa. Branch `caju/cartao268-arvore-icone-inteiro`, base `main` `896c1a2a` (#559).
Brief: `~/workspace/orquestracao-claude/brief-arvore-icone-sem-recorte.md`.

## Defeito (Erick jogando, 26/12 11:49–11:50, "Lança de Luz")

No nó da Árvore o ícone aparece recortado: dentro do círculo só se vê um pedaço escuro da arte. Na folha de detalhe
(topo da carta) o mesmo, menor. Palavra do Erick: "o círculo em si da imagem já seria a borda".

## Diagnóstico (conferido no código e na tela)

A arte (`static/img/tecnicas/*.webp`, 256×256, RGB sem transparência) é um medalhão sobre fundo escuro quadrado:
anel de pedra em ~0,40 da largura, gemas até ~0,50 (mediana medida nos 92 arquivos).

- **Nó** (`static/arvore.js` → `no()` + `iconeNoMiolo`): a pintura entra **2 unidades menor que o miolo**
  (`lado = 2·(r−2)`), recortada no círculo, e por cima ficam **dois anéis do nó**: o traço do miolo (estado) e a
  moldura da camada (raio `r+4,5`). No 1366×768 a arte tem 25,5 px dentro de um disco de 36,5 px: o medalhão vira um
  borrão escuro no meio de dois anéis.
- **Carta** (`static/arvore.css` → `.arv-carta-arte`): a imagem de 88 px enche o círculo, mas a caixa tem fundo escuro
  e um **anel cobre** (`box-shadow 0 0 0 2px`) por fora: borda dupla (o anel da caixa + o do medalhão).

Prints e medidas: `~/workspace/orquestracao-claude/cartao268-provas/antes/`.

## A correção

- **Nó** (`static/arvore.js`, `iconeNoNo`, antes `iconeNoMiolo`): a arte ocupa o nó inteiro, no tamanho da moldura
  (raio `r+4,5`), e os dois anéis próprios do nó (traço do miolo e moldura da camada) **não são mais desenhados**
  quando há pintura. O círculo do recorte é o **da própria arte** (o quadrado inscrito, raio 0,5), não um menor: some
  só o fundo escuro dos cantos, o medalhão e as gemas ficam inteiros (ver divergência).
- O anel (`.arv-miolo`, agora `r+6,5`, por fora da arte) só acende na **seleção**, no **caminho tocado** (`data-trilha`)
  e no **foco do teclado**; fora disso some, inclusive no ramo da Via do herói (`[data-ramo]`), que também pintava o
  anel e devolvia a borda dupla. As opacidades de estado (aceso 1, disponível 0,82, suspenso 0,6, resto 0,5) ficam.
- Se a imagem falhar, o nó volta ao selo desenhado completo (moldura, miolo e gravura), não só à gravura.
- **Carta** (`static/arvore.css`): `.arv-carta-arte[data-icone]` sem `box-shadow` (anel cobre) e sem fundo escuro.
- Pins: `arvore.css?v=7 → 8` (em `arvore.js`), `arvore.js?v=7 → 8` (em `app.js` e `tela-jogo.js`) e o teste que os
  confere (`tests/test_arvore_cor_sangue.py`).

## Divergências (vão no corpo do PR)

1. **"Imagem inteira"**: a arte é RGB sem transparência, um medalhão sobre um quadrado escuro. Mostrar o quadrado todo
   desenharia uma placa quadrada sobre o degradê da teia e da carta. Mantive o recorte no círculo **da própria arte**
   (inscrito, o maior possível), que contém o medalhão inteiro; não há mais máscara menor nem anel por cima.
2. **A camada (I, II…) saía na forma da moldura** (anel, anel duplo, entalhe). Nos nós com pintura a moldura saiu, como
   o brief pede ("sem anel próprio do nó"). A camada continua no nome acessível do nó, no rótulo da carta ("camada I")
   e no círculo da teia. Se a mesa quiser a camada visível no nó, é decisão de desenho, não deste cartão.
3. O halo do estado aceso (`.arv-brilho`, disco na cor da Via a 22%) ficou: é estado, não borda.

## Medidas (servidor falso na 8868, banco próprio em `/tmp/rpg-ux-c268/`; `~/workspace/orquestracao-claude/cartao268-provas/`)

| tela | nó antes: arte / disco do nó | nó depois: arte = nó | anel fora da seleção | carta antes → depois |
|---|---|---|---|---|
| 360×640 | 16 / 22,9 px | 25,3 px | sim → não | anel cobre 2 px + disco escuro → nenhum |
| 412×892 | 20,4 / 29,3 px | 29,3 px | sim → não | idem |
| 1366×768 | 25,5 / 36,5 px | 36,5 px | sim → não | idem |

Prints `antes/` e `depois/`: `<tela>-teia.png`, `<tela>-no-aceso.png`, `<tela>-no-disponivel.png`, `<tela>-carta.png`,
`<tela>-carta-arte.png` (deviceScaleFactor 2). Roteiro: `capturar.mjs`.

## Passos

- [x] 1. Documento da fase
- [x] 2. Prints e medidas ANTES (360×640, 412×892, 1366×768): nó aceso, nó disponível, carta
- [x] 3. Correção: nó sem os anéis próprios, arte no tamanho do nó; carta sem anel nem fundo
- [x] 4. Prints e medidas DEPOIS
- [x] 5. Gates: testes focados + vizinhança, ruff, catraca, peso
- [x] 6. Push SSH, op na fila, resultado

## Checkpoint

Entregue (empurrada, sem merge). Gates: `ruff check` limpo; `scripts/catraca.py` sem piora; JS 470/470; pytest dos 135
arquivos da vizinhança (Árvore, `app.js`, `tela-jogo.js`, peso): **2722 passed, 18 skipped**; trava anti-IA
(`trava_padrao.py --base 896c1a2a`, stylelint 16.26.1): `arvore.css` 29 → 29; peso da primeira tela 245.347 → 245.346 B.

Checador `scripts/ux/checar-arvore.mjs` (servidor próprio na 8868, base `main` numa worktree temporária na 8867, banco
novo a cada rodada): **branch = main**, 29 OK no 360×640 e a mesma falha nas duas, "nó aceso na missão tem 'Usar ·
grátis'", que derruba o roteiro antes do 412 e do desktop. É da main, não desta frente. Duas rodadas da branch antes
disso falharam porque a aba Árvore não abriu (o hub ficou na Mochila: retângulos 0, carta sem abrir); com o mesmo
código, as duas rodadas seguintes passaram. Foi tempo do clique, não o desenho. A folga entre nós (o checador mede pelo
`.arv-miolo`, agora maior nos nós com pintura) passou: nenhum nó encostado.
