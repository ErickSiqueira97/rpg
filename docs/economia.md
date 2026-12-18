# Economia, itens e raridades

Este documento descreve **só o que está implementado**. O plano das próximas etapas (mochila com instâncias, baú, loja por categorias, equipamentos novos, habilidades e cosméticos) fica fora daqui até ser entregue.

## Moedas

| Moeda | Dono | Para que serve | Como se ganha hoje |
| --- | --- | --- | --- |
| Runas | Personagem | Itens e serviços com efeito no jogo (loja da cidade, loja da missão, casa) | Missão concluída, pelo rank da missão: E 50, D 80, C 150, B 250, A 400, S 600 (ato de saga e noite em grupo: 1,5×; repetir o mesmo roteiro: metade, depois 10%), uma vez por missão. Tabela em `app/progressao.py` |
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

### Achados épicos e lendários (Fase 1e, 18/12)

- Chance de achado pela metade: rotina 0,5%, missão 1%, saga e grupo 2%, fim de saga ou de campanha 8% (rank A e S
  multiplicam por 1,5; o fim fica em 12%). A garantia passou de 40 para 80 conclusões sem achado.
- Lendário só no fim de saga ou de campanha, ou no rank S: no rank A, 1 em 10; no S, 1 em 6. O achado comum do rank A
  vira épico.
- Os freios do XP valem no sorteio: repetição (50%, depois 10%), herói acima da faixa (25%) e bônus de fim só na
  primeira conclusão do roteiro. Todos contam para a garantia.
- Recompensa fixa da história: os três lendários da Cicatriz passam a sair como épicos nas recompensas novas; o
  Ponteiro segue lendário e as Portas seguem míticas. Cada recompensa sai uma vez por herói (antes só não se repetia
  se o item ainda estava na mochila). Quem já tem o item fica com ele como está.
- Loja: nenhum lendário entre as ofertas. Cosméticos lendários por Diamantes são só visual e ficam como estão.

## Mochila e missões

- A missão guarda uma foto da mochila ao começar. Ao terminar, volta para a ficha **só a diferença** (itens que entraram ou saíram, espaços de equipamento trocados), uma única vez e numa transação.
- Duas missões abertas, ou uma compra na cidade durante uma missão, não se apagam mais.

## Mochila e baú (E2)

- A mochila guarda uma unidade por item. Itens empilháveis (poções, tônico, elixir) aparecem agrupados com quantidade; armas, escudos e itens especiais aparecem um por linha.
- **Baú da casa**: só para quem comprou a Casa. Guardar e retirar acontecem fora da missão, numa transação que lê a mochila atual do banco; nada some nem duplica, mesmo com pedidos simultâneos ou repetidos (chave do pedido). O baú **não vai para a missão**.
- **Usar** (só na missão): o motor aplica o efeito do item (dados do SRD 5.2 para as poções; veneno do tônico; elixir não acumula) e tira uma unidade. Poção com a vida cheia é recusada. Bloqueado com a missão encerrada, com o personagem derrotado ou enquanto a narração do turno está em andamento.
- **Descartar** (cidade e missão): remove da mochila com confirmação na tela. Item equipado precisa ser desequipado antes.
- **Compra durante a missão**: o mercador entrega e o personagem usa na hora (não fica cópia na mochila). Para guardar poções, compre na cidade.
- Capacidade da mochila e do baú: ainda sem limite (não balanceado); o código já respeita um limite se for definido.

## Loja e comerciantes (E3)

- Ofertas em `app/shop.py`: cada oferta liga um item do catálogo (ou um serviço, como a Casa) a preço e moeda definidos no servidor. O cliente só envia o id da oferta; preço, moeda, limite e espaço são validados aqui, e débito + entrega acontecem na mesma transação.
- Seções: Arsenal, Armaduras, Alquimia, Materiais, Conhecimento, Cosméticos, Relíquias e Especiais. A tela mostra só as seções que têm algo à venda (hoje: Arsenal, Alquimia e Especiais).
- **Loja do Porto (Porto de Véspera)**: as 11 armas do SRD 5.2 e o broquel pelo preço do SRD (1 Runa = 1 po), as poções, o tônico e o elixir, e a Casa (100). Os preços antigos foram mantidos. A frigideira do Cozinheiro de Batalha é arma de classe e não está à venda.
- **Casa só uma vez** (na cidade e no mercador da missão). Antes era possível comprar e pagar de novo.
- Cosméticos só por Diamantes, e Diamantes só para cosméticos: o catálogo de ofertas recusa qualquer combinação diferente.
- **Cosméticos da mesa de dados** (conta): 5 itens no catálogo, comprados em `POST /api/mesa/cosmeticos/comprar` por `gastar_diamantes`, com débito e posse (`account_cosmetics`) na mesma transação. Só visual; detalhes em `docs/mesa-de-dados.md`.
- Comerciantes por região: a estrutura `COMERCIANTES` aceita mercadores com ofertas próprias; hoje só existe o do Porto. `GET /api/lojas/{id}` mostra a vitrine.
- Ainda não há restrição de proficiência para **equipar** armas compradas (vem na etapa de equipamentos).

## Migração

- Ao subir, o servidor cria `wallets` e `wallet_transactions` e move as Runas que estavam na mochila de cada ficha para a carteira (uma transação "migração" por ficha). Rodar de novo não migra outra vez.
- Missões abertas antes da migração: compras feitas dentro delas antes da atualização não são refeitas na carteira.
- Testado em cópia do banco local (7 fichas, saldos variados, uma ficha sem mochila): todos os saldos e itens conferem; reabrir não duplica.

## Testes

`tests/test_economia.py`, `tests/test_mochila_ca.py` e `tests/test_cidade.py`.
