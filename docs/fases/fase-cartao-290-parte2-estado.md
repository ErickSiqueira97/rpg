# Cartão 290, parte 2 — o estado visível de recuperação (absorve o cartão 158) (frente Sasa)

Branch `caju/cartao290-parte2-estado`, empilhada em `caju/cartao290-narrador` (PR #634, parte 1, head 802ef4eb).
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
  recuperação**: um `<p class="narrador-pensando" role="status">` com um pulso discreto (um ponto de tinta,
  `aria-hidden`) e o texto **"O narrador está pensando…"**. Não é `.narrando` (a linha de espera comum, com o "…"
  animado) nem `.narrador` (prosa): é o terceiro estado, com cara própria e sem borda/caixa (Regra 10: elemento
  plano).
- O primeiro `token` da nova tentativa troca a linha pela cena nova, limpa (a mesma regra do `token` de hoje: o
  `className` deixa de ser `narrador`, então o parágrafo zera e recomeça).
- "O narrador perdeu o fio e recomeça" some da tela; fica só no console (`console.info`) e no log do servidor
  (o gateway já registra o reset).
- Animação: só `opacity`/`transform` no pulso; o pulso é o único loop; `prefers-reduced-motion` desliga (ponto
  parado); toque leva o pulso ao estado parado (pula), como o resto das animações do jogo.
- Proteções vizinhas: o evento `pensando` só mexe na linha de espera comum (`.narrando`), então não sobrescreve a
  linha de recuperação; o `done` sem `narrativa` nunca promove o texto de um status a prosa.

## Passos

- [ ] Passo 0 — este documento e o PR em draft.
- [ ] Passo 1 — testes que travam o estado novo (JS recortando o código real do `app.js` + CSS) e que falham hoje.
- [ ] Passo 2 — `static/app.js` + CSS do estado; `static/acao.js` (comentário que cita "perdeu o fio").
- [ ] Passo 3 — gates: testes focados + vizinhança, `ruff check`, `python scripts/catraca.py`.
- [ ] Passo 4 — prova nas 3 réguas (360×640, 412×892, 1366×768): o estado aparecendo e sumindo.
- [ ] Passo 5 — mapa do que falta (parte 2 `[x]`, 158 fechado), op push+pr na fila de publicação.

## Divergência do plano

(nenhuma até aqui)
