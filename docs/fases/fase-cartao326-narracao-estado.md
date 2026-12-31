# Cartão 326 · D7 — a narração recicla e contradiz o estado do jogo

Origem: playtest geral do Quati (fatia A–S, 29/12, conta nível 2, desktop). Missões: "As Provas dos Novatos"
(mesa em grupo, combate com Severino) e "A Cicatriz do Multiverso" (saga solo, Ato I em Porto de Véspera).
Sintomas: o cartão voa e continua segurado; herói consciente e inconsciente ao mesmo tempo; cabeçalho "Cais"
com a narração nas salinas/armazém; Lucrécio fora de cena aparece presente. Esperado: a narração só afirma o
que o estado (o servidor, juiz) sustenta.

Branch `caju/cartao326-narracao-estado` (Conta 3), a partir da main `52c2222a`.

## Causa raiz (provada com o prompt real e o validador real)

1. **Mesa em grupo: o bloco MUNDO entregue ao narrador contradiz o bloco GRUPO.** `grupo_narracao._narrar`
   manda `format_world(mundo sem "grupo")`, o formato do jogo solo, sobre o mundo comum, que não tem
   protagonista. Dump da rodada das Provas com Ana a 0 PV (teste descartável, mesmo caminho da API):
   - `GRUPO: - Ana …: vida 0/9 · frente: Sala do Mapa em Branco` (sem dizer que ela caiu);
   - `MUNDO: Vida: None/None … Condições: nenhuma · Itens: nenhum · Equipado: nada ·
     Ataque do protagonista: desarmado · Local exato do protagonista: início da cena`;
   - `NPCs presentes na cena: a rival de outra turma` — calculado sem a frente de cada herói.
   O narrador recebe dois estados para "o protagonista" (de pé, sem condição, de mãos vazias, num lugar
   nenhum) e para cada herói (0 PV), mais "Últimos acontecimentos" com a prosa antiga sem regra de qual vale.
   É a fonte do "consciente e inconsciente ao mesmo tempo" e do que já saiu da mão continuar na mão.
2. **Solo: a trava pós-geração não enxerga o NPC com segredo.** `memory.validar` (PERCEPÇÃO e PRESENÇA) só
   percorre `world["npcs"]`. Lucrécio Dízimo é ator com segredo (`segredos.atores`) e fica fora de `npcs`
   até a narração o pôr no painel. No Cais, o estado diz `Lucrécio Dízimo (fora de cena)` e
   `NPCs presentes: nenhum`, mas "Lucrécio Dízimo observa você de perto, encostado no balcão." e
   "Lucrécio sorri e diz: …" passam sem acusação (`validar` devolve `[]`).
3. **Solo: a narração muda de ponto do mapa e o motor recusa o local em silêncio.** O `<estado>` do narrador
   diz `local: Salinas do Relento`; `validate_narrator_patch` descarta (o jogador não declarou movimento, ou
   o motor já levou a cena a outro ponto neste turno, `_movidoPeloMotor`, como na chamada única, que escreve
   a prosa antes do motor) e a prosa fica como veio. O cabeçalho (`mundo.local`) diz Cais e o texto, salinas.

## Plano

- [x] P1. Mesa: contexto do narrador sem o "protagonista" do solo; cada herói com o estado dele (vida,
      caído/inconsciente, condições, frente) e quem está em cada frente; o estado vale sobre os
      "Últimos acontecimentos". Módulo novo (`app/mesa_contexto.py`), `_narrar` não cresce.
- [x] P2. Solo: PRESENÇA/PERCEPÇÃO de `memory.validar` também para o ator com segredo fora de cena.
- [x] P3. Solo: a narração que leva o herói a outro ponto do mapa sem o motor aceitar vira problema da cena
      (reescrita única; sem ela, a narração segura do motor).
- [x] P4. Testes dos casos do cartão (cartão que voou não segue segurado; consciente × inconsciente;
      fora de cena não aparece presente; local do cabeçalho = local da cena) + vizinhança.
- [ ] P5. Gates (ruff, catraca), push, PR draft, CI, resultado.

## O que mudou, por arquivo

- `app/mesa_contexto.py` (novo): `linha_do_heroi` (vida, "caído a 0 PV, inconsciente (não fala nem age)", "morto",
  condições, frente), `mundo_da_mesa` (o `format_world` do mundo comum sem as linhas do protagonista do solo;
  "NPCs presentes na frente X (lista do motor)" por frente ocupada; sem frentes, "Local da cena: …") e
  `REGRA_DA_MESA` (o estado vale sobre os últimos acontecimentos; caído não fala, não age, não segura; o que saiu da
  mão não volta sem ação).
- `app/grupo_narracao.py`: o GRUPO e o MUNDO da rodada vêm do módulo novo (o `_narrar` não cresceu).
- `app/memory.py`: PERCEPÇÃO e PRESENÇA saem de `validar` para `conferir_ausentes`/`_fora_de_cena`, que incluem o
  ator com segredo de nome próprio fora do painel; "não está/não aparece" entra na régua de ausência (a narração
  certa "Lucrécio não está aqui" não é acusada). `validar` cai de 32 para 23 na catraca.
- `app/story.py`: a regra de aceitação do local do narrador vira `local_aceito`/`e_a_regiao` (mesma regra, reusada).
- `app/local_da_cena.py` (novo): `local_recusado` — o `<estado>` leva a outro ponto do mapa da missão e o motor não
  aceita → "LOCAL: …" entra nos problemas da memória (reescrita única; sem ela, narração segura do motor). Mesmo
  ponto com outro nome, lugar fora do mapa, região inteira e abertura não acusam.
- `app/turno_etapas.py`: `ConferenciaCena.problemas` soma `local_recusado` aos problemas da memória.
- `tests/test_cartao326_narracao_estado.py`: os 4 casos do cartão (10 testes). Na main reprovam 8; os 2 que passam
  lá são guardas (a trava do inventário do solo já segurava o objeto fora da mão; Lucrécio na cena dele pode
  aparecer).

## Divergências do plano (nomeadas)

- O "cartão" das Provas dos Novatos é só texto (pista e segredo da rival), não objeto do estado: não há portador para
  conferir na mesa. A correção na mesa é a fonte (o estado contraditório entregue e a regra de precedência sobre a
  cena anterior); o objeto do solo já tinha trava e ficou com teste de guarda. Transformar o cartão em objeto da
  missão é mudança de conteúdo (dados da missão), fora desta frente.
- A mesa continua sem reescrita (1 chamada por rodada, decisão anterior): não ganhou trava pós-geração de presença.

## Sobreposição com o 329 (Narrador se perde, 290/296 reaberto)

- Causa comum corrigida aqui: o contexto que a mesa entrega ao narrador (estado duplo do "protagonista", presença sem
  frente, sem precedência sobre os "Últimos acontecimentos"). Se o 329 mexer no prompt da mesa, deve partir de
  `app/mesa_contexto.py`, não do `format_world` cru.
- Fica com o 329: "rodadas repetidas" por falha do provedor/reserva e recomeço do narrador (família 290/296). Não
  reproduzi aqui texto reciclado determinístico fora do estado; o `_sem_repeticao` da mesa segue como estava.

## Checkpoint

- 30/12: investigação fechada, causas 1–3 provadas.
- 30/12: P1–P4 feitos e commitados (c4840c60, 644b133c, 389c0b7b, 490d8cc1); ruff e catraca verdes. Próximo: suíte inteira, PR, CI.
- 30/12 (retomada): diff revisado contra a main 52c2222a (main não andou); ruff e catraca verdes de novo; testes do
  cartão 10/10. A catraca aponta 3 ganhos em arquivos de outras frentes (`llm_gateway`, `pagamentos`, `rotas_comum`):
  não gravados aqui, para não conflitar. Vizinhança (133 arquivos que tocam memória, story, mesa e turno) rodando;
  PR draft pedido ao conector. A suíte anterior parou em `test_carga.py::test_cem_jogadores_simultaneos` (tempo, 35 s):
  separar carga da máquina de falha real rodando-o sozinho aqui e na main.
- 30/12: vizinhança verde (3692 passed, 74 skipped). `test_carga` sozinho no branch passa (31 s): era carga da suíte
  paralela. Branch empurrada (head 5b14e979) e op da fila atualizada. Resto da suíte (325 arquivos) rodando.
- 30/12: resto da suíte verde (3934 passed, 52 skipped): a suíte inteira está verde localmente. O
  `create_pull_request` do conector estourou 30 min esperando aprovação. A API pública não mostra PR nem checks: o PR
  fica com o vigia, pela op `pr-cartao326-narracao-estado-conta3` da fila, com o head final. Fase fechada até o
  checkpoint; P5 só depende da abertura do PR e do CI.
