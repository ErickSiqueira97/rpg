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
