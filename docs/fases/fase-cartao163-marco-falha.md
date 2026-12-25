# Cartão 163 (auditoria 141, defeito A3): marco da missão avança depois da falha

Checkpoint vivo da frente. Branch `caju/cartao163-marco-falha`.

## O defeito

- Livro-caixa: Intuição 10 contra CD 12 (falha) e "Ladrão identificado" registrado.
- Feira das Horas Vagas: Intuição falha 2 vezes e "Destinatário verdadeiro descoberto" registrado.

## Causa raiz

Os dois marcos são de identidade (`marcoAoIdentificar` do ator com segredo). O crédito comum pelo narrador já
pede teste vencido (`progresso_do_turno` só guarda `resultado == "sucesso"`), mas dois caminhos do motor
gravam o marco sem olhar o resultado:

1. `app/engine/npcs.py`, `_metodo_investigar`: o grau "parcial" (falha por até 3, ex.: 10 contra CD 12) libera
   a pista procurada. Se ela completa o peso de `pistasParaIdentificar`, `_liberar_pista` chama `_revelar`, que
   grava o marco em `progressoConclusao`. Intuição vira método "observar" (pista `olhares`/`saidas`, CD 12).
2. `app/story.py`, `_insistencia_do_narrador`: o marco de NPC com segredo é aceito na 2ª insistência do
   narrador, contando turnos em que o teste do motor falhou. Falha duas vezes + narrador marcando nas duas = marco.

## Correção

- [x] 1. Parcial continua dando a pista (parte do objetivo, com complicação), menos a que fecharia a identidade:
  essa fica pendente para um teste vencido (mesma regra de `_fecharia_identidade` do crítico de observar). O
  narrador recebe a nota "Falha por pouco: ... não revele a identidade". Commit a475dd47.
- [x] 2. Turno com teste falhado (`progresso["falhou"]`) não conta como insistência do narrador. Commits 0511ef00 e
  2ab0a0c9 (a checagem entrou na condição que já existia, para a complexidade ficar em 12).
- [x] 3. Testes de regressão em `tests/test_marco_so_com_sucesso.py` (9). Sem a correção, 4 falham; com ela, 9 passam.
- [x] 4. Gates: novos 9/9; vizinhança (64 arquivos que usam npcs/validate_narrator_patch + vizinhos) 2770 passed;
  área do story de novo depois do ajuste de complexidade, 1059 passed; ruff limpo; catraca exit 0.

Não há push nem PR nesta frente: a publicação é da mesa.

## Caminho alternativo desenhado (preservado)

A travessia (`ator.travessia`, `_atravessar` em `app/engine/npcs.py`) marca o marco em qualquer grau, com o
texto que a missão declara para `percebida`/`porPouco`: é o fail-forward desenhado nos dados. Não muda.
