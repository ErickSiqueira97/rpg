# Fase — Cartão 447: participante preso no pré-início enquanto a mesa já joga

Branch `caju/cartao447-dessincronia-mesa` (base `9843f07a`). Brief: `brief-447-dessincronia-mesa.md`;
diagnóstico: `diagnostico-447.md` (fora do repo, na pasta da orquestração).

## Causa

O início da mesa é um flip de estado no banco; cada cliente descobre por polling de 3 s
(`agendar` em `static/grupo.js`). A virada saguão→partida ficava no FIM de `renderizar`, depois de
crônica, voz, ferramentas, topo e HUD. Um erro em qualquer um deles, com o payload daquele assento,
parava o render antes da virada, e o `catch` vazio do polling engolia o erro: aquele jogador ficava no
saguão para sempre, sem sinal.

## Plano (só `static/grupo.js`, zero backend)

1. Virada de estado (saguão, preparo, partida, sair, encerrar) no início de `renderizar`.
2. Cada subsistema do render em `try/catch` próprio (`console.warn` com o nome do bloco).
3. Polling conta falhas seguidas; na 2ª, re-sync duro com `abrir()` (uma vez por sequência).
4. `visibilitychange`/`focus`: consulta na hora, pelo mesmo ciclo do `agendar`.

Fora do escopo: 446 (lista de salas) e 147 (convite).

## Checkpoint

- [x] Doc da fase (este arquivo)
- [x] Correção em `static/grupo.js` (virarEstado no topo, bloco() por subsistema, consultar() com re-sync, aoVoltar); pinos de fonte de 2 testes JS reapontados (323 agora reprova bloco falho)
- [x] Teste backend `tests/test_cartao447_inicio_todos.py` (mesa2 + 3º jogador; não há fixture mesa3 no repo): 2 passed
- [x] Checador `scripts/ux/checar-mesa-inicio.mjs` (3 mesas, 360/412/1366): branch 36 OK / 0 FALHA; A/B com o
  `grupo.js` da base (`GRUPO_JS=`): 5 FALHAs (sabotado preso no saguão 45 s; volta da aba 2153 ms). Ligado no CI
  (grupo `ci`, passo "início da mesa para todos (447)")
- [x] Gates (retomada 02/01, conta 3, head 6b51a8bc, main ainda em 9843f07a): pytest focado + vizinhança
  (`test_cartao447*`, `test_grupo*`, `test_mesa*`, `test_bug15_grupo_ui`, `test_bug01_campanha_conclui`) 216 passed;
  todos os `tests/*.py` que leem `grupo.js` 342 passed; `node --test tests/js/*.test.mjs` 769/769; checador na branch
  36 OK / 0 FALHA; A/B com o `grupo.js` da base, 5 FALHAs (Bambu sabotado preso no saguão; volta da aba 2197 ms × 7 ms)
- [x] `docs/mapa-do-que-falta.md`: linha do cartão 447 marcada
- [x] Relatório em `comentarios/447-conta3-20270102.md`; corpo do PR em `comentarios/447-conta3-20270102-pr-corpo.md`
- [ ] PR draft: conector disparado e esperando aprovação; op `push-pr-447-dessincronia-mesa` na fila do vigia. Merge pela
  página web (o PR toca `ci.yml`). Depois: número do PR no mapa e CI 16/16
