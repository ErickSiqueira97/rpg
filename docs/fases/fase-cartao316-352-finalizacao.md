# Cartões 316 + 352 — finalização atômica da conclusão (solo e mesa)

Branch `caju/cartao316-352-finalizacao` · Sasa (assumiu da Conta 3) · sem merge. O PR é aberto pela mesa.

## Checkpoint

- [x] Mapa dos caminhos de conclusão (solo, passos pulados, mesa)
- [x] Reprodução da mesa do Recado (Avesso, rank E) pela API, 2 contas, d20 fixo
- [x] Correção 316: registro da missão fecha na mesma escrita do pagamento
- [x] Correção mesa: pagar antes de fechar a mesa, idempotente por herói
- [x] Testes (a)(b)(c) reprovando na main (4 testes, 4 reprovam na `e93bb464`)
- [x] Gates: `ruff check app tests` limpo, `python scripts/catraca.py` exit 0, 1120 testes vizinhos verdes

## Mapa: onde cada caminho grava

| O quê | Solo (incl. passos pulados) | Mesa |
|---|---|---|
| Marcos | `story.validate_narrator_patch` → `apply_engine_updates` (`_contornar_se_liberado` grava "pulado") | o MESMO `validate_narrator_patch`/`apply_engine_updates` (`grupo_narracao._narrar`) |
| `objetivoStatus` / decisão | `_decisao_do_jogador` + `_fechar_se_decidido` (mesma função) | idem |
| `fimLiberado` | `desfecho.atualizar` (guarda o MOTIVO: "parado", "recusas"…) | idem |
| XP + `xpPago` | `turno_etapas._xp_da_conclusao`, grava no `save_turn` junto da ficha (346) | `mesa_missoes.pagar` → `pagar_conclusao` por herói, `update_character_sheet` por herói |
| Runas | `wallet.pagar_recompensa` (chave idempotente) | idem, chave `grupo:<mesa>:<herói>` |
| `missoes[].status` | **ninguém fechava** (turno_etapas congela o de antes do turno) | **ninguém fechava** |
| estado da mesa | — | `UPDATE grupos … state='encerrado'` **antes** de pagar, fora da transação |

### Onde a escrita se partia

1. **316 (solo e mesa):** a conclusão grava `xpPago`, `objetivoStatus=concluida` e a recompensa, mas o registro
   `missoes[].status` segue "ativa" (o narrador o lê como missão em curso: `- [ativa] …` no prompt).
2. **Mesa:** a transação grava `encerrado`/`vitoria` e só depois `_pagar_a_noite` paga herói a herói, cada um na sua
   escrita. Uma queda no meio: mesa fechada, herói sem recompensa, sem caminho para refazer (o 346 já anotava isso
   como "fora deste cartão").

## Correção

- `turno_etapas.fechar_registro`: `missoes[].status = "concluida"` ao lado do `xpPago` (no mesmo mundo do `save_turn`).
- `grupo_narracao._pagar_antes_de_fechar`: na missão de mesa, fecha o registro e paga ANTES da transação que grava o
  fim; as linhas da recompensa entram nessa mesma transação. Queda no pagamento → a rodada não grava, a mesa segue
  ativa, as ações voltam e a rodada é refeita.
- `mesa_missoes.pagar`: a chave `grupo:<mesa>:<herói>` entra em `ficha.mesasPagas` na mesma escrita do XP; refazer
  pula quem já recebeu ("já entregue"). Runas e itens já tinham chave idempotente.

## Divergências do brief (nomear no PR)

- **`fimLiberado="parado"` não é "fim não liberado":** o campo guarda o motivo da liberação. "parado" = liberado
  porque a história travou. Não mexi.
- **352, hipótese da Sol (regressão do #734 só no grupo): não confirmada.** A mesa usa o mesmo validador do solo. Na
  mesma ação, solo e mesa creditam (ou recusam) igual. O marco do destinatário dá baixa quando há teste vencido com a
  ação dele. Ações sem teste ("Pergunto aos mineiros…", conversa sem risco) não rolam dado e não creditam, nos dois
  modos. Sem o `world_json` da mesa de produção não dá para dizer qual foi o caso do duo. Pedido: `progressoConclusao`,
  `marcosOrdem` e as rolagens das últimas rodadas da mesa do Recado em `grupos`.
- O que muda no 352 com esta branch: a recompensa da mesa não se perde mais numa queda, e o registro fecha com o fim.
