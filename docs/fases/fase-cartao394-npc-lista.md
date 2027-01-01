# Fase: cartão 394, NPC da escolha entra na lista de NPCs

Branch: `caju/cartao394-npc-lista` (a partir da main `a968dd19`). PR: aberto pela mesa.

## Defeito

Prova do Erick (31/12 18:36), Farol de Véspera: ele socorreu o guarda preso nas pedras do cais (−2 PV, +10 Runas), e o
painel Missão e o Diário seguiram em "Nenhum NPC conhecido ainda", embora o painel prometa que quem ele encontra
aparece ali. O Bambu achou o mesmo defeito no QA.

## Causa

A lista `world.npcs` só cresce por três caminhos: o `<estado>` do narrador, quem fala na cena (`falantes_da_cena`) e o
ator da missão que está em cena (`mundo_publico`). A escolha consequente (`app/escolhas.py`, no solo; `app/grupo_votos.py`,
na mesa) aplica efeito, Diário e eco, mas nunca registra a pessoa com quem o herói acabou de decidir. O guarda não tem
nome, não fala e não é ator: nenhum dos três caminhos o pega.

## Correção (no mecanismo, valendo para o solo e a mesa)

- [ ] `app/escolhas.py`: `conhecer(world, escolha, opcao)` põe na lista quem a escolha põe em cena: `pessoas` (os nomeados)
      e `encontro` (campo novo: quem aparece sem nome próprio, ex. "Guarda do cais"). Sem duplicar (`mesma_entrada`),
      com o fato do Diário como nota e o local da cena. É chamada pelos dois caminhos: `_gravar` (solo) e
      `grupo_votos.aplicar` (mesa).
- [ ] `app/escolhas_dados.py`: `encontro` nas escolhas escritas à mão que põem alguém em cena sem `pessoas`; a escolta
      leva "Carregador". A escolha sem ninguém declara `encontro: ()` de propósito.
- [ ] Importador: `escolha.encontro` opcional na entrada (`scripts/gerador/`), levado ao `data/missoes/<id>.json` e a
      `ESCOLHAS` por `app/dados_missoes.py`.
- [ ] Verificador: toda escolha de `ESCOLHAS` declara quem põe em cena (`pessoas` ou `encontro`, mesmo vazio), e cada
      opção, aplicada, deixa essas pessoas na lista (classe do erro: "escolha com gente sem NPC conhecido").
- [ ] Gates: ruff, catraca, `node --test`, pytest da vizinhança.

## Checkpoint

- Documento aberto; o próximo passo é o teste vermelho.
