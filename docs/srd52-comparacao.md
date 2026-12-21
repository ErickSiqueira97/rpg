# O jogo e o SRD 5.2.1: o que já existe e onde muda

Comparação do que o jogo já tem com a versão do catálogo do SRD 5.2.1 (`data/srd52/`, `app/srd.py`).
Serve para consultar antes de criar ou ajustar conteúdo. **Nada aqui muda regra do jogo**: toda mudança de
regra, magia ou habilidade continua pedindo o ok do Erick; itens podem ser propostos com mais liberdade.

O filtro do catálogo inteiro (entra, entra adaptado e fica de fora, com o motivo de cada registro) está em
`data/srd52/filtro.json`; o que fica de fora, guardado para rever depois, em `docs/srd52-fica-de-fora.md`; e o plano
de implantação por etapas em `docs/referencias/prompt-implantar-srd52.md`.

**Rastreio e atribuição (Etapa 0).** Registro do jogo que vier do SRD leva o campo opcional `origem_srd` no formato
`<tipo>:<index>` do catálogo (ex.: `magic-items:bag-of-holding`): itens em `app/items.py`, técnicas em
`app/techniques.py`, criaturas em `data/bestiario.json`, traços e marcos em `app/catalog.py` e `app/marcos_classe.py`.
O campo só rastreia: o motor não o usa e ele não vai para o jogador. `tests/test_srd_origem.py` confere que todo
`origem_srd` existe no filtro com status `entra` ou `adaptado` (nunca `fora`) e que a atribuição do SRD 5.2.1 aparece
no rodapé (dobra "Licença SRD"), na Loja e no Bestiário (linha "Regras: SRD 5.2.1 · CC BY 4.0 · créditos").

Como ler: o jogo resolve técnicas pelas fórmulas de `app/techniques.py` (ataque contra a CA com `(c + 2 + c // 2)d6`
+ mod no círculo c e 2d6 no truque; cura `(c + 1)d6` + mod; PV temporários 2d4 + 4, +5 por círculo). O jogo usa
zonas, não metros, e os atributos do jogo (Agilidade, Vigor, Essência, Percepção) no lugar dos do SRD (Destreza,
Constituição, Carisma ou Sabedoria). Os nomes do SRD em português são os da tradução comunitária do catálogo.

## Magias e técnicas

| No jogo | No SRD 5.2.1 | O que muda |
| --- | --- | --- |
| **Muralha de Gelo** (Grimório, círculo 4): salvaguarda de Força; falhou, fica Impedido até vencer Força (no máximo 3 rodadas). Sem dano | *Wall of Ice* / Muralha de Gelo, nível 6, concentração até 10 min: uma muralha de painéis; quem está no espaço dela faz Destreza e sofre 10d6 de frio; seção destruída deixa ar gélido (5d6 de frio, Constituição) | No jogo ela só prende; no SRD é barreira e dano, em nível mais alto |
| **Raio de Gelo** (Grimório, truque): ataque de 2d6 + mod de frio | *Ray of Frost* / Raio de Gelo, truque: ataque de 1d8 de frio e −3 m de deslocamento | Dado maior e sem a redução de deslocamento |
| **Chama Sagrada** (Fé, truque): ataque de 2d6 + mod radiante | *Sacred Flame* / Chama Sagrada, truque: salvaguarda de Destreza, 1d8 radiante, ignora meia cobertura | No jogo rola ataque contra a CA; no SRD é salvaguarda |
| **Centelha** (Grimório, truque): ataque de 2d6 + mod de fogo | *Fire Bolt* / Raio de Fogo, truque: ataque de 1d10 de fogo, acende objetos | Nome e dado |
| **Respingo Ácido** (Transmutação, truque): ataque de 2d6 + mod ácido | *Acid Splash* / Espirro Ácido, truque: esfera de 1,5 m, salvaguarda de Destreza, 1d6 ácido | Um alvo com ataque no jogo; área com salvaguarda no SRD |
| **Toque do Rancor** (Rancor, truque): ataque de 2d6 + mod necrótico | *Chill Touch* / Toque Arrepiante, truque: ataque corpo a corpo de 1d10 necrótico; o alvo não recupera PV até o seu próximo turno | Parecida; o jogo não bloqueia a cura |
| **Vida Falsa** (Grimório, círculo 1): 2d4 + 4 PV temporários, +5 por círculo | *False Life* / Vitalidade Falsa, nível 1: 2d4 + 4 PV temporários, +5 por nível acima | Igual |
| **Pele de Pedra** (Transmutação, círculo 3): 2d4 + 14 PV temporários | *Stoneskin* / Pele de Pedra, nível 4, concentração até 1 h: resistência a contundente, perfurante e cortante | No jogo vira PV temporários |
| **Regeneração** (Sangue, círculo 1): cura 2d6 + mod | *Regenerate* / Regeneração, nível 7: 4d8 + 15, mais 1 PV por turno por 1 h, e membros voltam | Só o nome é igual |
| **Bola de Brasa** (Grimório, círculo 3): até 3 alvos, 6d6 + mod de fogo, Agilidade para metade | *Fireball* / Bola de Fogo, nível 3: esfera de 6 m, 8d6 de fogo, Destreza para metade | No jogo, no máximo 3 alvos e dado menor com mod |
| **Cadeia de Relâmpagos** (Grimório, círculo 5): até 4 alvos, 9d6 + mod elétrico | *Chain Lightning* / Corrente de Relâmpagos, nível 6: 10d8 elétrico no alvo e em até 3 outros | Círculo e dado |
| **Faísca de Limiar** (Grimório, círculo 1): linha, até 2 alvos, 3d6 + mod elétrico; Molhado salva com desvantagem | *Lightning Bolt* / Relâmpago, nível 3: linha de 30 m, 8d6 elétrico | Bem mais fraca e mais barata no jogo |
| **Ponto Firme** e **Mãos que Curam** (Fé, círculo 1): cura 2d6 + mod | *Cure Wounds* / Curar Ferimentos, nível 1: 2d8 + mod | d6 no lugar de d8; Ponto Firme não cura quem está Amaldiçoado |
| **Escudo de Tinta** (Grimório, reação): +5 na CA contra um ataque que ia acertar | *Shield* / Escudo Arcano, nível 1, reação: +5 na CA até o início do seu próximo turno | No jogo vale para um ataque só |
| **Passo do Rasgo** (Fôlego, círculo 1): troca de zona sem ataque de oportunidade; Desorientado na rodada seguinte | *Misty Step* / Passo Nebuloso, nível 2, ação bônus: teleporte de 9 m | Zonas em vez de metros; o custo de ficar Desorientado é do jogo |
| **Ponteiro Parado** (Grimório, círculo 2): salvaguarda de Intelecto; falhou, perde a próxima ação; uma vez por missão | *Time Stop* / Parar o Tempo, nível 9: você age 1d4 + 1 turnos seguidos | Invertida: no jogo para o alvo; no SRD para todos menos você |
| **Aquarela Falsa** (Grimório, círculo 1): uma imagem; quem vê testa Percepção para não acreditar | *Silent Image* / Imagem Silenciosa, nível 1, concentração até 10 min: imagem só visual; um teste de Investigação revela | Parecida |
| **Voz de Bronze** (Rancor, círculo 1): uma ordem curta; resiste com Essência; nunca para se ferir | *Command* / Comando, nível 1: uma palavra entre cinco ordens fixas; Sabedoria | No SRD as ordens são uma lista fechada |
| **Pergunta ao Eco** (Rancor, círculo 2): três perguntas a um morto que o mundo lembra | *Speak with Dead* / Falar com os Mortos, nível 3: até cinco perguntas a um cadáver com boca | Menos perguntas e sem cadáver |
| **Manto da Penumbra** (Fôlego, círculo 1): Escondido até atacar ou falar, até 10 rodadas, só em luz fraca | *Invisibility* / Invisibilidade, nível 2, concentração até 1 h: Invisível até atacar, causar dano ou conjurar | Só em luz fraca, e a condição é Escondido |
| **Folhear o Amanhã** (qualquer Via, círculo 1): uma pergunta de sim ou não sobre o futuro próximo | *Augury* / Augúrio, nível 2: um presságio (bem, mal, os dois ou nada) para os próximos 30 min | Parecida |
| **Pele Emprestada** (Sangue, círculo 2): vira um animal comum por 10 rodadas, sem técnicas, com vantagem em Percepção | *Polymorph* / Metamorfose, nível 4, concentração até 1 h: transforma uma criatura numa Fera | No jogo só em si mesmo |
| **Clarão do Lume** (Fé, círculo 1): Vigor; falhou, Cego até vencer Vigor (no máximo 2 rodadas) | *Blindness/Deafness* / Cegueira/Surdez, nível 2: Constituição; Cego ou Surdo por 1 min, repetindo a salvaguarda | Mais curta e só Cego |
| **Canção de Ninar** (Grimório, círculo 2): até 3 alvos, Essência; quem falha fica Incapacitado | *Sleep* / Sono, nível 1, concentração: esfera de 1,5 m, Sabedoria; Incapacitado e, se falhar de novo, Inconsciente | No jogo para no Incapacitado |
| **Voz Doce** (Rancor, círculo 1): Essência; Enfeitiçado até vencer (no máximo 3 rodadas); quebra se ferido | *Charm Person* / Enfeitiçar Pessoa, nível 1: Sabedoria; Enfeitiçado por 1 h ou até sofrer dano; só Humanoide | Mais curta, qualquer alvo |
| **Sede do Avesso** (Sangue, círculo 2): ataque de 3d6 + mod necrótico e recupera metade | *Vampiric Touch* / Toque Vampírico, nível 3, concentração: 3d6 necrótico, recupera metade, repete por 1 min | Um golpe só; não cura se Amaldiçoado |
| **Peso da Culpa** (Rancor, círculo 3): Essência; Amedrontado até vencer (no máximo 3 rodadas) | *Fear* / Medo, nível 3, concentração: cone de 9 m, Sabedoria; larga o que segura e fica Amedrontado | Um alvo no jogo |

As outras técnicas do jogo (Fôlego, Aura, Engenho, Culinária, Energia e as de círculo alto como Lâmina do Vendaval
ou Sentença do Rancor) não têm uma magia do SRD que corresponda de perto.

### Lote M1 das magias: os truques do SRD

Os 27 truques do SRD 5.2.1 entraram no jogo. Truque é técnica de círculo 0. Os que cabem numa Via são aprendidos
sozinhos pela trilha da Via; os que servem a qualquer Via viram pergaminho (100 Runas na loja de conhecimento).
Cada técnica guarda o truque de origem em `origem_srd`.

| No jogo | No SRD 5.2.1 | O que muda |
| --- | --- | --- |
| **Selo da Brasa** (Fôlego): ataque de fogo | *Produce Flame* | Só o ataque; a luz da chama fica com Luzes e Sinais |
| **Estalo de Aura** (Aura): ataque de trovão | *Sorcerous Burst* | Sem o dado extra que explode |
| **Sopro de Geada** (Grimório): ataque de frio; quem leva fica Lento por 1 rodada | *Ray of Frost* | Lento no lugar de −3 m de deslocamento |
| **Escárnio** (Rancor): ataque psíquico; quem leva fica Enfraquecido por 1 rodada | *Vicious Mockery* | Ataque em vez de salvaguarda; Enfraquecido no lugar da desvantagem no próximo ataque |
| **Palavra de Rumo** (Fé): 1d4 para somar num teste de perícia que falhar | *Guidance* | Não acumula: lançar de novo troca o dado |
| **Toque de Bobina** (Engenho): ataque elétrico; quem leva fica Lento por 1 rodada | *Shocking Grasp* | Lento no lugar de perder a reação |
| **Cuspe de Peçonha** (Sangue): ataque de veneno | *Poison Spray* | Igual na ideia |
| **Madeira Firme** (Transmutação): a arma corpo a corpo usa o atributo da Via e no mínimo d8 por 10 rodadas | *Shillelagh* | Vale para qualquer arma corpo a corpo |
| **Fagulha de Vigília** (pergaminho, Fé): ataque radiante que tira Invisível e Escondido | *Starry Wisp* | Igual na ideia |
| **Golpe Certo** (pergaminho): o próximo ataque com arma usa o atributo da Via | *True Strike* | Sem o dano radiante extra |
| **Amparo** (pergaminho, Fé): +1d4 na próxima salvaguarda | *Resistance* | Vale para qualquer salvaguarda, uma vez |
| **Gole de Caldo** (pergaminho, Culinária): estabiliza um aliado caído | *Spare the Dying* | Só na campanha em grupo |
| **Luzes e Sinais** (pergaminho): luz, luzes que dançam, sinais e recado curto | *Light*, *Dancing Lights*, *Thaumaturgy*, *Message* | Quatro truques numa técnica de utilidade |
| **Mãos de Ofício** (pergaminho): mão que carrega, conserto e pequenos truques | *Mage Hand*, *Mending*, *Prestidigitation* | Três truques numa técnica |
| **Sopro do Mato** (pergaminho): sinais do tempo, plantas e elementos em escala pequena | *Druidcraft*, *Elementalism* | Dois truques numa técnica |

Seis truques já existiam e só ganharam a ligação com o SRD: Centelha (*Fire Bolt*), Chama Sagrada (*Sacred Flame*),
Respingo Ácido (*Acid Splash*), Toque do Rancor (*Chill Touch*), Golpe de Energia (*Eldritch Blast*) e Aquarela
Falsa (*Minor Illusion*; a *Silent Image* da tabela acima fica para o Lote M2).

### Lote M2 das magias: círculo 1

As 56 magias de círculo 1 do SRD 5.2.1 que o filtro deixa entrar estão no jogo (*Comprehend Languages* ficou fora:
o jogo não tem idiomas). São técnicas de círculo 1 (2 PE). Nove entram na trilha das Vias, as outras viram pergaminho
(100 Runas). Cada técnica guarda a magia de origem em `origem_srd`; as que juntam magias parecidas guardam as outras
em `juntaSrd`.

| No jogo | No SRD 5.2.1 | O que muda |
| --- | --- | --- |
| **Onda de Aura** (Aura): área, até 2 alvos, 2d8 + mod de trovão, Vigor reduz à metade | *Thunderwave* | O empurrão fica na narração |
| **Bagas da Partilha** (Culinária): cura 1d4 em você e em cada aliado na mesma frente | *Goodberry* | Cura na hora, sem guardar as bagas |
| **Graxa de Oficina** (Engenho): área, até 2 alvos, Agilidade ou Caído por 1 rodada | *Grease* | Sem a área que fica no chão |
| **Bênção do Lume** (Fé): concentração, +1d4 nos ataques e nas salvaguardas; no grupo, também em até 2 aliados citados | *Bless* | Os aliados guardam a bênção mesmo se a concentração cair |
| **Selo no Golpe** (Fôlego): o próximo acerto com arma soma 1d6 de fogo, e o alvo arde 1d6 por rodada até vencer Vigor | *Searing Smite* | Igual na ideia |
| **Dardos de Tinta** (Grimório): três dardos de 1d4 + 1 de energia que nunca erram | *Magic Missile* | Os três dardos vão no mesmo alvo |
| **Mau-Olhado** (Rancor): concentração, o inimigo marcado leva +1d6 necrótico a cada acerto seu | *Hex*, *Hunter's Mark* | Duas magias numa; sem a desvantagem no atributo |
| **Raio de Náusea** (Sangue): ataque de 2d8 + mod de veneno; acertou, Envenenado por 1 rodada | *Ray of Sickness* | Igual na ideia |
| **Raízes Presas** (Transmutação): concentração, área, até 2 alvos, Força ou Contido até vencer Força | *Entangle* | No máximo 3 rodadas |
| **Esfera Furta-Cor** (pergaminho): ataque de 3d8 + mod, do tipo que você disser | *Chromatic Orb* | Sem o salto para outro alvo |
| **Casaca de Tinta** (pergaminho): sem armadura, CA 13 + Agilidade até o descanso longo | *Mage Armor* | Igual na ideia |
| **Bicho Companheiro** (pergaminho): um bichinho por 3 rodadas, 1 vez por missão, que dá +1d4 nos ataques e aponta o escondido | *Find Familiar* | Ajuda curta, sem um aliado que fica |
| **Sussurro Torto** (pergaminho, Rancor): um alvo, 3d6 + mod psíquico, Essência reduz à metade; quem falha fica Amedrontado | *Dissonant Whispers* | Amedrontado no lugar da fuga |
| **Peso no Ombro** (pergaminho, Rancor): concentração, até 3 inimigos, Essência ou −1d4 nos ataques e salvaguardas | *Bane* | Igual na ideia |
| **Revide do Rancor** (pergaminho, Rancor): reação, 2d10 de fogo em quem te feriu, Agilidade reduz à metade | *Hellish Rebuke* | Custa 2 PE como as outras reações |
| **Palavra que Ergue** (pergaminho, Fé): cura 2d4 + mod; no grupo, no aliado citado, mesmo caído | *Healing Word* | Igual na ideia |
| **Halo de Guarda** (pergaminho, Fé): concentração, +2 na CA por 10 rodadas | *Shield of Faith* | Igual |
| **Trégua** (pergaminho, Fé): até você atacar, quem te ataca faz Essência ou perde o golpe | *Sanctuary*, *Protection from Evil and Good* | Duas magias numa; acaba também com técnica de área ou de condição |
| **Golpe Consagrado** (pergaminho, Fé): o próximo acerto com arma soma 2d8 radiante (3d8 contra mortos-vivos e corruptores) | *Divine Smite*, *Divine Favor* | Duas magias numa |
| **Coragem Acesa** (pergaminho, Aura): concentração, sem medo e PV temporários iguais ao mod a cada rodada | *Heroism* | Igual na ideia |
| **Gás do Riso** (pergaminho, Engenho): Essência ou perde a próxima ação e fica Caído até vencer Essência | *Hideous Laughter* | Perde só uma ação; o Caído dura até a salvaguarda (no máximo 3 rodadas) |
| **Golpe de Espinho** (pergaminho, Transmutação): o próximo acerto com arma prende: Força ou Contido e 1d6 perfurante por rodada | *Ensnaring Strike* | Igual na ideia |
| **Pó de Vaga-lume** (pergaminho, Transmutação): área, até 3 alvos, Agilidade ou brilha (vantagem contra ele, sem Invisível) | *Faerie Fire* | Igual na ideia |
| **Leque de Fogo** (pergaminho, Fôlego): área, até 2 alvos, 3d6 + mod de fogo, Agilidade reduz à metade | *Burning Hands* | Igual na ideia |
| **Fôlego de Névoa** (pergaminho, Fôlego): você fica Escondido por 3 rodadas | *Fog Cloud* | Sem a nuvem que tapa todos |
| **Ler o Oculto** (pergaminho de cena) | *Detect Magic*, *Detect Evil and Good*, *Detect Poison and Disease*, *Identify* | Só narração |
| **Véu de Tinta** (pergaminho de cena) | *Silent Image*, *Disguise Self*, *Illusory Script* | Só narração |
| **Criado de Ninguém** (pergaminho de cena) | *Unseen Servant*, *Floating Disk*, *Alarm* | Só narração |
| **Despensa Limpa** (pergaminho de cena) | *Create or Destroy Water*, *Purify Food and Drink* | Só narração |
| **Pernas de Lebre** (pergaminho de cena) | *Longstrider*, *Jump*, *Feather Fall*, *Expeditious Retreat* | Só narração |
| **Conversa de Bicho** (pergaminho de cena) | *Speak with Animals*, *Animal Friendship* | Só narração |

Dez magias já existiam com outro nome e só ganharam a ligação com o SRD: Mãos que Curam (*Cure Wounds*), Vida Falsa
(*False Life*), Escudo de Tinta (*Shield*), Voz de Bronze (*Command*), Voz Doce (*Charm Person*), Clarão do Lume (*Color Spray*),
Canção de Ninar (*Sleep*), Lança de Luz (*Guiding Bolt*, agora deixa o alvo brilhando por 1 rodada), Dreno Vital
(*Inflict Wounds*) e Raio de Gelo (*Ice Knife*).

A **Varinha dos Dardos de Tinta** (*Wand of Magic Missiles*, 300 Runas) entrou com o lote: 3 vezes por missão, 3d4 + 3 de
energia que nunca erram.

### Lote M3 das magias: círculo 2

As 55 magias de círculo 2 do SRD 5.2.1 que o filtro deixa entrar estão no jogo (*Find Steed* e *Gentle Repose* ficaram
fora: o jogo não tem montaria nem corpos para guardar). São técnicas de círculo 2 (3 PE), liberadas no nível 3. Nove
entram na trilha das Vias, as outras viram pergaminho (250 Runas). Efeitos de 1 minuto duram 10 rodadas; os de 1 hora
ou mais duram até o fim do combate ou da missão.

| No jogo | No SRD 5.2.1 | O que muda |
| --- | --- | --- |
| **Brado que Racha** (Aura): área, até 3 alvos, 3d8 + mod de trovão, Vigor reduz à metade | *Shatter* | Igual na ideia |
| **Caldo de Ânimo** (Culinária): 5 PV temporários; no grupo, em você e em até 2 aliados | *Aid* | PV temporários no lugar do PV máximo |
| **Rede de Arame** (Engenho): concentração, área, até 3 alvos, Agilidade ou Contido até vencer Força | *Web* | Sem a teia que fica no chão; no máximo 3 rodadas |
| **Arma do Lume** (Fé): concentração, uma arma de luz que ataca um inimigo na vez deles (1d8 + mod de energia), 10 rodadas | *Spiritual Weapon* | A primeira técnica que chama um aliado; ataca sozinha na vez dos inimigos |
| **Corpo Turvo** (Fôlego): concentração, quem ataca você tem desvantagem por 10 rodadas | *Blur* | 1 minuto vira 10 rodadas |
| **Riscos de Brasa** (Grimório): três ataques de 2d6 de fogo, o primeiro com o mod | *Scorching Ray* | Os três raios vão no mesmo alvo |
| **Nó na Garganta** (Rancor): concentração, um humanoide, Essência ou Paralisado até vencer Essência | *Hold Person* | No máximo 3 rodadas |
| **Sangria Lenta** (Sangue): concentração, Vigor ou Enfraquecido até vencer Vigor | *Ray of Enfeeblement* | Salvaguarda no lugar do ataque |
| **Casca de Cerne** (Transmutação): +2 na CA até o fim do combate | *Barkskin* | +2 no lugar de CA 16 fixa, dentro do teto de +2 temporário |
| **Talento Aceso** (pergaminho): concentração, vantagem nos testes do atributo dito (sem dizer, o da Via) | *Enhance Ability* | Igual na ideia |
| **Sopro que Empurra** (pergaminho): área, até 3 alvos, Força; se alguém falha, você sai do corpo a corpo | *Gust of Wind* | O empurrão vira sair do corpo a corpo |
| **Laço de Guarda** (pergaminho): +1 na CA e nas salvaguardas; no grupo, o aliado citado ganha o bônus e você leva metade do dano dele | *Warding Bond* | O laço nunca derruba quem lançou (fica com 1 PV no mínimo) |
| **Chá de Alívio** (pergaminho): tira Cego, Surdo, Paralisado e Envenenado; quem estava envenenado resiste a veneno até o fim do combate | *Lesser Restoration*, *Protection from Poison* | Duas magias numa |
| **Chapa em Brasa** (pergaminho): nunca erra, 2d8 de fogo e mais 2d8 por rodada (até 3), Enfraquecido enquanto arde | *Heat Metal* | Pega humanoide, constructo e gigante (quem carrega metal); tipo desconhecido também |
| **Gume Desperto** (pergaminho): +1 nos ataques e no dano até o fim da missão | *Magic Weapon* | 1 hora vira a missão |
| **Ânimo Sereno** (pergaminho): num humanoide citado, Essência ou Enfeitiçado; sem alvo, tira o medo de você (no grupo, da frente toda) | *Calm Emotions* | Igual na ideia |
| **Facho Pálido** (pergaminho): concentração, área de 2d10 radiante e a zona fere a cada rodada | *Moonbeam* | A zona fere a cada rodada, sem mover o facho |
| **Roda de Cura** (pergaminho): fora de combate, 2d8 + mod em você e em até 2 aliados | *Prayer of Healing* | Igual na ideia |
| **Golpe Aceso** (pergaminho): o próximo acerto com arma soma 2d6 radiante e o alvo brilha | *Shining Smite* | Sem salvaguarda, como no SRD |
| **Hálito de Fera** (pergaminho): área, até 2 alvos, 3d6 do tipo dito (fogo, frio, ácido, elétrico ou veneno) | *Dragon's Breath* | Um sopro só, na hora |
| **Lâmina de Brasa** (pergaminho): ataque de 3d6 de fogo | *Flame Blade* | Um ataque simples, sem a lâmina que fica na mão |
| **Passo sem Rastro** (pergaminho): concentração, +5 em Furtividade até você sair do lugar; no grupo, a frente toda | *Pass without Trace* | 1 hora vira até sair do lugar |
| **Pé no Ar** (pergaminho): concentração, você flutua e quem ataca tem desvantagem; num inimigo citado, Vigor ou Flutuando | *Levitate*, *Spider Climb* | Duas magias numa; a desvantagem é do jogo |
| **Brasa Rolante** (pergaminho): concentração, área de 2d6 de fogo e a zona fere a cada rodada | *Flaming Sphere* | A zona fere a cada rodada, sem mover a esfera |
| **Agulha na Mente** (pergaminho): um alvo, 3d8 psíquico, Intelecto; quem falha leva 1d8 por rodada até vencer | *Mind Spike*, *Phantasmal Force* | Duas magias numa |
| **Cópias de Tinta** (pergaminho): três cópias; cada golpe que ia acertar tem metade de chance de cair numa cópia | *Mirror Image* | Igual na ideia |
| **Véu nos Olhos** (pergaminho): Vigor ou Cego (ou Surdo, se você pedir) até vencer Vigor | *Blindness/Deafness* | Igual na ideia |
| **Zona Muda** (pergaminho): concentração, até 3 inimigos ficam Silenciados, sem salvaguarda | *Silence* | Silenciado tira a ação especial do inimigo |
| **Palavra Mansa** (pergaminho): um pedido razoável que o alvo aceita | *Suggestion* | Igual na ideia |
| **Breu** (pergaminho): concentração, até 3 inimigos ficam Cegos, sem salvaguarda, e você fica Escondido | *Darkness* | Cega todos os alvos, sem a área |
| **Olhos Abertos** (pergaminho): visão no escuro e vê o invisível até o fim da missão | *Darkvision*, *See Invisibility* | Duas magias numa |
| **Sumir de Vista** (pergaminho): concentração, Invisível até 10 rodadas; atacar ou usar outra técnica desfaz | *Invisibility* | 1 hora vira 10 rodadas |
| **Tamanho Trocado** (pergaminho): concentração, você cresce (+1d4 no dano com arma e vantagem em Força); num inimigo citado, Vigor ou Encolhido (−1d4 no dano dele) | *Enlarge/Reduce* | O Encolhido do inimigo não tem desvantagem em Força |
| **Chão de Espinhos** (pergaminho): concentração, área de 2d4 perfurante sem salvaguarda, e a zona fere a cada rodada | *Spike Growth* | Fere a cada rodada, sem contar o movimento |
| **Rastro Achado** (pergaminho de cena) | *Locate Object*, *Locate Animals or Plants*, *Find Traps* | Só narração |
| **Verdade à Mostra** (pergaminho de cena) | *Zone of Truth*, *Detect Thoughts* | Só narração |
| **Feição Trocada** (pergaminho de cena) | *Alter Self*, *Arcanist's Magic Aura* | Só narração |
| **Recado Alado** (pergaminho de cena) | *Animal Messenger*, *Magic Mouth* | Só narração |
| **Tranca e Chave** (pergaminho de cena) | *Arcane Lock*, *Knock* | Só narração |
| **Abrigo Dobrado** (pergaminho de cena): o próximo descanso longo pode ser feito ali, mesmo fora de um lugar seguro | *Rope Trick* | Vale um descanso longo |
| **Lume Perene** (pergaminho de cena) | *Continual Flame* | Só narração |
| **Voz que Prende** (pergaminho de cena) | *Enthrall* | Só narração |

Três magias já existiam com outro nome e só ganharam a ligação com o SRD: Corrosão (*Acid Arrow*, agora o ácido arde
2d4 na rodada seguinte), Adivinhação (*Augury*) e Teleporte Curto (*Misty Step*).

Com o lote, Grimório passa a ter um ataque de círculo 2 no nível 3. Na arena de treino (só o motor), grimorista e
invocador sobem de 47% e 48% para 62% e 61% de vitória no rank D, ainda dentro da faixa de 35 a 65%; a base do
balanceamento foi gravada de novo.

### Lote M4 das magias: círculo 3

As 39 magias de círculo 3 do SRD 5.2.1 que o filtro deixa entrar estão no jogo (*Create Food and Water*, *Phantom
Steed* e *Tongues* ficaram fora: o jogo não tem fome, montaria nem idiomas). São técnicas de círculo 3 (5 PE), liberadas
no nível 5. Nove entram na trilha das Vias, as outras viram pergaminho (250 Runas). Efeitos de 1 minuto duram 10
rodadas; os de 1 hora ou mais duram até o fim do combate ou da missão.

| No jogo | No SRD 5.2.1 | O que muda |
| --- | --- | --- |
| **Pulso Acelerado** (Aura): concentração, +2 na CA e vantagem em Agilidade; quando acaba, você perde a próxima ação | *Haste* | Sem a ação extra; o +2 entra no teto de +2 temporário |
| **Fumaça de Panela** (Culinária): concentração, área, Vigor ou Envenenado e sem ação; a fumaça pede de novo a cada rodada | *Stinking Cloud* | A zona prende os mesmos alvos, sem mover a nuvem |
| **Descarga em Linha** (Engenho): área em linha, até 3 alvos, 6d6 + mod elétrico | *Lightning Bolt* | Soma o mod |
| **Guardas do Lume** (Fé): concentração, até 3 inimigos levam 3d8 + mod radiante agora e a cada rodada | *Spirit Guardians* | Soma o mod; os espíritos ferem os mesmos alvos |
| **Passo Piscante** (Fôlego): 10 rodadas, metade de chance de nenhum ataque chegar em você na rodada | *Blink* | Sem concentração, como no SRD |
| **Areia no Relógio** (Grimório): concentração, área, Essência ou Vagaroso (-2 na CA, desvantagem em Agilidade, não troca de zona) | *Slow* | Vagaroso é condição nova |
| **Praga Rogada** (Rancor): concentração, Essência ou Amaldiçoado e +1d8 necrótico em cada acerto seu | *Bestow Curse* | Uma praga só, a do dano |
| **Servo de Osso** (Sangue): 1 vez por missão, um inimigo derrubado se ergue e luta até o fim do combate | *Animate Dead* | Sem concentração e sem controlar por dias |
| **Mato Cerrado** (Transmutação): área, até 3 inimigos ficam Lentos até o fim do combate, sem salvaguarda | *Plant Growth* | Lento no lugar do terreno difícil |
| **Parede de Vento** (pergaminho): concentração, 4d8 + mod contundente ao subir e desvantagem para quem ataca de longe | *Wind Wall* | Soma o mod; no grupo vale para a frente toda, e os aliados guardam o efeito mesmo se a concentração cair |
| **Colherada da Roda** (pergaminho): cura 2d4 + mod em você e em até 2 aliados, em combate | *Mass Healing Word* | Até 3 pessoas no lugar de 6 |
| **Marca Armada** (pergaminho): fora de combate; no primeiro combate no lugar, até 3 inimigos levam 5d8 do tipo dito | *Glyph of Warding* | Só a marca que explode |
| **Forro Isolante** (pergaminho): concentração, resiste a um tipo de dano até o fim do combate | *Protection from Energy* | No grupo vai para o aliado citado, sem pedir concentração (nem derrubar a que você tem) |
| **Fio de Esperança** (pergaminho): concentração, vantagem em Essência e curas no máximo (técnica, auxílio, poção, item e fôlego) | *Beacon of Hope* | Fora o descanso curto; no grupo, os aliados guardam o efeito mesmo se a concentração cair |
| **Círculo de Cinza** (pergaminho): até o fim do combate, um tipo de criatura ataca com desvantagem e não enfeitiça nem amedronta | *Magic Circle* | Sem a prisão do lado de dentro |
| **Sopro de Volta** (pergaminho): no grupo, um aliado caído neste combate volta com 1 PV | *Revivify* | Não desfaz a morte do Julgamento |
| **Nuvem de Raios** (pergaminho): concentração, área, até 2 alvos, 3d10 + mod elétrico agora e a cada rodada | *Call Lightning* | Soma o mod; os raios caem sozinhos |
| **Corpo de Névoa** (pergaminho): concentração, resiste a golpes e troca de zona sem ataque de oportunidade, sem atacar nem usar técnicas | *Gaseous Form* | Igual na ideia |
| **Nevasca Curta** (pergaminho): concentração, área, Agilidade ou Caído, de novo a cada rodada | *Sleet Storm* | Só a queda |
| **Desfazer o Nó** (pergaminho): tira as condições de técnica e a Amaldiçoado, solta o item maldito | *Dispel Magic*, *Remove Curse* | Duas magias numa |
| **Palavra Engolida** (pergaminho): reação contra quem usa técnicas: Vigor ou a ação especial não sai | *Counterspell* | Só contra a ação especial de quem usa técnicas |
| **Espiral que Prende** (pergaminho): concentração, área, Essência ou Fascinado (sem ação) até levar dano | *Hypnotic Pattern* | Fascinado é condição nova |
| **Pavor no Sangue** (pergaminho): concentração, área, Essência ou Amedrontado até vencer Essência | *Fear* | Sem a fuga |
| **Matilha Chamada** (pergaminho): concentração, a matilha ataca até 2 inimigos por rodada (1d8 + mod) | *Conjure Animals* | Técnica que chama um aliado |
| **Olho Distante** (pergaminho de cena) | *Clairvoyance* | Só narração |
| **Pés na Água** (pergaminho de cena) | *Water Breathing*, *Water Walk* | Só narração |
| **Pedra que Esconde** (pergaminho de cena) | *Meld into Stone*, *Nondetection* | Só narração |
| **Sol de Bolso** (pergaminho de cena): luz forte, desfaz o Breu | *Daylight* | Só narração e o Breu |

Três magias já existiam e só ganharam a ligação com o SRD: Bola de Brasa (*Fireball*), Sede do Avesso (*Vampiric
Touch*) e Pergunta ao Eco (*Speak with Dead*). Cinco entraram em técnicas que já existiam: Aquarela Falsa (*Major
Image*), Pé no Ar (*Fly*), Abrigo Dobrado (*Tiny Hut*), Recado Alado (*Sending*) e Conversa de Bicho (*Speak with
Plants*).

A **Azagaia do Relâmpago** (*Javelin of Lightning*, incomum) entrou com o lote: uma vez por missão, a azagaia vira um
raio em linha de 4d6 elétrico (Agilidade CD 13 reduz à metade).

## Itens

| No jogo | No SRD 5.2.1 | O que muda |
| --- | --- | --- |
| **Poção de Cura**: 2d4 + 2, comum | *Potion of Healing* (Poções de Cura): 2d4 + 2, comum | Igual |
| **Poção de Cura Maior**: 4d4 + 4, incomum | *Potion of Healing (greater)*: 4d4 + 4, incomum | Igual |
| **Manto de Proteção**: +1 na CA e nas salvaguardas | *Cloak of Protection* / Manto de Proteção: o mesmo, incomum | Igual |
| **Botas Élficas**: vantagem em Furtividade | *Boots of Elvenkind* / Botas Élficas: passos sem som e vantagem em Furtividade, incomum | Igual no efeito que o motor aplica |
| **Luvas de Ladrão**: +5 em Prestidigitação | *Gloves of Thievery* / Luvas da Ladinagem: +5 em Prestidigitação, invisíveis no uso, incomum | Igual no efeito |
| **Anel de resistência** ao fogo, ao frio e ao veneno (raros) | *Ring of Resistance* / Anel de Resistência: resistência a um tipo de dano, escolhido pela gema, raro | Igual; o jogo tem um item por tipo |
| **Saco do Contador**: +10 espaços na mochila | *Bag of Holding* / Bolsa de Carga: até 500 lb num volume de 64 pés cúbicos, incomum | Ideia igual, medida em espaços |

O SRD tem 277 itens mágicos no catálogo. Itens são o lugar mais fácil para reaproveitar: muitos já usam efeitos que
o motor aplica (`app/engine/equipment.py`: bônus na CA, salvaguarda, perícia, vantagem e resistência).

**Etapa 1, Parte 1 (Comum e Incomum), PR #258.** Os 83 registros comuns e incomuns que o filtro deixa entrar já
estão no jogo, com nome próprio e `origem_srd` (`app/engine/itens_srd.py`); 9 deles já existiam e só ganharam o
rastro. Como ficaram:

- **Passivos (10)** e **de motor (25)**: o efeito sai do registro (`app/engine/effects.py`). Tipos novos:
  `bonus_dano` (até +3, só à distância se o item disser), `passo_livre` (sair do corpo a corpo sem ataque de
  oportunidade), `visao_escuro`, `atributo_minimo` (o atributo vira 19, nunca baixa), `sem_critico` e
  `fecha_feridas` (estável ao cair a 0 PV, descanso curto cura em dobro). O `uso_por_missao` ganhou campos de
  efeito: condição ou dano no inimigo com salvaguarda contra a CD do item (até 17, até 6 dados, até 3 rodadas),
  condição em si mesmo, PE, tirar condição, empurrar e eco (um aliado curto). O jogador usa citando o item.
- **De cena (20)**: o narrador conta; o motor só guarda o item e a descrição.
- **Armas e escudo +1**: no SRD é um encantamento sobre qualquer arma. O inventário do jogo guarda só nomes, então
  entraram como itens prontos (Espada Longa, Adaga, Maça e Arco Longo de Têmpera; Broquel de Têmpera).
- **Poções (10)**: o efeito dura até o fim da missão e a mesma poção não acumula.
- Sem sistema de tesouro, tudo é vendido na Loja do Porto, menos o Frasco Enganoso (só por história).
- As gravuras reaproveitam as que já existem.

**Etapa 1, Parte 2 (Raro), PR #259.** Os 85 registros raros do filtro e as variantes raras de famílias
(Munição +2, Cinturão de Força da colina, Poção de Força, Pena, Estatueta, Pedras Ioun, Arma +2, Armadura +1, Escudo
+2) estão no jogo, com nome próprio e `origem_srd` (`app/engine/itens_srd_raros.py`). Os anéis de resistência ao
fogo e ao veneno já existiam e só ganharam o rastro. Nenhum teto subiu: o que passava dele foi cortado (Varinha de
Brasas 6d6 em vez de 8d6, CD 15, atributo fixado em 19, dano a mais até 2 dados). Como ficaram:

- **Motor novo** (`app/engine/effects.py` e `app/engine/itens_golpe.py`): imunidade a condição e a dano; dano a mais
  contra um tipo de criatura do bestiário ou de um tipo próprio; dados no crítico, dreno e ferida que não fecha;
  reação de item (Escudo Apara-Flechas, Anel da Esquiva); ver o invisível; desvantagem para quem ataca até você ser
  atingido; vantagem para sair de condição de técnica; +2 num atributo até 20; CA só sem armadura; resistência a todo
  dano; e no uso: cura, vida temporária, técnica guardada sem PE e sorteio numa tabela de até 6 efeitos.
- **Adaptados a mais do que o filtro dizia**: o Anel da Esquiva deixa o golpe entrar pela metade, 3 vezes por missão
  (o jogo quase não pede salvaguarda de Agilidade ao herói); o Anel da Queda Leve é vantagem em Acrobacia e um fato de
  cena (o jogo não tem dano de queda); o Cajado da Cura e o Colar de Prece curam quem usa.
- Tudo é vendido na Loja do Porto (600 a 1.200 Runas; poções a 300), menos os 3 amaldiçoados (Machado da Fúria Rubra,
  Couraça do Preço e Escudo Ímã), que só aparecem por história.

**Etapa 1, Parte 3 (Muito raro, no jogo Épico), PR #260.** Os 54 registros muito raros do filtro (com a Arma +3, a
Armadura +2 e o Escudo +3) e as variantes muito raras de famílias (Munição +3, Cinturão de Força do gelo e do fogo,
Pedras Ioun, Estatueta, Poção de Força das nuvens) estão no jogo, em 73 registros com nome próprio e `origem_srd`
(`app/engine/itens_srd_epicos.py`). A Poção de Força das nuvens é a Poção da Força Bruta da Parte 2. Nenhum teto
subiu: a Arma +3 fica em +3; o Escudo +3 fica em +2 na CA; os Cinturões de Força do gelo e do fogo ficam em Força 19
com vantagem em Atletismo; os Manuais e Tomos dão +2 até 20 e não sobem o máximo; cada dano a mais tem até 2 dados.

- **Motor novo**: livro que sobe um atributo da ficha (S1, `app/livros_atributo.py`, pelo botão Estudar, fora da
  missão, uma vez por livro em cada herói); escudo que vale com arma de duas mãos (S2); dano a mais só à distância
  contra um tipo de criatura (S3); inimigo jurado, que o uso marca e o arco fere mais (S4); poção que cura toda a vida
  e tira Exausto (S5).
- **Adaptados**: a Lâmina das Nove Vidas e a Espada do Fio Fino dão +2d8 no crítico (o chefe tem de ser vencido no
  motor, e o jogo não corta membros); a Lâmina Ligeira e a Poção da Pressa perdem a ação extra (uma ação por
  mensagem); o Tapete do Vento e a Poção do Voo viram troca de zona sem ataque de oportunidade; o Bastão da Absorção
  recupera PE três vezes por missão; o Cajado do Poder desce as técnicas para 6d6 de energia; a Espada Dançante, a
  Trompa de Bronze, a Garrafa da Brasa Presa e a Estatueta do Corcel chamam um Eco curto; as Tintas Vivas, a Esfera do
  Longe e o Bastão do Abrigo são fatos de cena.
- **Onde aparecem (decisão do Erick)**: não vão para a loja. Caem na conclusão (`app/achado_epico.py`), só de rank B
  para cima: rotina paga 1%, contrato 2%, ato de saga 4%, ato de campanha de grupo 4% para cada herói, último ato de
  saga e fim de campanha 15%; rank A e S somam metade. Repetição conta. Depois de 40 conclusões elegíveis sem achado,
  a próxima garante. A semente é a da conclusão. A peça vem das que o herói ainda não achou nem tem (consumível pode
  repetir); os 2 amaldiçoados (Placas do Avesso e Bolsa Faminta) também caem; quem já tem tudo recebe 1.000 Runas. O
  cartão da missão mostra a chance e o painel do herói mostra quantas conclusões faltam para a garantia.

**Etapa 1, Parte 4 (Lendário), PR #261.** Os 23 lendários do filtro e as variantes lendárias de famílias (Pedras
Ioun da Maestria, da Regeneração e da Absorção Maior, Cinturão de Força da tempestade e Poção de Força da tempestade,
que é a Poção da Força Bruta) estão no jogo, em 32 registros com nome próprio e `origem_srd`
(`app/engine/itens_srd_lendarios.py`). Ficaram de fora os 11 que o filtro já tirava (planos, desejos, ressurreição,
tendência e a esfera que apaga tudo). Nenhum teto subiu e a raridade não multiplica poder: a Armadura +3 fica em +2
na CA, igual à de têmpera dupla, e o Cinturão da tempestade em Força 19. O lendário junta mais efeitos numa peça.

- **Motor novo**: uso que dá Inspiração Heroica (L1, Lâmina do Bom Agouro, no lugar do desejo); reação contra quem
  usa técnicas, em que o dano entra pela metade 3 vezes por missão (L2, Anel do Encanto Devolvido e Pedra de Órbita da
  Absorção Maior, no lugar de anular a técnica).
- **Adaptados**: a Guardiã fica em +2 no ataque e no dano e +1 na CA (sem a troca por rodada); a Veste do
  Grão-Mestre dá +2 no ataque das técnicas no lugar de +2 na CD; o Bastão do Senhor fica com a forma de maça e o
  medo; a Espada do Fio Sem Fim dá +2d8 no crítico (o chefe tem de ser vencido no motor); a Pedra da Maestria dá +1
  nas salvaguardas e nos ataques no lugar de +1 de proficiência; as três Esferas, a Cola e o Solvente são de cena.
- **Onde aparecem (decisão do Erick)**: no mesmo achado da Parte 3. Quando o achado cai numa conclusão de rank A, 1
  em 4 vira lendário; no rank S, 1 em 3. A peça é uma que o herói ainda não achou nem tem; sem lendário a dar, fica o
  épico. O cartão da missão de rank A e S avisa ("1 em 4 vira lendário").
- **Livro dos Achados (PR #262, decisão do Erick: tudo à vista, em cinza)**: o botão na faixa da Guilda abre os 73
  épicos e os 32 lendários com a ficha completa, o que este herói já achou (em cor, selo "Achado"), a garantia e as
  chances por tipo de conclusão (`GET /api/personagens/{id}/achados`, `static/achados.js`, que só baixa ao abrir).

## Equipamento

**Etapa 2, Parte A (armas), PR #268.** As 23 armas do SRD que faltavam e as 2 armas de fogo entram com os números
do SRD (`app/engine/itens_srd_armas.py`), à venda na Loja do Porto pelo custo em ouro. As 12 armas, as 12 armaduras
e o escudo que já existiam ganham só o `origem_srd`. Das propriedades de arma, Alcance vira regra de zona (na zona
perto, a arma de haste golpeia mesmo com arco equipado) e Recarga vira texto; Distância já era a regra das zonas. A
munição continua sem contagem. A lança de montaria fica de fora (combate montado).

**Etapa 2, Parte B (arremesso e venenos), PR #269.** 10 itens de aventura com efeito e 9 venenos viram
consumíveis (`app/engine/itens_srd_frascos.py`): frasco jogado no inimigo (salvaguarda, dano ou condição) e veneno
passado na lâmina (3 acertos cortantes ou perfurantes). Adaptados: o fogo de frasco dá 2d4 de uma vez (no SRD, 1d4
por turno); os estrepes não dão o 1 de dano, só seguram na zona; o antídoto dá +2 em Vigor até o fim da missão (no
SRD, vantagem por 1 hora); o veneno do verme roxo e o de serpe alada ficam no teto de 6d6 e CD 17; sono e paralisia
viram Atordoado por 1 rodada. Os 5 venenos de copo (ingeridos) e o estojo de curandeiro vão para a Parte C.

**Etapa 2, Parte C (ferramentas e aventura), PR #270.** 103 itens (`app/engine/itens_srd_aventura.py`), na aba
Aventura da Loja do Porto: 32 ferramentas e instrumentos, 4 jogos (o Dragonchess vira tabuleiro das torres e o
Three-Dragon Ante, trinca de coroas), 11 focos, o estojo de curandeiro e 55 itens de aventura. Os ofícios não são
regra do jogo, então a ferramenta citada na ação dá vantagem no teste da perícia do ofício (`app/engine/itens_oficio.py`);
o foco não dá bônus de técnica, só a vantagem na perícia da Via. Os 55 itens de aventura entram sem regra nova,
exceto kit de escalada, corda e gancho (Atletismo), luneta (Percepção) e lupa (Investigação). Os 5 venenos de copo
vão na bebida de alguém da cena, fora da luta: o motor faz a salvaguarda de Vigor e marca a pessoa; se ela é um
inimigo da missão, entra na luta com menos vida e com a condição. Adaptados: sangue amargo 2d6 (SRD 1d12), torpor
deixa Lento, lágrimas da meia-noite 6d6 na hora (SRD 9d6 à meia-noite), soro da verdade marca a pessoa como sem
mentir até o fim da cena e o narrador segue a marca.

## Bestiário

**Etapa 3, PR inicial, PR #271.** Ainda sem criatura: entra o caminho. `scripts/srd52_bestiario.py` converte a
ficha do SRD com as fórmulas do jogo (o desafio dá nível e rank; vida, CA, ataque e dano ficam na faixa do nível, e o
SRD só diz a posição), e as fichas vão para `data/bestiario.json`. O deslocamento some (valem as zonas), o
multiataque vira um golpe com mais dados, e a ação lendária vira chefe. Sopros e ações com salvaguarda viram a
ação especial do inimigo, uma por criatura, com CD até 17 e recarga de 3 rodadas (no SRD, recarga no 5 ou 6 do d6).
As criaturas aparecem na Caçada, um modelo novo de contrato de rotina.

**Lote 1, feras e enxames, PR #272.** Entram 50 feras e enxames (41 no rank E, 4 no D, 4 no C e o Tiranossauro
no B), espalhados pelos cinco lugares da rotina conforme o habitat. Os enxames seguem o SRD: resistem a dano
contundente, perfurante e cortante e são imunes a agarrar, derrubar, paralisar e afins. Mordidas que prendem,
constrição, teia, rugido, algazarra e pedrada viram a ação especial, com nome em português. A Caçada só aparece
para herói com nível igual ou maior que o da criatura; nesse nível, cada classe vence cada fera em pelo menos 50%
das lutas (`tests/test_srd52_bestiario_lote1.py`).

Ficaram para depois, por decisão do Erick: as 23 de CR 0 (gato, rato, coruja e afins), as 6 montarias (cavalos,
mula, pônei, camelo) e as 10 marinhas (tubarões, polvo, baleia, plesiossauro, arquelônio, caranguejo e cavalo-marinho gigantes e o
enxame de piranhas), que não cabem numa Caçada nos lugares atuais. O enxame de garras rastejantes e o esqueleto
de cavalo de guerra vão no Lote 4.

**Lote 2, humanoides e licantropos, PR #276.** Entram 24 Caçadas: 19 foras da lei (salteadores, seita, capangas,
espiões, desertores, mago e arquimago renegados, assassino) e 5 licantropos. Para a Guilda, caçar gente é caçada de
recompensa, então os nomes dizem por que a pessoa é procurada; pirata e capitão pirata viram Saqueadores. Cada
licantropo é uma criatura só, com a ficha da forma híbrida, e a mordida maldita é só dano: a maldição não passa
para o herói. Quem conjura perde a lista de magias, e uma delas vira a ação especial, escrita à mão (Prender a
Vontade, Enredar, Chama Sagrada, Bola de Fogo, Relâmpago). Ficam fora, por decisão do Erick, os 7 de gente comum ou
da lei (plebeu, guarda, capitão da guarda, nobre, soldado, acólito e batedor) e as outras 10 fichas de forma dos
licantropos.

**Lote 3, monstruosidades e aberrações, PR #315.** Entram 37 Caçadas. Os monstros da mitologia ficam com o nome
de sempre (Harpia, Grifo, Hipogrifo, Basilisco, Cocatriz, Mantícora, Quimera, Medusa, Hidra, Roca, Minotauro); os
inventados para o D&D ganham nome nosso (Rói-Ferro, Arca Faminta, Garra-de-Penas, Verme Colossal e outros). O olhar
do basilisco e da medusa, passivo no SRD, vira a ação especial (vigor, petrificado por 1 rodada). Dois ajustes à mão,
no campo `ajuste` dos textos: o Verme Colossal sai do topo de todas as faixas (vida 120, CA 17, +9, 3d8+4; sem isso
a classe mais fraca venceria 5% das lutas), e o Verme Fervente fica imune só a fogo e resiste a frio, pela regra do
jogo de no máximo uma imunidade a dano. O Aboleth, que tem ação lendária, entra no Lote 8; o Merrow, marinho, fica
adiado.

## Condições

As 15 condições do SRD existem no jogo com o mesmo nome em português (`app/engine/condicoes.py`): Cego,
Enfeitiçado, Surdo, Exaustão, Amedrontado, Agarrado, Incapacitado, Invisível, Paralisado, Petrificado,
Envenenado, Caído, Impedido, Atordoado e Inconsciente. O jogo resume os efeitos (por exemplo, Invisível só dá
vantagem no ataque) e acrescenta condições próprias: Contido, Desorientado, Escondido, Exausto, Amaldiçoado,
Molhado, Provocado, Sem ação, Enfraquecido e Lento.

## O que mais o catálogo traz

Monstros e animais (341), classes (12) com 232 características e 12 subclasses, talentos (17), antecedentes (4),
espécies (9), equipamento (182), venenos (14), maestrias e propriedades de arma, perícias, idiomas e as tabelas de
progressão por nível. O capítulo de regras gerais do SRD (*Playing the Game* e o glossário de regras) não está em
dados; para ele, a fonte é o PDF em <https://www.dndbeyond.com/srd>.
