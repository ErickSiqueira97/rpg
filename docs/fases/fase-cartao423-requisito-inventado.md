# Cartão 423 — exigência de nível inventada pelo narrador (Ato 4 da Cicatriz)

Relato do QA Bambu (31/12, 22:35): logo depois de concluir A Grande Contenção, no Ato 4 da Cicatriz, a cena pediu nível 5
de uma heroína que acabara de subir para o nível 5, e a missão girou em loop. Às 22:50 o ato concluiu na mesma sessão; a
exigência voltou às 23:20.

## Causa

Não é trava do jogo. No caminho do Ato 4 não há nenhuma: a saga da Cicatriz não tem rank mínimo, do Ato 2 em diante a
entrada nunca trava (`comecada` em `rotas_sagas._roteiro_liberado` e `mesa_missoes.recusa`), e o único controle de nível
do ato é o aviso do cartão (`guilda.aviso_de_nivel`), que não bloqueia e falaria em nível 4. Todas as travas leem a ficha
do banco a cada pedido, e `grant_xp` grava o nível na hora. O que aparecia e sumia era o narrador condicionando a cena a
um nível, e a frase voltava a ele pelo histórico e pelo <estado> (objetivo, pistas).

## Correção

- `app/prosa_limpa.requisito_inventado` / `sem_requisito_inventado`: a frase da fala do narrador que condiciona a cena a
  nível ou rank ("só se abre para quem chegou ao nível 5", "exige rank C", "nível insuficiente") sai da prosa (solo, mesa e
  Torre, por `limpar_prosa`) e dos valores do <estado> (`estado_sem_prompt`). Prosa que era só isso reprova em
  `parse_narration` e entra a nova tentativa ou a reserva.
- Linhas do motor não passam por esse filtro ("Falta: chegar ao nível 5" da Guilda, "destrava no nível 5" da Árvore).
- Na Prova da Guilda o rank é o assunto da cena: lá a frase fica.
- Regra nova e curta no prompt do narrador (`story.SYSTEM_PROMPT`, vale para o narrador único e a mesa): o contexto
  do narrador tem teto de 2800 tokens (`tests/test_memoria.py`, teste H), e a regra cabe nele.
- Varredura do catálogo (missões, rotinas, atos de saga, campanhas em grupo): nenhum roteiro põe nível ou rank como
  exigência no objetivo, na abertura, nos beats ou nos marcos.

Testes: `tests/test_cartao423_requisito_inventado.py`.
