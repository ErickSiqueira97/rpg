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
