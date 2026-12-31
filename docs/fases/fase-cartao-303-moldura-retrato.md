# Cartão 303 — prévia da Moldura com o retrato do próprio jogador

Ideia do Erick (29/12 00:37): na Loja > Visuais > Moldura da carta, a prévia mostra o herói do jogador
(foto dele; sem foto, a gravura da raça), não a carta de exemplo. A moldura à venda não muda.

## Plano

- Reaproveitar o que já existe: `rpgCosmeticos.previa(encaixe, visual, heroi)` com `heroi` desenha a
  moldura por `rpgRetrato.cartaDoHeroi` (o mesmo caminho da vitrine dos Rankings).
- `app.js` passa ao `montarColecao` um `heroi()` com o herói ativo (o mesmo que o avatar do topo usa:
  `fichasAtuais` × `cidadePersonagemId`). `colecao.js` repassa à miniatura do cartão e ao botão "Prévia".
- Sem herói ativo (conta nova), segue a carta de exemplo de hoje.

## Outras prévias de Visuais

| Prévia | Envolve o retrato? | Decisão |
| --- | --- | --- |
| Moldura da carta | sim (a carta do herói) | troca |
| Tabuleiro, Dados, Animação, Efeito ao parar | não (d20 e a rolagem de exemplo) | fica |
| Selo de pronto | não (lacre de cera) | fica |
| Marcador no mapa | não (desenho no mapa) | fica |
| Conjuntos | não (lista de peças em texto) | fica |

## Checkpoint

- [x] Doc da fase
- [x] Código (`app.js`: `heroiDaPrevia()` passado ao `montarColecao`; `mesa/colecao.js`: repassa à miniatura e à "Prévia")
- [x] Prova na bancada: `scripts/ux/checar-loja-visuais.mjs` ganhou o item 6 (sem foto → gravura da raça baixada na
  moldura; com foto → a foto na grade e na "Prévia" da folha; grade inteira, nada vaza). 360×640, 412×892 e 1366×768:
  tudo OK em 3 rodadas seguidas. A 1ª rodada, com o servidor frio e a máquina carregada, deu "toque não chega no cartão"
  em Selo/Marcador no 360 (fora da Moldura); não repetiu.
- [x] Gates: catraca (exit 0), pytest focado 64/64 (loja, ux4/ux5, mesa, peso da 1ª tela), JS da mesa 42/42
- [x] PR em draft: #702 (mapa do que falta marcado)
