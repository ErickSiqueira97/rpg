# Cartão 200 · F6: aba Diamantes plana (R8, R9, R10 do mapa da varredura, cartão 272)

**Conta 3** · base `896c1a2a` · branch `caju/cartao200-f6-diamantes-plana` · 26/12/2026
Arquivos: `static/gravura.css` (bloco `.dia-*`, longe das linhas da F4) e `static/diamantes.js`.

## Checkpoint

- [x] Documento da fase.
- [x] **R8** Pro e Pacote Inicial com a mesma altura e o botão no pé (`align-items: stretch`, botão `margin-top: auto`).
  1366: 313/207 px → 292/292 px, botões na mesma linha.
- [x] **R9** aba plana: "A compra de Diamantes ainda não abriu." e "Para onde vai o seu dinheiro" em texto (saíram a
  caixa tracejada e o filete à esquerda); Pro e Inicial são seções com filete em cima; o pacote não tem moldura (a arte
  é a folha). Caixa dentro de caixa: 3 → 0; tratamentos de caixa: 4 → 1 (filete de seção).
- [x] **R10** "Pix ou cartão à vista" uma vez só, no pé da aba; o Pro diz só "Sem renovação automática: nada é
  cobrado sem você pedir."
- [x] `checar-loja-diamantes.mjs` 159 OK (5 réguas); 345 testes (36 arquivos que leem `gravura.css`/`diamantes.js`
  + peso); JS 470/470; trava anti-IA `gravura.css` 1 → 1; primeira tela 245 331 B.
- [x] Prints antes/depois (3 réguas, tela e página inteira): `cartao200-tmp/f6-antes/`, `f6-depois/`.

## O que fica para o cartão 204 (aba Diamantes, varredura visual)

A F6 fecha 3 dos 7 itens do 204 (destaques desbalanceados, aviso tracejado, aside com filete). Ficam: o zebrado do
`:disabled` global (`ux.css` ~:2215, vale para o jogo todo), os dois padrões de compra (Inicial `botao-selo`, Pro e
pacotes `botao-contorno`), o bônus que a API manda (`bonus`, Bolsa = 10) e o cartão não mostra, e a tira vazia sob as
abas no computador.

## Rebase sobre a main 50535759 (26/12, Conta 3)

- [x] `static/gravura.css` e `static/diamantes.js` juntaram sem conflito; diff contra a main igual ao original (4 arquivos, +37/−6).
- [x] Conflito só em `docs/mapa-do-que-falta.md` (linha da F1 no mesmo ponto): união; a linha da F6 cita o PR #629.
- [x] Python que lê `gravura.css`/`diamantes.js`/Diamantes (55 arquivos) 547 ok + 1 skip; JS 473/473; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: publicado por SSH em 26/12 depois da reinicialização da VM; o resultado fica na op
  de merge da fila.

## Segundo rebase, sobre a main 9d8d3803 (26/12, Conta 3)

- [x] Com o #625 (F2) e o #632 (273) na main, o PR voltou a conflitar só em `docs/mapa-do-que-falta.md` (cada fase
  da Loja põe a sua linha logo abaixo da F2). União; o código juntou sem conflito.
- [x] Python que lê a Loja/`ux.css`/`gravura.css` (93 arquivos) 1234/1234; JS 478/478; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: resultado na op de merge da fila.

## Terceiro rebase, sobre a main d8395308 (27/12, Conta 3)

- [x] O #626 (F4) entrou e o PR voltou a conflitar só em `docs/mapa-do-que-falta.md` (linha da F4 no mesmo ponto).
  União, F4 antes da F6. O #626 também mexeu em `static/gravura.css`, mas no bloco `.loja-runas`; o da F6 é o `.dia-*`,
  sem seletor em comum. Diff contra a main igual ao original (4 arquivos).
- [x] Python que lê a Loja/`ux.css`/`gravura.css`/Diamantes + peso (111 arquivos) 1395 ok + 1 skip; JS 478/478;
  `ruff check` limpo; catraca rc=0.
- [x] Primeira tela: 245 491 B (main 245 512 B; folga 269 B). A família inteira junta (F5+F6+F7+F8 sobre a main) dá
  245 748 B, folga de 12 B.
- [ ] CI do head novo: resultado na op de merge da fila.
