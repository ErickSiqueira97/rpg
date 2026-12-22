# Fase — Botão "Cumprir rito de estágio": age no herói errado fora da missão solo

Pedido do Erick (21/12 22:07, com print do staging): "esse botão foi corrigido?"
Não havia registro de correção dele. Frente de verificação de ponta a ponta; achou defeito.

## Diagnóstico (causa provada)

O que está ÍNTEGRO (provado por sonda de API + navegador, herói no limiar 17 → estágio 3):

- `POST /api/personagens/{id}/rito`: portões 5/11/17 por estágio, exige `ritoPronto`;
  sucesso sobe `estagio` e desarma `ritoPronto`; repetido não duplica; sem pronto ou
  abaixo do portão devolve 400 com a explicação; ficha de outro dono → 404.
- A armação: `pagar_conclusao` (solo e mesa passam por ele) liga `ritoPronto` ao
  concluir missão já no nível do portão.
- Na missão SOLO, o clique funciona: o botão some, o status mostra "Estágio 3" e o
  banco grava. (Print da prova em `~/workspace/orquestracao-claude/prints-rito-estagio/`.)

O DEFEITO (provado no navegador, 21/12): o diálogo da ficha (`#ficha-aventura`) é
compartilhado — a mesa em grupo e o duelo o abrem para o herói da mesa via
`rpgFichaAventura(ficha, mundo)` (`static/grupo-ferramentas.js::abrirFichaDe`). Mas o
clique do `#rito` (`static/app.js`) usa o global `fichaAtual`/`sagaId` do fluxo solo,
não o herói exibido. Prova: com o diálogo exibindo a ficha do herói B ("Exibido",
nv 17, estágio 2, rito pronto) e `fichaAtual` = herói A, o clique cumpriu o rito
**de A** (A: estágio 2→3 no banco; B intacto) e o diálogo ainda trocou sozinho para a
ficha de A. Com `fichaAtual` vazio, o clique sai em silêncio (nem erro mostra).
Os vizinhos do mesmo diálogo (retrato, corpo) já usam `ficha.id` — o herói exibido;
só `#rito` (e o irmão `#subir`, fora do escopo — ver Divergências) ficou no global.

Agravante de feedback: a resposta do clique vai para o `#status` da página, que o
próprio código documenta ficar **atrás do `<dialog>` modal** (comentário no seletor de
retrato, bug de 20/12/2026) — com a ficha aberta, o jogador não vê nem o sucesso nem
o erro.

## Correção

- `preencherFichaAventura` passa a guardar o herói exibido e o mundo
  (`fichaAventuraId`/`fichaAventuraMundo`), no mesmo espírito do `ctxRetrato`.
- O clique do `#rito` mira o herói EXIBIDO (fallback: `fichaAtual`), redesenha o
  diálogo com a resposta (o botão some em qualquer contexto: solo, grupo, duelo) e
  só refresca o painel da missão solo quando é o herói da saga aberta.
- Aviso dentro da ficha: `#ficha-aventura-rito-aviso` ao lado do botão mostra
  "Rito cumprido: estágio N." ou o motivo da recusa — visível com o diálogo aberto.

## Verificação

- [x] `tests/test_rito_estagio.py` (novo): a matriz do endpoint (portões, sem pronto,
      último estágio, repetido, outro dono) — hoje o endpoint não tinha NENHUM teste. **6/6.**
- [x] `scripts/ux/checar-rito.mjs` (novo): navegador — solo (botão aparece, clica,
      estágio sobe, botão some) e o caminho da mesa (diálogo exibindo outra ficha:
      o clique NÃO toca o herói do `fichaAtual`; o aviso aparece dentro da ficha).
      **16/16 com a correção; 4 FALHAs no código da main (39f1dee)** — na mesa: a ficha
      trocava pra "Limiar", o herói do `fichaAtual` era tocado e nenhum aviso aparecia.
- [x] Vizinhança: `test_progressao` + `test_admin_fichas` + o novo = **58 passed**;
      ruff limpo; `scripts/catraca.py` exit 0. Prints em
      `~/workspace/orquestracao-claude/prints-rito-estagio/`.
- [ ] `checar-secundarias.mjs` (vizinho do diálogo) não roda nesta VM (import ESM
      `playwright-core` não resolve fora do layout do CI); roda no CI. A trilha e o
      layout do diálogo, que ele confere, não foram tocados por esta frente.

## Rebase na main 59c3473 (22/12)

- Os 3 commits da frente aplicaram sem conflito. O bump `app.js ?v=115` conflitou
  (a main já estava em 115, com `duelos.js?v=36`) e foi descartado; no lugar, um
  commit sobe `app.js` para **?v=116** em `static/index.html` (única página que o
  referencia) e no pin de `tests/test_ajustes_turno_v98.py`. Demais pins = os da main.
- Reverificado: rito + progressão + admin_fichas + ajustes_turno + ficha_atributo +
  proficiências + missão solo = **110 passed**; ruff limpo; catraca exit 0.

## Divergências nomeadas

- `#subir` (melhoria de atributo), no mesmo diálogo e com o mesmo desenho (global
  `fichaAtual`), tem a mesma doença fora do solo. Fora do escopo desta frente por
  ordem de escopo (só o rito); fica nomeado para a frente seguinte.
- O rito só é acionável de dentro de uma missão (o botão só existe neste diálogo;
  a Ficha do saguão não o tem). Desenho atual, não mexido nesta frente.
