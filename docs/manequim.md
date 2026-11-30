# Manequim de equipamentos (paper doll)

Na aba **Inventário** da aventura, o personagem aparece de corpo inteiro com os espaços de equipamento em volta. A lista "Equipado", os conjuntos e a mochila continuam logo abaixo, sem mudanças.

## Onde está

| Arquivo | Papel |
| --- | --- |
| `static/manequim.js` | Componente (SVG em camadas, espaços, dica, painel do espaço). Expõe `window.rpgManequim.renderizar(host, dados)`. |
| `static/app.js` (`preencherPainel`) | Chama o componente com o estado oficial. |
| `static/index.html` | `<section id="manequim">` no topo da aba Inventário; o script carrega antes do `app.js`. |
| `static/gravura.css` | Estilo (seção "Manequim de equipamentos"). |
| `tests/test_manequim.py` | Testes. |

## De onde vêm os dados

O manequim não tem estado próprio:
- **o que desenhar** vem de `ficha.detalhamento.equipamento` (`equipados` e `paraEquipar`), montado pelo servidor em `app/engine/equipment.py::equipment_details`;
- **raridade, descrição e arte** vêm do catálogo de itens (`infoItem`);
- **equipar e desequipar** chamam a mesma função do app (`alterarEquipamento`), que usa a rota `/api/sagas/{id}/equipamento`. O motor valida tudo: proficiência, espaço ocupado, arma de duas mãos com escudo. Depois a aba é redesenhada com a resposta, sem recarregar a página.

## Espaços

São exatamente os 9 do motor (`SLOT_NAMES`), sem espaço inventado:

| Lado esquerdo | Lado direito |
| --- | --- |
| Cabeça | Acessório |
| Manto | Arma |
| Armadura | Escudo |
| Mãos | À distância |
| Pés | |

O jogo ainda não tem espaço de pescoço, pernas nem anéis, então o manequim também não tem.

Tocar num espaço abre o painel dele:
- **com item:** nome, raridade, dano ou CA, efeitos, descrição e "Desequipar";
- **vazio:** só os itens da mochila que o motor aceita naquele espaço. Os bloqueados aparecem desabilitados, com o motivo.

Com a missão encerrada, o painel só mostra informação, sem ações.

## Camadas e arte

As camadas são pintadas de trás para frente:
1. manto;
2. corpo;
3. pés;
4. armadura;
5. mãos;
6. acessório;
7. cabeça;
8. escudo;
9. à distância;
10. arma.

**Sem arte própria**, cada peça é uma forma neutra coerente com os dados do item:
- armadura leve, média ou pesada (a pesada ganha ombreiras);
- lâmina curta ou longa, conforme o dado e a regra de duas mãos;
- arma de dano contundente;
- arco ou besta;
- escudo redondo.

O contorno da peça usa a cor da raridade, a mesma dos selos.

**Arte futura:** quando um item do catálogo ganhar o campo `visual` (caminho de uma imagem SVG ou PNG em 200×340, alinhada ao corpo), a camada dele usa essa imagem. Não muda nada na lógica do inventário.

Outras raças, tipos de corpo e cosméticos entram trocando `corpoBase()` e as formas por dados. As posições das camadas já estão separadas por espaço.

## Experiência

- **Animações:** a peça nova entra suavemente (opacidade e uma pequena descida). Quem pediu menos movimento no aparelho (`prefers-reduced-motion`) não vê animação.
- **Espaço selecionado:** ganha um realce discreto, e a peça correspondente brilha de leve.
- **Dica:** aparece ao passar o mouse ou ao focar pelo teclado. No celular, tocar abre o painel do espaço.
- **Tamanhos de tela:** no computador, o manequim fica centralizado com os espaços dos dois lados. No celular, a coluna da direita desce para baixo da narração e o manequim ocupa a largura toda, sem rolagem lateral.

## Limitações atuais

- As peças são silhuetas neutras, não ilustrações de cada item.
- Não existe ainda variação de corpo ou raça.
- A dica por mouse não existe no celular; no lugar dela, o painel do espaço abre ao tocar.
- O manequim está na aba Inventário da aventura. A Mochila da Cidade continua com a lista atual.
