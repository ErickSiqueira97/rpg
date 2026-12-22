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
