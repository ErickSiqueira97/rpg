# Fase 142 — risco do terreno na Escolta (conta 2)

Branch `conta2/142-risco-terreno`, base `ssh/main` 9e9c00a1. A correção original do cartão 142 mergeou no PR #517
(saída padrão `longa` quando o jogador vence um teste mirando o marco `rotaEscolhida` sem dizer a rota).
Risco mapeado e nunca testado: **ler o terreno antes de escolher** contar como "avançar sem dizer qual" e cobrar
a rota longa.

## Checkpoint

- [x] 1. Reproduzir no motor (`escolhas.registrar` com teste vencido): "Leio o terreno antes de escolher a rota."
  aplica a padrão e cobra 4 PV (rank C) com qualquer perícia, Percepção inclusive. "Leio o terreno." (sem citar
  rota/escolha) não dispara — o gatilho é `_mira` achar a raiz "rota"/"escol" no texto.
- [x] 2. Reproduzir na bancada HTTP (servidor local, narrador roteirizado que pede Sobrevivência para "terreno",
  d20 = 15, contas novas, termo aceito): Escolta de Véspera (rank E).
  - "Leio o terreno antes de escolher a rota." → PV 9/9 → 7/9, "⚖️ Sem uma saída dita, segue a padrão: Pegou a
    rota longa…", `escolhasFeitas = [("longa", padrao=True)]`, chips fechados. **Reproduz.**
  - "Leio o terreno." → PV 9/9 → 9/9, escolha segue aberta.
- [x] 3. Correção na causa (`app/escolhas.py::_padrao_do_marco`, commit `fb5dd166`): ação que só se informa (ler,
  observar, estudar, perguntar, ouvir…, ou "antes de escolher/decidir") não é avanço na rota; a escolha fica aberta.
- [x] 4. Teste `test_ler_o_terreno_mirando_a_rota_nao_escolhe_nem_cobra` (3 casos): vermelho sem a correção, verde com
  ela. Gates: ruff ok; catraca exit 0 (só melhoras); escolhas + rotina + marco + jornada da Guilda: 844 passed.
- [x] 5. Bancada de novo: "Leio o terreno antes de escolher a rota." → PV 9/9 → 9/9, escolha aberta; em seguida
  "Pego a rota curta…" → curta, PV 9/9, +5 Runas. PR #712 em draft.

## Divergências

- Ação que mistura "leio o terreno" com um avanço sem dizer a rota agora não ganha a padrão: a escolha fica aberta
  com os chips (o pior caso é perguntar de novo, nunca cobrar PV sem escolha). Quem nunca se informa e só avança
  ("Convenço o carregador…: rota escolhida") continua recebendo a padrão — a jornada da Guilda segue verde.
