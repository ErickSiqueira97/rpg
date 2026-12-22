# RESUMO: Torre Infinita, PR 06 (queda e recuo: o fim da subida solo)

Branch `caju/torre-pr06-queda-recuo`, empilhada no head do PR 05 (`39ababb`, com a pilha 01–05 inteira).
Commits locais, **sem push e sem PR**: a publicação é da mesa. Documento da fase:
`docs/fases/fase-torre-pr06-queda-recuo.md`. Checkpoint: frente concluída.

Commits: `88fce98` (doc da fase), `41f6a9b` (`app/torre_saida.py` e a saída numa transação da store), `9b5380b`
(testes), mais o commit deste RESUMO.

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
