# Equipamentos, armaduras e efeitos

Descreve só o que está implementado (E4a). Conjuntos, aprimoramento e aparência vêm nas próximas entregas.

## Slots

Arma corpo a corpo, arma à distância, escudo, armadura (peitoral), cabeça, mãos, pés, manto e acessório. Item na mochila não vale nada; só o que está equipado conta.

## Proficiência (SRD 5.2, por classe equivalente)

| Classe | Armas | Armaduras | Escudo |
| --- | --- | --- | --- |
| Espadachim, Sentinela | simples e marciais | leve, média, pesada | sim |
| Furioso, Caçador | simples e marciais | leve, média | sim |
| Sombra | simples; marciais com acuidade ou leves | leve | não |
| Punho de Aura | simples; marciais leves | nenhuma | não |
| Alquimista, Invocador, Devoto | simples | leve, média | sim |
| Artífice | simples (+ besta pesada do kit) | leve, média | sim |
| Cozinheiro de Batalha | simples | leve, média | não |
| Exorcista, Ídolo | simples | leve | não |
| Grimorista, Desperto | simples | nenhuma | não |

Sem proficiência, o servidor não deixa equipar e a tela mostra o motivo. Armadura pesada também exige a Força mínima do SRD. Os kits iniciais de todas as classes continuam equipáveis. Peças mágicas (manto, botas, luvas, anel) não exigem proficiência.

## CA

Uma conta só (`armor_class_breakdown`) para a ficha, o combate e o duelo:

- **Armadura vestida** (SRD 5.2): leve = base + Agilidade; média = base + Agilidade (máx. +2); pesada = base, sem Agilidade.
- A armadura **não soma** com a proteção da classe: vale a melhor das duas.
- Escudo soma (+2 do broquel), exceto na Sentinela, cuja base já inclui escudo.
- Efeitos de CA dos itens somam; tudo respeita o teto de CA do nível.

Armaduras à venda (preço do SRD): couro, couro batido, gibão de peles, camisão de malha, peitoral de aço, meia-armadura, cota de malha e placas. As categorias arcana e especial existem no catálogo, mas ainda sem itens.

## Efeitos tipados (`app/engine/effects.py`)

| Tipo | Onde o motor aplica |
| --- | --- |
| `ca` (+1 a +2) | CA |
| `salvaguarda` (+1 a +2, um atributo ou todas) | salvaguardas |
| `pericia` (+1 a +5) | testes da perícia |
| `vantagem_pericia` / `desvantagem_pericia` | testes da perícia |
| `resistencia` (tipo de dano) | dano recebido (metade) |

Efeito que não está nesta lista é recusado na carga do catálogo. Itens com efeito hoje: meia-armadura, cota de malha e placas (desvantagem em Furtividade), manto de proteção (+1 CA e +1 em todas as salvaguardas), botas élficas (vantagem em Furtividade), luvas de ladrão (+5 em Prestidigitação) e anel de resistência ao fogo (ainda sem fonte de obtenção: reservado para recompensas).

A tela mostra os efeitos, a comparação de CA antes de equipar e o requisito que falta.
