# Atribuição do catálogo do SRD 5.2.1

This work includes material from the System Reference Document 5.2.1 (“SRD 5.2.1”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

## O que está nesta pasta

| Arquivo | O que é | Licença |
| --- | --- | --- |
| `en/<tipo>.json` | O texto do SRD 5.2.1 em inglês, organizado em dados pelo projeto [5e-bits/5e-srd-api](https://github.com/5e-bits/5e-srd-api) (`packages/5e-database/src/2024/en`, commit `ed73ede71b4466780fc608ef93e1a610b66ec811`) | Conteúdo: CC BY 4.0 (Wizards of the Coast LLC). Estrutura dos dados: MIT (`LICENSE-5e-bits.txt`) |
| `pt-BR/<tipo>.json` | Tradução comunitária para o português feita pelos colaboradores do 5e-bits (mesmo commit, pasta `pt-BR`). Não é tradução oficial | Obra derivada do SRD 5.2.1: CC BY 4.0; estrutura: MIT |
| `catalogo.json` | Tipos, contagens, fonte e o texto de atribuição | Próprio |

Mudanças feitas neste repositório: nenhuma no conteúdo. Os arquivos foram copiados da fonte com
`scripts/srd52_importar.py`, que só renomeia cada arquivo (tira o prefixo `5e-SRD-`) e grava um registro por linha.
As mudanças em relação ao SRD original são as da fonte: o texto foi reorganizado em campos de dados, e a
pasta `pt-BR` é uma tradução.

## Tipos

| Tipo | Em português | Registros |
| --- | --- | --- |
| `ability-scores` | Atributos | 6 |
| `alignments` | Tendências | 10 |
| `backgrounds` | Antecedentes | 4 |
| `classes` | Classes | 12 |
| `conditions` | Condições | 15 |
| `damage-types` | Tipos de dano | 13 |
| `equipment-categories` | Categorias de equipamento | 30 |
| `equipment` | Equipamento | 182 |
| `feats` | Talentos | 17 |
| `features` | Características de classe | 232 |
| `languages` | Idiomas | 19 |
| `levels` | Progressão por nível | 287 |
| `magic-items` | Itens mágicos | 277 |
| `magic-schools` | Escolas de magia | 8 |
| `monsters` | Monstros e animais | 341 |
| `poisons` | Venenos | 14 |
| `proficiencies` | Proficiências | 74 |
| `skills` | Perícias | 18 |
| `species` | Espécies | 9 |
| `spells` | Magias | 339 |
| `subclasses` | Subclasses | 12 |
| `subspecies` | Linhagens de espécie | 24 |
| `traits` | Traços de espécie | 68 |
| `weapon-mastery-properties` | Maestrias de arma | 8 |
| `weapon-properties` | Propriedades de arma | 10 |

## Regras de uso

1. **O catálogo é referência, não regra do jogo.** O motor não lê esta pasta. Uma magia, item, criatura ou regra
   do SRD só entra no jogo adaptada ao Multiverso, e mudança de regra do jogo pede o ok do Erick.
2. **Atribuição.** Qualquer material tirado daqui que chegue ao jogador (texto, números, regras) leva o texto de
   atribuição acima num lugar que o jogador possa ver, como a tela de créditos.
3. **Não use outra atribuição à Wizards.** O SRD pede: "Please do not include any other attribution to Wizards or
   its parent or affiliates other than that provided above." Dizer que algo é "compatible with fifth edition" ou
   "5E compatible" é permitido.
4. **Marcas ficam de fora.** A licença cobre o texto do SRD, não as marcas: "Dungeons & Dragons", "D&D", logotipos,
   cenários e personagens da Wizards não entram no jogo nem no marketing. Magias e criaturas que só existem nos livros
   pagos não estão no SRD e não estão aqui.
5. **Termos protegidos do jogo continuam valendo** (`app/termos.py`). A tradução comunitária chama a magia
   *Sanctuary* de "Santuário", termo proibido no jogo; esses arquivos são exceção no teste por serem referência, e o
   nome precisa mudar se a magia for adaptada.
