# Cartão 434 — rótulos Sucesso/Falha inconsistentes após o #838

O texto completo do cartão não estava à mão; a leitura escolhida foi a mais provável pelo título e pelo código.

## Causa

O #838 (cartão 396) passou o resumo da rolagem com custo (3ª falha seguida, cartão 312) para `resultado: "falha"` e
`comCusto`, mas só o placar do destaque ganhou " · passa com custo". O mesmo lance saía com rótulos diferentes:

- lista do cartão (`linhasDoResumo`): "Resultado: Falha", sem o custo;
- selo do destaque com 1 natural: "FALHA CRÍTICA", que apagava o custo;
- voz (`desfechoDaRolagem`): "Falha.", e em seguida a prosa conta que o herói passou;
- solo (`momentosDoTurno` em `static/app.js`): lê a `ultimaRolagem` crua, que guarda "sucesso" para o mundo andar;
  um 20 natural que falhou com custo (ex.: 22 contra CD 25) ganhava o selo e o som de crítico.

## Correção

- `TEXTO_DO_CUSTO` ("passa com custo") num lugar só, usado pelo placar e pela lista do cartão.
- `seloDoDestaque`: a falha crítica troca a palavra do veredito, mas mantém o custo.
- Voz: depois do desfecho, "Mas passa com custo."
- Solo: o selo de crítico ignora a rolagem com custo.
- Nenhuma régua de jogo muda; o motor e o resumo do servidor ficam como o #838 deixou.

## Fora deste cartão

- `app/echo.py` grava o teste social com custo como "N vs CD M — sucesso" na memória de escolhas. Mexer nisso muda o que
  o mundo lembra (perto do cartão 432) e ficou de fora.

## Testes

- `tests/js/cartao434-rotulos-custo.test.mjs`.
