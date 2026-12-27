# Cartão 200 · F8: detalhe no celular (R14, R18 do mapa da varredura, cartão 272)

**Conta 3** · base `896c1a2a` · branch `caju/cartao200-f8-detalhe-celular` · 26/12/2026
Arquivos: `static/gravura.css` (folha do detalhe no celular e a comparação igual), `static/inventario.js` (comparação).

## Checkpoint

- [x] Documento da fase.
- [x] **R14** no celular o botão de compra fica preso no pé da folha do detalhe (`position: sticky`), acima da barra de
  navegação: 360×640, botão em 547–591 com a barra em 571 (meio escondido) → 514–558, inteiro à vista.
- [x] **R18** linhas iguais ("Dano d6 → d6") saem da comparação; com tudo igual (e sem ganhos/perdas), uma linha
  só: "Comparado com Espada curta: nada muda." (caixa de 65 px → linha de 17 px). Vale na Loja e na Mochila (a
  comparação é a mesma peça do inventário). O texto evita "à sua …" (o gênero muda com o item).
- [x] Testes: `tests/js/inventario-comparacao.test.mjs` (novo: igual, só o que muda, ganhos impedem o "nada muda").
  JS 473/473; 380 testes Python (40 arquivos que leem `gravura.css`/`inventario.js` + peso); trava `gravura.css` 1 → 1;
  `checar-loja-respiro` 83 OK, `checar-loja-nav` 281 OK; primeira tela 245 463 B.
- [x] Prints antes/depois (detalhe aberto nas 3 réguas): `cartao200-tmp/f8-antes/`, `f8-depois/`.

## Notas

- Com a F4 (comparação da Loja com filete em cima), a linha "nada muda" fica com o filete em cima e sem caixa.
- A regra do botão preso é escopada em `.loja-runas` no celular: a folha da Mochila não muda.

## Rebase sobre a main 50535759 (26/12, Conta 3)

- [x] `static/gravura.css`, `static/inventario.js` e o teste JS juntaram sem conflito; o commit de código é idêntico
  ao do head original b50ae3a6 (range-diff `=`).
- [x] Conflito só em `docs/mapa-do-que-falta.md`: união com a linha da F1 (#623); a linha da F8 cita o PR #631.
- [x] Python que lê `inventario.js`/`gravura.css` (41 arquivos) 380/380; JS 476/476; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: publicado por SSH em 26/12 depois da reinicialização da VM; o resultado fica na op
  de merge da fila.

## Segundo rebase, sobre a main 9d8d3803 (26/12, Conta 3)

- [x] Com o #625 (F2) e o #632 (273) na main, o PR voltou a conflitar só em `docs/mapa-do-que-falta.md` (cada fase
  da Loja põe a sua linha logo abaixo da F2). União; o código juntou sem conflito.
- [x] Python que lê a Loja/`ux.css`/`gravura.css` (93 arquivos) 1234/1234; JS 481/481; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: resultado na op de merge da fila.

## Terceiro rebase, sobre a main d8395308 (27/12, Conta 3)

- [x] O #626 (F4) entrou e o PR voltou a conflitar só em `docs/mapa-do-que-falta.md` (linha da F4 no mesmo ponto).
  União, F4 antes da F8. Diff contra a main igual ao original (5 arquivos).
- [x] `static/gravura.css` juntou sem marcador, mas o #626 mexe no mesmo detalhe da Loja. Conferido regra a regra:
  - R14 (compra presa no pé da folha, celular): a folha do celular (`.loja-detalhe:not([data-vazio])`, 5 seletores)
    continua vencendo o `.loja-runas .inv-detalhes` novo do #626 (3), então o recuo `--espaco-amplo` que a margem
    negativa da R14 desfaz segue igual. Sem mudança.
  - R18 (comparação "nada muda" sem caixa): **divergência nomeada.** O #626 pôs `.gravura .loja-runas .inv-comparacao`
    (filete em cima + `padding-top`) mais abaixo no arquivo, com a mesma especificidade da regra da R18. Na Loja, a
    linha "nada muda" passa a ter o mesmo filete de cima de toda comparação da Loja. Continua sem caixa (regra 10
    cumprida: é separador, não moldura); no Inventário a R18 vale como antes. Não mexi.
- [x] Python que lê a Loja/`ux.css`/`gravura.css`/Diamantes + peso (111 arquivos) 1395 ok + 1 skip; JS 481/481;
  `ruff check` limpo; catraca rc=0.
- [x] Primeira tela: 245 629 B (main 245 512 B; folga 131 B). A família inteira junta (F5+F6+F7+F8 sobre a main) dá
  245 748 B, folga de 12 B.
- [ ] CI do head novo: resultado na op de merge da fila.
