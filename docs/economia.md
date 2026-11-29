# Economia, itens e raridades

Este documento descreve **só o que está implementado**. O plano das próximas etapas (mochila com instâncias, baú, loja por categorias, equipamentos novos, habilidades e cosméticos) fica fora daqui até ser entregue.

## Moedas

| Moeda | Dono | Para que serve | Como se ganha hoje |
| --- | --- | --- | --- |
| Runas | Personagem | Itens e serviços com efeito no jogo (loja da cidade, loja da missão, casa) | Missão concluída: 50 Runas (saga: 80), uma vez por missão |
| Diamantes | Conta | **Só cosméticos.** Nunca compram poder, atributos, vantagem de combate ou progresso | Concessão manual de administrador (`python -m app.carteira_admin conceder ...`). Não há pagamento |

- O saldo mora na tabela `wallets` (nunca negativo, garantido por `CHECK`).
- Cada movimento fica em `wallet_transactions`: id único, valor, saldo depois, motivo, origem (`source_type`/`source_id`), data e **chave de idempotência única**. A mesma chave nunca aplica duas vezes (clique repetido, requisição reenviada, recompensa paga de novo).
- Compras debitam e entregam **na mesma transação** (`spend_runas_on_satchel` na cidade, `spend_runas_in_saga` na missão). Se faltar saldo, nada muda.
- O cliente nunca envia saldo, preço nem valor: só o id do item e uma chave.
- O número `runas` dentro do mundo da missão é só exibição; o narrador e a IA não alteram Runas (campo protegido).
- `GET /api/carteira?personagemId=...` mostra saldo e histórico de Runas da ficha e de Diamantes da conta.

## Itens e raridades

- Catálogo em `app/items.py`, com **ids permanentes**. As armas do SRD, o broquel e as poções foram migrados com os mesmos ids, nomes e efeitos.
- Seis raridades: Comum, Incomum, Raro, Épico, Lendário e Mítico. **Raridade não multiplica poder**: o catálogo recusa qualquer campo mecânico que o motor não aplica (inclusive multiplicador de raridade).
- Categorias previstas: arma, armadura, escudo, acessório, consumível, material, livro/pergaminho, cosmético, especial/de missão. Hoje só têm itens: arma, escudo, consumível e especial.
- Itens da mochila sem cadastro (ex.: lembranças narrativas) aparecem como "especial, sem efeito mecânico", sem perder o nome.
- `GET /api/itens` devolve raridades, categorias e itens.

## Mochila e missões

- A missão guarda uma foto da mochila ao começar. Ao terminar, volta para a ficha **só a diferença** (itens que entraram ou saíram, espaços de equipamento trocados), uma única vez e numa transação.
- Duas missões abertas, ou uma compra na cidade durante uma missão, não se apagam mais.

## Migração

- Ao subir, o servidor cria `wallets` e `wallet_transactions` e move as Runas que estavam na mochila de cada ficha para a carteira (uma transação "migração" por ficha). Rodar de novo não migra outra vez.
- Missões abertas antes da migração: compras feitas dentro delas antes da atualização não são refeitas na carteira.
- Testado em cópia do banco local (7 fichas, saldos variados, uma ficha sem mochila): todos os saldos e itens conferem; reabrir não duplica.

## Testes

`tests/test_economia.py`, `tests/test_mochila_ca.py` e `tests/test_cidade.py`.
