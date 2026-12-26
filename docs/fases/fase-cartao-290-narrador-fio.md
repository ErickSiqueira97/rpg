# Cartão 290 — o narrador "perde o fio e recomeça" (frente Sasa)

Branch `caju/cartao290-narrador` (base `origin/main` 50535759). Este documento é o checkpoint vivo da frente.
Diagnóstico completo, com reprodução: `~/workspace/orquestracao-claude/cartao290-diagnostico.md`.

## O defeito

Samuel (26/12, ~15:31): "o narrador perdeu o fio da história e estava recomeçando". Bambu (lote #622): "narrador
perdeu o fio" 2× na mesma sessão. Sol (cartão 158): "perdeu o fio da meada" várias vezes.

## Causa raiz (provada)

"O narrador perdeu o fio e recomeça" é o texto da tela para o evento `troca` com `rascunho`: o gateway apagou um
rascunho que já estava na tela e mandou outro provedor escrever a cena do zero. Dois casos descartam rascunho bom:

- **A** — `app/llm_respostas.py::_prosa_cortada` trata qualquer `finish_reason=length` como corte, mesmo com a
  `<narrativa>` já fechada e só o `<estado>` cortado (teto de 400 tokens). Reprodução: 4 recomeços seguidos, cada
  um com outro texto.
- **B** — `app/llm_gateway.py::_stream_attempt`: o prazo do turno estoura com a prosa chegando e o `TimeoutError`
  do `wait_for` escapa antes do `Piece(finish_reason="prazo")`; o rascunho é apagado e, sem tempo para outra
  tentativa, o turno cai em "O narrador se perdeu".

## Passos

- [x] Passo 0 — diagnóstico com reprodução (gateway de verdade, provedor simulado) e este documento.
- [ ] Passo 1 — testes que reproduzem A e B (falham na main): `tests/test_cartao290_narrador_fio.py`.
- [ ] Passo 2 — correção no gateway: prosa utilizável cortada por `</narrativa>` fechada, limite de tokens ou
  prazo não é descartada (sem reset, sem nova tentativa); `TimeoutError` ao vivo depois do 1º texto vira
  `finish=prazo`; `parse_narration` termina a `<narrativa>` aberta na última frase completa.
- [ ] Passo 3 — gates: testes focados + vizinhança, `ruff check`, `python scripts/catraca.py`.
- [ ] Passo 4 — mapa do que falta, resumo, op push+pr na fila de publicação.

## Fora deste PR (registrado)

- Estado visível de recuperação (diretiva do Erick) para o reset que sobra (falha real no meio do stream): toca
  `static/app.js`/`app/narrator.py`, os mesmos arquivos do Passo 2 do cartão 158 (branch
  `caju/cartao158-narrador-trava`, não publicada). Vai num PR próprio, em cima do 158 ou absorvendo-o.
- Teto de 400 tokens (`NARRADOR_MAX_SAIDA`) e chamada única queimando o orçamento: decisões de cota, medir antes.
