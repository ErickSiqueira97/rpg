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
- [x] 3. Correção em `carregarSalas` (o único caminho da lista, commit `823df829`): `vigiarSalas()` relê a lista a
  cada 5 s e na volta da aba do navegador, só com a vista Salas na tela; a releitura de fundo não avisa erro. Prova na
  tela depois da correção: com a aba já aberta, as três telas passaram a mostrar a sala nova sem novo toque.
- [x] 4. Testes: dois em `tests/js/evento-e-sala.test.mjs` (os dois FALHAM no código da base) e
  `test_446_rotina_publica_aparece_para_o_trio_nos_dois_bancos` em `tests/test_salas_publicas.py` (o repro da sessão
  anterior, sem o remendo `liberada`; contrato do servidor, passa já na base; PostgreSQL com `RPG_TEST_POSTGRES_URL`).
  O `tests/test_zz_446_local.py` saiu.
- [x] 5. Gates: vizinhos (amigos, convites, grupo*, mesa*, salas, sala-espera/fecha, farol em mesa, design d1/d3,
  eventos, trava de rank) 301 passaram, 1 pulado (o caso PG sem a variável; passou à parte no PG 16 local).
  `ruff check .` (0.16.9, a do CI) limpo; `scripts/catraca.py` rc 0; `node --test tests/js/*.test.mjs` 759/759.
- [x] 6. Rebase na main `76b57916` (#808, sem conflito), branch pushada, PR draft pedido ao conector (corpo em
  `comentarios/446-conta3-pr-corpo.md`), relatório em `comentarios/446-conta3-20270101.md`. Sem merge.

## Causa raiz

`static/aventuras.js`, `carregarSalas()`: a lista de Salas só era pedida ao servidor no toque da aba
(`#aventuras-vista-salas`) ou numa carga geral do app. Nada a relia enquanto a vista estava aberta, e o servidor não
empurra nada. Quem já estava em Salas quando a mesa virou pública continuava vendo a foto antiga (0 salas).
O servidor (`app/grupo_salas.py`) estava certo nos dois bancos.
