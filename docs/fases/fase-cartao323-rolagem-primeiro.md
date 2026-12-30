# Fase: cartão 323 — a rolagem resolve primeiro na tela

Origem: playtest geral do Quati (fatia A–S, 29/12), D6. "As Provas dos Novatos", mesa em grupo, rodadas 6 e 7:
Severino 27→18 e o herói 13→8→0 apareceram antes de o dado rolar.

Branch `caju/cartao323-rolagem-primeiro`, base `main` `52c2222a`. Conta 3.

## Checkpoint (fonte da verdade)

- [x] 1. Causa raiz localizada (leitura de código; prova no teste do passo 3)
- [x] 2. Correção em `static/grupo.js` (commit `1fb8ab41`; `grupo.js?v=38`)
- [x] 3. Teste automatizado da ordem (`tests/js/cartao323-rolagem-primeiro.test.mjs`): roda o `renderizar`/`encenar`
  reais com o dado segurado. Branch 3/3; com o `grupo.js` da main (`GRUPO_JS=`) 2/3 vermelhos: "Severino 18/30 PV"
  com o seu dado na espera do Lançar e "Vida 0/20" antes do dado da rodada 7.
- [x] 4. Gates: JS 555/555; pytest da vizinhança (43 arquivos que citam `grupo.js`) 272/272; ruff; catraca; trava anti-IA (nada coberto mudou). Pins atualizados sem afrouxar: `grupo.js?v=38` exato e a assinatura nova do `encenar` em `test_grupo.py`.
- [x] 5. Conferência jogada nas 3 réguas, A/B com o `grupo.js` da main servido no lugar (servidor local, árbitro falso,
  2 contas, rodada com dano no inimigo e no herói). Amostrador a cada 50 ms e a cada mudança do DOM, do Pronto ao Lançar:
  - main: "Vida 0" (360 e 1366) e "Guardião do Farol de Véspera 4/14 PV" (412 e 1366) na tela com o dado ainda na espera.
  - branch: só a Vida e o PV de antes (360: 7, inimigo 14; 412: 7, 14; 1366: 7, 14) até o lance; depois do dado a tela
    alcança o servidor (Vida 1/0/3, inimigo 6/9). Sem erro de JS.
  - Prints, amostras e relatórios em `~/workspace/orquestracao-claude/tmp-323/telas/` (`main-*`, `branch-*`, `branch1366-*`).
- [~] 6. Branch empurrada; conector do PR travou (2×) → op `pr-cartao323-rolagem-primeiro-conta3` na fila de publicação (DRAFT). CI só roda com o PR aberto. Resultado em `conta3-323-resultado.md`. Sem merge.

## Causa raiz

O servidor está certo: `app/grupo_narracao.py` grava `world_json`, `rolagens_json` e a mensagem do narrador no
mesmo commit, e o polling durante a narração ainda lê o mundo de antes. O defeito é do cliente:
`static/grupo.js`, `renderizar(d)`, pinta na hora tudo o que tem PV com o estado de DEPOIS da rodada (o HUD da
missão, o medidor de Vida, os cartões dos heróis, os cartões dos inimigos de `rpgDesenharCombate`, a lista de
inimigos por frente, o topo). Só a cena do narrador esperava a fila do dado (`encenar`, `p.hidden = true`).
As linhas de sistema da mesma rodada (derrota, fim da noite, recompensa) e o painel do fim também apareciam antes.

A missão solo não tem o defeito: o evento `dados` do SSE é aguardado antes do `done`, que é quem pinta o PV.

## Correção (plano)

Enquanto há rolagem na fila (ou chegando nesta resposta), a mesa desenha uma "vista" em que o que mostra o
resultado vem da última resposta já à vista: `meuMundo`, `meuTopo`, `inimigosPorFrente`, vida dos heróis, `estado`,
`resultado`, `ato` e `ligaPendente`. As linhas de sistema da rodada ficam escondidas com a cena. No fim da fila a
mesa se redesenha com o estado atual. O resultado calculado pelo servidor não muda.

## Divergências / sobreposições

- A prova jogada usa o Farol de Véspera, não "As Provas dos Novatos": a campanha pede rank E e as contas novas do
  servidor local não têm. O caminho do cliente é o mesmo (`renderizar`/`encenar`); o cenário do Severino (rodadas 6 e 7)
  está no teste automatizado.
- Sem herói de pé (Vida 0), a faixa do alvo some depois do dado também na main: não é desta frente.
- Cartão 320 (dado só pelo botão): não tocado; esta frente só muda a hora em que o PV aparece.
