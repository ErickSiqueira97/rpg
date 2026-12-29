# Fase: cartão 169 (141-A9) — descoberta quebrada

Ordem do Erick (25/12/2026 18:36): "pode mandar tudo para correção". Branch `caju/cartao169-descoberta`, base
`origin/main` 6745ed43. Achados da jogada da Sol (auditoria 141, build ede6d432), telas T01/T03/T08/T16/T19.
Relatório completo: `cartao169-resultado.md` (fora do repositório); prints em `cartao169-prints/`.

## Checkpoint (fonte da verdade)

- [x] Item 3: missão derrotada fecha como derrota (servidor + lista de Aventuras), com testes que falham sem a correção.
- [x] Item 1: menu da conta com seta no cabeçalho; no tablet e no computador abre numa faixa que empurra as abas.
- [x] Item 2: as 6 abas do celular com nome (a Loja/T09 deixa de ser só ícone). T08, T16 fora da missão e T19 não
  existem neste build: nenhuma entrada criada (ver abaixo).
- [x] Prints antes/depois (360×640, 412×892, 1366×768).
- [x] Gates: ruff, catraca, JS 385/385, trava do Padrão (ux.css 0 → 0), testes novos, vizinhança pytest (48
  arquivos) 1126/1126.
- [ ] Publicação (push/PR) e reteste jogado do trio pós-merge: fora desta cadeira.

## Item 1 — menu da conta

Causa: o resumo do `<details id="menu-conta">` era só o avatar, que mostra o rosto do herói ativo (o mesmo do
botão do herói ao lado): nada dizia que ali abre um menu. A lista é `position: absolute` logo abaixo do avatar; no
computador, as abas do lobby ficam logo abaixo do cabeçalho e a lista caía por cima delas (medido: lista y 71–477,
abas y 80–130). No celular as abas são a barra de baixo e não eram cobertas.

Correção (`static/index.html`, `static/ux.css`, bloco "Cartão 169"): seta ao lado do avatar nas 3 réguas, que gira ao
abrir; acima de 40rem, no lobby, a lista vira uma faixa plana presa ao pé da barra, e a barra cresce
(`padding-bottom: var(--toque)`), então as abas descem em vez de serem cobertas; no celular a lista tem teto de altura
para nunca chegar à barra de baixo. Fora do lobby (mesa, duelo) o menu segue como era.

## Item 2 — entradas no lobby

| Tela | Existe? | Entrada a partir do lobby |
|---|---|---|
| T09 Loja | sim | aba "Loja" (1 toque) e chip de moedas (1 toque). No celular a aba era só um ícone de sacola: a regra da Fase 5 dos Rankings escondia o rótulo das abas não ativas porque 7 não cabiam em 360 px; hoje são 6 e cabem (medido: nenhum cortado). Agora as 6 mostram o nome. |
| T08 Livro-caixa | não | Não há vista de extrato no front (o servidor já tem `GET /api/carteira` com saldo e histórico). Quando nascer: aba "Livro-caixa" dentro da Loja, aberta também pelo chip de moedas (2 toques: chip → Livro-caixa). |
| T16 Diário | só dentro da aventura | O Diário é da aventura (painel da missão, botão "Diário" a 1 toque lá dentro). Um "Diário do herói" fora da missão não existe neste build. |
| T19 Torre | não | Motor no servidor, interface é o PR 11 da cadeia. Quando nascer: em Aventuras, ao lado das vistas (2 toques: Aventuras → Torre). |

Divergência nomeada: `scripts/ux/checar-rankings.mjs` (fora do CI) conferia "rótulo só na aba ativa"; passou a
conferir que as 6 abas mostram o nome, sem cortar.

## Item 3 — missão derrotada

Causa: a derrota já gravava `derrota = true` e `objetivoStatus = "falhou"` (`app/engine/acao_vida.py`) e devolvia a
vida cheia (regra: o herói volta à cidade inteiro). Mas a lista de Aventuras (`static/aventuras.js`) só fechava a
partida `concluida`; `falhou` virava "Em andamento" com Continuar. O progresso da preparação
(`/api/missoes/progresso`) e o mapa das campanhas (`/api/campanhas`) também contavam a perdida como aberta, e a morte
do perfil brutal só marcava `morto`, sem status.

Correção: `objective_status()` em `app/engine/world.py` (derrota/morte = `falhou`); `list_sagas` manda
`objetivoStatus` normalizado e `encerrada`; progresso e campanhas leem `encerrada`. Na lista, a partida solo fecha
se o status é de fim (`concluida`, `falhou`, `abandonada`) ou se o servidor diz `encerrada`: qualquer um dos dois
basta, porque o checador de Aventuras do CI simula a concluída trocando só o status. O selo diz "Derrota",
o botão vira "Rever" e a aventura volta a "Para jogar" (a derrota não conta como feita, como já era na mesa).
`tests/test_fase41_aventuras.py` fixava a linha com o defeito (aberta = não concluída) e agora confere a regra nova.

Testes: `tests/test_cartao169_derrota_fecha.py`, `tests/js/aventura-derrota.test.mjs` (falham sem a correção),
`tests/test_cartao169_descoberta.py` (itens 1 e 2).

## Checkpoint — retomada de 29/12 (a VM reiniciou no meio do merge)

- A sessão anterior parou com um merge da main (`f6b62e4`, #727) em andamento. Os dois conflitos,
  `static/ux.css` e `scripts/ux/checar-rankings.mjs`, já estavam resolvidos na árvore e só faltava o
  `git add`. O resto do índice era o próprio merge. Fechei esse merge (`8fb11990`) e trouxe a main
  `fdd2af96` (`b3a34cc1`).
- Com a Torre, o lobby tem 7 abas. O rótulo inativo agora usa `width: max-content; overflow: visible`:
  em 360 px "Aventuras" (55 px) passa um pouco da coluna (51 px) em vez de sair cortado. O checador de
  Rankings ganhou a conferência de que nenhum rótulo encosta no vizinho.
- `tests/test_cartao169_descoberta.py` confere as 7 abas e lê só o bloco do 169 no `ux.css`. Depois do
  merge, o bloco do cartão 191 ficou atrás dele, e o `rindex` caía nesse bloco.
