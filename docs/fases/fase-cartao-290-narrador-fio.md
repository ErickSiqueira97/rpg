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
- [x] Passo 1 — testes que reproduzem A e B: `tests/test_cartao290_narrador_fio.py` (5 testes: A no gateway,
  prosa cortada no limite de tokens, B no gateway, `parse_narration` da `<narrativa>` aberta e o turno inteiro pela
  rota SSE sem `troca` de rascunho). **Prova sem a correção** (`app/` da main): 5 falham — A com `resets 4 == 0`,
  B com "O narrador se perdeu", o SSE com `troca {rascunho: true}`. Com a correção: 5 passam.
- [x] Passo 2 — correção no gateway:
  - `app/llm_respostas.py::_corte_que_fica`: a prosa utilizável cortada fica (sem reset nem nova tentativa) quando
    a `<narrativa>` já fechou (ou o `<estado>` começou depois dela), quando o corte foi o limite de tokens ou quando
    o prazo do turno acabou. Stream que morreu no meio por outro motivo ainda tenta inteiro sem streaming (o
    `test_stream_cortado_tenta_inteiro_sem_streaming` segue valendo, sem mudança).
  - `app/llm_gateway.py`: `_fica_com_o_corte` (com log `narrador ao vivo fica com a narração cortada motivo=...`
    para medir em produção) no `tentar`; o laço depois do 1º texto saiu para `_resto_do_stream`, onde o
    `TimeoutError` ao vivo vira `Piece(finish_reason="prazo")` — o que o comentário do código já prometia.
  - `app/story.py::parse_narration`: `<narrativa>` aberta, sem `</narrativa>` nem `<estado>`, termina na última
    frase completa (`_ate_a_ultima_frase`).
  - Reprodução do diagnóstico (`/tmp/c290/repro.py`) depois: A `resets=0 chamadas=1`; B `resets=0`, sem erro.
- [x] Passo 3 — gates (26/12, worktree `rpg-290-narrador`):
  - pytest dos 34 arquivos que leem narração (`parse_narration`, `<narrativa>`, `finish_reason`): **999 passaram**;
    vizinhos do narrador/gateway (17 arquivos): 210 passaram.
  - `ruff check` nos arquivos tocados: ok. `python scripts/catraca.py`: exit 0, "3 item(ns) melhoraram" (o
    `_stream_attempt` desceu ao extrair `_resto_do_stream`); o `--gravar` não foi rodado (arquivo compartilhado
    entre as frentes — a mesa decide).
  - Sem tela nesta parte (só servidor): as 3 réguas não se aplicam.
- [x] Passo 4 — `docs/mapa-do-que-falta.md` (parte 1 `[x]`, parte 2 `[ ]`), op push+pr na fila de publicação.
- [x] Passo 5 — CI vermelho do #634 no head 802ef4eb (portão, python 3.13, python 3.12 grupo 2), 26/12 noite:
  - Causa: `app/llm_gateway.py` com 802 linhas; `tests/test_modulos_divididos.py::test_arquivos_ficaram_menores`
    exige < 800 (as falhas da 3.13 e do grupo 2 são esse teste; o portão só agrega). A catraca passava.
  - Correção: `_fica_com_o_corte` e `_resto_do_stream` saem para `app/llm_ao_vivo.py` (49 linhas), sem mudar
    comportamento; o gateway fica com 767. O teste passa a vigiar o módulo novo também (< 800).
  - O PR estava `dirty` (main 456160f5, pós-#635): rebase sobre a main, conflito só no mapa (união; a linha da
    parte 1 já cita o PR #634). A branch da parte 2 (`caju/cartao290-parte2-estado`) precisa rebasear em cima.
  - Verificação local (fora do tmpfs, `-n 4 --dist loadfile`, sobre a main 456160f5): `ruff check .` ok,
    `python scripts/catraca.py` exit 0. Suíte inteira 3.12: 7083 passaram, 124 puladas, 1 falha; 3.13 (venv com
    a receita do CI): idem. A falha é `tests/test_carga.py::test_cem_jogadores_simultaneos` (p95 de 35–37 s contra
    teto de 30 s, por tempo, com 4 workers dividindo a máquina); sozinho, passa na branch (3.12 1/1; 3.13 2 de 3,
    um por 31 ms) e oscila igual na main pura. Não é desta mudança e o teste não foi mexido.

## Divergência do plano

- Nenhuma no código. O estado visível de recuperação (item 3 da frente) ficou para a parte 2, porque mexe em
  `static/app.js`/`app/narrator.py`, os arquivos do Passo 2 do cartão 158 (não publicado). Ver abaixo.
- O texto "perdeu o fio e recomeça" ainda existe para o recomeço que sobra (falha real no meio do stream, prosa
  contaminada por raciocínio). Depois desta parte ele deve ficar raro; o log novo mede quanto.

## Fora deste PR (registrado)

- Estado visível de recuperação (diretiva do Erick) para o reset que sobra (falha real no meio do stream): toca
  `static/app.js`/`app/narrator.py`, os mesmos arquivos do Passo 2 do cartão 158 (branch
  `caju/cartao158-narrador-trava`, não publicada). Vai num PR próprio, em cima do 158 ou absorvendo-o.
- Teto de 400 tokens (`NARRADOR_MAX_SAIDA`) e chamada única queimando o orçamento: decisões de cota, medir antes.
