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
- [ ] 5. Conferência jogada nas 3 réguas (360×640, 412×892, 1366×768), prints fora do tmpfs
- [ ] 6. PR draft, CI do head, resultado em `conta3-323-resultado.md`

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

(preencher)
