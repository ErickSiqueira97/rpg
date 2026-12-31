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

## O que mudou

- `static/app.js`: o `token` e a `troca` não chamam mais `rpgAnimar.revelar` (o rascunho entra parado); o `done`
  continua chamando, e por ser o primeiro `revelar` do lance, o relógio começa nele. Uma chamada em vez de três.
- `tests/js/narracao-revelar.test.mjs`: o teste "done que chega depois do fim da revelação não anima nada" virou o caso
  do cartão (o done chega 3 s depois do rascunho e o final se revela inteiro, 0/110/110/220/330 ms). O comportamento
  antigo do ajudante continua testado como "(mecanismo)", porque a mesa em grupo usa o mesmo `revelar`. O teste dos
  ganchos do `app.js` agora exige: nada de `revelar` no `token` nem na `troca`, uma chamada só (no `done`).
- Sem marca nova de `app.js?v=` no `index.html`: o servidor versiona pelo hash do conteúdo, e subir a marca colidiria
  com a linha que o #270 já mudou.

## Divergência a nomear no PR

O rascunho deixa de se revelar. Ele já aparecia esmaecido, com "· confirmando a cena…"; no `done`, o texto final entra
frase a frase a partir do zero (o rascunho some e o final surge). É a opção 2 do brief ("quem anima é o texto que o
jogador lê"). A mesa em grupo (`grupo.js`) e o duelo seguem como estavam (fora do escopo).

## Prova jogada (`~/workspace/orquestracao-claude/cartao273-provas/`, roteiro `jogar-revelar.mjs`)

App real em modo falso, dois servidores próprios (8873 chamada única, 8874 streaming), turno digitado e enviado. Na
página, o corpo da resposta passa por um repasse que **segura o `done` por 3 s** (o resto chega na hora e na ordem).
O narrador falso só escreve uma frase; o repasse troca essa frase por 4, igual no token e no done. Cenários: missão
solo (observar), Prova da Guilda (observar) e combate na Prova (atacar o Boneco, com a mesa esperando o clique). O
Farol é dado como concluído direto no banco local para abrir a Prova (padrão de `checar-prova-aviso.mjs`). Amostra a
cada 30 ms as frases do texto final depois que o app desenhou o `done`.

| caso | antes (`antes-final/`) | depois (`depois/`) |
|---|---|---|
| solo e Prova, sem dado (12 rodadas: 2 modos × 3 telas × 2) | **0 frases** por revelar: o final entra inteiro | 4 a 8 frases por revelar, até 0,3–1,3 s |
| com a mesa esperando o clique (6 de combate + 3 de streaming solo, que virou teste) | só a cauda: máx. 2–3, até 0,3–0,8 s | 2 a 10 frases, até 0,4–0,9 s |

Depois: **18/18 com o final se revelando frase a frase, dentro do teto, sem nada oculto no fim**. Uma rodada acusou "1
trecho sobrando" (combate, 412×892): era o `span.realce` do nome no próprio texto (constante de 1,0 a 5,4 s, nada
oculto), não sobra da revelação. Corrigi a medida (conta só os trechos sem classe) e refiz o caso: OK.

## Passos

- [x] 1. Documento da fase
- [x] 2. Prova ANTES com atraso real de segundos entre `token` e `done`
- [x] 3. Correção em `app.js` + testes
- [x] 4. Prova DEPOIS
- [x] 5. Gates: testes focados + vizinhança, JS, ruff, catraca, peso
- [x] 6. Push SSH, op na fila, resultado

## Checkpoint

Entregue (empurrada, sem merge). Gates: JS 471/471 (narração 12/12); pytest dos 122 arquivos que leem `app.js` ou o
peso: **2281 passed, 18 skipped**; `ruff check` limpo; catraca sem piora; peso da primeira tela 245.347 → 245.336 B;
trava anti-IA sem CSS para conferir. Mescla limpa com a `main` atual (`a7c57e9a`, com o #270), conferida com
`git merge-tree`. Op `push-pr-cartao273-revelar-texto-final` na fila; relatório em
`~/workspace/orquestracao-claude/cartao273-resultado.md`.

## Rebase sobre a main 50535759 (26/12, Conta 3)

- [x] `static/app.js` e `tests/js/narracao-revelar.test.mjs` entraram sem conflito; conflito só em
  `docs/mapa-do-que-falta.md` (união com a linha do cartão 268, #628). A linha do 273 cita o PR #632.
- [x] Python que lê `app.js`/narração (234 arquivos) 4728 passed + 24 skipped; JS 474/474; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: publicado por SSH em 26/12; o resultado fica na op de merge da fila.
