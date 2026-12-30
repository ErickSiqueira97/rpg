# Fase: cartão 322 — a narração se revela uma vez só, palavra por palavra, sem piscar nem virar bloco

Conta 3. Branch `caju/cartao322-revelacao`, base `main` `52c2222a` (#736). Brief:
`~/workspace/orquestracao-claude/prompt-322-animacao-narracao.md`. Parente do cartão 318 (PR #738, draft, mesma tela):
esta frente não toca o desenho do 318.

## Defeito (playtest do Erick, 29/12 17:42)

A revelação da narração às vezes pisca mostrando o texto inteiro; o texto some e reaparece como um bloco, com uma parte
ainda surgindo. Em vez da revelação palavra por palavra, o jogador vê um flash e um bloco.

## Causa (provada no navegador, passo 2)

- Na chamada única (o caminho padrão), o servidor manda a narração **inteira num `token` só**
  (`app/narrator.py`, `_narrar`). O `app.js` escreve o rascunho na hora, inteiro, esmaecido (`data-provisorio`):
  **é o flash do texto inteiro**.
- Desde o cartão 273 (#632) o rascunho entra parado e só o `done` se revela. No `done`, o `app.js` troca o rascunho
  pelo texto final (`atual.replaceWith(renderizado)`) e o `animar.js` põe cada frase em opacity 0 e as traz de volta a
  cada 110 ms (teto 2,4 s): **o texto some e volta em bloco**, com as últimas frases ainda surgindo. O próprio documento
  da Onda 3 já avisava ("sem isso, o final piscaria: texto inteiro → some → revela").
- A unidade era a frase (110 ms): 12–14 palavras entram num quadro só; 3–6 frases voltam em menos de 1 s.
- Medida quadro a quadro na `main` (`cartao322-provas/antes/`): missão longa, **1º quadro 136/136 palavras à vista e,
  no `done`, as 136 somem num quadro só**; combate, o final entra em saltos de 13–26 palavras por quadro e fica inteiro
  em 0,5–1 s. Não há render duplo nem redesenho do log depois do `done` (a linha do tempo não mostra outra queda).

## Desenho da correção

- **Uma revelação por lance, que começa quando a prosa aparece pela primeira vez** (o rascunho) e **continua** no texto
  final do `done` pelo mesmo relógio. O que já apareceu nunca volta a se esconder; o final só troca o texto no lugar.
- **Unidade = palavra**, com ritmo próprio, no `animar.js` (o único ajudante de animação). O nome realçado e qualquer
  elemento dentro da prosa se revelam palavra a palavra também.
- **Sem quadro com o texto inteiro antes da hora:** a palavra que ainda não chegou nasce oculta no mesmo passo síncrono
  que a embrulha, antes da pintura (nada depende do primeiro quadro do Anime.js).
- Leis do Plano de Animação: só `opacity`; toque ou tecla leva ao fim e o lance fica revelado; `prefers-reduced-motion`
  desliga (texto inteiro, como hoje); o texto inteiro está no DOM o tempo todo (voz e leitor de tela).
- Streaming (reserva): cada pedaço cai no mesmo relógio; palavra cujo horário já passou chega pronta.

## O que mudou

- `static/animar.js` (`revelar`): unidade **palavra** (30 ms entre palavras, 180 ms de surgimento, só `opacity`). O
  relógio do lance guarda o horário de cada palavra, dado na primeira vez que ela aparece; rascunho, pedaço do
  streaming, troca e final reusam os horários pela ordem. Palavra por vir nasce com `opacity` inline (0, ou o ponto da
  curva em que estava) no mesmo passo que a embrulha; o Anime.js a leva a 1. O nome realçado (elemento dentro da prosa)
  se revela palavra a palavra. Sem o Anime.js ou com movimento reduzido, a primeira prosa entra inteira e o lance fica
  revelado (o final não reencena). Novo `recomecar(raiz)`: zera o lance (a tentativa que caiu). Saiu o teto de 2,4 s
  das frases (a cauda chegava em bloco); a rede de segurança cobre a última palavra.
  - Alinhamento (`7116ff40`): o rascunho da chamada única traz as linhas do motor (zona, escolha; no combate, ataque e
    dano) antes da prosa, e o final as passa para `.mecanica`. Os horários continuam de onde a prosa começa no texto
    velho (3 palavras iguais, ou 2 se a frase foi reescrita). Trecho colado ao anterior sem espaço (", baixo." depois
    do nome realçado) é a mesma palavra: o realce do final não desloca os horários nem faz a última palavra surgir de novo.
  - Combate (`b69df313`): token e `done` chegam juntos depois do dado; se o alinhamento tira linhas do motor e sobra
    intervalo, a próxima palavra da prosa surge já (antes esperava ~3 s pelos horários das linhas que saíram).
- `static/app.js`: `revelarLance(no, contexto)` — o `token` e a `troca` voltam a revelar o rascunho (como na Onda 3)
  e o `done` continua; se o rascunho entrou com o `animar.js` ainda baixando, o lance fica parado (o final não esconde
  o que já estava à vista). A recuperação (`troca` com rascunho) chama `rpgAnimar.recomecar`.
- Testes: `tests/js/narracao-revelar.test.mjs` reescrito (12 casos, quadros simulados de 16 ms: nenhum quadro com o
  texto inteiro antes da hora, nenhuma palavra que se esconde, no máximo 2 palavras novas por quadro); 9 de 12 ficam
  vermelhos na `main`. `tests/js/onda4-mapa-arvore-mesa.test.mjs`: a cena da mesa em grupo conta palavras (10), não
  frases (3) — mesma regra, unidade nova.

## Divergências (nomeadas no PR)

1. **Desfaz a opção do cartão 273**: o rascunho volta a se revelar. O 273 parou o rascunho porque o relógio começava
   nele e gastava antes do `done`; agora o relógio é por palavra e o final reusa os horários, então o que o 273 queria
   (o texto que fica se revela) e o que o 322 pede (sem flash) valem juntos.
2. **Unidade palavra** em vez de frase, e **sem teto de 2,4 s**: 100 palavras levam ~3 s; toque ou tecla pula.
3. A mesa em grupo (`grupo.js`) usa o mesmo `revelar`: passa a palavra a palavra também, sem mudar `grupo.js`.

## Passos

- [x] 1. Documento da fase + PR draft (PR: conector esperando aprovação)
- [x] 2. Prova ANTES (causa provada no navegador: quadro a quadro, texto inteiro → some → bloco)
- [x] 3. Teste JS do fluxo (nenhum quadro com o texto inteiro antes da hora) — vermelho na base (9/12)
- [x] 4. Correção (`static/animar.js` + gancho no `app.js`) — `02b197f5`
- [ ] 5. Prova DEPOIS: missão longa e combate nas 3 réguas, toque e movimento reduzido, prints fora do tmpfs
- [x] 6. Gates: JS **554/554** · pytest da vizinhança (148 arquivos que citam `app.js`, `animar`, peso ou `index.html`)
  **2461 passed, 18 skipped** · `ruff check .` limpo · `python scripts/catraca.py` rc=0 (54 acima de 12, mypy 0; sem
  Python tocado) · peso da primeira tela 243.267 B (+52 B; folga 2.493) · sem CSS tocado (stylelint e trava anti-IA
  sem arquivo a conferir) · mescla com o 318 (`caju/cartao318-tela-tempo`) sem conflito, JS do conjunto verde.
- [ ] 7. Push, CI, resultado

## Checkpoint

Head `b69df313` empurrado. PR: o conector `create_pull_request` segue esperando aprovação (não repetir); op
`pr-cartao322-revelacao-conta3` na fila do vigia com o corpo em `conta3-322-pr-corpo.md`. Prova A/B final rodando
(`tmp-322/rodar-tudo.sh`, contagem de prosa e de linhas do motor em separado).
