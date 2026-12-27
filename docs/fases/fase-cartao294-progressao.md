# Cartão 294: a progressão não trava em teste repetido

Defeito provado jogando (27/12, "Os coelhos-de-tinta do Horto Borrado"). No objetivo do cano rachado, o jogador
falhou três testes seguidos: Intuição 11 vs CD 12, Atletismo 7 vs CD 17 e Atletismo 11 vs CD 13. As falhas
tiraram PV (27 → 25 → 22) e a cena repetiu a mesma falta. Nenhuma rota alternativa apareceu. Só destravou quando
o jogador falou com a NPC. Falhar não pode virar beco sem saída nem dreno de PV.

Branch `caju/progressao-294`, base `origin/main` d3ff9418. Ordem do Caju (brief da Conta 3), modo `/ponytail`.

## Plano

1. Achar no motor o que acontece na falha repetida do mesmo objetivo.
2. Correção mínima, sem sistema novo: falhar de novo no mesmo ponto não cobra PV toda vez, e o servidor abre a saída
   (a pista ou a NPC pendente, outra perícia).
3. Testes focados, vistos falhando antes. Depois a vizinhança, `ruff check` e `python scripts/catraca.py`.

## Checkpoint

- [x] Documento da fase (este arquivo) e PR em draft.
- [ ] Causa registrada aqui.
- [ ] Testes novos falhando.
- [ ] Correção.
- [ ] Vizinhança, ruff e catraca.
