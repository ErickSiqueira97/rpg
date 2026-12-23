# Técnicas, aprendizado híbrido e deck

Descreve só o que está implementado (F3, primeira entrega).

## Técnicas individuais (`app/techniques.py`)

Cada Via tem uma trilha de técnicas com efeito resolvido pelo motor (`_technique`):

| Modo | O que o motor faz |
| --- | --- |
| Ataque | rolagem de ataque contra a CA; dano do truque 2d6 + mod (3d6 no nível 5, 4d6 no 11, 5d6 no 17) ou (círculo + 2 + círculo ÷ 2)d6 + mod (3, 5, 6, 8 e 9d6), do **tipo da técnica** (conta contra resistências e vulnerabilidades) |
| Cura | cura (círculo + 1)d6 + mod em si |
| PV temporários | 2d4 + 4 no círculo 1, +5 por círculo acima (Vida Falsa do SRD 5.2); não somam, fica o maior |

O custo segue a tabela de PE do catálogo (círculo 1 = 2 PE; marcial = 1 PE; truque grátis), com os mesmos tetos de círculo por nível e de PE por turno de antes. As nove Vias têm truque, técnicas de círculo 1 e uma técnica de pergaminho; fichas com reserva e sem Via usam as técnicas de Energia, com o atributo mental da classe (ou o maior entre Percepção, Intelecto e Essência).

O teto do jogo é o **círculo 5** (`PLENA_CIRCLE`). Pelo plano de progressão, cada Via e a Energia têm uma técnica de cada círculo alto (3, 4 e 5), todas desbloqueadas pela progressão (`CIRCULOS_ALTOS`): Via plena abre o 3 no nível 5, o 4 no 7 e o 5 no 9; meia, no 9, 13 e 17. São 30 técnicas, com ataque, área, condição, cura e PV temporários pelas mesmas fórmulas por círculo, e glifo provisório próprio no hub até ganharem gravura (`docs/arte/TODO-arte-tecnicas.md`).

## Estados

| Estado | Como chega |
| --- | --- |
| Desconhecida | não aparece |
| Trilha da Via | técnica da Via ainda acima do círculo permitido pelo nível |
| Descoberta | só fichas de antes de 22/12/2026: o pergaminho estudado no sistema antigo |
| Aprendida | trilha da Via no círculo permitido, ou descoberta + requisitos (mesma Via e círculo permitido) |
| Preparada | está no deck |

Técnica se aprende só na Árvore de Habilidades. O pergaminho da Loja não ensina (veja abaixo).

## Deck

- Só técnicas aprendidas, sem repetir, validado no servidor.
- **Limite provisório** (até o balanceamento): bônus de proficiência + modificador do atributo da Via, mínimo 2, no espírito das magias preparadas do SRD. Cresce com o nível e com o atributo.
- No motor: citar pelo nome uma técnica preparada usa essa técnica; citar uma que não está preparada é recusado sem gastar PE; sem citar, usa a primeira preparada do modo pedido.
- **Compatibilidade**: fichas sem deck continuam com a técnica genérica de antes.

## Onde fica

Aba **Técnicas** da cidade e a Árvore. O botão **Estudar** da mochila vale para o pergaminho de herança (devolve à Árvore a técnica que o herói já tinha) e para os livros de atributo.

## Pergaminho de uso único (22/12/2026)

- À venda na aba Pergaminhos: truque e círculo 1 = 100 Runas, círculo 2 ou mais = 250.
- Na missão, **Ler** na mochila escreve "Leio o Pergaminho: X contra Y." no campo da ação. O motor (`app/engine/pergaminhos.py`) dispara a técnica uma vez, com as regras dela, sem PE e sem exigir que o herói a conheça ou tenha Via. O pergaminho some.
- Ler gasta a ação da rodada. Se a técnica não pode sair (sem alvo, vida cheia, traço Nulo), o pergaminho fica na mochila.
- Técnica de reação fica pronta e dispara sozinha uma vez na missão, sem PE.
- Não muda a ficha nem a Árvore. Quem já tinha aprendido por pergaminho mantém a técnica.

## Modos novos (Etapa 0 do plano de poderes)

O motor já resolve estes modos; as técnicas que os usam entram nas Etapas 1 a 3 (`docs/poderes.md`). Cada técnica declara `efeito` e, se quiser, `usos` (`{"limite", "periodo"}`), conferidos por `validar_tecnica`.

| Modo | O que o motor faz |
| --- | --- |
| Condição | o alvo faz salvaguarda (`salvar`) contra a CD da técnica; falhou, recebe a condição por `rodadas`, com salvaguarda para sair (`sair`) se a técnica disser |
| Área | até `alvos` inimigos (padrão 3); dano rolado uma vez, cada alvo faz salvaguarda para metade; condição opcional em quem falha |
| Reação | não se lança: preparada no deck, dispara sozinha no evento (uma reação por rodada) |
| Utilidade | efeito fora de combate, sem rolagem de ataque; gasta PE e fica registrado |

Técnicas de ataque agora somam as condições do herói e do alvo (ex.: alvo impedido dá Vantagem) e mostram o aviso de afinidade.

## Ainda não implementado

Instrutores, ruínas e chefes como fontes de descoberta (fase de Mundo); domínio de equipamentos; especializações por subclasse; o conteúdo que usa os modos novos (Etapas 1 a 3).
