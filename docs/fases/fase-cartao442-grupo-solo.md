# Fase: cartão 442 — missão de grupo jogada solo não fecha o nó do chefe (caso do Wendel)

Branch `caju/cartao442-grupo-solo`, Conta 3, base `b9125d03` (main de 01/01).

## O caso

Praça do Patíbulo, Noite I, jogada sozinho. Nó "Superar o Executor de Praça". O Wendel derrubou o
"Soldado da Vastidão" (0/42 PV) e o nó seguiu 0/1, também depois do #867.

## Causa raiz (hipótese 1 do brief, com a causa no posicionamento)

- O Executor fica na frente `cadeia` (`final_frente`). O Soldado da Vastidão é o inimigo das frentes
  `portao` e `telhados`, e o nó não o cobra.
- `_herois_da_noite` põe o herói i em `frentes[i % len(frentes)]`, e a frente do chefe é sempre a
  última da lista. Com 1 jogador ele nasce em `portao`; com 2 ou 3, ninguém começa na frente do chefe.
- "Ataco o Executor de Praça" na frente `portao` acerta o único inimigo à vista (o Soldado). Ele cai, o
  nó fica 0/1, e nada diz ao jogador que o Executor está em outra frente.
- Reproduzido pela API: `tests/test_grupo_solo_frente_final.py`.

## Correção (mecanismo compartilhado)

- A primeira frente onde os heróis nascem passa a ser a do chefe (`final_frente`), e as outras vêm
  depois na ordem do roteiro. Com 4 jogadores em 4 frentes, a cobertura é a mesma de antes. Com 1 a 3,
  alguém sempre começa onde está o alvo do nó `inimigo`.
- Verificador do catálogo: todo ato com frentes e marco `inimigo` declara `final_frente`, e ela está
  entre as frentes do ato (sem isso, nenhum herói nasce onde está o alvo).

## Checkpoint

- [x] Repro pela API (herói solo em `portao`, Soldado a 0, nó 0/1)
- [ ] Correção no posicionamento + teste novo
- [ ] Verificador + varredura do catálogo
- [ ] ruff + catraca + testes focados e vizinhança
- [ ] Push + relatório
