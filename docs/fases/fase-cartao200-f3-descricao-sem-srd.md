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
