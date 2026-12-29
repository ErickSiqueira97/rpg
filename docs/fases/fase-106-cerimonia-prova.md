# Fase 106 — Cerimônia da Prova e disciplina dos selos do lobby (Auditoria UX, frente 3)

Fonte: documento da Astra "Jornada do jogador novo" (missao20), itens C-13 a C-17 (cerimônia) e C-08 + M20-D4 (selos).
PR #688 (draft).

## Escopo (fechado)

1. **Cerimônia da Prova** (C-13..C-17): ao concluir a Prova da Guilda, o fim de missão vira cerimônia:
   selo do rank grande (losango do rank, o mesmo dos botões de rank de Aventuras), nome do herói, linha
   "Herói da Guilda — Rank X", recompensas em lista plana (a revelação de `recompensa.js`, sem caixas), um botão
   principal "Ver as missões do rank X" (abre Aventuras naquele rank) e o link de texto "Voltar ao lobby".
   Sem "Missão concluída." em itálico, sem caixa dentro de caixa.
2. **Selos do lobby** (C-08, M20-D4): vermelho só para convite esperando resposta; o resto é ponto neutro;
   mais de 2 pendências no sino, os ícones ficam sem selo (o sino agrega, "N por resolver").

Fora: rótulo sempre visível nos ícones (C-07), ampulheta (C-09), entrada/criação (A36/A37), Aventuras bloqueadas (C-10).

## Divergências do desenho (nomeadas no PR)

- O selo mostra o rank que a Prova deu (o motor dá de E a B, teto B), não sempre "E"; o botão diz o mesmo rank.
- Botão principal com 44 px (altura única da casa, `--botao-altura`, travada por `:is(body, #_ #_ #_) .botao-selo`),
  não 52 px.
- A lista de recompensas não rola numa zona própria: a coluna inteira rola e o botão fica preso embaixo (sticky).

## Checkpoint

- [x] PR em draft com este documento (#688)
- [x] Selos do lobby (`static/duelos.js`, `static/ux.css`, testes em `tests/js/sino-contagem.test.mjs` e `tests/test_ux5_icones.py`)
- [x] Cerimônia da Prova (`static/app.js`, `static/recompensa.js`, `static/recompensa.css`, `static/ux.css`)
- [x] Provas em 360×640, 412×892, 1366×768 (servidor falso local, semente com o mundo da Prova concluído; ranks E e D)
- [x] Gates: ruff ok, catraca ok (sem regressão), 119 testes focados + todos os `tests/js` verdes, peso da 1ª tela ok
- [x] CI "padrão anti-IA" (head 4843e9ac acusou `font-size: 4.5rem` solto em `static/recompensa.css:48`): token novo `--fs-vitrine` em `static/styles.css`; trava local verde nos 3 CSS mudados
- [x] CI "python 3.12 · grupo 1" e "python 3.13" (head 31cc942d): `test_combate_alvo_unico.py::test_caixinhas_do_turno_dizem_o_estado_em_palavra_e_o_que_sao`
  fixa a guarda do cartão 212 em `colunaAteOFim`; a condição da cerimônia tinha sido colada nela. Foi para linha própria
  (f220aebb), teste intacto. Main trazida por merge (4a0f099b).
- [x] Push (a396277e): CI verde no head (15 jobs ok; "balanceamento" só roda na main). Local: ruff e catraca ok,
  1298 testes focados e 542 `tests/js` verdes, suíte completa sem falha até 71% (parada; o CI rodou inteira).
