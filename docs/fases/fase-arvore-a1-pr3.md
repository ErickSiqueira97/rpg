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
7. [~] Testes novos `tests/test_arvore_pr3.py` (39/39, `b2d7ec5`) + vizinhança (rodando), `ruff check app`, `python scripts/catraca.py`.
8. [ ] Checkpoint final (arquivos, resultados, divergências).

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

## Divergências (nomear no corpo do PR)

- (preencher ao fechar)

## Placar

- (preencher ao fechar)
