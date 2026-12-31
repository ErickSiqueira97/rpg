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
- [x] 4. Grupo: `GrupoService._gravar_echo` devolve as linhas (com o nome do herói no lugar de "você") e a rodada as grava como mensagem de sistema da mesa. Teste pela API com a Grande Contenção.
- [x] 5. Gates: ruff e catraca verdes; 22 arquivos (foco + ECHO, Diário, fechamento, recompensa, grupo, Krampus, mesa): 780 passed. Relatório em `conta3-291-resultado.md` (fora do repo).

## Divergências

1. **Só a Fase D tem o fio gravado.** A causa nomeada vem de `echo_consequences.origem_escolha`, que existe só nas
   consequências de facção (Guarda, Fiel da Balança, Povo de Véspera, Ordem do Limiar). O exemplo do cartão ("o
   ferreiro abriu a porta") é um efeito de NPC narrado pela IA: o motor não grava "NPC abriu a porta" com a escolha de
   origem, então não há linha para isso. Não inventei: fica para um cartão que dê ao motor efeitos de NPC com origem.
2. **Encerramento sem escolha.** "A Guarda deixou de procurar" vem da confiança somada (`echo.encerramentos`), sem
   `origem_escolha`: não ganha linha.
3. **`dedup` não é único por personagem.** O mesmo ato, no mesmo turno e com o mesmo alvo, em duas missões dá o mesmo
   `dedup`. O ato dito é o mesmo; nesse caso a linha sai sem o nome da missão de origem.
4. **Grupo sem fechamento próprio.** A mesa não tem tela de recompensas nem o Diário do motor (`diario_guilda`); a
   linha entra no registro da mesa, como mensagem de sistema, na rodada em que a consequência chega.
5. **Narrador intocado.** A seção ECHO do contexto do narrador segue igual (sem a causa ao lado da consequência).
6. **Mapa do que falta.** O cartão 291 não tem item em `docs/mapa-do-que-falta.md`; a mesa acrescenta com o número
   do PR quando abrir.
