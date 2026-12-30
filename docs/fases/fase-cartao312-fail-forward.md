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
- [x] Retomada (Sasa, 30/12; a Conta 2 parou). CI do `771170f9` vermelho em `python 3.12 · grupo 1` e `python 3.13`
  (lint verde). Causa: os 3 testes de `tests/test_cartao294_falha_repetida.py` buscam uma semente em que a 3ª tentativa
  **falhe**; com o 312 ela passa com custo, nenhuma semente serve ("nenhuma semente falhou"). Reproduzido local.
  Correção no teste (`6d870bde`), sem afrouxar as invariantes do 294: PV cobrado uma vez só no ponto, Rumo e botões
  na 2ª falha, progresso zera a conta; a 3ª agora afirma o avanço (`comCusto`, "↷ Depois de 3 falhas").
- [x] Main integrada (`dfdc1977`, merge limpo com `41086cb7`): o #734 (cartão 321) deixou para o PR que entrasse por
  último a decisão sobre `comCusto` em `_acao_cumpre_o_marco`. Decidido pelo desenho deste cartão (`a2817e08`): o
  sucesso com custo libera a próxima pista do ator e **não** fecha a identidade de uma vez
  (`not roll.get("comCusto")` em `app/engine/npcs.py`, teste `test_avanco_com_custo_na_acao_do_objetivo_so_libera_a_pista`,
  que reprovava antes). Vale também para o `comCusto` do desafio repetido (mesmo alvo e perícia), como antes do #734.
- [x] Gates locais: `ruff check` verde; `scripts/catraca.py` exit 0.
- [x] Suíte inteira no head integrado (`-n 4 --dist loadfile`, fora do tmpfs): 7679 passaram, 126 pulados, 2 falhas, e
  as duas são flake que já existia: `test_carga::test_cem_jogadores_simultaneos` (p95 com a máquina dividida; sozinho
  passa em 29 s) e `test_cartao326_narracao_estado::test_mesa_entrega_o_heroi_caido...` (veio da main; 15 rodadas com
  `-n 4`: 1/15 no head e 1/15 na main pura `41086cb7`).
- [x] Prova jogada pela API (app fake, Cicatriz Ato I, narrador que pede teste em toda ação e marca o marco, d20
  travado em 3, 7 abordagens): T2 "Rumo"; T3 "↷ … com custo (tempo e barulho, sem perder PV)" + "📌 Registros da
  Clepsidra examinados"; T5 "Rumo: Confrontar os relatos"; T6 "↷ … (-1 PV. Vida 8/9)" + "🔎 Pista: … recibo …";
  `relatosConfrontados` segue aberto (pista não é identidade). Antes: 7 falhas, marco parado.
- [ ] CI do head verde (a mesa atualiza o #728 com o head do push).
