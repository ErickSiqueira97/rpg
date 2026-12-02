# Boneco de pé no inventário (estilo "herói no centro, espaços em volta")

Plano e registro da troca do boneco vitruviano do inventário por um herói de pé em gravura de IA.
A arte veio do pacote `boneco-albion-v1` (protótipos, corpos base masculino e feminino, peças
recortadas com alfa, `NOTAS.md` e `NOTAS-fem.md`). O layout de referência é só isso: referência
de disposição; a arte, os nomes e os ícones são os do jogo.

## Como era

- `static/inventario.js` monta o boneco em SVG: a figura `static/art/vitruviano.svg` (constante
  `VITRUVIO`) e, por cima, uma peça vetorial por espaço (`camada()` desenha, `posar()` aplica a
  transformação de `POSE`, `figura()` empilha na ordem
  corpo → manto → distância nas costas → pés → armadura → mãos → acessório → cabeça → escudo →
  distância na mão → arma; o manto é recortado pela `SILHUETA`).
- `ESPACOS` lista os 9 espaços do motor com o lado (esquerda ou direita) do boneco.
- O herói não tinha campo de gênero nem de corpo. A ficha fica em `characters.sheet_json` (JSON).

## O que muda

1. **Campo `corpo` na ficha** (`"masculino" | "feminino"`, padrão `"masculino"`), guardado dentro do
   JSON que já existe (`sheet_json`). **Não há migração de banco:** nenhuma coluna nova, nenhum dado
   apagado; ficha antiga sem o campo lê como `masculino`. Escolha na criação (passo do retrato) e na
   ficha da aventura ("Retrato e corpo"), pela rota `POST /api/personagens/{id}/corpo`.
   O inventário recebe `inventario.corpo` do servidor.
2. **Assets** em `static/img/boneco/<corpo>/` (`base.webp` e `pecas/*.webp`), WebP com alfa,
   qualidade 80, no dobro do tamanho exibido (prancha 469x880, exibida a ~235x440). Gerados por
   `scripts/arte/boneco.py` (Pillow) a partir do zip, com `manifest.json`. O script repete as
   contas de `ac.py`/`acf.py` (`CFG`) e escreve as posições no `poses.json` de cada corpo; o JS só
   lê. Cache: a política do projeto é `?v=<hash dos derivados>` + cache de um ano, então os nomes
   ficam fixos e o hash vai em `rpgArteIA.versao`.
   - Desvio do pedido: em vez de um `vestido-pesado.webp` único, a armadura pesada são duas camadas
     (`perneiras` e `peitoral`), porque as botas ficam entre as duas na ordem de camadas (botas por
     cima das perneiras, punho da espada por baixo da manopla do peitoral).
   - Desvio da composição do protótipo: a base vai para o mesmo centro e o mesmo chão da armadura
     (no protótipo ela ficava encostada à esquerda numa prancha só dela), para o herói não pular de
     lugar ao vestir.
3. **Visual por conjunto, não por item:** o corpo vem do `tipoArmadura` da armadura vestida
   (`sem_armadura` → base; `pesada` → perneiras + peitoral). `leve` e `media` ainda não têm arte e
   usam a pesada com um tom discreto (`TODO arte`, marcado em `poses.json` com `todoArte`).
   Elmo, manto, arma (espada), escudo e botas aparecem só com item no espaço. Mãos, acessório e
   distância ficam só no espaço. Ordem de camadas (de trás para frente, `NOTAS.md`):
   manto → base → perneiras → botas → espada → peitoral → elmo → escudo.
4. **Layout:** herói no centro numa vitrine de pergaminho (`#EADFC4`, tinta `#2b1d12`), 5 espaços
   à esquerda (cabeça, armadura, botas, manto, mãos) e 4 à direita (acessório, arma, escudo,
   distância), com os ícones de gravura e o aro de raridade de sempre. No celular, o herói em cima e
   os espaços em fileiras embaixo. Classes de `gravura.css` reaproveitadas (`.inv-palco`,
   `.inv-coluna`, `.inv-espaco`, `.inv-centro`).
5. **Fallback:** sem `rpgArteIA.boneco[corpo]`, ou se a imagem do corpo der erro, o inventário
   volta para o boneco vitruviano em SVG (o código antigo fica intacto).
6. **`static/arte-ia.js`** ganha a chave `boneco` (os dois `poses.json`), escrita por
   `scripts/arte/acabamento.py`.
7. **Acessibilidade e desempenho:** `alt` descritivo montado com o que aparece ("Seu herói, de pé,
   vestindo armadura pesada, elmo e escudo"), `width`/`height` em cada camada, `decoding="async"`,
   papel de fundo enquanto carrega, nenhuma camada acima de 120 KB (o script recusa).

## Defeitos conhecidos da arte (não corrigidos com código)

- O escudo flutua sobre o antebraço, sem alça. A espada foi ajustada no `poses.json` (punho no
  centro da manopla, ~0,95 m para um herói de ~1,75 m, inclinada 20° para fora), mas a manopla
  não foi desenhada fechada em volta dela.
- Rosto da base é neutro; halo claro fino no recorte da base e quinas retas de sombra junto às solas.
- Os ícones de `itens-v2` não são o mesmo desenho das peças vestidas (elmo, botas e manto diferem).
- Perneiras, botas e elmo do corpo feminino são os do masculino; não há elmo feminino.
- Toda arma do espaço "arma" aparece como a mesma espada.

## O que falta

- Arte de `leve` e `media` (hoje: pesada com tom).
- Versão vestida por item (hoje uma peça por espaço).
- Elmo feminino.
- Espada e escudo segurados de verdade.
