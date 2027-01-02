# Fase: cartão 446 — Salas públicas não aparecem na lista

Branch `caju/cartao446-salas-publicas-lista` · Conta 3 · PR draft, sem merge.

## Prova (trio QA, 01/01 18:23)

A Sol abriu uma mesa PÚBLICA (Rotina D, Relicário) e Aventuras › Salas leu 0 para os três jogadores. O Bambu só
entrou pelo popup de convite.

## Checkpoint (fonte da verdade)

- [x] 1. Repro da sessão anterior rodado (`tests/test_zz_446_local.py`): pela **API**, a sala aparece para os três, no
  SQLite e no PostgreSQL 16 (sem o remendo `liberada` do repro). Criação grava `"publica": true` no `dados_json`, a
  consulta `state = 'lobby' AND dados_json LIKE '%"publica"%'` casa nos dois bancos (tradução do `_sql` conferida) e o
  `_aberta_para` não filtra por rank.
- [x] 2. Repro na **tela** (Playwright, 412×892, servidor local): com a aba Salas já aberta quando a sala vira pública,
  a lista fica parada na foto do toque. A API já devolvia a sala nova, e as três telas seguiam sem ela (com
  o banco vazio, "0"). Só um novo toque em Salas relia a lista.
- [ ] 3. Correção em `carregarSalas` (o único caminho da lista): a vista Salas se relê sozinha enquanto está na tela.
- [ ] 4. Testes: JS (falha sem a correção) + teste Python definitivo do fluxo do trio (SQLite e PostgreSQL).
- [ ] 5. Gates: vizinhos de salas/mesa/aventuras, `ruff check`, `scripts/catraca.py`, `node --test tests/js`.
- [ ] 6. Push, PR draft, relatório em `comentarios/446-conta3-20270101.md`.

## Causa raiz

`static/aventuras.js`, `carregarSalas()`: a lista de Salas só era pedida ao servidor no toque da aba
(`#aventuras-vista-salas`) ou numa carga geral do app. Nada a relia enquanto a vista estava aberta, e o servidor não
empurra nada. Quem já estava em Salas quando a mesa virou pública continuava vendo a foto antiga (0 salas).
O servidor (`app/grupo_salas.py`) estava certo nos dois bancos.
