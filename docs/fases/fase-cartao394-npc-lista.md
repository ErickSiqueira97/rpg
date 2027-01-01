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

- [x] `app/escolhas.py`: `conhecer(world, escolha, opcao)` põe na lista quem a escolha põe em cena: `pessoas` (os nomeados)
      e `encontro` (campo novo: quem aparece sem nome próprio, ex. "Guarda do cais"). Sem duplicar (`mesma_entrada`),
      com o fato do Diário como nota e o local da cena. É chamada pelos dois caminhos: `_gravar` (solo) e
      `grupo_votos.aplicar` (mesa).
- [x] `app/escolhas_dados.py`: `encontro` nas escolhas escritas à mão que põem alguém em cena sem `pessoas`; a escolta
      leva "Carregador da Guilda". Ator da missão vai pelo nome público (o painel já junta as duas grafias). A escolha sem ninguém declara `encontro: ()` de propósito.
- [x] Importador: `escolha.encontro` **obrigatório** na entrada (`scripts/gerador/entrada.py`; `[]` quando não há
      ninguém), levado ao `data/missoes/<id>.json` (`superficies.py`) e a `ESCOLHAS` (`app/dados_missoes.py`). As 4 missões
      importadas ganharam o campo no YAML e no JSON.
- [x] Verificador: toda escolha de `ESCOLHAS` declara quem põe em cena (`pessoas` ou `encontro`, mesmo vazio), e cada
      opção, aplicada, deixa essas pessoas na lista (classe do erro: "escolha com gente sem NPC conhecido"):
      `tests/test_cartao394_npc_lista.py::test_varredura_toda_escolha_declara_quem_poe_em_cena_e_cada_saida_o_registra`.
      Sem os dados, acusou 54 escolhas (20 escritas à mão, 30 da escolta, 4 do importador); hoje, zero.
      O importador recusa a entrada sem `encontro` (`scripts/gerador/entrada.py`, LEIA-ME).
- [x] Gates: ruff ✅, catraca ✅, `node --test` 721/721 ✅, pytest da vizinhança (escolha, NPCs, votação, apresentação, importador, rotina, Diário) 4762 passed / 27 skipped ✅.
- [x] `docs/mapa-do-que-falta.md`: linha do cartão 394. `scripts/gerador/LEIA-ME.md`: a recusa nova.

## Checkpoint

- Pronto, verificado e pushado. PR fica com a mesa.
