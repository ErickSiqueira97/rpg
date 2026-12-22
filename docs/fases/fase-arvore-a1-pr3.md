# Árvore de Habilidades — Lote A1, PR3: ação de aprender + Mestres (taxa + investimento) + pergaminhos guardados

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/arvore-a1-pr3-aprender`, base `main` `76075e7`
(PR1 #352 e PR2 #359 mergeados). Conta 3. Prompt: `prompt-arvore-a1-pr3.md` + emenda
`prompt-arvore-a1-pr3-aprovado.md` (decisões do Erick, 21/12 19:05; a emenda prevalece). Auditoria lida (§6, §7, §8):
`~/workspace/proactivity/reauditoria-chatgpt-20-12/missao7-auditoria-arvore.md`.

Escopo (só isto, tudo atrás de `FEATURE_ARVORE`): a ação de aprender como função do motor, os Mestres do A1 (taxa
em Runas + investimento na própria Via), a contabilidade de pontos corrigida (A17), a materialização de
`pergaminhosGuardados` e os casos oficiais Wendel/Tizatto como regressão (A13). **Nenhuma rota, tela ou `static/`**:
quem expõe a ação é o PR4/PR5. `app/arvore_nos.json` e o gerador **não mudam**.

## Plano

1. [x] Doc da fase (este arquivo) — `92c5869`.
2. [x] A17: `pontos_totais()`/`saldo()` creditando cada promoção uma vez (maior degrau já conquistado), teto 25.
3. [x] Mestres: tabela `MESTRES` (C2/C4/C5, 3/6/9 nós próprios, taxa), `concluir_mestre()`.
4. [x] Ação de aprender `aprender_no()` (pré-condições, dip, portão de Mestre, histórico, atomicidade).
5. [x] Pergaminhos guardados: item de herança no gerador de pergaminhos (`app/items.py`), `materializar_pergaminhos()`
   idempotente e o estudo acendendo o nó sem ponto. (2–5: `67b8274`)
6. [x] A13: fixtures `wendel_like`/`tizatto_like` nos casos oficiais (regressão nomeada) — `1ec9834`.
7. [x] Testes novos `tests/test_arvore_pr3.py` (39/39, `b2d7ec5`) + vizinhança, `ruff check app`, `python scripts/catraca.py`.
8. [x] Checkpoint final (arquivos, resultados, divergências).

## Desenho (leituras exatas implementadas)

### Mestres do A1 (decisão 1 da emenda)

| Mestre | Portão (transição para) | Investimento (nós próprios) | Taxa (Runas) |
|---|---|---|---|
| 1º | C2 | 3 | 75 |
| 2º | C4 | 6 | 350 |
| Final | C5 | 9 | 750 |

- **Taxa:** a da camada que o portão abre, na tabela por camada do brief §4 / economia §3.2 (C2 = 75, C4 = 350,
  C5 = 750). A emenda cita "§3.3"; na economia a §3.3 é a prova e a tabela de preço é a §3.2 — usei a tabela (a
  prova não entra). O C3 deixa de ter taxa própria: ele fica atrás do 1º Mestre (o portão do C2 cobre C2–C3).
- **"Nó próprio":** nó aceso na Árvore **do tronco da Via do herói**, com origem utilizável (`heranca` ou `ponto`) e
  **não suspenso**. Não contam: nó de `caminho` (aceso sem uso), Qualquer Via (`*`), técnica concedida por kit/
  recompensa, nó de outra Via. Herói sem Via (Energia, `viaId` vazio): o tronco de Energia tem só 2 nós até C1, então
  para ele "próprio" = Energia **+ Qualquer Via** (o tronco que é dele) — sem isso o 1º Mestre seria impossível (A12).
- **Ordem:** cada Mestre exige o anterior.
- **A12 — "1º Mestre concluído":** é a marca `arvore.mestres["1"] = {"em", "runas"}` na ficha. Ela nasce de dois
  jeitos, ambos pela mesma função (`concluir_mestre`):
  1. **explícito**, a qualquer momento depois de 3 nós próprios, pagando a taxa — **sem exigir camada nenhuma**: o
     marcial preso no C1 (e qualquer reserva) conclui o 1º Mestre na formação e destrava o dip;
  2. **implícito**, ao aprender o primeiro nó da camada do portão (C2, C4 ou C5) sem o Mestre concluído: a ação de
     aprender confere o investimento, cobra a taxa e marca o Mestre **na mesma operação** do nó (ou tudo, ou nada).
  A taxa é cobrada **uma vez por Mestre**, no momento da conclusão; Mestre concluído não cobra de novo.
- **A10 — os Mestres são a passagem C4→C5:** o Mestre final (9 nós próprios + 750) é a etapa que liga C4 a C5. Não
  há pré-requisito novo na tabela (`arvore_nos.json` não muda) nem mudança no gerador: a passagem vive no motor.

### Ação de aprender (`aprender_no(sheet, satchel, attributes, no_id)`)

Segue o contrato de `poderes_mundo.aprender_com_instrutor`: `satchel["runas"]` é o saldo (o que
`store.spend_runas_on_character` injeta e debita na mesma transação). Erro = `{"ok": False, "linhas": [motivo]}` sem
tocar em nada; sucesso muda a ficha/mochila e devolve `runasCobradas`/`mestre`. Ordem de conferência:

1. flag ligada e ficha com Árvore; ficha que usa técnicas;
2. nó existe na tabela; ainda não está utilizável (aceso por herança/ponto ou concedido);
3. saldo de pontos ≥ 1;
4. **dip** (nó de outra Via): 1º Mestre concluído e camada do nó ≤ camada mais funda entre os nós próprios;
5. pré-requisito aceso (qualquer origem acesa, inclusive `caminho`, abre o pré-requisito — PR1);
6. portão de atributo da camada no atributo **permanente** (`attributes` da ficha) da Via do tronco;
7. camada ≤ `circulo_maximo()` (não se aprende o que nasceria suspenso);
8. portão de Mestre da camada: Mestre concluído, ou investimento + Runas para concluí-lo agora.

Nó de `caminho` pode ser comprado pelo custo normal (vira `ponto`, passa a ser utilizável) — é a leitura natural de
"aprender um nó que ainda não é utilizável"; a leitura 5 do PR1 segue aberta para o Erick (mudar = uma linha).
Histórico: `{"tipo": "aprender", "no", "pontos": 1, "runas", "mestre", "em"}` e `{"tipo": "mestre", "mestre",
"runas", "em"}`.

### Dip — leitura de `REGRA_DIP`

- **Outra Via** = tronco que não é a Via do herói, nem `*`. Energia é outra Via para quem tem Via (como no
  `requisito_para_aprender` de hoje). Técnica concedida de outra Via já é utilizável pela fonte dela e não passa por
  aqui.
- **Profundidade:** camada do nó de fora ≤ maior camada entre os **nós próprios** (mesma definição dos Mestres:
  utilizáveis, não suspensos; sem caminho, universal ou concessão — auditoria §6).

### A17 — contabilidade de pontos

- `pontos_totais = min(25, nível + maior degrau de rank já conquistado)`. O maior degrau é o máximo entre o rank atual,
  todo `para` do histórico da Guilda e `arvore.subidasCreditadas` (gravado na ficha a cada escrita da Árvore). Cair
  de rank não tira ponto; voltar ao rank não credita de novo; subir de nível depois da queda credita o ponto do nível.
- `saldo` continua `max(0, totais − gastos)`, mas agora `gastos ≤ totais` sempre (totais nunca descem e aprender só
  gasta com saldo): não existe mais dívida invisível.

### Pergaminhos guardados

- Padrão existente: item `Pergaminho: <nome>` gerado por `items._pergaminhos()` (só para `fonte="pergaminho"`), que
  `techniques.estudar()` aceita. Para a técnica da trilha da Via (sem item), o **mesmo gerador** passa a emitir o
  item `pergaminho_heranca_<id>` (`Pergaminho de herança: <nome>`, categoria `livro`, `mecanica.ensina` +
  `mecanica.heranca`, origem `heranca` — nunca Loja nem recompensa). Nada de sistema de item novo.
- `materializar_pergaminhos(sheet, satchel)`: atrás da flag; cada id de `pergaminhosGuardados` vira o item na mochila
  e passa para `pergaminhosMaterializados`. Rodar de novo não duplica.
- Estudar o pergaminho de herança (flag ligada, ficha com Árvore): acende o nó com origem `heranca`, sem ponto, e o
  caminho que faltar como `caminho` (como a migração). Sem portão de atributo (herança não passa pelo portão, leitura
  4 do PR1); a camada suspende na hora, como na migração. Flag desligada: o pergaminho de herança não ensina nada.

## Corte de escopo da sequência (emenda — registrado, NÃO implementado)

**Atenção:** o arquivo da emenda (`prompt-arvore-a1-pr3-aprovado.md`, 2.965 B) termina cortado no próprio disco, no
meio do 1º item desta lista ("…entra no **PR5** (painel de uso/moto…[truncated 1962 chars]"). O que segue é o item
legível + o que a auditoria §8–10 põe na sequência; a mesa confere o texto completo.

- **A07/A08 — tiers de círculo por reserva** (marciais fora do C1 eterno; ficha sem reserva nunca compra nó
  inutilizável): decisão aprovada, elegibilidade e execução mudam juntas, a execução vive no motor → **PR5**. Neste
  PR a camada segue `circulo_maximo()` de hoje: a ficha com Via e reserva `nenhuma` (A08) ainda passa no teste de
  camada C0–C1 — fica para o PR5.
- Itens cuja atribuição de PR estava no trecho cortado (não implementados aqui, sem PR inventado por mim): respec
  mínimo (decisão 4), sobretaxa de área +1 PE (decisão 6), A09/A11 (pais do tronco universal / aberturas avançadas),
  A14 (caminho × utilizável na tela), A15/A16 (concedidas no orçamento / herói novo pela migração), A18/A19
  (motor sem deck / reações), A20 (relatório de mudança de pré-requisitos).

## Arquivos tocados

- `app/arvore.py` — A17 (`subidas_de_rank` pelo maior degrau, `pontos_totais` com teto 25, `_creditar_degrau`,
  `arvore_nova` com `mestres`/`subidasCreditadas`, a migração grava o degrau); PR3 no fim do módulo: `MESTRES`,
  `troncos_proprios`, `de_outra_via`, `nos_proprios`, `mestres_concluidos`, `concluir_mestre`, `aprender_no`,
  `materializar_pergaminhos`, `estudar_heranca`, `item_pergaminho_heranca`.
- `app/items.py` — `_pergaminhos_de_heranca()` no mesmo gerador de pergaminhos (98 itens `pergaminho_heranca_*`,
  origem `heranca`, gravura provisória da Via no próprio item: `ARTE_PERGAMINHO_HERANCA`, fora da primeira tela);
  `livro` aceita o campo mecânico `heranca`.
- `app/techniques.py` — `estudar()`: pergaminho de herança vai para `arvore.estudar_heranca` (gasta o item só se der
  certo). O resto de `estudar()`/`aprender()` não mudou.
- `tests/test_arvore.py` — casos oficiais `wendel_like()`/`tizatto_like()` + 2 testes nomeados (A13), no lugar dos
  dois testes sintéticos.
- `tests/test_arvore_pr2.py` — os casos-modelo passam a ser os oficiais (importados de `tests/test_arvore.py`, uma
  fonte só); os antigos sintéticos ficam como `veterano_sintetico`/`invocador_sintetico` (sem perder cobertura).
- `tests/test_arvore_pr3.py` (novo, 39 testes) e este documento.
- **Não mudaram:** `app/arvore_nos.json`, `scripts/gerar_arvore.py`, `app/guilda.py`, rotas, `static/`.

## Casos oficiais (A13)

- **Wendel** (Cavaleiro Gigante): Furioso, `viaId` vazio, reserva `nenhuma`, nível 16, rank A → PR 20, teto 31,
  0 nós, 0 técnicas de Árvore, saldo 20; as 13 habilidades (`sheet.habilidades`) idênticas antes/depois e nenhuma é
  id do catálogo de técnicas.
- **Tizatto** (Invocador de Sombras): Grimório, nível 10, rank B → PR 13, teto 24, **24 nós de herança, excesso 0**
  (19 técnicas + 5 caminho), nada perdido. Fidelidade: o dump de 21/12 (apagado) tinha 9 da trilha + 7 pergaminhos
  + 2 concedidas de Rancor + 6 caminho; no catálogo de hoje a trilha do Grimório no nível 10 tem 10 (a
  `grimorio_areia_relogio` entrou depois e vem sozinha pelo legado), e os pais do gerador dão 5 nós de caminho. Os
  ids dos 7 pergaminhos e das 2 de Rancor não sobreviveram ao dump: escolhi um conjunto real do catálogo com a mesma
  forma que fecha exatamente 24. Se a mesa tiver a lista original, é trocar duas listas no fixture.

## Divergências (nomear no corpo do PR)

- **Emenda cortada no disco:** `prompt-arvore-a1-pr3-aprovado.md` termina em "…[truncated 1962 chars]" no meio do
  corte de escopo. Implementei as 5 decisões (legíveis inteiras) e registrei o corte só até onde se lê; a mesa
  confere o resto.
- **Taxa dos Mestres = 75/350/750** (tabela por camada do brief §4 / economia §3.2, a da camada que o portão abre).
  A emenda cita "§3.3", que na economia é a prova. A auditoria sugere 1:2:3 missões; a tabela dá ~1:4,7:10. O C3 deixa
  de ter taxa própria (fica atrás do 1º Mestre). Número é constante (`MESTRES`): ajustar é uma linha.
- **`concluir_mestre()` é uma segunda função pública** além de `aprender_no()`: é o que torna o 1º Mestre concluível
  sem camada (A12); a ação de aprender usa a mesma cobrança quando cruza o portão.
- **Pergaminho de herança acende sem ponto** (prompt do PR3) — o brief §6.3 dizia "respeitando ponto/camada/
  atributo/caminho". Segui o prompt: é herança (o herói já sabia), como a migração. Sem portão de atributo (leitura 4
  do PR1); a camada suspende na hora. O caminho que faltar acende como `caminho`. Nota: isso deixa o excedente voltar
  à Árvore acima do teto de herança — o teto vira "quanto entra de uma vez", não um limite permanente.
- **Item novo no catálogo, não sistema novo:** 98 `pergaminho_heranca_*` no gerador existente (`/api/itens` cresce
  ~40 KB sem gzip; o front não busca essa rota, a primeira tela não muda). Gravura: a de um pergaminho da mesma Via
  (`test_arte_ia` exige gravura em todo item não cosmético).
- **A17 muda o relatório da migração** para quem já caiu de rank: `pontosRetroativos` passa a contar o maior degrau
  do histórico da Guilda (era o rank atual). É o que a decisão pede.
- **Nó de `caminho` pode ser comprado** pelo custo normal (vira `ponto`). Leitura 5 do PR1 segue aberta para o
  Erick (mudar = uma linha em `_ja_tem`).
- **Veterano com herança em C2+ e sem Mestre** paga o 1º Mestre na primeira compra de C2+ (a migração não concede
  Mestres). Decisão para o PR6: conceder os Mestres de quem já tem herança na camada? Não decidi aqui.
- **A08 parcial:** a ficha com Via e reserva `nenhuma` ainda passa no teste de camada C0–C1 (`circulo_maximo` de
  hoje); o bloqueio de nó inutilizável é do PR5 (tiers), como a emenda manda.
- `docs/mapa-do-que-falta.md` não tem item da Árvore: nada a marcar.

## Placar (21/12, base `76075e7`)

- `tests/test_arvore_pr3.py`: **39/39**; com PR1 + PR2: **131/131**.
- Vizinhança (229 arquivos que tocam técnicas, itens, loja, mochila, Runas, guilda/rank, pergaminhos, termos, design,
  segurança, peso do front; `pytest -n auto`, 21 min): **3842 verdes, 1 falha** — `test_arte_ia::
  test_mapa_do_front_aponta_para_arquivos_e_ids_reais` (pergaminho de herança sem gravura). Corrigida a causa
  (gravura no item); rodada de novo nos 104 arquivos de itens/arte: **1324 verdes, 24 skipped, 0 falhas**.
- `ruff check app tests/test_arvore*.py`: limpo. `python scripts/catraca.py`: código 0 (54 funções acima de 12, nenhuma
  nova; mypy no motor: 0 erros).
- `TMPDIR=~/workspace/orquestracao-claude/tmp-testes`, venv `~/workspace/orquestracao-claude/venv-verif`.
- Sem push nem PR (a mesa publica).

## O que fica pros PRs seguintes

- PR4 (tela): expor `aprender_no`/`concluir_mestre` pela `store.spend_runas_on_character` (mesmo contrato do
  instrutor) e `materializar_pergaminhos` no carregamento da ficha migrada; mostrar o motivo de cada bloqueio.
- PR5: tiers de círculo por reserva (A07/A08), motor sem deck.
- PR6: migração real; decidir Mestres de veteranos e a leitura 5.
