# Fase: Árvore sem Via (#464) sobre a main nova + a Árvore abre centrada no herói

Branch `caju/464-atualizado` (worktree `rpg-464-centro`), conta 2. Sem push e sem PR novo: a mesa publica por cima
do PR #464. Pedidos do Erick de 23/12: 17:29 (centrar), 17:35 (desenho da abertura) e 17:44 (emblema clicável).

## Checkpoint

| Passo | Estado | Commit |
|---|---|---|
| 1. Head do #464 trazido (`pr-464` = `2e9163ae`) e rebaseado na main `8c315458` | feito | `b22119bf` |
| 2. Vista inicial centrada no herói (causa e correção) | feito | `54a20a67` |
| 3. Checador responsivo: mede a foto no meio; "toque fora" com folga | feito | `1dbd2e9e` |
| 4. Servidor: teia respira mais (ESPACO 108, 1º anel 300); textos das Vias e reserva no estado | feito | `9e404125` |
| 5. Nome sob todos os emblemas, ramo da Via acesa, emblema clicável com painel da Via | feito | `5fe9fdc6` |
| 6. Teste novo `checar-arvore-centro.mjs`; `checar-arvore.mjs` conta 11 selos | feito | `5f901f8f` |
| 7. Provas (pytest, ruff, catraca, JS, 5 checadores) e RESUMO.md | feito | este commit |

O detalhe (conflitos, causa, decisões e provas) está no `RESUMO.md` da raiz do worktree.

## Divergências do plano (para o corpo do PR #464)

- **Qualquer Via ganhou selo no anel** (desenhado, sem emblema ilustrado, que não existe). Antes ela só tinha o
  rótulo na ponta do setor. O pedido inclui o nome e o painel dela, então agora são 11 selos.
- **Os selos saíram do meio exato do setor**: ficam num anel de passo igual, girado para o mais perto possível dos
  meios dos setores. Os setores estreitos (Engenho, Culinária, Energia) deixavam os selos colados, e o nome embaixo
  de um batia no vizinho.
- **Os nomes das Vias têm o tamanho da tela** (10,5 px divididos pelo zoom). Antes eram 12 unidades de mundo, cerca
  de 7 px na vista inicial do celular.
- **Espaçamento**: `ESPACO` foi de 100 para 108 e o primeiro anel de 250 para 300. Com 360 a foto e os emblemas
  ficavam pequenos demais na vista inicial. O commit `9e404125` ainda fala em 112/360; o valor final é o do `5fe9fdc6`.
- **O anel dos dons** foi de 110 para 100, para ficar longe dos nomes das Vias de cima.
- **Corpo do PR #464 não lido**: o `gh` está sem login e a ferramenta do GitHub foi negada. Se ele listar ajustes
  além de (a) padding-inline e z-index da faixa e (b) "Bloqueada", a mesa precisa aplicá-los.
