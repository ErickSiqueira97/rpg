# Cartão 425 — a Árvore da missão abre com metade do palco vazio

Defeito do QA (01/01). Branch `caju/cartao425-arvore-metade-preta`. O texto do cartão não estava à mão: a leitura
escolhida é a do título ("renderiza metade preta"), medida no código abaixo.

## Causa

O #828 (cartão 202, 31/12) passou a esconder da teia da missão (modo `usar`), no palco estreito
(`@container arv-corpo (max-width: 64rem)`), todo nó dos ramos que não são do herói (`[data-fora] { display: none }`).
O ramo do herói é uma fatia só da roda: o resto do palco ficava só com o fundo escuro. A regra valia também com o
celular deitado (a Árvore da missão trava em paisagem no Android), onde a abertura centra o herói.

Medido com a teia de verdade (`app/arvore_tela.layout()`, 9 Vias) e o `enquadrar()` de verdade, a fração do palco a
mais de 60 px de qualquer coisa desenhada, na abertura da missão:

| Palco | main (com o esconder) | Correção | Antes do #828 |
|---|---|---|---|
| 360×592 | 36% a 68% | 6% a 11% | 17% |
| 412×844 | 44% a 78% | 12% a 21% | 26% |
| 640×312 | 50% a 62% | 7% | 7% |
| 800×312 | 53% a 69% | 7% | 7% |

## Correção

- `static/arvore.js`: sai a marca `[data-fora]` (`foraNaMissao`). O enquadramento do ramo em retrato do #828 fica.
- `static/arvore.css`: sai a regra que escondia os nós e fios marcados. Os nós dos outros ramos seguem apagados a
  0,28 pelo `[data-ramo]`, como no hub: leem como o mapa em volta do ramo do herói.
- Testes: `tests/js/cartao425-arvore-sem-metade-preta.test.mjs` (nenhuma regra esconde nó ou fio; palco com menos de
  30% vazio nas 4 réguas, para as 11 Vias de uma roda de mentira). O teste do [data-fora] sai de
  `tests/js/cartao202-tecnicas-na-missao.test.mjs`.

## Divergência com o cartão 202

O 202 escondia esses nós por lerem como "nós-fantasma" (0,28, sem rótulo no zoom de abertura). Esta correção os traz
de volta porque o palco vazio é o defeito apontado pelo QA. Se a mesa quiser outro meio-termo (por exemplo, esconder
só as camadas mais fundas dos outros ramos), é um cartão à parte.
