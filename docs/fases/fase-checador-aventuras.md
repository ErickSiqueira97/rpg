# Fase — a falha intermitente do `checar-aventuras.mjs` no passo "abandonar"

Worktree `rpg-checador-aventuras`, base main `59c3473`. Diário completo das corridas: `ANDAMENTO.md` e `RESUMO.md` (raiz do worktree).

## Sintoma

`FALHA <tamanho> abandonar: o cartão em andamento tem Abandonar à vista (undefined)`, ora em 360×640, ora em 1366×768, e o
script morre no clique seguinte (`pedir()` → `TypeError: Cannot read properties of null (reading 'click')`).

## Causa (provada)

O teto de cadastros por IP (`LimiteCadastro`, `app/seguranca.py`: 5 por hora em produção, contado no banco). O roteiro cria
6 contas — a principal, `b`, `c` e uma por tamanho no "abandonar" (`d360`, `d412`, `d1366`) — e a receita do cabeçalho
subia o servidor **sem** `CADASTRO_MAX_POR_IP`. A 6ª conta toma `429 muitos_cadastros`, o `api()` engole o erro, a página
abre sem token (deslogada), o cartão nunca chega e o `ver()` devolve `null`. Banco novo → cai em 1366; banco ou servidor
reusado na mesma hora (inclusive servidor de outra sessão na 8765) → o teto já está gasto e cai em 360.

Prova: corrida 601 com o teto de produção e banco novo — 5 cadastros 200 e 1 × 429; a saída é a assinatura registrada,
idêntica, de forma determinística.

No CI o teto é 100 (`ci.yml`) e a sequência fiel do job inteiro (um servidor, um banco) faz só 17 cadastros, sem nenhum
429. As ocorrências registradas eram de corridas locais pela receita do cabeçalho.

Hipóteses descartadas com medição: lentidão a frio (o cartão chega 0,95–1,4 s depois de `irParaAventuras`, contra um limite
de ~16,4 s) e estado herdado do banco (laço no mesmo banco, sem a falha).

## Correção

Só no checador; a regra de segurança do jogo fica como está.

1. Receita do cabeçalho com `CADASTRO_MAX_POR_IP=100`, igual ao `ci.yml` e aos irmãos (`checar-pos-partida`,
   `checar-rankings`, `checar-saguao-link`…).
2. `cadastrar()`: todo cadastro do roteiro passa por ele. Se vier sem token, sai na hora com
   `FALHA semente: o servidor recusou o cadastro de X ({"codigo":"muitos_cadastros",…}) — suba o servidor com
   CADASTRO_MAX_POR_IP=100`. O estado que antes virava um "(undefined)" de tela agora diz o motivo.

## Checkpoint

- [x] H4 no CI medida e descartada (17 cadastros, 0 × 429 com teto 100)
- [x] H4' (teto 5 na receita local) reproduzida: corrida 601
- [x] Correção commitada (`d738d77`)
- [x] Controle negativo (corrida 602, teto 5): falha alta na semente, com o motivo
- [x] ≥5 corridas verdes com teto 100: 611–615, 5/5 (18/18 asserções do abandonar em cada)
- [x] Sequência fiel do CI, 2 vezes (25 cadastros, 0 × 429): abandonar 18/18 nas duas; vizinhos (saguão-link,
      heróis-técnicas) verdes na primeira

## Fica para outra frente

Esperas fixas no mesmo checador que deviam esperar a condição: a busca do rank (`fill` + 600 ms contra o debounce de
200 ms) e o "Livro dos Achados abre no rank tocado (undefined, 0 grupo)", ambos só sob carga. Fora do escopo desta
correção; registrados no `RESUMO.md`.
