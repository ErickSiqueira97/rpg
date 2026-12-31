# Art bible: RPG Multiverso

**Meio de produção (desde 02/12/2026):** retratos de raça e ícones de item são **gravuras geradas por IA, revisadas e aprovadas pelo dono do produto** (Erick). Os SVG desenhados no código foram reprovados para essas peças. O SVG continua para o que é interface: molduras, medalhões, naipes, raridade, boneco vitruviano, condições do HUD e cosméticos da mesa de dados.

**Regras da arte de IA:**
- **Estilo fixo:** gravura a pena, tinta `#2b1d12` sobre papel `#EADFC4`, hachura, luz do alto à esquerda, monocromático sépia. Nada de cor viva, nada de fundo cenográfico.
- **Sem moldura na imagem:** a moldura em arco, o medalhão, a raridade, o naipe e o numeral são sempre aplicados por código e CSS. A imagem é só o objeto (ou o busto) sobre papel.
- **Aprovação:** toda arte nova entra só depois de revisada e aprovada pelo dono. Não se gera nem se edita arte sem esse aval; o acabamento automático (recorte, tom do papel, tamanhos) não muda o desenho.
- **Onde fica:** retratos em `static/img/retratos/racas/`, ícones em `static/img/itens/<categoria>/`, com `manifest.json`. Os originais em alta ficam fora do repositório; o site serve os derivados de `scripts/arte/acabamento.py`.
- **Tema:** a imagem é igual no claro e no escuro. Não se inverte, não se escurece e não se tinge a imagem por CSS.

**Regra:** arte que não segue esta página não entra.

## 1. Movimento: *Cicatriz Gravada*

Cada herói é uma gravura riscada à mão sobre papel de muitos mundos. A luz é a mesma em todos; o que distingue um do outro é o que o multiverso deixou neles: a cicatriz, o elmo amassado, o manto remendado.

### Linguagem do tarô

A forma de apresentar personagens e itens vem das cartas de tarô.

**Personagem = arcano maior.** Carta 5:8 com:
- filete externo e painel interno;
- **cartucho com o numeral** no topo: o nível do herói, em algarismo romano;
- **janela em arco** com céu e o sol de 24 raios finos atrás da cabeça;
- **placa do título** embaixo: "O Guerreiro", "A Sombra", "O Grimorista".

O numeral e o título comunicam informação real (nível e classe), por isso podem existir. Quando a carta aparece pequena (até 96 px), cartucho e placa saem e fica só a janela em arco.

**Item = arcano menor.** O medalhão leva o **naipe** do tipo do item:

| Naipe | Itens |
| --- | --- |
| Espadas | armas |
| Paus | cajados, arcos e armaduras |
| Ouros | joias e acessórios |
| Copas | poções e consumíveis |

**Técnica = arcano menor também**, com a mesma moldura do item (ver §14).

## 2. Paleta fixa

A arte é igual no tema claro e no escuro. No escuro muda só a superfície em volta.

| Papel | Hex | Uso |
| --- | --- | --- |
| `tinta` | `#2b1d12` | contorno, hachura, íris |
| `papel` | `#eee2c6` | fundo da ilustração, realce mais claro |
| `ouro` | `#a8822a` | latão, fivelas, raridade rara |
| `carmim` | `#8c1c22` | tecido nobre, sangue, raridade épica |
| `violeta` | `#5e2d8c` | magia (a raridade mítica saiu do violeta em 24/12: ver a tabela da raridade) |
| `sombra` | `#1b140d` | oclusão (cantos onde duas formas se encostam) |

### Três tons por material

Cada material tem exatamente três tons: luz, meio e sombra. Nenhum outro tom entra.

| Material | Luz | Meio | Sombra |
| --- | --- | --- | --- |
| Aço | `#d6d0c2` | `#9a9282` | `#575041` |
| Pele | `#efd5b2` | `#d0a77f` | `#9a6d4d` |
| Carmim (tecido) | `#b8413f` | `#8c1c22` | `#5a1014` |
| Latão (ouro) | `#e3c873` | `#a8822a` | `#6e5418` |
| Couro | `#a77b52` | `#6f4c2f` | `#43301e` |
| Madeira (manequim) | `#e7cfa6` | `#c39a6b` | `#8a6440` |
| Cabelo | `#5a4330` | `#3a2a1c` | `#1f160e` |

### Rim light

Um fio de `#fbf4e4` com 0,8 de opacidade no contorno esquerdo e superior de cada volume principal (cabeça, ombro, peitoral, lâmina).

## 3. Tipografia

Só duas fontes.

| Papel | Fonte | Escala |
| --- | --- | --- |
| Título | IM Fell English SC | 1,7 / 1,25 / 1,05 rem |
| Texto | EB Garamond | 1 rem; legendas 0,85 rem; nada abaixo de 0,75 rem |

Texto dentro do SVG só no cartucho e na placa do arcano maior (numeral e título). Raridade e preço ficam no HTML.

## 4. Luz e hachura

- **Luz:** uma fonte só, a 45° do alto à esquerda. A sombra sempre cai embaixo à direita.
- **Hachura:** linhas a **45°**, espaçamento de **4 unidades**, traço de **0,8** em `tinta` a 55%. Ângulo e espaçamento são fixos e nada é sorteado.
- **Onde vai a hachura:** só dentro das formas de sombra (o tom escuro do material). Nunca sobre a luz.
- **Contra-hachura:** a mesma hachura a 135°, só na oclusão (`sombra`): sob o queixo, sob o ombro, entre o braço e o tronco.

## 5. Traço por tamanho

O traço é medido no tamanho em que a peça aparece na tela, e engrossa quando a peça diminui.

| Tamanho na tela | Contorno | Detalhe | Hachura |
| --- | --- | --- | --- |
| 24 px | 1,75 px | — | não |
| 32 px | 1,5 px | 1 px | não |
| 48 px | 1,25 px | 0,9 px | não |
| 96 px | 1,1 px | 0,7 px | sim, só na sombra |
| 200 px | 1 px | 0,6 px | sim |
| 360 px | 1 px | 0,5 px | sim, com contra-hachura |

## 6. Superfícies

Só três:
1. **papel:** fundo de página, com grão.
2. **painel:** papel com borda de 1 px `#8a6c4c`.
3. **relevo:** painel com sombra interna no alto e fio de luz embaixo. Só para medalhão e palco do boneco.

Cards e listas usam papel ou painel, sem moldura dupla. A moldura dupla fica só na capa e no cabeçalho.

## 7. Silhueta

Toda peça precisa ser reconhecível em **64 px, em preto chapado e sem cor**.
- **Busto:** a distinção vem da estrutura (crânio e maxilar, cabelo ou capuz, ombro ou armadura, olhar, adereço funcional), nunca do enfeite. Cada busto tem pelo menos 3 atributos que dá para descrever.
- **Equipamento:** muda a silhueta do boneco, não só a cor. O capacete altera o contorno da cabeça, o manto tem dobra e caimento, a espada tem guarda e peso, a bota tem cano.

## 8. Raridade

Sempre três pistas juntas: **cor, forma e texto**. Nunca só a cor.

| Raridade | Cor do anel | Forma do medalhão | Texto |
| --- | --- | --- | --- |
| Comum | aço | aro liso | "Comum" |
| Incomum | couro | aro com 4 cravos | "Incomum" |
| Raro | latão | aro com 8 cravos | "Raro" |
| Épico | carmim | aro com 8 cravos e uma gema | "Épico" |
| Lendário | latão | aro duplo com 12 pontas | "Lendário" |
| Mítico | bronze velho (24/12; antes violeta) | aro duplo com 12 pontas e uma gema | "Mítico" |

## 9. Acessibilidade

- **Contraste AA:** 4,5:1 para texto e 3:1 para borda e ícone de interface, nos temas claro e escuro.
- **Ilustração:** todo SVG tem `role="img"` com `aria-label`, ou `<title>`. Ilustração decorativa leva `aria-hidden`.
- **Movimento:** nada se anima sozinho. Animação só como resposta a uma ação do jogador, e sempre respeitando `prefers-reduced-motion`.

## 10. Lista negativa

Nada disto entra:
- os glifos ✦ ❦ ☙ ⚜ ✠ ❧ e qualquer ornamento sorteado;
- rótulos acima do título em CAIXA ALTA;
- ponto médio como enfeite em metadado;
- travessão decorativo;
- seta colada em botão;
- cartões idênticos com a mesma sombra;
- creme com terracota, preto com verde ácido;
- gradiente usado só como enfeite (gradiente só como luz).

## 11. Regra da última peça

Antes de aprovar uma arte, tire um detalhe. Se ela continua legível, o detalhe era dispensável e sai.

## 12. Onde fica cada coisa

| O quê | Onde |
| --- | --- |
| Retratos de raça (IA aprovada, derivados) | `static/img/retratos/racas/<raça>-<largura>.webp` |
| Ícones de item, espaço, classe e via (IA aprovada, derivados) | `static/img/itens/<categoria>/<slug>-<lado>.webp` e `static/img/itens/manifest.json` |
| Script de acabamento | `scripts/arte/acabamento.py` |
| Fontes canônicas (âncora e peças desenhadas à mão) | `static/art/*.svg` |
| Ingredientes comuns usados em tempo de execução (luz, hachura, volume) | `static/arte.js` |
| Montagem em tempo de execução | `static/retrato.js` (bustos), `static/inventario.js` (boneco e ícones), `static/loja.js` (medalhões) |
| Prints de validação | `docs/arte/validacao/` |

Os mesmos paths não podem existir em versões diferentes: o runtime lê o desenho de `static/art/`, ou monta a peça com as mesmas regras desta página.

## 13. Boneco do inventário: herói de pé em gravura (padrão) e estudo vitruviano (fallback)

**Padrão: herói de pé em gravura de IA** (`static/img/boneco/<corpo>/`, plano em `docs/arte/boneco-albion.md`):
- **Figura:** um herói de pé, de frente, com dois braços, em gravura de IA (tinta `#2b1d12` sobre papel `#EADFC4`), numa vitrine de pergaminho no centro; 5 espaços à esquerda (cabeça, armadura, botas, manto, mãos) e 4 à direita (acessório, arma, escudo, distância), com os ícones de gravura e o aro de raridade de sempre. No celular, o herói em cima e os espaços em fileiras embaixo.
- **Dois corpos:** masculino e feminino, no mesmo enquadramento. O jogador escolhe na criação ou em "Retrato e corpo" na ficha (`corpo` na ficha, padrão masculino). Só visual.
- **Regra: o visual vem do conjunto de armadura, não do item.** O corpo mostra `sem_armadura` (roupa simples), `leve`, `media` ou `pesada`, pelo `tipoArmadura` da armadura vestida. Hoje só `sem_armadura` e `pesada` têm arte; `leve` e `media` usam a pesada com um tom discreto (TODO arte).
- **Peças por cima:** elmo, manto, arma (espada), escudo e botas aparecem só com item no espaço. Mãos, acessório e distância ficam só no espaço. Ordem de trás para frente: manto → corpo base → perneiras → botas → espada → peitoral → elmo → escudo. Com armadura, o corpo base não aparece.
- **Espaços:** quadro de 56 px (48 no celular), igual à medalha da mochila; ocupado mostra o nome curto do item; vazio é tracejado com ícone fantasma. Um fio fino dourado (tracejado) liga cada espaço à borda da vitrine na altura da parte do corpo e entra até ela só no espaço em foco; nunca cobre o desenho em repouso. Mãos, acessório e distância aparecem como ícone pequeno de papel sobre o corpo (âncoras no `poses.json`).
- **Posições:** só no `poses.json` de cada corpo (gerado por `scripts/arte/boneco.py`, copiado para `static/arte-ia.js` por `scripts/arte/acabamento.py`); nunca fixas no JS. WebP com alfa, no dobro do tamanho exibido, até ~120 KB por camada.
- **Defeitos conhecidos da arte** (não se corrigem com código): o escudo flutua sobre o antebraço, sem alça; a espada tem o punho na manopla e tamanho real (~0,95 m), inclinada para fora, mas a manopla não foi desenhada fechada em volta dela; rosto da base neutro; halo claro fino no recorte da base e quinas retas junto às solas; os ícones de `itens-v2` não são o mesmo desenho das peças vestidas; o corpo feminino usa perneiras, botas e elmo do masculino (não há elmo feminino); toda arma aparece como a mesma espada.

**Fallback: estudo vitruviano em SVG** (`static/art/vitruviano.svg`), usado quando falta a arte do boneco de pé (sem a chave `boneco` no mapa, ou a imagem do corpo não carrega):
- **Figura:** sem rosto; quatro braços e quatro pernas com o mesmo peso, círculo e quadrado; traço de pena repassado, com modelado em traços curtos.
- **Peças:** cada peça é desenhada à pena com aguada (tinta diluída, a 60% em multiplicação) e assentada sobre a figura (`POSE` em `static/inventario.js`):

  | Peça | Onde fica |
  | --- | --- |
  | Elmo | cabeça |
  | Peito | tronco |
  | Arma | mão direita, pendendo para baixo |
  | Escudo, arco e anel | mão esquerda |
  | Botas | pés |
  | Manto | atrás do corpo, recortado pela silhueta |
- **Elmo padrão:** barbuta italiana, com abertura em T.
- **Tela:** a figura fica numa prancha de pergaminho dentro de uma vitrine escura, como num RPG sério. Os espaços são quadros escuros com fio de latão.
- **Ícones:** a gravura de IA do item dentro do medalhão; sem arte, o ícone SVG gravado em três camadas (tom da silhueta, hachura a 45° e contorno).

## 14. Técnicas como cartas (hub de Técnicas, 02/12/2026)

A técnica usa **a mesma moldura do inventário, sem mudança**: o medalhão de `P.medalha` (`static/inventario.js`), com o aro da raridade (§8), de 1 a 6 losangos e o naipe no canto, e o selo `.selo-raridade` com o nome escrito. Nada de moldura nova.

**Raridade = peso da técnica** (`raridade()` em `app/techniques.py`):

| Técnica | Raridade |
| --- | --- |
| Truque (círculo 0) | Comum |
| Círculo 1 da trilha da Via | Incomum |
| Círculo 1 de pergaminho | Raro |
| Círculo 2 | Épico |
| Círculo 3 ou mais | Lendário |

**Naipe = tipo, e também o filtro da tela** (`naipe()` em `app/techniques.py`):

| Naipe | Tipo | Modos do motor |
| --- | --- | --- |
| Espadas | Ataque | ataque, área |
| Paus | Defesa | reação |
| Ouros | Magia | condição, utilidade |
| Copas | Suporte | cura, PV temporários |

**Carta:**
- **Custo** num selo de cera: carmim = PE, ouro = grátis (truque).
- **Ação ou reação** em ícone; **alcance** só quando existir no catálogo (hoje não existe e não aparece).
- **Resumo** de uma linha com o número em negrito (ex.: **3d6 + Int** de frio), montado dos números do motor.
- **Selo de estado:** No deck, Aprendida, Descoberta (Pronta), Nível N (bloqueada) ou Sem pergaminho. Bloqueada e sem pergaminho: gravura em cinza com cadeado por cima.

**Arte da técnica** (`static/img/tecnicas/manifesto.json`, gerado por `scripts/arte/manifesto_tecnicas.py`): gravura própria quando há (WebP 64/128/256, tinta sobre alfa, sem fundo, como os ícones de item); técnica de pergaminho usa o pergaminho do site; o resto usa um **glifo provisório próprio** (traço SVG 24×24 com tom, hachura e traço, como os ícones do inventário; `GLIFOS` em `static/tecnicas.js`), escolhido pelo efeito e diferente para cada técnica, e fica marcado `TODO arte` (lista em `docs/arte/TODO-arte-tecnicas.md`). Duas técnicas diferentes nunca dividem o mesmo ícone. Sem imagem, o medalhão continua com aro, losangos e naipe: nunca um ícone quebrado.

**Trilha:** constelação gravada sobre a gravura da Via em marca d'água (13% de opacidade). Nó feito = medalhão com ✓; pronto para aprender = brilho de latão; bloqueado = cinza com cadeado e o nível. Traço de pena sólido até o nível atual e pontilhado depois.

