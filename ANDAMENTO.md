# ANDAMENTO — Torre PR 11 (interface)

Checkpoint curto para retomar depois de um restart. O detalhe é `docs/fases/fase-torre-pr11-interface.md`.

- Branch: `caju/torre-pr11-interface` (base `774fa09`, PR 10).
- [x] Etapa 1 — serviço e rotas (`17a2514`): `app/torre_servico.py`, `app/rotas_torre.py`, `app/torre_mesa.py`,
  ganchos em `grupo.py`/`grupo_rodada.py`/`grupo_mesa.py`/`grupo_historias.py`; `tests/test_torre_servico.py` 8 verdes.
  Vizinhança (Torre + mesas + rankings, SQLite) rodando na hora do commit.
  Vizinhança depois: Torre ×11 + mesas + rankings/liga (SQLite) **392 verdes**.
- [x] Etapa 2 — tela solo (`63d284b`): `torre-entrada.js`, `torre.js`, `torre.css`, aba 1ª do `lobby-abas` (grade 6
  colunas), `grupo.js` manda a mesa da Torre para a aba Torre; testes da casa (5→6 abas) atualizados.
- [ ] Etapa 3 — grupo na tela (luta com ação por herói, votação) — conferir com a semente `scripts/ux/semear_torre.py`.
- Servidor local desta sessão: porta 8791, banco `/tmp/torre11/db/rpg.sqlite`.
