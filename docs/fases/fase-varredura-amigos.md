# Fase — Varredura Visual 2, cartão 207: Amigos no celular sem o ⋯ sozinho numa linha

**Achado:** no celular (≤ 30rem), o cartão do amigo com avatar jogava o botão ⋯ ("Mais opções")
sozinho numa segunda linha, colado à esquerda, deixando uma faixa vazia no cartão.

## Causa

`static/ux.css`, faixa `@media (max-width: 30rem)`: `.amigo-cartao:has(> .avatar) .amigo-info`
tinha `flex-basis: calc(100% - 3.5rem)`, ou seja, avatar + info ocupavam a linha inteira e o
`details.amigo-mais` fechado não cabia mais nela.

## Correção (só `static/ux.css`, 1 linha)

`flex-basis: 0` (com o `flex: 1 1 auto` de cima a info cresce): o ⋯ fechado fica na linha do
nome; o menu aberto continua descendo inteiro porque `.amigo-mais[open]` tem `flex-basis: 100%`
(`gravura.css`). O desktop não muda (a faixa não dispara).

## Medidas (maquete com `gravura.css` + `ux.css` reais, cartão com avatar)

| tela | ⋯ na linha do nome | altura do cartão fechado | menu aberto: botões abaixo |
|---|---|---|---|
| 360×640 antes | não (sozinho, à esquerda) | 61 | sim |
| 360×640 depois | sim (à direita) | 40 | sim |
| 412×892 antes → depois | não → sim | 61 → 40 | sim |
| 1366×768 | sim = sim | 40 = 40 | igual |

## Checkpoint

- [x] Commit revisado e rebaseado sobre a main `f7333ffb` (sem conflito).
- [x] Gates: ruff, catraca, 79 testes focados (amigos, lobby responsivo, celular, textos), trava
  anti-IA no `ux.css` 0 → 0.
- [x] PR em rascunho aberto.
