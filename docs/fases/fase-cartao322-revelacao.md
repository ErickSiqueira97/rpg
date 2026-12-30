# Fase: cartão 322 — a narração se revela uma vez só, palavra por palavra, sem piscar nem virar bloco

Conta 3. Branch `caju/cartao322-revelacao`, base `main` `52c2222a` (#736). Brief:
`~/workspace/orquestracao-claude/prompt-322-animacao-narracao.md`. Parente do cartão 318 (PR #738, draft, mesma tela):
esta frente não toca o desenho do 318.

## Defeito (playtest do Erick, 29/12 17:42)

A revelação da narração às vezes pisca mostrando o texto inteiro; o texto some e reaparece como um bloco, com uma parte
ainda surgindo. Em vez da revelação palavra por palavra, o jogador vê um flash e um bloco.

## Causa (hipótese a provar no passo 2)

- Na chamada única (o caminho padrão), o servidor manda a narração **inteira num `token` só**
  (`app/narrator.py`, `_narrar`). O `app.js` escreve o rascunho na hora, inteiro, esmaecido (`data-provisorio`):
  **é o flash do texto inteiro**.
- Desde o cartão 273 (#632) o rascunho entra parado e só o `done` se revela. No `done`, o `app.js` troca o rascunho
  pelo texto final (`atual.replaceWith(renderizado)`) e o `animar.js` põe cada frase em opacity 0 e as traz de volta a
  cada 110 ms (teto 2,4 s): **o texto some e volta em bloco**, com as últimas frases ainda surgindo. O próprio documento
  da Onda 3 já avisava ("sem isso, o final piscaria: texto inteiro → some → revela").
- A unidade é a frase (110 ms): 3–6 frases voltam em menos de 1 s, o que lê como bloco, não como revelação.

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

## Passos

- [ ] 1. Documento da fase + PR draft
- [ ] 2. Prova ANTES (causa provada no navegador: quadro a quadro, texto inteiro → some → bloco)
- [ ] 3. Teste JS do fluxo (nenhum quadro com o texto inteiro antes da hora) — vermelho na base
- [ ] 4. Correção (`static/animar.js` + gancho no `app.js`)
- [ ] 5. Prova DEPOIS: missão longa e combate nas 3 réguas, prints fora do tmpfs
- [ ] 6. Gates: JS, pytest da vizinhança, ruff, catraca, peso
- [ ] 7. Push, CI, resultado

## Checkpoint

Passo 1 em curso.
