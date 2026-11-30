# Art bible: RPG Multiverso

Toda arte do jogo é **SVG desenhado no código**, sem imagens baixadas nem PNG por personagem. Antes de desenhar algo novo, leia esta página. Arte que foge destas regras não entra.

## Identidade

- **Estilo:** gravura colorida. Formas cheias com volume (luz e sombra), um traço de contorno e uma textura de hachura fina só no lado da sombra.
- **Origem única:** os ingredientes comuns ficam em `static/arte.js` (`window.rpgArte`): gradientes de luz, hachura, grão e o frisão. Retratos (`static/retrato.js`), boneco do inventário e medalhões de itens (`static/inventario.js`) usam esses mesmos ingredientes.

## Luz

- A luz vem sempre do **alto à esquerda** (cerca de 10h30).
- **Volume:** toda forma recebe por cima a camada `luz`, um gradiente na diagonal de cima/esquerda para baixo/direita que vai de branco a 28% até preto a 32%.
- **Hachura:** a hachura (`rpgArte` padrão `hachura`, linhas a 45°) só aparece na metade da sombra, com opacidade até 35%.
- **Brilho de borda:** contorno claro de 0,6 px só nas peças de metal.

## Paleta

Usar só os tokens do tema. Nenhuma cor escrita direto no código, a não ser branco e preto translúcidos para luz e sombra.

| Papel | Token |
| --- | --- |
| Papel, fundo | `--papel`, `--papel-fundo` |
| Traço e pele em sombra | `--tinta` |
| Couro e madeira | `--sepia`, `--sepia-claro` |
| Metal, realce e raridade rara | `--ouro` |
| Tecido nobre e raridade épica | `--carmim` |
| Bordas | `--filete` |

**Raridade:** comum `--filete`, incomum `--sepia`, raro e lendário `--ouro`, épico e mítico `--carmim`. Lendário e mítico ganham um segundo anel. O nome da raridade sempre aparece escrito; a cor nunca é a única pista.

## Formatos

| Peça | Proporção | Tela (viewBox) | Onde |
| --- | --- | --- | --- |
| Retrato (busto) | 3:4 | 120 × 160 | cards, perfil, seletor |
| Medalhão de item | 1:1 | 48 × 48 | loja e grade da mochila |
| Ícone de item | 1:1 | 24 × 24 | espaços do boneco, listas, filtros |
| Boneco | 5:9 | 200 × 360 | inventário |

## Traço por tamanho

O traço é sempre medido no tamanho em que a peça aparece na tela.

| Tamanho na tela | Traço de contorno | Traço de detalhe |
| --- | --- | --- |
| até 24 px | 1,6 | 1,2 |
| 32 a 64 px | 1,2 | 0,8 |
| 120 px ou mais | 1,0 | 0,6 |

Um peso de contorno só por peça; detalhe sempre mais fino que contorno.

## Superfícies

Só três níveis de superfície.

1. **Página:** `--papel` com o grão do tema.
2. **Painel:** `--papel` com borda de 1 px `--filete`.
3. **Destaque:** o painel com uma barra de 3 px `--ouro` à esquerda, para comparação e conjunto.

A moldura dupla fica **só na capa e no cabeçalho** do jogo. Cards e listas usam borda simples.

## Ornamento

- **Um ornamento só:** o frisão (`rpgArte.frisao`, CSS `--frisao`). É um traço com um losango no centro, e vai só em cabeçalhos de seção e entre lances do diário.
- **Um sinal só:** para "ativo", "feito" e "destaque" usa-se o losango (`--marca`).
- **Proibido:** glifos decorativos (✦ ❦ ☙ ⚜ ✠ ❧), ornamento sorteado e ornamento diferente por personagem.

## Retratos

Cada retrato é montado de partes, na mesma luz e no mesmo enquadramento.

| Parte | Vem de |
| --- | --- |
| Rosto e cabeça (orelhas, chifres, focinho, placas, auréola) | raça |
| Roupa, peça de cabeça e emblema no peito | classe |
| Capuz de viajante simples | neutro |

Nada é sorteado: o mesmo id desenha sempre o mesmo busto. Ids aceitos: `raca:<id>`, `classe:<id>` e `neutro`. O jogador ainda pode enviar a própria imagem.

## Boneco e itens

- **Peças:** desenhadas com a forma do item (`forma` no catálogo) e o material dele (metal, couro, tecido), sobre o corpo com volume.
- **Materiais:**

  | Material | Base |
  | --- | --- |
  | Metal | `--ouro` misturado com `--tinta` |
  | Couro | `--sepia` |
  | Tecido | a cor da raridade |

  A camada `luz` vai por cima de todos.
- **Medalhão de item:** disco 1:1 com fundo em gradiente radial da cor da raridade, anel em bisel e o ícone no centro, cheio (10% da cor) e com contorno.
- **Selos de estado** ("Melhora", "Sua classe não usa"): pílula com fundo, ícone SVG e `aria-label`. Nunca um caractere solto.
