# Cartão 396 — Sucesso/Falha invertido no cartão da mesa

Relato (31/12, QA jogando): Bambu rolou 7 contra CD 15 e o jogo marcou SUCESSO; Sol viu um dado 3 contra CD 15
declarado de forma diferente 3 vezes seguidas.

## Causa raiz

1. `app/engine/acao_testes.py` `_avancar_com_custo` (cartão 312): na 3ª falha seguida no mesmo ponto a história anda
   com custo, e a rolagem é regravada com `resultado: "sucesso"` (o efeito no mundo). O resumo da mesa
   (`app/engine/dados.py` `_resumo_com_modificadores`) copia esse `resultado`, e o placar (`static/mesa/mesa-jogo.js`
   `placarDoResumo`) mostra **Sucesso** para 7 vs 15. A linha do motor que diz "— falha" sai do log quando o placar
   aparece (`semLinhaDoTeste`). Sequência do Sol: Falha, Falha (com a saída), "Sucesso" — o mesmo dado contra a mesma CD.
2. Naturais: o selo da mesa (`momentoDoResumo`) e a voz (`static/voz.js` `desfechoDaRolagem`) dizem
   "FALHA CRÍTICA" para qualquer 1 natural e "CRÍTICO!" para qualquer 20 natural, mesmo quando o servidor decidiu o
   contrário (20 e 1 naturais não decidem testes — `chefe.sucesso`). Ex.: 1 + 15 vs CD 10 = sucesso, selo "FALHA CRÍTICA".

## Correção (uma vez, no mecanismo compartilhado)

- Resumo da mesa (solo, mesa, Torre e duelo usam `dados.pedido`): rolagem `comCusto` com dados mostra o veredito do
  dado (`falha`) e a marca `comCusto`; o placar diz "Falha · passa com custo". O mundo segue igual (o avanço é do 312).
- Selo e voz dos naturais seguem o `resultado` do servidor: 1 natural só é "falha crítica" se falhou; 20 natural só é
  "crítico" se não falhou. Régua de jogo não muda.

## Checkpoint

- [x] causa achada
- [x] correção + testes (pytest `tests/test_cartao396_sucesso_falha.py` + JS `tests/js/cartao396-veredito.test.mjs`)
- [x] gates: ruff ok, catraca ok, JS 721/721, pytest vizinhança 683 passed + 16 skipped
- [x] push + PR draft (#838)
