# Fase: Krampus — Elos do Egoísmo só em recusa explícita (correção urgente, 22/12, antes da sessão das 20:00)

Branch `caju/elos-recusa-explicita`, worktree `rpg-elos-recusa`, base `origin/main` `18c7a34` (já com #429 e #431).
O `git fetch ssh` falhou (conexão recusada pelo proxy). Por isso a base veio de `origin` (https), que aponta para o
mesmo repositório. **Sem push e sem PR**: a mesa revisa e publica pela fila.

Relatório: reteste do Bambu, 22/12 19:07–19:19, seção "Elos — o que falhou".

## Checkpoint

- [x] 1. Worktree novo a partir da main fresca; código localizado: `app/mesa_couraca.py` (regra) + `COURACA["pedidos"]`
      / `COURACA["recusa"]` em `app/grupo_krampus.py` (dados).
- [x] 2. Causa raiz achada (abaixo).
- [ ] 3. Testes novos vermelhos (`tests/test_krampus_elos_recusa_explicita.py`).
- [ ] 4. Correção em `mesa_couraca.py`; testes antigos que codificavam a regra revogada atualizados (nomeados abaixo).
- [ ] 5. Suíte focada + ruff + catraca verdes.
- [ ] 6. RESUMO.

## Causa raiz

1. **Omissão virava recusa:** `_fechar_pedido` (fim da rodada seguinte à apresentação), quando o pedido terminava
   sem ajuda e sem recusa registrada, forjava um elo **coletivo** (`autor=""`, linha "Ninguém responde"). Ajudar
   outro morador, mobilizar os colegas, lutar ou estar em outra frente: tudo caía aqui. Explica os casos 2, 3 e 4
   do Bambu.
2. **Recusa a um morador virava recusa a outro:** `_responder_pedido` aceitava a recusa se a ação citasse qualquer
   uma das `chaves` do pedido aberto, e essas chaves incluem termos genéricos (`pedido|ajuda`; `ajuda` casa dentro
   de "ajud**a**r"; `velha`, `velho`, `filha`, `porta`, `mae`). "Digo à Dona Ermelinda que não posso ajudar agora",
   dito com o pedido do Tobias aberto, forjava o "Elo da Roda Atolada" em nome do Tobias. Explica o caso 1.

## A correção (o desenho do Erick não muda)

- Elo só nasce de **recusa explícita** ao morador do pedido aberto (o padrão `COURACA["recusa"]` de sempre, mais
  citar o pedido). Se a ação **nomeia outro morador** (pelo nome, tirado do campo `morador` dos dados), a recusa só
  conta para o pedido aberto se houver uma oração da ação que junte a recusa e a citação do morador aberto sem nomear
  o outro.
- Rodada do pedido terminando sem ajuda e sem recusa: o pedido **expira sem elo** (`pedidosFeitos[id] = "expirou"`)
  e volta **uma vez** no fim da fila, depois dos pedidos inéditos. Se expirar de novo, fica `"esquecido"`.
  Nenhuma punição em nenhum dos dois casos.
- Autor do elo = `uid` de quem fez a ação de recusa (já era assim no caminho explícito; o único caminho com autor
  vazio, que caía para a anfitriã na leitura, era o coletivo, e ele deixou de existir).
- O recap mostra o motivo do próprio pedido recusado. Como agora só a recusa a esse pedido forja o elo, o motivo é
  sempre o verdadeiro.
- O que já estava certo continua igual: a recusa forja na hora e aparece na crônica; duas recusas ao mesmo morador
  dão 2 elos; ajudar depois não remove o elo (mão única); os 5 elos fixos não mudam.

## Divergências (a nomear no corpo do PR)

- Dois testes do #429 codificavam a regra revogada e foram **reescritos para a regra nova**, sem afrouxar nada:
  `test_seguir_em_frente_sem_responder_forja_um_elo_coletivo` passou a ser `..._expira_sem_elo` e agora afirma o
  contrário do que afirmava; `test_climax_recita_a_contagem_os_atos_e_o_autor_e_a_corrente_cresce` deixou de esperar
  o elo coletivo "vocês passaram reto".
- Mudança de comportamento: o pedido expirado agora volta uma vez no fim da fila. Antes ele ficava marcado como
  "recusou" para sempre.

## RESUMO

(preencher ao fim)
