# Técnicas, aprendizado híbrido e deck

Descreve só o que está implementado (F3, primeira entrega).

## Técnicas individuais (`app/techniques.py`)

Cada Via tem uma trilha de técnicas com efeito resolvido pelo motor (`_technique`):

| Modo | O que o motor faz |
| --- | --- |
| Ataque | rolagem de ataque contra a CA; dano 2d6 + mod (truque, círculo 0) ou (círculo + 2)d6 + mod, do **tipo da técnica** (conta contra resistências e vulnerabilidades) |
| Cura | cura (círculo + 1)d6 + mod em si |
| PV temporários | 2d4 + 4 no círculo 1, +5 por círculo acima (Vida Falsa do SRD 5.2); não somam, fica o maior |

O custo segue a tabela de PE do catálogo (círculo 1 = 2 PE; marcial = 1 PE; truque grátis), com os mesmos tetos de círculo por nível e de PE por turno de antes. As nove Vias têm truque, técnicas de círculo 1 e uma técnica de pergaminho; fichas com reserva e sem Via usam as técnicas de Energia.

## Estados

| Estado | Como chega |
| --- | --- |
| Desconhecida | não aparece |
| Trilha da Via | técnica da Via ainda acima do círculo permitido pelo nível |
| Descoberta | estudar um pergaminho (o pergaminho se gasta) |
| Aprendida | trilha da Via no círculo permitido, ou descoberta + requisitos (mesma Via e círculo permitido) |
| Preparada | está no deck |

Descobrir não é aprender: um pergaminho de outra Via, ou de círculo acima do nível, fica só descoberto até os requisitos valerem.

## Deck

- Só técnicas aprendidas, sem repetir, validado no servidor.
- **Limite provisório** (até o balanceamento): bônus de proficiência + modificador do atributo da Via, mínimo 2, no espírito das magias preparadas do SRD. Cresce com o nível e com o atributo.
- No motor: citar pelo nome uma técnica preparada usa essa técnica; citar uma que não está preparada é recusado sem gastar PE; sem citar, usa a primeira preparada do modo pedido.
- **Compatibilidade**: fichas sem deck continuam com a técnica genérica de antes.

## Onde fica

Aba **Técnicas** da cidade (aprender, marcar o deck, salvar) e botão **Estudar** nos pergaminhos da mochila. Pergaminhos à venda na seção Conhecimento (círculo 1 = 100 Runas, círculo 2 = 250).

## Ainda não implementado

Instrutores, ruínas e chefes como fontes de descoberta (fase de Mundo); domínio de equipamentos; especializações por subclasse; efeitos de técnica além de ataque, cura e PV temporários (condições, área).
