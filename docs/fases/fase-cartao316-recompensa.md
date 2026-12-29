# Cartão 316 — D2: recompensa paga sem concluir a missão

Fonte da verdade do andamento. Branch `caju/cartao316-recompensa`, de `ssh/main` `8dc95f70`. PR em draft, sem merge.

## Pedido (playtest geral do Quati, fatia A–S, 29/12, bloqueador de lançamento)

Na missão A Cicatriz do Multiverso, a recompensa caiu com o marco em 1/4 e o objetivo ainda aberto. Recompensa só
com a missão concluída; o servidor é o juiz.

## Plano

1. Documento da fase e PR em draft (este).
2. Reproduzir: achar a rota que paga e provar com teste.
3. Corrigir na causa, preservando recompensa parcial que seja desenho explícito (nomeada aqui e no PR).
4. Testes: receber cedo não paga; concluir de verdade paga uma vez só.
5. Prova jogada pela API (padrão da casa: narrador roteirizado, d20 fixo).
6. Gates: `ruff check`, `python scripts/catraca.py`, testes focados. Resultado em `conta2-316-resultado.md`.

## Checkpoint

- [x] 1. Documento e PR (#724, draft).
- [x] 2. Reprodução.
- [x] 3. Correção.
- [x] 4. Testes.
- [x] 5. Prova jogada.
- [x] 6. Gates e resultado (`ruff` limpo, `catraca.py` exit 0, 33 arquivos vizinhos verdes).

## Reprodução (rota exata)

O relatório do Quati não estava à mão. A Cicatriz foi jogada pela API (`/api/sagas`, solo; a mesa exige 2 jogadores),
com um narrador que declara a missão concluída e todos os marcos em todo turno, e d20 fixo em 15.

- **Pagamento da missão: travado.** Com 1/4, nenhuma tentativa fecha nem paga: decisão final antes da hora, o texto
  de "encerrar", o narrador encerrando. O objetivo fica `ativa`, sem `xpPago`, sem Runas, sem `recompensa`. A trava
  está no servidor: `validate_narrator_patch` recusa `concluida` com marcos abertos, `apply_engine_updates` só põe
  `recompensaElegivel` com todos os marcos, e `conclusao_pendente` exige os dois. A rota da mesa (`terminou`) usa a
  mesma regra. O guardião (`pagar_guardiao`) não vale para a Cicatriz (só Farol e Livro do Sal).
- **O que cai no 1/4: o Chamado do Poço.** O primeiro teste de Investigação (registros da Clepsidra) cumpre o marco 1/4
  e, no mesmo turno, o objetivo do dia "Passe num teste de Percepção ou Investigação". O servidor paga +18 XP na hora,
  por desenho, e manda a linha `🕳️ O Poço chama: "…" cumprido (+18 XP). 1/3 hoje.` Numa missão passada no Poço do
  Avesso, com "Boca do Poço" entre os marcos, a linha lê como "a missão do Poço pagou".

## Recompensa parcial de desenho (preservada)

O **Chamado do Poço** (`app/engine/chamado.py`): 3 objetivos do dia, XP extra na hora, fora da missão. Não foi mexido:
o XP segue pago no turno em que o objetivo se cumpre. A distinção agora está na própria linha.

## Correção

`app/engine/chamado.py`: a linha ganha "É o Chamado do dia, à parte da missão: a recompensa da missão só sai quando ela
for concluída." O começo ("🕳️ O Poço chama: ") e o "(+N XP)" ficam iguais, porque `explicar.py`, o filtro da Torre e
o corte do XP na primeira conclusão (`turno_etapas._XP_DO_POCO`) leem esses trechos.

Testes que liam o fim exato da linha (`endswith`) passam a conferir o trecho; os de pagamento integral conferem também
que não há "reduzido" (a intenção deles).

## Prova

`tests/test_cartao316_recompensa.py`:
- motor: 1/4 com o narrador encerrando e o jogador decidindo não libera a recompensa (trava que já valia);
- a linha do Chamado diz que não é a recompensa da missão (reprova na main);
- jogada pela API: 1/4 com a linha do Chamado (só o XP do dia), receber cedo não paga, ir à boca do Poço e decidir
  conclui e paga XP, Runas e a tela de recompensa, e o turno seguinte é recusado sem pagar de novo (reprova na main
  na linha do Chamado).

## Divergência do plano

O cartão pede a trava no motor. Ela já existia e está provada; o defeito real é a linha do servidor que se passa por
recompensa da missão. A correção é nessa linha, não no pagamento. Se o print do Quati mostrar outra coisa que não a
linha "O Poço chama", esta leitura cai e o cartão volta.

Fora do escopo, visto na reprodução: o narrador que insiste em encerrar desde a abertura credita o marco travado por NPC
(relatos/Lucrécio) já no 1º turno, pela regra de insistência (`_insistencia_do_narrador`, 2 insistências). É desenho
existente; fica registrado.
