# Fase — Cartão 117 (ARV4, sobra no cliente): camada sem travessão na carta do nó

Conta 3, 29/12/2026. Branch `conta3/117-arv34`, base main `2440f9b1`.

## Contexto

ARV3 + ARV4 já entraram na main pelo #486 (servidor: atributo e dano pelo rótulo, `camada_na_frase`). ARV5 entrou
pelo #494. ARV6 é gate do Erick e não é tocado aqui.

Sobra medida na main (print do desktop, 1366×768): a linha de baixo do título da carta do nó é montada no cliente
(`static/arvore.js`, `conteudoDaCarta`) com o rótulo de título do servidor (`camadaNome` = `CAMADAS[...]`):
"Grimório · Golpe · camada I — Entrada". O travessão no meio da frase quebra a linha e deixa "— Entrada" sozinho.
A carta do portão do Mestre tinha o mesmo padrão ("Portão da camada IV — Assinatura").

## Passos

- [x] 1. `camadaNaFrase` em `static/arvore.js` (o mesmo formato do `camada_na_frase` do servidor: "I (Entrada)"),
      usado nas duas cartas.
- [x] 2. Teste `tests/js/arvore-camada-na-frase.test.mjs` (função na VM + as duas montagens no fonte).
- [x] 3. Gates locais: ruff, catraca, `node --test tests/js/*.test.mjs`, testes focados da Árvore.
- [x] 4. Push e PR em draft.
