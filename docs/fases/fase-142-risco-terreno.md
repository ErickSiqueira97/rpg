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
- [ ] 3. Correção na causa (`app/escolhas.py::_padrao_do_marco`): ação que só se informa (ler, observar, estudar,
  perguntar, ouvir…) não é avanço na rota; a escolha fica aberta.
- [ ] 4. Teste focado em `tests/test_rotina_escolta_mecanica.py`; gates (ruff, catraca, testes da escolta/jornada).
- [ ] 5. Bancada de novo (PV antes/depois) e PR em draft.

## Divergências

- (nenhuma ainda)
