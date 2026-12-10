# Base de referências: grandes obras → ideias originais

Material de **inspiração interna** para planejar sagas, campanhas em grupo, itens, habilidades e magias. Nada daqui vai para o jogo como está: cada ideia passa pelo filtro abaixo e ganha nomes, lugares e regras do Multiverso.

## O que tem aqui

| Arquivo | Conteúdo | Origem |
| --- | --- | --- |
| `obras.json` | 278 obras populares: 122 animes, 78 filmes, 71 jogos, 7 séries de livros (título, ano, gêneros, popularidade) | AniList (animes, por popularidade) e Wikidata (filmes, jogos e livros, por número de idiomas na Wikipédia) |
| `arcos-anime.json` | 38 grandes arcos de 28 obras | Curadoria |
| `arcos-livros-filmes.json` | 19 arcos de 17 obras (livros, cinema, campanhas de mesa) | Curadoria |
| `arcos-jogos.json` | 18 arcos de 18 jogos | Curadoria |
| `arquetipos.json` | 12 sistemas de poder, 15 magias, 10 habilidades, 12 itens, com nome original e regra no motor | Curadoria |
| `mapeamento.json` | Status de cada arco (jogável, parcial, sem uso, sistema) e o roteiro onde foi usado, triagem das 278 obras e das de curadoria, peças planejadas com universo, personagens, itens e criaturas, e a distribuição por rank "hoje x alvo". Só planejamento: o motor não lê | Fase 1 do mapeamento (conferido pelo `tests/test_mapeamento_referencias.py`) |

A lista de popularidade é bruta (os filmes trazem muitos clássicos infantis, e os jogos, títulos sem história). Os arcos e os arquétipos vêm de uma curadoria das obras com narrativa que rende RPG, incluindo grandes obras que não estavam no topo das listas (Cavaleiros do Zodíaco, Dragon Ball, Berserk, Yu Yu Hakusho, Fate, The Witcher, Elden Ring, Avatar).

**Cada arco tem:**

| Campo | O que diz |
| --- | --- |
| `obra`, `arco` | Só como referência interna |
| `esqueleto` | A estrutura do arco, sem nomes nem cenas |
| `tropos` | As ideias que se repetem em várias obras |
| `formato` | `solo`, `saga` ou `grupo`, o que melhor encaixa no jogo |
| `gancho` | A adaptação original para o Multiverso (nomes e lugares nossos) |

## Regras de inspiração (leia antes de usar)

1. **Pegue o esqueleto e os tropos, nunca a superfície.** Estrutura, tema e tipo de conflito são livres. Nomes, personagens, visuais, golpes com nome, frases e sequências marcantes têm dono.
2. **Teste do disfarce:** se um fã descreve a sua história em uma frase e qualquer um diz "é a saga X", mude mais. "Lembra um pouco X" está certo.
3. **Misture pelo menos duas fontes** em cada arco, e amarre tudo à lore do Multiverso (Véspera, o Relento, Metrônomo, Aquarela, Cinzário, o Poço do Avesso).
4. **Nada de nome de obra no jogo nem no marketing.** É marca registrada, e o jogo é comercial.
5. **Termos proibidos** em qualquer texto do jogo. O validador de histórias deve recusar, como segunda barreira:
   - Bleach: Arrancar, Espada, Hueco Mundo, Bankai, Zanpakutō, Shinigami;
   - Hunter x Hunter: Nen, Meruem, Trupe Fantasma;
   - Naruto: chakra, Sharingan, Akatsuki, Hokage, jutsu;
   - Dragon Ball: Kamehameha, Saiyajin, Super Saiyajin, Esferas do Dragão;
   - One Piece: Haki, Akuma no Mi;
   - Cavaleiros do Zodíaco: Cosmo, Santuário;
   - Tolkien: Anel Único, hobbit, Mordor, Gandalf;
   - Percy Jackson: Meio-Sangue;
   - Harry Potter: Hogwarts, Horcrux;
   - Star Wars: Jedi, Sith;
   - Elden Ring: Tarnished;
   - Pokémon (o nome).

(Não é parecer jurídico. Na dúvida sobre uma ideia específica, vale perguntar a um advogado antes de publicar.)

## Como usar no planejamento

1. Escolha um **gancho** de `arcos-*.json`.
2. Preencha o **modelo de história** de `docs/plano.md`, usando o esqueleto como roteiro das cenas.
3. Para recompensas e poderes, puxe de `arquetipos.json`: cada entrada já tem um nome nosso e uma regra que conversa com o motor (Fôlego/PE, rolagem, vencer sem lutar, ECHO).
4. Passe pelo ensaio automático (Etapa 3 do plano) antes de publicar.

## Por onde começar (sugestão)

Os arcos que mais aproveitam o que o jogo já tem:

| Gancho | Por quê |
| --- | --- |
| A Grande Contenção (grupo) | Os mortos das histórias dos jogadores voltam pela memória ECHO; nenhum outro jogo faz isso. |
| A Colmeia de Sal (saga) | NPCs com segredo, vencer sem lutar e uma decisão moral no fim. |
| O Resgate no Cinzário (grupo) | Os heróis se separam em duelos, o que a rodada com todos prontos favorece. |
| As Doze Torres do Metrônomo (grupo) | Relógio correndo e um guardião por torre; dá para fazer em atos curtos. |
| Os Cacos do Primeiro Farol (saga) | A história contada pela descrição dos itens; usa o inventário e os conjuntos. |
