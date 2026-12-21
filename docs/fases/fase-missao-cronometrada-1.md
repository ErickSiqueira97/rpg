# Missão cronometrada 1 — Missão 04, "A Caverna dos Cogumelos Cantores"

Fonte da verdade do andamento. Branch `caju/missao-cronometrada-1`, base `66b7764` (origin/main com o #319),
worktree `rpg-missao-cronometrada`, perfil conta 3. Teste de tempo pedido pelo Erick: quanto a máquina leva para
fazer uma missão completa pelo importador, etapa por etapa. Push, PR (etapa 4) e CI (etapa 5) são do Caju.

## A missão

- id `caverna-dos-cogumelos-cantores`, carta 4/76, rank E, nível 2, 10 a 12 turnos, solo e mesa (1 a 4).
- Besta nova `madre_esporacia` (planta, vida 20, CA 12, psíquico; resiste a psíquico, vulnerável a fogo).
- Capanga `esporo_zumbi` (vida 5, CA 10). NPC com segredo: Ivo Musgo, o curandeiro (marco `notaCerta`).
- Escolha votável em `aldeoesEncantados` (cantar junto × levar à força); desfecho opõe silenciar/queimar a Madre ×
  ajudar o fungo a viver (com eco próprio) × selar a gruta com a Madre viva.
- Item: Ampola de Seiva Cantora (acessório, incomum, medicina +1), da Poção de Cura da carta.
- Gancho: forma `consequencia` (o vizinho no rank E, `travessia-livro-de-contas`, é `porta_rank`).
- Arte: `artes-limpas/arte-04.png` (conferida: sem selo, sujeito no quadro). Mapa: "Grutas do lago luminoso",
  casamento aproximado, conferido visualmente (gruta natural, ilha no lago luminoso, entrada com tochas, paleta
  turquesa; sem construção que contradiga).
- Névoa: com o #313 na main, a missão foi regerada pelo importador atual — o mapa nasce com `nevoa`
  (raio 94) e passa no `nevoa.conferir`. Correção da validação `_nevoa` (comentário 7896354325 do PR #323):
  `bocaDaGruta` e `esporosDaEntrada` saíram do lugar da partida ("Boca da gruta") para um lugar próprio,
  "Primeira câmara da gruta", logo depois da boca — a névoa tem o que revelar na chegada. O fundo do mapa
  também foi recortado para 1600×1120 (proporção da carta 10:7, padrão do #349).

## Checkpoint

- [x] Base: `git fetch` ok, reset para origin/main `66b7764`.
- [x] Etapa 1: carta lida, mapa escolhido e conferido, pacote do teste montado, YAML escrito e conferido.
- [x] Etapa 2: dry-run e geração real (autoconferência ok, 188 testes amarrados verdes, 101,7 s) — commit `c2138c8`.
- [x] Etapa 3: suíte completa, testes JS e idempotência (ver resultados abaixo).
- [ ] Etapa 4 (Caju): push e PR. Etapa 5 (Caju): CI 16/16.

## Tempos (relógio da VM, UTC; `cronometro.log`)

| Etapa | Início | Fim | Duração |
|---|---|---|---|
| 1. Preparação, casamento e YAML | 21:04:02 | 21:06:57 | 2 min 55 s |
| 2. Geração (dry-run + real) | 21:06:57 | 21:08:58 | 2 min 01 s (0 recusas do gerador) |
| 3. Testes até verde | 21:08:58 | 21:44:31 | 35 min 33 s (35 min 07 s de espera) |

Esperas (`cronometro.log`):
- 21:09:10 → 21:19:11: suíte completa do pytest em série, parada pelo `-x` no `test_carga` (linha registrada
  retroativamente às 21:19).
- 21:19:21 → 21:44:27: resto da suíte em 4 lotes paralelos (o mais lento levou 22 min 55 s) e prova do
  `test_carga` sozinho no head e na base.

## Testes (venv `proactivity/missao-02-geracao-19-12/venv`, `TMPDIR=tmp-testes`)

- Validação embutida do importador: autoconferência ok, 16 arquivos amarrados, 188 passed.
- Suíte completa (3.596 coletados): 3.573 passed, 22 skipped e 1 falha alheia:
  `tests/test_carga.py::test_cem_jogadores_simultaneos` (p95 de 37,7 s contra o teto de 30 s). Falha igual na
  base `66b7764` (37,9 s) num worktree temporário: é a lentidão da VM, não desta missão. Teste não mexido.
- Testes JS (`node --test tests/js/*.test.mjs`): 272 passed.
- Idempotência: rodar o importador de novo não muda nenhum byte.
- Nenhum arquivo de `app/` mudou: ruff e catraca não são afetados.

## Divergências

- A entrada da Missão 03 (`minas-do-rei-sem-sombra.yaml`) não está na main: foi lida da cópia em
  `proactivity/missao-02-geracao-19-12/repo/rpg-fase-1-importador-missoes/`.
- O desafio de Combate da carta (esporos-zumbi na entrada) entra como capanga `esporo_zumbi` e marco de exploração
  com teste do motor (`esporosDaEntrada`): o importador aceita um só marco de combate, e ele é da besta.
- A tabela de distribuição do `docs/mapa-do-que-falta.md` foi atualizada só na célula E da Missão solo (3 → 4); a
  célula D segue sem a Missão 02 (#292), que não a atualizou.
