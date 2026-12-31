# Torre Infinita — PR 04: continuidade de recursos e descanso

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr04-continuidade`, empilhada no head
do PR 03 (`e4a0134`: PR 01 catálogo + PR 02 persistência + PR 03 combate solo). Passo 4 do checklist do Astra
(Missão 9), complexidade alta. Sem interface e sem rota pública (a entrada é o PR 11). Sem push e sem PR: a
publicação é da mesa.

## Fontes

- Desenho aprovado (`desenho-torre-infinita.md`), checklist do Astra (`checklist-implantacao-astra-missao9.md`) e
  RESUMOs dos PRs 01–03.
- Riscos que valem aqui: **R01** (recuperação total entre andares), **R03** (duplicação de poções), **R07**
  (recuperação gratuita por texto), R05 (retomada depois de reiniciar).

## Plano

1. **O que atravessa de um andar para o outro** (`_fechar` → `abrir_andar`): PV, PE, a ficha da luta e a exaustão
   (já do PR 03) e, agora, o estado do herói que só um descanso longo devolveria no motor das missões: condições
   (com prazos, salvaguardas e fontes), usos limitados do mundo (`usos`, menos os de período `rodada`), dados de
   vida e as marcas de "já usei" (`retomarFolegoUsado`, `surtoUsado`, `maiorUsada`, `recuperacaoArcana`...).
   Não atravessam (combate do andar): vida temporária, formas, elixir, efeitos temporários de poção, condições que
   favorecem o herói (invisível, escondido), zona, turno.
2. **Consumíveis de verdade (R03)**: `abrir_subida_solo` registra na entrada os consumíveis da mochila do herói
   (o retrato de entrada do Store, que não muda). Cada andar entra com os consumíveis **restantes do registro**
   (nunca da mochila real: sem kit novo, sem reposição de fora). Usar poção na luta consome do registro, e o
   consumo é gravado na mesma transação da subida (o participante passa a ser gravado junto, não depois).
3. **Reconciliação da mochila no encerramento**: quando o herói sai (subida encerrada ou saída individual), na
   mesma transação, o que foi gasto (entrada − restantes) sai da mochila real; o resto continua dele. Uma vez só.
4. **Descanso enxuto** (`descansar`): só na etapa `intervalo` depois de uma vitória, uma vez por intervalo,
   +25% do PV máximo (piso: provisório) e +2 PE, com tetos. Registrado na trilha (`descanso`).
5. **Sem cura sem recurso (R07)**: descanso curto/longo por texto é recusado na luta da Torre, e o mundo da luta
   entra com o descanso curto já gasto (o motor também recusa, se o texto escapar do filtro).
6. Testes em `tests/test_torre_continuidade.py`.

## Andamento

- [x] Leitura: CLAUDE.local, RESUMOs 01–03, desenho, checklist; `inventory.py`, `merge_satchel`, `fresh_world`,
  descansos do motor (`_short_rest`/`_long_rest`), `usos.py`, `condicoes.py`, `pocao_texto.py`.
- [x] Estado que atravessa os andares + bloqueio do descanso por texto (`0548561`).
- [x] Consumíveis: registro na entrada, consumo gravado junto, sem kit novo (`249150f`, `0548561`).
- [x] Reconciliação da mochila no encerramento (store, transação única) (`249150f`).
- [x] Descanso enxuto (`0548561`).
- [x] Testes: `tests/test_torre_continuidade.py`, 14 verdes; 5 mutações do código (reconciliação desligada, kit
  novo por andar, filtro de descanso por texto desligado, estado sem atravessar, participante gravado fora da
  transação) derrubam pelo menos 1 teste cada (`2a55a1c`).
- [x] Achado na revisão: sem nada vestido no 1º andar, o andar 2 leria o equipamento da mochila real. Agora
  atravessa `equipados = None` (com `{}` o motor entenderia "mãos nuas", `combat.py:127`) + teste (`ef24da9`).
- [x] Vizinhança, `ruff`, `scripts/catraca.py` (detalhe em Resultados).
- [x] RESUMO.md na raiz do worktree. **Checkpoint: frente pronta para a mesa publicar (sem push, sem PR).**

## Resultados

- `pytest tests/test_torre_continuidade.py`: **15 verdes** (~20 s).
- Vizinhança no SQLite. Torre ×4 (continuidade, motor, store, catálogo), `test_inventario`,
  `test_inventario_componente`, `test_duelo_mochila`, `test_engine`, `test_chefe_cara_a_cara`,
  `test_regressao_combate`, `test_fase1_combate` e `test_ajustes_combate`: **164 verdes, 17 pulados** (os casos PG
  do store, sem URL). Depois do ajuste do equipamento, Torre motor + continuidade rodaram de novo: 27 verdes.
- Mesas: `test_grupo`, `test_grupo_c10`, `test_grupo_krampus`, `test_mesa_servico`, `test_concentracao_mesa`,
  `test_fase1d_marcos_grupo` e `test_grupo_provas`: **83 verdes**.
- A suíte completa não foi rodada: o veredito completo é do CI.
- `ruff check app tests/test_torre_continuidade.py`: limpo. `python scripts/catraca.py`: exit 0 (54 funções acima
  de 12, nenhuma nova; mypy do motor 0).
- `git diff e4a0134 --stat`: só `app/torre_motor.py`, `app/torre_store.py`, o teste novo e este doc.

## Escolhas e divergências (para a mesa)

1. **PROVISÓRIO: arredondamento dos 25%** (decisão aberta nº 1 do Astra). Usei o **piso** (93 → 23), o padrão das
   frações de vida do motor (`chefe.custo_do_atalho`). O motor não tem cura percentual. A regra mora em
   `DESCANSO_PV_DIVISOR`/`valores_do_descanso`, e a trilha grava `"arredondamento": "piso (provisório)"`.
2. **O que atravessa os andares.** Passa o que, no motor das missões, só um descanso longo devolveria:
   - condições (com prazos, salvaguardas e fontes);
   - usos `missao`/`descanso_longo`;
   - dados de vida;
   - marcas de "já usei";
   - o equipamento do 1º andar.

   Não passam: a vida temporária, as formas, o elixir, os efeitos temporários de poção, as condições que
   favorecem o herói (invisível, escondido), a zona e o turno. É a leitura conservadora: nada que ajude o herói
   passa sem o desenho dizer, e nada que o atrapalhe some de graça. Isso fecha um furo do PR 03: com um mundo
   novo por andar, os usos `missao` e o descanso curto voltavam de graça.
3. **Divergência com o desenho: descanso em todo intervalo** (brief + checklist), e não "a cada 5 andares" com
   "empurrar = 1 PE + prestígio" (desenho). Se o Erick confirmar o "a cada 5", é uma trava em `descansar`.
4. **Não implementado: "PE regenera 1 por andar"**, que o desenho cita como exemplo e o brief e o checklist não
   pedem.
5. **A mochila real não é travada durante a subida** (travar mudaria o comportamento fora da Torre). Se o herói
   gasta fora da Torre a poção que registrou, o encerramento anota `faltaram` sem inventar item. Para fechar de
   vez, há duas saídas: custódia na entrada ou a entrada da Torre (PR 11) bloquear a mochila. É decisão do Caju.
6. **O equipamento trava ao abrir o 1º andar**, e não ao abrir a subida, porque não há coluna para isso. O PR 11
   pode abrir os dois juntos.
7. **O participante passa a ser gravado na mesma transação da subida** (`recursos=`), o que muda o "espelho
   depois" do PR 03. O `_reconciliar` fica para subidas antigas e só encolhe os consumíveis.
8. Poção na luta só pelo texto (`pocao_texto`). O botão "Usar" da Torre é do PR 11 e deve passar pelo filtro do
   registro.
9. A trilha `mochila` só aparece quando houve gasto: o teste do PR 02 que confere a trilha exata continua valendo
   sem mudança.
10. `docs/mapa-do-que-falta.md` não tem item da Torre, então não há `[x]` para marcar.

## Checkpoint 23/12: rebase na main `6f5d5d2e` (destravar o #410)

- **Por que o #410 estava dirty:** a branch carregava a pilha original PR 01 + 02 + 03 (14 commits, até `e4a0134`),
  mas a main recebeu essas frentes por **squash** (#402, #408, #409). Os commits da pilha não são ancestrais da
  main, então o GitHub tentava reaplicá-los e batia em `add/add`. O código da Torre na main era idêntico ao de
  `e4a0134`. Só divergiam os docs de fase 02/03 (checkpoints finais que entraram no squash) e o `RESUMO.md`.
- **Rebase:** `git rebase --onto 6f5d5d2e e4a0134`, só os 7 commits do PR 04. Conflito único: `RESUMO.md`
  (`add/add`), porque a main trouxe o RESUMO do #417 (checadores). Resolvi preservando os dois: o da Torre em cima
  e o do #417 intacto embaixo. Nenhum arquivo de código conflitou. O PR não toca `static/` nem os templates, então
  não há pin de cache-bust a alinhar.
- **Prova de que o conteúdo não mudou:** `app/torre_motor.py`, `app/torre_store.py`,
  `tests/test_torre_continuidade.py` e este documento estão byte a byte iguais ao head antigo `8ec05dc4`.
  Backup local: `backup/torre-pr04-pre-rebase-8ec05dc4`.
- **Verificação depois do rebase:** Torre ×4 no SQLite: 66 verdes e 17 pulados. Com PG 16 local: **83 verdes, 0
  pulados**. Vizinhança (33 arquivos: inventário/mochila, engine, chefe, combate, mesas): **358 verdes**.
  `ruff check app tests`: limpo. `python scripts/catraca.py`: exit 0 (54 acima de 12, mypy do motor 0). Nenhum
  checador `scripts/ux` toca a Torre (ela não tem tela).
