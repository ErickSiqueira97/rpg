# SRD 5.2.1, Etapa 4: as magias por lote

Lista gerada de `data/srd52/filtro.json` (tipo `spells`), só `entra` e `adaptado`. O nome em português é a tradução
comunitária e é **provisório**: o nome no jogo segue a regra dos nomes originais e é aprovado pelo Erick no lote.
A coluna Papel é um palpite pelo `motivo`; confira o `motivo` inteiro antes de propor.

Papéis: **já existe** = o jogo já tem a técnica (não criar; no máximo pôr `origem_srd`); **ataque**, **área**,
**condição**, **cura, defesa e reação** = modos do motor (`app/techniques.py`, `MODOS`); **invocação** = Eco
Invocado do Invocador; **utilidade** = modo utilidade; **só cena** = o narrador conta, sem regra (pode nem virar técnica).

## Lote M1: Truques (círculo 0) (27)

Por papel: ataque 12, só cena 9, utilidade 6.

| SRD (index) | Nome provisório | Status | Papel (palpite) | Motivo do filtro |
|---|---|---|---|---|
| Shillelagh (`shillelagh`) | Bordão Místico | adaptado | utilidade | Troca o dado da arma e o atributo do ataque; o motor ainda não troca o dado da arma. |
| True Strike (`true-strike`) | Ataque Certeiro | adaptado | utilidade | Ataque com arma usando o atributo da Via; o motor precisa dessa troca de atributo. |
| Vicious Mockery (`vicious-mockery`) | Zombaria Viciosa | entra | ataque | Truque de dano; vira truque do jogo (2d6). Deixa Enfraquecido: desvantagem no próximo ataque. |
| Ray of Frost (`ray-of-frost`) | Raio de Gelo | entra | ataque | Truque de dano; vira truque do jogo (2d6). Deixa Lento, condição que o motor já tem. |
| Chill Touch (`chill-touch`) | Toque Arrepiante | entra | ataque | Truque de dano; vira truque do jogo (2d6). O bloqueio de cura já existe no motor. |
| Acid Splash (`acid-splash`) | Espirro Ácido | entra | ataque | Ácido em até dois alvos próximos; vira truque do jogo (2d6). |
| Dancing Lights (`dancing-lights`) | Globos de Luz | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Druidcraft (`druidcraft`) | Druidismo | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Eldritch Blast (`eldritch-blast`) | Rajada Mística | entra | ataque | Truque de dano; vira truque do jogo (2d6). O dano de energia já existe. |
| Elementalism (`elementalism`) | Elementalismo | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Fire Bolt (`fire-bolt`) | Raio de Fogo | entra | ataque | Truque de dano; vira truque do jogo (2d6). |
| Guidance (`guidance`) | Orientação | entra | utilidade | +1d4 num teste de perícia; o motor já soma dado de bônus em teste. |
| Light (`light`) | Luz | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. Luz e visão já são regra adotada. |
| Mage Hand (`mage-hand`) | Mãos Mágicas | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Mending (`mending`) | Consertar | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Message (`message`) | Mensagem | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Minor Illusion (`minor-illusion`) | Ilusão Menor | entra | utilidade | Ilusão; o jogo já tem (Aquarela Falsa): quem desconfia testa Investigação contra a CD. |
| Poison Spray (`poison-spray`) | Rajada de Veneno | entra | ataque | Truque de dano; vira truque do jogo (2d6). |
| Prestidigitation (`prestidigitation`) | Prestidigitação | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Produce Flame (`produce-flame`) | Criar Chamas | entra | ataque | Truque de dano; vira truque do jogo (2d6). Também serve de luz. |
| Resistance (`resistance`) | Resistência | adaptado | utilidade | +1d4 numa salvaguarda; o motor soma dado de bônus em teste, falta em salvaguarda. |
| Sacred Flame (`sacred-flame`) | Chama Sagrada | entra | ataque | Truque de dano; vira truque do jogo (2d6). |
| Shocking Grasp (`shocking-grasp`) | Toque Chocante | entra | ataque | Truque de dano; vira truque do jogo (2d6). Tira a reação do alvo (Sem ação já existe). |
| Sorcerous Burst (`sorcerous-burst`) | Explosão Feiticeira | entra | ataque | Truque de dano; vira truque do jogo (2d6). |
| Spare the Dying (`spare-the-dying`) | Estabilizar | entra | utilidade | Estabiliza quem está a 0 PV; estabilizar já é regra adotada. |
| Starry Wisp (`starry-wisp`) | Fagulha Estelar | entra | ataque | Truque de dano; vira truque do jogo (2d6). |
| Thaumaturgy (`thaumaturgy`) | Taumaturgia | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |

## Lote M2: Círculo 1 (56)

Por papel: ataque 7, condição 7, cura, defesa e reação 11, invocação 1, só cena 6, utilidade 21, área 3.

| SRD (index) | Nome provisório | Status | Papel (palpite) | Motivo do filtro |
|---|---|---|---|---|
| Bane (`bane`) | Perdição | adaptado | utilidade | -1d4 em ataques e salvaguardas por rodadas; o motor tem dado de bônus em teste, falta o negativo em ataque e salvaguarda. |
| Bless (`bless`) | Bênção | adaptado | utilidade | +1d4 em ataques e salvaguardas por rodadas; falta ao motor o dado de bônus em ataque e salvaguarda. |
| Chromatic Orb (`chromatic-orb`) | Orbe Cromática | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. O jogador escolhe o tipo. |
| Dissonant Whispers (`dissonant-whispers`) | Sussurros Dissonantes | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. O alvo foge uma zona. |
| Guiding Bolt (`guiding-bolt`) | Raio Guiador | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. O próximo ataque contra o alvo tem vantagem. |
| Inflict Wounds (`inflict-wounds`) | Infligir Ferimentos | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. |
| Magic Missile (`magic-missile`) | Mísseis Mágicos | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. Acerta sem rolar ataque. |
| Ray of Sickness (`ray-of-sickness`) | Raio Nauseante | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. Envenenado. |
| Animal Friendship (`animal-friendship`) | Amizade Animal | entra | condição | Aplica uma condição que o motor já tem. Enfeitiçado, só em fera. |
| Charm Person (`charm-person`) | Enfeitiçar Pessoa | entra | condição | Aplica uma condição que o motor já tem. Enfeitiçado. |
| Color Spray (`color-spray`) | Leque Cromático | entra | condição | Aplica uma condição que o motor já tem. Cego. |
| Ensnaring Strike (`ensnaring-strike`) | Golpe Constritor | entra | condição | Aplica uma condição que o motor já tem. Contido. |
| Grease (`grease`) | Área Escorregadia | entra | condição | Aplica uma condição que o motor já tem. Caído na zona. |
| Hideous Laughter (`hideous-laughter`) | Riso Histérico | entra | condição | Aplica uma condição que o motor já tem. Caído e Incapacitado. |
| Sleep (`sleep`) | Sono | entra | condição | Aplica uma condição que o motor já tem. Inconsciente. |
| Cure Wounds (`cure-wounds`) | Curar Ferimentos | entra | cura, defesa e reação | Cura; vira técnica de cura com a fórmula do círculo. |
| False Life (`false-life`) | Vitalidade Falsa | entra | cura, defesa e reação | PV temporários ou defesa; cabe no modo vigor. |
| Goodberry (`goodberry`) | Bom Fruto | entra | cura, defesa e reação | Cura; vira técnica de cura com a fórmula do círculo. Cura pequena, fora de combate. |
| Healing Word (`healing-word`) | Palavra Curativa | entra | cura, defesa e reação | Cura; vira técnica de cura com a fórmula do círculo. |
| Heroism (`heroism`) | Heroísmo | entra | cura, defesa e reação | PV temporários ou defesa; cabe no modo vigor. E deixa imune a Amedrontado. |
| Find Familiar (`find-familiar`) | Convocar Familiar | adaptado | invocação | Invocação; vira um Eco Invocado com números do motor, como os do Invocador. Um eco pequeno que dá a ação Ajudar. |
| Alarm (`alarm`) | Alarme | entra | utilidade | Avisa de intrusos no descanso; evita surpresa, que já é regra adotada. |
| Command (`command`) | Comando | entra | utilidade | Uma palavra de ordem; o jogo já tem o efeito de ordem (Voz de Bronze). |
| Create or Destroy Water (`create-or-destroy-water`) | Criar ou Destruir Água | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. Serve para apagar fogo; fome e sede não contam. |
| Detect Evil and Good (`detect-evil-and-good`) | Detectar o Bem e Mal | adaptado | utilidade | Fala de bem e mal; a tendência ficou de fora, então vira os tipos do bestiário (corruptor, celestial, fada, morto-vivo, elemental). |
| Detect Magic (`detect-magic`) | Detectar Magia | entra | utilidade | O motor sabe quais itens e efeitos são mágicos. |
| Detect Poison and Disease (`detect-poison-and-disease`) | Detectar Veneno e Doença | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Disguise Self (`disguise-self`) | Disfarçar-se | entra | cura, defesa e reação | Disfarce; entra como vantagem em Enganação, efeito que o motor já tem. |
| Divine Favor (`divine-favor`) | Auxílio Divino | entra | utilidade | Dano extra radiante na arma; o efeito de dano extra já existe. |
| Divine Smite (`divine-smite`) | Destruição Divina | entra | utilidade | Dano extra radiante ao acertar; o efeito de dano extra já existe. |
| Expeditious Retreat (`expeditious-retreat`) | Recuo Acelerado | adaptado | utilidade | Correr como ação bônus; em zonas vira uma troca de zona extra, que o motor ainda não dá. |
| Faerie Fire (`faerie-fire`) | Fogo das Fadas | entra | cura, defesa e reação | Revela invisíveis e dá vantagem contra o alvo; o motor já tem as duas coisas. |
| Feather Fall (`feather-fall`) | Queda Suave | entra | utilidade | Anula o dano de queda; queda já é regra adotada. |
| Floating Disk (`floating-disk`) | Disco Flutuante | entra | utilidade | Carrega peso; vira espaço de mochila extra, efeito que já existe. |
| Fog Cloud (`fog-cloud`) | Névoa Obscurecente | entra | utilidade | Neblina na zona: Cego para quem está dentro. |
| Hellish Rebuke (`hellish-rebuke`) | Repreensão Infernal | entra | cura, defesa e reação | Reação de dano de fogo; cabe no modo reação. Sai o 'infernal' do nome. |
| Hex (`hex`) | Bruxaria | entra | cura, defesa e reação | Dano extra necrótico e desvantagem num atributo; os dois efeitos já existem. |
| Hunter's Mark (`hunters-mark`) | Marca do Caçador | entra | utilidade | Dano extra contra a presa marcada; o efeito de dano extra já existe. |
| Identify (`identify`) | Identificação | entra | utilidade | O motor já guarda as propriedades de cada item. |
| Illusory Script (`illusory-script`) | Escrita Ilusória | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Jump (`jump`) | Salto | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Longstrider (`longstrider`) | Passos Longos | adaptado | cura, defesa e reação | Mais deslocamento; em zonas vira vantagem para fugir ou trocar de zona. |
| Mage Armor (`mage-armor`) | Armadura Arcana | entra | utilidade | CA base nova; vira bônus de CA dentro do teto do jogo. |
| Protection from Evil and Good (`protection-from-evil-and-good`) | Proteção contra o Bem e Mal | adaptado | utilidade | Fala de bem e mal; a tendência ficou de fora, então vira os tipos do bestiário (corruptor, celestial, fada, morto-vivo, elemental). |
| Purify Food and Drink (`purify-food-and-drink`) | Purificar Alimentos | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Sanctuary (`sanctuary`) | Santuário | entra | utilidade | Quem ataca o alvo testa antes; o efeito entra. O nome em português (Santuário) é termo proibido no jogo e muda. |
| Searing Smite (`searing-smite`) | Destruição Lancinante | entra | utilidade | Dano extra de fogo ao acertar; o efeito de dano extra já existe. |
| Shield (`shield`) | Escudo Arcano | entra | cura, defesa e reação | Reação de +5 na CA; o jogo já tem o Escudo de Tinta. |
| Shield of Faith (`shield-of-faith`) | Escudo da Fé | entra | utilidade | +2 na CA; cabe no teto de CA dos efeitos. |
| Silent Image (`silent-image`) | Imagem Silenciosa | entra | utilidade | Ilusão; o jogo já tem (Aquarela Falsa): quem desconfia testa Investigação contra a CD. |
| Speak with Animals (`speak-with-animals`) | Falar com Animais | adaptado | utilidade | A fera responde; o motor limita a resposta ao que a cena tem, como na Pergunta ao Eco. |
| Unseen Servant (`unseen-servant`) | Servo Invisível | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Burning Hands (`burning-hands`) | Mãos Flamejantes | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Entangle (`entangle`) | Constrição | entra | área | Aplica uma condição que o motor já tem. Contido em área. |
| Ice Knife (`ice-knife`) | Faca de Gelo | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. Estilhaça em área pequena. |
| Thunderwave (`thunderwave`) | Onda Trovejante | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. Joga os alvos uma zona para longe. |

## Lote M3: Círculo 2 (55)

Por papel: ataque 6, condição 5, cura, defesa e reação 10, invocação 1, já existe 2, só cena 7, utilidade 19, área 5.

| SRD (index) | Nome provisório | Status | Papel (palpite) | Motivo do filtro |
|---|---|---|---|---|
| Acid Arrow (`acid-arrow`) | Flecha Ácida | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. |
| Flame Blade (`flame-blade`) | Lâmina Flamejante | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. Arma de fogo por um minuto. |
| Heat Metal (`heat-metal`) | Esquentar Metal | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. Desvantagem enquanto segura o metal. |
| Magic Weapon (`magic-weapon`) | Arma Mágica | entra | utilidade | +1 a +3 no ataque e dano da arma; cabe no teto de bônus de ataque. |
| Mind Spike (`mind-spike`) | Espinho Mental | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. |
| Phantasmal Force (`phantasmal-force`) | Força Fantasmagórica | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. Dano psíquico vindo de uma ilusão. |
| Scorching Ray (`scorching-ray`) | Raio Ardente | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. |
| Blindness/Deafness (`blindness-deafness`) | Cegueira/Surdez | entra | condição | Aplica uma condição que o motor já tem. Cego ou Surdo. |
| Hold Person (`hold-person`) | Imobilizar Pessoa | entra | condição | Aplica uma condição que o motor já tem. Paralisado. |
| Invisibility (`invisibility`) | Invisibilidade | entra | condição | Aplica uma condição que o motor já tem. Invisível. |
| See Invisibility (`see-invisibility`) | Ver o Invisível | entra | condição | Vê invisíveis; o motor já tem a condição. |
| Web (`web`) | Teia | entra | condição | Aplica uma condição que o motor já tem. Contido na zona. |
| Aid (`aid`) | Ajuda | entra | cura, defesa e reação | PV temporários ou defesa; cabe no modo vigor. |
| Prayer of Healing (`prayer-of-healing`) | Oração Curativa | entra | cura, defesa e reação | Cura; vira técnica de cura com a fórmula do círculo. Em grupo, fora de combate. |
| Spiritual Weapon (`spiritual-weapon`) | Arma Espiritual | adaptado | invocação | Invocação; vira um Eco Invocado com números do motor, como os do Invocador. Uma arma que ataca a cada rodada. |
| Augury (`augury`) | Augúrio | entra | já existe | O jogo já tem: Folhear o Amanhã (círculo 1), com o motor decidindo se a resposta vem clara. |
| Misty Step (`misty-step`) | Passo Nebuloso | entra | já existe | O jogo já tem: Passo do Rasgo (troca de zona). |
| Alter Self (`alter-self`) | Alterar-se | entra | utilidade | Muda o próprio corpo; o jogo já tem formas (Pele Emprestada, Dom da Forma). |
| Animal Messenger (`animal-messenger`) | Mensageiro Animal | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Arcane Lock (`arcane-lock`) | Tranca Arcana | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Arcanist's Magic Aura (`arcanists-magic-aura`) | Aura Mágica do Arcanista | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Barkskin (`barkskin`) | Pele de Árvore | adaptado | utilidade | CA mínima 17; o teto de CA dos efeitos do jogo é +2, então vira +2 na CA. |
| Blur (`blur`) | Nublar | entra | cura, defesa e reação | Quem ataca tem desvantagem; o motor já aplica. |
| Calm Emotions (`calm-emotions`) | Acalmar Emoções | entra | cura, defesa e reação | Tira Amedrontado e Enfeitiçado ou acalma um NPC; o motor já tem as duas coisas. |
| Continual Flame (`continual-flame`) | Chama Contínua | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Darkness (`darkness`) | Escuridão | entra | utilidade | Escuridão na zona: Cego para quem não vê no escuro. |
| Darkvision (`darkvision`) | Visão no Escuro | entra | utilidade | Luz e visão já são regra adotada. |
| Detect Thoughts (`detect-thoughts`) | Detectar Pensamentos | adaptado | utilidade | Lê o pensamento de um NPC; o motor só entrega o que a ficha do NPC já tem, para o narrador não inventar. |
| Enhance Ability (`enhance-ability`) | Aprimorar Habilidade | entra | cura, defesa e reação | Vantagem nos testes de um atributo; efeito que já existe. |
| Enlarge/Reduce (`enlarge-reduce`) | Aumentar/Reduzir | entra | cura, defesa e reação | +1d4 ou -1d4 de dano e vantagem ou desvantagem em Força; cabe nos efeitos do motor. |
| Enthrall (`enthrall`) | Cativar | entra | cura, defesa e reação | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. Desvantagem em Percepção para notar outros. |
| Find Traps (`find-traps`) | Encontrar Armadilhas | entra | utilidade | O motor já sabe as armadilhas da cena (armadilhas são regra adaptada). |
| Gust of Wind (`gust-of-wind`) | Lufada de Vento | entra | utilidade | Empurra uma zona para longe; o motor já faz isso. |
| Knock (`knock`) | Arrombar | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Lesser Restoration (`lesser-restoration`) | Restauração Menor | entra | cura, defesa e reação | Tira Cego, Surdo, Paralisado ou Envenenado; o motor já remove condições. |
| Levitate (`levitate`) | Levitação | entra | cura, defesa e reação | Tira o alvo do alcance de corpo a corpo; cabe nas zonas. |
| Locate Animals or Plants (`locate-animals-or-plants`) | Localizar Animais ou Plantas | entra | utilidade | O motor revela só o que o mapa da missão já tem (efeito revelar mapa), para o narrador não inventar. |
| Locate Object (`locate-object`) | Localizar Objeto | adaptado | utilidade | O motor revela só o que o mapa da missão já tem (efeito revelar mapa), para o narrador não inventar. Só objeto que existe na missão. |
| Magic Mouth (`magic-mouth`) | Boca Encantada | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Mirror Image (`mirror-image`) | Reflexos | adaptado | utilidade | Três cópias que desviam golpes; o motor teria de contar as cópias, como faz com a sombra de guarda. |
| Pass without Trace (`pass-without-trace`) | Passos sem Pegadas | adaptado | utilidade | +10 em Furtividade; o teto de bônus de perícia dos efeitos é +5, então vira +5. |
| Protection from Poison (`protection-from-poison`) | Proteção contra Veneno | entra | cura, defesa e reação | Resistência a veneno; efeito que já existe. |
| Ray of Enfeeblement (`ray-of-enfeeblement`) | Raio do Enfraquecimento | entra | utilidade | Metade do dano com arma de Força; o motor tem Enfraquecido. |
| Rope Trick (`rope-trick`) | Truque de Corda | adaptado | utilidade | Esconderijo ou abrigo; o jogo já tem a Casa do herói (descanso seguro e baú). Viraria descanso seguro na missão. O espaço fora do mundo sai. |
| Shining Smite (`shining-smite`) | Destruição Luminosa | entra | utilidade | Dano extra radiante e o alvo não fica invisível; efeitos que já existem. |
| Silence (`silence`) | Silêncio | adaptado | utilidade | Componentes foram adaptados no jogo; o silêncio vira 'sem técnicas' para quem está na zona. |
| Spider Climb (`spider-climb`) | Patas de Aranha | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Suggestion (`suggestion`) | Sugestão | entra | utilidade | Um pedido razoável que o alvo segue; cabe no efeito de ordem que o jogo já tem. |
| Warding Bond (`warding-bond`) | Vínculo Protetor | adaptado | utilidade | +1 na CA e salvaguarda e divide o dano; o motor ainda não divide dano entre dois. |
| Zone of Truth (`zone-of-truth`) | Zona da Verdade | adaptado | utilidade | O motor marca os NPCs da zona como sem mentir, e o narrador passa a seguir essa marca. |
| Dragon's Breath (`dragons-breath`) | Sopro de Dragão | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Flaming Sphere (`flaming-sphere`) | Esfera Flamejante | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. A esfera queima quem está na zona. |
| Moonbeam (`moonbeam`) | Raio Lunar | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. Dano radiante por rodada na zona. |
| Shatter (`shatter`) | Despedaçar | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Spike Growth (`spike-growth`) | Crescer Espinhos | entra | área | Dano a quem troca de zona dentro da área. |

## Lote M4: Círculo 3 (39)

Por papel: condição 2, cura, defesa e reação 10, já existe 2, só cena 6, utilidade 8, área 11.

| SRD (index) | Nome provisório | Status | Papel (palpite) | Motivo do filtro |
|---|---|---|---|---|
| Fly (`fly`) | Voo | adaptado | utilidade | Voo; o jogo usa zonas e não tem altura. Vira trocar de zona sem ataque de oportunidade e alcançar quem voa. |
| Bestow Curse (`bestow-curse`) | Rogar Maldição | entra | condição | Aplica uma condição que o motor já tem. Amaldiçoado. |
| Slow (`slow`) | Lentidão | entra | condição | Aplica uma condição que o motor já tem. Lento. |
| Beacon of Hope (`beacon-of-hope`) | Sinal de Esperança | entra | cura, defesa e reação | Vantagem em salvaguardas de Percepção e cura no máximo; efeitos que já existem. |
| Mass Healing Word (`mass-healing-word`) | Palavra Curativa em Massa | entra | cura, defesa e reação | Cura; vira técnica de cura com a fórmula do círculo. Em grupo. |
| Vampiric Touch (`vampiric-touch`) | Toque Vampírico | entra | cura, defesa e reação | Dano que cura quem lança; o jogo já tem o dreno (Sede do Avesso). |
| Animate Dead (`animate-dead`) | Animar Mortos | adaptado | já existe | O jogo já tem algo parecido: o Pastor de Sombras ergue a sombra de um inimigo. Viraria isso. |
| Speak with Dead (`speak-with-dead`) | Falar com os Mortos | entra | já existe | O jogo já tem: Pergunta ao Eco (círculo 2), que só responde o que o morto viu. |
| Blink (`blink`) | Piscar | adaptado | utilidade | Some a cada rodada com 50% de chance; o motor precisaria de um sorteio novo por rodada. |
| Clairvoyance (`clairvoyance`) | Clarividência | adaptado | utilidade | O motor revela só o que o mapa da missão já tem (efeito revelar mapa), para o narrador não inventar. Só lugar já visitado. |
| Counterspell (`counterspell`) | Contramágica | entra | cura, defesa e reação | Reação que anula uma técnica; o motor já tem antimagia. |
| Daylight (`daylight`) | Luz do Dia | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. Luz e visão já são regra adotada. |
| Dispel Magic (`dispel-magic`) | Dissipar Magia | entra | cura, defesa e reação | Tira efeitos de técnica; o motor já marca o que veio de técnica (antimagia). |
| Gaseous Form (`gaseous-form`) | Forma Gasosa | adaptado | cura, defesa e reação | Vira névoa: resistência e passa por frestas; o motor não tem forma de névoa. |
| Glyph of Warding (`glyph-of-warding`) | Glifo de Vigilância | adaptado | utilidade | Armadilha preparada com uma técnica dentro; o motor resolve armadilhas, mas não guarda técnica nelas. |
| Haste (`haste`) | Velocidade | adaptado | cura, defesa e reação | Dá uma ação extra; o jogo resolve uma ação por mensagem. Vira +2 na CA e vantagem em Agilidade, sem a ação extra. |
| Magic Circle (`magic-circle`) | Círculo Mágico | adaptado | utilidade | Fala de bem e mal; a tendência ficou de fora, então vira os tipos do bestiário (corruptor, celestial, fada, morto-vivo, elemental). Prende ou afasta esses tipos. |
| Major Image (`major-image`) | Imagem Maior | entra | utilidade | Ilusão; o jogo já tem (Aquarela Falsa): quem desconfia testa Investigação contra a CD. |
| Meld into Stone (`meld-into-stone`) | Mesclar-se às Rochas | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. O herói fica escondido. |
| Nondetection (`nondetection`) | Dificultar Detecção | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Plant Growth (`plant-growth`) | Ampliar Plantas | entra | área | Zona de mato: quem entra fica Lento. |
| Protection from Energy (`protection-from-energy`) | Proteção contra Energia | entra | cura, defesa e reação | Resistência a um tipo de dano; efeito que já existe. |
| Remove Curse (`remove-curse`) | Remover Maldição | entra | cura, defesa e reação | Tira Amaldiçoado e a maldição de itens; os dois já existem. |
| Revivify (`revivify`) | Revivificar | adaptado | cura, defesa e reação | Vira levantar um aliado que caiu a 0 PV no mesmo combate. Não desfaz a morte, que é do Julgamento. |
| Sending (`sending`) | Enviar Mensagem | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. Mensagem curta a alguém conhecido. |
| Sleet Storm (`sleet-storm`) | Nevasca | entra | área | Zona de gelo: Caído e quebra a concentração; o motor já tem os dois. |
| Speak with Plants (`speak-with-plants`) | Falar com Plantas | adaptado | utilidade | A planta responde; o motor limita a resposta ao que a cena tem, como na Pergunta ao Eco. |
| Stinking Cloud (`stinking-cloud`) | Névoa Fétida | entra | área | Zona de gás: Sem ação para quem falha; o motor já tem. |
| Tiny Hut (`tiny-hut`) | Pequena Cabana | adaptado | utilidade | Esconderijo ou abrigo; o jogo já tem a Casa do herói (descanso seguro e baú). Viraria descanso seguro na missão. |
| Water Breathing (`water-breathing`) | Respirar na Água | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. Sufocamento já é regra adotada. |
| Water Walk (`water-walk`) | Andar na Água | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Call Lightning (`call-lightning`) | Convocar Relâmpagos | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. Um raio por rodada. |
| Conjure Animals (`conjure-animals`) | Conjurar Animais | adaptado | área | Na versão 2024 é uma matilha que fere quem está perto; vira dano de área na zona por rodadas. |
| Fear (`fear`) | Medo | entra | área | Aplica uma condição que o motor já tem. Amedrontado em área. |
| Fireball (`fireball`) | Bola de Fogo | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. O jogo já tem a Bola de Brasa no círculo 3. |
| Hypnotic Pattern (`hypnotic-pattern`) | Padrão Hipnótico | entra | área | Aplica uma condição que o motor já tem. Incapacitado em área. |
| Lightning Bolt (`lightning-bolt`) | Relâmpago | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. A linha vira a zona. |
| Spirit Guardians (`spirit-guardians`) | Espíritos Guardiões | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. Dano por rodada em quem está perto. |
| Wind Wall (`wind-wall`) | Muralha de Vento | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. Também desvia projéteis. |

## Lote M5: Círculo 4 (34)

Por papel: ataque 2, condição 3, cura, defesa e reação 5, invocação 2, só cena 1, utilidade 15, área 6.

| SRD (index) | Nome provisório | Status | Papel (palpite) | Motivo do filtro |
|---|---|---|---|---|
| Blight (`blight`) | Malogro | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. |
| Phantasmal Killer (`phantasmal-killer`) | Assassino Fantasmagórico | entra | ataque | Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. Amedrontado. |
| Charm Monster (`charm-monster`) | Enfeitiçar Monstro | entra | condição | Aplica uma condição que o motor já tem. Enfeitiçado. |
| Dominate Beast (`dominate-beast`) | Dominar Besta | entra | condição | Aplica uma condição que o motor já tem. Enfeitiçado com ordens, em fera. |
| Greater Invisibility (`greater-invisibility`) | Invisibilidade Maior | entra | condição | Aplica uma condição que o motor já tem. Invisível, mesmo atacando. |
| Fire Shield (`fire-shield`) | Escudo de Fogo | entra | cura, defesa e reação | Resistência e dano em quem ataca; cabe nos modos vigor e reação. |
| Faithful Hound (`faithful-hound`) | Cão Fiel | adaptado | invocação | Invocação; vira um Eco Invocado com números do motor, como os do Invocador. Um cão que guarda e morde. |
| Giant Insect (`giant-insect`) | Inseto Gigante | adaptado | invocação | Invocação; vira um Eco Invocado com números do motor, como os do Invocador. |
| Arcane Eye (`arcane-eye`) | Olho Arcano | adaptado | utilidade | O motor revela só o que o mapa da missão já tem (efeito revelar mapa), para o narrador não inventar. |
| Aura of Life (`aura-of-life`) | Aura de Vida | entra | cura, defesa e reação | Resistência a necrótico e levanta com 1 PV; o motor já tem os dois efeitos. |
| Banishment (`banishment`) | Banimento | adaptado | cura, defesa e reação | Tira o alvo do combate por rodadas. Mandar para outro plano fica de fora, porque o jogo não usa os planos do D&D. |
| Compulsion (`compulsion`) | Compulsão | entra | utilidade | Força o alvo a trocar de zona; o motor já move de zona. |
| Confusion (`confusion`) | Confusão | adaptado | utilidade | Ação sorteada para o alvo; o motor já escolhe a ação dos inimigos, falta o sorteio. |
| Conjure Minor Elementals (`conjure-minor-elementals`) | Conjurar Elementais Menores | adaptado | utilidade | Na versão 2024 dá dano extra elemental em volta; vira dano extra por rodadas. |
| Control Water (`control-water`) | Controlar a Água | adaptado | utilidade | Efeito grande de cena (maré, redemoinho); o motor só pegaria o redemoinho como dano e Contido. |
| Death Ward (`death-ward`) | Proteção contra a Morte | entra | utilidade | Cai a 1 PV em vez de 0; o jogo já tem esse efeito (Dívida com Fera, Oni). |
| Dimension Door (`dimension-door`) | Porta Dimensional | entra | utilidade | Troca de zona longa; o jogo já tem o Passo do Rasgo. |
| Divination (`divination`) | Adivinhação | adaptado | utilidade | O narrador por IA teria de inventar a resposta; vira como o Folhear o Amanhã: o motor decide se a resposta vem clara e só fala do que a missão já tem. |
| Fabricate (`fabricate`) | Fabricar | adaptado | utilidade | Cria um objeto de material bruto; vira a Forja do Preço do jogo, sem tempo de fabricação. |
| Freedom of Movement (`freedom-of-movement`) | Movimentação Livre | entra | utilidade | Imune a Contido, Impedido e Paralisado; o motor já tem essas condições. |
| Hallucinatory Terrain (`hallucinatory-terrain`) | Terreno Alucinógeno | adaptado | cura, defesa e reação | Ilusão grande no terreno; vira vantagem num teste ou distração que o motor decide. |
| Locate Creature (`locate-creature`) | Localizar Criatura | adaptado | utilidade | O motor revela só o que o mapa da missão já tem (efeito revelar mapa), para o narrador não inventar. Só criatura que existe na missão. |
| Polymorph (`polymorph`) | Metamorfose | adaptado | utilidade | Transforma o alvo numa fera. O jogo já tem a Pele Emprestada (o próprio herói vira um animal comum); em outro alvo e com a ficha inteira da fera precisa de regra nova. |
| Private Sanctum (`private-sanctum`) | Santuário Particular | adaptado | utilidade | Protege um lugar; só faria sentido para a Casa do herói. |
| Resilient Sphere (`resilient-sphere`) | Esfera Resiliente | entra | utilidade | Prende o alvo numa esfera; cabe em Contido, como a Muralha de Gelo do jogo. |
| Secret Chest (`secret-chest`) | Arca Secreta | adaptado | utilidade | Baú guardado fora do mundo; o jogo já tem o baú da Casa. |
| Stone Shape (`stone-shape`) | Moldar Rochas | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Stoneskin (`stoneskin`) | Pele de Pedra | entra | cura, defesa e reação | Resistência a dano físico; o jogo já tem a Pele de Pedra. |
| Black Tentacles (`black-tentacles`) | Tentáculos Negros | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. Contido na zona. |
| Conjure Woodland Beings (`conjure-woodland-beings`) | Conjurar Seres da Floresta | adaptado | área | Na versão 2024 fere quem chega perto; vira dano de área na zona por rodadas. |
| Guardian of Faith (`guardian-of-faith`) | Guardião da Fé | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. Fere quem chega perto do guardião. |
| Ice Storm (`ice-storm`) | Tempestade de Gelo | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Vitriolic Sphere (`vitriolic-sphere`) | Esfera Vitriólica | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Wall of Fire (`wall-of-fire`) | Muralha de Fogo | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. A parede vira a zona em chamas. |

## Lote M6: Círculo 5 (nível 5 no SRD) (33)

Por papel: condição 3, cura, defesa e reação 3, invocação 4, só cena 2, utilidade 15, área 6.

| SRD (index) | Nome provisório | Status | Papel (palpite) | Motivo do filtro |
|---|---|---|---|---|
| Contagion (`contagion`) | Praga | entra | condição | Aplica uma condição que o motor já tem. Envenenado, com desvantagem. |
| Dominate Person (`dominate-person`) | Dominar Pessoa | entra | condição | Aplica uma condição que o motor já tem. Enfeitiçado com ordens. |
| Hold Monster (`hold-monster`) | Imobilizar Monstro | entra | condição | Aplica uma condição que o motor já tem. Paralisado, em qualquer criatura. |
| Mass Cure Wounds (`mass-cure-wounds`) | Curar Ferimentos em Massa | entra | cura, defesa e reação | Cura; vira técnica de cura com a fórmula do círculo. Em grupo. |
| Animate Objects (`animate-objects`) | Animar Objetos | adaptado | invocação | Invocação; vira um Eco Invocado com números do motor, como os do Invocador. Objetos que atacam. |
| Arcane Hand (`arcane-hand`) | Mão Arcana | adaptado | invocação | Invocação; vira um Eco Invocado com números do motor, como os do Invocador. Uma mão que soca, empurra e agarra. |
| Conjure Elemental (`conjure-elemental`) | Conjurar Elemental | adaptado | invocação | Invocação; vira um Eco Invocado com números do motor, como os do Invocador. |
| Summon Dragon (`summon-dragon`) | Convocar Dragão | adaptado | invocação | Invocação; vira um Eco Invocado com números do motor, como os do Invocador. |
| Antilife Shell (`antilife-shell`) | Cúpula Antivida | adaptado | utilidade | Impede criaturas de chegar ao corpo a corpo; o motor precisaria bloquear a zona. |
| Awaken (`awaken`) | Despertar | adaptado | utilidade | Dá mente a uma fera ou planta, que vira aliada; viraria companheiro do Domador de Feras. |
| Commune (`commune`) | Comunhão | adaptado | utilidade | O narrador por IA teria de inventar a resposta; vira como o Folhear o Amanhã: o motor decide se a resposta vem clara e só fala do que a missão já tem. |
| Commune with Nature (`commune-with-nature`) | Comunhão com a Natureza | adaptado | utilidade | O motor revela só o que o mapa da missão já tem (efeito revelar mapa), para o narrador não inventar. |
| Creation (`creation`) | Criação | adaptado | utilidade | Cria um objeto temporário; vira a Forja do Preço do jogo. |
| Dispel Evil and Good (`dispel-evil-and-good`) | Dissipar o Bem e Mal | adaptado | utilidade | Fala de bem e mal; a tendência ficou de fora, então vira os tipos do bestiário (corruptor, celestial, fada, morto-vivo, elemental). |
| Dream (`dream`) | Sonho | adaptado | utilidade | Mensagem em sonho; o pesadelo fere e impede o descanso. Só fora de combate e com NPC conhecido. |
| Geas (`geas`) | Missão | adaptado | utilidade | Ordem longa a um NPC; o motor teria de guardar a ordem e o dano ao quebrá-la. |
| Greater Restoration (`greater-restoration`) | Restauração Maior | entra | cura, defesa e reação | Tira Exaustão, Amaldiçoado, Petrificado e outras; o motor já remove condições. |
| Hallow (`hallow`) | Consagrar | adaptado | utilidade | Consagra um lugar contra tipos de criatura; fala de bem e mal; a tendência ficou de fora, então vira os tipos do bestiário (corruptor, celestial, fada, morto-vivo, elemental). |
| Legend Lore (`legend-lore`) | Conhecimento Lendário | adaptado | utilidade | O bestiário e os itens do jogo já têm lore escrita; a magia revela essa lore em vez de o narrador inventar. |
| Mislead (`mislead`) | Despistar | adaptado | utilidade | Fica invisível e deixa uma cópia; o motor precisaria da cópia. |
| Modify Memory (`modify-memory`) | Modificar Memória | adaptado | utilidade | Muda a memória de um NPC; o jogo guarda a memória dos NPCs, então o motor teria de mudar o registro, não só a narração. |
| Passwall (`passwall`) | Criar Passagem | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. Abre passagem numa parede. |
| Scrying (`scrying`) | Vidência | adaptado | utilidade | O motor revela só o que o mapa da missão já tem (efeito revelar mapa), para o narrador não inventar. Só lugar ou NPC já conhecido. |
| Seeming (`seeming`) | Similaridade | entra | cura, defesa e reação | Disfarce em grupo; entra como vantagem em Enganação, efeito que o motor já tem. |
| Telekinesis (`telekinesis`) | Telecinésia | adaptado | utilidade | Move uma criatura de zona ou a prende; o motor tem as duas coisas, falta a disputa por rodada. |
| Telepathic Bond (`telepathic-bond`) | Ligação Telepática | entra | só cena | Efeito só de cena, sem número; o narrador conta e o motor não precisa de regra nova. |
| Tree Stride (`tree-stride`) | Caminhar em Árvores | adaptado | utilidade | Viaja de árvore em árvore; vira troca de zona na mesma cena, sem pular a viagem. |
| Cloudkill (`cloudkill`) | Névoa Mortal | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. Nuvem de veneno. |
| Cone of Cold (`cone-of-cold`) | Cone de Frio | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Flame Strike (`flame-strike`) | Coluna de Chamas | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Insect Plague (`insect-plague`) | Praga de Insetos | entra | área | Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Wall of Force (`wall-of-force`) | Muralha de Energia | entra | área | Parede ou área de controle; vira bloqueio de zona com uma condição do motor (Contido ou Impedido), como a Muralha de Gelo. |
| Wall of Stone (`wall-of-stone`) | Muralha de Pedra | entra | área | Parede ou área de controle; vira bloqueio de zona com uma condição do motor (Contido ou Impedido), como a Muralha de Gelo. |

## Lote M7: Círculo 5 (níveis 6 a 8 no SRD, descem ao teto) (48)

Por papel: ataque 3, condição 7, cura, defesa e reação 5, invocação 2, já existe 3, só cena 1, utilidade 14, área 13.

| SRD (index) | Nome provisório | Status | Papel (palpite) | Motivo do filtro |
|---|---|---|---|---|
| Befuddlement (`befuddlement`) | Confundir a Mente | adaptado | ataque | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. |
| Finger of Death (`finger-of-death`) | Dedo da Morte | adaptado | ataque | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. Sai a parte de virar zumbi. |
| Harm (`harm`) | Doença Plena | adaptado | ataque | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Dano direto de um tipo que o motor já tem; vira técnica de ataque do mesmo círculo. |
| Divine Word (`divine-word`) | Palavra Divina | adaptado | condição | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Aplica uma condição que o motor já tem. Tirar do plano fica de fora. |
| Dominate Monster (`dominate-monster`) | Dominar Monstro | adaptado | condição | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. Aplica uma condição que o motor já tem. |
| Eyebite (`eyebite`) | Ataque Visual | adaptado | condição | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Aplica uma condição que o motor já tem. |
| Flesh to Stone (`flesh-to-stone`) | Carne para Pedra | adaptado | condição | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Aplica uma condição que o motor já tem. Petrificado. |
| Irresistible Dance (`irresistible-dance`) | Dança Irresistível | adaptado | condição | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Aplica uma condição que o motor já tem. |
| Power Word Stun (`power-word-stun`) | Palavra de Poder Atordoar | adaptado | condição | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. Aplica uma condição que o motor já tem. Atordoado, com salvaguarda. |
| Symbol (`symbol`) | Símbolo | adaptado | condição | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Armadilha com uma condição. |
| Conjure Celestial (`conjure-celestial`) | Conjurar Celestial | adaptado | cura, defesa e reação | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Luz que cura aliados e fere inimigos na zona. |
| Heal (`heal`) | Cura Completa | adaptado | cura, defesa e reação | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. O jogo já tem cura do círculo 5 (Milagre da Soleira). |
| Regenerate (`regenerate`) | Regeneração | adaptado | cura, defesa e reação | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Cura; vira técnica de cura com a fórmula do círculo. Membro que volta é só cena. |
| Arcane Sword (`arcane-sword`) | Espada Arcana | adaptado | invocação | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Invocação; vira um Eco Invocado com números do motor, como os do Invocador. |
| Conjure Fey (`conjure-fey`) | Conjurar Fada | adaptado | invocação | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Invocação; vira um Eco Invocado com números do motor, como os do Invocador. |
| Chain Lightning (`chain-lightning`) | Corrente de Relâmpagos | entra | já existe | O jogo já tem: Cadeia de Relâmpagos, no círculo 5. |
| Disintegrate (`disintegrate`) | Desintegrar | entra | já existe | O jogo já tem: Dissolução, no círculo 5. |
| Wall of Ice (`wall-of-ice`) | Muralha de Gelo | adaptado | já existe | Já entrou adaptada: Muralha de Gelo, círculo 4, sem dano, só prende (Impedido). No SRD é nível 6 com 10d6 de frio. |
| Animal Shapes (`animal-shapes`) | Formas Animais | adaptado | utilidade | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. Forma de fera em grupo; o jogo tem formas próprias, mas não troca a ficha inteira. |
| Antimagic Field (`antimagic-field`) | Campo Antimagia | adaptado | utilidade | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. O motor já tem antimagia. |
| Create Undead (`create-undead`) | Criar Mortos-vivos | adaptado | utilidade | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Viraria o erguer do Pastor de Sombras. |
| Find the Path (`find-the-path`) | Encontrar o Caminho | adaptado | utilidade | O motor revela só o que o mapa da missão já tem (efeito revelar mapa), para o narrador não inventar. Mostra o próximo passo do caminho. |
| Forbiddance (`forbiddance`) | Proibição | adaptado | utilidade | Protege um lugar contra viagem e tipos de criatura; só faria sentido para a Casa. |
| Guards and Wards (`guards-and-wards`) | Proteger Fortaleza | adaptado | utilidade | Protege um prédio; só faria sentido para a Casa ou a base da guilda. |
| Heroes' Feast (`heroes-feast`) | Banquete de Heróis | adaptado | utilidade | Banquete que dá imunidades e PV; o jogo já tem o Banquete Restaurador (círculo 3). |
| Holy Aura (`holy-aura`) | Aura Sagrada | adaptado | cura, defesa e reação | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. Vantagem em salvaguardas e desvantagem contra aliados. |
| Instant Summons (`instant-summons`) | Invocação Instantânea | adaptado | utilidade | Chama de volta um item marcado; o inventário do motor teria de aceitar. |
| Mass Suggestion (`mass-suggestion`) | Sugestão em Massa | adaptado | utilidade | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Ordem em grupo. |
| Maze (`maze`) | Labirinto | adaptado | cura, defesa e reação | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. Tira o alvo do combate por rodadas, como o Banimento. |
| Mind Blank (`mind-blank`) | Limpar a Mente | adaptado | utilidade | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. Imune a psíquico e a adivinhação. |
| Move Earth (`move-earth`) | Mover Terra | adaptado | só cena | Mexe no terreno fora de combate; só como cena. |
| Programmed Illusion (`programmed-illusion`) | Ilusão Programada | adaptado | utilidade | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Ilusão; o jogo já tem (Aquarela Falsa): quem desconfia testa Investigação contra a CD. |
| Project Image (`project-image`) | Projetar Imagem | adaptado | utilidade | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Ilusão; o jogo já tem (Aquarela Falsa): quem desconfia testa Investigação contra a CD. |
| Reverse Gravity (`reverse-gravity`) | Inverter a Gravidade | adaptado | utilidade | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Queda já é regra adotada. |
| True Seeing (`true-seeing`) | Visão da Verdade | adaptado | utilidade | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Vê invisíveis e ilusões; o motor tem as duas coisas. |
| Blade Barrier (`blade-barrier`) | Barreira de Lâminas | adaptado | área | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Circle of Death (`circle-of-death`) | Círculo da Morte | adaptado | área | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Delayed Blast Fireball (`delayed-blast-fireball`) | Bola de Fogo Controlável | adaptado | área | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Earthquake (`earthquake`) | Terremoto | adaptado | área | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Fire Storm (`fire-storm`) | Tempestade de Fogo | adaptado | área | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Forcecage (`forcecage`) | Prisão de Energia | adaptado | área | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Parede ou área de controle; vira bloqueio de zona com uma condição do motor (Contido ou Impedido), como a Muralha de Gelo. |
| Freezing Sphere (`freezing-sphere`) | Esfera Congelante | adaptado | área | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Incendiary Cloud (`incendiary-cloud`) | Nuvem Incendiária | adaptado | área | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Prismatic Spray (`prismatic-spray`) | Rajada Prismática | adaptado | área | Nível 7 no SRD; desce para o círculo 5, o teto do jogo. Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Sunbeam (`sunbeam`) | Raio Solar | adaptado | área | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Sunburst (`sunburst`) | Explosão Solar | adaptado | área | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Tsunami (`tsunami`) | Tsunami | adaptado | área | Nível 8 no SRD; desce para o círculo 5, o teto do jogo. Dano em área; vira técnica de área (a zona inteira) do mesmo círculo. |
| Wall of Thorns (`wall-of-thorns`) | Muralha de Espinhos | adaptado | área | Nível 6 no SRD; desce para o círculo 5, o teto do jogo. Parede ou área de controle; vira bloqueio de zona com uma condição do motor (Contido ou Impedido), como a Muralha de Gelo. |

## Fora (47)

Não entram (`docs/srd52-fica-de-fora.md`): Antipathy/Sympathy, Astral Projection, Clone, Comprehend Languages, Contact Other Plane, Contingency, Control Weather, Create Food and Water, Demiplane, Etherealness, Find Steed, Foresight, Gate, Gentle Repose, Glibness, Globe of Invulnerability, Imprisonment, Magic Jar, Magnificent Mansion, Mass Heal, Meteor Swarm, Mirage Arcane, Phantom Steed, Planar Ally, Planar Binding, Plane Shift, Power Word Heal, Power Word Kill, Prismatic Wall, Raise Dead, Reincarnate, Resurrection, Sequester, Shapechange, Simulacrum, Storm of Vengeance, Teleport, Teleportation Circle, Time Stop, Tongues, Transport via Plants, True Polymorph, True Resurrection, Weird, Wind Walk, Wish, Word of Recall.
