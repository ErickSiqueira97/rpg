# Fase: cartão 273 — Onda 3: o texto final da narração se revela (relógio próprio no `done`)

Dona: Sasa. Branch `caju/cartao273-revelar-texto-final`, base `main` `896c1a2a` (#559).
Brief: `~/workspace/orquestracao-claude/brief-onda3-texto-final.md`. Diagnóstico provado:
`~/workspace/orquestracao-claude/onda3-diagnostico.md`.

## Defeito (Erick, 26/12 ~11:56, Prova da Guilda no desktop)

A narração apareceu toda de uma vez, sem a revelação frase a frase da Onda 3 (#600).

## Causa (do diagnóstico, conferida no código)

- `static/app.js` chama `rpgAnimar.revelar` em três pontos: `token` (rascunho), `troca` (rascunho reescrito) e `done`
  (texto final). `static/animar.js` usa **um relógio por lance**, que começa no primeiro `revelar` (o do rascunho):
  110 ms entre frases, teto de 2,4 s.
- Em produção, o `done` chega **segundos** depois do `token` (validação no servidor, às vezes reescrita). O relógio já
  gastou, e o texto final, o que fica na tela, entra inteiro. O teste "done que chega depois do fim da revelação não
  anima nada" fixava esse comportamento.
- No streaming, cada `token` faz `atual.textContent += …`, o que destrói os `<span>` da revelação em curso.

## Desenho da correção (opção 2 do brief: "rascunho sem animação, anima só o final")

- O rascunho (`token` e `troca`) **não** se revela mais. Ele já aparece como provisório (opacidade 0,72 e
  "· confirmando a cena…", `gravura.css`). Sem revelação no rascunho, não há `<span>` para o streaming destruir.
- O `done` é o único gancho da missão solo. Como é o primeiro `revelar` do lance, o relógio **começa no `done`**:
  o texto final se revela frase a frase, com relógio próprio, por mais que o servidor demore.
- `static/animar.js` não muda: o mesmo `revelar` serve a mesa em grupo (Onda 4, `grupo.js`), que fica como está.
- Leis do plano mantidas: texto inteiro no DOM, só `opacity`, toque/tecla pula, movimento reduzido desliga.

## Passos

- [x] 1. Documento da fase
- [ ] 2. Prova ANTES com atraso real de segundos entre `token` e `done` (3 telas; solo e Prova; chamada única e
  streaming; combate com a mesa esperando o clique)
- [ ] 3. Correção em `app.js` + testes (`tests/js/narracao-revelar.test.mjs`)
- [ ] 4. Prova DEPOIS
- [ ] 5. Gates: testes focados + vizinhança, JS, ruff, catraca, peso
- [ ] 6. Push SSH, op na fila, resultado

## Checkpoint

Passo 2 em andamento.
