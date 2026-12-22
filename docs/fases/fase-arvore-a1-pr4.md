# Árvore de Habilidades — Lote A1, PR4: a TELA (teia) + selo por técnica + painel de uso na missão (+ PR4b: respec)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/arvore-a1-pr4-tela`, base `main` `02966a1`
(PR1 #352, PR2 #359 e PR3 #363 mergeados). Conta 3. Referências: `brief-lote-a1.md` (§3.6, §7, §8, adendo "a Árvore
é o painel de uso na missão", "Referência visual"), `docs/fases/fase-arvore-a1-pr3.md`, protótipo aprovado pelo Erick
em 21/12 20:47 (`ts-spaces/arvore-de-habilidades-prototipo`). Aceite do Erick: **lapidar o design e o espaçamento
entre os ícones** + **ícone por técnica** ("lembrando que tem os ícones", 21/12 20:57).

**Decisão de doc:** o PR4b (respec mínimo, branch `caju/arvore-a1-pr4b-respec`, empilhada) ganha a sua própria
seção no fim DESTE documento (um doc só para a sequência PR4a→PR4b; o PR4b atualiza a seção dele no próprio PR).

Tudo atrás de `FEATURE_ARVORE` / `settings.feature_arvore`. Flag desligada = respostas e telas de hoje, byte a byte.

## Plano (PR4a)

1. [x] Doc da fase (este arquivo) + PR aberto antes de codar.
2. [x] Motor sem regra nova: `_barrado_pelo_caminho` partido em três conferências (caminho, atributo, camada) para a
   carta itemizar o que falta — mesmo texto, mesma ordem (PR3 segue verde).
3. [x] Selos por técnica: `app/arvore_selos.py` (gerador) → `app/arvore_selos.json` (mapa versionado id → família,
   forma, detalhe, moldura) + `scripts/gerar_selos.py --conferir`; testes de cobertura (todo id de
   `arvore_nos.json`) e unicidade (nenhum id com a especificação completa de outro).
4. [x] Estado da teia: `app/arvore_tela.py` — posições calculadas (tronco × galho × camada, espaçamento mínimo
   garantido e testado), estado por nó (aceso / herança / caminho de herança / suspenso / disponível / travado com
   motivo e o que falta itemizado), saldo, pontos, PE, progresso por tronco, Mestres por portão, caminho até um alvo.
5. [x] Rotas (`app/rotas_arvore.py`): `GET /api/personagens/{id}/arvore[?alvo=]`, `POST …/arvore/aprender`
   (`aprender_no` pela `store.spend_runas_on_character`), `POST …/arvore/mestre` (`concluir_mestre`). Flag
   desligada: rotas não registradas. `/api/saude` ganha `arvore: true` só com a flag ligada.
6. [x] Tela do hub: aba Técnicas → teia (`static/arvore.js` + `static/arvore.css`, módulo baixado só ao abrir a aba).
   Pan, pinça, busca, filtro por Via e galho, carta da técnica, "Acender o caminho", Aprender sem reload,
   cabeçalho (saldo, PE, progresso por tronco), A14 (caminho tracejado, sem gravura), selo de herança, suspensão.
7. [x] Painel de uso na missão: a aba Técnicas da partida abre a MESMA teia em modo uso (aceso → Usar, custo de PE).
8. [x] Testes pytest focados + vizinhança; `ruff check`; `python scripts/catraca.py`.
9. [x] `scripts/ux/checar-arvore.mjs` (360×640, 412×892, 1366×768) + prints em
   `~/workspace/orquestracao-claude/prints-arvore-pr4/`.
10. [x] Corpo do PR, push, fila, checkpoint final.

## Checkpoint

- 22/12 — passo 1: doc + PR **#367** aberto (`35c8a62`).
- 22/12 — passos 2–5 (backend): `falta_ponto/falta_caminho/falta_atributo/falta_camada` no motor (mesmo texto e ordem;
  PR1–PR3 131/131); `app/arvore_selos.py` + `app/arvore_selos.json` (209 selos, 25 famílias, maior família 21 < 48
  combinações forma × detalhe: nem o miolo se repete); `app/arvore_tela.py` (layout: distância mínima 100,3 unidades
  entre centros, mundo de raio 1.792, portões C2/C4/C5 em anel livre); `app/rotas_arvore.py` (estado, aprender,
  mestre). Flag desligada: as rotas **não são registradas** (resposta idêntica à de rota inexistente) e `/api/saude`
  não ganha campo. `tests/test_arvore_tela.py` 24/24; ruff limpo; catraca 0.
- 22/12 — passos 6, 7 e 9 (front): `static/arvore.js` (módulo ES baixado só ao abrir a aba; teia SVG, selos pela
  mesma função na teia e na carta, câmera por pointer events, busca, filtros, carta, Acender o caminho, Aprender e
  Concluir Mestre sem recarregar, modo uso) + `static/arvore.css` (só tokens da paleta; container query, então a
  coluna estreita da missão usa o layout do celular). `static/app.js`: `ligarArvore`/`montarArvoreHub` (só rodam com
  `/api/saude` dizendo `arvore: true`); `static/tela-jogo.js`: `desenharTecnicas` desvia para a teia em modo uso com a
  flag. `scripts/ux/semear_arvore.py` + `scripts/ux/checar-arvore.mjs`: **verde nas 3 resoluções**.
- 22/12 — passo 8 (verificação, placar):
  - Árvore PR1–PR4: **155/155** (`test_arvore*`, incluindo `test_arvore_tela.py` 24/24).
  - Vizinhança (234 arquivos, flag desligada, `-n 6`): **4.270 verdes, 25 pulados, 0 falhas**. Uma falha de
    `test_seguranca_conta` vinha de um `data/rpg.sqlite` meio migrado, que sobrou do disco cheio no meu worktree (é
    ignorado pelo git). Apagado esse arquivo, 13/13; nenhum teste foi tocado.
  - `ruff check .`: limpo. `python scripts/catraca.py`: exit 0 (54 funções acima de 12, mypy 0, nenhum teto subiu).
  - Primeira tela: **227,0 KB** gzip (teto 240). `app.js` +524 B; `arvore.js` ~10,9 KB e `arvore.css` ~3 KB só baixam
    ao abrir a aba.
  - `checar-arvore.mjs` (flag ligada, 3 resoluções): **87/87 OK**. 15 prints em `prints-arvore-pr4/` (teia, carta,
    caminho, missão e carta na missão, em cada resolução).
  - Flag desligada: `checar-herois-tecnicas.mjs` **55 OK**; `/api/saude` sem o campo `arvore`; payload de `/tecnicas`
    sem campo novo (teste).
- 22/12 — passo 10: push, corpo do PR atualizado e op na fila (`merge-367-arvore-a1-pr4`).

## Divergências (nomear no corpo do PR)

- **`POST …/arvore/mestre` é uma rota a mais** que o prompt não lista: expõe `concluir_mestre()` (existe desde o PR3).
  Sem ela, o 1º Mestre só se conclui cruzando para C2 — e o marcial preso no C1 nunca destravaria o dip (A12).
- **Flag desligada = rotas não registradas** (em vez de 404 próprio): a resposta é byte a byte a de qualquer rota
  inexistente. `/api/saude` só ganha `arvore: true` com a flag ligada (é como o front sabe que abre a teia).
- **Ficha sem `arvore` (todo herói de hoje):** a teia abre só para leitura, com o motivo do motor ("Esta ficha ainda
  não tem Árvore.") em cada nó. Nenhuma ficha ganha Árvore neste PR: a migração real é o PR6 e o herói novo
  nascendo com `arvore_nova()` (A16) não foi atribuído a este PR. O checador semeia o herói com Árvore direto no banco.
- **O botão "Habilidades" da missão é a aba/folha "Técnicas"** (não existe botão chamado Habilidades na tela de jogo):
  foi ela que virou a teia em modo uso, na missão solo, na campanha em grupo e no duelo (todos passam por
  `tela-jogo.desenharTecnicas`).
- **Motor ainda resolve só o que está no deck (`techniques.deck()`), não "tudo que está aceso".** O prompt supõe que o
  motor já lê `aprendidas()`; ele lê `deck()` (filtrado por `aprendidas()`), em `acao_fontes`, `intencao`, `resolve` e
  `reacoes`. Com a flag ligada, um nó aceso fora do deck aparece com "Usar" e escreve o texto, mas o motor só o
  resolve depois do A18 (motor sem deck, PR5). Não mexi no motor (o prompt proíbe regra nova além do respec).
- **Teia na primeira tela? Não:** `arvore.js`/`arvore.css` só baixam ao abrir a aba (o checador confere). O que sobe
  na primeira tela são as poucas linhas de gancho em `app.js` e `tela-jogo.js` (este nem é da primeira tela).
- **`renderizarTecnicas` ganhou uma linha de guarda no topo** (com a flag ligada, redesenha a teia em vez da lista);
  com a flag desligada o corpo dela é o mesmo e roda igual.
- **Checador fora do CI:** `checar-arvore.mjs` precisa de um servidor com `FEATURE_ARVORE=1`; o CI sobe o servidor com
  a flag desligada (o jogo de hoje). Rodado localmente; ligar no CI = um passo com outro servidor (fica pro PR5/PR6).
- **PE atual = PE máximo fora da missão** (a ficha não guarda o PE corrente; ele vive no mundo da partida). No modo
  uso, a tela mostra o PE da partida, que o painel já recebe do mundo.

## PR4b — respec mínimo (seção do PR empilhado)

Branch `caju/arvore-a1-pr4b-respec` (worktree `rpg-arvore-pr4b`), empilhada sobre `caju/arvore-a1-pr4-tela`
(`7e7246b`). O PR4b tem base = a branch do PR4a e só deve ser mergeado depois dele.

### Plano

1. [x] Motor (`app/arvore.py`, a única regra nova do PR4 inteiro): `CUSTO_RESPEC` (E 50 · D 80 · C 150 · B 250 ·
   A 400 · S 600; sem rank → E), `respecs_feitos`, `custo_respec`, `previa_respec` (não muta) e `respec`.
   - Apaga SÓ os nós de origem `ponto`, com devolução integral do que foi pago: `min(pagos, gastos)`.
   - Herança, caminho de herança e concedidas ficam intocados.
   - Mestres revalidados em cadeia: o que perdeu investimento deixa de valer e entra na prévia e nas linhas.
   - `sheet.arvore.respecs` += 1; histórico `{"tipo": "respec", ...}`.
   - Recusas, nesta ordem: sem Árvore → em missão → nada para refazer → Runas insuficientes. Nenhuma muta a ficha.
2. [x] Rotas (`app/rotas_arvore.py`, atrás da flag como as do PR4a):
   - `POST …/arvore/respec/previa` → `{podeFazer, motivo, respecsFeitos, custo, runas, pontosDevolvidos, apagam,
     voltamACaminho, mestresPerdidos}`.
   - `POST …/arvore/respec` → cobra pela `store.spend_runas_on_character` (Runas e ficha na mesma transação).
     Em missão: 409 `em_missao`; demais recusas: 400 `arvore`.
   - "Em missão" = `rotas_comum._missao_ativa` (o mesmo sinal das outras rotas da ficha).
3. [x] Tela: botão "Refazer a Árvore" no cabeçalho da teia (só fora da missão e com Árvore). Abre a prévia numa
   confirmação (o que volta, o que apaga, Mestres que deixam de valer, custo) e redesenha sem recarregar.
4. [x] Testes: `tests/test_arvore_respec.py` (18) + seção respec no `checar-arvore.mjs` (9 conferências, 360×640).
5. [x] Corpo do PR, push, PR **#373** aberto (base `caju/arvore-a1-pr4-tela`), fila (`merge-373-arvore-a1-pr4b`).

### Checkpoint

- 22/12 — rebase sobre o fecho do PR4a (`7e7246b`), sem conflito.
- 22/12 — verificação:
  - Árvore PR1–PR4b + técnicas/hub/missão/personagens: **348/348** (inclui os 173 da Árvore).
  - `ruff check .` limpo; `python scripts/catraca.py` exit 0 (54 acima de 12, mypy 0, sem teto novo).
  - `checar-arvore.mjs`: **96/96** (87 do PR4a + 9 do respec).
  - Prints `respec-em-missao/previa/feito-360x640.png` em `prints-arvore-pr4/`.
- 22/12 — fecho: PR **#373** aberto (empilhado no #367) e op `merge-373-arvore-a1-pr4b` na fila. Ordem de merge: o
  #367 primeiro; depois o #373 é rebaseado na `main` (o squash do #367 muda os shas) e o CI tem de ser verde de novo.
  Frente PR4 (a + b) fechada; próximo da sequência: PR5 (A18, motor sem deck).

### Divergências (nomear no corpo do PR4b)

- **A taxa de Mestre não volta no respec.** O prompt manda devolver "os pontos pagos", e a taxa é Runas (ida ao
  Mestre), não ponto. O Mestre que perde o investimento deixa de valer; ao recomprar, paga de novo.
- **"Nada para refazer" não gasta o respec grátis:** sem nó comprado com ponto, a rota recusa com motivo e o contador
  não anda.
- **Nó comprado com ponto que está no caminho de uma herança volta a ser "caminho de herança"**, em vez de apagar.
  Senão a herança ficaria órfã de pré-requisito. O ponto volta do mesmo jeito; a prévia lista esses nós à parte.
- **A prévia responde também em missão** (com `podeFazer: false` e o motivo), para a tela explicar; só a execução é
  barrada (409).
- **Botão "Refazer a Árvore" na tela:** o prompt pede só as rotas. Sem o botão, o jogador não teria como usar.
- **A única regra nova de motor do PR4 é esta** (o prompt permite: "NADA de regra nova de motor neste PR além do
  respec").
