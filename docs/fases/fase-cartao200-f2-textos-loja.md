# Cartão 200 · F2: textos da Loja (R1, R4, R13 do mapa da varredura, cartão 272)

**Conta 3** · base `896c1a2a` · branch `caju/cartao200-f2-textos-loja` · 26/12/2026

## Escopo e checkpoint

- [x] Documento da fase.
- [x] **R1** "Faltam 1 Runa": `faltamRunas(n)` em `static/loja.js` e `static/tecnicas.js` ("falta"/"faltam" pelo
  número) no botão de compra da Loja, no rótulo falado dele, no aviso de aulas das Técnicas, no botão da aula e no
  rótulo falado da aula.
- [x] **R4** contagem: uma frase só. Sem filtro: "271 itens à venda."; só com o "minha classe" (padrão):
  "214 de 271 itens servem para a sua classe."; com filtro do jogador: "12 de 271 itens com esses filtros.";
  vazio: "Nenhum item com esses filtros." + dica "A aba tem N itens: limpe a busca ou troque os filtros." (antes
  a dica repetia a contagem: "Nada à venda com esses filtros."). Saiu o "24 de" da contagem: o "Mostrar mais"
  já diz quantos faltam (e sai inteiro na F5).
- [x] **R13** "a +600 (rank S)" → "a +600 Runas (rank S)".
- [x] Testes: `tests/js/loja-textos.test.mjs` (novo, 0/1/2) e caso de 1 Runa em `tests/js/tecnicas-folha.test.mjs`.
  JS 474/474; vizinhança Python (17 arquivos que leem `loja.js`/`tecnicas.js` + peso) verde; Vale 0.
- [x] Print no jogo real (360 e 1366): `cartao200-tmp/f2-depois/`.

## Divergência nomeada

Dois testes Python fixavam a frase errada literalmente (`test_ux4_secundarias.py`, com o comentário
"Faltam 1 Runa", e `test_ux3_saguao.py`). A fixação passou para a forma nova; o comportamento com 0, 1 e 2
ficou coberto pelos testes JS (mais forte que a fixação de texto).

## Rebase sobre a main 50535759 (26/12, Conta 3)

- [x] Conflito só em `docs/mapa-do-que-falta.md` (linha da F1, #623, e a da F2 no mesmo ponto): união das
  duas; a linha da F2 passa a citar o PR #625.
- [x] JS focado 9/9 (`loja-textos`, `tecnicas-folha`); Python `test_ux3_saguao`, `test_ux4_secundarias`,
  `test_loja_tela` 35/35; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: publicado por SSH em 26/12 depois da reinicialização da VM; o resultado fica na op
  de merge da fila.
