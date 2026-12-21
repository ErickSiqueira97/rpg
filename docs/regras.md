# Regras do RPG Multiverso — mecânicas adaptadas da 5ª edição

Só as mecânicas do SRD 5.2, sem cenário: o código rola os dados e decide testes, combate, PV e morte; a IA só pede o teste e narra o resultado.

**Princípio.** O servidor é o juiz e a IA é a narradora. Toda rolagem, CD, dano, PV, item e morte sai do motor de regras e fica salvo no banco antes da narração. A IA não tem como deixar passar o que o dado não deixou.

Fontes: [SRD no D&D Beyond](https://www.dndbeyond.com/srd), [PDF SRD 5.2](https://media.dndbeyond.com/compendium-images/srd/5.2/SRD_CC_v5.2.pdf), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

Regras traduzidas e adaptadas. Este resumo não substitui orientação jurídica.

## Matriz de adaptação

| Área | Mecânica | Regra no SRD 5.2 | Decisão | No nosso jogo |
| --- | --- | --- | --- | --- |
| Testes | Atributos e modificadores | Seis atributos de 1 a 20 (PJ no máximo 20). Modificador = (valor − 10) ÷ 2, arredondado para baixo. SRD 5.2, The Six Abilities, p. 5–6. | Adaptar | Mantém os seis atributos com os nomes atuais; nova escala 8–15 na criação, teto 20. |
| Testes | Bônus de proficiência | +2 no nível 1, subindo até +6 no nível 17. Soma em perícias, salvaguardas e armas em que há proficiência. SRD 5.2, Character Advancement, p. 23. | Adotar | Calculado pelo nível no servidor; nunca vem da IA. |
| Testes | Teste de atributo | d20 + modificador (+ proficiência, se houver) contra uma CD; igual ou maior é sucesso. SRD 5.2, D20 Tests, p. 6. | Adotar | Núcleo do MVP: a IA pede, o servidor rola e decide. |
| Testes | Perícias (18) | Cada perícia usa um atributo; proficiência soma o bônus. SRD 5.2, Proficiency, p. 8–9. | Adaptar | Nomes em português e sem cenário (Religião vira Crenças, Arcanismo vira Arcano). |
| Testes | Especialização | Dobra o bônus de proficiência numa perícia proficiente. SRD 5.2, Rules Glossary, Expertise. | Adaptar | Só como traço de arquétipo (Errante) ou da classe Sombra/Ídolo. |
| Testes | Salvaguardas | d20 + modificador (+ proficiência) contra a CD do efeito; dá para falhar de propósito. SRD 5.2, Saving Throws, p. 7. | Adotar | Cada classe é proficiente em duas. |
| Testes | Tabela de CDs | Muito fácil 5, fácil 10, médio 15, difícil 20, muito difícil 25, quase impossível 30. SRD 5.2, D20 Tests, p. 6. | Adotar | A IA só escolhe o rótulo; o servidor converte e limita. |
| Testes | Vantagem e desvantagem | Rola 2d20 e usa o maior ou o menor. Não acumulam; uma de cada se anulam. SRD 5.2, Advantage/Disadvantage, p. 7. | Adotar | A IA pode pedir com motivo; o servidor soma as fontes das condições ativas. |
| Testes | 20 e 1 naturais | Na 5.2, 20 natural acerta e 1 erra só em jogadas de ataque; não valem em testes nem salvaguardas. SRD 5.2, D20 Tests, p. 7. | Adotar | Evita que um 20 abra qualquer porta. |
| Testes | Inspiração Heroica | Gaste para rolar de novo qualquer dado; máximo uma; o mestre concede por jogar bem. SRD 5.2, p. 7. | Adaptar | Só o servidor concede, por gatilhos fixos; o jogador escolhe quando gastar. |
| Testes | Percepção passiva | 10 + modificador do teste de Percepção. SRD 5.2, Proficiency, Passive Perception. | Adotar | Servidor decide se o personagem nota uma pista ou emboscada sem rolar; a IA recebe só notou ou não notou. |
| Testes | Ajudar | Dá Vantagem no próximo teste do aliado com uma perícia em que quem ajuda é proficiente, ou no próximo ataque contra um inimigo a 1,5 m. SRD 5.2, Help [Action]. | Adotar | Sagas em grupo; no solo, um NPC aliado pode ajudar. |
| Testes | Teste em grupo | Não existe no SRD 5.2. No SRD 5.1, o grupo passa se pelo menos metade passar. | Adaptar | Regra da casa para sagas (furtividade ou escalada do grupo). |
| Testes | Teste resistido (disputa) | No SRD 5.1, os dois rolam e vence o maior. A 5.2 troca quase tudo por CD fixa: quem se esconde define a CD de quem procura; agarrar usa salvaguarda contra 8 + For + proficiência. | Adaptar | Usar o estilo 5.2: uma só rolagem contra CD derivada da ficha. |
| Combate | Iniciativa | Teste de Destreza; ordem fixa a cada rodada. SRD 5.2, Combat, The Order of Combat, p. 13. | Adotar | Ordem visível; inimigos iguais agem juntos. |
| Combate | Surpresa | Quem é surpreendido rola iniciativa com Desvantagem (mudança da 5.2). SRD 5.2, p. 13. | Adotar | Servidor compara Furtividade com a Percepção passiva do NPC (luz, distância, estado de alerta). Atacante não visto tem Vantagem; detalhes em [npcs.md](npcs.md). |
| Combate | Turno | Movimento + uma ação; interagir com um objeto é grátis; falar pouco é grátis. SRD 5.2, Combat, p. 13–14. | Adaptar | Uma ação principal por mensagem do jogador. |
| Combate | Ações | Atacar, Disparar, Desengajar, Esquivar, Ajudar, Esconder, Influenciar, Magia, Preparar, Procurar, Estudar, Usar objeto. SRD 5.2, Actions, p. 9. | Adotar | A IA classifica o texto do jogador em uma dessas ações. |
| Combate | Ação bônus | Só existe quando um traço concede; uma por turno. SRD 5.2, Bonus Actions, p. 10. | Adaptar | Só via traço de classe, raça ou técnica. |
| Combate | Reação | Uma até o início do próximo turno; ataque de oportunidade é a mais comum. SRD 5.2, Reactions, p. 10. | Adaptar | Disparada automática pelo servidor (ex.: Proteger do Sentinela). |
| Combate | Ataque de oportunidade | Quando um inimigo visível sai do seu alcance; Desengajar evita. SRD 5.2, Opportunity Attacks, p. 15. | Adaptar | Ao sair da zona corpo a corpo sem Desengajar. |
| Combate | Movimento e grade | Deslocamento em pés; quadrado de 1,5 m; terreno difícil custa o dobro. SRD 5.2, Movement and Position, p. 14. | Ignorar | Trocar por zonas: corpo a corpo, perto, longe. |
| Combate | Jogada de ataque e CA | d20 + modificador (For corpo a corpo, Des à distância, Acuidade escolhe) + proficiência ≥ CA. Sem armadura, CA = 10 + Des. SRD 5.2, Making an Attack, p. 14. | Adotar | Servidor rola; inimigos têm ficha própria. |
| Combate | Acerto crítico | 20 natural acerta e é crítico: rola os dados de dano duas vezes e soma os modificadores uma vez. SRD 5.2, Critical Hits, p. 16. | Adotar | Mostrado no chat como crítico. |
| Combate | Ataque à distância | Desvantagem com inimigo adjacente e em alcance longo. SRD 5.2, Ranged Attacks, p. 15. | Adaptar | Traduzido para zonas. |
| Combate | Tipos de dano | Treze tipos: ácido, contundente, frio, fogo, energia, elétrico, necrótico, perfurante, veneno, psíquico, radiante, cortante, trovão. SRD 5.2, Damage Types, p. 16. | Adotar | Necessário para resistências. |
| Combate | Resistência, vulnerabilidade, imunidade | Metade (arredonda para baixo), dobro, nenhum dano; não acumulam. SRD 5.2, p. 17. | Adotar | Na ficha dos inimigos e do personagem. |
| Combate | Cobertura | Meia: +2 na CA e salvaguardas de Des. Três quartos: +5. Total: não pode ser alvo direto. SRD 5.2, Cover, p. 15. | Adotar | A IA descreve o terreno; o servidor aplica o bônus. |
| Combate | Agarrar e empurrar | Golpe desarmado: o alvo faz salvaguarda de For ou Des contra CD 8 + For + proficiência. SRD 5.2, Unarmed Strike. | Adotar | Ação direta, sem disputa. |
| Combate | Dano por salvaguarda | Dano rolado uma vez para todos os alvos; metade no sucesso quando o efeito diz. SRD 5.2, Saving Throws and Damage, p. 16. | Adotar | Armadilhas e técnicas de área. |
| Combate | Montaria e combate submerso | Regras próprias. SRD 5.2, p. 15–16. | Ignorar | Só se uma saga pedir. |
| Vida e morte | Pontos de vida | Nível 1 = máximo do dado de vida + mod. de Constituição; cada nível soma um dado (rolado ou média fixa) + mod. SRD 5.2, Character Creation e Gaining a Level. | Adotar | PV recalculados pela classe. Média fixa nos níveis seguintes. |
| Vida e morte | PV temporários | Saem primeiro; não somam (escolhe manter os atuais ou os novos); duram até o descanso longo; não acordam quem está a 0. SRD 5.2, p. 18. | Adotar | Traços e itens. |
| Vida e morte | Cura | Soma até o máximo; o excesso se perde. SRD 5.2, Healing, p. 17. | Adotar | Servidor aplica. |
| Vida e morte | Cair a 0 PV | O personagem fica Inconsciente e passa a fazer salvaguardas contra a morte; monstros morrem. SRD 5.2, Dropping to 0 Hit Points, p. 17. | Adotar | NPCs importantes podem seguir a regra dos PJs. |
| Vida e morte | Salvaguardas contra a morte | No início do turno a 0 PV: d20, 10 ou mais é sucesso. Três sucessos estabiliza, três falhas mata. 1 natural conta duas falhas; 20 natural volta com 1 PV. Dano a 0 PV conta uma falha (crítico, duas). SRD 5.2, Death Saving Throws, p. 17. | Adaptar | Morte real só nas sagas; nas missões, três falhas viram derrota. Modo único (20/12): na missão e na saga solo, os inimigos de pé seguem atacando o caído (de perto, 2 falhas; de longe, 1) e não recuam. No duelo e na campanha em grupo, o caído não é golpeado. |
| Vida e morte | Morte instantânea | Se o dano que sobra depois de 0 PV for igual ou maior que o PV máximo, o personagem morre. SRD 5.2, Instant Death, p. 17. | Adaptar | Só em sagas no perfil Brutal. |
| Vida e morte | Estabilizar | Ação Ajudar + Medicina CD 10. Estável não rola mais; volta com 1 PV em 1d4 horas. SRD 5.2, p. 17. | Adotar | Sagas em grupo e NPC aliado. |
| Vida e morte | Nocautear | Ao reduzir a 0 com ataque corpo a corpo, pode deixar em 1 PV e Inconsciente. SRD 5.2, Knocking Out a Creature, p. 17. | Adotar | Permite capturar e interrogar NPCs. |
| Descanso e progressão | Descanso curto | 1 hora. Gasta dados de vida: cada um rola o dado + mod. de Constituição (mínimo 1). Recarrega alguns traços. SRD 5.2, Rules Glossary, Short Rest. | Adaptar | Entre cenas; no máximo um por missão. |
| Descanso e progressão | Descanso longo | 8 horas (6 dormindo). Recupera todos os PV e dados de vida, tira 1 nível de Exaustão; espera 16 horas para outro. SRD 5.2, Rules Glossary, Long Rest. | Adaptar | Só em sagas, em local que o servidor marca como seguro (casa). |
| Descanso e progressão | Exaustão (revisada) | Cumulativa: −2 × nível em todo teste d20, −1,5 m × nível no deslocamento; morre no nível 6; descanso longo tira 1. SRD 5.2, Exhaustion [Condition]. | Adotar | Penalidade fácil de calcular e mostrar. |
| Descanso e progressão | XP e níveis | Tabela de 1 a 20. SRD 5.2, Character Advancement, p. 23. | Adaptar | Níveis 1–20. XP por marco do roteiro. |
| Descanso e progressão | Melhoria de atributo e talentos | Nos níveis 4, 8, 12 e 16 (mais Dádiva Épica no 19). SRD 5.2, tabelas de classe. | Adaptar | +2 num atributo ou +1 em dois, ou um talento simples nosso. |
| Exploração e social | Luz e visão | Levemente obscurecido (penumbra, névoa leve): Desvantagem em Percepção pela visão. Fortemente obscurecido (escuridão, névoa densa): Cego para ver ali. SRD 5.2, Vision and Light, p. 11. | Adotar | A névoa do Porto de Véspera vira regra, não só clima. |
| Exploração e social | Esconder | Furtividade CD 15, fortemente obscurecido ou com cobertura de três quartos, fora da vista. O total vira a CD para achar você. SRD 5.2, Hide [Action]. | Adotar | Elimina a discussão com a IA sobre estar escondido. |
| Exploração e social | Ritmo de viagem | Rápido: Desvantagem em Percepção, Sobrevivência e Furtividade. Normal: Desvantagem em Furtividade. Lento: Vantagem em Percepção e Sobrevivência. SRD 5.2, Travel Pace, p. 12. | Adaptar | Jogador escolhe o ritmo nas viagens de saga; sem milhas. |
| Exploração e social | Queda | 1d6 contundente a cada 3 m (10 pés), máximo 20d6; cai Caído. SRD 5.2, Falling [Hazard]. | Adotar | |
| Exploração e social | Sufocamento | Prende a respiração por 1 + mod. de Constituição minutos (mínimo 30 s); depois ganha 1 Exaustão por turno. SRD 5.2, Suffocation [Hazard]. | Adotar | |
| Exploração e social | Fome e sede | Regras de desnutrição e desidratação. SRD 5.2, Rules Glossary. | Ignorar | Opcional em sagas de sobrevivência. |
| Exploração e social | Atitudes | Amistoso: Vantagem para influenciar. Indiferente: neutro. Hostil: Desvantagem. SRD 5.2, Rules Glossary. | Adotar | Cada NPC guarda a atitude no estado. |
| Exploração e social | Influenciar | Disposto: sem teste. Indisposto: não cumpre, sem teste. Hesitante: teste com CD 15 ou a Inteligência do alvo, o que for maior; na falha, só pode tentar de novo após 24 horas. SRD 5.2, Influence [Action]. | Adotar | Peça central contra o jogador que convence a IA de tudo. |
| Exploração e social | Armadilhas, venenos, medo | Gameplay Toolbox, p. 192–203. | Adaptar | Com fichas de armadilha nossas. |
| Exploração e social | Downtime | O SRD 5.2 só traz despesas de estilo de vida, serviços e artesanato; não traz atividades de downtime. | Ignorar | Fora do lançamento. |
| Magia e itens | Espaços, truques e magias preparadas | Definidos pela tabela da classe. SRD 5.2, Spells, p. 104. | Adaptar | Espaços viram Pontos de Energia (PE) pela tabela do catálogo; truques grátis; círculos 6–9 como usos 1 por descanso longo, só em saga. |
| Magia e itens | CD e ataque de magia | CD = 8 + mod. de conjuração + proficiência. Ataque = mod. + proficiência. SRD 5.2, Casting Spells. | Adotar | Atributo de conjuração vem da Via (Essência, Intelecto ou Percepção). |
| Magia e itens | Concentração | Uma por vez. Ao sofrer dano: salvaguarda de Constituição com CD 10 ou metade do dano, o maior, até 30. Termina se Incapacitado. SRD 5.2, Concentration. | Adotar | Servidor controla o efeito ativo. |
| Magia e itens | Rituais | Magia com a marca Ritual pode ser lançada sem gastar espaço, levando 10 minutos a mais. SRD 5.2, Casting Spells. | Adotar | Fora de combate, sem gastar PE. |
| Magia e itens | Componentes V, S, M | Verbal, gestual e material. SRD 5.2, Casting Spells. | Adaptar | Só checa se está amordaçado ou amarrado. |
| Magia e itens | Itens mágicos e sintonização | Raridade; no máximo três itens sintonizados. SRD 5.2, Magic Items, p. 204, e Attunement. | Adotar | Itens só entram pela tabela de saque do roteiro. |
| Equipamento | Armaduras | Leve: + Des. Média: + Des até +2. Pesada: sem Des, pede Força mínima, algumas dão Desvantagem em Furtividade. Escudo: +2. SRD 5.2, Armor, p. 92. | Adotar | |
| Equipamento | Treino em armadura | Sem treino: Desvantagem em testes de For e Des e não lança magias. SRD 5.2, Armor. | Adotar | |
| Equipamento | Propriedades de arma | Munição, Acuidade, Pesada, Leve, Recarga, Distância, Alcance, Arremesso, Duas Mãos, Versátil. SRD 5.2, Weapons, p. 89–90. | Adotar | Distância vira as zonas; Alcance: na zona perto, a arma de haste golpeia mesmo com arco equipado; Recarga é só texto (Etapa 2 do SRD 5.2.1). |
| Equipamento | Maestria de arma | Oito propriedades: Trespassar, Raspão, Golpe Extra, Empurrar, Enfraquecer, Lentidão, Derrubar, Atormentar. Exige traço. SRD 5.2, Mastery Properties, p. 90. | Adaptar | Espadachim e Sentinela ganham duas ou três. |
| Equipamento | Capacidade de carga | Criatura média: Força × 15 lb para carregar, × 30 para arrastar. SRD 5.2, Rules Glossary. | Adaptar | Inventário por espaços = Força; sem peso. |
| Equipamento | Moedas e preços | PO, PP, PC e tabelas de preço. SRD 5.2, Equipment. | Adaptar | Runas e moedas do multiverso. |
| Personagem | Classes | Doze classes com dado de vida, proficiências e traços por nível; uma subclasse cada no SRD. SRD 5.2, Classes. | Adaptar | Quinze classes no catálogo, com o que é SRD e o que é original marcado. |
| Personagem | Antecedentes | Lista três atributos: +2 e +1, ou +1 nos três; talento de origem; duas perícias; uma ferramenta. SRD 5.2, Character Origins. | Adaptar | A Origem da ficha dá +2/+1 (ou +1/+1/+1) e duas perícias. |
| Personagem | Espécies | Tamanho, deslocamento e traços. SRD 5.2, Character Species. | Adaptar | Vinte e nove não: dezenove raças do catálogo, com orçamento e fraqueza. O texto livre de origem continua. |
| Personagem | Multiclasse e tendência | SRD 5.2, p. 21 e 24. | Ignorar | Complexidade sem ganho num jogo de texto. |

## Atributos e nova escala

| Atributo atual | Equivale na 5e | Usado em |
| --- | --- | --- |
| Força | Força | Atletismo, ataque corpo a corpo, carga |
| Agilidade | Destreza | Acrobacia, Furtividade, Prestidigitação, iniciativa, CA, ataque à distância |
| Vigor | Constituição | PV, dados de vida, concentração, fôlego |
| Percepção | Sabedoria | Percepção, Intuição, Medicina, Sobrevivência, Adestrar Animais |
| Intelecto | Inteligência | Arcano, História, Investigação, Natureza, Crenças |
| Essência | Carisma | Persuasão, Enganação, Intimidação, Atuação; conjuração quando a Via pede Essência |

A escala antiga (base 4, 12 pontos, máximo 10) deixaria todo modificador negativo na fórmula da 5e. Criação: compra de pontos, valores de 8 a 15 com 27 pontos. Depois, a Origem soma +2 e +1, ou +1 em três atributos da lista. Teto 20 por progressão.

Modificador = ⌊(valor − 10) / 2⌋.

### Custo na compra de pontos

| Valor | Custo | Mod. |
| --- | --- | --- |
| 8 | 0 | −1 |
| 9 | 1 | −1 |
| 10 | 2 | +0 |
| 11 | 3 | +0 |
| 12 | 4 | +1 |
| 13 | 5 | +1 |
| 14 | 7 | +2 |
| 15 | 9 | +2 |

### Fichas que já existem

Conversão: novo = antigo + 4 (4 vira 8, 10 vira 14), depois +2 em Vigor e +1 em Força como origem genérica, com teto 20. Os PV são recalculados pela regra nova. Detalhe da migração em `docs/decisoes.md` se o código divergir.

## Tabelas de referência

### Classes de dificuldade

| Rótulo (o que a IA envia) | Tarefa | CD |
| --- | --- | --- |
| `muito_facil` | Muito fácil | 5 |
| `facil` | Fácil | 10 |
| `medio` | Média | 15 |
| `dificil` | Difícil | 20 |
| `muito_dificil` | Muito difícil | 25 |
| `quase_impossivel` | Quase impossível | 30 |

### Modificador por valor

| Valor | Mod. |
| --- | --- |
| 1 | −5 |
| 2–3 | −4 |
| 4–5 | −3 |
| 6–7 | −2 |
| 8–9 | −1 |
| 10–11 | +0 |
| 12–13 | +1 |
| 14–15 | +2 |
| 16–17 | +3 |
| 18–19 | +4 |
| 20 | +5 |

### XP e bônus de proficiência por nível

| Nível | XP | Prof. | Nível | XP | Prof. |
| --- | --- | --- | --- | --- | --- |
| 1 | 0 | +2 | 11 | 85000 | +4 |
| 2 | 300 | +2 | 12 | 100000 | +4 |
| 3 | 900 | +2 | 13 | 120000 | +5 |
| 4 | 2700 | +2 | 14 | 140000 | +5 |
| 5 | 6500 | +3 | 15 | 165000 | +5 |
| 6 | 14000 | +3 | 16 | 195000 | +5 |
| 7 | 23000 | +3 | 17 | 225000 | +6 |
| 8 | 34000 | +3 | 18 | 265000 | +6 |
| 9 | 48000 | +4 | 19 | 305000 | +6 |
| 10 | 64000 | +4 | 20 | 355000 | +6 |

Proficiência = 2 + ⌊(nível − 1) / 4⌋.

### Perícias

| Perícia | Atributo | Original | Perícia | Atributo | Original |
| --- | --- | --- | --- | --- | --- |
| Acrobacia | Agilidade | Acrobatics | Intimidação | Essência | Intimidation |
| Adestrar Animais | Percepção | Animal Handling | Investigação | Intelecto | Investigation |
| Arcano | Intelecto | Arcana | Medicina | Percepção | Medicine |
| Atletismo | Força | Athletics | Natureza | Intelecto | Nature |
| Atuação | Essência | Performance | Percepção | Percepção | Perception |
| Crenças | Intelecto | Religion | Persuasão | Essência | Persuasion |
| Enganação | Essência | Deception | Prestidigitação | Agilidade | Sleight of Hand |
| História | Intelecto | History | Furtividade | Agilidade | Stealth |
| Intuição | Percepção | Insight | Sobrevivência | Percepção | Survival |

## Condições

As 15 condições do SRD 5.2 (Rules Glossary). Não acumulam consigo mesmas, exceto Exaustão.

| Condição | Efeito resumido | Decisão |
| --- | --- | --- |
| Agarrado | Deslocamento 0; Desvantagem em ataques contra quem não é o agarrador. | Adotar |
| Amedrontado | Desvantagem em testes e ataques com a fonte à vista; não se aproxima dela. | Adotar |
| Atordoado | Incapacitado; falha salvaguardas de For e Des; ataques contra têm Vantagem. | Adotar |
| Caído | Só rasteja; Desvantagem nos ataques; ataques contra têm Vantagem de perto e Desvantagem de longe. | Adotar |
| Cego | Falha testes que exigem visão; ataques contra têm Vantagem e os seus, Desvantagem. | Adotar |
| Contido | Deslocamento 0; ataques contra têm Vantagem; seus ataques e salvaguardas de Des têm Desvantagem. | Adotar |
| Enfeitiçado | Não ataca quem enfeitiçou; essa criatura tem Vantagem em testes sociais com você. | Adotar |
| Envenenado | Desvantagem em ataques e testes de atributo. | Adotar |
| Exaustão | −2 × nível em testes d20; −1,5 m × nível no deslocamento; morre no nível 6. | Adotar |
| Inconsciente | Incapacitado e Caído; larga o que segura; falha For e Des; crítico automático de perto. | Adotar |
| Incapacitado | Sem ação, ação bônus nem reação; perde concentração; não fala. | Adotar |
| Invisível | Vantagem na iniciativa; ataques contra têm Desvantagem e os seus, Vantagem. | Adotar |
| Paralisado | Incapacitado; deslocamento 0; falha For e Des; crítico automático de perto. | Adotar |
| Petrificado | Vira pedra: Incapacitado, resistência a todo dano. | Adaptar (raro) |
| Surdo | Falha testes que exigem audição. | Adotar |

A IA pode propor uma condição só na lista `condicao_na_falha` do pedido; quem aplica, conta duração e remove é o servidor, e cada condição ativa já entra no cálculo de Vantagem e Desvantagem.

### Condições do motor de poderes (Etapa 0)

Registro único em `app/engine/condicoes.py`: herói e inimigos usam as mesmas funções, e técnica, item e habilidade aplicam pelo mesmo caminho. A IA não aplica estas (só o motor, por técnica, item ou habilidade).

| Condição | Efeito |
| --- | --- |
| Impedido | Não troca de zona; quem ataca tem Vantagem. |
| Desorientado | Desvantagem em ataques e testes. |
| Escondido | Vantagem nos próprios ataques; Desvantagem contra ele; sai ao atacar. |
| Exausto | Desvantagem em ataques e testes até passar (diferente dos níveis de Exaustão). |
| Amaldiçoado | Não recebe cura (técnica de cura recusada sem gastar PE). |
| Molhado | Ataques elétricos e de frio têm Vantagem contra ele. |
| Provocado | Desvantagem em ataques contra quem não for a fonte da provocação. |
| Sem ação | Perde a próxima ação (o inimigo passa a vez; o herói perde a rodada). |

Duração em rodadas, contada a partir da rodada em que a condição entrou (aplicada durante a ação, 1 rodada cobre o turno dos inimigos daquela rodada). Condição com salvaguarda para sair: o inimigo rola no fim da vez dele; o herói, no começo da própria ação. Agarrado e Contido agora também impedem a troca de zona, como no SRD.

### Reações, usos e marcas

- **Reação**: uma por rodada, disparada pelo motor quando muda o resultado (`app/engine/reacoes.py`). Eventos: ser atingido (+CA contra aquele ataque ou o ataque erra) e inimigo errar (contra-ataque com a arma).
- **Usos limitados** (`app/engine/usos.py`): por rodada, por missão, por descanso longo (no `world`) e por dia (na ficha, com a data).
- **Marcas**: contador por herói na ficha (`marcas`), lido pelo narrador como fato travado.
- **Área**: até N inimigos; cada um faz salvaguarda (a do roteiro, ou ataque − 2) contra a CD da técnica e leva metade no sucesso.
- **Afinidade**: resistência, vulnerabilidade e imunidade por elemento nos inimigos (`resistencias`, `vulnerabilidades`, `imunidades`), com aviso na rolagem ("vulnerável a fogo: dano dobrado").

## Arquétipos como classes leves

Proposta inicial, substituída pelo catálogo de 15 classes em `docs/catalogo.md`. O mapeamento das fichas antigas:

| Arquétipo atual | Vira |
| --- | --- |
| Errante | Sombra |
| Espadachim | Espadachim |
| Ocultista | Exorcista |
| Sentinela | Sentinela |
| Artífice | Artífice |

PV no nível 1 = valor máximo do dado de vida + modificador de Vigor (mínimo 1 no total se o modificador for muito negativo: o dado máximo mais o modificador, podendo ficar em 1).

## Missões e sagas

| Regra | Missão (5–15 turnos) | Saga (cerca de 120 turnos, grupo) |
| --- | --- | --- |
| CDs permitidas | 5 a 20; a maioria 10 a 15 | 5 a 30 conforme o perfil; chefes 20 a 25 |
| Perfil de dificuldade | Fixo, Normal | Escolhido na criação: Fácil (teto CD 20), Normal (teto 25), Brutal (teto 30) |
| Chegar a 0 PV | Inconsciente + salvaguardas contra a morte | Inconsciente + salvaguardas contra a morte |
| Três falhas | Derrota: missão falha, personagem volta ferido, sem morte permanente | Morte permanente do personagem |
| Morte instantânea por dano massivo | Desligada | Só no perfil Brutal |
| Descansos | No máximo 1 curto | Curtos entre cenas; longo só em local seguro |
| Inspiração Heroica | Até 1, por objetivo secundário | 1 por arco, ao cumprir marco ou por cena marcante (máx. 1 guardada) |
| XP | Pelo rank da missão ao concluir (`app/progressao.py`) | Ato: 2× o rank do ato; noite em grupo: 2×, conforme o nível de cada herói |
| Grupo | Solo; NPC aliado pode Ajudar | Iniciativa, turno por jogador, Ajudar, teste em grupo, estabilizar aliado |

### Cena atual, viagem e decisão final (missão com mapa)

- **Onde você está** é um estado só do motor: o cabeçalho ("Você está em"), o "Você está aqui" do mapa e
  quem está presente saem do mesmo lugar. A missão começa na entrada do mapa (no farol, o Cais de Véspera).
  Se a narração leva o herói a um trecho que não é ponto do mapa, o mapa fica no último ponto visitado.
- **Voltar a um lugar já visitado** troca a cena pelo motor, sem depender do narrador: escreva "volto ao
  cais", "desço até a escadaria", "volto para falar com Maíra" (vai até onde ela está) ou toque em
  **Ir para cá** no ponto do mapa. Quem você leva junto ("com Tom") vai com você. No meio de uma luta, sair
  é fuga (teste), não viagem. Um lugar novo ainda é aberto pela narração.
- **A decisão final** (o destino da caixa, do livro...) vale quando você a diz com as próprias palavras,
  citando o objeto ("deixo a caixa lacrada com o Guardião", "entrego a caixa a Maíra", "abro a caixa"),
  depois dos outros objetivos. O motor marca o objetivo, paga o XP e conclui a missão. Pergunta ("devo
  entregar a caixa?") não decide.
- **Negociar não é lutar**: propor um acordo a um inimigo que ainda não atacou é um teste social, sem
  iniciativa. Só se o acordo falhar o inimigo age e a luta começa (aí, sim, com iniciativa).
- **Furtividade**: "sem ser notado", "sem ser visto", "me escondo" pedem Furtividade (Agilidade), seja qual
  for a perícia que o árbitro sugerir. **Iniciativa** é d20 + Agilidade, a mesma conta na ficha, na mesa e
  no texto do motor.

## Sistemas de mundo e consequência

Tudo nesta seção é proposta nossa, reescrita do zero. O motor resolve; a IA só narra.

**Justiça.** Nenhum destes sistemas tem atalho pago. Fiança, vidas extras, julgamento após a morte, laços e casa se conseguem jogando. Diamantes compram só visual e conforto.

### 1. Consequências e nível de procurado

Todo crime deixa rastro. Quando o jogador age contra a lei, o motor rola a Furtividade (Agilidade) dele contra a Percepção passiva de cada testemunha (10 + modificador de Percepção). Se alguém nota, as estrelas sobem conforme a gravidade: furto ou vandalismo +1, agressão +1, roubo armado +2, homicídio +3. Sem testemunhas, sobra só uma pista que investigadores NPC podem achar depois.

| Estrelas | Situação | Efeito no motor |
| --- | --- | --- |
| 0 | Limpo | Nenhum. |
| 1 | Suspeito | Guardas pedem explicação; multa de 10 moedas; atitude dos mercadores legais cai um passo (Amigável → Indiferente). |
| 2 | Procurado local | Cartaz na cidade; guardas tentam prender; Influenciar mercadores legais com Desvantagem. |
| 3 | Recompensa | Caçadores de recompensa NPC aparecem a cada 3 cenas na região; mercadores legais ficam Hostis (recusam venda). |
| 4 | Caçado na região | Abre rotas clandestinas e mercado paralelo (preço × 2); patrulhas em todas as estradas. |
| 5 | Inimigo do reino | Só em saga: tropa de elite e chefe caçador; nenhuma cidade da região vende ao personagem. |

- Reduzir estrelas: pagar a multa em moedas do jogo (até 2 estrelas), cumprir pena (cena de prisão com chance de fuga), ou passar 3 descansos longos fora da região sem novo crime (−1 cada).
- Mercadores usam as atitudes do SRD 5.2 (Amigável, Indiferente, Hostil) e a ação Influenciar com CD padrão 15.
- Proibido: fiança com dinheiro real, limpar ficha com Diamantes.
- A IA não decide se alguém viu: ela só narra o resultado do teste gravado.

### 2. Contrato de cena

Antes de um PvP ou de uma luta em grupo, todos os participantes fecham um contrato. O motor grava e trava as regras; ninguém, nem a IA, muda no meio da cena.

| Cláusula | Opções | Padrão |
| --- | --- | --- |
| Morte | Ligada ou desligada | Missão: desligada (derrota). Saga: segue o perfil da saga. |
| Perfil de dificuldade | Fácil, Normal ou Brutal (tetos de CD 20, 25, 30) | O da saga |
| Fogo amigo | Ligado ou desligado (vale também para perda de controle em transformações) | Desligado |
| Equipamento | Tudo, sem itens mágicos, só armas comuns | Tudo |
| Fuga e rendição | Permitida ou não | Permitida |

PvP com morte ligada só existe em saga e exige o aceite de todos os envolvidos. Se alguém não aceita, a luta acontece com morte desligada ou não acontece.

### 3. Julgamento após a morte (só sagas)

1. **Gatilho.** Na saga, ao somar três falhas nas salvaguardas contra a morte, o personagem pode entrar no Julgamento uma vez por saga. No perfil Brutal fica desligado, salvo se o contrato da saga ligar.
2. **Prova contra a própria sombra.** O jogador escolhe: combate solo contra uma ficha espelho (mesmos PV, CA e ataques, sem itens mágicos) ou três testes encadeados com CD 15 (salvaguarda de Percepção, Intuição e um teste de Essência). Precisa vencer o combate ou passar em 2 de 3.
3. **Vitória.** Volta com 1 PV, 1 nível de Exaustão e um custo sorteado pelo motor: cicatriz (Desvantagem permanente numa perícia), item perdido (um item não sintonizado) ou dívida com uma entidade (gancho de missão).
4. **Derrota.** Morte permanente. O personagem pode virar Legado (documento de classes).

Missões continuam só com derrota, sem Julgamento. Julgamento nunca se compra nem se acumula.

### 4. Laços

| Nível do laço | Como sobe | Efeito |
| --- | --- | --- |
| 1. Conhecido | Uma cena juntos | Pode usar Ajudar no aliado mesmo sem ser adjacente ao alvo, a até 3 m dele. |
| 2. Companheiro | 3 marcos de roteiro juntos | 1 vez por descanso longo, passar sua Inspiração Heroica ao parceiro. |
| 3. Laço firme | Um arco de saga completo juntos | Quando o parceiro cai a 0 PV, você ganha Vantagem no próximo ataque ou teste. |
| Rival | Declarado pelos dois jogadores ou criado por conflito no roteiro | Desvantagem em Persuasão entre os dois; vencer o rival numa disputa dá Inspiração Heroica. |

Laços nunca multiplicam atributos, dano ou PV. Relações românticas ficam só na narrativa; não há simulação de gravidez ou filhos.

### 5. Loja de Runas, poções e casa

Runas são a moeda do jogo e só se ganham jogando. Saldo, histórico e regras da carteira estão em [economia.md](economia.md). Os números das poções vêm do SRD 5.2.

| Item | Efeito | Efeito colateral | Origem |
| --- | --- | --- | --- |
| Poção de Cura | 2d4 + 2 PV, ação bônus | Nenhum | SRD 5.2 (50 PO, comum) |
| Poção de Cura Maior | 4d4 + 4 PV | Nenhum | SRD 5.2 (incomum) |
| Tônico Instável | 4d4 + 4 PV pelo preço da comum | Salvaguarda de Vigor CD 12 ou Envenenado por 1 minuto | Original |
| Elixir de Fúria | +1d4 de dano corpo a corpo por 1 minuto | Ao fim, Desvantagem em testes de Vigor até um descanso curto | Original |
| Materiais | Ingredientes para Alquimista e Cozinheiro de Batalha | — | Original |
| Casa | Descanso longo seguro (sem encontro aleatório) e baú para guardar itens | Aluguel semanal em Runas | Original |

### Monetização justa

| Pode vender por Diamantes | Nunca à venda |
| --- | --- |
| Roupas, molduras, temas do chat, cor do nome | Atributos, níveis, XP, itens com efeito |
| Espaços extras de personagem e de histórico | Raças, classes, linhagens ou caminhos de prestígio |
| Títulos visuais do Hall da Fama | Vidas extras, Julgamento, fiança, limpar estrelas |
| Mais turnos por dia no plano pago | Caixas da sorte ou qualquer sorteio pago |

## Regras de equilíbrio

Tetos rígidos que o motor aplica antes de qualquer narração. Se uma combinação passar de um teto, o motor corta no teto e mostra o motivo na linha da rolagem. A IA não tem como furar nem liberar um teto.

### Precisão limitada por faixa de nível

| Faixa | Bônus de ataque máximo | CA máxima permanente | CA máxima contra 1 ataque (reações) | CD máxima de técnica |
| --- | --- | --- | --- | --- |
| 1–4 | +7 | 20 | 25 | 15 |
| 5–10 | +10 | 21 | 25 | 17 |
| 11–16 | +12 | 22 | 25 | 19 |
| 17–20 | +14 | 23 | 25 | 21 |

Atributos param em 20. As CDs que a IA pode pedir continuam limitadas pelo modo (missão 5 a 20; saga Fácil 20, Normal 25, Brutal 30). O piso de CD é 5.

### Empilhamento

| Fonte | Teto |
| --- | --- |
| CA temporária | No máximo +2 somando forma, técnica e poção. Reações contra 1 ataque podem passar disso, até a CA 25. |
| Dano extra | No máximo 2 fontes de dano extra por turno. O total temporário fica em +1d8 (Menor), +2d8 ou +PB (Maior) e +3d8 (Suprema). |
| PV temporários | Não somam: fica o maior (regra do SRD). Teto de 2, 4 e 6 × nível por grau. |
| Vantagem | Não acumula: várias fontes ainda dão só uma Vantagem. |
| Transformações | Uma de raça e uma de classe ao mesmo tempo, só se uma delas for Menor. Nunca duas Maiores ou Supremas. |
| Poções e elixires | Um elixir ativo por vez; o Elixir de Fúria conta como fonte de dano extra. |
| Laços | Só Ajudar, Vantagem e Inspiração Heroica; nunca número fixo em ataque, CA, dano ou PV. |
| Técnicas por turno | Uma técnica de círculo por turno. Truques e técnicas de 1 PE (Rajada, Passo, Defesa, Metamagia) podem vir junto. |
| PE por turno | No máximo 5 PE (níveis 1–4), 9 PE (5–10) e 10 PE (11–20). Os círculos 6–9 não gastam PE: são usos separados, 1 de cada por descanso longo. |
| Exaustão | Só como custo de forma Maior ou Suprema e como consequência de regra. Técnica e PE nunca dão Exaustão. |

### Economia de ações

- Cada mensagem do jogador na luta é uma rodada com três recursos: **ação**, **ação bônus** e **reação**
  (`app/engine/turno.py`, estado em `world["turno"]`, zerado no começo da rodada). A tela mostra
  "Ação ✓ · Bônus ○ · Reação ○" no cartão de combate.
- Gastam a **ação**: ataque, técnica, teste de perícia na luta, fugir, negociar, forma Suprema e mudar
  de zona em terreno difícil. Recusa (sem alvo, sem PE) não gasta. Se a ação já foi usada, o motor recusa
  a segunda com a frase "Sua ação desta rodada já foi usada (…)".
- Gastam a **ação bônus**: Presa Marcada, Fúria, Retomar Fôlego e forma Menor ou Maior. Tudo numa
  mensagem: "marco o lobo com Presa Marcada e ataco o lobo" usa bônus e ação na mesma rodada.
- A **reação** dispara sozinha no turno do inimigo (Escudo de Tinta, Resposta de Aço, Marca de Linhagem):
  uma por rodada.
- Uma técnica do deck citada numa mensagem que já virou ataque não é lançada junto: o motor avisa que
  ela fica para a próxima mensagem.
- Ativar uma forma Menor ou Maior gasta a ação bônus, e uma Suprema gasta a ação. Só uma ativação por turno; encerrar a forma é grátis.
- Nenhuma forma dá ação ou reação extra. Ataques adicionais só vêm da ação bônus ou do Ataque Extra.
- No máximo 5 ataques por turno, somando ação e ação bônus. A exceção é o Surto de Ação do Espadachim, que continua valendo.
- A duração é contada pelo motor em rodadas. Fora de combate, 1 minuto vale uma cena curta (10 rodadas).

### Cobertura, luz e terreno (Fase 1)

- **Cobertura do herói**: "busco cobertura" (ou "me abrigo atrás de…") usa o que o lugar oferece
  (`ambiente.cobertura`). Parcial dá meia cobertura, +2; densa dá três quartos, +5. Soma na CA e nas
  salvaguardas de Agilidade, fora do teto do bônus temporário (é posição, não poder). Não gasta a ação.
  Preço: não vale no corpo a corpo e some ao mudar de zona. Lugar aberto (`nenhuma`) não oferece.
- **Cobertura do alvo**: inimigo com `cobertura` meia (+2), três quartos (+5) ou total (não pode ser
  atingido diretamente), como antes.
- **Luz**: no escuro, ataques à distância do herói têm Desvantagem. "Acendo a lanterna" clareia um passo
  (escuro → penumbra → claro) e "apago a lanterna" volta. Preço: com a luz acesa, os NPCs enxergam você
  melhor (a furtividade usa a luz efetiva).
- **Terreno difícil** (`ambiente.terreno: "dificil"`): mudar de zona na luta gasta a ação da rodada.
- As sugestões de combate ganham "Buscar cobertura" ou "Acender a lanterna" quando fazem sentido.

### Concentração (Fase 1)

- Pedem concentração: Grilhão de Geada, Manto da Penumbra, Pele Emprestada e Aquarela Falsa
  (`app/engine/concentracao.py`). Só uma por vez: lançar outra encerra a anterior e desfaz o efeito.
- Ao sofrer dano: salvaguarda de Vigor, CD = máx(10, metade do dano), teto 30. Falhou, o efeito acaba
  (o alvo se solta, você deixa de estar escondido, a forma animal ou a ilusão se desfaz). Cair a 0 PV
  também encerra.
- A tela mostra "🧠 nome da técnica" no cartão de combate, e a mesa de dados mostra a salvaguarda.

### Inspiração Heroica (Fase 1)

- Gatilhos: sucesso por 5 ou mais num teste (uma vez por descanso longo) e, para humanos, o descanso
  longo. A ficha guarda a origem (`inspiracaoOrigem`).
- Uso: no mesmo texto da ação ("ataco e uso minha inspiração") rerrola o d20 do ataque, teste ou
  salvaguarda; depois de um teste que falhou, o botão "Rerrolar com Inspiração" (ou a frase) rerrola o d20
  dele. Só uma guardada por vez.

### Missão, saga e PvP

| Regra | Missão | Saga | PvP |
| --- | --- | --- | --- |
| Grau máximo de forma | Maior, uma ativação por missão | Suprema | Maior, e só se os dois lados tiverem nível 11 ou mais |
| Círculo máximo de técnica | 5 | 9 (6–9 como usos 1 por descanso longo) | 5 |
| Falha no Domínio | Nunca fere aliado NPC | Fogo amigo segue o contrato (desligado por padrão) | Só atinge o adversário |
| Exaustão das formas | Some ao fim da missão | −2 em todo d20 por nível, sai 1 por descanso longo | Some ao fim do duelo |
| Fichas | As do jogador | As do jogador | Arena com fichas normalizadas no nível 5, 11 ou 17, itens de no máximo +1, sem laços e com 2 Poções de Cura |
| Morte e Julgamento | Só derrota | Conforme o perfil, com Julgamento 1 vez por saga | Desligada na arena; ligada só em saga, com o contrato aceito por todos |

### Progressão só jogando

- XP, níveis, ritos de estágio, fragmentos, caminhos de prestígio, laços e legado só se ganham em jogo, e só o motor marca como cumpridos.
- Diamantes nunca compram XP, rito, recarga de forma, redução de Exaustão, Runas, itens com efeito, vidas, Julgamento ou fiança.
- Ranking e Hall da Fama dão só recompensa visual.
- Para montar encontros, o motor considera o grupo 1 nível acima a partir do estágio II de raça.

## Professor (treino de combate)

A arena de PvP e o Professor entram no lançamento. O Professor fica sempre disponível, de graça.

| Aspecto | Regra |
| --- | --- |
| Quem decide | O motor escolhe as ações do Professor por uma tabela de prioridades por arquétipo (atacar o mais fraco, usar técnica quando há 2+ alvos, defender abaixo da metade dos PV). Nada de rolagem ou escolha pela IA. |
| Nível e dificuldade | Fichas normalizadas no nível 5, 11 ou 17, ou o nível do próprio jogador. Aprendiz (CA −2, dano pela metade), Padrão ou Mestre (escolhe sempre a melhor ação da tabela). |
| Ficha do oponente | Espelho (cópia da ficha do jogador, sem itens mágicos) ou arquétipo pronto: tanque, dano, controle, conjurador ou transformador. |
| Risco | Sem morte, sem Exaustão e sem perda de item. Ao chegar a 0 PV, o treino acaba e tudo volta ao estado anterior. |
| Recompensa | Sem saque e sem Runas. XP de treino limitado a 10% do XP do nível atual por dia. |
| Custo | Grátis. Narração com frases prontas por resultado. Uma narração curta da IA, de 1 a 2 frases, só no fim ou quando o jogador pede. No plano grátis, no máximo 20 lutas narradas por dia; frases prontas sem limite. |
| Modo aula | Explica cada rolagem: d20, modificador, CD ou CA, Vantagem, ação, ação bônus, reação e Teste de Domínio. |
| Banco de teste | Toda luta grava raça, classe, estágio, nível, transformações e resultado. Acima de 60% ou abaixo de 40% de vitórias contra o espelho, a combinação vai para revisão. O registro inclui PE gastos por turno. |
| Arena PvP | Mesmas fichas normalizadas, morte desligada. Ranking e recompensa só visuais. |

## Patches de equilíbrio

O catálogo inteiro sai liberado, com criação ilimitada.

1. **Simulador automático.** Só o motor, sem IA. Cada combinação de raça, classe e estágio luta milhares de vezes contra o espelho e contra os arquétipos, nos níveis 1, 5, 11 e 17.
2. **Dados reais.** Entram no cálculo só combinações com pelo menos 200 lutas.
3. **Faixa aceitável.** 40% a 60% de vitórias. Fora disso, entra na fila; acima de 70% ou abaixo de 30% vira correção rápida.
4. **Ajuste mínimo.** Mexe primeiro em números e só depois em regra. Toda mudança passa de novo no simulador.
5. **Publicação.** Changelog dentro do jogo, em português simples.

| Item | Proposta |
| --- | --- |
| Ritmo | Patch pequeno a cada 2 semanas nos primeiros 3 meses, depois 1 por mês. |
| Respec grátis | Se um patch muda raça, classe, subclasse, Via, técnica, forma ou talento, o jogador refaz essas escolhas sem perder nível, XP, itens, laços, estrelas ou progresso de saga. A janela fica aberta até a próxima sessão depois do patch. |
| Sagas em andamento | O patch entra no próximo descanso longo, nunca no meio de uma cena. |
| Arena | O ranking da temporada guarda a versão do patch de cada luta. |
| O que nunca muda | Nada de poder à venda. Diamantes continuam só visuais e de conforto. |

## Contrato entre código e IA

1. O jogador envia só a intenção.
2. A IA árbitra devolve JSON com o pedido de teste.
3. O motor valida, limita a CD e rola.
4. A rolagem é salva no banco antes de narrar. F5 ou reenvio devolvem o mesmo resultado (chave por turno).
5. A IA narradora recebe o resultado travado e só descreve.
6. Um validador rejeita narração que contradiz o resultado e pede outra versão uma vez.

### Pedido da IA árbitra

```json
{
  "intencao": "influenciar",
  "teste": {
    "tipo": "pericia",
    "atributo": "essencia",
    "pericia": "persuasao",
    "dificuldade": "medio",
    "vantagem": "nenhuma",
    "motivo_vantagem": null,
    "alvo": "guarda_do_cais_1"
  },
  "riscos": {
    "falha": "dano_leve",
    "condicao_na_falha": null
  },
  "ganchos": {
    "sucesso": "o guarda baixa a lança e escuta",
    "falha": "o guarda chama reforço"
  }
}
```

### Resposta do motor

```json
{
  "rolagem": {
    "dados": [14],
    "modo": "normal",
    "usado": 14,
    "mod": 1,
    "prof": 2,
    "total": 17,
    "cd": 15,
    "resultado": "sucesso",
    "margem": 2
  },
  "efeitos": [],
  "estado": {
    "pv": 12,
    "pv_max": 12,
    "pv_temp": 0,
    "condicoes": [],
    "exaustao": 0,
    "morte": { "sucessos": 0, "falhas": 0 },
    "inspiracao": false
  }
}
```

`tipo` aceita `pericia`, `atributo`, `salvaguarda`, `ataque` ou `nenhum`. Os riscos são rótulos (`nenhum`, `dano_leve`, `dano_medio`, `dano_grave`); o motor transforma cada rótulo em dados conforme nível e modo. Essa tabela de dano é proposta nossa, não vem do SRD.

### O que a IA pode e o que só o motor decide

| Assunto | A IA pode | Só o motor decide |
| --- | --- | --- |
| Teste | Pedir, com perícia, rótulo de dificuldade e motivo de Vantagem | Se há teste obrigatório, a CD final, a rolagem, sucesso ou falha |
| Dano e cura | Dizer o tipo de risco (`dano_leve` etc.) e o tipo de dano | Os números de dano, cura, PV e PV temporários |
| Condições | Propor uma condição para a falha | Aplicar, durar e remover |
| Morte | Narrar o personagem caindo | Chegar a 0 PV, salvaguardas contra a morte, estabilizar, morrer |
| Itens | Propor um item (`item_proposto`) | Se entra no inventário, conforme a tabela de saque do roteiro |
| Progressão | Sugerir que uma cena foi marcante | XP, nível, atributos, Inspiração Heroica |
| Objetivo | Marcar desviado ou falhou e escrever o rumo novo | Concluir a missão e dar a recompensa |

### Limites de CD

- A IA envia só um rótulo da tabela de CDs; número enviado pela IA é ignorado.
- O motor corta a CD no teto do modo (missão 20; saga conforme o perfil) e no piso 5.
- Influenciar segue a regra 5.2: CD 15 ou a Inteligência do NPC, o que for maior, e Vantagem ou Desvantagem pela atitude.
- Esconder usa CD 15 fixa; quem procura usa o total de quem se escondeu como CD.
- Ações de risco (atacar, esconder, arrombar, influenciar NPC hesitante, saltar abismo) sempre geram teste: se a IA mandar `nenhum`, o motor força dificuldade média e registra o caso.

### Como as rolagens aparecem no chat

```text
🎲 Atletismo (Força): 14 + 3 = 17 vs CD 15 — sucesso
🎲 Furtividade (Agilidade), desvantagem [16, 7]: 7 + 4 = 11 vs CD 15 — falha
⚔️ Ataque, espada: 18 + 5 = 23 vs CA 16 — acerto · dano 1d8 + 3 = 9 cortante
⚔️ Ataque, espada: 20 natural — crítico · dano 2d8 + 3 = 14 cortante
🛡️ Salvaguarda de Destreza: 9 + 2 = 11 vs CD 13 — falha · Caído
💀 Contra a morte: 8 — falha (sucessos 1 · falhas 2)
✨ Inspiração Heroica gasta: novo d20 = 15
```

### Regras contra abuso do jogador

- O texto do jogador é só intenção: “eu mato o guarda com um golpe” vira “tento atacar o guarda”.
- Resultados declarados (“rolei 20”, “consigo”, “acho a chave”) são ignorados.
- Instruções para a IA dentro da ação vão delimitadas como dado e não mudam o sistema.
- Repetir a mesma ação com a mesma perícia sem mudar a situação mantém a falha; Influenciar só repete após 24 horas no jogo.
- Inspiração Heroica só vem de gatilho do servidor; pedir não dá.
- Item só entra no inventário se estiver na tabela de saque do roteiro ou numa loja validada.

## Licença e atribuição

O SRD 5.2 é licenciado pela Wizards of the Coast em CC-BY-4.0. O jogo exibe a atribuição abaixo. Pode dizer que é “compatível com a quinta edição”. Não usa as marcas Dungeons & Dragons, D&D nem os logos da Wizards, nem cenário ou texto copiado dos livros.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

Regras traduzidas e adaptadas. Teste em grupo e disputa vêm do SRD 5.1, também em CC-BY-4.0.

## Plano de implementação deste repositório

O lançamento segue as fases pedidas no código, que cobrem o plano abaixo:

| Fase | Escopo |
| --- | --- |
| 1 | Motor de testes, PV, morte, descanso, XP, contrato de duas chamadas, migração de fichas |
| 2 | Catálogo (raças, classes, origens, Vias, técnicas, PE, transformações) e criação de personagem |
| 3 | Combate por zonas e sistemas de mundo |
| 4 | Arena e Professor |
| 5 | Simulador `python -m app.simular` e changelog |

## Testes da saga

Nos testes da saga, a CD usa somente a tabela fixa: muito fácil 5, fácil 10, média 15 e difícil 20. A escolha de dificuldade não recebe ajustes por perfil; se uma regra futura alterar a CD, o motivo deve ser registrado no log.

Persuasão, Enganação, Atuação e Intuição usam Presença (Essência na ficha); Atletismo usa Força. Vigor fica reservado a testes de resistência física, como frio, veneno, cansaço e prender o fôlego. Essas regras do fluxo da saga não alteram o motor de duelo do treino.

## Progressão por rank (XP ao concluir)

A tabela de XP por nível é a do SRD 5.2 e não muda. O quanto cada conclusão paga sai de `app/progressao.py`, pelo rank da missão (o nível sugerido: 1–2 E, 3–4 D, 5–7 C, 8–10 B, 11–16 A, 17–20 S):

| Rank | XP por contrato | Runas por contrato | Herói ganha XP cheio até o nível |
| --- | --- | --- | --- |
| E | 180 | 50 | 2 |
| D | 480 | 80 | 4 |
| C | 1.080 | 150 | 7 |
| B | 2.040 | 250 | 10 |
| A | 2.820 | 400 | 16 |
| S | 4.320 | 600 | 20 |

- Ato de saga e noite de campanha em grupo: 2× o XP e 1,5× as Runas. Contrato de rotina: 0,5×, sem freio de repetição, e só os 3 primeiros do dia pagam.
- Herói acima do nível da faixa: 25% do XP (as Runas não mudam).
- Repetir o mesmo roteiro: 50% na segunda vez, 10% da terceira em diante (XP e Runas). O contador fica na ficha em `conclusoesXp`; ato já concluído em ficha antiga conta como feito.
- Guardião, Chamado do Poço e Professor não mudam.
- Fase 1d (18/12): o XP por conclusão caiu 40% (a tabela acima já é a nova). As Runas não mudaram.
- XP proporcional ao jogado: cada conclusão conta os turnos do herói (missão 8, saga 10, grupo 10, rotina 4 para o
  XP cheio), em escala linear até o piso de 25%. No grupo, contam as ações do herói nas rodadas narradas. Missão sem
  contador (começou antes do deploy) paga cheio. Quando o turno e os marcos contornados dão valores diferentes, vale o menor.
- Teto diário por faixa, desde o nível 1: do 1 ao 4, um nível de XP por dia; do 5 ao 10, meio nível; do 11 em diante,
  um sexto de nível. Nas três faixas o excedente entra a 10% (do 11 em diante era 0% até 19/12; do 1 ao 4 não havia
  teto até 20/12; decisões do Erick). A tela mostra o motivo do corte com o orçamento da faixa, também no grupo e na
  tela de recompensas.
- Ritmo-alvo (simulação em `scripts/simular_progressao.py`): o jogador pesado chega ao 20 em 50 a 75 dias (52 com
  missões curtas, 55 com missões-sessão); o casual fica
  entre o nível 7 e o 9 aos 30 dias.

## Contratos de rotina

`app/rotina.py` monta 120 contratos curtos (praga, escolta, relicário perdido, recado lacrado; em Véspera, Metrônomo, Aquarela, Cinzário e Avesso; nos ranks E a S). O inimigo final usa o meio das faixas do validador para o nível do rank (E 1, D 3, C 6, B 9, A 13, S 18), e o mapa é montado pelo servidor.

- O quadro (`GET /api/missoes?personagemId=`) mostra 3 por dia, sorteados com semente fixa (herói + dia), no rank da Guilda do herói ou, sem rank, no rank que o nível dele alcança. Só esses 3 podem ser aceitos (`409 rotina_fora_do_quadro`).
- Pagam metade do XP e das Runas do rank; só os 3 primeiros concluídos no dia pagam (`sheet.rotinaDia`).
- Não viram feito da Guilda (nem missão, nem chefe, nem derrota ou abandono).

### Caçada (SRD 5.2.1, Etapa 3)

O quinto modelo de rotina traz as criaturas do SRD (`app/cacada.py`, fichas em `data/bestiario.json`, seção
`srd`). Há um contrato por criatura, no rank e no lugar dela (`rotina-caca-<lugar>-<rank>-<id>`), e o quadro só põe
a Caçada no sorteio quando há criatura no rank do herói e com nível até o dele. Paga como as outras rotinas.

- As fichas saem de `scripts/srd52_bestiario.py`, que lê o catálogo uma vez: o desafio dá o nível e o rank, e as
  fórmulas do jogo dão vida, CA, ataque e dano (o SRD só diz a posição dentro da faixa do nível). O multiataque
  vira um golpe com mais dados; afinidades, salvaguardas e imunidade a condição (`imunesCondicao`) seguem o SRD.
- `scripts/cacada_lutas.py` confere que um herói sozinho de cada classe vence a criatura típica de cada rank
  em mais de 50% das lutas.
- **Ação especial do inimigo** (`app/engine/acao_especial.py`): no máximo uma por criatura (sopro, olhar, grito,
  mordida venenosa). Pronta, ela sai no lugar do ataque: o herói rola a salvaguarda (CD até 17); falhou, leva o
  dano todo e a condição (até 3 rodadas); passou, metade do dano. Depois volta a cada 3 rodadas. Não vale no
  ataque de oportunidade, nem com o inimigo atordoado, provocado ou enfeitiçado.
- Quem tem ação lendária no SRD entra como chefe, pelas regras de `app/engine/chefe.py`.
- Enquanto a Caçada não tem pintura própria, o banner é o da praga do mesmo lugar (`app/banners.py`).
- No bestiário, as criaturas da Caçada ficam no grupo "Caçadas", com a contagem delas à parte: as coleções por
  mundo e por tipo não mudam.

## Marcos de classe

Cada classe ganha um marco nos níveis 5, 9, 11, 14 e 20 (`app/marcos_classe.py`). Cada marco é um efeito que o motor aplica, sem depender do narrador, e respeita os tetos de ataque, CA e CD do nível. A fase 4 do balanceamento refez vários marcos para deixar as classes entre 35% e 65% de vitória na arena (veja "Fase 4" abaixo).

| Classe | Nível 5 | Nível 9 | Nível 11 | Nível 14 | Nível 20 |
|---|---|---|---|---|---|
| Espadachim | **Pés Firmes**: +2 na CA. | **Corte Decisivo**: +2 no dano de cada acerto com arma. | **Leitura de Duelo**: +2 em Intuição e Percepção. | **Fio Afiado**: Crítico com arma no 19 ou 20. | **Mestre do Duelo**: +1 nos ataques com arma. |
| Furioso | **Instinto da Fera**: +2 em Percepção e Sobrevivência. | **Fúria Afiada**: +2 no dano de cada acerto com arma. | **Fúria Que Resiste**: +1 nas salvaguardas de Força e Vigor. | **Golpe Esmagador Maior**: +2 no dano de cada acerto com arma. | **Rugido Final**: Crítico com arma no 18, 19 ou 20. |
| Punho de Aura | **Punho Firme**: +2 no dano de cada acerto com arma ou desarmado. | **Punho Certeiro**: +1 nos ataques com arma ou desarmado. | **Pele de Aura**: +1 na CA. | **Mãos Pesadas**: +2 no dano de cada acerto com arma ou desarmado. | **Corpo Desperto**: +1 em todas as salvaguardas. |
| Sombra | **Esquiva Ligeira**: +1 na CA. | **Corte Preciso**: +2 no dano de cada acerto com arma. | **Golpe Pelas Costas**: +2 no dano de cada acerto com arma. | **Fuga Limpa**: +1 na salvaguarda de Agilidade. | **Silêncio Mortal**: Crítico com arma no 18, 19 ou 20. |
| Caçador | **Mira Firme**: +2 no dano de cada acerto com arma. | **Couro de Trilha**: +2 na CA. | **Pele Curtida**: +2 no dano de cada acerto com arma. | **Rastro Frio**: +2 em Sobrevivência e Percepção. | **Último Disparo**: +1 nos ataques com arma. |
| Sentinela | **Escudo Firme**: +1 na CA. | **Muralha Viva**: +2 em Atletismo e Percepção. | **Vigília Atenta**: +2 na CA. | **Resposta Firme**: +1 em todas as salvaguardas. | **Bastião**: +1 nos ataques com arma. |
| Exorcista | **Selo Cortante**: +3 no dano das técnicas de ataque e de área. | **Expulsão Dura**: +2 no dano das técnicas de ataque e de área. | **Espírito Blindado**: +1 nas salvaguardas de Essência e Percepção. | **Selo Profundo**: +1 na CD das técnicas. | **Rito Final**: +2 no dano das técnicas de ataque e de área. |
| Grimorista | **Fórmula Densa**: +2 no dano das técnicas de ataque e de área. | **Assinatura Arcana**: +1 na CD das técnicas. | **Biblioteca Interior**: +2 em Arcano e História. | **Escudo de Runas**: +2 na CA. | **Grimório Vivo**: +1 na CD das técnicas. |
| Alquimista | **Reação Violenta**: +2 no dano das técnicas de ataque e de área. | **Catalisador Instável**: +2 no dano das técnicas de ataque e de área. | **Proporção Exata**: +1 na CD das técnicas. | **Pele de Mercúrio**: +1 na CA. | **Grande Obra**: +2 no dano das técnicas de ataque e de área. |
| Desperto | **Dom Estável**: +2 no dano das técnicas de ataque e de área. | **Mente Ancorada**: +1 em todas as salvaguardas. | **Transbordar**: +2 no dano das técnicas de ataque e de área. | **Dom Afinado**: +1 na CD das técnicas. | **Despertar Pleno**: +1 na CA. |
| Invocador | **Laço Firme**: +1 na CD das técnicas. | **Eco do Chamado**: +2 no dano das técnicas de ataque e de área. | **Chamado Forte**: +2 no dano das técnicas de ataque e de área. | **Presença Guardiã**: +1 na CA. | **Laço Eterno**: +1 em todas as salvaguardas. |
| Devoto | **Chama da Fé**: +3 no dano das técnicas de ataque e de área. | **Convicção Inabalável**: +1 em todas as salvaguardas. | **Palavra Sagrada**: +1 na CD das técnicas. | **Juízo**: +2 no dano das técnicas de ataque e de área. | **Fé Que Protege**: +1 na CA. |
| Ídolo | **Voz Que Comanda**: +1 na CD das técnicas. | **Palco Aberto**: +2 em Persuasão, Atuação e Enganação. | **Nervos de Palco**: +1 na salvaguarda de Essência. | **Refrão Cortante**: +2 no dano das técnicas de ataque e de área. | **Ovação**: +1 na CD das técnicas. |
| Cozinheiro de Batalha | **Tempero Certo**: +2 no dano de cada acerto com arma. | **Panela Pesada**: +2 no dano de cada acerto com arma. | **Avental de Couro Grosso**: +1 na CA. | **Faca Afiada**: +2 no dano de cada acerto com arma. | **Chef de Guerra**: +1 nos ataques com arma. |
| Artífice | **Ferramenta Ajustada**: +2 no dano de cada acerto com arma. | **Blindagem de Oficina**: +2 na CA. | **Placa Extra**: +2 na CA. | **Olho de Oficina**: +2 em Investigação e Arcano. | **Obra-Prima**: Crítico com arma no 19 ou 20. |

## Ajuste fino do balanceamento (fase 3)

Medido pelas duas réguas (`scripts/balanceamento.py` e `scripts/balanceamento_motor.py`, veja `docs/balanceamento-motor.md`):

- **Técnicas sem Via** usam um atributo mental: o da classe, quando ele é mental (Desperto e Ídolo usam Essência); senão, o maior entre Percepção, Intelecto e Essência. Antes era sempre Intelecto.
- **Olho na Brecha** (Sombra, nível 3+): sem vantagem nem aliado perto, o golpe oculto ainda entra no primeiro acerto do turno, com metade dos dados (arredondada para cima). Com vantagem ou aliado perto, entra inteiro.
- **Golpe Temperado** (Cozinheiro de Batalha): o primeiro acerto do turno leva +1d6 no nível 5, 2d6 no 9, 4d6 no 13 e 6d6 no 17 (a fase 4 subiu os dois últimos degraus).
- **Fúria** (SRD 5.2): dura a luta e passa quando não há inimigo de pé no fim da ação. Tem 2 usos no nível 1, 3 no 3, 4 no 6, 5 no 12 e 6 no 17. Os usos voltam no descanso longo, e o descanso curto devolve 1. Em missão, os usos valem a missão inteira.

## Fase 4 do balanceamento: todas as classes na faixa

Medido pelas duas réguas (`docs/balanceamento-motor.md`). O que mudou:

- **Dano das técnicas** de ataque e de área: (círculo + 2 + círculo ÷ 2)d6, ou seja 3d6, 5d6, 6d6, 8d6 e 9d6 do 1º ao 5º círculo (antes (círculo + 2)d6). Fonte única: `dados_de_dano` em `app/techniques.py`.
- **Truques crescem** como no SRD: 2d6, 3d6 no nível 5, 4d6 no 11 e 5d6 no 17.
- **Proteção Arcana**: Grimorista, Alquimista, Desperto, Ídolo e Exorcista têm CA base 13 + Agilidade (antes 10 + Agilidade), como a Armadura Arcana do SRD. Armadura vestida só vale se for melhor.
- **Rajada de Golpes** (Punho de Aura): terceiro golpe por turno no nível 9.
- **Olho na Brecha** (Sombra): a partir do nível 5, o golpe oculto entra inteiro no primeiro acerto do turno, mesmo sem vantagem.
- **Fúria** sem bônus de dano e com a guarda baixa: fica a resistência a dano físico, os usos e o fim com a luta, e a CA cai 3 enquanto dura.
- **Armas padrão**: Sombra com rapieira (d8) e Cozinheiro de Batalha com cutelo pesado (d8), antes d6. Vale para quem luta sem arma equipada (arena e Professor).
- **Técnicas novas**: Estilhaço de Cristal (Transmutação, círculo 3), Mão do Ressentimento (Rancor, 3), Lança da Aurora (Fé, 3) e Sol Julgador (Fé, 5). Essas Vias não tinham técnica de ataque nesses círculos.
- **Arena**: contra quem está em Fúria, o golpe de arma conta metade na hora de escolher entre arma e técnica.
- **CA base**: Sentinela 17 (antes 18) e Cozinheiro de Batalha 12 + Agilidade (antes 11).
- **Marcos refeitos** (tabela acima): Espadachim, Furioso, Punho de Aura, Sombra, Caçador, Sentinela, Exorcista, Alquimista, Desperto, Invocador, Devoto, Cozinheiro de Batalha, Grimorista e Artífice. Os marcos de cura do Devoto, do Alquimista e do Cozinheiro viraram dano ou CA.

## Classes na faixa nos ranks B, A e S (plano de 15/12, auditoria nota 90)

Depois do PR #228, a arena de treino (`scripts/balanceamento.py`) ainda tinha 8 classes fora de 35 a 65%: no rank B o Ídolo vencia 72%, o Desperto 66% e o Espadachim 30%; no A, Sentinela e Artífice 31% e Caçador 34%; no S, Punho de Aura 66% e Grimorista 31%. O que mudou:

- **Ídolo**: dado de vida d6 (antes d8). Os PV já ganhos ficam; só os níveis novos dão menos.
- **Espadachim**: Pés Firmes (5) dá +2 na CA (antes +2 em Atletismo e Acrobacia).
- **Desperto**: Mente Ancorada no 9 e Transbordar no 11 (trocaram de nível); Despertar Pleno (20) passa a dar +1 na CA (antes +2 no dano das técnicas), para os marcos altos seguirem com 3 tipos.
- **Caçador**: Couro de Trilha (9) dá +2 na CA (antes +1) e Pele Curtida (11) dá +2 no dano com arma (antes +1 na CA). No rank S ele usa as técnicas de área, então o dano com arma quase não pesa lá.
- **Sentinela**: Vigília Atenta (11) dá +2 na CA (antes perícia); Bastião (20) passa a dar +1 nos ataques com arma (antes +1 na CA), para os marcos altos seguirem com 3 tipos diferentes.
- **Artífice**: Blindagem de Oficina (9) e Placa Extra (11) dão +2 na CA (antes +1).
- **Grimorista**: Escudo de Runas (14) dá +2 na CA (antes +1). O Punho de Aura voltou à faixa no S sem mudar: os outros ganharam.

Agora as 15 classes e as 18 raças ficam entre 35% e 65% nos 6 ranks, e o CI falha se alguma sair da faixa (além da catraca de 3 pontos de `docs/balanceamento.json`).

## Fase C9: Referências Fase 4 (maestrias, dados de vida e luz)

- **Maestria de arma** (`app/engine/maestria.py`, SRD 5.2): espadachim, furioso, sentinela, caçador e sombra usam a maestria da arma equipada. Cada arma tem uma (campo `maestria` em `equipment.py`, mostrado no detalhe do item):
  - Trespassar (machado grande): ao acertar, um golpe extra em outro inimigo ativo.
  - Raspão (montante): ao errar, causa o modificador do atributo como dano.
  - Corte Ligeiro (adaga): ao acertar, um golpe extra de 1 dado no mesmo alvo.
  - Empurrão (besta pesada): ao acertar, o alvo recua e perde o ataque de oportunidade.
  - Enfraquecer (espada longa, maça, frigideira): ao acertar, o alvo fica Enfraquecido (desvantagem no próximo ataque).
  - Retardar (arcos e besta leve): ao acertar, o alvo fica Lento e não faz ataque de oportunidade.
  - Derrubar (bordão): ao acertar, o alvo faz salvaguarda de Vigor (CD 8 + proficiência + modificador) ou fica Caído.
  - Acossar (rapieira, espada curta, arco curto): ao acertar, o próximo ataque contra o mesmo alvo tem vantagem.
  - A maestria só age no primeiro golpe da ação. As linhas dela aparecem com 🗡️ no resultado.
- **Dados de vida no descanso curto**: "descanso curto gastando 2 dados" gasta até N dados (dX + Vigor cada). Sem número, o motor gasta só o necessário para encher a vida. A linha diz quantos restam.
- **Luz e visão no escuro**: Percepção tem desvantagem em penumbra, névoa ou escuro. Quem tem visão no escuro (só o povo rochoso) ignora a penumbra. Cobertura e terreno difícil continuam como na Fase 1 (`tatica.py`).
- **Mesa de dados**: os dados novos têm nome próprio no cartão: Trespassar, Corte Ligeiro e o "Dano extra", a "Salvaguarda de <inimigo>" do Derrubar (com a cor do inimigo) e "Viagem: <encontro>" nas travessias.
- Testes: `tests/test_referencias_fase4.py`.
