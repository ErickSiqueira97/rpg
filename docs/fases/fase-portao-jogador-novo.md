# Fase — Portão do jogador novo (PR1: motor)

Brief: `~/workspace/proactivity/portao-jogador-novo-20-12/brief.md`, valendo a **decisão final do Erick
(20/12/2026, 18:04) — sequência estrita**. Base: main `66b7764c`. Branch `caju/portao-jogador-novo`.

## A regra

Herói sob o portão = `criadoNaGuilda` e sem rank (com `PROVA_DISPONIVEL` ligado). Herói antigo e herói com
rank ficam fora.

1. Pré-descoberta: só `farol-de-vespera`.
2. Descobriu a Guilda (`guilda.descobriu_guilda`, sem estado novo): só `prova-da-guilda`.
3. Passou na Prova (tem rank): regras atuais.

Missão começada (`comecada=True`) nunca trava.

## Passos

- [x] 1. Documento da fase.
- [x] 2. `guilda.descobriu_guilda`, `guilda.sob_portao`, `guilda.liberada_no_portao` e o ramo do portão em
      `acesso(..., roteiro_id=)`.
- [x] 3. Chamadores passam o id (início solo/saga/rotina e cartões em `rotas_sagas.py`, mesa em
      `mesa_missoes.recusa`, campanha em `grupo.py`, campanhas do catálogo em `aventuras.py`).
- [x] 4. `STARTER.rank_minimo = "E"`.
- [x] 5. Sugestão invertida em `/api/missoes` (`_roteiros_e_sugerida`) e trava de sequência da Prova.
- [x] 6. Rotinas fechadas pro herói sob o portão (`rotina.oferta_do_dia` devolve `[]`).
- [x] 7. Testes de aceite `tests/test_portao_jogador_novo.py` (11) + testes antigos atualizados à regra nova.
- [x] 8. Suíte completa: 3580 passaram, 22 pulados, 1 falha, `test_carga.py::test_cem_jogadores_simultaneos`
      (p95 de latência), que **também falha na main `66b7764c`** nesta máquina (p95 de 34,6 s contra teto de 30 s):
      é o ambiente, não este diff. `ruff check app` limpo; `scripts/catraca.py` exit 0 (55 funções acima de 12,
      mypy 0, nenhum teto mexido).

## Desenho do ramo em `acesso()`

```
adm or comecada                -> liberada (adm: conta ADM, emenda de 19:04; comecada: regra de sempre)
sob_portao(sheet)              -> liberada sse roteiro_id == liberada_no_portao(sheet)
                                  (Farol antes de descobrir a Guilda; Prova depois). Sem roteiro_id: bloqueia.
                                  faltam = ["concluir a primeira missão"] ou ["fazer a Prova da Guilda"]
                                  sob_portao = PROVA_DISPONIVEL and sem rank (antigo OU novo, emenda de 19:04)
rank_minimo None               -> liberada
sem rank e sem Prova no jogo   -> liberada, menos contrato (regra legada da Fase 2)
rank insuficiente              -> como hoje
```

(Desenho original do PR1 tinha `rank_minimo None / antigo -> liberada`; a exceção do herói antigo saiu na
emenda abaixo.)

## Desvios declarados

- **Código do 409 da Prova antes da descoberta:** sai do próprio `acesso()` (ponto único), com
  `codigo="rank_insuficiente"` e `faltam=["concluir a primeira missão"]`, na mesma função
  (`_roteiro_liberado`) e logo antes do 409 `prova_feita`. Não criei código novo.
- **`app/herois_prontos.py`:** o "Jogar agora" abria a Prova direto num herói recém-criado — com o portão
  isso daria 409. Passa a abrir o Farol (`STARTER.id`). Fora da lista de arquivos do prompt, mas sem isso o
  fluxo de 1 toque quebrava.
- **`sob_portao` respeita `PROVA_DISPONIVEL`:** com a Prova desligada não há portão (ninguém fica preso sem
  caminho pro rank). Os testes sem `@pytest.mark.guilda` seguem a regra legada, como antes.
- **Prova fora do quadro pré-descoberta:** em `/api/missoes`, antes da descoberta a Prova não aparece (como
  pra quem tem rank); o Farol vem primeiro e é a sugerida.
- **`app/seguranca.py` e `app/rotas_conta.py`:** os acertos de `acesso(` eram falsos positivos
  (`tentativas_acesso`, `tocar_ultimo_acesso`). Nenhum chamador precisou ser excluído do ramo.
- **Testes antigos atualizados** (a regra mudou por decisão do Erick, não afrouxados — cada um ganhou a
  asserção do estado seguinte): `test_guilda_quadro.py`, `test_design_d1.py`, `test_campanha_trava_rank.py`,
  `test_guilda_prova.py`, `test_guilda_jornada.py` (joga o Farol antes da Prova), `test_fase2_frente_e.py` e
  `test_playtest_1512.py` (gravam o feito do Farol antes da Prova).

## Adendo: emenda do Erick (20/12/2026 19:04), régua única

**Decisão do Erick:** sem exceção para o herói antigo. Todo herói segue a mesma régua: com rank, o rank decide;
sem rank (antigo ou novo), o portão (Farol, depois a Prova). Quem joga livre é a **conta ADM**, para o
playtest do dono, e não a marca do herói.

O que mudou:

- `app/guilda.py`: `sob_portao()` não olha mais `criadoNaGuilda`; `acesso()` perdeu o ramo
  `heroi_antigo and not contrato` e ganhou `adm=` (libera tudo). `heroi_antigo()` e `resumo()["heroiAntigo"]`
  ficaram, mas só informam. Com `PROVA_DISPONIVEL` False (testes legados), herói sem rank só esbarra em
  contrato, como antes.
- `adm` sai de `app.admin.eh_admin` / `ADMIN_USUARIOS` (já existia, nada novo de config) e é encanado em
  `app/rotas_sagas.py` (`_adm`: criar saga, `/api/campanhas`, `/api/aventuras`, `/api/missoes`),
  `app/aventuras.py` (`campanhas`/`catalogo`), `app/mesa_missoes.py` (`recusa`) e `app/grupo.py`
  (`_dono_adm`: a conta dona de cada herói da mesa, por assento).
- `static/carrossel.js` (`acessoRank`): o espelho no cliente segue a régua única (sem rank: fechada). O cliente
  não sabe da conta ADM; o servidor segue juiz.
- `static/aventuras.js` + `static/ux.css`: o banner antigo da Prova (`avisoDaProva`, `.aviso-prova`) saiu. O
  `static/app.js` não tinha banner: `FALTA_PROVA`/`irAGuilda` ficam porque servem ao botão "Ir à Prova" do
  cartão e à faixa da Guilda.
- Testes: `test_portao_jogador_novo.py` ganhou os casos D (antigo sem rank segue o portão; antigo com rank
  segue o rank; saga começada não trava; ADM libera tudo, e só pela marca da conta). `test_guilda_quadro.py`,
  `test_campanha_trava_rank.py`, `test_prova_um_aviso.py` e `test_design_d1.py` foram para a regra nova, cada
  um com a asserção do estado novo (o herói antigo agora é recusado com 409, o banner não existe mais).

**Correção a mais (commit separado):** `tests/test_ux5_bugs.py::test_campanha_calcula_o_bloqueio_pelo_rank_do_heroi_escolhido`
ainda exigia o filtro do banner removido. Agora confere que o banner saiu e mantém a checagem do cadeado
(`c.liberada === false -> "bloqueada"`). O teste não ficou mais fraco: ele segue a decisão do Erick.

**Resultado dos testes (venv-verif, TMPDIR=tmp-testes):**

- Focados (`test_portao_jogador_novo`, `test_guilda_quadro`, `test_campanha_trava_rank`, `test_prova_um_aviso`,
  `test_design_d1`): **47 passaram**.
- Vizinhança (70 arquivos que citam guilda/rank/carrossel/aventuras/grupo/mesa_missoes/admin/aviso): 692
  passaram e 1 falhou (o `test_ux5_bugs` acima). Depois da correção, `test_ux5_bugs.py` passou 4/4.
- `ruff check app` limpo; `scripts/catraca.py` exit 0 (55 funções acima de 12, mypy 0, nenhum teto mexido).
  Obs.: a catraca chama `ruff` pelo PATH; rodei com `venv-verif/bin` no PATH.
- A suíte completa **não** rodou de novo nesta sessão (a última completa é a do passo 8, antes da emenda).

**Nota de histórico:** o commit `2c420ea` (guilda) leva o `test_campanha_trava_rank.py` inteiro, inclusive a
asserção de "sem banner", que só passa com `39a2c1c`. No topo, tudo verde.

Commits da emenda: `2c420ea` (guilda/ADM), `39a2c1c` (banner), `fa376d0` (test_ux5), e este adendo.

## Checkpoint

PR1 + emenda de 19:04 concluídos e commitados. Pronto para o coordenador revisar, rodar a suíte completa no CI,
empurrar e abrir o PR (sem push daqui).

## Rodada de 21/12: testes de tela vermelhos do PR #328

### Merge da main (`86c54e2`, main `3356093`)

- **Conflito único: `static/aventuras.js`.** A branch tinha tirado `FALTA_PROVA` (o banner da Prova saiu na emenda) e a
  main acrescentou `QUEDA` (modo único) na linha seguinte. Ficaram os dois comportamentos: sem banner e com o aviso da queda.
- `app/rotas_sagas.py` mesclou sozinho; conferido: `_roteiro_liberado(..., adm=)` do portão e `_mundo_da_saga` sem `body`
  da main convivem. `app/rotina.py` e `app/contratos.py` não foram editados nesta rodada.

### As "2 falhas" são uma só, contada duas vezes

No head `1f75cb1`, o único job vermelho é `testes de tela`, que roda duas vezes (evento `push`, job 156434912145, e evento
`pull_request`, job 156435046868). O conector não dá o log do job, então o passo foi identificado por reprodução.

**Causa: o script `checar-aventuras.mjs` codificava a regra anterior ao portão.** Não é a main nova nem o ambiente.

| Árvore | `checar-aventuras.mjs` |
|---|---|
| main limpa `3356093` | 211 OK, 0 falhas |
| head do CI `1f75cb1` (antes do merge) | 203 OK, **8 falhas** |
| branch mesclada `86c54e2`, script antigo | **as mesmas 8 falhas** |
| branch com `9e37a76` | 226 OK, 0 falhas |

As 8 falhas:

1. Seis vezes "rank E ... (faltam prova-da-guilda)" (3 tamanhos x 2 visões): o herói recém-criado não vê a Prova antes do
   Farol, que é a regra do Erick.
2. "Iniciar cria a aventura (1 → 1)": o script ia à Guilda iniciar a Prova com esse mesmo herói.
3. "os 2 votos ficam à vista": cascata da anterior. A captura mostra a folha "Missão salva", aberta pelo "Iniciar",
   por cima dos botões de voto.

**Divergência nomeada: teste migrado, não afrouxado.** A Prova só é dispensada da lista do herói que ainda não concluiu o
Farol, e nesse caso o script agora exige que ela NÃO apareça e que só o Farol esteja aberto. Um herói novo, com o Farol
concluído (gravado no banco local, porque o narrador falso não fecha missão), cobre o resto: todos os ranks completos, Prova em
primeiro e única aberta, caminho da Guilda e "Iniciar" criando a saga da Prova.

### Falhas intermitentes vistas só localmente

Apareceram com a máquina carregada (carga 5 a 10) e não se repetiram:

- `checar-ci` "#lobby aparece": 2 na branch e **3 na main limpa** (rodadas em paralelo). Provada como ambiental.
- `checar-aventuras`, nas partes "Iniciar" depois do Farol e "abandonar": uma falha cada, com a carga entre 6 e 19. O script
  dava um tempo fixo (2,5 s e 0,9 s); agora espera a mesa e o cartão aparecerem, com as mesmas asserções. Uma rodada também caiu
  por `page.goto` estourar 8 s (carga 19).
- `checar-duelo-ao-vivo` "aceitar abre a tela do duelo para B" e `checar-aventuras` "saguão com 8 assentos" (412): uma vez cada,
  só na branch, verdes ao repetir. **Não têm prova na main**; a suspeita é a espera fixa dos scripts. Se voltarem no CI, investigar.

### Publicação: por que `FALTA_PROVA` voltou (`1c7f882`)

O `push-files` cria um commit comum, sem a main como pai. Publicar o resultado do merge assim deixaria o PR em conflito em
`aventuras.js` (simulado com `git merge-tree`), e o CI de `pull_request` não roda com conflito. A constante volta, **sem uso**,
à linha onde a main a tem; o banner continua fora. Com isso vão só os 3 arquivos desta frente sobre `1f75cb1`, e o merge simulado
com a main dá a mesma árvore testada aqui. Limpeza pendente: tirar a constante depois que o PR entrar.

### Placares desta rodada

- **Telas (os 5 scripts do CI, branch mesclada):** `checar-ci` 227 OK, `checar-duelo-ao-vivo` 16, `checar-termo-a1` 33,
  `checar-aventuras` 226, `checar-herois-tecnicas` 35; 0 falhas.
- **`checar-aventuras` na versão final do script:** 226 OK e 0 falhas nas duas árvores que o CI vai ver, a mesclada
  (`pull_request`) e a publicada sobre `1f75cb1` (`push`). Nesta última, `checar-herois-tecnicas` também: 35 OK.
- **Vizinhança Python (154 arquivos, sem `test_carga`):** 2453 testes, todos verdes, somando as partes (as duas primeiras
  bateram no limite de 25 min por lentidão da máquina e o restante rodou à parte).
- `test_jornada_de_e_ate_s_pela_api` leva 799 s aqui e 784 s na main limpa: é a máquina, não o portão.
- **JS:** 276/276. **`ruff check .`** limpo. **Catraca** exit 0 (55 funções acima de 12, mypy 0).
- A suíte completa fica para o CI.
