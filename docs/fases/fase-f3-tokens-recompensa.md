# Fase F3 — tokens de CSS: `recompensa.css`

Frente F3 do plano anti-cara-de-IA (`refatoracao-sem-cara-de-ia-23-12/plano.md`, tabela F3, item 5; cartão 108).
O item 5 media o trio recompensa + pos-partida + convite-mesa (60 valores); pos-partida e convite-mesa já foram
migrados (#493, #492). Esta frente é só o `recompensa.css`.

Branch: `caju/f3-recompensa-css` (worktree `rpg-f3-conta3-recompensa`, conta 3), base `main` a6a274d6 (pós-#501).
Sem push e sem PR: a mesa publica. Provas em `~/workspace/orquestracao-claude/f3-recompensa-provas/`.

## Regras da migração (as mesmas das frentes F3 aprovadas: #477, #479, #485, #489, #492, #493, #499, #500)

1. Espaço (margin/padding/gap) vai para o passo mais próximo da escala F3.0: 0,25 `--espaco-minimo`, 0,375
   `--espaco-compacto`, 0,5 `--espaco-grupo`, 0,75 `--espaco`, 1 `--espaco-amplo`, 1,5rem `--espaco-largo`.
   Negativo = `calc(-1 * var(--token))`. Fora da faixa fica literal e listado no RESUMO.
2. Cor: as cores S23 (raridades do fim da missão, `recompensa.css:18-25`) vão para os tokens da paleta. S24, S25 e S3
   não moram neste arquivo (pos-partida.css e convite-mesa.css). Cores D1–D12 não migram.
3. Fonte: `font-size` na escala `--fs-*`; `font-family` literal em `--titulo`/`--texto`. Raio: token equivalente;
   `50%` não muda.
4. Só `static/recompensa.css` (mais este doc e o `RESUMO.md`). Nenhum JS, nenhum pin.

## Checkpoint

- [x] Passo 1: stylelint antes, **24 avisos** (19 espaço, 5 cor, 0 fonte, 0 raio); `f3-recompensa-provas/stylelint-antes.json`.
- [x] Passo 2: prints "antes": 18 (3 telas × claro/escuro × topo/meio/fim) + estilos computados (`ferramentas/capturar.mjs`).
- [x] Passo 3: migração do espaço: `dc2bee0a` (19 valores, 14 declarações).
- [x] Passo 4: cores S23 nos tokens das raridades do jogo (E1/Mochila): `65e80617`.
- [x] Passo 5: stylelint **24 → 0**; 18 prints "depois" + lado a lado; 504/7.068 propriedades mudaram (396 espaço, 108 cor), todas previstas.
- [x] Passo 6: peso: o recompensa.css não está na primeira tela; o arquivo vai de 1.353 → 1.417 B gzip (+64).
  pytest focado **93 passed**: estáticos (frente_c, peso, cota, CSP, paleta, contrapeso) 44 + vizinhança (liga ×4,
  emblemas, xp_teto, aventura_tela) 49 (`logs/pytest-*.log`). Uma 1ª rodada com tudo junto (-n 4, /tmp cheio por
  outra sessão) passou de 20 min e foi parada pelo limite do terminal, sem resultado; dividida, rodou em 2,5 min.
- [x] Passo 7: `RESUMO.md`.

**Estado: concluído.** Falta só a mesa publicar (push + PR). Decisões em aberto para a mesa: RESUMO, divergências 1–3.
