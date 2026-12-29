# Torre Infinita — a seção da Torre nos Rankings (PR-B, fecha o cartão 215)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-rankings`, a partir da main
`d3ff9418`, worktree `torre-rankings-wt`. Conta 2. Brief: `prompt-conta2-torre-interface.md` (Caju, 27/12). O PR-A
(entrada na Guilda e subida solo) é o #655; este PR não depende dele: só lê `app/torre_ranking.py`, que já está na main.

## O defeito (cartão 215)

`app/torre_ranking.py` (PR 10, #611) monta os quadros da Torre, mas não tem consumidor: a tela de Rankings não tem a
seção da Torre (FAIL do 215, confirmado pelo trio QA).

## O que este PR faz

1. `app/rankings.py`: a Torre entra no catálogo do painel (`/api/rankings/temporada`) como a lista `torre` («Torre
   Infinita», aba «Torre»), e `GET /api/rankings/torre` devolve o quadro **Solo** da temporada corrente
   (`torre_ranking.quadro`) no formato das outras listas: posição, conta, herói, andar, turnos e a Via/classe e o
   nível da ficha atual (como o módulo já monta). A ordem é a do módulo (andar → turnos → data).
2. `static/rankings.js`: a aba nasce do catálogo (cartão 168); a linha mostra «Nº andar» e, embaixo do nome, o
   herói · Via · nível. A Torre não tem recortes (Mundo, Guilda, Amigos): a fileira não aparece nela.

## Divergências (nomeadas)

- **`CATALOGO` × `RANKINGS`**: a regra do cartão 168 (o catálogo é a única fonte das abas) continua; o catálogo agora
  é `RANKINGS + ("torre",)`. `RANKINGS` segue sendo as pontuações por conta, que viram placas do perfil público; a
  Torre é recorde por herói e não vira placa (as posições do perfil não mudam).
- **Só o quadro Solo**: o grupo da Torre está fora desta frente (o quadro Grupo entra com a frente do grupo).
- **Sua linha fora do topo**: o quadro lista até 100; a «Sua linha» presa no pé aparece quando um herói da conta está
  no topo 100 e fora da vista. Fora do topo 100 ela não aparece (o quadro Solo é por herói, não por conta).

## Andamento

- [x] Leitura do `torre_ranking.py`, do `rankings.py`/`rankings.js` e do teste do catálogo (cartão 168).
- [x] Servidor + testes: `tests/test_rankings_torre.py` (ordem, conta/herói/nível, minha linha, sem recortes, antes da
  liga vazia); vizinhança Rankings/Torre/Liga/UX 154 ok; JS 491/491 (`valorDaLinha("torre")`).
- [x] Tela + provas em 360×640, 412×892 e 1366×768: `scripts/ux/checar-rankings-torre.mjs` 33/33 OK; prints em
  `~/workspace/orquestracao-claude/provas-cartao215-torre/pr-b/`. O `checar-rankings.mjs` da casa (agora com 7 abas de
  ranking e o nº de abas do lobby seguindo a aba Torre) fechou em "Tudo certo" (189 OK) em duas rodadas; uma 1ª
  rodada teve 1 falha que não se repetiu (intermitente, não registrada a linha).
- [x] Simetria das abas: no computador as 7 numa linha; no celular (3 colunas) a Torre ocupa a 3ª linha inteira.
- [x] Peso da 1ª tela: nada muda (`index.html` intocado; `rankings.js`/`rankings.css` são sob demanda); `test_peso_do_front` verde.
- [x] Retomada 28/12: rebase sobre a main `2c489ad2` (#653) sem conflito. `ruff` ok, `catraca.py` ok, pytest
  Rankings/Torre/peso/CSP 191 ok (100 pulados = Postgres, rodam no CI), JS 529/529, `checar-rankings-torre.mjs`
  33/33 e `checar-rankings.mjs` "Tudo certo" nos três tamanhos. Segue draft.

## Testes que mudaram (sem enfraquecer: a lista exata continua exata)

- `tests/test_rankings_catalogo_abas.py`: o catálogo confere `CATALOGO` (= `RANKINGS` + `torre`); as posições do perfil
  seguem conferindo `RANKINGS`.
- `tests/test_rankings_api.py`: a lista do catálogo ganha `torre` no fim.
