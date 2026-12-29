# Fase: cartão 278, faixa de painéis vaza para o Treino depois de um duelo (triagem A), Conta 3

Branch `conta3/278-faixa-treino`, base main 3569233c. Desdobramento do cartão 145 (Bambu, 360×640, main eca72c6).

## Bancada (29/12, servidor falso, duas contas)
Taro desafia Rin, Rin aceita, Taro abre o duelo, se rende, volta ao início e toca em "Treinar".
- 360×640 e 412×892: a faixa "Mapa · Duelo · Mochila · Árvore · Diário" aparece no Treino.
- 1366×768: as abas do herói ("Duelo · Mochila · Árvore · Diário" e a caixa do mapa) aparecem na coluna do Treino.
- Treino aberto sem duelo antes: nada disso aparece.

## Causa
O duelo e o Treino usam a mesma tela (`#duelo`). No duelo, `painelDoDuelo` chama `montarPainel` (`static/tela-jogo.js`),
que põe `.tela-jogo` na tela, cria `.coluna-painel[data-tela-jogo]` e `.folha-fundo` e insere `nav.jogo-folhas`. No Treino,
`painel()` (`static/duelo-tela.js`) só fazia `return`: nada desfazia a montagem, e ela ficava até recarregar a página.

## Correção
- `static/duelo-tela.js`: no Treino, `painel()` chama `desmontarPainel()`. Ela fecha a folha se estiver aberta, remove a
  coluna, o fundo e a faixa e tira `.tela-jogo`. O `#duelo` não tem coluna-painel própria no HTML, então nada se perde.
  O próximo duelo monta tudo de novo, porque o `montarPainel` refaz quando a coluna não existe.

## Provas
- `scripts/ux/checar-treino-sem-faixa.mjs` (novo, no CI, grupo `duelo`): duelo → rende → Treino → duelo de novo, em 360/412/1366.
  Com o JS antigo: 3 FALHAs, exatamente "treino: sem a faixa nem as abas" nos 3 tamanhos. Com a correção: 18/18 OK.
- `checar-duelo-ao-vivo` 41/41 OK. `checar-treino` (fora do CI) 55/55 em duas rodadas. Numa terceira, deu 1 FALHA de
  ordem da crônica (o instrutor ganhou a iniciativa), que é intermitente e independe da correção; na base também passou 55/55.
- Gates: ruff limpo, catraca exit 0, JS 536/536, 475 testes Python que leem `duelo-tela`/`ci.yml`/`scripts/ux`.

## Checkpoint
- [x] Bancada, causa e correção
- [x] Checador vermelho na base e verde na correção; incluído no CI
- [x] Gates
- [ ] PR draft (fila de publicação) e CI

## Divergência
- O código veio antes do PR: a frente foi encadeada à 140, e a reprodução e a correção couberam em uma passada. Fica nomeado aqui e no PR.
