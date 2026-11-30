# Cosméticos

Os cosméticos enfeitam **o jogador**, não o personagem: sem skins de herói (a essência é você ser quem quiser, e skins esbarram em direitos autorais e em combinações infinitas). Tudo é só visual e se compra com Diamantes na aba **Visuais** da Loja.

## Espaços

| Espaço | Onde aparece | Grátis | Premium |
| --- | --- | --- | --- |
| Tabuleiro | Superfície da mesa de dados (CSS em `static/mesa/mesa.css`, `data-tabuleiro`) | Pedra Rúnica | Feltro da Taverna, Convés do Corvo-Marinho, Observatório Estelar, Altar de Obsidiana, Carta Gravada |
| Dados | Aparência dos dados 3D (`static/mesa/temas.js`) | Pedra Rúnica | Cristal Arcano, Chamas Eternas, Obsidiana Real, Osso Entalhado, Coral; Farol de Véspera (exclusivo do Pacote Inicial) |
| Animação | Lance dos dados | Lance, Lance rápido | Lance Arcano |
| Efeito ao parar | Quando os dados param | Pulso, Sem efeito | Aura Dourada |
| Moldura da carta | Carta de retrato (`static/retrato.js`, `MOLDURAS`) | Pergaminho | Carvalho, Maré, Estelar, Ouro Negro |
| Selo de pronto | Lacre que os outros veem quando você marca pronto na campanha (`static/cosmeticos.js`) | Lacre de Cera | Caneca, Âncora, Runa, Ouro |
| Marcador no mapa | O "Você está aqui" nas cartas (`static/cosmeticos.js` + `static/mapa.js`) | Anel Carmim | Navio, Estrela, Chama, Caneca |

Na campanha em grupo, cada rolagem usa o tabuleiro, os dados, a animação e o efeito **de quem rolou**, e cada jogador mostra o próprio lacre.

## Conjuntos

Peças do mesmo tema com **20% de desconto sobre o que ainda falta** na coleção (`CONJUNTOS_COSMETICOS` em `app/items.py`). Um débito só e todas as peças na mesma transação (`Store.buy_cosmetic_bundle`); repetir não cobra de novo.

| Conjunto | Peças |
| --- | --- |
| Taverna | Feltro da Taverna, Dados de Osso, Moldura de Carvalho, Lacre da Caneca, Marcador Caneca |
| Corvo-Marinho | Convés, Dados de Coral, Moldura da Maré, Lacre da Âncora, Marcador Navio |
| Estelar | Observatório, Dados de Cristal Arcano, Moldura Estelar, Lacre da Runa, Marcador Estrela |
| Obsidiana | Altar de Obsidiana, Dados de Obsidiana Real, Moldura de Ouro Negro, Lacre de Ouro, Marcador Chama |

## Regras

- O catálogo recusa cosmético com efeito mecânico, sem preço (exceto os exclusivos) ou com visual igual a um grátis.
- Cada visual do catálogo precisa existir no navegador (o teste confere em `temas.js`, `mesa.css`, `retrato.js` e `cosmeticos.js`).
- Comprar e equipar passam pelo servidor: `POST /api/mesa/cosmeticos/comprar`, `/api/mesa/conjuntos/comprar` e `/api/mesa/cosmeticos/equipar`.
