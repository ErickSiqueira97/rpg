# Fase — Cartão 449: main verde nos verbos/PE do 338

Autora: Conta 3. Branch `caju/cartao449-verbos-pe-main`, a partir da main `c7fee610`.

## Causa

O #880 (Cartão 440) mudou `techniques.escolher()`: a técnica genérica agora é só para ficha **sem nenhuma** técnica do
catálogo; com nó aceso na Árvore, o motor usa o nó. O #785 (338 solo) entrou depois, com um fixture que acendia a
Lança de Luz e esperava a genérica: a cura foi recusada (só há técnica de ataque na ficha) e o ataque saiu como
"Lança de Luz · Fé". O código está certo; a premissa do teste envelheceu.

## Checkpoint

- [x] Worktree novo da main fresca, 4 falhas reproduzidas.
- [x] Causa: interação #880 × #785 (acima).
- [x] Ajuste do teste: `_devota_sem_deck` sem nó aceso (Via Fé, deck vazio) — a genérica volta a ser o caminho.
- [x] Gates: arquivo 24/24; vizinhança técnicas/PE/verbos 147 passed; ruff ok; catraca sem piora.
- [x] Push. PR e merge: com a mesa.
