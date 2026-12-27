# Cartão 200 · F3: descrição de item sem "do SRD 5.2" (R2 do mapa da varredura, cartão 272)

**Conta 3** · base `896c1a2a` · branch `caju/cartao200-f3-descricao-sem-srd` · 26/12/2026

## Escopo

A primeira linha do detalhe de quase toda arma e armadura comum da Loja (e da Mochila) era "Arma corpo a corpo
do SRD 5.2." ou "Armadura leve do SRD 5.2.": texto cru de sistema. O crédito do SRD 5.2.1 já tem lugar próprio
(rodapé, Loja, Bestiário — PR #257).

## Checkpoint

- [x] Documento da fase.
- [x] `app/items.py`: armas ("Arma para o golpe de perto." / "Arma para acertar de longe."), armaduras por tipo
  (leve, média, pesada, com frase que bate com a regra: agilidade inteira, até +2, nenhuma) e os 6 acessórios
  encantados que diziam "do SRD 5.2" (manto, botas, luvas, 3 anéis).
- [x] `app/engine/itens_srd_armas.py`: as armas do SRD que entraram na Etapa 2 usam as mesmas frases.
- [x] Trava: `tests/test_descricao_item_sem_srd.py` (catálogo inteiro sem "SRD" na descrição).
- [x] 56 itens do catálogo tinham "SRD" na descrição; agora 0. Vizinhança: 455 testes verdes; ruff e catraca limpos.

## Divergência do mapa

O mapa citava só armas e armaduras; os 6 acessórios encantados tinham o mesmo resíduo e entraram juntos.
Fora da Loja e fora do escopo: a regra da Via Engenho na Árvore (`app/arvore_tela.py:70`) diz "armas de fogo do
SRD" (fica registrada para a frente da Árvore).

## Correção do CI vermelho e resíduo da Via Engenho (26/12, Conta 3)

O head 77c7a6c9 fechou com 2 falhas no CI: "testes de tela (duelo)" e o "portão do CI", que só cai como consequência.
A base dele (896c1a2a) passava nos mesmos checks, mas o diff da F3 não toca duelo nem tela: só texto de descrição no
catálogo. Sem acesso aos logs do job (precisam de login), o primeiro passo foi tirar a branch da base velha.

- [x] Rebase sobre a main 50535759: `app/items.py`, `app/engine/itens_srd_armas.py` e o teste entraram sem conflito;
  conflito só em `docs/mapa-do-que-falta.md` (união com a F1 #623; a linha da F3 cita o PR #624).
- [x] Resíduo somado a pedido da mesa: a regra da Via Engenho passa de "armas de fogo do SRD." para "armas de fogo."
  em `app/arvore_tela.py` **e** em `docs/catalogo.md`. A tabela "Vias de Energia" do catálogo é a fonte que
  `tests/test_arvore_tela.py` exige igual, letra por letra; mudar só o `.py` deixaria esse teste vermelho.
- [x] Trava nova em `tests/test_descricao_item_sem_srd.py`: nenhuma Via do painel da Árvore cita "SRD".
- [x] Python que lê catálogo, itens e Árvore (151 arquivos) 3703 passed + 27 skipped; JS 473/473; `ruff check` limpo;
  catraca rc=0.
- [ ] CI do head novo: publicado por SSH em 26/12; resultado na op merge-624 da fila (se o duelo cair de novo,
  reproduzir local).

## Segundo rebase, sobre a main 9d8d3803 (26/12, Conta 3)

- [x] Com o #625 (F2) e o #632 (273) na main, o PR voltou a conflitar só em `docs/mapa-do-que-falta.md` (cada fase
  da Loja põe a sua linha logo abaixo da F2). União; o código juntou sem conflito.
- [x] Python que lê catálogo, itens e Árvore (151 arquivos) 3703 passed + 27 skipped; JS 478/478; `ruff check` limpo; catraca rc=0.
- [x] CI do head `13105849`: 13 success + 2 skipped; `testes de tela (paineis)` cancelado pelo teto de 6 h do GitHub,
  travado no passo `sala por link` (21:25Z → 03:22Z); o `portão do CI` só repetiu esse cancelamento. Travamento do
  runner, não defeito da branch (o diff não toca sala nem saguão). Não houve re-run: a main andou e o PR voltou a conflitar.

## Terceiro rebase, sobre a main d8395308 (27/12, Sasa)

- [x] Com o #626 (F4) e o #634 (290) na main, o PR voltou a conflitar só no mapa. União, com a F3 entre a F2 e a F4.
  A main `9d8d3803..d8395308` não toca `items.py`, `itens_srd_armas.py`, `arvore_tela.py` nem o catálogo.
- [x] Python focado (161 arquivos + `test_peso_do_front`) 3648 passed + 88 skipped; `ruff check` limpo; catraca exit 0
  (3 itens melhoraram, sem `--gravar`). Primeira tela 245.512 B de 245.760 B (folga 248 B), igual à main: o PR não toca `static/`.
- [ ] CI do head novo: resultado na op `merge-624-cartao200-f3` da fila. Merge é do vigia.
