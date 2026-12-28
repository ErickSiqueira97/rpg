# Cartão 290c — o número da narração diverge do dano resolvido (sintoma 2 do reteste do Bambu)

Branch `conta3/290c-dano-reserva` (base `ssh/main` af51209f). Checkpoint vivo da frente.

## O defeito

Reteste do Bambu (solo, Cinzário): a linha do motor/painel mostrou dano 8 e a narração escreveu
"Seu golpe acerta: Escavador de Ácido sofre 2 de dano".

## Causa provada

A frase é, palavra por palavra, a da narração de reserva (`app/memory.py::narrativa_de_reserva`, "{golpe} acerta:
{alvo} sofre {dano} de dano."), a que fecha o turno quando o narrador falha depois dos dados. O `dano` dela vinha de
`_alvo_ferido`: os PV que o inimigo **perdeu** (vida antes − vida depois). No golpe que mata, o inimigo com 2 PV
leva 8 e perde só 2: a prosa dizia 2 com o "dano 8" na tela. O filtro do 290b pega número em branco; este número
não está em branco, é o servidor que o calcula diferente.

## Correção

- `narrativa_de_reserva`: o dano é o que o motor resolveu (`rolagem.dano`, o da linha); os PV perdidos ficam só
  quando a rolagem não traz dano.
- `tests/test_ajustes_turno_v98.py` fixava o defeito ("Guardião sofre 8" com a técnica de dano 9 no Guardião de
  8 PV): a expectativa passa a 9, o número da linha do motor. Não é teste enfraquecido: é a mesma checagem, com o
  número que a tela mostra.

## Passos

- [x] Passo 0 — diagnóstico e este documento.
- [x] Passo 1 — `tests/test_cartao290c_dano_da_reserva.py` (golpe de 8 no inimigo com 2 PV): falha na main.
- [x] Passo 2 — correção; o teste novo e `test_ajustes_turno_v98.py` passam (22).
- [x] Passo 3 — gates: `ruff check` ok; `python scripts/catraca.py` exit 0 (3 itens melhoraram, sem `--gravar`). Vizinhança: os arquivos de teste que citam reserva/"acerta:" (fora do tmpfs, `-n 2`): **1395 passaram**, 38 pulados.
- [x] Passo 4 — branch `conta3/290c-dano-reserva` no remoto (push SSH); PR em draft pela op `pr-merge-conta3-290c-dano-reserva` da fila de publicação (corpo em `~/workspace/orquestracao-claude/`), merge depois do CI 16/16. Resultado das três frentes em `conta3-290c-resultado.md`.

## Fora desta frente

- Número divergente escrito pelo **modelo** (não pela reserva): não há rede que compare número da prosa com o
  estado resolvido. O modelo é instruído a não escrever números; a reserva entra no `beat`/resumo e pode ser
  copiada no turno seguinte — com esta correção, a cópia leva o número certo.
