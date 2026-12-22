# RESUMO: Torre Infinita, PR 04 (continuidade de recursos e descanso)

Branch `caju/torre-pr04-continuidade`, empilhada no head do PR 03 (`e4a0134`, com a pilha 01 + 02 + 03 inteira).
Commits locais, **sem push e sem PR**: a publicação é da mesa, que rebaseia quando os PRs de baixo mergearem.
Documento da fase: `docs/fases/fase-torre-pr04-continuidade.md`. Checkpoint: frente concluída.

## Arquivos

- **Mudaram:** `app/torre_motor.py` e `app/torre_store.py`.
- **Novos:** `tests/test_torre_continuidade.py` e `docs/fases/fase-torre-pr04-continuidade.md`.
- Nada fora da Torre mudou: o motor das missões, `inventory.py`, `merge_satchel`, as mesas e a loja estão
  intocados. A mochila real só é mexida no encerramento da subida (ou na saída individual), por dentro da store
  da Torre.

## Como funciona

- **Entrada** (`abrir_subida_solo`): PV/PE cheios da ficha (fora da missão a vida é a cheia, como na cidade). Os
  consumíveis da mochila real (categoria `consumivel`) ficam registrados em `consumiveis_entrada`, o retrato que
  a store nunca muda. A mochila real não muda na entrada.
- **Cada andar** entra com o que **resta do registro** (`consumiveis`), nunca com a mochila real: sem kit novo e
  sem reposição de fora (o que o herói comprar no meio é dele, mas não entra na subida). Depois de cada ação, o
  inventário da luta é filtrado contra o registro, então ele só encolhe.
- **Consumo persistente**: o participante (PV, PE, consumíveis) agora é gravado **na mesma transação** da subida
  (`torre_atualizar_subida(..., recursos=)`). Uma poção gasta nunca fica gravada num lado só. Se o processo cai
  antes da gravação, nada foi gravado, e a ação refeita (mesma semente) gasta uma poção só.
- **Encerramento** (`torre_motor.encerrar` → `torre_encerrar_subida`, e também `torre_sair_participante`): na
  transação que tira o herói de `ativo`, o que ele gastou (entrada − restantes) sai da mochila real, e o resto
  continua dele. Roda uma vez só, porque só vale para participante ativo, e a trilha `mochila` tem chave. Se o
  gasto já não está na mochila (usado ou vendido fora da Torre), nada é inventado e ele fica anotado em `faltaram`.
- **Descanso enxuto** (`descansar`): só na etapa `intervalo` depois de uma vitória, uma vez por intervalo. Dá
  **+25% do PV máximo (piso) e +2 PE**, com os tetos. A segunda tentativa no mesmo intervalo é recusada. Também é
  recusado antes do 1º andar, com luta em curso e com queda pendente. Ele é gravado em `combate.descanso` e na
  trilha `descanso` (com chave por intervalo).
- **R07**: na luta da Torre, "descanso curto/longo" por texto é recusado (`AcaoRecusada`, sem turno e sem
  gravar). O mundo da luta já entra com `descansoCurto` gasto, então o motor recusaria também, se o texto escapar
  do filtro.

## Escolhas que a mesa precisa ver

1. **PROVISÓRIA: arredondamento dos 25%** (decisão aberta nº 1 do Astra, o Erick não decidiu). Usei o **piso**
   (93 → 23), que é o padrão das frações de vida do motor (`chefe.custo_do_atalho`, `vidaMax // 5`). Não há cura
   percentual no motor. A regra está numa constante e numa função (`DESCANSO_PV_DIVISOR`, `valores_do_descanso`),
   e cada descanso grava `"arredondamento": "piso (provisório)"` na trilha.
2. **O que atravessa de um andar para o outro.** O desenho só diz que PV e PE não resetam. Para o resto, a regra
   que segui é: passa o que, no motor das missões, só um descanso longo devolveria, porque na Torre não há
   descanso longo.
   - **Atravessam:** as **condições**, com os prazos, as salvaguardas e as fontes delas, e elas acabam pelas
     regras do próprio motor. Também os usos gastos do mundo (períodos `missao`/`descanso_longo`), os dados de
     vida, as marcas de "já usei" (`retomarFolegoUsado`, `surtoUsado`, `maiorUsada`, `recuperacaoArcana`...) e o
     equipamento do 1º andar.
   - **Não atravessam:** a **vida temporária**, as formas, o elixir, os efeitos temporários de poção, as
     condições que favorecem o herói (invisível, escondido), a zona e o turno.
   - **Por quê:** é a leitura conservadora. Nada que ajude o herói passa sem o desenho dizer, e nada que o
     atrapalhe some de graça (R01/R07).
   - O PR 03 deixava os usos `missao` e o descanso curto voltarem a cada andar (mundo novo por andar). Era uma
     recuperação gratuita, e agora está fechada.
3. **Divergência com o desenho: descanso em todo intervalo.** O desenho fala em "andar de descanso a cada 5
   andares" e em "empurrar = 1 PE + bônus de prestígio". O brief e o checklist do Astra pedem o descanso "uma vez
   por intervalo", e eu segui o brief. Se valer o "a cada 5", é uma trava de uma linha em `descansar`. O "empurrar"
   e o bônus de prestígio ficam para o PR do ranking/marcos. **A mesa leva isso ao Erick.**
4. **Não implementado: "PE regenera devagar (ex.: 1 PE por andar)"** (desenho, item 4, dado como exemplo). Nem o
   brief nem o checklist pedem. Hoje o PE só volta pelo descanso e pelos consumíveis.
5. **Janela que fica aberta: a mochila real não é travada durante a subida.** A mochila real não é travada
   durante a subida (travar mudaria o comportamento fora da Torre, e isso está fora dos limites). Se o herói gasta
   fora da Torre a mesma poção que registrou, o encerramento não acha a unidade, anota `faltaram` e não inventa
   nada. Fechar de vez pede uma de duas coisas: (a) guardar os consumíveis em custódia na entrada e devolver as
   sobras, ou (b) a entrada da Torre (PR 11) bloquear a mochila enquanto houver subida ativa. É decisão do Caju.
6. **Equipamento travado no 1º andar**, e não na abertura da subida, porque o participante não tem coluna de
   equipamento. Sem nada vestido, atravessa `None`, e não `{}`, porque com `{}` o motor lutaria de mãos nuas. Entre abrir a subida e abrir o andar 1 ainda dá para trocar. O PR 11 resolve ao abrir o 1º andar
   junto com a subida.
7. **A gravação junta substitui o "espelho depois" do PR 03.** O `_reconciliar` continua para subidas gravadas
   antes, e agora também reconcilia os consumíveis, que só podem encolher.
8. Só há caminho de texto para usar poção na luta ("bebo a poção de cura", `pocao_texto`). Um botão "Usar" da
   Torre é do PR 11, e ele deve passar por `agir` ou por uma função equivalente que filtre o registro.
9. Não há item da Torre no `docs/mapa-do-que-falta.md`, então não há `[x]` para marcar.

## Verificação

- `pytest tests/test_torre_continuidade.py`: **15 verdes**. Cobrem:
  - a poção gasta sai da mochila ao encerrar, e a não gasta fica;
  - a poção não se duplica com queda do processo e retomada por um Store novo;
  - R03: sem kit novo nem reposição de fora ao trocar de andar;
  - a saída individual também reconcilia, e uma vez só;
  - o gasto que sumiu fora da Torre é anotado e nenhum item é inventado;
  - os valores do descanso (piso e tetos);
  - um descanso por intervalo, com a 2ª tentativa recusada, e um descanso novo no intervalo seguinte;
  - o descanso é recusado antes do 1º andar, na luta e com queda pendente;
  - o descanso por texto é recusado (curto e longo);
  - condições e usos atravessam o andar, e a vida temporária e o "invisível" não;
  - o equipamento fica o do 1º andar.
- **Mutação**: tirei 5 peças do código, uma de cada vez, e cada uma derruba pelo menos 1 teste. As peças: a
  reconciliação, o filtro do registro (kit novo por andar), o filtro de descanso por texto, o estado que
  atravessa e a gravação junta.
- Vizinhança no SQLite: Torre ×4, inventário (×2 + mochila do duelo), engine, chefe e combate (×3): **164 verdes,
  17 pulados** (PG sem URL). Mesas (`grupo`, `c10`, `krampus`, `mesa_servico`, `concentracao_mesa`,
  `fase1d_marcos_grupo`, `grupo_provas`): **83 verdes**. A suíte completa não foi rodada.
- `ruff check app tests/test_torre_continuidade.py`: limpo. `python scripts/catraca.py`: exit 0 (54 acima de 12,
  nenhuma nova; mypy do motor 0). Ambiente: `../venv-verif/bin` no PATH.
