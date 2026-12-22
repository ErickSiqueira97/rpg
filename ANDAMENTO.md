# ANDAMENTO — falha intermitente do checar-aventuras.mjs no passo "abandonar"

Base: main 59c3473d. Sessão anterior (~54 min) perdeu tudo num restart; recomeçado do zero em 2026-12-22.

## Método
- Roteiro: /tmp/cav/repetir.sh (cópia em `scripts/ux/` NÃO — só em /tmp). Cada corrida: banco novo, servidor fake
  (`RPG_LLM_FAKE=1`) numa porta livre, `checar-aventuras.mjs`, log em /tmp/cav/N/.
- Registro por corrida abaixo.

## Corridas (antes da correção)
| # | resultado | falha |
|---|-----------|-------|
| 1 | verde (322 s, sozinha) | — |
| 2 | verde (396 s, 2 em paralelo) | — |
| 102 | verde (398 s, 2 em paralelo) | — |
| 3, 103 | interrompidas de propósito (troca para a cópia instrumentada) | — |
| 3 (diag) | verde (359 s) | — |
| 103 (diag) | TRAVADA > 7 min, morta à mão | fora do passo abandonar: parou depois de "1366x768 missão: fechar pelo ×" (bloco da animação, ~linha 285–290, `p.evaluate` sem prazo). Máquina com load 9 (outras sessões rodando checadores). Nota à parte, não é o alvo. |
| 4 (diag) | vermelha (404 s) | OUTRA intermitente, fora do alvo: "1366x768: o Livro dos Achados abre no rank tocado (undefined, 0 grupo)" |
| 104 (diag) | verde (429 s) | — |
| 5 (diag) | verde (383 s) | — |
| 105, 6, 106, 7, 107 (diag) | verdes (366–441 s) | — |

## Hipóteses
(nenhuma ainda)

Em curso: laços 2–6 (porta 8791) e 102–106 (porta 8792) em paralelo; resultado em /tmp/cav/resumo.txt.

## Texto da falha já registrado por outra frente (rpg-dialogo-fundo/docs/fases/fase-dialogo-fundo.md, 22/12)
"o cartão em andamento tem Abandonar à vista (undefined)" — ora 360×640, ora 1366×768, script morre no clique seguinte
(`pedir()` → `querySelector(...).click()` em null). Ou seja: `ver()` devolveu null = o cartão
`li[data-conteudo="farol-de-vespera"]` NÃO apareceu na vista Em andamento em até 15 s (o `abrir()` engole o timeout).

## Sonda focada (scripts/ux/_sonda-abandonar.mjs — temporária, NÃO commitar)
Repete só a abertura do passo (conta nova → herói → saga → abertura → página → irParaAventuras(null,"andamento") → espera o
cartão 15 s) e fotografa o estado da tela quando o cartão não chega.
- s1 (porta 8793, banco novo, em paralelo com 2 laços completos): **0 falhas em 30** (10 × 3 tamanhos). Isolado, não reproduz.
  → a falha depende de algo que só existe na corrida completa (estado do servidor/banco acumulado, carga, ou o que as seções
  anteriores fazem).

## Cópia instrumentada (scripts/ux/_checar-aventuras-diag.mjs — temporária, NÃO commitar)
Idêntica ao checador + quando `antes` vem null no passo abandonar: imprime `DIAG` (herói, aventurasCargas, vista, aria-busy,
aviso, ranks, lista, sagasLista, fichas/guilda, token) + a linha do tempo das respostas /api/ e captura DIAG-WxH.png.
Laços: 3–12 (porta 8791) e 103–112 (porta 8792), `CHECADOR=_checar-aventuras-diag.mjs /tmp/cav/repetir.sh A B PORTA`.
(A porta 8797 é de outra sessão: não usar.)

## Hipóteses em aberto (sem prova ainda)
- H1: `pronto()` nunca fica verdadeiro — `painelDe === chaveDoHeroi()` usa a guilda da ficha; se a ficha muda depois do
  /api/aventuras e nada chama `atualizar()`, a tela fica em "Abrindo as aventuras…" (aria-busy=true) para sempre.
- H2: uma das cargas (sagas/mesas/missoes/campanhas/progresso) não chega para o herói escolhido.
O DIAG separa as duas.

## Balanço parcial (banco novo por corrida)
Alvo "abandonar": 0 falhas em 12 corridas completas + 0 em 60 tentativas da sonda focada. Não reproduz com banco novo.
Próximo: laço C (`/tmp/cav/repetir-mesmo-banco.sh 201 215 8793`) — UM servidor e UM banco para todas as corridas, como o
CI (onde checar-ci, duelo e termo rodam antes no mesmo banco/servidor).

## ⚠ Incidente de ambiente (não é a falha-alvo)
`/tmp` é tmpfs de 512 MB e ENCHEU com as capturas (ENOSPC) por volta das corridas 9/109: 9–12, 109–112 e 202–215 são
INVÁLIDAS (servidor dando 500 no cadastro, node morrendo com ENOSPC). Válidas até ali: 1, 2, 102, 3, 104, 5, 105, 6, 106,
7, 107, 8, 108 verdes (13); 4 vermelha por OUTRA intermitente (Livro dos Achados); 103 travada; 201 (mesmo banco) verde.
**Alvo "abandonar": 0 em 14 corridas completas válidas + 0 em 60 da sonda.**
Pasta nova, no disco: `/home/hatch/cav-trab/` (roteiros, resumo.txt, antigas/ com as saídas guardadas). Corrida verde
apaga as próprias capturas. Laços: A 301–315 (8791), B 401–415 (8792), C 501–515 mesmo banco (8793), os três em paralelo.

## Evidência 1 — o mecanismo (sonda com API lenta, 22/12)
`LENTO=4000` (cada /api/ atrasada 0–4 s ao acaso, `scripts/ux/_sonda-abandonar.mjs`): **5 falhas em 6**, todas com a assinatura
exata do CI — `ver()` null porque o painel ainda está em espera: `aria-busy="true"`, aviso "Abrindo as aventuras…", ranks
"…", lista vazia, `aventurasCargas` sem `sagas`/`mesas`/`campanhas` (ou sem algumas), às vezes `#tela-aventuras` ainda
invisível (o lobby só aparece no fim do boot, `mostrarLobby()`).
Com `LENTO=1500`: 0 em 24. Sem atraso: 0 em 60.
Por quê: `abrirJogo()` (static/app.js ~1931) é uma cadeia SERIAL — /api/eu → /api/personagens → /api/missoes → cidade
(+técnicas) → /api/saude → /api/duelos (+ranqueada) → /api/sagas → /api/campanhas; o painel só sai da espera com
sagas+mesas+missoes+campanhas+progresso. O checador dá 1,5 s fixos depois do `goto` + 0,9 s + no máx. 15 s pelo cartão e
**engole o estouro** (`.catch(() => {})`), aí `ver()` → null → "(undefined)" e o `pedir()` morre no clique.
Ainda falta: provar que nas corridas REAIS a cauda do tempo de carga chega perto de 16 s (medir a distribuição).

## Corridas na pasta nova (/home/hatch/cav-trab), 3 laços em paralelo
| # | resultado | falha |
|---|-----------|-------|
| 401 | vermelha, morreu em 126 s | OUTRA: "412x892: o Livro dos Achados abre no rank tocado (undefined, 0 grupo)" e o script morre no `.close()` seguinte (linha ~218). Mesma família de sintoma (espera fixa), fora do alvo. |
| 301, 501 (mesmo banco), 402 | verdes (491–526 s) | — |

Medição do servidor (banco acumulado do laço C, conta nova): cada rota do boot responde em < 0,3 s; o vigia do laço
(`laço do servidor parado por`) acusou só 3 paradas de 1,2–2,5 s em todos os logs (máquina carregada).

## Evidência 2 — tempo real do passo (corridas 302–403, cópia instrumentada)
Nas corridas reais o cartão de Em andamento chega em **0,95–1,4 s** depois de `irParaAventuras` (0,9 s disso é espera fixa);
boot desde o `goto` 3,4–4,9 s. Longe dos ~16,4 s do limite → "lentidão a frio" NÃO explica o CI. (Hipótese H1/H2 da
lentidão: rebaixada.)

## Hipótese H4 (forte, a provar): teto de cadastro por IP
- O "abandonar" cria as ÚLTIMAS contas do checador (`usuario + "d" + w`, uma por tamanho). Se `/api/cadastro` responde 429
  (`muitos_cadastros`, app/seguranca.py LimiteCadastro, janela 3600 s, contado NO BANCO), `conta.token` = undefined, o
  `api()` engole o erro, a página abre deslogada, o cartão nunca chega → "(undefined)" e o `pedir()` morre no clique. Bate
  com o texto e com "ora 360, ora 1366" (depende de quantas contas sobraram no teto).
- O ci.yml (linha ~108) já conta: o teto do CI subiu de 50 para 100 porque o job encostou no limite. Todos os checadores do
  job criam contas no MESMO servidor/banco/IP.
- Localmente, a frente #396 rodou com a 8765 ocupada por servidor de OUTRO worktree (rpg-cura-396/RESUMO.md:75) — contas de
  outras sessões somam no mesmo teto.
Próximo: sequência fiel do CI num servidor só, contando POST /api/cadastro (200 × 429) por passo.

## H4 no CI: MORTA (sessão 3, 22/12 10:10)
Sequência fiel do CI já rodada (`/home/hatch/cav-trab/sequencia-ci.sh`, saída em `cav-trab/ci-1/contas.txt`), um servidor,
um banco, teto 100 como o ci.yml: o job inteiro faz **17 cadastros, 0 respostas 429** (telas 1, duelo +2, termo +3,
aventuras +6 → 12, saguão +4, heróis +1). O "abandonar" usa os cadastros 10–12 de 100. **No CI o teto não é a causa.**
(As outras FALHAs dessa corrida — telas "#lobby aparece", saguão, heróis — são de carga local, máquina com load alto.)

## H4' (nova, a provar): o teto de PRODUÇÃO (5) num servidor local montado pela receita do cabeçalho
O cabeçalho do checador manda subir `DATABASE_PATH=... RPG_LLM_FAKE=1 PORT=8765 python -m app.main` — SEM
`CADASTRO_MAX_POR_IP` → teto 5. O checador cria 6 contas: principal, b, c, d360, d412, d1366. Banco novo → a 6ª (d1366)
toma 429 → "1366 abandonar (undefined)". Banco/servidor reusado na mesma hora (ou servidor de outra sessão na 8765, como
a #396 achou) → o teto já está gasto e cai antes → "360". É o "ora 360, ora 1366". A nota da #396/diálogo-fundo é de
corrida LOCAL de controle, não do CI.
Prova: `TETO=5 repetir.sh 601 601 8791` (banco novo) — espera FALHA só em 1366 abandonar, determinística.

## H4' PROVADA (corrida 601, 22/12 ~10:20)
`TETO=5 repetir.sh 601 601 8791` (banco novo, checador da main): servidor respondeu **5 × 200 e 1 × 429** no
`POST /api/cadastro`; saída: `FALHA 1366x768 abandonar: o cartão em andamento tem Abandonar à vista (undefined; undefinedpx)`
e o script morre com `TypeError: Cannot read properties of null (reading 'click')` em `pedir()` — a assinatura registrada,
idêntica. 360 e 412 verdes (cadastros 4 e 5). Determinística com banco novo.

## Correção (commit 1)
`scripts/ux/checar-aventuras.mjs`:
1. Receita do cabeçalho com `CADASTRO_MAX_POR_IP=100` (o mesmo do ci.yml; padrão já usado por checar-pos-partida,
   checar-rankings, checar-saguao-link etc.). Regra de produção (`LimiteCadastro`, 5/h) intocada.
2. `cadastrar()`: todo cadastro do roteiro passa por ele; sem token → `FALHA semente: o servidor recusou o cadastro de X
   ({"codigo":"muitos_cadastros",...}) — suba o servidor com CADASTRO_MAX_POR_IP=100` e sai 1 na hora. Nunca mais um
   "(undefined)" disfarçado de defeito de tela.
Escolha: NÃO reduzi as contas (reusar uma conta nos 3 tamanhos do abandonar caberia em 4 < 5 só com banco novo; com
banco reusado na mesma hora quebraria igual) — o ambiente certo é o do CI, e o erro alto cobre o resto.
Próximo: controle negativo (TETO=5 → falha alta na semente) + ≥5 verdes com teto 100 (sequência fiel do CI incluída).

## Validação (depois da correção)
- 602 controle negativo (TETO=5, checador corrigido): `FALHA semente: o servidor recusou o cadastro de ...d1366
  ({"codigo":"muitos_cadastros",...})`, rc=1 — o mesmo estado agora se nomeia. ✔
- Laço A `repetir.sh 611 615 8791` (teto 100, banco novo, 2 laços em paralelo, load 3–5): **5/5 verdes** (365–419 s),
  18/18 asserções do abandonar OK em cada.
- Laço B `sequencia-ci.sh 2` e `3` (fiel ao CI, um servidor/banco): 25 cadastros, **0 × 429**; abandonar 18/18 OK nas duas.
  ci-2: aventuras, saguão-link e heróis-técnicas verdes. ci-3: aventuras com 1 falha de OUTRA família (abaixo), saguão-link
  com 1 falha ("link de sala fechada avisa e não entra"), heróis verde. checar-ci: "#lobby aparece" (375-light / 1280-dark)
  nas 3 sequências — local, fora do alvo.
- Outra família no mesmo checador (NÃO corrigida aqui, fica nomeada): espera fixa onde devia esperar a condição.
  (a) busca do rank: `p.fill` + 600 ms contra debounce de 200 ms + redesenho (static/aventuras.js:705) → ci-3, 1366, lista
  ainda sem filtrar; (b) "Livro dos Achados abre no rank tocado (undefined, 0 grupo)" — 6 vezes em ~25 corridas sob carga.
  Nada no jogo limpa a busca sozinho (só toque em rank/vista e abrirConteudo).
FECHADO: RESUMO.md + docs/fases/fase-checador-aventuras.md.
