# Fase: Orçamento de turnos — teto 60/dia com válvulas (cartões 170 e 72)

Decisão do Erick (25/12 13:35): o teto diário do plano grátis sobe de 40 pra **60 turnos/dia**, com as válvulas da proposta da Sol. Ele autorizou a execução em 25/12 13:49. Brief da mesa: `~/workspace/orquestracao-claude/orcamento-turnos-brief.md`. Medir de novo (anunciado × real) na prova do trio; se o real ficar ≤ anunciado, o teto pode voltar a 40.

## Válvulas

1. **Começar × continuar:** o teto só barra começar missão/mesa nova; a missão já aberta pode terminar.
2. **Não consomem:** setup (abertura de ato/saga), votação, entrada/saída de sala e erro do narrador não gastam turno.
3. **Derrota devolve metade:** no desfecho por derrota, metade dos turnos gastos naquela missão volta uma única vez (decisão da mesa: devolução de metade via `refund_turn`, em vez da retomada grátis). Vitória e abandono não devolvem.
4. **Anúncio honesto:** avisos ao cruzar 75% e 90% do teto, custo estimado no cartão da missão ("cabe / não cabe hoje") e anúncio itemizado por etapa (começar · rodadas · resolução), com o desfecho mostrando anunciado × real.

## Ordem (PRs pequenos)

1. Constantes 40 → 60 (grátis, trial e narrador) + testes do padrão novo.
2. Válvula 1: trava de começo (`criar_saga` e abertura de mesa) e continuação liberada no `narrator.py`.
3. Válvula 3: devolução de metade na derrota.
4. Válvula 2: abertura sem cobrança (solo e grupo) + testes-trava do que já não cobra.
5. Válvula 4: avisos 75%/90% + custo estimado no cartão; depois anúncio itemizado e itemização no desfecho.

## Checkpoint — Parte 1 (25/12, conta 2)

- `app/config.py`: defaults de `narrador_turnos_ia_dia`, `free_turns_per_day` e `trial_turns_per_day` (campos e loaders) de 40 → 60. O trial sobe junto porque `daily_limit()` o usa pro plano trial e o desenho é trial = grátis no teto; Pro segue sem teto.
- Testes: padrão atualizado em `tests/test_limite_ia_jogador.py` + travas novas (59 usados joga; 60 para com mensagem citando 60; Pro sem teto com os defaults novos).
- Gates locais: pytest focado 61 passed / 1 falha intermitente pré-existente (`test_todos_com_429_fecham_com_a_narracao_de_reserva_no_prazo`, trava de tempo de parede que também falha na base sob carga — provado alternando base/branch); JS 5/5; ruff verde; catraca exit 0.
- Ressalva de deploy: se `NARRADOR_TURNOS_IA_DIA`, `FREE_TURNS_PER_DAY` ou `TRIAL_TURNS_PER_DAY` estiverem fixadas em 40 no ambiente (EasyPanel), a variável manda sobre o default e o teto em produção não muda — conferir no deploy.
