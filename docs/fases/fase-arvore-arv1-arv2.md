# Fase F6: Árvore ARV1 (nome dos Dons invisível) + ARV2 (acento do título cortado)

Branch `caju/arvore-arv1-arv2` (worktree `rpg-arvore-arv`), base `16c02097`. Fonte: auditoria
`refatoracao-sem-cara-de-ia-23-12/relatorio-arvore.md`, itens 1 e 2. Só CSS da Árvore. Sem push e sem PR: a mesa publica.
ARV3 a ARV6 ficam fora (outras frentes ou gates). Nenhuma cor de Via muda.

## Checkpoint

| Passo | Estado | Commit |
|---|---|---|
| 1. Doc da fase | feito | `43f37f61` |
| 2. Medição de antes (cor do `h4` dos Dons, contraste do `arv-carta-meta`, título) e prints | feito | (fora do repo) |
| 3. ARV1: especificidade do `h4` dos Dons + `arv-carta-meta` em AA | feito | `f853d4ed` |
| 4. ARV2: acento do título sem corte | feito | `709f446e` |
| 5. Provas (checadores, pytest, ruff, catraca, prints de depois) e RESUMO.md | feito | este commit |

Fase concluída. O detalhe (medidas, provas e onde estão os prints) está no `RESUMO.md` da raiz do worktree.

## Divergências do plano (para o corpo do PR)

- **`gravura.css` não foi tocado.** O conserto do ARV1 é todo no `arvore.css`: a regra do `h4` ganhou a versão
  `#lobby .arvore .arv-dom-item h4` (1-2-1), que vence `#lobby [role="tabpanel"] h4` (1-1-1).
- **O `h4` dos Dons agora define a fonte inteira** (`font: 400 var(--fs-md)/1.2 var(--titulo)`, `letter-spacing: normal`,
  `text-transform: none`), não só a cor. Sem isso, no herói o peso 600, a entrelinha e o espaçamento da regra do lobby
  continuavam vazando. Efeito colateral: na missão, onde a regra do lobby não alcança, o nome do Dom passa de negrito
  sintético para peso 400. É o mesmo peso do título da carta (`h3`) no herói.
- **`arv-carta-meta`: 40% da Via na mistura (era 55%).** A cor das Vias continua a mesma. A linha da carta fica um
  pouco mais areia e um pouco menos colorida.
- **Pin `?v=` não foi subido.** `arvore.css?v=6` fica em `static/arvore.js`, que está fora do escopo. E nem precisa:
  `app/estaticos.py` troca cada `?v=` pelo hash do arquivo na hora de servir, então o CSS novo já gera URL nova.
  `tests/test_arvore_cor_sangue.py::test_pins_levam_o_css_novo_ao_jogador` continua passando com `v=6`.
- **Banco dos checadores: `/tmp/rpg-ux/rpg.sqlite`, não `/tmp/rpg-ci.sqlite`.** O `semear_arvore.py` recusa um caminho
  sem "rpg-ux".
- **`checar-arvore-sem-via.mjs` é intermitente na base e aqui.** Às vezes a aba Técnicas é desmarcada logo depois do
  clique (o print mostra o Inventário escolhido) e a teia não abre. Em 1366×768 e 640×360 a falha é "aviso à vista";
  no controle "com Via" é timeout no Aprender. Base `16c02097`: falhou 1 de 3 rodadas. Esta branch: falhou 3 de 5,
  e passou "Tudo certo" na 3ª e na 5ª. Uma regra de CSS não troca a aba escolhida; a corrida está no fluxo do
  clique ou do checador (app.js ou o próprio checador). Ficou fora daqui, por escopo.
