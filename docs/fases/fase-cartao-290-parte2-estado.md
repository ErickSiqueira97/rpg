# Cartão 290, parte 2 — o estado visível de recuperação (absorve o cartão 158) (frente Sasa)

Branch `caju/cartao290-parte2-estado`, empilhada em `caju/cartao290-narrador` (PR #634, parte 1, head e02a5f61; era 802ef4eb antes do rebase).
PR em draft contra a branch do 290. Este documento é o checkpoint vivo da frente.

## O pedido

Diretiva do Erick (26/12): "colocar alguma coisa como o narrador está pensando mas de preferência tentar distinguir
isso". A parte 1 tirou os recomeços falsos (gateway/parse). O recomeço que sobra (falha real do provedor no meio da
cena, prosa contaminada) hoje troca o rascunho por uma linha de texto, "O narrador perdeu o fio e recomeça", com a
mesma cara da narração. Isso é mensagem de erro disfarçada de prosa.

## Decisão da mesa

A parte 2 absorve o cartão 158. A branch `caju/cartao158-narrador-trava` nunca foi publicada; o que ela tinha de
útil para a tela (trocar o aviso por um estado nomeado) entra aqui, redesenhado como estado visual distinto. O
sintoma do 158 de travar os controles é a Causa B que a parte 1 já corrigiu no servidor. O 158 fecha junto com o 290.

## Desenho

- O evento `troca` com `rascunho` (servidor) continua o mesmo. Na tela, o rascunho sai e entra a **linha de
  recuperação**: um `<p class="narrador-pensando" role="status">` com um pulso discreto (um ponto de ouro,
  `aria-hidden`) e o texto **"O narrador está pensando…"**. Não é `.narrando` (a linha de espera comum, com o "…"
  animado) nem `.narrador` (prosa): é o terceiro estado, com cara própria e sem borda/caixa (Regra 10: elemento
  plano).
- O primeiro `token` da nova tentativa troca a linha pela cena nova, limpa (a mesma regra do `token` de hoje: o
  `className` deixa de ser `narrador`, então o parágrafo zera e recomeça).
- "O narrador perdeu o fio e recomeça" some da tela. O registro fica no log do servidor: o gateway já escreve
  `narrador ao vivo falhou tentativa=... motivo=...` antes de cada reset. Um `console.info` na tela foi cortado para
  caber no teto da primeira tela (ver Divergência).
- Animação: só `opacity`/`transform` no pulso; o pulso é o único loop; `prefers-reduced-motion` desliga (ponto
  parado); toque leva o pulso ao estado parado (pula), como o resto das animações do jogo.
- Proteções vizinhas: o evento `pensando` só mexe na linha de espera comum (`.narrando`), então não sobrescreve a
  linha de recuperação; o `done` sem `narrativa` nunca promove o texto de um status a prosa.

## Passos

- [x] Passo 0 — este documento (commit 2301ab91). O PR não abriu no 1º commit: `gh` sem login nesta máquina; a
  abertura vai pela fila de publicação (ver Divergência).
- [x] Passo 1 — `tests/js/narrador-recuperacao.test.mjs` (7 testes; recorta `mostrarRecuperacao` e o `lerEventos`
  reais do `app.js` e lê o `gravura.css`). Antes da tela nova: **6 de 7 falham** (o 7º trava a ausência do "…"
  animado e já passava).
- [x] Passo 2 — `static/app.js` (`mostrarRecuperacao`; ramos `troca`/`done`), `static/gravura.css`
  (`.narrador-pensando`, `.pulso-narrador`, `@keyframes pulso-narrador` em `no-preference`, parado com
  `[data-parado]`), `static/acao.js` (comentário). `scripts/ux/checar-narrador-status.mjs` passa a provar o estado
  novo em vez de "perdeu o fio". `app/narrator.py` não mudou (o evento `troca {rascunho}` basta).
- [x] Passo 3 — gates (26/12):
  - JS inteiro (`node --test tests/js/*.test.mjs`): **480/480**.
  - pytest dos 216 arquivos que leem `app.js`/`gravura.css`/`acao.js` ou o narrador/gateway: **4412 passaram,
    2 falharam** na 1ª rodada. (1) `test_peso_do_front`: minha adição custava +290 B gzip contra 215 B de folga;
    corrigido enxugando o meu código (sem `console.info`, CSS mínimo, keyframes de um quadro): folga final **9 B**.
    (2) `test_modulos_divididos::test_arquivos_ficaram_menores`: `app/llm_gateway.py` com **802 linhas (< 800)** —
    **vem da parte 1** (#634, head 802ef4eb, falha igual lá; a `main` tem 778). Esta branch não toca o arquivo.
  - Depois do enxugamento: peso/módulos/design/ux/estáticos 34 passaram + a mesma falha da parte 1; JS 480/480.
  - `ruff check .`: ok. `python scripts/catraca.py`: exit 0 ("3 item(ns) melhoraram", os mesmos da parte 1; sem
    `--gravar`).
  - Atenção ao ambiente: o `/tmp` (tmpfs 512 MB) encheu com as pastas do pytest da minha 1ª rodada e derrubou o
    sqlite ("database or disk is full"); apaguei só as minhas e rodei com `--basetemp`/`TMPDIR` fora do tmpfs.
- [x] Passo 4 — `checar-narrador-status.mjs` contra servidor falso próprio (porta 8791, banco em `~/c290p2-tmp`),
  fluxo SSE controlado: **115 OK, 0 falha, "Tudo certo."** em 360×640, 412×892 e 1366×768 — o estado aparece
  (um status só, pulso animando, texto reto, sem caixa, rascunho fora, "perdeu o fio" em lugar nenhum, toque para
  o pulso) e some (cena nova limpa, nenhum status depois do `done`). `reducedMotion: reduce` → animação `none`.
  Capturas e saída: `~/workspace/orquestracao-claude/provas-cartao290-parte2/` (`turno-troca-*`, `turno-cena-nova-*`).
- [x] Passo 5 — mapa do que falta (parte 2 `[x]`, 158 fecha junto); op `push-pr-cartao290-parte2-estado` na fila,
  corpo em `~/workspace/orquestracao-claude/pr-cartao290-parte2-corpo.md`.
- [x] Passo 6 — rebase sobre o head novo da parte 1 (`e02a5f61`, gateway enxuto) e provas refeitas no head
  rebaseado `357bee02` (27/12, depois de a VM reiniciar antes do push), tudo fora do tmpfs (`~/c290p2-rebase/`):
  - `checar-narrador-status.mjs` (cópia idêntica, `cmp`), servidor falso próprio na porta 8791 com banco próprio:
    **115 OK, 0 falha, "Tudo certo."** nos 3 tamanhos.
  - JS (`node --test tests/js/*.test.mjs`): **485/485**; `narrador-recuperacao.test.mjs` 7/7.
  - pytest dos 164 arquivos que leem `app.js`/`gravura.css`/`acao.js`/narrador/gateway + peso + módulos:
    **2545 passaram, 3 pulados, 0 falha**. O bloqueio herdado (gateway com 802 linhas) sumiu com o rebase.
  - `ruff check .`: ok. `python scripts/catraca.py`: exit 0 (os mesmos 3 itens melhorados; sem `--gravar`).
  - Push por SSH com `--force-with-lease` sobre o head antigo publicado (`a03f7d8f`, de antes do rebase).
- [x] Passo 7 — destravar o #636 (27/12, ordem do Caju): DIRTY e CI vermelho no head `6ca5255d`.
  - Rebase sobre a `main` `2c9c0c40` só com os 5 commits da parte 2 (`git rebase --onto origin/main e02a5f61`): os
    6 da parte 1 já estão na `main` pelo squash do #634 (conteúdo conferido). Conflito único no mapa: o item
    `[ ]` da parte 2 que a `main` abriu virou o `[x]` desta branch (com PR #636); os cartões 269, 281/282, 280 e
    279 da `main` ficaram.
  - CI: o "portão do CI" só agrega; a falha real era o "padrão anti-IA" (catraca do stylelint): `gap: 0.6em` cru
    em `.narrador-pensando` (`static/gravura.css`). Reproduzido com stylelint 16.26.1/Vale 3.9.5 do CI; agora usa
    `var(--espaco-grupo)` (8 px). Catraca: `gravura.css` base 1, agora 1, "igual".
  - Gates no head rebaseado: 1ª tela **240.287 B** gzip (teto 245.760; folga 5.473 B), `test_peso_do_front` 5/5;
    JS **506/506**; `ruff check .` ok; `scripts/catraca.py` exit 0; pytest da vizinhança: ver HANDOFF.md.
- [x] Passo 8 — retomada (27/12): a sessão do passo 7 morreu antes do push (head local `ee5e56a3` + este
  checkpoint sem commit). Checkpoint commitado e novo rebase sobre a `main` `f8a76376` (#658, cartão 296):
  sem conflito, arquivos disjuntos. O cartão 293 (`caju/texto-293`, ainda fora da `main`) troca a mesma linha
  "O narrador perdeu o fio e recomeça" em `static/app.js`: vale a versão desta branch; o 293 se ajusta no rebase dele.
  - Anti-IA reproduzido com stylelint 16.26.1/Vale 3.9.5 contra `origin/main`: `gravura.css` 1→1, exit 0.
  - 1ª tela **240.287 B** (teto 245.760); JS 506/506; `ruff` ok; catraca exit 0; pytest completo **7359 passaram, 125 pulados, 1 falha**: `test_carga` (p95 31–60 s, teto 30 s) falha igual na `origin/main` limpa (31,7–33,1 s) nesta máquina de 4 núcleos carregada; a branch não toca `app/` nem testes Python. Ambiente, não regressão: o CI decide.
  - Push bloqueado pelo egress (SSH resetado no proxy). Enquanto isso a `main` andou para `d8d150bd` (#659,
    cartão 294, só servidor): rebase limpo; ruff, catraca, JS 506/506, peso e `test_cartao294` refeitos, verdes.

## Divergência do plano

1. PR não aberto no 1º commit (`gh` sem login): vai pela fila, como a parte 1.
2. Do 158 entrou só a ideia de tela (estado nomeado), redesenhada como estado visual distinto. Ficam de fora o texto
   com prazo ("retomando a cena: nova tentativa, até N segundos"), o campo `retomada` em `app/narrator.py` e o
   "orçamento único da mesa" (`app/grupo_narracao.py`, outra frente). A branch do 158 não é publicada.
3. Sem `console.info` na tela: não cabia no teto da primeira tela (240 KB); o log do servidor já registra o reset.
4. ~~Bloqueio herdado da parte 1~~ resolvido: a parte 1 enxugou o gateway (head `e02a5f61`) e esta branch foi
   rebaseada sobre ele; `test_modulos_divididos` passa aqui.
5. Branch empilhada: a base registrada mudou de `802ef4eb` para `e02a5f61` (head novo do #634).
