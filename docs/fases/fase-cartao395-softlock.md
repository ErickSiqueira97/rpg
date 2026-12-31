# Cartão 395 — soft-lock: a partida trava sem saída

Conta 3, branch `caju/cartao395-softlock`, a partir da main `0e29ede2`. A mesa abre o PR.

## O pedido

QA (rodo 100%, 31/12): Praga (Bambu), Naufrágio do Corvo-Marinho (Sol+Bambu, mesa) e Sinos solo (relatório
19:35) travam sem ação válida para avançar. Três missões, mesma trava: o defeito é do mecanismo compartilhado de
avanço de marco/cena. Régua do Erick (cartão 409): a correção é no mecanismo E vira checagem do
importador/verificador; a varredura do catálogo zera nesta classe.

## Checkpoint (fonte da verdade)

- [x] Worktree e branch conferidos (main `0e29ede2`).
- [ ] Reproduzir a trava pelo motor (robô de jogo, narrador mudo) nas três missões.
- [ ] Nomear a causa raiz compartilhada.
- [ ] Correção no mecanismo + teste focado.
- [ ] Checagem nova no verificador (portão do importador + varredura do catálogo), zerada.
- [ ] Gates: testes focados + vizinhança, ruff, catraca.
- [ ] Push.

## Diário
