# Pagamentos: roteiro do cartão de teste e do piloto com dinheiro de verdade

Roteiro passo a passo para a Sasa rodar com as próprias credenciais do Mercado Pago (plano de 15/12, segunda
rodada, item 6). O código do Pix e do cartão à vista já está pronto (`docs/pagamentos.md`, passos 3 a 5); falta
testar o cartão no sandbox com o CSP bloqueando e depois fazer um pagamento real pequeno.

Nenhum segredo (token, chave, assinatura, senha) vai para o chat ou para o repositório. Tudo entra nas variáveis
do ambiente no Easypanel. O CSP fica ligado o tempo todo (`RPG_CSP_BLOQUEAR=1`).

Ordem:

1. **Parte A:** cartão de teste no staging, com credenciais de teste.
2. **Parte B:** um pagamento real pequeno no staging, com credenciais de produção, a medição de qualidade do
   Mercado Pago e o estorno dessa compra.
3. **Parte C:** piloto de 7 dias em produção, por convite.

## Parte A: cartão de teste no sandbox

Passa quando as três respostas do cartão (aprovado, recusado e pendente) dão o resultado certo e o navegador não
bloqueia nada do Mercado Pago.

### Preparação

1. No painel do Mercado Pago, em **Suas integrações**, abra a aplicação e copie as **credenciais de teste**: a
   Public Key e o Access Token.
2. Em **Webhooks**, no modo de teste, cadastre `https://<staging>/api/diamantes/aviso` com o tópico **Order** e
   copie a assinatura secreta.
3. No ambiente de staging, defina:

   | Variável | Valor |
   |---|---|
   | `PAGAMENTOS_GATEWAY` | `mercadopago` |
   | `MP_ACCESS_TOKEN`, `MP_PUBLIC_KEY`, `MP_WEBHOOK_SECRET` | os três **de teste** |
   | `MP_CONTA` | `teste` |
   | `RPG_CSP_BLOQUEAR` | `1` |
   | `MP_SANDBOX_APROVAR` | não definir (só serve para o Pix) |

4. Faça o deploy e confira o cabeçalho:

       curl -sI https://<staging>/ | grep -i content-security

   Tem que aparecer `content-security-policy:`, **sem** `report-only`.
5. Use uma conta de jogador com 3 dias ou mais: o cartão fica desligado para conta nova
   (`PAGAMENTO_CARTAO_IDADE_MIN_DIAS`, padrão 3).

### Teste no navegador (computador, aba anônima, Console do DevTools aberto)

6. Abra **Loja > Diamantes**, escolha o **Punhado** (100 Diamantes, R$ 4,90), preencha um e-mail de teste e a
   maioridade e escolha **Cartão de crédito (à vista)**.
7. O formulário do cartão tem que aparecer com estilo (campos alinhados, bandeira no lugar), e o Console não pode
   mostrar nenhuma linha "Refused to…" nem "violates the following Content Security Policy directive". Se aparecer,
   anote a diretiva (por exemplo `connect-src`) e a origem bloqueada e me mande: eu libero só essa origem em
   `app/cabecalhos.py`. O CSP não é desligado.
8. Use o cartão de teste: Visa 4235 6477 2802 5682, CVV 123, validade 11/30, CPF 12345678909. Antes, confira na
   [página oficial de cartões de teste](https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/integration-test/cards)
   se o número continua valendo. O **nome do titular** decide o resultado:

| Caso | Nome do titular | O que tem que acontecer |
|---|---|---|
| Aprovado | `APRO` | Os Diamantes entram na hora, o saldo sobe exatamente 100 e o pedido aparece aprovado no painel ADM, aba Pagamentos |
| Recusado | `OTHE` | A tela mostra a recusa e "Tentar de novo"; nada é creditado e o pedido fica recusado |
| Pendente | `CONT` | A tela mostra "em análise" e consulta a cada 5 s; nada é creditado enquanto estiver pendente, nem pela reconciliação de 3 em 3 minutos |
| Clique duplo | `APRO` | Dois cliques rápidos em Pagar criam um pedido só e uma cobrança só |
| Conta nova | qualquer | Com conta de menos de 3 dias, o cartão aparece desligado, com o motivo |
| Celular | `APRO` | No celular (ou com a tela em 375 px) o formulário cabe e funciona |

### Conferência

9. No painel do Mercado Pago (modo de teste), cada ordem tem o valor do pacote e a referência igual ao id do
   pedido sem hífens.
10. Nos logs do staging, nenhum relatório novo em `/api/csp-relatorio` durante o teste.
11. Me mande o resultado de cada linha da tabela.

## Parte B: um pagamento real pequeno (homologação)

Uma compra de verdade do pacote mais barato (Punhado, R$ 4,90), no staging, com as credenciais de produção. Ela
serve para a medição de qualidade do Mercado Pago e é estornada no fim. Custo máximo: as tarifas do Mercado Pago
sobre R$ 4,90.

1. Confira que os termos de uso e a política de reembolso dos Diamantes estão publicados e que a tela de compra
   leva até eles.
2. Em **Webhooks**, no modo de **produção**, cadastre `https://<staging>/api/diamantes/aviso` com o tópico
   **Order** e guarde a assinatura secreta de produção (é diferente da de teste).
3. No staging, troque as três credenciais pelas de **produção**, com `MP_CONTA` igual ao nome da conta (CPF agora,
   MEI depois). Deixe `RPG_CSP_BLOQUEAR=1`. Confira que `MP_SANDBOX_APROVAR` **não** está definido.
4. Com um cartão seu, compre o Punhado à vista. Os Diamantes têm que entrar e o pedido aparecer aprovado no
   painel ADM.
5. Repita com o Pix (também o Punhado), para conferir o aviso do Pix em produção.
6. No painel do Mercado Pago, abra **Qualidade da integração** e rode a medição com o id do pagamento do cartão.
   Me mande o que ela apontar como obrigatório ou recomendado: eu transformo cada item num PR pequeno e não mudo
   nada do pagamento sem o seu ok.
7. Estorne as duas compras pelo painel ADM, aba Pagamentos (estorno à mão, com motivo). Os Diamantes têm que sair
   da conta e o reembolso aparecer no painel do Mercado Pago.
8. Volte o staging para as credenciais de teste.

A homologação fecha quando a medição não aponta mais nada obrigatório e os dois estornos funcionaram.

## Parte C: piloto em produção (7 dias, por convite)

O jogo não tem trava por lista de jogadores: o piloto é por convite, e os limites de compra continuam valendo
(`PAGAMENTO_LIMITE_DIARIO_CENTS`, R$ 200 por conta por dia).

- [ ] Em produção, defina as credenciais de produção, a assinatura de produção e `RPG_CSP_BLOQUEAR=1`. Faça o
      deploy e confira o cabeçalho como na Parte A.
- [ ] Convide de 5 a 10 jogadores de confiança e peça que cada um compre o Punhado, uns no Pix e outros no cartão,
      no celular e no computador.
- [ ] Todo dia, no painel ADM, aba Pagamentos: nenhum pedido em revisão sem explicação, nenhum aberto há mais de
      1 hora.
- [ ] Todo dia, compare o extrato do Mercado Pago com o painel: a soma dos aprovados igual à soma dos creditados,
      sem pagamento sem crédito e sem crédito sem pagamento.
- [ ] Todo dia, olhe os logs: relatórios do CSP e erros 503 da compra.
- [ ] Faça um reembolso de verdade pelo painel do Mercado Pago (não pelo ADM) e confira que o aviso chega e o
      estorno automático tira os Diamantes.
- [ ] No fim dos 7 dias, me mande os números (compras, recusas, revisões, estornos).

Critério para abrir para todos: nenhuma diferença entre o extrato e os créditos, nenhum crédito em dobro e nenhum
relatório do CSP vindo da compra.

## Se algo der errado

| Problema | O que fazer | O que continua funcionando |
|---|---|---|
| Só o cartão falha | Tire `MP_PUBLIC_KEY` e faça o deploy: a opção de cartão some | O Pix, os avisos e a reconciliação |
| O CSP bloqueia algo da compra | Me mande a diretiva e a origem do Console; eu libero só aquela origem. Até lá, `RPG_CSP_BLOQUEAR=0` volta a só relatar | A compra inteira |
| Crédito errado ou cobrança em dobro | `PAGAMENTOS_GATEWAY=desligado`: as rotas respondem 503 e a Loja diz que a compra não abriu | O jogo. A reconciliação para enquanto estiver desligado, então religue assim que der para fechar os pedidos abertos |

Em todos os casos, o painel ADM continua mostrando os pedidos, e o estorno à mão continua disponível.

Fontes: `docs/pagamentos.md` (passos 3 a 5, variáveis), `app/cabecalhos.py` (CSP), e as páginas oficiais de
[cartões de teste](https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/integration-test/cards) e
[qualidade da integração](https://www.mercadopago.com.br/developers/pt/docs/homologator/integration-quality).
