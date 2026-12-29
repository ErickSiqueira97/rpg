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
- `python -m app.carteira_admin estornar-missao`: o administrador roda uma vez no servidor (como a concessão).
  Nada roda sozinho na subida. Uma 2ª rodada não faz nada (a 1ª deixa os estornos como marca).
- Divergência do plano: o `carteira_admin` abria só o SQLite (`database_path`), e produção é PostgreSQL desde
  17/12; agora abre `DATABASE_URL` quando existe. Vale também para a concessão de Diamantes.

## Para a mesa

- Quem gastou esses Diamantes num cosmético fica com o cosmético; o estorno tira só o que sobrou no saldo.
- Rodar o script em produção é decisão do Erick (mexe no saldo de contas reais).

## Checkpoint

- [x] Diagnóstico (este documento).
- [x] Teste do caso jogado (`test_caso_jogado_conta_com_diamante_antigo_de_missao`): conta com 7 comprados e +5/+5
  antigos de Prova e Feira joga Farol, Prova e Feira; Diamantes fixos em 17, Runas e XP sobem; o estorno deixa 7.
- [x] Estorno (`test_estorno_tira_so_o_diamante_de_missao_uma_vez`: só o de missão, até o saldo, uma vez).
- [x] Os dois testes novos e a trava antiga também passaram sobre PostgreSQL 16 local (teste descartável, fora do commit).
- [x] pytest focado (7 arquivos da carteira/Loja/estorno): 56 passaram, 1 pulado (PG da migração); ruff limpo;
  catraca exit 0.
- [x] PR draft #718 (sem merge).
- [ ] Cartão 128 no Painel: sessão sem ferramenta de Artifact; nota sugerida no relato final.
