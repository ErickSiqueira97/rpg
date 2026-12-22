# Árvore de Habilidades — Lote A1, PR5: círculos por TIERS explícitos + área +1 PE sem fogo amigo

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/arvore-a1-pr5-tiers-area`, **empilhada na
branch do PR4** (`caju/arvore-a1-pr4-tela`, PR #367) — o PR mira essa branch e mergeia depois do #367 e do #373
(PR4b, respec), com rebase. Referências: `brief-lote-a1.md` (§10, decisões 4 e 10), parecer da Missão 7 do Astra
(`missao7-auditoria-arvore.md`, Decisões 1 e 6, achados A07/A08) — pacote aprovado pelo Erick em 21/12 19:05
("pode meter bala") — e `arvore-taxas-mestres-21-12/calibracao.md` §3 (a tabela de tiers por reserva).
Ordem do Erick em 22/12 00:15: "sobe logo as árvores" (feedback de jogador real: "não consegui usar nada além
do primeiro golpe; PE não fez sentido" — é o que a Árvore resolve).

Tudo atrás de `FEATURE_ARVORE` onde a Árvore manda; as duas regras deste PR são do MOTOR de técnicas (valem com a
flag desligada também, porque `circulo_maximo`/`custo_da_tecnica` são a língua comum do jogo de hoje) — por isso a
régua é **paridade total**: nenhum herói ganha ou perde acesso/custo pelo item 1, e o item 2 muda só o preço das
áreas ofensivas, como a decisão manda.

## Desenho (decisões fechadas — não inventar outra régua)

### 1. Tiers explícitos (Decisão 1 da Missão 7 + calibração §3)

Adotar TIERS de elegibilidade explícitos por reserva, numa tabela única que a elegibilidade (aprender) e a
execução (círculo cobrado) consultam — **a mesma decisão nos dois lugares**:

| Reserva | C1 | C2 | C3 | C4 | C5 |
|---|---|---|---|---|---|
| Plena / Pacto | nv 1 | nv 3 | nv 5 | nv 7 | nv 9 |
| Meia | nv 1 | nv 5 | nv 9 | nv 13 | nv 17 |
| Marcial | nv 1 | nunca | nunca | nunca | nunca |
| Nenhuma (com Via) | nv 1 | nunca | nunca | nunca | nunca |
| Nenhuma (sem Via) | — (a ficha não usa técnicas) | | | | |

- Hoje essa escada vive espalhada: `PLENA_CIRCLE`/`MEIA_CIRCLE` em `app/engine/math.py` (via
  `engine.sheet.circle_max`), o ramo marcial e o ramo "nenhuma" escritos à mão em `techniques.circulo_maximo`, e —
  a divergência que este PR corrige — `circulo_cobrado` tratando "nenhuma" como teto 5, ou seja, a EXECUÇÃO não
  consultava a mesma decisão da elegibilidade (A08: nó que a ficha alcança no papel mas a cobrança trata como
  outro círculo).
- O PR materializa `TIERS_CIRCULO` + `tier_da_ficha(sheet)` + `nivel_do_tier(reserva, circulo)` em
  `app/techniques.py`; `circulo_maximo` e `circulo_cobrado` passam a ler o tier. Paridade provada por teste
  contra `circle_max` para plena/pacto/meia em todos os níveis 1–20, e contra o comportamento atual de
  marcial/nenhuma.
- Tratamento das reservas marciais (A07/A12): o tier marcial é C1 para sempre, alinhado à execução que já cobra
  1 PE (`custo_pe`) — liberar nó C2+ sem alinhar a execução criaria poder aprendido que o motor cobra diferente
  do que a carta diz. O 1º Mestre do marcial (que libera o dip) já foi tratado no PR3/PR4 e não muda aqui.
- Fichas sem reserva (A08): com Via, tier C1 (como o marcial); sem Via, tier 0 e a ficha não usa técnicas
  (`via_da_ficha` devolve None) — nada de nó comprável e inutilizável: a elegibilidade e a cobrança leem o mesmo
  tier.
- **Na tela:** o estado da Árvore (`arvore_tela.estado_arvore`) ganha o tier do herói no cabeçalho (círculo
  atual, nome da camada e o próximo círculo com o nível em que abre) e cada nó ganha o campo explícito `circulo`.

### 2. Área +1 PE sem fogo amigo (Decisão 6 da Missão 7)

- **+1 PE pras ofensivas de área**: técnica `modo="area"` **com dano** custa +1 PE sobre o custo atual
  (C1 2→3, C2 3→4, C3 5→6, C4 6→7, C5 7→8 na tabela padrão). Áreas sem dano (condição, ex.: Canção de Ninar)
  ficam fora da sobretaxa. Truques (círculo 0, custo 0) não ganham sobretaxa.
- A conta é uma só: `techniques.custo_da_tecnica()` — painel, carta da Árvore, PvP e a cobrança do motor
  (`acao_tecnicas._pagar_tecnica`, que hoje recalcula por fora) leem dela; o duelo (`engine/duel.py`) idem.
- **Reserva marcial fora da sobretaxa** (divergência nomeada): a execução marcial é "círculo 1 a 1 PE" por
  decisão (Decisão 1 preserva `custo_pe` = 1 PE pro marcial); empilhar +1 quebraria a régua dela e ainda faria
  a técnica de área do marcial contar como "a técnica de círculo do turno". A sobretaxa vale pras reservas que
  pagam pela tabela (plena/pacto/meia/nenhuma).
- **Sem fogo amigo**: técnica de área acerta só inimigos — nunca o próprio herói nem aliados. Hoje a resolução
  já monta os alvos só de `_active_enemies()` e as zonas (M3/M4) só referem `_inimigos_de_pe()`; o PR trava a
  garantia com teste de regressão (aliado em cena não perde vida pra área do próprio lado) e deixa a regra
  escrita no ponto da resolução. Fogo amigo só existiria em técnica que o declarasse expressamente — nenhuma
  declara, e nenhuma passa a declarar aqui.

## Fora de escopo

- Virada da flag e taxas dos Mestres por reserva (PR6) — não antecipar.
- Respec (PR4b/#373) — não tocar.
- Motor sem deck (A18) — lote próprio, não é este PR.
- Geometria da teia (A09–A11), reações (A19), truques × técnicas pagas (A04) — lotes próprios.

## Plano

1. [x] Doc da fase (este arquivo) — ele já veio pronto na branch do PR4; o PR abre com o código (ver checkpoint).
2. [x] Tiers no motor: `TIERS_CIRCULO`, `tier_da_ficha`, `nivel_do_tier`; `circulo_maximo`/`circulo_cobrado`
   lendo o tier; testes de paridade e do alinhamento da cobrança.
3. [x] Tier na tela: cabeçalho de `estado_arvore` + campo `circulo` por nó + exibição no cabeçalho da teia e na
   carta (`static/arvore.js`, importado como `?v=2`).
4. [x] Área +1 PE: `area_ofensiva` + sobretaxa em `custo_da_tecnica`; `_pagar_tecnica` e `duel.py` na mesma
   conta; teste da garantia sem fogo amigo.
5. [x] Testes focados + vizinhança (árvore, técnicas, motor, duelo/pvp); `ruff check`;
   `python scripts/catraca.py`; `scripts/ux/checar-arvore.mjs` nas 3 resoluções (a tela mudou).
6. [x] Conferência dos casos-modelo (Wendel nv 16/A e Tizatto nv 10/B): suítes da Árvore com as fixtures
   oficiais + paridade de tier — ninguém perde acesso nem custo de aprendizado.
7. [x] Corpo do PR, push, fila (op com a dependência #367 → #373 → este), checkpoint final.

## Checkpoint

- 22/12 — doc da fase encontrado pronto na branch do PR4 (passo 1 cumprido por ele); código em 5 commits
  pequenos na branch empilhada. Verificação: `tests/test_arvore_pr5.py` 11/11 (paridade da escada contra
  `circle_max` nos níveis 1–20 das três reservas de PE; tier marcial/nenhuma; cobrança alinhada; sobretaxa na
  tabela, no motor e no catálogo; sem fogo amigo com aliado em cena; tier no estado da tela); vizinhança
  497 + 87 testes verdes (árvore, magias, hub, liga, duelo/pvp, mesa/grupo); `ruff check` limpo;
  `scripts/catraca.py` verde (mypy do motor: 0 erros); `scripts/ux/checar-arvore.mjs` "Tudo certo" em
  360×640, 412×892 e 1366×768 — o cabeçalho mostra "IV · Círculo · próx. no nv 7" e a carta mostra
  "Círculo II de VI" (conferido no print de 360×640). Teste antigo ajustado pela regra nova:
  `test_chuva_de_brasa_area_com_nota_do_ambiente` (a Chuva de Brasa passa de 3 para 4 PE — é a Decisão 6).
  Casos-modelo: a paridade de tier garante Wendel e Tizatto com o mesmo acesso e o mesmo custo de
  aprendizado; o único preço que muda é o da área ofensiva em combate, pela decisão aprovada.

## Divergências (nomear no corpo do PR)

- **Sobretaxa não vale pra reserva marcial** — ver item 2 acima (a Decisão 1 preserva o 1 PE flat do marcial;
  a tabela da Decisão 6 é a tabela padrão de PE). Se o Erick/Astra quiserem o marcial pagando 2 PE na área,
  é uma linha — fica registrado pra decisão deles, não decido sozinho contra a Decisão 1.
- **`circulo_cobrado` de ficha sem reserva muda de teto 5 → tier (1 com Via)**: é a correção da divergência
  A08, não mudança de balanceamento — técnica utilizável de ficha sem reserva já era limitada a C1 pela
  elegibilidade; a cobrança só passa a dizer o mesmo.
