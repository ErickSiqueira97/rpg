# Fase · Cartão 291 — Consequência tardia nomeada

Branch `caju/cartao291-consequencia-tardia` (base main 663957c9). Conta 3.

## Objetivo

O jogo lembra a escolha antiga e diz o nome dela: "Porque você poupou X (na missão Y), a Guarda reconhece…".
A nomeação vem do dado do ECHO (`echo_consequences.origem_escolha` → `echo_choices.dedup`), nunca do narrador.

## Desenho (ponto de ligação menor)

- Consequência da Fase D do ECHO já guarda `origem_escolha` (o `dedup` da escolha que a causou). A escolha está em
  `echo_choices` (tipo, alvo, estado, saga_id). Rumor nunca chega no mesmo turno do fato: a consequência é sempre
  tardia por construção.
- Módulo novo `app/echo_fio.py` (puro + 1 leitura): monta a linha "Porque você …" a partir da escolha e da
  consequência; a missão de origem (título da saga) entra quando a escolha veio de outra missão.
- No turno solo (`narrator._registro_do_turno`), depois do ECHO, as consequências novas com origem viram
  `world["ecosTardios"]` (protegido da IA).
- Fechamento: `escolhas.eco(world)` inclui os ecos tardios (tela de recompensas e `ganhosDaConclusao`).
- Diário: `diario_guilda._decisoes` inclui os ecos tardios como decisão.

## Passos

- [x] 1. Checkpoint aberto (este documento), branch no remoto.
- [x] 2. `echo_fio.py` + `echo_choices_by_dedup`/`saga_title` no store, com testes.
- [x] 3. Ligação no turno solo (`narrator._echo_do_turno`) + fechamento (`escolhas.eco`) + Diário (`_decisoes`); `tests/test_cartao291_consequencia_tardia.py` (9, inclui turno real pela API). ruff e catraca verdes.
- [ ] 4. Grupo: avaliar.
- [ ] 5. Gates (ruff, catraca, testes focados + vizinhança) e relatório.

## Divergências

(nenhuma ainda)
