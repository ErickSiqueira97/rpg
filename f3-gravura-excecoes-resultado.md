# F3 gravura.css · PR 3 (registro de exceções da geometria + interface disfarçado): resultado (conta 3)

**Estado: EM ANDAMENTO.** Branch `caju/f3-gravura-excecoes`, base `2d54842d`. Sem push.

## Checkpoint (atualizado a cada passo)

- [x] Brief, Padrão, inventário da Sol, relatórios dos PRs 1–2, trava e config lidos.
- [x] Stylelint da casa na base: **218** (espaço 136 · cor 46 · raio 25 · fonte 11), conferido.
- [x] Mecanismo testado: `overrides` com `files: ["**/gravura.css"]` casa nos dois contextos da trava
      (cwd do worktree e cópia da base em `/tmp`); o override **substitui** as opções da regra (tem de
      repetir a lista de propriedades e a mensagem); `ignoreValues` em hash é procurado pela **string exata**
      da entrada de propriedade da lista; string simples vira regex ancorada e escapada (valor exato);
      cada pedaço do valor é checado e o 1º que falha é o achado.
- [x] Classificação dos 218 alertas = 246 pedaços / 122 pares (o plugin só mostra o 1º pedaço por declaração;
      esgotado com `../tmp-testes/exc/fer/esgotar.py`).
- [x] Parte A espaço: commit `eca97dc2` (6 trocas). Parte A toque: commit `60229ae7` (48 `min-height`).
- [x] Parte B config: commit `35a5c823`, override com 116 pares, 0 mortos; stylelint 16.26.1 e 18.3 → **2** (com dono).
- [x] Achado 3627 (`.amigo-cartao.amigo-online`, `border-color` color-mix `--ouro`/`--filete`): **resolvido** pelo override
      valor a valor (§ B15, só a string exata, só `border-color`); provado que `--ouro 60%` e `outline-color` com a
      mesma string seguem acusando. Stylelint 16.26.1 e 18.3 → **1** (`.banner-nevoa` 2250, pendência anti-spoiler, intocado).
- [x] Parte B documento `scripts/anti-ia/excecoes-gravura.md`: § B1–B15 (240 pedaços com dono + 1 `.banner-nevoa`)
      e seção G (fora do stylelint), reancorada no fonte e na base; papel pautado e faixa do rank como decididas.
- [x] Desvio: `test_regressao_celular.py:45` pina `calc(var(--grupo-acao-altura, 13rem) + 0.5rem)`; a troca desse
      `0.5rem` (Parte A, `eca97dc2`) foi **desfeita** (linha volta byte a byte à base) e a string vai pro § B5. Parte A espaço = 5 trocas.
- [x] Verificação: stylelint 218 → **1** (16.26.1 e 18.3); trava `--base 2d54842d` exit 0 (6 → 1, melhorou);
      paleta + peso 6 passed; peso 244.336 → 244.324 B (−12 B; `gravura.css` 35.457 → 35.444 B gzip); 31 arquivos
      focados 293 passed; ruff ok; catraca exit 0.
- [ ] Prova visual.
