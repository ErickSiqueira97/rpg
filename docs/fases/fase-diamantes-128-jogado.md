# Fase — Cartão 128 (2ª volta): Diamante de missão que ficou na conta

Branch `caju/cartao128-diamantes`, da main `ef34f306` (com o #561). PR draft, sem merge.

## O relato

A Sol jogou em produção em 29/12: Prova da Guilda e Feira das Horas Vagas "pagaram +5 Diamantes cada". O reteste
de bancada da Conta 3 (Farol, conta nova) deu Diamantes 7 → 7. Bancada e jogo divergem.

## O que foi conferido (29/12)

| Hipótese | Como | Resultado |
|---|---|---|
| Produção sem o #561 | `GET /` e `/static/app.js` de produção | já serve o #561 ("Jogar não dá Diamantes") |
| Outra rota credita Diamante | varredura de `app/`: todo `wallet_apply`, todo valor `diamantes`, todo `pagar_recompensa` | só compra (`pagamentos_store`) e administrador (`carteira_admin`) |
| PostgreSQL (produção) ≠ SQLite (bancada) | a trava `test_concluir_missoes_pela_api_nao_mexe_nos_diamantes` rodada sobre PG 16 local | passa: Farol, Prova, Feira, escolta e ato de saga não mexem nos Diamantes |
| Diamante antigo de missão | `app/wallet.py` | **o #561 deixou no saldo e no extrato os `recompensa:diamantes:*` pagos antes dele** |

## Causa-raiz

Causa mais provável, pela evidência do código (sem acesso ao banco de produção): o #561 fechou a fonte
(`pagar_recompensa`), mas os Diamantes que ela já tinha pago ficaram na conta. A conta da Sol jogou Prova e Feira em
25/12, antes do #561: dois lançamentos de +5 com o motivo "Recompensa de missão concluída". Eles continuam no saldo e
no extrato de Diamantes; sem compra depois, ficam no topo do extrato, e quem conclui a Prova e a Feira de novo vê ali
duas linhas de +5 de missão. A bancada usa conta nova, sem lançamento antigo, e por isso não vê nada.

Não li o detalhe do cartão 128 no Painel (esta sessão não tem a ferramenta de Artifact). Se o relato de 29/12 foi
numa conta criada depois do #561, esta causa não explica o caso e o cartão volta à mesa.

## Correção

- `app/wallet.py::estornar_diamantes_de_missao`: tira de cada conta o que `recompensa:diamantes:*` creditou (até o
  saldo atual, nunca negativo), com chave única por conta e origem `correcao`. Idempotente.
- `scripts/estornar_diamantes_128.py`: o administrador roda uma vez no servidor (como a concessão do
  `carteira_admin`). Nada roda sozinho na subida.

## Para a mesa

- Quem gastou esses Diamantes num cosmético fica com o cosmético; o estorno tira só o que sobrou no saldo.
- Rodar o script em produção é decisão do Erick (mexe no saldo de contas reais).

## Checkpoint

- [x] Diagnóstico (este documento).
- [ ] Teste do caso jogado (conta com Diamante antigo de missão; Prova e Feira não mexem; Runas e XP sobem).
- [ ] Estorno + script.
- [ ] pytest focado, ruff, catraca.
- [ ] PR draft e cartão 128 no Painel.
