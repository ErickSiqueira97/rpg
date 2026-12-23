# Torre Infinita — PR 03: o combate solo (`app/torre_motor.py`)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr03-combate-solo`, base original: o
commit de merge que a mesa preparou (PR 02 `71e1d51` + PR 01 mergeado por cima, `49568cc`). **Rebaseada em 22/12
sobre a main `412f891`** (PRs 01 e 02 já mergeados, #402 e #408): ver "Rebase sobre a main" no fim. Passo 3 do checklist do
Astra (Missão 9), complexidade média. Sem interface e sem rota pública (entrada na Torre é o PR 11).

## Fontes

- Desenho aprovado (`desenho-torre-infinita.md`), lote piloto (`lote-piloto-torre-infinita.md`) e checklist do
  Astra (`checklist-implantacao-astra-missao9.md`), em `~/workspace/goals/torre-infinita-.../files/`.
- RESUMOs dos PRs 01 (catálogo, `piloto-1`) e 02 (persistência, `combate_json` reservado para este PR).
- Riscos que valem aqui: R01 (recuperação entre andares: aqui, nenhuma), R06 (recuo no meio da luta), R10 (ranking
  contando ação errada: contador próprio de turnos), R13 (farm das missões originais), R14 (catálogo/bestiário
  mudando numa subida ativa).

## Plano

1. `app/torre_motor.py`, chamado por serviço/testes (sem rota):
   - `abrir_andar(store, subida_id, now)`: monta o guardião do andar com a mesma receita de
     `story.initial_world` (`final_enemy` + `ficha_do_chefe(final_enemy_stats)` + `afinidades`) a partir do
     roteiro que o catálogo cita, e **congela** a ficha inteira em `combate_json` (com versão/impressão da escada).
     Etapa vai para `combate`.
   - `agir(store, subida_id, personagem_id, acao, now)`: uma ação do herói pelo motor das missões
     (`app/engine/resolve.resolve_action`, que chama `acao_inimigos`, `chefe`, `combate_vivo`), num mundo da
     Torre sem `roteiroId` (nenhuma missão por trás). O mundo da luta e a ficha da luta ficam no `combate_json`
     (retomada). PV/PE do herói vão para o participante a cada ação.
   - Vitória (guardião a 0 PV ou superado na luta): trilha `vitoria`, `andar_atual + 1`, `andar_maximo`,
     `turnos` acumulados, etapa `intervalo`, PV/PE como terminaram (nada de recuperar).
   - Derrota (herói a 0 PV): trilha `derrota`, luta do andar encerrada, `queda_pendente` no `combate_json`,
     etapa segue `combate` (nada de intervalo: sem descanso/recuo depois de cair). Perda nenhuma aplicada: o gancho
     `queda_pendente()` fica para o PR 06.
2. Ficha real, sem nivelamento: atributos, ficha (técnicas, classe, nível) do herói como estão no Store; PV/PE os
   do participante da subida.
3. Testes em `tests/test_torre_motor.py`.

## Andamento

- [x] Leitura: CLAUDE.local, RESUMOs 01/02, desenho, lote, checklist; motor das missões (`resolve`,
  `acao_inimigos`, `chefe`, `combate_vivo`), duelo (`duel.py`), Prova da Guilda (precedente de luta fora de missão).
- [x] Experimento: guardião do andar 1 montado à moda de `initial_world` e luta crua no `resolve_action` (funciona
  sem tocar no motor).
- [x] `app/torre_motor.py` (`montar_guardiao`, `abrir_andar`, `agir`, `queda_pendente`, `AcaoRecusada`).
- [x] `tests/test_torre_motor.py`: 12 casos (detalhe em Provas).
- [x] Vizinhança, `ruff`, `scripts/catraca.py` (detalhe em Resultados).
- [x] RESUMO.md na raiz do worktree. **Checkpoint: frente pronta para a mesa publicar (sem push, sem PR).**

## O `combate_json` (formato 1)

- Luta em curso (`estado: em_curso`, etapa `combate`): `andar`, `congeladoEm`, `turnos` (do andar), `catalogo`
  (versão + impressão), `guardiao` (a ficha congelada, nunca mais lida do bestiário), `ficha` (a ficha da luta do
  herói) e `mundo` (o mundo do motor das missões, com o guardião em `inimigos`). É o que a retomada precisa.
- Andar encerrado (`vitoria` ou `derrota`): sai o `mundo`, ficam `guardiao`, `guardiaoFinal` (como ele terminou),
  `heroi` (`pv`, `pe` do fim), `ficha`, `exaustao` e, na derrota, `quedaPendente: true`.
- A ficha da luta e a exaustão passam de um andar para o outro (usos gastos não voltam); a primeira ficha é a do
  Store. PV/PE vêm do participante, que espelha o combate.

## Provas (`tests/test_torre_motor.py`, sementes fixas)

1. Abertura congela o guardião com a ficha do roteiro (Arminho 6/13), o herói entra com a ficha real (nível 5) e
   os recursos da subida; trilha `andar_aberto`.
2. **Bestiário rebalanceado depois de congelar** (Arminho a 60 PV, CA 20, +9): `montar_guardiao` já vê o novo, e a
   luta, retomada por um Store novo, segue e termina contra 6 PV/CA 13/+3 ("vs CA 13" no registro, nunca "CA 20").
3. Invocador (andar 10, Juiz-Mor): o reforço fica congelado na ficha e não entra na luta solo.
4. Impressão da escada diferente da subida: `abrir_andar` recusa (R14).
5. Abrir duas vezes e abrir subida de grupo: recusados.
6. **Vitória com PV/PE preservados**: herói entra ferido (−9 PV, −2 PE), vence, andar 2, etapa `intervalo`; o
   participante tem o PV/PE do fim, nunca mais que na entrada; o andar 2 abre com esse PV/PE, não com o máximo.
7. **Turnos acumulam**: andar 1 + andar 2 = `torre_subidas.turnos`; trilha com `turnosAndar` e `turnosSubida`.
8. Ação que o motor resolve sem rodada (`semRodada`) não conta turno.
9. **R13**: andar 9 (Vasco Ferrolho, chefe da travessia `livro-de-contas`). O mundo não tem `roteiroId`,
   `progressoConclusao` nem `recompensaElegivel`. Depois da vitória, **todas as tabelas fora de `torre_*` são
   idênticas, linha a linha** (ficha, XP, sagas, carteira, bestiário, lutas…).
10. **Derrota sem perda inventada**: herói com 1 PV no andar 20 cai. Trilha `derrota` (`quedaPendente`), subida
    ativa sem motivo, etapa `combate`, andar e andar máximo intactos, participante ativo com 0 PV (sem 1 PV, sem
    saída), marco 5 ainda `alcancado`. Agir e abrir outro andar são recusados.
11. Fugir no meio da luta é recusado sem gravar nada (revisão igual).
12. Se o processo cai entre gravar a subida e o participante, a ação seguinte faz o participante espelhar o
    combate de novo.

## Resultados

- `pytest tests/test_torre_motor.py`: 12 verdes (~12 s; um Store por arquivo, porque abrir o Store custa ~4 s).
- Vizinhança no SQLite: Torre (motor, store, catálogo), `test_engine`, `test_chefe_cara_a_cara`,
  `test_regressao_combate`, `test_fase1_combate`, `test_ajustes_combate`, `test_duel`, `test_bestiario`,
  `test_bestiario2`, `test_guilda_prova`, `test_grupo_provas`: **181 verdes, 17 pulados** (os casos PG do store,
  sem URL). Mesas: `test_grupo`, `test_grupo_c10`, `test_grupo_krampus`, `test_mesa_servico`,
  `test_concentracao_mesa`, `test_fase1d_marcos_grupo`: **78 verdes**. Suíte completa não rodada (o veredito é do
  CI). Não há arquivo `test_mesa_escala`.
- `ruff check app tests/test_torre_motor.py`: limpo. `python scripts/catraca.py`: exit 0 (54 funções acima de 12, sem
  nenhuma nova acima do teto da catraca; mypy do motor 0).
- `git diff 49568cc --stat`: só os 3 arquivos novos. **Nenhum arquivo do motor compartilhado mudou.**
- Simulação informativa (fora dos testes): espadachim nv 5 cai no 16; espadachim nv 10 cai no 19; grimorista nv
  10 cai no 13. O PV desce andar a andar, sem recuperar.

## Decisões de desenho (e por quê)

- **Motor das missões, não o duelo.** O brief e o Astra apontam `resolve.py`/`acao_inimigos.py`/`chefe.py`; o
  lote falava do `duel.py` (luta automática). O caminho das missões é o que tem poções, técnicas escolhidas, a
  inspiração e as reações, que os PRs 04/06 precisam; o turno a turno é do herói. Custo de narrador continua 0: o
  motor não chama LLM.
- **Nenhuma mudança no motor compartilhado.** A Torre só monta o mundo e lê o resultado.
- **Vitória** = guardião a 0 PV ou superado na luta (render só com 20 natural, regra do `chefe.py`).
- **Derrota** = herói a 0 PV depois da ação, mesmo que o guardião caia junto (decisão aberta 9 do Astra: fica
  anotado no detalhe, `guardiaoPv`, para o Erick decidir).
- **Ordem das gravações**: no fim do andar, a trilha (com chave) vem antes da subida. A semente da ação depende só
  de subida + andar + turno, então refazer a mesma ação depois de uma queda do processo chega ao mesmo desfecho e não
  duplica a trilha. O participante é gravado depois e reconciliado na entrada seguinte.

## Divergências e pontos para a mesa

1. **Motor das missões, e não o `duel.py` do lote.** O lote dizia que a Torre herdaria o duelo (luta automática).
   O brief e o Astra apontam `resolve`/`acao_inimigos`/`chefe`, e é o caminho que tem poções, técnicas, reações e
   o turno do herói. Custo de LLM continua 0 por andar.
2. **Invocador não chama reforço no solo.** O reforço é da maquinaria das mesas (`grupo_narracao._invocar`), não
   do motor compartilhado. A ficha congela o modelo do reforço (`guardiao.reforco`), mas os andares 10, 14, 18 e
   19 lutam hoje sem ele. Trazer o chamado ao solo pede um gancho na Torre (não no motor): decisão do Caju sobre
   qual PR leva.
3. **Sem consumíveis na luta.** O mundo da Torre entra com o inventário vazio e o kit marcado como entregue (sem
   kit novo). Poção na luta e consumo persistente são do PR 04 (evita R03 agora).
4. **O que não passa de um andar para o outro**: condições e vida temporária. Passam PV, PE, a ficha da luta e a
   exaustão. O PR 04 decide o resto.
5. **A ficha persistida do herói não muda** (R13): a Inspiração gasta e os usos ficam na ficha da luta, dentro da
   subida. Como isso volta à ficha fora da Torre é do PR 04/06.
6. **O bestiário do jogador não registra a vitória da Torre** (nem "derrotada" nem prêmio): é a leitura
   conservadora do R13. Se o Erick quiser que conte, é decisão nova.
7. **Escada vencida** (andar 21 no piloto): `abrir_andar` recusa. Encerrar com `conclusao` e gravar recorde fica
   para o PR que fechar a subida (06/10).
8. **A ficha recém-criada é completada na 1ª leitura do Store** (marcos de nível 1, semente do Chamado) e gravada.
   Isso é do Store com qualquer leitor, não da Torre. No teste do R13, a foto do banco é tirada depois dessa leitura.
9. `docs/mapa-do-que-falta.md` não tem item da Torre (como nos PRs 01/02), então não há `[x]` para marcar.
10. Sem push e sem PR, como pediu a frente. O doc da fase foi o primeiro commit.

## Rebase sobre a main (22/12, conta 3, preparo do comboio)

- Base nova: `origin/main` `412f891` (#436). O PR 02 entrou por squash (`549866b`), então foram transplantados só os
  5 commits deste PR (`git rebase --onto origin/main 49568cc`). **Sem conflito textual**: o PR só cria
  `app/torre_motor.py`, `tests/test_torre_motor.py` e este documento.
- Conferência semântica do que a main mudou no caminho que o motor usa (`resolve`, `chefe`, `combate_vivo`, `story`):
  - Os ganchos novos do `chefe.py` (`abordagem_ao_chefe`, `passagem_barrada`/`barra_a_passagem`) e a conclusão do
    Farol em `story.py` só agem com `roteiroId`; o mundo da Torre não tem `roteiroId` (R13), então não mudam a luta.
  - `combate_vivo.opcoes_de_combate` ganhou a `nota` de negociar contra chefe final; o guardião é `final`, mas a
    Torre não monta opções neste PR (interface é o PR 11). Só informativo.
  - Pergaminhos de uso único (#432): o mundo da Torre entra com inventário vazio; sem efeito.
  - A main ganhou `app/mesa_escala.py`, mas segue sem `tests/test_mesa_escala.py` (a nota acima continua valendo).
- Verificação (venv-verif, `TMPDIR=../tmp-testes`):
  - Torre (motor, store, catálogo): **51 verdes, 17 pulados** (casos PG do store, sem URL).
  - Vizinhança (35 arquivos: Torre, engine, chefe, combate, duelo/duelos, bestiário, guilda, mesas/grupo, Farol,
    pergaminho): **622 verdes, 17 pulados** com `-n 4`.
  - `ruff check app tests`: limpo. `python scripts/catraca.py`: exit 0 (54 funções acima de 12, mypy do motor 0).
  - PG não rodado nesta passada: o cluster local sumiu com o restart do ambiente e este PR não toca o
    `torre_store` nem tem caso PG próprio; o job PG do CI cobre.
- Sem push e sem merge: a mesa confere e empurra para `caju/torre-pr03-combate-solo` (force-with-lease contra
  `e4a0134`).
