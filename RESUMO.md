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

- **Decisão aberta nº 8 do Astra (voto de desconectado), do Erick:** não há timeout nem voto presumido. Sem o voto de
  todos os ativos, a votação fica aberta, e o próximo andar não abre. Hoje a mesa sai disso de dois jeitos: com o
  voto que falta ou com o recuo de quem não vota. A decisão nº 8 define o resto.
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
