# ANDAMENTO — Torre PR 11 (interface)

Checkpoint curto para retomar depois de um restart. O detalhe é `docs/fases/fase-torre-pr11-interface.md`.

- Branch: `caju/torre-pr11-interface` (base `774fa09`, PR 10).
- [x] Etapa 1 — serviço e rotas (`17a2514`): `app/torre_servico.py`, `app/rotas_torre.py`, `app/torre_mesa.py`,
  ganchos em `grupo.py`/`grupo_rodada.py`/`grupo_mesa.py`/`grupo_historias.py`; `tests/test_torre_servico.py` 8 verdes.
  Vizinhança (Torre + mesas + rankings, SQLite) rodando na hora do commit.
  Vizinhança depois: Torre ×11 + mesas + rankings/liga (SQLite) **392 verdes**.
- [x] Etapa 2 — tela solo (`63d284b`): `torre-entrada.js`, `torre.js`, `torre.css`, aba 1ª do `lobby-abas` (grade 6
  colunas), `grupo.js` manda a mesa da Torre para a aba Torre; testes da casa (5→6 abas) atualizados.
- [x] Etapa 3 — grupo na tela (`054c666`): seguir explica a votação aberta; conferido com a semente
  `scripts/ux/semear_torre.py` em 412×892.
- [x] Etapa 4 — painel + direitos: o painel (quadros Solo/Grupo, temporada/histórico) já entrou na tela da etapa 2;
  os direitos do PR 05 viram **conquista derivada** (`torre_marcos.conquistas_do_catalogo` + `metricas_da_conta`,
  métrica `torre_marco_<andar>` = marco LIQUIDADO). Teste novo: `tests/test_torre_servico.py` 9 verdes.
  Vizinhança (Torre + grupo/mesa/liga/rankings/economia/perfil, SQLite): **540 verdes, 94 skips (PG)**; ruff limpo;
  catraca exit 0.
- [ ] Etapa 5 — `scripts/ux/checar-torre.mjs` nos 3 tamanhos (não começado; retomada da conta 2 parou antes dele).
- [x] RESUMO.md do PR 11 escrito (etapa 5 nomeada como pendente). Pin `grupo.js?v=33` corrigido em
  `tests/test_sala_fecha_pra_todos.py` (a etapa 2 subiu o pin; o teste prendia o 32).
- Suíte inteira: 6061 verdes / 119 pulados / 2 falhas. A da CSP (barra do `torre.js` com atributo style) foi
  corrigida por CSSOM. A de carga (p95 46,7 s > 30 s) também falha na base do PR 10 com 46,6 s, então é do ambiente.
- Servidor local da sessão anterior: porta 8791, banco `/tmp/torre11/db/rpg.sqlite` (pode não existir mais).
