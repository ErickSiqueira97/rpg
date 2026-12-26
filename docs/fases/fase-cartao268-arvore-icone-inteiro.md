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

## Passos

- [x] 1. Documento da fase
- [x] 2. Prints e medidas ANTES (360×640, 412×892, 1366×768): nó aceso, nó disponível, carta
- [ ] 3. Correção: nó sem os anéis próprios, arte no tamanho do nó; carta sem anel nem fundo
- [ ] 4. Prints e medidas DEPOIS
- [ ] 5. Gates: testes focados + vizinhança, ruff, catraca, peso
- [ ] 6. Push SSH, op na fila, resultado

## Checkpoint

Passo 3 em andamento.
