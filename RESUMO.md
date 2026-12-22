# RESUMO — a falha intermitente do `checar-aventuras.mjs` no passo "abandonar"

Base main `59c3473`. Commits: `d738d77` (correção) e o commit de fechamento (docs). Sem push e sem PR.

## Antes

- Com a receita do cabeçalho corrigida para teto 100 (como as sessões anteriores rodavam): 0 falhas do "abandonar" em
  14 corridas completas + 60 tentativas da sonda focada. Não reproduzia.
- Com a receita **original** do cabeçalho (sem `CADASTRO_MAX_POR_IP`, ou seja, teto 5) e banco novo: **1 falha em 1
  corrida, determinística** (corrida 601) — `FALHA 1366x768 abandonar: o cartão em andamento tem Abandonar à vista
  (undefined; undefinedpx)` e, logo depois, `TypeError: Cannot read properties of null (reading 'click')` em `pedir()`.
  É a assinatura registrada, idêntica.

## Causa provada

`LimiteCadastro` (`app/seguranca.py`) aceita 5 contas por hora por IP em produção e conta no banco. O checador cria 6:
a principal, `b`, `c`, `d360`, `d412` e `d1366`. No servidor da corrida 601 houve 5 cadastros com 200 e 1 com
`429 muitos_cadastros`, justamente o `d1366`. O `api()` do checador engole o erro, o contexto abre com o token
`undefined`, a página carrega deslogada, o cartão nunca aparece, `ver()` devolve `null` e o `pedir()` morre no clique.

- "Ora 360, ora 1366": com banco novo, cai a 6ª conta (1366). Com banco ou servidor reusados na mesma hora, o teto já está
  gasto e cai antes (360). Também cai antes num servidor de outra sessão na 8765, que a frente #396 encontrou.
- **No CI isto não acontece**: o `ci.yml` sobe o servidor com teto 100, e a sequência fiel do job (um servidor, um banco)
  faz 17 a 25 cadastros, com 0 respostas 429. As ocorrências registradas vinham de corridas locais de controle.
- Hipóteses descartadas com medição: lentidão a frio (o cartão chega 0,95–1,4 s depois de `irParaAventuras`, contra um
  limite de ~16,4 s) e estado herdado do banco (laço no mesmo banco, sem a falha).

## Correção, e por que é a certa

Só no checador. A regra de segurança do jogo está certa e ficou intocada.

1. A receita do cabeçalho passa a subir o servidor com `CADASTRO_MAX_POR_IP=100`, igual ao `ci.yml`. É o padrão que os
   irmãos já seguem (`checar-pos-partida`, `checar-rankings`, `checar-saguao-link`, `checar-sala-fecha`…).
2. `cadastrar()`: todo cadastro do roteiro passa por ele. Se vier sem token, o roteiro para na hora com
   `FALHA semente: o servidor recusou o cadastro de X ({"codigo":"muitos_cadastros",...}) — suba o servidor com
   CADASTRO_MAX_POR_IP=100, como o ci.yml`. É a espera pela condição certa: o passo depende de a conta existir, e agora
   confere isso em vez de deixar o defeito virar um "(undefined)" de tela.

Nenhuma asserção foi removida nem afrouxada. Não diminuí o número de contas: reusar uma conta nos 3 tamanhos caberia no
teto 5 só com banco novo e quebraria igual com banco reusado.

## Depois

- Controle negativo (corrida 602, teto 5): falha alta na semente, com o motivo do servidor. ✔
- Teto 100, banco novo, 611 a 615: **5/5 verdes**, com 18/18 asserções do "abandonar" em cada (2 laços em paralelo,
  load 3–5).
- Sequência fiel do CI, 2 vezes (ci-2 e ci-3): "abandonar" 18/18 nas duas, 25 cadastros e 0 × 429. Na ci-2 os vizinhos
  (`checar-saguao-link` e `checar-herois-tecnicas`) ficaram verdes. Na ci-3 o `checar-herois-tecnicas` passou e o
  `checar-saguao-link` teve 1 falha ("link de sala fechada avisa e não entra").
- `node --check scripts/ux/checar-aventuras.mjs`: ok. Nenhum `.py` foi tocado, então a catraca não precisou rodar.

## Fica nomeado (outras famílias, fora desta correção)

- No mesmo checador, esperas fixas onde devia haver espera pela condição. Só aparecem com a máquina carregada:
  - busca do rank: `p.fill` + 600 ms contra o debounce de 200 ms + redesenho (`static/aventuras.js:705`). Falhou 1× (ci-3,
    1366, lista ainda sem filtrar);
  - "o Livro dos Achados abre no rank tocado (undefined, 0 grupo)": ~6× em ~25 corridas sob carga (sessões anteriores).
- `checar-ci` local: "#lobby aparece" (375-light / 1280-dark) nas 3 sequências fiéis; `checar-saguao-link`: "link de sala
  fechada" 1× (ci-3). Não investigados.
- Muitos outros cabeçalhos de `scripts/ux/checar-*.mjs` ainda trazem a receita sem o teto. Os que criam mais de 5 contas
  vão tropeçar do mesmo jeito localmente.

## Fora do commit

`scripts/ux/_checar-aventuras-diag.mjs` e `scripts/ux/_sonda-abandonar.mjs` (sondas). Roteiros e saídas das corridas em
`/home/hatch/cav-trab/` (`repetir.sh`, `sequencia-ci.sh`, `resumo.txt`, `601/`, `602/`, `ci-N/`).
