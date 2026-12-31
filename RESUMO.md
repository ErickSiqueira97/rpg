# RESUMO: Torre Infinita, PR 10 (a leitura do ranking Solo e Grupo)

Branch `caju/torre-pr10-ranking`, empilhada no head do PR 09 (`382da25`, com a pilha 01–09 inteira). Commits locais,
**sem push e sem PR**: a publicação é da mesa. Documento da fase: `docs/fases/fase-torre-pr10-ranking.md`.
Checkpoint: **frente concluída**.

Commits: `09fdcf3` (doc da fase), `817e176` (módulo), `80c1024` (testes), o checkpoint e o commit deste RESUMO.

## Arquivos

- **Novos:** `app/torre_ranking.py`, `tests/test_torre_ranking.py` e o doc da fase.
- **Não mudaram:** a store, a gravação dos recordes (PRs 06/08), o motor, os rankings da casa. O módulo só lê.
- **Sem rota:** a Torre ainda não tem serviço nem rota nenhuma (subir, agir, votar: tudo é do PR 11). Uma rota só do
  ranking ligaria um serviço no `main.py` antes dos outros, então as funções ficam prontas para o PR 11 e a rota fica
  com ele. Os rankings da casa têm rota fina (`/api/rankings/{ranking}`); o PR 11 pode seguir esse molde.

## Como funciona (`app/torre_ranking.py`)

- **`quadro(store, modalidade, temporada=None, *, liga=None, limite=100, dono_id=None)`**: o quadro Solo ou Grupo.
  - O formato é o da casa (`app/rankings.py`): `total`, `linhas` (até `limite`, teto `TOPO = 100`), `eu` (a linha
    do dono pedido, **mesmo fora do topo**) e `euForaDoTopo`.
  - Sem temporada pedida, usa a corrente da liga (`temporada_corrente(liga)`, o "mesmo relógio das ligas" do
    desenho). Antes da 1ª temporada, o quadro vem vazio com `temporada: None`, como a Liga da casa.
- **A ordem** (`chave_de_ordem`): andar maior → menos turnos → data mais antiga. Os turnos e a data são os gravados
  no recorde: a leitura não recalcula nada (R10).
- **Solo × Grupo:** a consulta filtra pela modalidade e confere de novo, na junção, que a subida de onde o recorde veio
  é da mesma modalidade. Um recorde "solo" escrito por fora da store, apontando para a subida de uma mesa, fica de
  fora (testado com `INSERT` direto).
- **`quadro_historico(store, modalidade, ...)`**: o painel de todos os tempos que o desenho pede. É o melhor recorde de
  cada dono entre todas as temporadas, e cada linha diz de qual temporada ele é.
- **`posicao(store, modalidade, dono_id, temporada)`**: o "em que lugar estou", a linha do dono com `de` (o total).
- **O que cada linha carrega** para o PR 11 montar o painel sem voltar ao banco:
  - `posicao`, `modalidade`, `temporada`, `donoId`, `andar`, `turnos`, `data`, `subidaId`, `motivo` (queda, recuo
    ou conclusão) e `voce`;
  - no Solo, `heroi`: id, nome, usuário, classe, Via, nível e faixa (o rank da Guilda pelo nível);
  - no Grupo, `mesaId`, `elenco` (cada herói com os mesmos campos, **na ordem dos assentos**, inclusive quem caiu ou
    recuou) e `tamanho`;
  - `descansos`: a trilha da subida do recorde. No solo, o `descanso` do PR 04. No grupo, a `votacao_descanso` do
    PR 09, com `descansou`/`seguiu` e a contagem dos votos;
  - `nosMarcos`: para cada marco vencido (5, 10, 15…), o que houve no intervalo seguinte. No solo é `descansou` ou
    `nao_descansou`. No grupo é `descansou`, `seguiu` ou `sem_votacao`. Na conclusão no topo não há intervalo depois
    do último marco, e ele fica de fora.
- **Decisão aberta nº 4, pronta sem exibição:**
  - `quadro_por_participante`: cada herói com o melhor resultado de grupo dele, a melhor mesa em que está no elenco,
    na ordem do quadro Grupo;
  - `posicoes_do_heroi`: o herói nos dois quadros, a linha Solo dele e as linhas de Grupo das mesas em que esteve.

  As duas derivam do elenco gravado, sem tabela nova. Exibir é do Erick/PR 11. O quadro Grupo segue o desenho: é da
  mesa, com o elenco visível.

## Leituras (nomeadas, da mesa)

1. **O `dono_id` fecha a ordem** quando andar, turnos e data empatam no mesmo segundo. O desenho não tem um quarto
   critério, e sem ele a posição poderia trocar entre duas leituras.
2. **A temporada (decisão aberta nº 7):** a subida vale pela temporada em que **abriu**, porque é o que a store grava.
   A leitura só respeita. Testado: a subida aberta na T1 e encerrada 60 dias depois fica no quadro da T1, e o quadro
   da T2 vem vazio.
3. **O id da temporada:** `temporada_corrente` devolve o id da liga (`temporada-N`). Hoje ninguém abre subida com
   temporada de verdade (os testes usam `torre-temporada-1`). **Gancho do PR 11:** o serviço que abre a subida tem que
   gravar o mesmo id que o painel lê (`temporada_corrente(liga)`). Senão o quadro da temporada corrente vem vazio.
4. **Um herói é uma linha no Solo**, e não uma conta. O desenho diz "herói", e o PR 06 grava o dono = o herói. Uma
   conta com três heróis pode aparecer três vezes. Os rankings da casa são por conta (o melhor herói).
5. **Por participante, as posições são seguidas:** dois heróis da mesma mesa ficam lado a lado, em posições seguidas
   na ordem dos assentos, sem empate de posição. Se o Erick quiser exibir, ele decide se dividem a posição.
6. **A ordem é feita em Python, sobre o quadro inteiro da temporada**, como nos rankings da casa. No piloto isso basta.
   Com milhares de recordes, dá para passar o `ORDER BY andar DESC, turnos, alcancado_em, dono_id` + `LIMIT` para o
   SQL sem mudar a interface.

## Faltas de fonte e furos da gravação (nomeados, não corrigidos: fora do escopo)

- **A ficha é a atual, não a da época.** O recorde guarda só os ids do elenco. Nome, classe, Via e nível vêm da ficha
  de hoje. Um herói que subiu de nível aparece com o nível novo ao lado de um recorde antigo. Para congelar isso, a
  gravação (PRs 06/08) teria que guardar o retrato no `elenco_json`, sem migração: o campo é JSON.
- **"Empurrou" não tem fonte.** O empurrar do desenho (só 1 PE e bônus de prestígio) não foi implementado (PR 04,
  divergência 3, e PR 09). O que existe e é lido:
  - no grupo, a votação reprovada (`seguiu`);
  - no solo, a ausência do descanso (`nao_descansou`).

  O solo não grava a recusa: "não quis descansar" e "fechou a aba no intervalo" se confundem.
- **A "data" é o fim da subida, não a chegada ao andar.** O `alcancado_em` é o `now` da gravação do recorde, isto é,
  do encerramento. Um exemplo: duas subidas chegam ao 10 com os mesmos turnos. A que chegou primeiro, mas encerrou
  depois (recuou mais tarde), perde o desempate. Para o desempate "quem chegou primeiro" ser exato, a gravação teria que
  guardar o momento da vitória do andar mais alto.
- **A mesa é o `mesa_id`, não o elenco.** O desenho diz que o recorde é "daquela subida daquela mesa, identificada pelo
  elenco que a começou". Na store, o dono é a mesa: se a mesma mesa sobe de novo com outro elenco, os dois disputam o
  mesmo lugar, e só o melhor fica, com o elenco dele. Se o Erick quiser uma linha por elenco, o `dono_id` do grupo
  passa a ser mesa + elenco, e isso muda a gravação do PR 08.
- **A mesa não tem nome** (a tabela `grupos` não tem). O painel identifica a mesa pelo elenco, como o desenho pede.
- **Os turnos do grupo** são a contagem por rodada do PR 07, que é PROVISÓRIA (decisão aberta nº 5). A leitura usa o
  que está gravado.
- **Título cosmético do topo** ("Vigia do 40º Andar"): fica para o PR 11 ou para depois. A leitura já dá a posição 1
  de cada quadro.

## Verificação

Ambiente: `../venv-verif/bin` e PostgreSQL 16 descartável (pgserver, UTF8) em `RPG_TEST_POSTGRES_URL`.

- `tests/test_torre_ranking.py`: **22 verdes** (11 × SQLite e PG), 0 pulados. Os testes provam:
  - a ordem completa com os três desempates e o quarto que só estabiliza, nos dois quadros;
  - Solo × Grupo sem vazamento, inclusive o recorde forjado por fora da store;
  - a temporada pedida, a corrente por padrão, antes da 1ª temporada, o histórico, e a subida que vale pela
    temporada em que abriu;
  - o quadro reflete que o recorde só troca por resultado melhor (andar menor, empate total e mais turnos não trocam;
    menos turnos troca e passa o outro);
  - a posição no meio do quadro e fora do topo (`eu`, `euForaDoTopo`, `posicao` com `de`) e o limite no teto 100;
  - o elenco do grupo na linha (assentos, classe, nível, faixa), a leitura por participante e `posicoes_do_heroi`;
  - de ponta a ponta, com lutas de verdade:
    - **solo:** vence o 5, descansa e recua; a linha leva o descanso no marco;
    - **grupo:** vence o 5, vota 1×2 e recua; a linha leva `seguiu` com a contagem.
- **Mutação**, tirando uma peça de cada vez (todas derrubam pelo menos 1 teste):

  | Peça tirada | Testes que caem |
  | --- | --- |
  | Menos turnos vira mais turnos | 3 |
  | Sem desempate pela data | 2 |
  | Sem conferir a modalidade da subida | 1 |
  | Sem filtro de temporada | 2 |
  | `eu` fora do topo some | 1 |
  | Histórico sem o melhor por dono | 1 |
  | Andar do descanso solo sem o −1 | 1 |
  | Temporada corrente ignorada | 1 |
  | Votação lida sempre como descanso | 1 |
- Torre ×10 (`tests/test_torre*.py`), SQLite + PG: **251 verdes**, 0 pulados. O PR 09 tinha 229; os 22 a mais são
  deste PR.
- Rankings e liga do jogo (`test_rankings_api`, `test_rankings_vitrine`, `test_emblemas_ligas`, `test_liga_motor`,
  `test_liga_mesa`, `test_liga_duelo`, `test_fase1d_rank_liga`), SQLite: **55 verdes**.
- `ruff check .`: limpo. `python scripts/catraca.py`: **exit 0** (54 funções acima de 12, nenhuma nova; mypy do motor
  com 0 erros).
- A suíte completa não foi rodada: o veredito completo é o CI. O job PG do `ci.yml` ainda não lista os arquivos da
  Torre (é assim desde o PR 02), e o lado PG foi provado localmente.
- Não há item da Torre no `docs/mapa-do-que-falta.md`, então não há `[x]` para marcar.

## Ganchos para o PR 11

- A tela chama `quadro(store, "solo" | "grupo", liga=liga, dono_id=...)` e `quadro_historico(...)`. O dono é o herói
  no Solo e a mesa no Grupo. `posicao` e `posicoes_do_heroi` servem para "minha posição".
- A abertura da subida grava `temporada_corrente(liga)` (leitura 3).
- A rota, se houver, segue o molde de `app/rankings.py` (autenticada, `Cache-Control: no-store`, `limite`).
- Exibir ou não o quadro por participante (decisão nº 4) é do Erick.

---

<!-- RESUMO anterior, vindo do PR 09 (#415, squash ae35ba4d na main), preservado sem alteração no replay do PR 10 de 26/12 -->

# RESUMO: Torre Infinita, PR 09 (descanso por votação no grupo)

Branch `caju/torre-pr09-votacao`, empilhada no head do PR 08 (`90cb0da`, com a pilha 01–08 inteira). Commits locais,
**sem push e sem PR**: a publicação é da mesa. Documento da fase: `docs/fases/fase-torre-pr09-votacao.md`.
Checkpoint: **frente concluída**.

Commits: `9f01f25` (doc da fase), `4539e8e` (módulo e ganchos), `8f9fbcb` (testes), o checkpoint e o commit deste
RESUMO.

## Arquivos

- **Novos:** `app/torre_grupo_descanso.py`, `tests/test_torre_grupo_descanso.py` e o doc da fase.
- **Mudaram (só ganchos):**
  - `app/torre_grupo.py`: `abrir_andar` recusa abrir com a votação aberta e, antes de trocar o combate, completa a
    trilha da votação (idempotente).
  - `app/torre_grupo_saida.py`: depois de um recuo, `recuar` chama `apurar`. O voto de quem recuou deixa de contar,
    e a votação fecha se os que ficaram já votaram.
- **Não mudaram:** o solo (`torre_motor.descansar` segue recusando o grupo, e há teste para isso), o Poço (barrado
  nos dois modos), a store e as mesas.

## Como funciona (`app/torre_grupo_descanso.py`)

- **`votar(store, subida, herói, descansar: bool, now=)`:**
  - Só vale no intervalo depois de uma vitória, sem queda pendente na mesa e para quem está `ativo`.
  - O voto mora no `combate_json` (`votacao`) e é gravado com a revisão. Com dois votos ao mesmo tempo, um grava e o
    outro relê e tenta de novo (testado com duas conexões).
- **A apuração** vem na mesma gravação do último voto que falta.
  - Aprovada, cada ativo recebe `torre_motor.valores_do_descanso`, a função do PR 04, reusada: +25% do PV máximo
    **dele** (piso) e +2 PE, com os tetos dele. O valor vai para o combate e para o participante, juntos.
  - O próximo andar entra com esses valores (testado).
- **`decidir(votos)`:** maioria simples, empate descansa, e cada voto pesa 1, o do anfitrião também (R09). Os casos do
  checklist estão testados: 1×1 descansa, 1×2 segue, 2×2 descansa, 4×4 descansa.
- **`votacao(subida)`:** a leitura para o PR 11, com eleitores, votos que contam, quem falta, se está aberta e o
  resultado.
- **`apurar(store, subida, now=)`:** fecha a votação se todos os ativos já votaram. É a chamada do recuo.
- **Trilha** (para o PR 11 mostrar), com chave do intervalo, então repetir não duplica:
  - `voto_descanso`: um por herói, com o voto e o intervalo;
  - `votacao_descanso`: eleitores, votos, contagem, resultado, ignorados, intervalo, andar vencido e regra;
  - `descanso`: um por herói que descansou, com o PV/PE de antes e de depois.

  A trilha é gravada depois da subida e refeita a cada chamada e antes de abrir o próximo andar. Assim, um processo
  que cai entre as duas gravações não perde a história.

## Leituras (nomeadas, da mesa)

1. **A votação se resolve quando todos os ativos votaram**, não quando o resultado já está matematicamente certo. O
   desenho e o checklist não dizem nada sobre isso. A mesa é síncrona, como nas mesas do jogo.
2. **Votação fechada gasta a vez do intervalo**, aprovada ou não. A mesa não vota de novo até passar.
   - Leio isso do desenho: ele fala de **uma** decisão da mesa no andar de descanso ("a mesa vota: descansar ou
     empurrar").
   - Testado: depois de fechada, um voto novo é recusado ("uma vez por intervalo"), e no intervalo seguinte a mesa
     vota de novo.
3. **Voto dado não muda.** Repetir o mesmo voto não grava nada (a revisão não sobe) e conta uma vez só. Um voto
   diferente do mesmo herói é recusado. É a leitura conservadora do "voto persistido" do checklist.
4. **Quem saiu não vota nem descansa**, com recusa explícita para quem caiu ou recuou.
   - Os eleitores são os ativos **na hora da apuração**. Se alguém recua com a votação aberta, o voto dele vira
     `ignorados`.
   - Testado: com o voto dele, o resultado seria 1×2 (seguir). Sem ele, fica 1×1 e a mesa descansa.
5. **Com queda pendente não há votação.** Isso vale no meio da luta e depois de uma vitória com alguém caído: a queda
   é aplicada antes, como no recuo e no próximo andar.
6. **Com a votação aberta, o próximo andar não abre.** Sem nenhum voto, o andar abre (a mesa seguiu sem votar). Se a
   interface exige a votação antes de abrir o andar é decisão do PR 11.

## O que espera decisão

- **Decisão nº 8 do Astra (voto de desconectado), do Erick — FECHADA em 25/12 e aplicada no acerto da mesa
  sobre o head novo do PR 08:** a votação tem prazo de 60s do primeiro voto (`PRAZO_DA_VOTACAO`). Vencido o
  prazo, ela fecha com os votos dados (sem voto = abstenção; maioria simples, empate descansa), o voto tardio é
  recusado e o próximo andar pode abrir. Sem nenhum voto, a votação nem abre.
- **Empurrar** não foi implementado. O desenho diz "só 1 PE, e o bônus de prestígio vai pro recorde da mesa", mas o
  brief manda que, na reprovação, ninguém descanse e o intervalo siga. É a mesma divergência 3 do PR 04 no solo
  (descanso em todo intervalo, e não "a cada 5"). Se o Erick confirmar o "a cada 5" e o empurrar, as duas mudanças
  ficam em `_conferir` e `_apurar_no_combate`.
- **PROVISÓRIO, herdado do PR 04:** o piso dos 25% (decisão aberta nº 1). A trilha grava
  `"arredondamento": "piso (provisório)"`.

## Ganchos para os PRs 10/11

- **PR 11:**
  - mostrar `votacao(subida)`, com quem falta e o resultado, e a trilha (`voto_descanso`, `votacao_descanso`,
    `descanso`);
  - decidir se a interface pede o voto antes de abrir o andar;
  - o botão "descansar" do grupo chama `votar`, nunca `torre_motor.descansar`.
- **PR 10:** nada novo. O "se descansou ou empurrou nos marcos" do painel pode ler a `votacao_descanso` da trilha.

## Verificação

Ambiente: `../venv-verif/bin` e PostgreSQL 16 descartável (pgserver, UTF8) em `RPG_TEST_POSTGRES_URL`.

- `tests/test_torre_grupo_descanso.py`: **30 verdes** (8 casos da regra + 11 × SQLite e PG), 0 pulados. Os testes
  provam:
  - maioria aprova e todos descansam com os valores certos, inclusive quem votou seguir, com os tetos de cada um;
  - maioria reprova e ninguém descansa;
  - empate descansa, sem peso do anfitrião;
  - a vez do intervalo, e a nova votação no intervalo seguinte;
  - voto duplicado e voto que muda;
  - dois votos ao mesmo tempo;
  - queda pendente;
  - quem caiu não vota;
  - o recuo com a votação aberta, nos dois sentidos;
  - o próximo andar com a votação aberta e sem nenhum voto.

  Os heróis dos testes são grimoristas, porque o espadachim tem `peMax` 0 e o +2 PE não apareceria.
- **Mutação**, tirando uma peça de cada vez (todas derrubam pelo menos 1 teste):

  | Peça tirada | Testes que caem |
  | --- | --- |
  | Empate segue | 7 |
  | Apurar antes de todos votarem | 10 |
  | O voto de quem saiu conta | 2 |
  | Sem os tetos | 4 |
  | Votar com queda pendente | 1 |
  | Votação fechada reabre | 1 |
  | Voto muda | 1 |
  | `abrir_andar` com a votação aberta | 1 |
  | O recuo não apura | 1 |
- Torre ×9 (`tests/test_torre*.py`), SQLite + PG: **229 verdes**, 0 pulados. O PR 08 tinha 199; os 30 a mais são
  deste PR.
- Mesas e Krampus (`tests/test_*mesa*.py`, `tests/test_*krampus*.py`, 14 arquivos, SQLite): **121 verdes**.
- `ruff check .`: limpo. `python scripts/catraca.py`: **exit 0** (54 funções acima de 12, nenhuma nova; mypy do motor
  com 0 erros).
- A suíte completa não foi rodada: o veredito completo é o CI. O job PG do `ci.yml` ainda não lista os arquivos da
  Torre (é assim desde o PR 02), e o lado PG foi provado localmente.
- Não há item da Torre no `docs/mapa-do-que-falta.md`, então não há `[x]` para marcar.

---

<!-- RESUMO anterior, vindo do PR 08 (#414, head a1f98f86), preservado sem alteração no replay do PR 09 de 25/12 -->

# RESUMO: Torre Infinita, PR 08 (quedas e recuos em grupo + o Poço no solo)

Branch `caju/torre-pr08-grupo-saidas`, empilhada no head do PR 07 (`bc6c7eb`, com a pilha 01–07 inteira). Commits
locais, **sem push e sem PR**: a publicação é da mesa. Documento da fase: `docs/fases/fase-torre-pr08-grupo-saidas.md`.
Checkpoint: **frente concluída**.

Commits: `8286244` (item 0, o Poço no solo), `1b87012` (doc da fase), `2db2e88` (store: o andar da queda, a perda,
o encerramento e o recorde da mesa na saída individual; o alcance com queda pendente), `7756aef`
(`app/torre_grupo_saida.py` e os ajustes em `torre_grupo`), `87a011d` (testes), `ad5de0f` e `fd397c4` (checkpoints),
`ad9ead8` (docstring), mais o commit deste RESUMO.

**Retomada depois do restart do ambiente:** a sessão anterior parou antes das mutações e da vizinhança. A mudança não
commitada em `app/torre_store.py` (2 linhas a mais, 1 a menos) só atualizava a docstring do `torre_encerrar_subida`
(o recorde da mesa no grupo e o andar da queda por herói). Conferi o texto contra o código e commitei à parte
(`ad9ead8`). Ela não muda o comportamento. Toda a verificação abaixo foi refeita depois do restart, e nenhum placar
veio da sessão anterior.

## Arquivos

- **Novos:** `app/torre_grupo_saida.py`, `tests/test_torre_grupo_saida.py` e o doc da fase.
- **Mudaram:**
  - `app/torre_motor.py` (item 0): `_pede_restauracao` recusa `chamado.RESTAURAR` na subida solo, antes do motor e
    sem gravar nada. O teste fica em `tests/test_torre_continuidade.py`
    (`test_restauracao_do_poco_e_recusada_na_subida_solo`).
  - `app/torre_store.py`:
    - `_andar_de_saida` faz quem caiu sair no andar **da queda** (o `andar` do `combate_json`, quando o herói está
      em `caidos` ou com `quedaPendente`), e não no `andar_atual`. Vale em `torre_sair_participante` e em
      `torre_encerrar_subida`, por herói.
    - A saída individual ganhou `perda=`, a regra da metade na mesma transação.
    - Ela ganhou também `encerrar_se_vazia=`: o último a sair encerra a subida na mesma transação, com o recorde.
    - O recorde de grupo passa a ser gravado: o dono é a mesa, o elenco é quem começou e o andar é o mais alto vencido.
  - `app/torre_marcos.py`: `alcance_do_heroi` de quem ainda está `ativo` mas tem a queda pendente vai até o andar da
    queda − 1 (defesa em profundidade).
  - `app/torre_grupo.py`:
    - `quedas_pendentes` só conta quem ainda está `ativo`;
    - a `rodada` que vence o topo sem queda pendente conclui a mesa.
- **Fora da Torre nada mudou:** as mesas (`grupo_*`, `mesa_*`) estão intocadas, e o solo só mudou no item 0.

## Como funciona (`app/torre_grupo_saida.py`)

- **`cair(store, subida, herói, now=)`, a queda individual:**
  - Só vale para quem tem a queda pendente. O herói sai **sozinho**, com `PV_DA_QUEDA` = 1 e sem morte.
  - Ele perde a metade dos marcos abertos **dele** (`a_perder` do PR 06: teto da metade, perde os maiores), e o resto
    liquida.
  - A saída fica gravada no andar da queda.
  - A mesa segue com um a menos, e a escala gravada no PR 07 não muda (R08). Os recursos de quem ficou não são
    tocados (testado).
- **`aplicar_quedas(store, subida, now=)`** aplica todas as pendentes. Na **derrota do andar** (todos os que estão de
  pé caíram), a subida encerra numa transação só (`torre_motor.encerrar`, motivo `queda`): cada um sai com 1 PV e a
  metade **dele**, e o recorde da mesa é gravado com o andar mais alto vencido. Aplicar queda a queda chega ao mesmo
  fim, porque a última encerra.
- **`recuar(store, subida, herói, now=)`, o recuo individual:**
  - Só vale entre andares, e o herói guarda 100% dos marcos, com o PV/PE com que estava.
  - É recusado no meio da luta, quando há queda pendente na mesa e para quem caiu. A recusa diz "quem caiu já caiu"
    para quem tem a queda pendente e "já saiu pela queda" para quem já saiu por ela.
  - No topo, recuar conclui a mesa inteira.
- **`concluir(store, subida, now=)`, a conclusão no 20:**
  - Quem está de pé conclui com 100%, e o recorde da mesa fica com o 20.
  - A `rodada` chama a conclusão sozinha quando não há queda pendente. Com queda pendente, ela vem quando a última
    queda é aplicada (`_depois_da_saida`, que também libera o alcance dos marcos que esperavam, o gancho do PR 07).
- **Idempotência:** repetir a mesma saída devolve o mesmo `resultado` e não grava nada. Duas quedas ao mesmo tempo
  aplicam uma vez só (testado). Uma saída diferente da que já aconteceu é recusada.
- **A saída do anfitrião (R12)** é uma saída como as outras, e a mesa segue (testado com o anfitrião caindo).

## Divergências do brief (nomeadas)

1. **Item 0 num filtro irmão (`_pede_restauracao`), e não dentro do `_pede_descanso`.**
   - O `_pede_descanso` também é usado pela rodada do grupo. Se eu o estendesse, o grupo passaria a recusar a rodada
     inteira, em vez da resposta da maquinaria das mesas ("Na campanha em grupo, o Poço não responde").
   - Isso mudaria um teste do PR 07, e o brief diz "não mexa no que já funciona".
   - No solo, o efeito é o mesmo da extensão.
2. **A queda no grupo é aplicada por chamada explícita** (`cair`/`aplicar_quedas`), como o `torre_saida.cair` do solo,
   e não sozinha dentro da `rodada`. O serviço do PR 11 deve chamar `aplicar_quedas` depois de cada rodada com
   `caidos`.
3. **Recuo com queda pendente na mesa é recusado** (como `abrir_andar` e `concluir` já faziam). A queda vem antes, e
   isso mantém simples a ordem dos marcos.
4. **Não há `recuar_mesa`:** a mesa recua junta quando cada um recua, e o último encerra com motivo `recuo`.

## O que é PROVISÓRIO (decisões do Erick / do PR 10)

- O recorde da mesa: o dono é a `mesa_id`, o elenco é **quem começou** (inclusive quem caiu ou recuou) e o andar é o
  mais alto vencido (a derrota no 20 grava 19). A ordem do ranking e a decisão aberta nº 4 (grupo completo × cada
  participante) ficam para o PR 10.
- Decisão aberta nº 9 (o chefe e o último herói caem juntos), no grupo: mantive a leitura do PR 07, em que a mesa
  vence. Quem caiu nesse andar sai pela queda, sem o marco dele.

## Ganchos para os PRs 09/10/11

- **PR 09 (descanso por votação):** `torre_motor.descansar` continua recusando o grupo, e o Poço continua barrado nos
  dois modos.
  - O voto precisa considerar só quem está `ativo`. `torre_grupo.de_pe` já exclui quem saiu.
  - Com queda pendente, o descanso deve esperar a queda ser aplicada, como o recuo e o próximo andar.
- **PR 10 (ranking):** `torre_recordes` já recebe a linha de grupo, com `dono_id` = a mesa e o elenco por assento. O
  quadro Solo nunca recebe a de grupo. `recorde_da_mesa`/`resultado_da_mesa` são as leituras prontas.
- **PR 11 (serviço/interface):**
  - chamar `aplicar_quedas` depois da rodada;
  - mostrar `resultado` por herói (estado, PV, marcos liquidados/perdidos, Runas);
  - filtrar a linha "O Poço chama" (o achado do PR 07, ainda em aberto).
  - Os 3 pontos de entrada do PR 07 continuam abertos.

## Verificação (refeita do zero depois do restart)

Ambiente: `../venv-verif/bin` e PostgreSQL 16 descartável (pgserver, UTF8) em `RPG_TEST_POSTGRES_URL`. O cluster de
`/tmp` foi apagado no restart, então criei outro.

- `tests/test_torre_grupo_saida.py`: **22 verdes** (11 × SQLite e PG), 0 pulados. Os testes provam:
  - a queda individual: sai só ele, com 1 PV e a metade dele perdida, e a mesa segue sem reescala;
  - a armadilha: quem caiu no andar N não alcança o marco do N, só até N−1;
  - o alcance com a queda pendente;
  - a queda aplicada duas vezes, e quem não caiu não cai;
  - a queda dupla ao mesmo tempo;
  - o recuo com 100%, com a mesa seguindo;
  - a derrota de todos, de uma vez e queda a queda;
  - a conclusão no 20 para quem está de pé, com e sem queda pendente;
  - a saída do grupo não serve ao solo.
- **Mutação**, tirando uma peça de cada vez:
  - andar da queda = `andar_atual` derruba 2;
  - perda ignorada na saída individual derruba 5;
  - o último a sair não encerra derruba 2;
  - alcance sem a queda pendente derruba 1.
  - A árvore voltou limpa depois de cada uma.
- Torre ×8 (as 7 da pilha + esta), SQLite + PG: **199 verdes** (127 + 72), 0 pulados. Isso inclui o teste do item 0.
  O PR 07 tinha 175, e a diferença são os 22 novos mais os 2 do item 0.
- Mesas e Krampus (`tests/test_*mesa*.py`, `tests/test_*krampus*.py`, 14 arquivos, SQLite): **121 verdes**.
- `ruff check .`: limpo. O CI só roda `ruff check app`. O `ruff format --check` acusa arquivos, mas também acusa os
  que a frente não tocou (`app/torre_saida.py`, `app/mesa*.py`): o repo não segue o formatador.
- `python scripts/catraca.py`: **exit 0** (54 funções acima de 12, nenhuma nova; mypy do motor com 0 erros).
- A suíte completa não foi rodada: o veredito completo é o CI. O job PG do `ci.yml` ainda não lista os arquivos da
  Torre (como desde o PR 02), e o lado PG foi provado localmente.
- Não há item da Torre no `docs/mapa-do-que-falta.md`, então não há `[x]` para marcar.

---

<!-- RESUMO anterior, vindo do PR 07 (#413, head 0f9ab6ff), preservado sem alteração no replay do PR 08 de 25/12 -->

# RESUMO: Torre Infinita, PR 07 (subida em grupo: entrada e escala)

Branch `caju/torre-pr07-grupo`, empilhada no head do PR 06 (`9a73db4`, com a pilha 01–06 inteira). Commits locais,
**sem push e sem PR**: a publicação é da mesa. Documento da fase: `docs/fases/fase-torre-pr07-grupo.md`. Checkpoint:
frente concluída.

Commits: `c33f6f5` (doc da fase), `901f7dd` (`app/torre_grupo.py` e a escala na transação da abertura), `9dafd8b`
(testes), `265f79c` (teste reforçado pela mutação), `bdcc0d5` (checkpoint: leituras e ganchos), mais o commit deste
RESUMO.

## Arquivos

- **Novos:** `app/torre_grupo.py`, `tests/test_torre_grupo.py` e `docs/fases/fase-torre-pr07-grupo.md`.
- **Mudaram:**
  - `app/torre_store.py`:
    - `torre_abrir_subida(..., escala=)` grava o `escala_json` na mesma transação da abertura, e na trilha
      `abertura`. Só é aceito no grupo.
    - `torre_atualizar_subida(recursos=)` aceita a lista de participantes, gravados juntos com a subida.
  - `app/torre_motor.py`: a construção do participante saiu para `participante_da_ficha`. O comportamento do solo
    não mudou.
- **A maquinaria das mesas não mudou**: `grupo_*`, `mesa_escala` e `mesa_couraca` estão intocados. A Torre só lê a
  mesa e usa as peças que já existem.

## Como funciona

- **Entrada** (`abrir_subida_grupo(store, mesa_id, temporada=, now=)`):
  - A mesa é lida das tabelas da maquinaria (`grupos`/`grupo_membros`). Precisa estar em `lobby`, com os membros
    `aceito` com herói (na ordem dos assentos), o anfitrião sentado e de 2 a 8 heróis. Convite pendente não sobe.
  - Cada herói entra com a ficha real, PV/PE cheios e o retrato dos consumíveis da própria mochila (a regra do PR 04,
    por participante).
  - A escala é a linha da tabela da casa para n heróis (`escala_da_mesa(n)`: vida do chefe ×, CA +, dano +, capangas
    a mais, vida do capanga ×, teto de reforços). Ela é gravada uma vez, na mesma transação.
  - A trava do PR 02 vale cruzada: herói numa subida solo ativa barra a abertura inteira (`ParticipacaoAtiva`, nada
    gravado), e o contrário também.
- **Andar** (`abrir_andar`):
  - O guardião é montado como no solo e escalado com os **números gravados** (`escalar_guardiao`), nunca com quem
    está de pé agora nem com a tabela viva.
  - Os capangas da escala entram, e as escoltas do roteiro continuam fora (R16).
  - O `n` da mesa fica o da entrada, como o `n` fixo do ato nas mesas.
  - Cada herói de pé entra com o PV/PE, os consumíveis, a ficha da luta e o estado que atravessa do andar anterior,
    cada um com o seu.
- **Rodada** (`rodada(store, subida_id, {personagem_id: texto}, now=)`), como a rodada das mesas, sem LLM:
  - Cada herói age na ordem dos assentos, pelo motor das missões, com a visão comum mais os números dele
    (`_visao`/`_devolver`) e os auxílios entre quem está de pé.
  - No fim da rodada entram a escolta (`mover_escolta`) e o reforço do invocador (`NarracaoDaMesa._invocar`).
  - Fuga, descanso por texto e ação de quem não está na luta recusam a rodada inteira, sem gravar nada.
  - Os consumíveis de cada um só encolhem.
- **Vitória**: a mesa inteira avança. PV/PE/consumíveis de cada participante são gravados como terminaram, todos na
  transação da subida. O andar seguinte abre com eles.
- **R13**: o mundo da luta não tem roteiro. O teste vence o Vasco Ferrolho (andar 9, chefe de missão) em grupo e
  confere linha a linha que nenhuma tabela fora da `torre_*` mudou, nem a da mesa.

## O que é PROVISÓRIO (decisões do Erick)

1. **Decisão aberta nº 5 (unidade dos turnos em grupo):** `TURNOS_EM_GRUPO = "rodada"`. Uma rodada da mesa em que
   alguém agiu soma 1 turno da subida.
   - É a leitura do store: `torre_subidas.turnos` é um contador da subida, e o turno de combate do solo é a rodada.
   - As duas contagens ficam gravadas (`rodadas`, `acoes`) no combate e na trilha.
   - A alternativa `"acoes"` é a constante, e está testada.
2. **Dano e CA do chefe sobem pela tabela** (`DANO_CHEFE` de 0 a +4, `CA_CHEFE` de 0 a +2); o bônus de ataque não
   muda (testado). O Astra leu isso como dentro de "escala a dificuldade, não o ataque". Fica nomeado para o Erick
   confirmar.

## Ganchos (sem antecipar a regra dos PRs 08–11)

- **Queda individual (PR 08):**
  - Herói a 0 PV entra em `combate.caidos` (`quedas_pendentes`), com trilha `queda_pendente`. Ele segue `ativo` com
    0 PV, não age mais, e a mesa segue. Todos a 0 PV é a derrota do andar.
  - `abrir_andar` recusa o próximo andar enquanto houver queda pendente.
  - Na vitória com queda pendente, o alcance dos marcos espera a queda ser aplicada. Senão, quem caiu **neste** andar,
    ainda `ativo`, ganharia o marco dele.
  - **Atenção, PR 08:** `torre_sair_participante` grava `andar_saida = andar_atual`, que depois da vitória já é N+1,
    e `alcance_do_heroi` daria o marco N a quem caiu no N. A saída de quem caiu precisa gravar o andar da queda.
- **Topo em grupo:** vencer o 20 não conclui, porque `torre_saida.concluir` recusa grupo. A subida fica no intervalo
  do andar 21, e a conclusão e o recorde da mesa ficam para os PRs 08/10.
- **Descanso por votação (PR 09):** `torre_motor.descansar` recusa a subida de grupo (testado).
- **Entrada pela interface (PR 11):** falta decidir três coisas:
  - a aventura própria da Torre no saguão (hoje a entrada lê o saguão de qualquer aventura);
  - travar o `iniciar` de uma mesa com subida ativa;
  - o fechamento da sala parada (`SALA_INATIVA_SEGUNDOS`). A subida não depende da mesa depois da entrada, mas a sala
    pode fechar sozinha.

## Leituras e divergências (detalhe no doc da fase)

- **O guardião abre `ativo`**, e a luta começa na abertura (o mesmo que o `_start_fight` faria no 1º golpe). Com os
  capangas da escala na sala, "ataco o guardião" sem o nome não acharia alvo. No solo, nada mudou.
- **O reforço do invocador é chamado no grupo** (é o que a mesa faz). No solo continua sem chamar: a divergência do
  PR 03 está intacta.
- **As marcas que atravessam o andar** (`retomarFolegoUsado`, `surtoUsado`...) são de cada herói. A mesa as deixaria
  no mundo comum, então a Torre as devolve ao herói.
- **Achado fora do escopo, para a mesa (R07, solo):** a Restauração do Poço (`chamado.restaurar`, PV e PE cheios)
  **não é barrada na subida solo**.
  - Ela vale uma vez por subida, porque o uso `missao` atravessa os andares.
  - Basta o herói ter a carga, que pode vir de fora ou ser ganha dentro da própria Torre, porque o Chamado do Poço
    marca objetivos nas lutas.
  - No grupo ela já é barrada pela maquinaria das mesas (`heroiChave`), e há teste.
  - Não corrigi o solo aqui, porque é o motor dos PRs 03/04. A correção é estender o filtro `_pede_descanso` com
    `chamado.RESTAURAR`.
- **Observação para o PR 11:** a luta da Torre (solo e grupo) mostra a linha "🕳️ O Poço chama: … (+108 XP)", mas
  nada é pago, porque a ficha da luta nunca é persistida (o R13 prova). A interface deve filtrar essa linha.
- O `ci.yml` não lista os arquivos da Torre no job PG (como desde o PR 02, isso vai pelo lote web de workflows). No
  CI, só o lado SQLite roda; o lado PG foi provado localmente.
- Não há item da Torre no `docs/mapa-do-que-falta.md`, então não há `[x]` para marcar.

## Verificação

Ambiente: `../venv-verif/bin` e PostgreSQL 16 descartável (pgserver, UTF8) em `RPG_TEST_POSTGRES_URL`.

- `pytest tests/test_torre_grupo.py`: **33 verdes, 0 pulados**. Cobrem:
  - a entrada de 2, 3 e 8 grava participantes, retratos e a escala da tabela uma vez, e reescrever é recusado;
  - a mesa fora do saguão, com menos de 2 sentados ou inexistente é recusada, e o convite pendente não conta;
  - a mesa não abre duas subidas;
  - a escala congelada quando alguém sai de `ativo` (saída simulada pelo estado) e quando a tabela da casa muda;
  - a vitória preserva PV/PE/consumíveis de cada um (a poção do 2º assento sai só dele) e o andar seguinte abre com
    eles;
  - os turnos por rodada e a constante;
  - o R13 em grupo;
  - a trava cruzada solo × grupo, e os motores não se misturam;
  - a queda pendente individual (a mesa segue, quem caiu não age, os marcos esperam, o próximo andar é recusado);
  - a derrota com todos a 0 PV;
  - fuga e descanso por texto recusados sem gravar;
  - a ação de quem não está na luta;
  - o Poço barrado na mesa.
- **Mutação**, tirando uma peça de cada vez:
  - escalar pelos que estão de pé derruba 1 teste;
  - gravar só os recursos do 1º assento derruba 1;
  - abrir sem gravar a escala derruba 13.
- Torre ×7, SQLite + PG: **175 verdes** (114 + 61), 0 pulados. Na 1ª rodada o servidor PG local caiu no meio
  (`Connection refused`, ambiente), e a metade PG foi refeita inteira com ele de pé.
- Mesas e Krampus (11 arquivos, SQLite): **108 verdes**.
- `ruff check .`: limpo. `python scripts/catraca.py`: **exit 0** (54 funções acima de 12, nenhuma nova; mypy do motor
  com 0 erros).
- A suíte completa não foi rodada: o veredito completo é o CI.

---

<!-- RESUMO anterior, vindo do PR 06 (#412, head dc097281), preservado sem alteração no replay do PR 07 de 25/12 -->

# RESUMO: Torre Infinita, PR 06 (queda e recuo: o fim da subida solo)

Branch `caju/torre-pr06-queda-recuo`, empilhada no head do PR 05 (`39ababb`, com a pilha 01–05 inteira).
Commits locais, **sem push e sem PR**: a publicação é da mesa. Documento da fase:
`docs/fases/fase-torre-pr06-queda-recuo.md`. Checkpoint: frente concluída.

Commits: `88fce98` (doc da fase), `41f6a9b` (`app/torre_saida.py` e a saída numa transação da store), `9b5380b`
(testes), mais o commit deste RESUMO.

## Rebase de 23/12 (sobre o #411 atualizado)

- **Base:** `caju/torre-pr05-marcos` @ `9fdb0627` (o PR 05 sobre o #410 `8591b937`, já na main `6f5d5d2e`). Feito
  com `git rebase --onto caju/torre-pr05-marcos 39ababb5 caju/torre-pr06-queda-recuo`. Os 4 commits do PR 06 viraram
  `a0722f18`, `dc3619ae`, `dc922195` e `7fed082e`. Backup do head antigo: `backup/torre-pr06-pre-rebase-9a73db41`.
  Os hashes curtos da linha "Commits" acima são os de antes do rebase.
- **Conflitos:** **nenhum conflito textual**, e é aí que mora a armadilha. O merge automático juntou o `RESUMO.md`
  em silêncio: pôs a seção "Rebase de 23/12" do PR 05 dentro deste RESUMO e apagou o resto do RESUMO do PR 05. Foi
  refeito (`1d1b3833`) na regra da cadeia: este em cima, e o do PR 05 (com PR 04 e #417 dentro) intacto embaixo.
- **Código:** o patch dos 3 commits de código é idêntico ao de antes (diff de diffs vazio). Entre o PR 05 antigo e
  o novo, `torre_motor.py` e `torre_store.py` não mudaram.
- **Verificações** (PG 16 descartável, pgserver UTF8, os casos PG rodaram):
  - Torre ×6 (catálogo, store, motor, continuidade, marcos, saída): **142 verdes, 0 pulados**. Só no SQLite: 97
    verdes e 45 pulados.
  - Economia + pagamentos ×4 (PG): 69 verdes. Mesas e economia (a vizinhança original, SQLite): 152 verdes.
  - `postgresql_fase1d`, `postgresql_migration`, `postgresql_upsert` e `retrato_upload` (PG, em série): 38 verdes.
    O `test_importacao_e_operacoes_financeiras` exige um banco de destino vazio. Rodado depois das outras suítes no
    mesmo banco, ele recusa ("O destino precisa ser um banco novo"), e com o banco recriado fica verde. É do
    ambiente, não do código. Com `-n 4` num banco só, os casos PG se atropelam: rode em série.
  - `ruff check .`: limpo. `python scripts/catraca.py`: exit 0 (54 acima de 12, nenhuma nova; mypy do motor 0).

## Próximo elo: o PR 07 (`caju/torre-pr07-grupo`)

- Ele foi construído sobre o head antigo deste PR (`9a73db41`, assim como os PRs 08–11) e sobe com
  `git rebase --onto caju/torre-pr06-queda-recuo 9a73db41 caju/torre-pr07-grupo`.
- **Código:** `app/torre_*.py` e `tests/test_torre_*.py` estão byte a byte iguais entre `9a73db41` e o head novo,
  então os 3 commits de código do PR 07 (de 6) (`torre_grupo.py`, `torre_motor.py`, `torre_store.py` e testes) devem
  aplicar limpos.
- **RESUMO:** espere a mesma armadilha. O PR 07 substitui o `RESUMO.md` inteiro, e o git pode juntar sem conflito,
  pondo as seções "Rebase de 23/12" do PR 06 dentro do RESUMO do PR 07. Confira com `grep -n "^# " RESUMO.md`: o
  certo é o do PR 07 em cima e, embaixo, este arquivo inteiro (PR 06 → PR 05 → PR 04 → #417), sem alteração.
- **Vizinhança nova:** a base agora traz a main `6f5d5d2e`, com `app/mesa_escala.py` (escala por nível da mesa, do
  Krampus) e mudanças em `grupo_base.py`/`grupo_rodada.py`. O PR 07 não importa nenhum deles, mas mexe em escala de
  grupo. Rode `test_torre_grupo.py` com PG e a vizinhança de mesas (`grupo*`, `krampus_escala_nivel`).

## Arquivos

- **Novos:** `app/torre_saida.py`, `tests/test_torre_saida.py` e `docs/fases/fase-torre-pr06-queda-recuo.md`.
- **Mudaram:**
  - `app/torre_store.py`: `torre_encerrar_subida` ganhou `pv_saida`, `perda` e `recorde`, todos na mesma
    transação. Entraram também `torre_ultima_saida` e `_torre_recorde_db`, este último extraído de
    `torre_gravar_recorde` sem mudar o comportamento.
  - `app/torre_motor.py`: `encerrar` repassa as opções da saída, e `agir` conclui a escada na vitória do topo.
- Nada fora da Torre mudou.

## Como funciona

Cada saída é **uma transação só** (`torre_encerrar_subida`). Ela já trazia a mochila do PR 04 e os marcos do
PR 05, e agora leva também o PV de saída, a perda e o recorde. Se o processo cai no meio, nada grava: a subida
continua ativa com a queda pendente, e a chamada seguinte refaz tudo.

- **Queda** (`torre_saida.cair`): só vale com `queda_pendente`.
  - O herói sai com **1 PV** e estado `caido`. Não há morte: a ficha persistida não muda.
  - A perda é escolhida **dentro** da transação (`perda=a_perder`), sobre os marcos abertos lidos ali mesmo. Assim
    nenhum marco escapa entre a leitura e a gravação. Os escolhidos vão para `perdido` e o resto liquida, com as
    Runas lançadas pela carteira.
  - O recorde é gravado na mesma transação.
- **Recuo** (`torre_saida.recuar`): só na etapa `intervalo`.
  - É recusado no meio da luta (R06) e com a queda pendente ("quem caiu já caiu").
  - O herói guarda 100%, pela liquidação do PR 05, que já recusa perda no recuo.
  - Sai com o PV/PE com que estava, e o recorde é gravado.
  - Quem já venceu o topo conclui em vez de recuar. Isso cobre a retomada de uma vitória no 20 cuja conclusão não
    chegou a gravar.
- **Conclusão** (`torre_saida.concluir`): o `agir` chama sozinho na vitória do andar 20. Ela também é pública, para a
  retomada. Paga 100% (as 250 Runas do piloto) e grava o recorde 20.
- **Abandono:** **não mudou**. Continua em `torre_motor.encerrar(motivo="abandono")`, que estaciona os marcos em
  `pendente` sem pagar nem perder e não grava recorde.
- **Idempotência:**
  - Repetir uma saída numa subida já encerrada pelo mesmo motivo devolve o mesmo retrato (`resultado`) e não grava
    nada.
  - Numa chamada dupla ao mesmo tempo, a transação de escrita é exclusiva nos dois bancos (`BEGIN IMMEDIATE` /
    advisory lock): um pedido encerra, e o outro lê o encerrado e devolve o mesmo.
  - Se a subida foi encerrada por outro motivo, a saída é recusada.
- **Interceptar o 0 PV antes das salvaguardas** (Astra): o PR 03 já fecha a luta no fim da ação que leva o herói a 0
  PV. Depois da derrota, `agir` é recusado, então não há teste contra a morte, estabilização nem 20 natural numa
  rodada seguinte. Aqui só se aplica a queda.

## O que é PROVISÓRIO (decisões do Erick; constantes em `app/torre_saida.py`)

1. **Decisão aberta nº 2 (a metade com número ímpar):** o desenho não diz, então usei a leitura conservadora
   (`QUEDA_ARREDONDAMENTO = "teto"`): o herói **perde o teto da metade e guarda o piso**.
   - Exemplos: com 3 abertos, perde 2; com 1 aberto, perde 1.
   - É o mesmo sentido do piso dos 25% do PR 04: o que o herói ganha arredonda para baixo. E ele nunca guarda mais
     que os 50% do lote piloto.
2. **Quais marcos se perdem** (`QUEDA_PERDE = "maiores"`): os **andares mais altos**, que são os de mais Runas e os
   últimos alcançados. Também é a leitura conservadora: o que ficou em risco por último é o que a queda leva.
   - Exemplo: quem cai no 16–20 com 5/10/15 abertos perde o 10 e o 15 e guarda o 5 (25 Runas).
   - Trocar é uma constante: `"menores"` faz a queda levar os andares mais baixos, e há teste das duas.
   - **Atenção, para a mesa:** isso se soma ao provisório nº 3 do PR 05 (marco perdido bloqueia a temporada). Então
     quem cai perde o «Vigia do 10º Andar» até a próxima temporada. É a combinação mais dura das leituras
     conservadoras, e vale levar as duas juntas ao Erick.
3. **Decisão aberta nº 10 ("a ficha fora da Torre reflete 1 PV"):** **não dá para cumprir ao pé da letra sem mudar o
   jogo fora da Torre.** O jogo não guarda PV atual fora das missões: toda aventura nasce com o PV máximo
   (`fresh_world`, `admin.ficha_admin`).
   - Gravar 1 PV na ficha pediria que as aventuras o lessem, e isso está fora dos limites deste passo.
   - O que foi feito: o participante sai com `pv = 1` e estado `caido` (nunca morte), a ficha persistida não muda, e
     `torre_saida.saida_do_heroi` (lê `torre_ultima_saida`) expõe o PV/PE e o motivo da última saída.
   - Hoje nada fora da Torre lê esse valor. Levá-lo às aventuras é a decisão nº 10.
4. **O "andar alcançado" do recorde é o mais alto vencido** (`andar_maximo`), o mesmo critério do alcance dos marcos
   do PR 05. Exemplos: quem cai no 7 fica com recorde 6; quem recua depois de vencer o 9 fica com 9.
   - Subida sem nenhum andar vencido não grava recorde.
   - O recorde só substitui um resultado melhor (regra do PR 02).

## Decisão aberta, nomeada de novo (não decidida)

- **Abandono conta como recuo (100%) ou como queda (metade)?** Continua **estacionado**: marcos em `pendente`, nada
  pago, nada perdido, **sem recorde** e sem 1 PV. Há teste disso.
  - Não há caminho de abandono no `torre_saida`. Quando o Erick decidir, ele vira um `abandonar()` que chama
    `cair`/`recuar` (ou a regra própria) e passa a liquidar os pendentes estacionados.
  - O Astra lembra: "fechar a aba não equivale a recuo". A subida pausa entre sessões, então o abandono é uma saída
    explícita, não um timeout.

## Divergências e observações

- **O `torre_motor.encerrar` continua sendo o caminho de baixo, sem regras.** Os testes dos PRs 04/05 o chamam com
  recuo/conclusão/queda direto, e não mexi neles. Quem chama de fora (a rota do PR 11) deve usar `torre_saida.*`
  para queda, recuo e conclusão, e `encerrar` só para o abandono. Ficou escrito na docstring.
- A queda pelo `encerrar` direto (sem `perda`) segue estacionando, como no PR 05. A metade só se aplica por
  `torre_saida.cair`.
- O erro no meio da transação é provado com uma exceção no último passo dela (o recorde), que desfaz a mochila, os
  marcos e a saída já feitos ali. O `os._exit` em subprocesso do PR 05 já provou o mesmo mecanismo de transação
  para a liquidação.
- **Grupo fica de fora:** `cair`/`recuar`/`concluir` recusam subida em grupo, e o recorde da saída recusa a
  modalidade grupo (a do grupo é da mesa, PRs 07–09).
- Não há item da Torre no `docs/mapa-do-que-falta.md`, então não há `[x]` para marcar.

## Verificação

Ambiente: `../venv-verif/bin` no PATH e PostgreSQL 16 descartável (pgserver, UTF8) em `RPG_TEST_POSTGRES_URL`. Os
casos PG **rodaram**, com 0 pulados.

- `pytest tests/test_torre_saida.py`: **34 verdes** (17 casos × SQLite e PG). Cobrem:
  - a regra da metade (teto, os maiores) e a troca pelas constantes;
  - a queda com 3, 2 e 1 marcos abertos: sai com 1 PV e `caido`, a ficha fica idêntica, perde a metade, liquida o
    resto, e o recorde e a trilha ficam certos;
  - a queda sem marco nem andar vencido;
  - a mochila reconciliada uma vez, e a queda repetida sem mudar nada;
  - o erro no meio da transação desfaz tudo, e a retomada cai uma vez só;
  - a queda dupla ao mesmo tempo (duas conexões, com barreira) encerra uma vez;
  - a queda sem queda pendente é recusada;
  - o recuo depois de uma vitória real guarda o PV/PE;
  - o recuo guarda 100% (150 Runas), é idempotente e recusa a queda depois;
  - o recuo é recusado no meio da luta (antes e depois de um golpe, sem gravar) e com a queda pendente;
  - vencer o 20 de verdade conclui com 250 Runas e recorde 20, e isso é idempotente;
  - a conclusão é recusada antes do topo, e o recuo no topo conclui;
  - o abandono estaciona sem pagar, perder nem gravar recorde;
  - a subida em grupo é recusada.
- **Mutação**, tirando uma peça de cada vez: sem a perda, 7 testes caem; com o recuo liberado na luta, 1 cai; sem o
  1 PV da saída, 4 caem.
- Torre ×5 (`catalogo`, `store`, `motor`, `continuidade`, `marcos`), SQLite + PG: **108 verdes**.
- Mesas e economia (`grupo`, `grupo_c10`, `grupo_krampus`, `mesa_servico`, `concentracao_mesa`,
  `fase1d_marcos_grupo`, `grupo_provas`, `economia`, `pagamentos` ×4), SQLite: **152 verdes**.
- `ruff check .`: limpo. `python scripts/catraca.py`: **exit 0** (54 funções acima de 12, nenhuma nova; mypy do
  motor com 0 erros).
- A suíte completa não foi rodada: o veredito completo é o CI.

## Nota da mesa (24/12, comboio de publicação)

O Erick decidiu a QUEDA SUAVE: a queda leva metade da QUANTIDADE de marcos, os MENORES primeiro.
A mesa virou a constante (`QUEDA_PERDE = "menores"` em `app/torre_saida.py`) e ajustou os testes
de comportamento padrão (a leitura "maiores" segue coberta pelo teste das constantes trocáveis).
O arredondamento ficou como a frente deixou (`QUEDA_ARREDONDAMENTO = "teto"`: com número ímpar,
perde o teto da metade) — sub-decisão registrada no relatório do comboio para confirmação dele.

---

<!-- RESUMO anterior, vindo do PR 05 (#411, head 541d4110), preservado sem alteração no replay do PR 06 de 25/12 -->

# RESUMO: Torre Infinita, PR 05 (marcos e pagamento sazonal)

Branch `caju/torre-pr05-marcos`, empilhada no head do PR 04 (`8ec05dc`, com a pilha 01 + 02 + 03 + 04 inteira).
Commits locais, **sem push e sem PR**: a publicação é da mesa. Documento da fase:
`docs/fases/fase-torre-pr05-marcos.md`. Checkpoint: frente concluída.

Commits da frente: `a22d11f` (doc da fase), `65b572c` (`app/torre_marcos.py` + liquidação transacional na store),
`598f443` (motor alcança o marco; testes SQLite e PG), mais o commit deste RESUMO. Depois de um restart do
ambiente, conferi os 3 commits contra o brief e **refiz toda a verificação** (placares abaixo). Nenhuma peça faltava.

## Rebase de 23/12 (sobre o #410 atualizado)

- **Base:** `caju/torre-pr04-continuidade` @ `8591b937` (o PR 04 rebaseado na main `6f5d5d2e`). Feito com
  `git rebase --onto caju/torre-pr04-continuidade 8ec05dc4`: só os 4 commits do PR 05 foram reaplicados. Backup:
  `backup/torre-pr05-pre-rebase-39ababb5`.
- **Conflitos:** só o `RESUMO.md` (o previsto no RESUMO do PR 04). Os dois lados ficaram: este em cima, e o do PR 04
  (com o do #417 dentro) intacto no fim. Código: nenhum conflito. Os 5 arquivos da frente estão byte a byte
  iguais ao `39ababb5`.
- **Verificações:** Torre ×5 (marcos + catálogo, store, motor, continuidade) só com SQLite: 79 verdes e 29 pulados
  (os casos PG: hoje o ambiente não tem PostgreSQL local, e o CI cobre). Vizinhança (economia + 4 de pagamentos):
  69 verdes. `ruff check .`: limpo. `catraca.py`: exit 0 (54 acima de 12, nenhuma nova; mypy do motor 0).
- **O que destrava:** o PR 06 (`caju/torre-pr06-queda-recuo`) sobe com
  `git rebase --onto caju/torre-pr05-marcos 39ababb5 caju/torre-pr06-queda-recuo`.

## Arquivos

- **Novos:** `app/torre_marcos.py`, `tests/test_torre_marcos.py` e `docs/fases/fase-torre-pr05-marcos.md`.
- **Mudaram:** `app/torre_store.py` (liquidação e estacionamento dentro da transação de saída) e `app/torre_motor.py`
  (3 chamadas a `torre_marcos.alcancar`). Nada fora da Torre mudou: a carteira é usada pelo `_wallet_apply` que já
  existe, sem alteração.

## Como funciona

- **Alcançar** (`torre_marcos.alcancar`): para cada herói da subida, os marcos do catálogo **da subida** (R14) com
  andar ≤ o alcance dele viram registro `alcancado` (`torre_registrar_marco`, PK temporada + herói + marco, **sem
  modalidade**). O alcance é derivado de estado gravado (`andar_maximo` da subida e `andar_saida` de quem já saiu).
  - Isso o torna idempotente e recuperável. O motor chama depois de cada vitória, ao abrir o andar e antes de
    encerrar. Se o processo cair entre a vitória e o alcance, a chamada seguinte recupera.
  - **Uma vez por temporada:** repetir a subida, ou cruzar o mesmo andar em grupo depois de solo (ou o contrário),
    não registra nada novo, porque o registro já existe (R02).
- **Liquidar** (o pagamento), na **transação da store que tira o herói de `ativo`** (`torre_encerrar_subida` e
  `torre_sair_participante`):
  - Recuo e conclusão **liquidam**. A transação faz o `UPDATE` condicional para `liquidado`, lança as Runas pela
    carteira (`_wallet_apply`, `source_type="torre_marco"`, chave `torre:marco:<temporada>:<herói>:<marco>`) e
    grava a trilha `marcos`. Tudo ou nada.
  - Queda e abandono **estacionam** em `pendente`: nada é pago e nada é perdido.
  - **Duas portas contra o pagamento duplo:** o `UPDATE ... WHERE estado IN (alcancado, pendente)` (só uma chamada
    vence) e a chave única da carteira. A transação cobre a queda do processo no meio.
  - **Sem multiplicador de mesa:** paga as Runas do registro (as do catálogo). O `premiar()` de `mesa_escala` não
    entra.
- **Perder** (`torre_marcos.liquidar(..., perder=[...])` → `torre_liquidar_marcos`): só depois da saída.
  - Na queda e no abandono, `perder` é obrigatório (mesmo vazio). Os escolhidos vão para `perdido` e o resto é
    liquidado, na mesma transação.
  - No recuo e na conclusão, `perder` é recusado: o herói guarda 100%.
  - Perder um marco já pago ou de outra subida é recusado. Repetir o mesmo pedido não faz nada.
- **Abertos** (`torre_marcos.abertos`): os marcos `alcancado`/`pendente` do herói nesta subida, ou seja, o que a
  queda pode tirar (insumo do PR 06).
- **Direitos** (`torre_marcos.direitos`): os marcos **liquidados**, com o prêmio além das Runas lido do catálogo da
  subida de origem: «Vigia do 10º Andar» (título) no 10 e o troféu de andar no 20.

## Leituras do desenho (com a fonte)

1. **Momento da liquidação: na saída do herói, não no alcance.** Fonte: o desenho aprovado (21/12/2026, 22:39).
   - Item 5: "entre andares, o jogador pode **encerrar a subida e guardar as recompensas**"; "morrer encerra a
     subida com **metade das recompensas de marco**".
   - Grupo, regra (b): "recuar sozinho e **guardar 100% dos marcos** dele".
   - Brief: a queda tira metade dos "**ainda não liquidados**" da subida.
   - Se pagasse no alcance, a queda não teria o que tirar. Por isso o marco alcançado fica **em risco** até a saída.
   - O checklist do Astra (item 5: "liquidação transacional"; item 6: "perda de metade dos marcos, recuo só entre
     andares com 100%") não fixa o momento e não contradiz o desenho. **Não há divergência** desenho × checklist
     neste ponto.
2. **Marcos individuais, únicos na temporada, somando os dois modos.** Fonte: desenho, grupo (c): "chegar ao 10
   sozinho e depois em grupo não paga duas vezes". A unicidade está na PK do banco (PR 02). Aqui fica a regra de
   negócio que a usa.
3. **Valores do piloto:** 5/10/15/20 → 25/50/75/100 Runas (250 no total), do catálogo do PR 01 (`torre_catalogo`).
   O desenho, no texto geral, cita "marcos de andar (10, 20, 30...)". O lote piloto aprovado e o catálogo usam
   marco a cada 5, e eu segui o catálogo.
4. **Alcance de quem saiu:** quem recuou no intervalo depois de vencer N saiu em N+1 e alcança até N. Quem caiu
   lutando no N alcança até N−1 (`alcance_do_heroi`).

## O que é PROVISÓRIO (decisões do Erick)

1. **Decisão aberta nº 3 do Astra: um marco perdido pode ser recuperado na mesma temporada?** **Não decidi.** O
   código segue a leitura conservadora do PR 02: **o marco perdido bloqueia um novo registro na temporada** (o
   `INSERT OR IGNORE` não reabre o registro).
   - A regra está nomeada na constante `torre_marcos.PERDIDO_BLOQUEIA_NA_TEMPORADA = True` e coberta por teste:
     depois de perder o 10, uma nova subida na mesma temporada que cruza o 10 só registra o 15.
   - Se o Erick disser que o marco volta, a mudança é uma transição `perdido → alcancado` na store, mais essa
     constante.
2. **Decisão aberta nº 2** (arredondamento da metade com número ímpar) e **quais** marcos se perdem: ficam com o
   PR 06. Aqui só existe a transição.
3. **Abandono estaciona em `pendente`**, como a queda: nada é pago e nada é perdido até alguém decidir. O desenho
   não diz se abandonar conta como recuo (100%) ou como queda (metade). Fica para o PR 06/10 e para a mesa.
4. **Decisão aberta nº 7:** a temporada do marco é a gravada na abertura da subida (herdada do PR 02).

## O que falta para outros PRs

- **Título e troféu (PR 11):** o jogo não tem um caminho para conceder título de fora das conquistas derivadas
  (`profiles.ACHIEVEMENTS`, calculadas de métricas). Também não tem troféu de casa. Não inventei um sistema novo.
  O direito fica no marco liquidado (`torre_marcos.direitos`), e o PR 11 precisa de uma destas duas coisas:
  - (a) uma conquista derivada que leia `torre_marcos` (por exemplo, `torre_vigia_10`), para o título entrar na
    vitrine/perfil pelo caminho de hoje;
  - (b) uma vitrine própria da Torre.
- **PR 06 (queda):** chama `torre_marcos.abertos` → escolhe a metade → `torre_marcos.liquidar(..., perder=[...])`.
- Não há item da Torre no `docs/mapa-do-que-falta.md`, então não há `[x]` para marcar.

## Divergências e observações

- Não há divergência entre desenho e checklist no momento da liquidação (veja a leitura 1).
- Desenho × catálogo nos andares de marco (10/20/30 no texto geral × a cada 5 no piloto): segui o catálogo/lote
  aprovado (leitura 3).
- O alcance é chamado em 3 pontos do motor (vitória, abrir andar, encerrar), e não só na vitória. É de propósito,
  para recuperar uma queda do processo entre gravar a vitória e registrar o marco.
- Observação de passagem, fora desta frente: o lote piloto (linha 67) diz "PE regenera 1 por andar vencido" e
  "mochila travada". O PR 04 deixou os dois nomeados como não implementados (itens 4 e 5 do RESUMO dele), e
  continuam assim.
- Não fiz teste de mutação nesta frente.

## Verificação (refeita em 22/12/2026, depois do restart do ambiente)

Ambiente: `../venv-verif/bin` no PATH. PostgreSQL 16 descartável (pgserver, cluster UTF8) em
`RPG_TEST_POSTGRES_URL`, então os casos PG **rodaram** (0 pulados em todos os conjuntos).

- `pytest tests/test_torre_marcos.py`: **25 verdes** (12 casos × SQLite e PG + 1 do motor). Cobrem:
  - os valores do catálogo piloto: 25/50/75/100 = 250;
  - o alcance uma vez só: repetir a subida não duplica;
  - Solo × Grupo no mesmo marco: um alcance e um pagamento;
  - a mesa de 8 paga o mesmo que o solo (75 ao chegar ao 10), sem multiplicador;
  - liquidar de novo não paga de novo, e o herói de pé não liquida;
  - **chamada dupla simultânea** (duas conexões, com barreira): paga uma vez;
  - **queda do processo** (`os._exit` depois do lançamento e antes do commit) seguida de retomada: nada ficou
    gravado, e a retomada paga uma vez;
  - um erro no meio desfaz tudo, inclusive a saída;
  - o alcance perdido numa queda do processo é recuperado;
  - a transição para `perdido` e o bloqueio provisório na temporada;
  - o recuo guarda tudo e recusa perda;
  - os direitos de título e troféu;
  - o motor: a vitória no 5 alcança, e só a saída paga.
- Torre ×4 (`test_torre_catalogo`, `test_torre_store`, `test_torre_motor`, `test_torre_continuidade`): **83
  verdes**.
- Vizinhança (`test_economia`, `test_pagamentos`, `test_pagamentos_cartao`, `test_pagamentos_estorno`,
  `test_pagamentos_mercadopago`): **69 verdes**.
- `ruff check .`: limpo.
- `python scripts/catraca.py`: **exit 0** (54 funções acima de 12, nenhuma nova; mypy do motor com 0 erros).
- A suíte completa não foi rodada: o veredito completo é o CI.

---

<!-- RESUMO anterior, vindo da main f3ee9fca (Bambu A3, #527), preservado sem alteração no replay do PR 05 de 25/12 -->

# RESUMO — Bambu A3: PE dos botões genéricos de técnica (cartão 114)

Branch local `caju/bambu-pe-botoes-genericos` (worktree `rpg-f3-conta2-ux`, conta 2), base `8ec38442` (main).
**Sem push, sem PR, sem merge**: a mesa revisa, publica e faz o playtest. Checkpoint: `docs/fases/fase-bambu-a3-pe-botoes.md`.

Commits:
- `3a2e8e97` testes que reproduzem o defeito (falham sem a correção);
- `5110cb89` a correção (`app/engine/acao_fontes.py`);
- o commit seguinte: este RESUMO e o checkpoint da fase.

## O fio, do botão ao PE

1. **Tela** (`static/app.js:6304-6331`): na luta, o botão de técnica é "Usar técnica" ou "Técnica de <Via>". Ele
   **não cita técnica nenhuma pelo nome**: envia `{ texto: "Uso uma técnica contra o Rato." }` (o texto vem do
   servidor, `app/engine/combate_vivo.py:259`, `opcoes_de_combate`) ou `"Uso uma técnica de Aura contra o Rato."`
   (ramo sem `opcoesCombate`, `static/app.js:6330`). A técnica nomeada do painel Técnicas escreve
   `"Uso Impacto Concentrado contra o Rato."` (`static/tela-jogo.js:29`).
2. **Servidor**: o árbitro (IA, `app/narrator.py` `ARBITER_PROMPT`) classifica o texto em `tipo` (ataque, técnica,
   perícia, salvaguarda, nenhum). Para "uso uma técnica contra o Rato", em plena luta, ele não tem regra que mande
   dizer `tecnica`: ataque, perícia ou técnica saem conforme o dia.
3. **Sanidade da intenção** (`app/engine/resolve.py:571-573` → `_force_risky` → `_sanity_intent`).
4. **Ação principal** (`app/engine/resolve.py` `_acao_principal`): só `tipo == "tecnica"` chega a
   `acao_tecnicas._technique`, que escolhe a técnica do deck (`techniques.escolher`), confere bloqueios, **cobra o PE**
   (`_pagar_tecnica`) e **rola o efeito**. Qualquer outro tipo nunca passa por ali.

## Causa raiz

`app/engine/acao_fontes.py`, `_sanity_intent` (antes da correção, linhas 32-49):

- linha 32: árbitro disse **ataque** e o texto não tem verbo de ataque (`ATTACK_WORDS`: ataco, golpeio...) →
  a intenção vira `nenhum` (`corrigido: ataque_sem_pedido`). "Uso uma técnica contra o Rato" não tem verbo de ataque.
- linha 48: a intenção só é **promovida a técnica** quando o texto **cita uma técnica do deck pelo nome** (`cita_deck`).
  O botão genérico não cita: nunca é promovido.

Resultado: com o árbitro dizendo ataque, a ação cai em `_sem_teste` — "⏳ Sua vez passou sem ataque nem teste", o
inimigo age, **PE intacto e nenhum dano**. Com o árbitro dizendo perícia ou salvaguarda, vira um teste comum
(Investigação, Resistência), também sem PE e sem efeito de técnica. A técnica nomeada escapava porque `cita_deck`
a promovia de qualquer um desses tipos — é exatamente onde os dois caminhos se separam.

Reproduzido antes da correção (herói Kong de `tests/test_bug05_tecnicas.py`, 6 PE, Rato 60 PV, mesmo seed):

| texto | árbitro | PE depois | Rato | o que saiu |
|---|---|---|---|---|
| Uso uma técnica contra o Rato. | ataque | 6 | 60 | "Sua vez passou sem ataque nem teste" |
| Uso uma técnica contra o Rato. | perícia | 6 | 60 | teste de Investigação |
| Uso uma técnica contra o Rato. | salvaguarda | 6 | 60 | Resistência de Essência |
| Uso uma técnica contra o Rato. | nenhum / técnica | 4 | 48 | ✨ Impacto Concentrado, -2 PE |
| Uso Impacto Concentrado contra o Rato. | qualquer um | 4 | 48 | ✨ Impacto Concentrado, -2 PE |

**"Não cobra" e "não aplica" são um defeito só, não dois**: o PE é cobrado dentro de `_technique`, logo antes do
efeito. A ação genérica nunca entra em `_technique`, então as duas metades somem juntas. Quando entra (árbitro dizendo
`tecnica` ou `nenhum` → `_force_risky` força técnica), cobra e fere normalmente — daí o defeito parecer intermitente.

Evidência de que é o mesmo defeito, já visto antes: `static/duelo-tela.js:378` (Fase 1d) — "antes era 'uso uma
técnica', sem nome, e o árbitro lia um teste qualquer". O duelo foi contornado **só na tela** (um atalho por técnica
nomeada); a missão manteve o texto genérico e o motor seguiu sem entender o pedido.

## A correção (e por que é a causa, não sintoma)

`app/engine/acao_fontes.py`: nova regra `PEDIDO_DE_TECNICA` — verbo de uso (uso, lanço, conjuro, solto, aplico,
canalizo) com "técnica", "magia" ou "feitiço" de objeto. Em `_sanity_intent`, o pedido de técnica sem nome passa a
valer como a técnica citada pelo nome: `pede_tecnica = cita_deck or PEDIDO_DE_TECNICA`, e é ele que promove a
intenção a técnica (dos mesmos tipos de antes: nenhum, ataque, perícia, atributo, salvaguarda).

É a causa porque o texto do jogador já pedia a técnica e a sanidade — cuja regra declarada é "o texto do jogador
manda, não o palpite do árbitro" — não lia esse pedido. A correção não mexe na cobrança, no efeito nem no botão: com a
intenção certa, a ação entra no mesmo `_technique` da técnica nomeada e herda a cobrança, os bloqueios (PE
insuficiente, teto de PE por turno, uma técnica de círculo por turno) e o efeito. Vale para todo texto equivalente
digitado à mão, para a missão solo, a saga, a mesa em grupo e o duelo (todos passam por `resolve_action`).

Fica de fora de propósito: a técnica nomeada (sem mudança — `cita_deck` segue igual, `TECNICA_JA_ATIVA` segue só para
a nomeada), "observo a técnica do Rato" (segue Investigação), "falo da técnica dela" (segue social), poção de cura.

## Provas

- `tests/test_bambu_a3_tecnica_generica.py`, 26 casos:
  - botão genérico (texto tirado de `opcoes_de_combate`) cobra 2 PE e fere, com o árbitro em ataque, perícia,
    salvaguarda, nenhum e técnica;
  - o mesmo para "Técnica de <Via>" ("Uso uma técnica de Aura contra o Rato.");
  - técnica nomeada segue cobrando e ferindo nos 5 tipos (sem regressão);
  - PE insuficiente (1 PE, o botão ainda é oferecido porque `pe > 0`): genérica e nomeada recusam igual,
    "PE insuficiente (1/2).", nada gasto, Rato intacto, sem rolagem;
  - unidade de `_sanity_intent` e 4 casos negativos (ataque com punhos, observar/falar da técnica, poção).
- **Antes da correção** (`app/engine/acao_fontes.py` de `HEAD~1` copiado por cima, sem `git stash`):
  **9 failed, 17 passed** — exatamente os casos genéricos com árbitro em ataque/perícia/salvaguarda, os 2 de PE
  insuficiente genéricos (ataque/perícia) e a unidade. **Depois: 26 passed.**
- Vizinhança: 98 arquivos de teste (todo teste que usa `resolve_action`, `_sanity_intent`, `acao_fontes`,
  `intencao`, `opcoes_de_combate`, `_technique` ou `escolher`, mais técnicas, magias, Fase 1d e duelos; fora os de
  navegador e PostgreSQL) — **2046 passed** em 2 min 24 s (`pytest -n 6`).
- `ruff check .` — All checks passed. `python scripts/catraca.py` — saída 0 (complexidade 54 funções acima de 12,
  mypy no motor 0 erros; sem função nova acima do teto).
- Suíte completa: só no CI.

Padrão Anti-IA: correção **só de motor**. Nenhum texto de jogador, CSS ou tela mudou. `docs/mapa-do-que-falta.md` não
tem item deste defeito (o A3 vive no plano do Bambu), então não foi marcado.

## Desvios e defeitos vizinhos (só registrados, não corrigidos)

1. **Genérico só escolhe técnica de modo "ataque"** (`app/techniques.py` `escolher`, `quer = {"ataque"}`): um deck
   só com área ou condição recebe "Nenhuma técnica preparada serve para isso" no botão, que o servidor oferece mesmo
   assim (`opcoes_de_combate` só olha `pe > 0`). Os decks iniciais de todas as Vias têm técnica de ataque (conferido),
   então não é a causa do reteste; aparece em deck montado à mão.
2. **Com a Árvore ligada, o genérico escolhe só do deck** (`escolher` usa `deck(sheet)`, não `citaveis`): o nó aceso
   fora do deck não entra na escolha sem nome. É a fatia restante do A18 ("motor sem deck").
3. **O botão é oferecido com PE abaixo do custo** (`pe > 0`): com 1 PE, o toque gasta a mensagem e recebe "PE
   insuficiente (1/2)." O painel Técnicas já desliga o "Usar" nesse caso (`static/tela-jogo.js:85`); o atalho da luta
   não. Não gasta PE nem a ação da rodada (`_gastar_acao` só gasta com rolagem), mas é um toque morto; se ele conta
   no limite de turnos da missão é assunto do A2 (turno cobrado em falha/bloqueio).
4. **O árbitro não tem regra para técnica sem nome** (`ARBITER_PROMPT`): com a correção o motor não depende mais disso;
   registrar só se a mesa quiser o prompt alinhado.
5. `acao_testes._check` quebra com `KeyError` se o árbitro mandar uma perícia fora de `SKILLS` (ex.:
   "arcanismo") — `_parse_intent` já filtra isso no caminho real; só aparece chamando o motor com intenção crua.
