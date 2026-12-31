# Fase: Orçamento de turnos — teto 60/dia com válvulas (cartões 170 e 72)

Decisão do Erick (25/12 13:35): o teto diário do plano grátis sobe de 40 pra **60 turnos/dia**, com as válvulas da proposta da Sol. Ele autorizou a execução em 25/12 13:49. Brief da mesa: `~/workspace/orquestracao-claude/orcamento-turnos-brief.md`. Medir de novo (anunciado × real) na prova do trio; se o real ficar ≤ anunciado, o teto pode voltar a 40.

## Válvulas

1. **Começar × continuar:** o teto só barra começar missão/mesa nova; a missão já aberta pode terminar.
2. **Não consomem:** setup (abertura de ato/saga), votação, entrada/saída de sala e erro do narrador não gastam turno.
3. **Derrota devolve metade:** no desfecho por derrota, metade dos turnos gastos naquela missão volta uma única vez (decisão da mesa: devolução de metade via `refund_turn`, em vez da retomada grátis). Vitória e abandono não devolvem.
4. **Anúncio honesto:** avisos ao cruzar 75% e 90% do teto, custo estimado no cartão da missão ("cabe / não cabe hoje") e anúncio itemizado por etapa (começar · rodadas · resolução), com o desfecho mostrando anunciado × real.

## Ordem (PRs pequenos)

1. Constantes 40 → 60 (grátis, trial e narrador) + testes do padrão novo.
2. Válvula 1: trava de começo (`criar_saga` e abertura de mesa) e continuação liberada no `narrator.py`.
3. Válvula 3: devolução de metade na derrota.
4. Válvula 2: abertura sem cobrança (solo e grupo) + testes-trava do que já não cobra.
5. Válvula 4: avisos 75%/90% + custo estimado no cartão; depois anúncio itemizado e itemização no desfecho.

## Checkpoint — Parte 1 (25/12, conta 2)

- `app/config.py`: defaults de `narrador_turnos_ia_dia`, `free_turns_per_day` e `trial_turns_per_day` (campos e loaders) de 40 → 60. O trial sobe junto porque `daily_limit()` o usa pro plano trial e o desenho é trial = grátis no teto; Pro segue sem teto.
- Testes: padrão atualizado em `tests/test_limite_ia_jogador.py` + travas novas (59 usados joga; 60 para com mensagem citando 60; Pro sem teto com os defaults novos).
- Gates locais: pytest focado 61 passed / 1 falha intermitente pré-existente (`test_todos_com_429_fecham_com_a_narracao_de_reserva_no_prazo`, trava de tempo de parede que também falha na base sob carga — provado alternando base/branch); JS 5/5; ruff verde; catraca exit 0.
- Ressalva de deploy: se `NARRADOR_TURNOS_IA_DIA`, `FREE_TURNS_PER_DAY` ou `TRIAL_TURNS_PER_DAY` estiverem fixadas em 40 no ambiente (EasyPanel), a variável manda sobre o default e o teto em produção não muda — conferir no deploy.

## Checkpoint — Parte 2: válvula 1 (25/12, conta 2, branch `caju/orcamento-p2-valvula1`, empilhada na parte 1)

- `app/limite_ia.py`: ajudante novo `no_teto()` (o aviso da recusa: mensagem_limite, usados, limite, resetEm; None = pode começar). Cabeçalho documenta a válvula.
- `app/rotas_sagas.py` (`criar_saga`, POST `/api/sagas`): no teto, 402 `{"codigo": "cota", "mensagem", "usados", "limite", "resetEm"}` — o mesmo código/status da cota do turno solo; nada é criado. Admin/teste/Pro sem teto passam (limite None).
- `app/narrator.py` (`_turno`): saga já aberta = turno que não é a abertura e a saga já tem mensagens gravadas (`_saga_ja_aberta`). Nela, a cobrança usa `consume_turn(..., limit=None)`: o turno passa **e conta** (o contador é o uso real; a válvula 3 depende disso). A abertura (ou ação mandada a saga sem abertura narrada) barra como antes. Repetida no teto segue sem gastar.
- Grupo: `_barrar_comeco_no_teto` em `app/grupo_rodada.py`, chamado em `criar` (`app/grupo_convites.py`, a sala nasce) e em `iniciar` (`app/grupo_rodada.py`, o ato 0 nasce): 402 `cota` com a mensagem do solo. Próximo ato dentro de mesa em jogo (`grupo_narracao.py`, `proximo_ato`) NÃO é barrado — é a missão em curso. Rodada da mesa aberta intocada.
- Testes: `tests/test_orcamento_valvula1.py` (11) + 3 testes de `tests/test_limite_ia_jogador.py` reescritos para a regra nova (o teto barra começar; a saga aberta continua) — divergência a nomear no PR.
- Retomada dos gates (25/12 noite, conta 2; a sessão anterior morreu no meio deles): a 1ª rodada do pytest focado deu 46 passed / 1 failed — `test_limite_ia_visivel.py::test_no_teto_mostra_limite_sobre_limite` (KeyError `cota`, não é tempo de parede) ainda esperava o 3º turno da saga aberta barrado no teto. Corrigido em `148876da`, com as mesmas asserções (`/api/eu` 2/2 e evento `cota` com usados = limite = 2) e o gatilho trocado para a abertura de uma 2ª saga criada antes do teto. Esse é o 4º teste reescrito pela regra nova (divergência a nomear no PR). Depois da correção: pytest focado **47 passed**; `ruff check app` verde; `catraca.py` exit 0 (avisa 1 item melhorado; `--gravar` não rodado, fica com a mesa).
- Rodada extra fora do conjunto focado (12 arquivos que mexem com teto/cota) achou `test_api.py::test_cota_e_plano_pago` (200 ≠ 402), também da regra antiga. Ela expôs um defeito real: a recusa nova de `POST /api/sagas` não trazia o "Assine o Pro para jogar sem teto.", o `plano` nem a `assinaturaUrl` que o evento `cota` do narrador traz. Corrigido em `c608fdee`: `no_teto` devolve o mesmo aviso, e o teste segue a regra nova com as mesmas asserções (5º teste reescrito; trava nova do convite em `test_ajudante_no_teto`). Rodada final em `c608fdee`: focado **47 passed**, vizinhos **133 passed / 2 skipped**, ruff verde, catraca exit 0.
- Ressalvas: o chip pode mostrar `61/60` quando o jogador continua a saga no teto (o `cota.js` não limita a exibição) — tratar na válvula 4 (avisos). Uma saga aberta não tem teto de turnos próprio: quem nunca termina a missão segue gastando IA no dia (fica para a medição na prova do trio).

## Checkpoint — Parte 3: válvula 3 (25/12, conta 2, branch `caju/orcamento-p3-valvula3`, empilhada na parte 2)

- Onde a derrota fecha: não é no `app/desfecho.py` (ele cuida da fase final da missão; o `"turnos"` de `desfecho.publico` é o `turnosDesfecho`, turnos parados no desfecho, não o total). A derrota nasce no motor (`app/engine/acao_vida.py`, `_resolve_collapse`/`ensure_defeated`: `derrota=True`, `objetivoStatus="falhou"`) e fecha no turno solo do `app/narrator.py` (`_turno` → `_atualizar_ficha`/`derrota_na_guilda` → `save_turn`). Depois dela o narrador recusa qualquer turno (`codigo: "derrotado"`). É o único caminho de jogador; o destravar do ADM (`app/destravar.py`) fica fora.
- `app/db.py`: `refund_turns(user_id, day, quantos) -> int`, crédito em lote numa transação (`BEGIN IMMEDIATE`, mesma chave de dia do `refund_turn`), `CASE` portátil SQLite/PostgreSQL, piso 0; devolve quantos saíram de fato do contador.
- `app/limite_ia.py`: `devolucao_da_derrota(world, limite)` = ⌊`turnosNaMissao`/2⌋ e grava a marca `turnosDevolvidosDerrota` no mundo. Sem derrota → 0 e sem marca; marca já gravada → 0; sem teto (`limite` None, Pro) → 0 e marca 0.
- `app/narrator.py` (`_turno`): calcula e marca antes de `save_turn` (a marca vai no mesmo mundo gravado; turno que não grava não marca nem devolve); depois de gravar chama `refund_turns` no dia do turno; o evento `done` ganha `turnosDevolvidos` quando > 0 (o que saiu de fato do contador). `turnosDevolvidosDerrota` entrou em `PROTECTED_WORLD` (o patch do narrador não mexe).
- Testes: `tests/test_orcamento_valvula3.py` (20): regra (N par/ímpar, uma vez só, vitória/abandono/em curso, sem teto, chave protegida), crédito em lote (piso 0, dia certo) e turno real (derrota com N = 8 e 9 devolve 4; reler a saga e tentar outro turno não devolve de novo; N maior que o dia zera sem negativo; abandono e turno comum não devolvem; Pro é no-op).
- Commit: `4359084d`.
- Gates (retomada 25/12 noite, conta 2; a sessão anterior morreu no meio deles por restart do serviço; nada reimplementado, rodados em blocos curtos com log em `tmp-orcamento/p3r-*.log`):
  - pytest focado (`test_orcamento_valvula3`, `test_orcamento_valvula1`, `test_limite_ia_jogador`, `test_grupo_limite_ia`): **58 passed** (216 s, máquina carregada).
  - pytest do desfecho (os outros 31 arquivos de `tests/` que citam `desfecho`, em 6 blocos de até 6): **1782 passed**, 0 falha (129 + 219 + 85 + 545 + 792 + 12).
  - `ruff check app`: verde. `scripts/catraca.py`: exit 0 (avisa 1 item melhorado; `--gravar` não rodado, fica com a mesa).
  - Nenhuma trava de tempo de parede falhou; nenhum teste alterado nesta parte além do novo `test_orcamento_valvula3.py`.
- Ressalva: o `turnosDevolvidos` sai no evento `done`, mas o front ainda não mostra aviso de devolução (fica para a válvula 4, avisos). Suíte completa é do CI.

## Checkpoint — Parte 4: válvula 2 (25/12, conta 2, branch `caju/orcamento-p4-valvula2`, empilhada na parte 3)

> Retomada por rodízio (25/12): a conta 2 bateu o limite semanal; a conta 3 segue do `d9b51efa` no mesmo worktree e branch. A edição não commitada de `app/narrator.py` foi revisada e aproveitada (`c52396e5`).

- [x] Abertura de ato no grupo não cobra (achado: já não cobra desde a Fase 1d — `81e992ea`, 18/12 — o cabeçalho de `app/limite_ia.py` estava desatualizado; vira teste-trava + cabeçalho corrigido). Trava: `test_abertura_de_ato_no_grupo_nao_cobra_do_anfitriao` (ato 1 e ato 2 da Grande Contenção, espião no `consume_turn`).
- [x] Abertura solo não cobra (`app/narrator.py`, `_turno`: a abertura passava por `_cobrar_turno` → `consume_turn`); no teto segue recusada com o evento `cota` (`_abertura_no_teto` lê `daily_turns` sem consumir). `c52396e5`; reescritos `test_abaixo_do_teto_criar_e_continuar_seguem_normais`, `test_limite_diario_barra_comecar_…` e `test_limite_vale_pela_rota_sse_do_navegador` (contavam a abertura como 1º turno).
- [x] Testes-trava: erro do narrador, reserva, repetida no teto, entrar/sair da sala, abertura de ato e abertura solo → saldo intacto (`tests/test_orcamento_valvula2.py`, 10 testes, `60d5466d`). Presença não chama `consume_turn` (trava de fonte em `grupo_mesa`, `grupo_convites`, `grupo_votos`).
- [x] Catraca: o `if abertura` levou `_turno` a 13 (teto 12); a decisão foi para `_pagar_turno` (`dd37d5d6`), catraca exit 0.
- [x] Cabeçalho de `app/limite_ia.py`: regra nova da abertura + votação não passa pela cobrança (`16d992c2`). Divergência: já existe votação no backend (`app/grupo_votos.py`, escolha da missão, não cobra); o cabeçalho cobre ela e a futura (#415).
- [x] Gates (26/12): pytest focado (18 arquivos de teto/cota/grupo/abertura) 463 passed + 10 failed na 1ª rodada; 9 eram testes que contavam a abertura como turno (reescritos em `07e65a78`, rodada de novo: 28 passed) e 1 é a trava de tempo `test_carregamento_responde_enquanto_um_turno_espera_a_ia` (intermitente em base e branch, prova abaixo). Mais `test_grupo.py` + desfecho/encerrar: 11 passed. `ruff check app`: ok. `catraca.py`: exit 0 (1 item melhorou; `--gravar` não rodado).
- Prova de intermitência (`test_carregamento_…`, `< 1.0 s` por GET): alternando base `d9b51efa` e branch, 6 rodadas cada — base falhou 3 (em `/api/missoes`), branch falhou 5 e passou 1; os tempos medidos por GET na branch ficaram iguais ou menores que na base (`/api/missoes` 0,23–0,38 s na branch contra 0,21–0,89 s na base).
- Parte 4 pronta para a mesa: publicação pela fila, PR mirando a branch da parte 3; merge só depois do #581. Relatório: `orcamento-p4-resultado.md`.
- [x] CI do PR #612 (head `effdcbe1`, 26/12, conta 3): vermelho em grupo 1 e 3.13 por **defeito real**. `tests/test_api.py::test_cota_e_plano_pago` contava a abertura como 1º turno do teto de 2 (`assert 200 == 402`). Ficou fora dos 18 arquivos focados. Falha no `effdcbe1` e passa na base `bc48cd80`. Reescrito pela mesma regra (conta só as ações): mais uma ação antes do teto, 5 mensagens em vez de 3, e todas as asserções do teto ficaram. Diagnóstico: `cartao612-diagnostico.md` (orquestração).

## Checkpoint — Parte 5a: válvula 4, avisos (31/12, conta 3, branch `caju/cartao72-avisos-turnos`, da main `0e1d3dd2`)

> Conferência do cartão 72 (lote de 5 da mesa): as partes 1 a 4 estão na main (#566, #578, #581 e #612). A válvula 4
> não existe na main e não tem branch, nem local nem remota: os prompts das partes 5 e 6 nunca foram lançados. Esta
> parte faz a metade dos avisos. O custo estimado no cartão e a itemização ficam para a 5b, num PR próprio.

- [x] Aviso ao cruzar 75% e 90% do teto, uma vez por faixa no dia, no mesmo canal do aviso de "último turno"
      (`static/hud-missao.js`, `.hud-aviso`), que vale para o solo e para a mesa. Sem teto (Pro, admin), sem aviso.
- [x] Chip honesto acima do teto (ressalva da parte 2): o `61/60` continua visível, e o rótulo explica que o
      limite barra só missão nova e que a aberta vai até o fim.
- [x] Aviso da devolução da derrota (ressalva da parte 3): o `turnosDevolvidos` do evento `done` vira uma linha
      no lance do turno.
- [x] Como ficou: `avisoDeTurnos(v, hoje)` (regra pura em `hud-missao.js`) escolhe o aviso (último turno > 90% > 75%)
      e devolve as chaves do dia. A do aviso mostrado e as das faixas abaixo ficam marcadas juntas no `localStorage`:
      quem pula de 70% para 92% vê só o de 90%. 75% = 45/60 e 90% = 54/60 (`ceil` do limite). Sem componente visual
      novo: os avisos usam o `.hud-aviso` que já existia, e a devolução usa a `.recompensa-linha` do prêmio.
- [x] Testes: `tests/js/orcamento-avisos.test.mjs` (6): faixas, sem repetir na mesma faixa, 90% marca o 75%,
      último turno, dia novo libera, sem teto ou sem restante não avisa, chip 61/60 com o rótulo honesto.
- [x] Gates: `node --test tests/js/*.test.mjs` 662/662; `scripts/catraca.py` exit 0; pytest de `test_novato_fluxo`,
      `test_peso_do_front`, `test_cota_chip`, `test_limite_ia_visivel` e `test_orcamento_valvula3` com 67 passed.
      Nenhum Python mudou.
- [x] PR draft **#830**.

## Checkpoint — Parte 5b: válvula 4, custo estimado (31/12, conta 3, branch `caju/cartao72-custo-missao`, empilhada na 5a)

- [x] `app/estimativa_turnos.py` (novo): o cálculo único. A duração escrita (`span`) vira `{min, max, noites, etapas}`.
      Começar fica em 0 (a abertura não cobra desde o #612), a resolução em 1 a 3 (o desfecho; o "Encerrar" aparece
      no 3º turno) e as rodadas ficam com o resto. O piso é o escrito. O teto é o escrito × 1,4, calibrado pela
      medição da Sol (Feira: 12 escrito, 17 real). Campanha de noites estima uma noite, que é uma sessão por dia.
- [x] `app/rotas_sagas.py`: o cartão da missão (`/api/missoes`) ganha `turnosEstimados`.
- [x] `static/cota.js`: `textoCustoMissao(e, v)` escreve o custo por etapa e o "cabe hoje" contra o que resta. "Não
      cabe" não barra: avisa que a missão começada vai até o fim (válvula 1). `static/aventuras.js`: a linha é escrita na
      hora de abrir a janela da missão (`detalhe`), no parágrafo da duração, com o saldo do momento.
- [x] **Texto desatualizado corrigido:** a confirmação de começar dizia "Isso gasta 1 turno com narrador: o mestre
      narra a abertura", mas a abertura não cobra desde o #612. Agora diz "A abertura não gasta turno com narrador: os
      turnos contam a partir da sua primeira ação." Dois testes fixavam a frase antiga (`test_missao_polimentos`,
      `test_textos_f2_estrutura`). As asserções continuam as mesmas (a confirmação, o "restam" e o vocabulário
      "turno com narrador"), só com o texto novo. Divergência nomeada no PR.
- [x] Testes: `tests/test_orcamento_custo_missao.py` (14: piso e teto, soma das etapas = total, longa > curta,
      noites, sem número não inventa, todo o catálogo tem estimativa, o cartão traz a mesma estimativa) e mais 2 em
      `tests/js/orcamento-avisos.test.mjs`.
- [x] Gates: JS 664/664; `ruff check` limpo; `scripts/catraca.py` exit 0.
- [x] Vizinhança (todo teste que toca `/api/missoes`, `aventuras.js` ou `rotas_sagas`): 1318 passed e 1 failed.
      A falha, `test_cartao324_regua_nivel`, fixa a linha dos fatos da missão terminando em `m.avisoNivel]`. A causa
      era minha: eu tinha posto o custo dentro de `fatos`. O custo saiu de lá e passou para o `detalhe`, e o teste
      ficou intocado. Rodada de novo com os afetados: 36 passed. JS 664/664.
- Não capturei a tela: é uma frase a mais num parágrafo que já existia na janela da missão (`p.muted`), sem
  componente novo.
- [x] Push e PR draft empilhado sobre o #830.
- Fica para a parte 6: a itemização no desfecho (anunciado × real por etapa). O mundo já tem o que ela precisa
  (`turnosNaMissao` e `turnosDesfecho`: rodadas = turnosNaMissao − turnosDesfecho, resolução = turnosDesfecho); falta
  guardar a estimativa no começo da saga e mostrar no fim.
