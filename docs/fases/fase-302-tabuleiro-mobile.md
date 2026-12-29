# Fase 302 — Loja → Visuais: prévia do tabuleiro no celular

Relato do Erick (Android, 29/12 00:34): na aba Tabuleiro o dado não fica no centro do anel da mesa no celular
(no computador fica), e no tema claro o nome dos tabuleiros sai em negrito com sombra.

## Checkpoint

- [x] 1. Reproduzido na bancada (Playwright, servidor falso, `mesaQualidade=2d`), 6 tabuleiros, claro e escuro.
- [x] 2. Causa achada (abaixo).
- [x] 3. Correção na regra que causava o problema (2 regras apagadas, 1 seletor estreitado). Medido de novo: deslocamento 0 e sem sombra.
- [x] 4. Commit, push e PR em rascunho.
- [x] 5. Trava no CI: `checar-loja-visuais.mjs` passa a medir, nos cartões de tabuleiro, o dado no centro do anel (≤ 1,5 px)
  e o nome sem sombra. Com o CSS da base (f7333ffb) ele FALHA nas 3 réguas (25,2 / 20,3 / 6,5 px + sombra); no ramo, passa.
- [x] 6. Gates locais: `catraca.py` ok (sem regressão), 100 arquivos de teste de loja/cosméticos/visuais + `test_csp_estilo`:
  1278 passed. Sem Python tocado (ruff não se aplica). CI: ver PR #701.

## Medição (centro do dado − centro do anel, que mora em 50% 52% da mesa)

| Régua | Antes | Depois |
|---|---|---|
| 360×640 (claro e escuro) | +25,2 px (abaixo) | 0 |
| 412×892 (claro e escuro) | +20,3 px | 0 |
| 1366×768 (claro e escuro) | +6,5 px | 0 |

Nome do tabuleiro na grade, antes: `text-shadow: 0 1px 2px breu, 0 0 6px breu` sobre a etiqueta de papel
(tinta escura no claro, por isso parecia negrito com sombra). Depois: `none`, igual aos nomes das outras abas.

## Causa

1. O cartão 179 (#603) centraliza o dado com `margin-top: (52 − dado/2)·cqh` e `width: dado·cqh`, contando com a mesa
   sem recuo em cima. O cartão 74 (#619, depois) pôs em `loja-visuais.css`, com seletor de 2 ids (ganha sempre),
   `padding: 3rem 0 1.8rem` na mesa e `width: 4.4rem` no dado. Com o recuo, o `cqh` passa a medir só o miolo e o
   dado começa 3rem mais abaixo; com a largura fixa, a conta da metade do dado erra. O erro cresce quanto menor a
   caixa: 6,5 px no computador (passava), 20–25 px no celular.
   Correção: apagar as duas regras (e as variáveis `--visuais-mesa-*`, que só elas usavam). Valem as do 179.
   Efeito colateral: o dado da grade passa a ter 30% da altura da mesa (59 px em 360, 97 px no computador; antes 70 px fixos).
2. O nome do tabuleiro tem as classes `loja-cartao-nome loja-mesa-nome`. A etiqueta de papel do 74 troca cor e fundo,
   mas a sombra escura de `.loja-miniatura .loja-mesa-nome` (feita para o nome solto sobre a mesa) seguia valendo.
   Correção: essa regra passa a valer só na folha (`.loja-folha-mesa .loja-mesa-nome`), onde o nome continua solto
   sobre a mesa.

## Fora do escopo (pede decisão do Erick)

- Feltro da Taverna: não tem anel central; o círculo no canto é a marca de caneca desenhada em `30% 70%`
  (`static/mesa/mesa.css`), igual no computador e na mesa do jogo. Centralizá-la muda a arte do tabuleiro: fica para o Erick decidir.
