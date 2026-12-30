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

- [ ] P1. Mesa: contexto do narrador sem o "protagonista" do solo; cada herói com o estado dele (vida,
      caído/inconsciente, condições, frente) e quem está em cada frente; o estado vale sobre os
      "Últimos acontecimentos". Módulo novo (`app/mesa_contexto.py`), `_narrar` não cresce.
- [ ] P2. Solo: PRESENÇA/PERCEPÇÃO de `memory.validar` também para o ator com segredo fora de cena.
- [ ] P3. Solo: a narração que leva o herói a outro ponto do mapa sem o motor aceitar vira problema da cena
      (reescrita única; sem ela, a narração segura do motor).
- [ ] P4. Testes dos casos do cartão (cartão que voou não segue segurado; consciente × inconsciente;
      fora de cena não aparece presente; local do cabeçalho = local da cena) + vizinhança.
- [ ] P5. Gates (ruff, catraca), push, PR draft, CI, resultado.

## Sobreposição com o 329 (Narrador se perde, 290/296 reaberto)

A registrar ao fim (ver seção de entrega).

## Checkpoint

- 30/12: investigação fechada, causas 1–3 provadas. Próximo passo: P1.
