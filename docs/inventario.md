# Inventário

A Mochila da cidade e a aba Inventário da missão usam **o mesmo componente**. Cada informação aparece num lugar só:
- o que está vestido fica nos espaços em volta do personagem;
- o que está na mochila fica na grade;
- os detalhes e os botões de um item aparecem uma vez, no painel do que foi escolhido.

## Arquivos

| Arquivo | Papel |
| --- | --- |
| `app/items.py::detalhar` | Ficha completa de um item para a tela: atributos (dano, CA, cura), propriedades, efeitos, requisitos e grupo do filtro. Só usa dados do catálogo e do motor. |
| `app/engine/equipment.py` | Regras de equipar. Equipar num espaço ocupado **troca** numa operação só, e a peça antiga volta à mochila. `comparar` calcula o que muda (CA real, dado da arma, efeitos e bônus de conjunto). `conflito_de_maos` é a regra de duas mãos contra escudo, usada pela tela e pela ação. |
| `app/inventory.py::painel` | Pacote único: `espacos` (os 9 do motor), `mochila` agrupada com a opção de equipar e a comparação, `grupos`, `conjuntos` e `capacidade` (`null` = sem limite). Vai em `detalhamento.inventario` na cidade e na missão. |
| `static/inventario.js` | Componente. Expõe `window.rpgInventario.renderizar(host, {inventario, titulo, bloqueado, acoes})`. Não fala com o servidor: as ações são as rotas que o `app.js` já tem. |
| `static/gravura.css` | Bloco "Inventário". Usa os tokens do tema (claro, escuro e tintas), que ficam no topo do `static/styles.css`. |
| `tests/test_inventario_tela.py`, `tests/test_inventario_componente.py` | Testes. |

## Comportamento

- **Espaços:** os 9 do motor (cabeça, manto, armadura, mãos, pés, acessório, arma, escudo e à distância). A moldura tem a cor da raridade.
- **Escolher um espaço:** mostra a peça vestida e o botão Desequipar. Mostra também as peças da mochila que servem ali; essas só escolhem o item, a ação fica no painel dele.
- **Escolher um item da mochila:**
  - mostra os detalhes, a comparação com o que está no mesmo espaço (melhora ▲ ou piora ▼, o que ganha, o que perde, a raridade) e o motivo quando o item não pode ser usado;
  - mostra as ações que valem ali: Equipar ou Trocar, Usar (missão), Estudar (pergaminho, cidade), Guardar no baú (cidade, com casa) e Descartar;
  - o personagem mostra uma prévia tracejada da peça.
- **Personagem:** figura humana em SVG, em camadas. Cada peça muda a figura conforme os dados do item: tipo de armadura, arma pelo id e tipo de dano, arco ou besta na mão livre (ou às costas, com escudo ou arma de duas mãos). Um item com `visual` no catálogo usa a própria arte. O botão Ampliar aumenta a figura.
- **Mochila:**
  - grade com ícone, quantidade e raridade;
  - busca por nome;
  - filtro por tipo (armas, armaduras e vestes, acessórios, consumíveis, pergaminhos, outros);
  - ordenação por raridade, nome ou tipo;
  - sem limite de espaço nem peso, porque o jogo não tem essa regra.
- **Celular:** o painel de detalhes vira uma folha que sobe de baixo, com botão Fechar. Os espaços têm área de toque de pelo menos 44 px, e não há rolagem lateral.
- **Desktop:** o personagem e os detalhes ficam lado a lado, com a mochila embaixo. Isso acontece quando o componente tem 46rem ou mais (container query). Na coluna estreita da missão, tudo fica empilhado.
- **Ficha da aventura:** não repete o inventário; tem um atalho para a aba Inventário.

## Conjuntos

Ficam em `app/engine/equipment.py`, junto com as outras peças: `_CONJUNTOS_BASICOS` e `CONJUNTOS`. Cada conjunto declara:
- **raridade:** os básicos são incomuns e o Vigia da Névoa é raro;
- **pensadoPara:** as classes de destino;
- **bonus:** os bônus por número de peças vestidas.

O catálogo recusa subir se alguma classe de destino não conseguir vestir o conjunto inteiro (`vestivel_por`, derivado das proficiências).

| Conjunto | Para | Peças | Bônus (2 / 4 / completo) |
| --- | --- | --- | --- |
| Passo Velado | Sombra | capuz, gibão leve, luvas, tabis, faixa | +1 Furtividade / vantagem em Furtividade / +1 CA |
| Círculo de Giz | Grimorista, Desperto, Invocador | chapéu, manto, luvas, sapatos, anel | +1 Arcano / vantagem em Arcano / +1 CA |
| Punho Sereno | Punho de Aura | faixa de testa, ataduras, sandálias, manto, colar de contas | +1 Acrobacia / vantagem em Atletismo / +1 CA |
| Bastião de Ferro | Sentinela, Espadachim | elmo fechado, cota pesada (Força 13), manoplas, grevas, escudo | +1 Intimidação / vantagem em Atletismo / +1 salvaguarda de Vigor |
| Estepe Rubra | Furioso | elmo de chifres, gibão médio, braçadeiras, botas, pele de lobo | +1 Intimidação / resistência a frio / +1 salvaguarda de Vigor |
| Rastro Verde | Caçador | capuz, couraça leve, luvas, botas, capa | +1 Natureza / vantagem em Sobrevivência / +1 salvaguarda de Percepção |
| Lume Votivo | Devoto | mitra, cota média, luvas, sandálias, escudo, símbolo | +1 Crenças / resistência a necrótico / +1 salvaguarda de Essência (6 peças) |
| Palco Dourado | Ídolo | chapéu de plumas, gibão leve, luvas, botas, capa | +1 Atuação / vantagem em Persuasão / +1 salvaguarda de Essência |
| Brigada do Fogão | Cozinheiro de Batalha | touca, avental, luvas de forno, tamancos, lenço | +1 Sobrevivência / resistência a fogo / +1 salvaguarda de Vigor |
| Engenho de Latão | Artífice, Alquimista | óculos, colete, luvas, botas, engrenagem | +1 Investigação / resistência a ácido / +1 salvaguarda de Intelecto |

- **Peças:** cada uma tem um efeito de +1 (perícia ou salvaguarda), dentro do limite do motor (`EFEITO_MAX`).
- **Armaduras:** repetem a CA de uma armadura do SRD equivalente; nenhuma passa da peça comum.
- **Preços na Loja do Porto:**
  - armadura: o preço do SRD da armadura equivalente + 40;
  - escudo: 50;
  - outras peças: 60.

  Cada conjunto tem a sua seção na loja.
- **Desenho:** o campo `forma` (capuz, chapéu, mitra, sandálias, avental, brasão, pele...) escolhe o desenho no boneco e o ícone. É só aparência.
- **Testes:** `tests/test_conjuntos_basicos.py`.

## Fora do escopo (decisões futuras)

- O catálogo classifica elmo, botas, luvas e manto como "Armadura". O filtro usa o espaço de equipar, sem mudar o catálogo.
- Ainda não existe cosmético de personagem: os cosméticos atuais são da mesa de dados.
- Ainda não existe arte própria por item: os ícones são traços SVG desenhados uma vez e reaproveitados.
- Cada item é uma definição do catálogo, sem cópia com identidade própria. Se um dia houver durabilidade ou encantamento por unidade, será preciso dar um id a cada cópia.
