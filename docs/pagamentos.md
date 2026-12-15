# Pagamentos: compra de Diamantes

As decisões estão na auditoria: https://claude.ai/artifact/XNZ9ZKYZ5w1DifHv5WwBtn

| Passo | O que é | Estado |
| --- | --- | --- |
| 1 | Segurança das contas | **pronto** |
| 2 | Base, sem gateway real | **pronto** |
| 3 | Pix pelo Mercado Pago (Orders API) | **pronto**, em produção |
| 4 | Estornos: reembolso, chargeback e MED, com dívida e bloqueio | **pronto** |
| 5 | Cartão à vista (Card Payment Brick) | **código pronto**; falta o teste no sandbox com cartões de teste |
| 6 | Homologação e piloto | a fazer |
| 7 | Painel administrativo web | em parte: aba Pagamentos (revisão, estornos, dívidas e estorno à mão) |

Até o passo 3, **as compras ficam desligadas** (`PAGAMENTOS_GATEWAY=desligado`, o padrão). As rotas respondem 503, e a Loja diz que a compra ainda não abriu.

## Passo 1: segurança das contas

- **Sessão expira:** `SESSION_TTL_DAYS`, padrão 30 dias, contados a partir do login.
- **Sair encerra no servidor.** `POST /api/sair` invalida o token atual, e `POST /api/sair-de-todas` invalida todos os tokens da conta.
- **Limite de tentativas de login** (`app/seguranca.py`):
  - 8 falhas por usuário em 15 minutos bloqueiam aquele usuário por 15 minutos;
  - 30 falhas por IP também bloqueiam.
- **E-mail e maioridade** são pedidos só na **primeira compra** e ficam na conta (`users.email` e `users.maioridade_em`).

## Passo 2: a base

### Carteira (a mesma de sempre)

O crédito da compra passa pelo único caminho de saldo (`Store._wallet_apply`), com:
- `source_type = 'compra'`;
- `source_id = <id do pedido>`;
- chave única `compra:<pedido>:credito`.

Não existe carteira nova.

### Tabelas (migração `pagamentos_v1`, aditiva)

| Tabela | Para quê |
| --- | --- |
| `payment_orders` | Um pedido por tentativa. Guarda uma cópia congelada do pacote (id, versão, Diamantes, preço em centavos), o método, o estado, a conta que recebeu (`merchant_account`), os ids no gateway, os dados do Pix e o crédito gerado (`credit_tx_id UNIQUE`). |
| `payment_status_history` | Cada mudança de estado, com a origem (criação, aviso do gateway, reconciliação, consulta, admin) e a resposta do gateway. |
| `payment_webhook_events` + `payment_event_results` | Cada aviso recebido (reenvio do mesmo `request_id` não duplica) e o resultado do processamento. |
| `payment_reversals` | Estornos. Usada a partir do passo 4. |

**Gatilhos:** `wallet_transactions` e as tabelas de histórico, avisos, resultados e estornos **não aceitam UPDATE nem DELETE**, e pedidos não podem ser apagados. Para corrigir algo, lança-se um movimento novo.

**Dinheiro:** sempre em centavos inteiros (`*_cents`). Diamantes também são inteiros.

### Pacotes (decisão 5)

Ficam em `app/pagamentos.py::PACOTES`. Mudar um pacote é subir a versão dele.

| Pacote | Diamantes | Preço |
| --- | --- | --- |
| Punhado | 100 | R$ 4,90 |
| Bolsa | 250 | R$ 11,90 |
| Baú | 550 | R$ 24,90 |
| Tesouro | 1.200 | R$ 49,90 |

Taxas (decisão 2): o Pix e o cartão à vista não têm acréscimo (`fee_cents = 0`). `fee_estimate_cents` serve só para os relatórios. No parcelado, os juros são do comprador e cobrados pelo gateway.

### Pro e Pacote Inicial (decisão 8, primeira versão)

Os dois entram como produtos do mesmo pedido (`PACOTES`, com `tipo`), pagos no Pix pelo mesmo fluxo. A aprovação entrega tudo numa transação só (`payment_transition`, com `entrega(pacote)`).

| Produto | Preço | Entrega |
| --- | --- | --- |
| Pro · 30 dias (`pro30`) | R$ 29,70 | 300 Diamantes, `users.pro_ate` + 30 dias (renovar antes de vencer soma), plano pago enquanto valer: turnos sem teto (`PAID_TURNS_PER_DAY`, 0 = sem teto). O narrador é o mesmo de todos os planos |
| Pacote Inicial (`inicial`) | R$ 9,90 | 200 Diamantes e os **Dados do Farol de Véspera** (`mesa_farol_vespera`), uma vez por conta |

- **Sem renovação automática:** o Pro vence sozinho e o plano volta ao de antes; os Diamantes ficam. O topo mostra "Pro até dd/mm" e, a 3 dias do fim, "renove na Loja". A renovação automática vem com o cartão (passo 5).
- **Exclusivo:** `mesa_farol_vespera` tem `exclusivo: pacote_inicial` e nenhum preço em Diamantes: `gastar_diamantes` recusa, e a vitrine da mesa só o mostra para quem tem.
- **Uma vez por conta:** pedido novo do Pacote Inicial com outro aprovado ou em aberto responde 409 (`ja_comprado`).
- Migração `pagamentos_v2` (aditiva): `users.pro_ate`.

### Limites (decisão 5)

| Limite | Variável | Padrão |
| --- | --- | --- |
| Valor por conta por dia | `PAGAMENTO_LIMITE_DIARIO_CENTS` | R$ 200 |
| Idade mínima da conta para usar cartão | `PAGAMENTO_CARTAO_IDADE_MIN_DIAS` | 3 dias |
| Prazo do Pix | `PIX_PRAZO_MINUTOS` | 30 minutos |

### Estados e transições

| De | Pode ir para |
| --- | --- |
| aguardando | processando, aprovado, recusado, cancelado, expirado, revisão |
| processando | aprovado, recusado, cancelado, expirado, revisão |
| aprovado | reembolsado, em contestação, revisão |
| em contestação | aprovado, reembolsado, revisão |
| revisão | aprovado, recusado, cancelado, reembolsado |
| recusado, cancelado, expirado, reembolsado | (finais) |

Qualquer outra transição é registrada no histórico como "ignorada". É assim que avisos fora de ordem são tratados.

### Fluxo

1. `POST /api/diamantes/pedidos` recebe `{pacote, metodo, chave, email?, maioridade?}`. O navegador manda só isso; **preço e quantidade vêm do servidor**. A mesma `chave` devolve o mesmo pedido, então um clique repetido nunca gera duas cobranças.
2. O gateway é chamado **fora** da transação do banco, com o id do pedido como chave de idempotência.
3. `confirmar_pedido` é a **única** função que aplica um estado. É usada pelo aviso, pela reconciliação, pela consulta da tela e (no futuro) pelo admin. Ela só credita se:
   - o gateway disser "aprovado";
   - o **valor pago for igual ao total**;
   - a referência for deste pedido.

   Se algo não bater, o pedido vai para **revisão**, sem crédito. Estado, histórico, crédito e vínculo gravam numa transação só.
4. `processar_aviso` guarda o aviso, recusa assinatura inválida e **consulta o gateway** antes de aplicar. O corpo do aviso nunca é a prova do pagamento.
5. **Reconciliação** a cada 3 minutos (tarefa do app) para os pedidos abertos:
   - consulta o gateway;
   - marca como expirado o Pix vencido;
   - cancela o pedido que nunca chegou ao gateway.

   Isso cobre aviso perdido e jogador que fechou o navegador.
6. A tela consulta `GET /api/diamantes/pedidos/{id}`. No máximo a cada 10 segundos isso também consulta o gateway.

Reembolso e contestação seguem o passo 4, abaixo.

## Passo 4: estornos, dívida e bloqueio

Quando o gateway informa `reembolsado` ou `em_contestacao` (chargeback no cartão, MED no Pix), `confirmar_pedido` muda o estado e, **na mesma transação** (`_estornar` em `app/pagamentos_store.py`):

1. tira da conta os Diamantes do pedido, até o saldo (`compra:<pedido>:estorno:<n>`, `source_type = estorno`);
2. o que o saldo não cobre vira **dívida** em `diamond_debts` (só inclusões; a dívida é a soma);
3. tira os dias de Pro do pacote e o cosmético do Pacote Inicial;
4. grava o estorno em `payment_reversals` (tipo, valor, Diamantes tirados, dívida criada).

Só estorna pedido que creditou, e uma vez por ciclo: aviso repetido, ou `em_contestacao` seguido de `reembolsado`, não tira de novo.

- **Bloqueio:** com dívida, a conta não cria pedido (`403 divida`) nem gasta Diamantes (`403 divida` nas compras da coleção). A aba Diamantes mostra o valor e desliga os botões.
- **Quitação:** todo crédito de Diamantes (recompensa de missão, concessão do admin) abate a dívida antes de ficar no saldo (`_wallet_apply` → `_quitar_divida`).
- **Contestação ganha** (`em_contestacao` → `aprovado`): cancela a dívida que o estorno criou e devolve o que foi tirado, inclusive o que já tinha sido pago com Diamantes ganhos; o Pro e o cosmético voltam (`payment_reversal_undos`).
- **Estorno à mão:** painel ADM, aba Pagamentos (`POST /api/admin/pagamentos/{id}/estornar`, com motivo). Passa pela mesma função e fica no histórico do pedido com o nome do admin.

### Gateway

`app/gateway_pagamento.py` define o contrato (`criar` e `consultar`, com estados normalizados) e o `GatewayFalso`, usado nos testes e com `PAGAMENTOS_GATEWAY=falso`. O cliente do Mercado Pago (passo 3) implementa o mesmo contrato.

Trocar a conta (CPF agora, MEI depois) é só trocar as credenciais nas variáveis. Cada pedido guarda a conta em que foi pago (`MP_CONTA`).

### Variáveis de ambiente (passo 3 em diante)

- `PAGAMENTOS_GATEWAY=mercadopago`
- `MP_ACCESS_TOKEN` (segredo; nunca sai em log)
- `MP_PUBLIC_KEY`
- `MP_WEBHOOK_SECRET` (segredo)
- `MP_CONTA`

**Use só credenciais de teste até o piloto.**

## Passo 3: Pix pelo Mercado Pago

- **Cliente:** `app/gateway_mercadopago.py` (`GatewayMercadoPago`), no mesmo contrato do gateway falso.
  - `POST /v1/orders` com `X-Idempotency-Key` = id do pedido, `type: online`, `processing_mode: automatic`, valores em string ("4.90") e o Pix com `expiration_time` `PT30M`.
  - A referência externa é o id do pedido sem hífens (o Mercado Pago aceita só letras e números).
  - Estados: `processed/accredited` → aprovado; `action_required` e `created` → aguardando; `canceled|failed/expired` → expirado; `failed` → recusado; `refunded` → reembolsado; `charged_back` → em contestação. Processada sem `accredited` não credita.
  - O crédito exige `total_paid_amount` igual ao total; senão o pedido vai para revisão.
  - O token nunca vai para log; erro da API vira 503 para o jogador, sem cobrança.
- **Aviso:** `POST /api/diamantes/aviso` (configure esta URL no painel do Mercado Pago, tópico **Order**).
  - Assinatura: HMAC-SHA256 de `id:<data.id em minúsculas>;request-id:<x-request-id>;ts:<ts>;` com `MP_WEBHOOK_SECRET`, comparada com o `v1` do `x-signature`. Assinatura errada responde 401 e não aplica nada.
  - Mesmo assinado, o aviso é só um gatilho: o estado vale pela consulta `GET /v1/orders/{id}`.
- **Tela:** aba **Diamantes** da Loja (`static/diamantes.js`): pacotes, e-mail e maioridade na primeira compra, QR Code e copia e cola, prazo correndo e consulta a cada 5 s até confirmar.
- **Para testar no sandbox:** `PAGAMENTOS_GATEWAY=mercadopago`, `MP_ACCESS_TOKEN` e `MP_WEBHOOK_SECRET` **de teste**, e `MP_SANDBOX_APROVAR=1` (o pagador vai como "APRO" e o Mercado Pago aprova o Pix sozinho). Nunca ligue `MP_SANDBOX_APROVAR` com credenciais de produção.

## Passo 5: cartão de crédito à vista

- **Tela:** na aba **Diamantes**, depois do e-mail e da maioridade, o jogador escolhe **Pix** ou **Cartão de crédito (à vista)**.
  O cartão abre o **Card Payment Brick**, o formulário do próprio Mercado Pago (`https://sdk.mercadopago.com/js/v2`,
  carregado só quando o jogador escolhe cartão). O número, a validade e o CVV vão direto para o Mercado Pago.
  O nosso servidor recebe só um **token de uso único**, a bandeira e o CPF do titular, e não grava nenhum deles.
- **Servidor:** `limpar_cartao` (`app/pagamentos.py`) confere o token, a bandeira, o tipo (crédito ou débito) e as
  parcelas. `GatewayMercadoPago._criar_cartao` cria a ordem com `payment_method` = bandeira, tipo, token e 1 parcela,
  com a mesma `X-Idempotency-Key` = id do pedido. O preço vem sempre do pacote, nunca do navegador.
- **Resultados:**
  - aprovado na hora (`processed/accredited`): credita na mesma resposta;
  - recusado (HTTP 402, com ou sem ordem): o pedido fecha como `recusado`, nada é cobrado, e a tela oferece
    "Tentar de novo", que cria outro pedido;
  - em análise (`processing`): a tela consulta a cada 5 s, e o aviso ou a reconciliação creditam quando aprovar.
- **Só à vista por enquanto.** Com parcelas, o comprador pagaria juros e o valor pago não bateria com o total do pedido,
  que iria para revisão manual. Parcelar fica para depois do passo 4.
- **Antifraude:** cartão só para contas com `PAGAMENTO_CARTAO_IDADE_MIN_DIAS` (padrão 3) dias ou mais. A tela mostra o
  cartão desabilitado, com o motivo, para contas novas.
- **Variáveis:** além das do Pix, o cartão precisa de `MP_PUBLIC_KEY`. Sem ela, a opção de cartão nem aparece.
- **Preview local:** com `PAGAMENTOS_GATEWAY=falso`, o formulário vira dois botões ("Simular cartão aprovado" e
  "Simular cartão recusado"), sem cartão de verdade.
- **Sandbox:** use as credenciais de teste e um cartão de teste do Mercado Pago (ex.: Visa 4235 6477 2802 5682,
  CVV 123, validade 11/30, CPF 12345678909). O **nome do titular** decide o resultado: `APRO` aprova, `OTHE` recusa e
  `CONT` deixa pendente.

Roteiro passo a passo do cartão de teste, do pagamento real pequeno e do piloto: `docs/pagamentos-roteiros.md`.

## Testes

`tests/test_pagamentos_cartao.py` simula o cartão: aprovado na hora, recusado com e sem ordem, em análise, dados inválidos, conta nova e o token fora do banco.

`tests/test_pagamentos_mercadopago.py` simula a API do Mercado Pago (corpo da ordem, idempotência, estados, assinatura, valor divergente, rede fora).

`tests/test_pagamentos.py` cobre:
- a segurança das contas;
- os 15 casos da auditoria com o gateway falso;
- imutabilidade, valor divergente, limite diário e isolamento entre jogadores.

`tests/test_pagamentos_estorno.py` cobre o passo 4: aprovado, gasto, estornado, dívida, bloqueio e quitado; saldo que cobre; contestação ganha e perdida; Pro e cosmético; pedido sem crédito; dívida imutável; o painel ADM.
