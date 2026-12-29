# Cartão 312 (D5): falhar move a história — marco sem fail-forward

Bloqueador do playtest geral (Quati, fatia A–S, A Cicatriz do Multiverso). Dono: Conta 2. Branch `caju/cartao312-fail-forward`, PR #728.

Relato: num marco com teste de CD 13, 7+ abordagens diferentes, falha atrás de falha, e o marco nunca se move.
Regra da casa: falhar move a história (custo, pista parcial ou caminho pior), mas MOVE.

## Reprodução (motor, Ato I, sede da Ordem)

Sete abordagens diferentes no marco "Registros da Clepsidra examinados" (Investigação, Percepção, Intuição, História,
Sobrevivência; alvos diferentes), CD 13, todas falhando, com um narrador generoso que marca o marco a cada turno:
o marco fica `False` nas sete. A partir da 2ª falha só aparece "Rumo: Examinar os registros da Clepsidra." (repetido).

## Causa

- O motor tinha duas saídas para falha repetida, e nenhuma move o marco com abordagens variadas:
  1. `desafios` (acao_testes): passa com custo depois de 2 falhas, mas só no **mesmo alvo e mesma perícia**. Trocar de
     abordagem (o que o jogo pede) zera a conta.
  2. `falha_repetida` (cartão 294): conta as falhas no **ponto** (cena + marcos), mas só aponta o rumo e poupa PV.
- Marco narrativo só anda com teste vencido (`progresso_do_turno`); o de identidade, só com pista revelada por teste
  vencido. Falha nunca empurra: 7 falhas = 0 progresso.

## Correção (escolha nomeada: "passa com custo" do desafio, estendido ao ponto)

- `falha_repetida`: na **3ª falha seguida no mesmo ponto** (qualquer abordagem), a falha passa com custo
  (`comCusto`, o mesmo sinal do desafio repetido) e a história anda:
  - marco narrativo: o que a ação cita, senão o próximo pendente, é cumprido pelo motor (como `_revelar` já faz);
  - marco de identidade (NPC): a próxima pista do NPC (pista com custo); o marco vem quando as pistas fecham;
  - teste numa pista de NPC: o sucesso com custo libera a pista pelo gancho dos NPCs de sempre;
  - travessia e escolha seguem só do motor (sem atalho).
- **Custo crescente na missão** (`avancosComCusto`): 1º avanço = tempo e barulho, sem PV; 2º = -1 PV; 3º = -2 PV...
  nunca abaixo de 1 PV (`limitar_dano_sem_aviso(sempre=True)`).
- Fora: combate, salvaguarda, teste contra o chefe (só o 20 natural), olhar geral e rolagem `semMarco`.
- A falha nos dados não rende Inspiração nem conta no Chamado do Poço (`_finish` com `success=False`).
- Prompt do narrador: `comCusto` narra o custo e só o PV de `custoPv`.

## Checkpoint

- [x] Branch de `main` fresco (`365bfda3`), PR #728 em draft com este documento antes do código.
- [x] Reproduzido no motor (7 falhas variadas, marco parado).
- [x] Causa.
- [x] Correção + `tests/test_cartao312_falha_avanca.py`: 3 de 5 reprovam na main (os 2 que passam são o sucesso igual
  e o rumo do 294). Commit `323fea91`.
- [ ] Gates locais (ruff verde; catraca rodando) e suíte inteira.
- [ ] Prova jogada pela API.
- [ ] CI do head verde.
