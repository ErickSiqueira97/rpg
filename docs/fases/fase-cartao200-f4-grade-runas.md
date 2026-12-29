# Cartão 200 · F4: grade de Runas alinhada e plana (R5, R6, R16, R17 do mapa da varredura, cartão 272)

**Conta 3** · base `896c1a2a` · branch `caju/cartao200-f4-grade-runas` · 26/12/2026 · arquivo: `static/gravura.css`

## Checkpoint

- [x] Documento da fase.
- [x] **R5** cartões da mesma linha com a mesma altura (`align-items: stretch`) e o preço no pé (`margin-top: auto`).
  Escolhi não usar `grid-auto-rows: 1fr`: igualaria todas as linhas pelo cartão mais alto da aba inteira.
- [x] **R6** regra 10: o cartão não tem borda (o anel da medalha é a folha; a seleção continua no anel carmim),
  o selo do conjunto vira texto, o detalhe perde a caixa (filete à esquerda) e a comparação tem filete em cima.
  Tudo escopado em `.loja-runas` / `.loja-selo-conjunto`: a Mochila não muda.
- [x] **R16** busca com `max-width: 24rem`; busca, "Mais filtros" e ordem juntos à esquerda.
- [x] **R17** fora do celular os tipos quebram em linhas (2 em 1366), sem rolagem escondida nem degradê; no celular
  fica o trilho que rola, com o degradê da borda direita.
- [x] Medidas antes/depois (`cartao200-ferr/medir-f4.js`) e prints nas 3 réguas, com e sem detalhe aberto:
  `cartao200-tmp/f4-antes/`, `f4-depois/`.
- [x] 296 testes (29 arquivos que leem o `gravura.css` + `test_loja_tela` + peso); `checar-loja-respiro` 83 OK,
  `checar-loja-nav` 281 OK; trava anti-IA `gravura.css` 1 → 1; primeira tela 245 432 B (folga 328 B).

## Medidas (1366×768, Equipamentos)

| | Antes | Depois |
|---|---|---|
| Alturas na 1ª linha | 112, 136, 153 px | 151 px (todas) |
| Topo do preço na 1ª linha | 507, 533, 550 | 585 (todos) |
| Caixa dentro de caixa (fora da arte da medalha) | 2 no cartão + 6 no detalhe | 0 |
| Busca | 23 → 1230 px | 23 → 407 px |
| Tipos | 1 linha que rola, cortada | 2 linhas, todos à vista |

## Divergência nomeada

- R17 no celular: o mapa pedia "seta ou sombra visível". Ficou o degradê que já existia na borda direita do
  trilho (que já indica a continuação); não acrescentei seta.
- O hover do cartão no computador é um filete passageiro (`box-shadow` 1px `--filete`): um fundo tingido pedia cor
  fora de token (a trava barrou `color-mix` em `background-color`).

## Rebase sobre a main 50535759 (26/12, Conta 3)

- [x] `static/gravura.css` juntou sem conflito com a F1 (#623); o diff da F4 contra a main ficou igual ao original.
- [x] Conflito só em `docs/mapa-do-que-falta.md` (linha da F1 no mesmo ponto): união; a linha da F4 cita o PR #626.
- [x] Python que lê `gravura.css`/seletores da grade (31 arquivos) 296/296; JS 473/473; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: publicado por SSH em 26/12 depois da reinicialização da VM; o resultado fica na op
  de merge da fila.

## Segundo rebase, sobre a main 9d8d3803 (26/12, Conta 3)

- [x] Com o #625 (F2) e o #632 (273) na main, o PR voltou a conflitar só em `docs/mapa-do-que-falta.md` (cada fase
  da Loja põe a sua linha logo abaixo da F2). União; o código juntou sem conflito.
- [x] Python que lê a Loja/`ux.css`/`gravura.css` (93 arquivos) 1234/1234; JS 478/478; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: resultado na op de merge da fila.
