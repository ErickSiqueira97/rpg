# Cartão 328 — D10: camada de leitura no celular (janela Rank A e sobreposições)

Origem: playtest do Quati, fatia A–S, corrida de 29/12 11:12–11:31. Branch `caju/cartao328-d10-leitura`.

## Pedido

1. Janela do Rank A opaca e legível em 360×640, 412×892 e 1366×768, sem o fundo vazar.
2. Diálogos sem corte nas réguas do celular.
3. A voz não cobre a narração.
4. Aviso rápido (toast) completo, sem cortar a frase.

## Checkpoint (fonte da verdade)

- [x] Servidor local (modo falso, porta 8838, banco próprio) e contas rank A nível 12.
- [x] Item 1 reproduzido na arte renderizada: a 60 ms da entrada a janela de detalhes da missão Rank A
  ("A Coroa de Ferrugem") está translúcida e a lista aparece através do texto. Causa: `opacity: 0` no keyframe
  `aventura-janela-entra` (`static/aventuras.js`). O cartão 172 já tinha corrigido isso em `63006a9b`, mas a branch
  `caju/cartao172-textos` nunca entrou na main.
- [ ] Item 1 corrigido (janela, folha do celular, mapa em tela cheia, pós-partida) + teste.
- [ ] Item 2 reproduzido e corrigido + teste.
- [ ] Item 3 reproduzido e corrigido + teste.
- [ ] Item 4 reproduzido e corrigido + teste.
- [ ] Prova nas 3 réguas (capturas), ruff, catraca, testes fora do tmpfs.
