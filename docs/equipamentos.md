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

## Arma inicial (criação livre, Fase 2)

A arma inicial é sugestão da classe, não sentença. Na revisão da criação o jogador escolhe entre as opções da classe (`ITEM_INICIAL_OPCOES` em `app/engine/equipment.py`), todas equipáveis pela proficiência dela; o servidor recusa qualquer outra (`validar_item_inicial`).

| Classe | Sugerida | Outras opções |
| --- | --- | --- |
| Espadachim | espada longa (rapieira com Agilidade > Força) | rapieira, espada curta |
| Furioso | machado grande | espada longa, maça |
| Sentinela | espada longa | maça |
| Caçador | rapieira e arco longo | espada curta e arco curto |
| Artífice | besta pesada | besta leve |
| Sombra | espada curta e adaga | rapieira, adaga |
| Cozinheiro de Batalha | frigideira | adaga |
| Punho de Aura | **mãos livres** (Artes Marciais) | bordão, espada curta |
| Conjuradores (as demais) | bordão, na mochila | adaga, maça |

- O Punho de Aura não recebe mais adaga: o golpe já usa o dado de Artes Marciais com ou sem arma, e a adaga só fazia o "Atacar" dizer "com uma adaga".
- Um arquétipo pode sugerir outra opção da classe com `kit.arma` (id da opção); `validar()` acusa se não for opção da classe.
- O kit continua sendo entregue uma vez só (`kitInicial`): fichas antigas ficam com o que já têm.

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
| `bonus_ataque` (+1 a +3) | rolagem de ataque |
| `dano_extra` (1d4, 1d6 ou 1d8) | dano do acerto; conta no limite de 2 fontes extras por turno |
| `uso_por_missao` (1 a 3 usos) | efeito ativo do item, contado por missão (`usar_efeito_item`) |
| `maldicao` (1 a 3 PV) | o item não sai do espaço (nem trocando por outro) e cobra PV a cada rodada de combate |
| `espaco_mochila` (+1 a +10) | capacidade da mochila (hoje a mochila não tem limite, então só vale quando tiver) |
| `revelar_mapa` (1 a 3 usos) | revela o próximo lugar escondido do mapa da saga, contado por ato |

Itens do plano de poderes que usam estes efeitos: Anel de Cinza Negra (bônus de ataque e maldição), Saco do Contador (espaço na mochila) e a Lâmina do Primeiro Rasgo (dado que cresce com o nível, só para quem tem o feito). Lista completa em `docs/poderes.md`.

Efeito que não está nesta lista é recusado na carga do catálogo. Itens com efeito hoje: meia-armadura, cota de malha e placas (desvantagem em Furtividade), manto de proteção (+1 CA e +1 em todas as salvaguardas), botas élficas (vantagem em Furtividade), luvas de ladrão (+5 em Prestidigitação) e anel de resistência ao fogo (ainda sem fonte de obtenção: reservado para recompensas).

A tela mostra os efeitos, a comparação de CA antes de equipar e o requisito que falta.

## Conjuntos (E4b)

- Definidos em `CONJUNTOS` (`app/engine/equipment.py`). Cada peça diz a que conjunto pertence; o bônus é **cumulativo por quantidade de peças vestidas** (2, 4, 6...) e usa os mesmos efeitos tipados acima.
- O bônus é recalculado das peças equipadas a cada consulta (nunca fica gravado): trocar uma peça liga ou desliga na hora, e cada limiar conta uma vez só.
- Misturar peças de conjuntos diferentes é permitido; ninguém é obrigado a completar um conjunto.
- A carga do catálogo recusa conjunto com duas peças no mesmo espaço, limiar maior que o número de peças ou efeito fora da lista.
- **Vigia da Névoa** (Porto de Véspera, peças raras pela identidade, não pelo número): elmo (+1 Percepção), couraça (armadura média, CA 13 + Agilidade máx. +2), luvas (+1 Atletismo), botas (+1 Sobrevivência), manto (+1 salvaguarda de Percepção) e broquel (+2 CA). Bônus: 2 peças +1 Percepção; 4 peças vantagem em Percepção; 6 peças +1 CA. À venda na seção Relíquias da Loja do Porto.
- A tela mostra peças vestidas e quais bônus estão ativos, na cidade e na missão.
