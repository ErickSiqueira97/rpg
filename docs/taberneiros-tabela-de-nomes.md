# Clube dos Taberneiros: tabela de nomes originais (cartão 31)

Rascunho para o Erick **aprovar ou trocar em lote**. Nada aqui está no jogo ainda: o conteúdo entra depois, pelo
importador (`scripts/gerador/`), já com os nomes aprovados.

## Regra

- A licença do pacote é restritiva: cada PDF reserva "nomes, personagens, fauna e flora" (art. 18 da Lei 9.610/98).
  Do pacote entram só o **esqueleto e os tropos**. Todo nome próprio é trocado por um nome original da casa.
- A coluna "no pacote" é **referência interna**. Ela existe para a mesa saber o que trocar e nunca vai para texto do
  jogo. (O teste `tests/test_grimdale_natal.py` já barra os nomes do Grimdale nos arquivos da missão. Os demais
  mundos ganham a mesma trava quando entrarem.)
- Nome proposto: em português, com cara de taverna e guilda, sem copiar obra conhecida nem concorrente e sem nome
  de gerador. Dentro de um mesmo povo, os nomes soam do mesmo povo (a família de cada cenário vem no topo da seção).
- Vocabulário de mar: Akália e a aventura da Maré são marítimas por decisão do Erick (20/12). Nos outros mundos, o
  mar aparece só onde a história pede (porto, navio).
- Fica fora da tabela o que é palavra comum e não nome próprio. Exemplos: raça do SRD (orc, goblin, tiefling, elfo,
  anão), título de cargo (Burgomestre, Inquisidora), sala descritiva de masmorra ("Sala do Trono", "Armazém
  Abandonado"), mapa de batalha genérico ("Fazenda", "Ferraria", "Taberna") e folclore público (Papai Noel). As
  leis com nome descritivo de Akália e Al-Kharaén ("Lei do Primeiro Gole", "Decreto do Ar Estagnado" etc.) ficam
  para o lote de cada mundo, porque são regra de cenário e não nome.

## Fonte do inventário

O pacote **não está no repositório**. Ele fica em `~/workspace/proactivity/clube-taberneiros-20-12/` (compra de
20/12): 14 pacotes em `pacotes/`, 34 PDFs convertidos em texto em `extraido/` e o cruzamento da mesa com o jogo em
`casamento-taberneiros.md`. O inventário abaixo saiu desses 34 textos: sumários, fichas dos baús, títulos de item,
masmorra, encontro e missão, e uma varredura de nomes próprios na prosa, conferida em contexto.

Cobertura: 4 cenários completos (Reino Perdido mês 1 e 2 mais o brinde; Continente Sul, Akália e Al-Kharaén meses
1 a 3, mais o brinde de Akália) e o Natal em Grimdale (só o mês 3, o único que o Erick tem). O Reino Perdido mês 3
sai em 10/01/2027 e entra numa segunda rodada desta tabela.

## Sumário

| Cenário | Nome proposto do mundo | Linhas |
|---|---|---|
| Reino Perdido: Bêbados vs Goblins | Reino da Saideira | 116 |
| Continente Sul | Terras do Meio-Dia | 167 |
| Akália | Ilhas Derradeiras | 130 |
| Al-Kharaén | Alsede (região do Areal) | 115 |
| Natal em Grimdale | Grimdale (nome do evento, decisão do Erick) | 32 |
| **Total** | | **560** |

Contagem por tipo no fim do documento.

---

## 1. Reino Perdido: Bêbados vs Goblins → Reino da Saideira

Tom cômico escancarado (decisão do Erick, 20/12). **Família de nomes:** gente de roça e de boteco, com nome de
batismo antigo (Bonifácio, Raimundo, Epaminondas) e sobrenome ou apelido de comida, bebida e ofício (Rolha, Bagaço,
Carimbo). Vilas com nome de causo. Goblins com nome curto e gutural de cozinha (Gronho, Zuco, Nhaca-Nhaca).

### 1.1 Mundo, lugares e tavernas

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Reino Perdido: Bêbados vs Goblins | mundo | Reino da Saideira | "saideira", a última rodada: o reino onde ninguém vai embora da taverna |
| Val-Bofetão | capital | Safanão-Real | safanão é tapa: a capital tem nome de briga de bar |
| Castelo Real de Val-Bofetão | castelo | Castelo do Safanão | segue a capital |
| Canto-do-Galo | vila | Cocoricó-de-Cima | vila dos galos de guerra, pelo canto deles |
| Churrasqueio | vila | Brasedo | brasa + "-edo" (lugar de): a vila do assado |
| Vila do Moinho Gigante | vila | Moinho Torto | o moinho enorme que gira errado |
| Minas de Fosso Ferrugem | mina | Minas do Prego Velho | a mina de onde só sai ferro-velho |
| Pedreira do Sono | pedreira | Pedreira do Cochilo | mesma piada do sono, palavra nova |
| Vila de Três-Pedaços | vila | Vila Meia-Dúzia | conta de feira no lugar de outra conta |
| Rola-Pedra | vila | Despenca-Seixo | vila de encosta íngreme |
| Povoado de Pastos Baixos | vila | Capim-Raso | pasto baixo, dito como na roça |
| Rio Manso | rio | Rio Preguiça | rio lento, nome de apelido |
| Forte Cerda | forte | Forte Torresmo | troca o porco do nome por outro petisco de porco |
| Pântano da Névoa-Gorda | pântano | Brejo do Bafo | névoa quente e fedida vira "bafo" |
| Floresta dos Galhos Ganchudos | floresta | Mata dos Garranchos | garrancho é galho torto |
| Vale das Brumas | vale | Vale do Defumado | a névoa vira fumaça de defumador (o vale do linguiceiro) |
| Quartel dos Esquecidos | quartel | Quartel da Sesta | quartel velho que virou asilo de veterano |
| Taverna da Última Gota | taverna | Taverna do Fundo do Copo | a taverna-sede dos veteranos |
| Alambique das Abelhas | alambique | Alambique da Colmeia Tonta | destila hidromel |
| Ponte de Pedra Sem Rio | ponte | Ponte do Rio que Foi Embora | a ponte que ficou sem rio |

### 1.2 Grupos, conflitos, costumes e lendas

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Os Basteadores | facção | Os Rabugentos da Reserva | sargentos aposentados que conspiram |
| Voz dos Basteadores | cargo | Voz dos Rabugentos | segue a facção |
| Povo das Pradarias | povo | Gente do Capinzal | campo aberto, dito na roça |
| Pacto dos Veteranos | facção | Pacto dos Joelhos Ruins | os veteranos que mandam sem mandar |
| Guarda Real de Emergência ("a Guerrilha") | facção | Guarda de Última Hora | a milícia improvisada do castelo |
| Conselho dos Quatro | facção | Mesa dos Quatro | conselho que se reúne numa mesa de bar |
| Irmandade do Ferrão Doce | facção | Confraria do Mel Azedo | sociedade secreta das abelhas |
| Galos-Imperiais | tropa | Galos de Guerra d'El-Rei | os galos recrutados por decreto |
| Coro dos Três Patetas | bando | Trio Desafinado | o original ecoa obra conhecida (Os Três Patetas): troca obrigatória |
| A Fome dos Tonéis | conflito | A Seca dos Barris | a cerveja acabou |
| A Sombra do Norte | conflito | O Bafo do Norte | o dragão acordou (ver Enxofrão) |
| O Despojo do Caldeirão | costume | A Partilha da Panela | o velório que vira banquete |
| A Marca da Caneca | moeda | O Selo do Caneco | a moeda de bronze das tavernas |
| O Código do Silêncio | lenda | A Lei do Bico Calado | juramento de não contar |
| O Poço dos Desejos | lenda | O Poço das Promessas | poço onde se joga moeda pedindo coisa |
| Farra da Colheita | festa | Arrasta-Safra | festa de fim de colheita |
| Festa da Reconciliação | festa | Festa do Abraço Torto | festa de paz mal feita |
| Hidromel de Virilin | bebida | Hidromel da Tia Bentinha | receita disputada por herdeiros |
| Noiva do Hidromel | personagem de missão | Noiva do Tonel | segue a bebida |
| Lei da Troca da Galinha | lei | Lei do Frango Emprestado | piada de lei de vila |
| Lei do Galo Falsificado | lei | Lei do Galo de Pau | idem |
| Decreto do Capacete de Ferro | decreto | Decreto da Panela na Cabeça | o capacete era uma frigideira |
| Proibição do Nome | lei | Veto do Nome | proibição de dizer o nome do rei |

### 1.3 Personagens do cenário

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Regente Barnaby (Lorde Regente Temporário) | NPC | Lorde Regente Bonifácio Rolha | regente tampão; a rolha tampa a garrafa |
| Capitão Substituto Orlo | NPC | Capitão-Tampão Osmar Muleta | comandante da milícia, interino e manco |
| Sarah Van Nielsen | NPC | Dona Sebastiana Alcatra | chefe da Mesa dos Quatro |
| Greta de Mirae | NPC | Eulália Bigodeira | porta-voz dos Rabugentos |
| Krik-Krak | NPC goblin | Nhaca-Nhaca | líder informal dos goblins; onomatopeia de mastigar |
| Mestre Alambiqueiro Bram | NPC | Mestre Alambiqueiro Juvêncio Bagaço | dono do alambique; bagaço é resto de uva e cana |
| Cobrador Chefe Malachi | NPC | Cobrador-Mor Ataíde Sinete | auditor fiscal do reino |
| Jarra Furada Barnaby | NPC | Bonifácio Caneco-Furado | recruta e campeão das tavernas; mantém a piada do xará do regente |
| Bruta, a Moleira | NPC | Parrudona, a Moleira | guardiã do Moinho Torto |
| Fizzy, o Engenheiro de Sucata | NPC | Chispa, o Remendão | artesão de sucata |
| Ignisvorn, o Devorador de Ferro | dragão | Enxofrão, o Rói-Ferro | o dragão que come ferro e fede a enxofre |
| Rei (desaparecido) | NPC | El-Rei Dom Sumiço | o rei que ninguém acha; só se o título virar nome |

### 1.4 Baú de NPCs

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Capitão Trilion | NPC | Capitão Raimundo Dose-Certa | ex-guarda que só luta bem com a dose certa de bebida |
| Grunk | NPC goblin | Gronho | embaixador goblin que fala por receita de cozinha |
| Krieben do Sino | NPC | Bartolomeu Rebate | sentinela velho e surdo da torre do sino |
| Mestre Kilavrander | NPC | Mestre Aristeu Xarope | boticário renegado |
| Zog | NPC goblin | Zuco | aprendiz de linguiceiro |
| Sir Finauder | NPC | Sir Gumercindo Lata-Velha | último cavaleiro da Guarda Real |
| Eustáquio Siblair | NPC | Epaminondas Recado | assistente pessoal do regente |
| Tobias Luftar | NPC | Crispim Picareta | minerador |
| Gina Phergaus | NPC | Jacira Pé-Ligeiro | mensageira da vila de encosta |
| Dona Hortência | NPC | Dona Arruda | curandeira solitária; arruda, a erva |
| Barão Minguado | NPC | Barão Vintém | senhor feudal falido |
| Beto Berrante | NPC | Juca Trombeta | corneteiro oficial |
| Pipo Beclair | NPC | Quinzinho Escudete | ex-escudeiro real |

### 1.5 NPCs das missões e dos encontros

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Geraldo | galo (NPC) | Galo Florisvaldo | o galo-alfa da região |
| Capitão Dácio | NPC | Capitão Ranulfo Cochilo | comandante rabugento que dorme na guarita |
| Prefeito Teodoro | NPC | Prefeito Honorato Pamonha | prefeito da vila dos nabos |
| Sargento Suverten Teplór | NPC | Sargento Fortunato Cutelo | ex-açougueiro |
| Clara Fenélia | NPC | Doutora Clotilde Balança | jovem magistrada da vila |
| Marga-Caldeirão | NPC goblin | Mãe Panelona | cozinheira dos refugiados goblins |
| Bico-Doce | NPC goblin | Papa-Mel | chefe de bando goblin |
| Percival | NPC | Dom Filisberto Pé-de-Mesa | nobre que pesca assado da mesa com vara |
| Sir Baldo | NPC | Sir Nicanor | o cavaleiro da lança torta |
| Edmundo (fantasma) | NPC | Fantasma Adalberto | a assombração que só quer jogar baralho |

### 1.6 Bestiário

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Galinhas de Casca de Ferro | criatura | Galinhas de Casco-Duro | galinhas blindadas |
| Galinha dos Ovos de Ferro | criatura | Galinha Poedeira de Chumbo | da lenda do queijo e do ovo |
| Abelhas Grudentas | criatura | Abelhas Melequentas | mel que gruda |
| Abelhas-do-Resíduo | criatura | Abelhas-do-Bagaço | vivem do resto do alambique |
| Caracóis do Eco | criatura | Caramujos Repetidores | repetem o que se diz |
| Goblin das Adegas | criatura | Goblin de Porão | mora nas adegas |
| Corvos de Escama Cinza | criatura | Corvos de Pena de Lata | corvo com pena de metal |
| Ursos de Entulho | criatura | Ursos do Ferro-Velho | urso montado de entulho |
| Criadores de Cinza | criatura | Brasulhos | monstro de pedra de moinho e brasa |
| Crias de Ignisvorn | criatura | Crias do Enxofrão | segue o dragão |
| Sapo-Barril de Lodo | criatura | Sapo-Pipa do Brejo | sapo do tamanho de uma pipa de vinho |
| Núcleo de Brasa Eterna (loot) | material | Miolo de Brasa-Teimosa | o cristal que não apaga |

### 1.7 Itens (loot)

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| A Frigideira da Coroação | item | A Panela da Posse | o "capacete" do decreto |
| O Xarope da Sobriedade Forçada | item | O Elixir do Juízo à Força | cura a bebedeira na marra |
| A Caneca Matriz | item | O Caneco-Mãe | a caneca que mede as outras |
| A Lança Torta de Sir Baldo | item | O Espeto Empenado de Sir Nicanor | arma desengonçada que acerta |
| O Apito do Silêncio | item | O Assobio Mudo | apito que abafa o som |
| A Prancheta do Auditor | item | O Livro-Caixa do Cobrador | item do Cobrador-Mor |
| O Eixo Voador do Moinho | item | A Roda Fujona do Moinho | peça do Moinho Torto |

### 1.8 Quadro de missões

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| O Correio do Rei Traído | missão | A Carta que o Rei Não Leu | correspondência desviada |
| O Resgate do Barril Sagrado | missão | O Tonel Bento Sumiu | o barril da festa foi levado |
| A Dívida de Chaleira | missão | A Questão dos Três Bules | briga de vila por três bules de cobre |
| O Decreto da Galinhada | missão | O Alistamento dos Galos | decreto que recruta os galos |
| Sopa de Pedra | missão | O Caldo da Paz | o título do pacote ecoa conto popular; o nosso é outro |
| A Batalha da Ponte Sem Rio | missão | A Guerra da Ponte Enxuta | na Ponte do Rio que Foi Embora |
| O Resgate na Colmeia | missão | Preso no Favo | resgate dentro da colmeia |
| A Vingança de Geraldo | missão | O Troco do Galo Florisvaldo | o galo quer revanche |
| O Duelo de Mímica | missão | O Desafio Calado | duelo sem palavra na pedreira |
| O Banquete do Barão Falido | missão | O Jantar Fiado do Barão | banquete sem dinheiro |

### 1.9 Encontros aleatórios (brinde)

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| O Testamento do Taberneiro | encontro | A Última Vontade do Dono do Bar | tira também a palavra da marca |
| Concurso Elegante | encontro | Desfile de Gala na Lama | concurso de roupa na estrada |
| A Disputa pelo Salmão | encontro | A Briga do Bacalhau | briga de peixe |
| O Carteiro | encontro | O Mensageiro Perdido | carteiro sem rumo |
| Fantasma Falastrão | encontro | A Assombração Tagarela | é o Fantasma Adalberto |
| Pega-Pega | encontro | Corre-Cotia | brincadeira de roda |
| Na Beira do Precipício | encontro | No Fio do Barranco | à beira do abismo |
| Barris no Morro | encontro | Tonéis Ladeira Abaixo | barris rolando morro abaixo |
| Galinha de Ouro | encontro | A Franga Dourada | a galinha que vale ouro |

---

## 2. Continente Sul → Terras do Meio-Dia

Mundo político e militar. **Famílias de nomes, uma por povo:**

- **Elfos do império** (Turgón): nomes latinos suaves, de luz e orvalho, com final em "-ino" e "-ana" (Lumiana,
  Aurino, Candorina, Orvalhana).
- **Reino humano** (Rúm): nomes de reis ibéricos antigos (Ordonho, Fruela, Bermudo, Ramiro) e sobrenomes duros
  (Rijo, Cravo, Gume).
- **Anões** (Montanhas Proibidas): ofício de forja e mina (Bigorna, Marreta, Cinzel, Fole), com clãs de apelido
  de corpo (Queixo-de-Ferro).
- **Tieflings**: virtude ou defeito como nome (Paciência, Teimosia, Prudência, Constâncio). É o costume do povo.
- **Centauros e feras do bosque**: nome de som e casco (Casco-Velho, Bramido).
- **Orcs e mercenários**: apelido de briga (Racha-Dente, Torquês).
- **A Maré** (aventura): sal, piche e breu.

### 2.1 Mundo, reinos, cidades e regiões

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Continente Sul | mundo | Terras do Meio-Dia | "meio-dia" é o sul, dito à antiga |
| Vermor | continente inteiro | Grande Cerrania | a massa de terra de serras |
| Bartist | continente de origem dos elfos | Ultramar Velho | a terra que os elfos deixaram |
| Estreito de Ohm | estreito | Estreito do Suspiro | a passagem entre as duas metades |
| Turgón (Reino/Império de Turgón) | império élfico | Império de Lumiar | luz élfica |
| Glór (Cidade do Sol Prateado) | capital élfica | Orvalhana | cidade do orvalho; apelido novo: "a Cidade da Manhã Fria" |
| Farlong | cidade élfica | Altaneira | a cidade das torres e da economia de altitude |
| Rúm (Reino de Rúm) | reino humano | Reino de Aldravas | aldrava, a batedeira de porta: reino de portões |
| Lebel | fortaleza | Fortaleza de Atalaia-Mor | fortaleza de vigia do reino |
| Fändrel | cidade livre | Vilaforca | a cidade do portão das forcas e das milícias |
| Quermón | cidade-quartel | Murália | cidade murada e militar |
| Númen | porto | Porto Conchal | porto de pesca; litoral pedido pela história |
| Ymã | região erma | Ermal | o ermo dos lobos |
| Vila de Jerk | vila tiefling | Vila Paciência | nome de virtude, costume tiefling |
| Vila Marthan | vila tiefling | Vila Teimosia | vila da resistência |
| Montanhas Proibidas | montanhas | Serras Vedadas | as serras fechadas dos anões |
| Montanhas de Cirnár | montanhas distantes | Montes da Lonjura | de onde os anões vieram |
| Montanhas Nevoentas | montanhas | Serra da Cerração | segue o clima |
| Minas de Garathûn (Abismo de Garath) | mina e abismo | Minas do Fundão-Negro (Abismo do Fundão) | mina anã funda demais |
| Ilha de Khaz-Dûr | ilha | Ilha de Pedra-Surda | o original soa a nome anão de obra conhecida: troca obrigatória |
| Floresta Rochosa | floresta | Bosque das Lajes | floresta de pedra |
| Floresta Ziräe | floresta | Bosque Tramado | mata fechada dos centauros e faunos |
| Bosque dos Espectros | bosque | Capão dos Penados | capão é mata pequena; penado é alma penada |
| Bosque dos Espinhos | bosque | Espinheiral | mata de espinho |
| Mar Negro | mar | Mar de Piche | "Mar Negro" é nome de mar real |
| Porto do Sal | vila de pescadores | Vila Salmoura | a vila da aventura da Maré |
| Torre de Kryvaar | torre | Torre Corcunda | torre torta em ruína |
| Periferia de Glór | bairro | Arrabalde de Orvalhana | segue a capital |

### 2.2 Lugares dentro das cidades

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Castelo de Alva-Pedra | castelo | Castelo de Pedra-Orvalho | castelo da capital élfica |
| Sala do Trono do Sol | salão | Salão do Sol Parado | sala do trono élfico |
| Cais da Prata | cais | Cais do Argento | a entrada rica da capital |
| Pátio da Alvorada | arena | Pátio do Primeiro Raio | arena no centro da capital |
| Conservatório da Lua (de Barad) | estufa | Estufa da Lua | estufa de cristal dos clérigos |
| Castelo de Antíner | castelo | Castelo de Invernália | castelo dos jardins de gelo |
| Jardins de Gelo | jardim | Jardins de Geada | segue o castelo |
| Citadela dos Oito | cidadela | Cidadela das Oito Lanças | a cidadela de Murália |
| Sala do Mapa de Sangue | salão | Sala do Mapa Rubro | onde os generais marcam a guerra |
| Forja de Homens | muralha-quartel | Pilão de Homens | onde se fazem soldados |
| Portão dos Enforcados | portão | Portão das Cordas | a entrada de Vilaforca |
| Rua dos Narkels | rua | Rua dos Penhores | a rua dos juramentos de servidão |
| Prisão da Rua dos Narkels | prisão | Cadeia da Rua dos Penhores | segue a rua |
| Prisão de Yaman Dúl | prisão | Cárcere do Limo | prisão úmida de grades |
| Mercado das Sombras | mercado | Feira do Escuro | mercado clandestino |
| Cais das Mil Búzios | cais | Cais dos Mil Cabos | o cais grande do porto |
| Bastilha do Farol | fortaleza | Bastilha da Lanterna | fortaleza no promontório do porto |
| Salão dos Três Clãs | salão anão | Salão das Três Forjas | onde os clãs se reuniam |
| Gruta do Eco | gruta | Gruta que Responde | gruta dos anões |
| Bastião da Mola Forte | bastião | Bastião do Ressorte | fortaleza de mina |
| Círculo dos Sete Símbolos | local sagrado | Roda das Sete Pedras | monólitos sagrados dos tieflings |
| Igreja dos Três Reis | igreja | Igreja dos Três Coroados | culto dos reis élficos divinizados |
| Estátua dos Três Reis | estátua | Estátua dos Três Coroados | segue a igreja |

### 2.3 Facções, povos e grupos

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Clã Thadar | clã anão | Clã Torcato | segue o rei fundador (ver Torcato) |
| Clã Dentes de Aço | clã anão | Clã Queixo-de-Ferro | clã guerreiro |
| Clã Martelos de Sangue | clã anão | Clã Marreta Rubra | clã rival |
| Bando do Rato | bando | Bando da Ratazana | contrabandistas e receptadores |
| Culto Onipresente | culto | Culto de Toda Parte | culto que está em todo canto |
| Cultistas do Olho de Sangue | culto | Cultistas da Pupila de Piche | o culto da aventura da Maré |
| Milícias de Fändrel | milícia | Milícias de Vilaforca | segue a cidade |
| Militares de Quermón | tropa | Soldados de Murália | segue a cidade |
| Nobres de Quermón / Nobres de Turgón | nobreza | Nobres de Murália / Nobres de Lumiar | segue os lugares |
| Guarda Real da Rainha Celeeril | guarda | Guarda Real da Rainha Lumiana | segue a rainha |
| Soldado de Elite de Turgón | tropa | Soldado da Guarda Lumiar | inimigo da aventura da Maré |
| Três Reis (Barad, Alrosfin e Lethan) | divindades | Três Coroados (Aurino, Celsino e Lucindo) | reis élficos tornados deuses |
| Rei Barad | rei divinizado | Rei Aurino | "-ino" élfico |
| Rei Alrosfin | rei divinizado | Rei Celsino | idem |
| Rei Lethan | rei divinizado | Rei Lucindo | idem |
| Lua de Barad | lua/culto | Lua de Aurino | segue o rei |
| Vilas Tieflings | região | Vilas da Brasa | as vilas do povo de chifre |
| Sete Braceletes dos Reis Tieflings | relíquia | Sete Braceletes dos Reis de Brasa | relíquias perdidas |

### 2.4 História e lendas

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| A Fissura na Coroa | capítulo de lore | A Rachadura na Coroa | mantém a imagem, outra palavra |
| O Rancor das Sombras | lore | A Mágoa Velha | rancor antigo entre os reinos |
| Batalha de Gólls | batalha | Batalha de Vau-Sangrado | a grande batalha antiga |
| A Traição de Cadnung | evento | A Traição de Cendrim | segue o traidor |
| A Lenda de Nyardhra | lenda | A Lenda de Umbrália | segue a entidade |
| Despertar da Serpente | lenda | O Despertar da Serpe | serpe, forma antiga de serpente |
| A Desolação de Ymã | evento | A Desolação do Ermal | segue a região |
| Repressão Tiefling | evento | O Arrocho | perseguição aos tieflings |
| Sangrenta Guerra de Clãs | guerra | Guerra das Forjas Partidas | guerra civil anã |
| Lei da Lâmina Aberta | lei | Lei do Fio Nu | lei de Vilaforca |
| Lörk (gênio lendário) | lenda | o gênio Azulém | gênio que concede desejo |

### 2.5 Personagens do cenário

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Rainha Celeeril | NPC (rainha élfica) | Rainha Lumiana | família élfica |
| Tanit'ah ("Santidade") | NPC (líder religiosa) | Candorina, a Pureza | "cândido" é puro; família élfica |
| Cadnung | NPC (elfo traidor) | Cendrim | cinza + final élfico |
| Rei Égaro | NPC (rei de Rúm) | Rei Ordonho | rei ibérico antigo |
| Garlee (Príncipe de Rúm) | NPC | Príncipe Fruela | idem |
| Príncipe Timbár | NPC | Príncipe Froilão | idem |
| Rei Honório | NPC (rei antigo de Rúm) | Rei Ramiro | idem |
| Kerlor | NPC (sucessor) | Rei Bermudo | idem |
| Capitão-Mor Dartan | NPC | Capitão-Mor Gonçalo Rijo | oficial do reino humano |
| Coronel Gilkor | NPC | Coronel Mendo Cravo | líder militar das vilas ocupadas |
| Rei Thadar | NPC (rei anão) | Rei Torcato | nome de forja, antigo |
| Princesa Thaia | NPC (anã) | Princesa Brites | filha do rei Torcato |
| Kilion | NPC (patriarca anão cultuado) | Patriarca Aldonço | antepassado venerado |
| Garanin | NPC (anão ganancioso) | Usurário Gualdim | o anão que juntou os rebeldes |
| Agarel Punho de Cobre | NPC (anão) | Dom Fagundes Peito-de-Latão | senhor anão das forjas |
| Dakkar | fera (tigre dente-de-sabre) | Tição | o tigre do Dom Fagundes |
| Rato | NPC | Ratazana | chefe do Bando da Ratazana |
| Tortto Perna-de-Aríete | NPC | Tortulho Perna-de-Pilão | mercenário de perna de arrombar porta |
| Barakas | NPC (líder comunitário tiefling) | Constâncio | virtude como nome |
| Patriarca Thumbár | NPC (centauro) | Patriarca Casco-Velho | chefe dos centauros |
| Vulkerbór | NPC (centauro colossal) | Bramido | o centauro gigante |
| Marlin | NPC (chefe de milícia) | Tristão Mão-Rota | mercenário que usa a guarnição |

### 2.6 Baú de NPCs

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Soraia, a Mão Aberta | NPC (freira) | Irmã Socorro, a Mão Dada | freira caridosa |
| Coronel Zirzkiéf, o Caído | NPC | Coronel Zózimo, o Rebaixado | ex-comandante |
| Nívea Sintarin | NPC (embaixadora tiefling) | Embaixadora Prudência Sarça | virtude como nome |
| Rorik do Garrafão | NPC (estalajadeiro anão) | Casimiro Pipa-Cheia | dono de estalagem |
| Mestre Livaak | NPC (acadêmico) | Mestre Tertuliano Lousa | obcecado pelo Bosque das Lajes |
| Yaarden Sandrel | NPC (jovem desertor) | Ivo Matacão | matacão é pedregulho |
| Simon Vargas | NPC (mercenário torturador) | Rufo Torquês | torquês, a tenaz |
| Comandante Vanaarken | NPC (oficial veterano) | Comandante Lourival Estribo | cavalaria antiga |
| Gideon Jubás | NPC (ferreiro idoso) | Mestre Gervásio Fole | fole de forja |
| Brannok "Quebra-Espinha" | NPC (capitão de mineração) | Belchior Fura-Serra | apelido de mineiro |
| Inquisidor Malakor | NPC (elfo fanático) | Inquisidor Silvestre Lírio | braço direito da Candorina |
| Goruk Histér | NPC (mercenário orc) | Gorjão Racha-Dente | apelido de briga |
| Thalita Uluibiara | NPC (fazendeira e veterinária) | Jandira Sabiá | nome de roça brasileira |
| Dario "Duas-Caras" | NPC (guia gnomo) | Quico Vira-Casaca | o apelido original é o de um vilão conhecido dos quadrinhos: troca obrigatória |
| Fissandre Korlác | NPC (mercador) | Fabrício Moedeiro | mercador humano |

### 2.7 Vilões (Conheça o Vilão)

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Inquisidor Vane | vilão | Inquisidor Dâmaso Cal | cal queima; chefe da campanha |
| General Guímen | vilão | General Afonso Riste | "em riste", a lança pronta |
| Morvath Devries | vilão | Morvano Degredo | degredo é exílio |
| Lady Lyana | vilã | Dama Violante Maresia | vilã do navio; litoral pedido pela história |
| Raden Tzabor | vilão | Teodorico Tisna | tisna é fuligem, palavra regional |

### 2.8 NPCs das missões e da aventura

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Vaelen | NPC (aventura da Maré) | Elmano | herói da aventura |
| Kira | NPC (aventura da Maré) | Marília | companheira da aventura |
| Joram | NPC (aldeão da Vila Salmoura) | Josué Remendo | o morador que recebe o grupo |
| Guardiã | espada | Vigilante | a espada que sela o abismo |
| Avatar da Maré Negra | chefe | Avatar da Maré de Piche | chefe final da aventura |
| Nyardhra | entidade | Umbrália, a Afogadora | a entidade abissal |
| Mortalha de Sal | navio | Sudário de Salitre | o navio da Dama Iolanda |
| Estrela do Norte | navio | Setentrião | o navio sem tripulação |
| Capitão Vince | NPC | Capitão Ximeno | chefe das embarcações do porto |
| Capitão Vorn | NPC | Capitão Brasco | comandante da invasão do Clã Queixo-de-Ferro |
| Capitão Alistair | NPC | Capitão Lisandro | oficial de uma missão |
| Izlák Defries | NPC (magnata morto) | Isaltino Dobrão | dobrão, a moeda grande |
| Garret | NPC (besteiro) | Garcia Virote | virote, a seta da besta |
| Pilker | NPC (clérigo) | Frei Pascoal | clérigo do porto |

### 2.9 Bestiário

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Goblins dos Ermos | criatura | Goblins do Descampado | goblin é raça do SRD; muda o lugar |
| Nimbus dos Campos | criatura | Nuvíolos dos Campos | criatura de nuvem, nome novo |
| Harpias do Estreito | criatura | Harpias do Suspiro | segue o estreito |
| Aranhas de Éler | criatura | Aranhas do Breu | aranha das trevas da mata |
| Olho de Éler (loot) | material | Olho do Breu | segue a aranha |
| Wargs de Ymã | criatura | Lobeiros do Ermal | "warg" é termo marcado da fantasia conhecida; o jogo já tem Lobo e Lobo Atroz |
| Faunos de Ziräe | criatura | Faunos do Tramado | segue o bosque |
| Centauros de Ziräe | criatura | Centauros do Tramado | idem |
| Basilisco do Mar Negro | criatura | Basilisco do Mar de Piche | segue o mar |
| Verme das Minas de Garathûn | criatura | Verme do Fundão | segue a mina |
| Cães da Maré | criatura | Cães da Ressaca | inimigo da aventura |

### 2.10 Itens (loot)

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Veneno de Zirmák | item | Peçonha de Zarcão | zarcão, o pigmento vermelho |
| Rosário do Inquisidor | item | Terço do Inquisidor | do Inquisidor Dâmaso Cal |
| Martelo de Thadar | item | Martelo de Torcato | segue o rei anão |
| Carta de Corso de Fändrel | item | Carta de Corso de Vilaforca | segue a cidade |
| Diário do Capitão | item | Diário de Bordo Rasgado | diário do navio |

### 2.11 Quadro de missões e aventura

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Maré Negra | aventura | A Maré de Piche | carro-chefe do mundo |
| O Resgate do Filhote de Warg | missão | O Filhote do Lobeiro | segue a criatura |
| O Navio Sem Tripulação | missão | O Setentrião Vazio | segue o navio |
| A Epidemia de Fogo | missão | A Febre Ardente | doença que queima |
| Tribunal das Sombras | missão | O Júri do Escuro | julgamento clandestino |
| A Prisão da Rua dos Narkels | missão | A Cadeia da Rua dos Penhores | segue a rua |
| O Tremor | missão | O Chão Inquieto | terremoto nas minas |
| O Cerco dos Centauros | missão | Os Cascos no Portão | centauros cercam a vila |
| O Testamento do Mercador | missão | A Herança do Dobrão | segue o Isaltino Dobrão |
| O Tigre de Agarel | missão | O Tigre de Fagundes | segue o Dom Fagundes |
| O Bardo sem Memória | missão | O Menestrel Esquecido | bardo que perdeu a memória |
| Galerias Submersas (cap. 3) | capítulo | As Galerias Alagadas | capítulo da Maré |
| O Coração da Cripta (cap. 6) | capítulo | O Miolo da Cripta | idem |
| Altar do Selo | lugar da aventura | Altar do Lacre | onde o abismo foi selado |
| Fenda do Sal | lugar da aventura | Fenda da Salmoura | sala do selo |

---

## 3. Akália → Ilhas Derradeiras

Arquipélago marítimo, à beira do fim (mar liberado pelo Erick em 20/12). **Família de nomes:** cada ilha tem nome
de ofício ou de paisagem em português (Seara, Fornalha, Alagadiço, Vigília). As pessoas têm nome de batismo antigo
com sobrenome de ofício do mar, da forja ou da lavoura (Calafate, Braseiro, Seara). Os gentílicos seguem a ilha
(fornalhense, alagadense). Os "totens" de energia viram **Esteios**, o que segura as ilhas de pé.

### 3.1 Mundo, ilhas e lugares

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Akália | mundo (arquipélago) | Ilhas Derradeiras | as últimas ilhas antes do fim |
| Aethelgard | ilha | Seara Grande | ilha verde das fazendas |
| Meridion | ilha | Fornalha | ilha militar e industrial |
| Mýr | ilha | Alagadiço | ilha de pântano, isolada |
| Nova Halam / Nova Kalam | ilha | Nova Vigília | ilha do norte que busca transcendência; o pacote grafa dos dois jeitos |
| Highhaven | cidade | Guarita Alta | a guarita da Seara Grande |
| Porto Quebrado | porto | Porto dos Remendos | porto que vive de consertar |
| Karkas | capital de Fornalha | Caldeira | cidade de caldeiras |
| Skalla | vila de sal | Salineira | vila dos depósitos de sal |
| Arenata | cidade em bacia vulcânica | Bacia do Borralho | borralho é a cinza quente |
| Kortiza (Pirâmides de Alabastro) | cidade | Cal-Branca (Pirâmides de Cal-Branca) | pirâmides brancas no centro da bacia |
| Velos | porto principal | Porto Cristaleiro | porto de entrada do arquipélago |
| Portão de Vidro | portão | Portão Espelhado | a entrada do Porto Cristaleiro |
| Antiga Biblioteca de Velos | biblioteca | Velha Biblioteca do Cristaleiro | segue o porto |
| Atol de Varos | atol | Atol Liso | onde se caminha sobre a água |
| Monte Cinzento | monte | Monte Esfumado | onde fica o Esteio de Fornalha |
| Montes de Ferro | montanhas | Serra da Cravelha | ao norte de Fornalha |
| Falésias de Calcário | falésias | Falésias de Giz | borda da capital |
| Cinturão de Navalhas | mar de recifes | Colar de Recifes-Faca | o mar que corta ao redor da ilha |
| Estreito dos Lamentos | estreito | Estreito das Carpideiras | carpideira chora em enterro |
| O Estaleiro de Ossos | estaleiro | Estaleiro das Costelas | praia de carcaças de navio |
| Vale dos Ancestrais | vale | Vale dos Avós | travessia sagrada |
| Vila de Outrora | vila | Vila de Antigamente | vila presa no passado (também encontro) |
| Velho Farol de Luanne | farol | Farol da Velha Aurora | o farol da aventura |
| Ilha-Navio | ilha | Ilha-Caravela | o maior tesouro e maldição |
| Jardim das Estátuas | jardim | Jardim dos Parados | para os alagadenses, falha do mundo |
| Lil-Biznyar | região longínqua | Além-Bruma | de onde vem o sino |
| Mar Morto (fenômeno) | fenômeno | Mar Parado | "Mar Morto" é nome de mar real |
| A Grande Âncora (conto) | lenda | A Âncora do Mundo | o que segura o arquipélago |

### 3.2 Esteios (os totens de energia)

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Totens | fonte de poder | Esteios | o que mantém as ilhas de pé |
| Totem de Meridion | fonte de poder | Esteio de Fornalha | segue a ilha |
| Totem de Mýr | fonte de poder | Esteio do Alagadiço | idem |
| Totem de Nova Kalam | fonte de poder | Esteio de Nova Vigília | idem |
| Falso Sol | artefato | Sol de Lata | luz concentrada só na elite |

### 3.3 Povos, religiões e facções

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Calérios / Igreja Caléria / Calerismo | religião | Terrosos / Igreja Terrosa / Terrismo | quem crê que o solo é sagrado |
| Aufélias | religião | Brumeiros | os místicos do Alagadiço |
| Meridianos | gentílico | fornalhenses | segue a ilha |
| Mýrianos / Myrinianos | gentílico | alagadenses | idem |
| Kalamita | gentílico | vigilenses | idem |
| Cinco Dogmas Mýrinianos | preceitos | Cinco Preceitos do Alagadiço | idem |
| Apóstatas | grupo | Desgarrados | os que saíram do ciclo |
| Antiga Ordem | ordem | Ordem Primeira | fórmulas perdidas |
| Nova Aliança (do Oeste) | aliança | Pacto do Poente | Seara Grande com Nova Vigília |
| Consórcio | companhia | Companhia de Fornalha | quem financia as fragatas |
| Libertadores | facção | Desamarrados | a união que se diz libertadora |
| Idioma das Lanternas | língua | Língua dos Lampiões | o silêncio preenchido por luz |
| Código das Luzes | código | Código dos Lampiões | idem |
| Luzes-Vivas | especialistas | Lampioneiros | quem fala a língua da luz |
| Caminhantes de Cristal | grupo | Andarilhos de Quartzo | os mineiros de cristal |
| Marinha Real | marinha | Armada da Seara | a marinha da rainha |

### 3.4 História e lendas

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Guerra do Grão e Metal | guerra | Guerra da Espiga e da Bigorna | lavoura contra forja |
| Grande Conversão | evento | A Grande Fundição | converter tudo em aço |
| O Menino do Farol | santo padroeiro | O Menino da Lanterna | santo dos que não têm nada |
| Vento dos Mil Anos | conto | O Vento Milenar | guardião dos órfãos |
| Brisas do outro mundo | lenda | Sopros de Além | mesma imagem, outra palavra |

### 3.5 Personagens do cenário

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Imperador Mordak Circán, o Malho | NPC | Imperador Tarcísio Braseiro, o Malhador | imperador de Fornalha |
| Rainha Sigmund von Aethel, a Senhora do Grão | NPC | Rainha Dorotéia Seara, a Dona do Trigo | rainha da Seara Grande |
| Regente Kaelen Zhig-nee | NPC | Regente Anastácio Taboa | regente do Alagadiço |
| Príncipe Norbel Kalam | NPC | Príncipe Adauto Vigília | príncipe de Nova Vigília |
| Suma Sacerdotisa Krayla Selerian | NPC | Suma Sacerdotisa Judite Maré-Baixa | guardiã do Esteio |
| Malachai | NPC (da Igreja Caléria) | Cônego Osório | padre da Igreja Terrosa |

### 3.6 Baú de NPCs

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Barnaby Fulgraz | NPC | Belarmino Fagulha | contrabandista |
| Doutor Thaddeus Zumbár | NPC (cirurgião) | Doutor Evaristo Sutura | conversa com o bisturi |
| "Gaby" (o bisturi) | objeto com nome | Dona Lili | o bisturi de estimação do doutor |
| Madame Késpera | NPC (chantagista) | Madame Zenóbia | vive de segredo alheio |
| "Corvo Caolho" (a chantagem dela) | arma com nome | Gralha Zarolha | a "melhor arma" da madame |
| Capitão Corisco | NPC | Capitão Trovisco | "Corisco" é o apelido de um cangaceiro histórico famoso |
| Gertrudes van Aarten, "Quebra-Âncoras" | NPC (estalajadeira) | Dona Genoveva Arranca-Amarra | dona da estalagem do caranguejo-titã |
| Baronesa Genevieve de Vries | NPC | Baronesa Clarimunda | nobre |
| Jax, o Isca | NPC | Zeca, a Isca | pescador azarado |
| Alistair Zigraél | NPC | Aristides Zaragata | zaragata é briga de rua |
| Corinne Láchia | NPC (assassina) | Rosaura Silente | matadora quieta |
| Ulfgard Cieren | NPC | Olegário Cerração | cerração é névoa fechada |
| Básilio Eckelbert | NPC (historiador exilado) | Teotônio Almanaque | sabe tudo de data |
| Valéria Damian | NPC | Leonilda Damasco | mulher de negócio |
| Duque Nicholas Kraten | NPC (magnata) | Duque Fulgêncio Cofre | o dono do dinheiro |
| Guarda-costa do Duque | NPC | Guarda-costas do Duque Fulgêncio | segue o duque |
| Julian Tibérius | NPC | Marcelino Pomposo | nobre vaidoso |
| "Cala-Boca" Naxon | NPC | Januário "Boca-Costurada" | cortaram a língua dele |
| Rei do Lixo | NPC | Barão do Refugo | o autoproclamado rei da sucata |

### 3.7 NPCs das missões, dos encontros e da aventura

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Carijó | NPC (guia) | Pintado | guia dos pântanos; o original é também nome de um povo indígena |
| Brás do Lodo | NPC | Tonhão do Lamaçal | brutamontes de traje de mergulho |
| Pip | NPC | Tatu | o dono da graxa roubada |
| Eneas Humpler | NPC (aventura do farol) | Eleutério Corcova | o homem que espera no farol |
| "Pipoca", "Faísca", "O Grande Booom" | bombas com nome | Traque, Estalinho e O Estouro-Mor | os apelidos das bombas de uma NPC |
| "Almirante do Nada" | NPC | Almirante de Coisa Nenhuma | navega sozinho num bote |
| O Soberano dos Céus (o bote) | barco | Rei das Nuvens | o nome pintado no bote |

### 3.8 Vilões (Conheça o Vilão)

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Sílven d'Lamour | vilão | Florisbelo d'Amargura | vilão vaidoso |
| Agnês Vane, a Mãe de Ferrugem | vilã | Matilde Cobreira, a Avó do Azinhavre | azinhavre é o verde do cobre velho |
| Boran Kelaquer | vilão | Borja Calafate | calafate veda casco de navio |
| Lebert Vaanaken | vilão | Leovigildo Vazante | vazante é maré que baixa |
| O Evangelista de Ferro | vilão | O Apóstolo das Engrenagens | pregador da Grande Fundição |

### 3.9 Bestiário

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Verme da Escama Seca | criatura | Minhocão Salgado | verme de sal |
| Albatroz de Ventre-Aberto | criatura | Albatroz Bucho-Roto | ave de barriga aberta |
| Yadorák (e a Gordura de Yadorák) | criatura | Tocaieiro (Banha de Tocaieiro) | predador que salta de tocaia |
| Acto-do-Nevoeiro | criatura | Bicho-da-Cerração | couro usado nas máscaras |
| Aranha de Sal | criatura | Aranha-Salina | glândulas de filtrar água |
| Vultos de Sal | criatura | Esqueletos de Maresia | marinheiros afogados que andam |
| Leviatã Abissal | criatura | Bocarra das Fossas | "leviatã" é nome bíblico e de muita obra |
| Sentinelas de Bronze | criatura | Bonecos de Bronze | autômatos do farol |
| Revoada das Máscaras (criaturas) | criatura | Carrancas Voadoras | carranca, a figura de proa do rio |
| Guardiões de Cera | criatura | Velados de Cera | guardiões da Vila de Antigamente |

### 3.10 Itens (loot)

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Pulmão de Sifão | item | Guelra de Couro | máscara de respirar na água |
| Sino de Lil-Biznyar | item | Sino de Além-Bruma | detecta ar ruim |
| Lanterna de Óleo de Verme | item | Lampião de Banha de Minhocão | segue a criatura |
| Adaga Arraia | item | Punhal-Raia | arma de pirata do Alagadiço |
| Botas de Iaman-Zul | item | Botas de Pé-Enxuto | botas de chumbo de andar no fundo |

### 3.11 Masmorras

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Ruínas da Praia Rasa | masmorra | Ruínas da Prainha | praia de ruína |
| Salão dos Pesquisadores | masmorra | Sala dos Sábios Afogados | laboratório alagado |
| Câmaras de Proteção | masmorra | Câmaras do Abrigo | abrigo antigo |
| Poço das Moedas | masmorra | Poço dos Patacos | pataco é moeda velha |
| Trono de Xih'rar | masmorra | Trono de Xerém | palacete de um capitão |

### 3.12 Encontros aleatórios (brinde)

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| A Superfície de Vidro | encontro | A Água Empedrada | o mar que repete o passado |
| O Farol sem Ilha | encontro | A Luz Sem Chão | luz no meio do mar |
| Mão Única | encontro | Caminho Sem Volta | trilha que se desfaz atrás |
| O Estranho Altar | encontro | O Altar Torto | altar dos diabinhos |
| Revoada das Máscaras | encontro | Bando de Carrancas | segue a criatura |
| O Coral Faminto | encontro | O Recife Comilão | coral que cresce e come |

### 3.13 Quadro de missões e aventura

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| A Subida do Farol | aventura | Degraus do Esteio | não pode lembrar a missão "Farol de Véspera" do jogo |
| A Isca Perdeu a Sorte | missão | O Azar do Zeca | segue o Zeca |
| Febre do Ouro Negro | missão | A Corrida do Óleo Escuro | corrida do óleo |
| A Dança das Navalhas | missão | O Baile das Facas | duelo de lâmina |
| O Aquário dos Desesperados | missão | O Tanque dos Aflitos | gente presa num tanque |
| A Marcha dos Ossos de Sal | missão | O Desfile dos Afogados | segue os Esqueletos de Maresia |
| O Resgate de Graxa de Pip | missão | A Graxa do Tatu | segue o Tatu |
| O Roubo do Saco de Ossos | missão | Quem Levou os Ossos? | furto de relíquia |
| O Poço dos Segredos | missão | A Cisterna dos Cochichos | poço que guarda segredo |
| O Navio de Gelo Negro | missão | O Casco Congelado | navio preso no gelo |
| O Arquivo Inundado | missão | Os Papéis Encharcados | arquivo debaixo d'água |
| O Almirante Contra o Leviatã | missão | O Almirante de Coisa Nenhuma | caça à Bocarra num bote |

---

## 4. Al-Kharaén → Alsede (região do Areal)

Região do deserto que o jogo já tem (Areal das Horas), por decisão do Erick (20/12). **Família de nomes:** palavras
portuguesas de origem árabe, que soam do deserto e seguem em português: alcatruz, almenara, adarve, açafrão,
almotacé, algibe, alfange, almogávar, cáfila, arrais, almoxarife. "Alsede" é "al-" + "sede": a terra onde a água
manda. Pessoas com nome ibérico antigo (Fadrique, Aixa, Zaqueu, Sancha) e sobrenome dessa mesma família.

### 4.1 Região, cidades e lugares

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Al-Kharaén | região | Alsede | "al-" + "sede"; região dentro do Areal |
| Rio Aztar | rio | Rio Alcatruz | alcatruz é o balde da nora que tira água |
| Bênção do Aztar | lenda | Bênção do Alcatruz | a água "vinda do Leste" |
| Grutas do Aztar | grutas | Grutas do Alcatruz | segue o rio |
| Zahra-Khan | cidade mística | Almenara | almenara é torre de farol e sinal |
| Harkos | cidade militar | Adarve | adarve é o caminho no alto da muralha |
| Bal-haazar | cidade fértil e tirânica | Açafroal | campo de açafrão |
| Montanhas Sangrentas | montanhas | Serra do Almagre | almagre é o barro vermelho |
| Vazio de Cinzas | deserto morto | Páramo de Cinza | a mancha que avança |
| Grande Pirâmide de Obsidiana | pirâmide | Grande Pirâmide de Vidro-Negro | o centro do Leste |
| Cidades-Cadáver | ruínas | Cidades-Defuntas | as cidades mortas do Leste |
| Ash-shura (Ruínas de Ash-shura) | ruínas | Almedina Velha | almedina é a cidade velha murada |
| Ash-Runa | vila (aventura) | Alfaque | alfaque é banco de areia |
| Trono de Kher-Ashen | trono | Trono de Almáfega | nome inventado, da mesma família |
| Pântanos de Imrák | pântano | Alagados de Almécega | almécega é a resina do lentisco |
| Oásis de Prata | oásis | Oásis de Aljôfar | aljôfar é pérola miúda |
| Nova Esperança | vila | Vila Alvíssaras | alvíssaras é a paga por boa notícia |
| Porto-Nielen | vila | Porto-Azenha | azenha é moinho d'água |
| Porto-Ferrugem | vila | Porto-Alcatrão | vila de obra e breu |
| Dafos | vila | Vila de Almocreve | almocreve é o tropeiro |
| Taverna do Poço Fundo | taverna | Estalagem do Algibe Fundo | algibe é a cisterna |
| Guimbald | distrito pobre | Arrabalde da Gandaia | arrabalde é bairro de fora |
| Vila Crambóia | vila | Vila Açucena | açucena, a flor |
| Endekár | vila | Enxara | mesma família |
| Aldeia de Ébatar | aldeia | Aldeia de Atafona | atafona é moinho de tração |
| Moinho de Vento de Vitaris | moinho | Moinho da Velha Aldegunda | segue a dona do moinho |
| Lin Der Bale (horto, distrito sul de Harkos) | horto | Horto de Almuinha | almuinha é horta, palavra antiga |
| Planalto Refletido | planalto | Planalto das Miragens | onde fica a duna-espelho |
| Duna do Espelho | duna | Duna do Vidrilho | segue o planalto |
| Mansão do Ápice | palácio | Palácio do Cimo | onde zombam do Conselho |
| Portão dos Juramentos | portão | Portão dos Votos | entrada de Adarve |
| Terraços de Esmeralda | socalcos | Socalcos Verdes | escadas de cultivo da serra |
| Observatório de Iléia | observatório | Observatório de Alfazema | segue o Conselho |

### 4.2 Povos, facções e títulos

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Conselho de Iléia | conselho | Conselho de Alfazema | o governo místico de Almenara |
| Armada de Kelpár | armada | Armada do Alfange | alfange, a espada curva |
| Fome do Aço | política | A Fome do Alfange | segue a armada |
| Corte dos Burgomestres | corte | Corte dos Almotacés | almotacé fiscalizava mercado |
| Ratos de Nihál | conspiradores | Ratos do Açude | quem vive onde a água some |
| Povo da Areia | povo | Gente do Areal | liga ao mundo que já existe no jogo |
| Mestres de Quilha | sociedade | Mestres do Cavername | cavername é o esqueleto do barco |
| Zeladores do Silêncio | grupo | Guardas do Calado | arqueólogos e cartógrafos |
| Olodastras | saqueadores | Bando da Algazarra | algazarra, de origem árabe |
| Cinzentos (Estigma dos Cinzentos) | marcados | Encardidos (a Marca do Encardido) | quem tem a mancha |
| Imiráat (recrutas) | tropa | Almogávares | almogávar, o soldado de fronteira |
| Feras do Leste | criaturas | Feras do Nascente | o Leste dito à antiga |

### 4.3 Lendas, festas e costumes

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Festival do Rio Seco | festa | Festa do Leito Seco | festa do rio que secou |
| Revolta dos Tonéis | revolta | Levante dos Odres | odre, o saco de água |
| O Menino que Não Tosse | lenda | O Menino do Fôlego Limpo | quem não pega a mancha |
| Oásis Invertido | lenda | Oásis de Ponta-Cabeça | "Avesso" não serve: é mundo do jogo |
| Noiva de Vidro | lenda/ritual | A Noiva Vidrada | ritual de contrabando de água |
| Mãe do Rio | lenda | Senhora do Leito | como o menino chama a noiva |
| A Grande Marcha (fenômeno) | fenômeno | A Andança da Duna | a duna que muda de lugar |

### 4.4 Personagens do cenário

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Valeriana Vox | NPC (alta inquisidora) | Alta Inquisidora Almerinda Dobre | dobre é o toque de finado |
| Grão-General Kaelen Drax | NPC | Grão-General Fadrique Azinhaga | azinhaga é caminho estreito |
| Comissário Silas Vane | NPC | Comissário Silvério Alvará | alvará, a licença |
| Elara Vane | NPC (alquimista) | Elvira Alvará | mantém o parentesco com o Comissário |
| Capitão Hazeem | NPC | Capitão Zaide Arrais | arrais é o mestre de barco de rio |
| Mãe das Cinzas | NPC | Madrinha da Cinza | líder dos que vivem perto da mancha |
| Milo | NPC | Bentinho | o menino da lenda |
| Sulla | NPC | Zaida | nome antigo, sem eco de ditador romano |

### 4.5 Baú de NPCs

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Zul, o "Oásis Vivo" | NPC (mutante fugitivo) | Zaqueu, o Poço Andante | carrega água no corpo |
| Balthazar | NPC (oficial rastreador) | Fernão Pegada | lê rastro na areia |
| Sira, a Contadora | NPC (burocrata) | Lurdes, a Guarda-Livros | burocrata do Conselho |
| Garrick, o Silenciador | NPC (mercenário) | Galdino, o Abafador | mata sem barulho |
| Ecbert de Gillét | NPC (carpinteiro e protético) | Egídio das Talas | faz perna e braço de pau |
| O Colecionador | NPC (guardião da memória) | O Almoxarife | guarda o que sobrou |
| Hélio Baskenburkin | NPC (ferreiro de vidro) | Heliodoro Sopra-Brasa | sopra vidro |
| Zarek de Vinért | NPC (domador e guia) | Zacarias Cabresto | domador de feras |
| Pietro Zíe | NPC (engenheiro hidráulico) | Pedro Nora | nora é a roda d'água |
| Madame Eva | NPC (cozinheira) | Dona Alzira Cuscuz | cuscuz, de origem árabe e brasileiro |
| Olavo Birkin | NPC (veterano da vigília) | Aníbal Vigia-Noite | veterano da muralha |
| Horácio de Buois | NPC (educador) | Mestre Fabiano Cartilha | professor |
| Vera Sinbila | NPC (botânica) | Dona Amarílis | botânica; amarílis é flor do deserto |
| Heitor Kierper | NPC (veterinário) | Juvenal Ventosa | cirurgião improvisado |
| Yeren Naarten | NPC (anciã ranzinza) | Vó Sancha Azedinha | anciã ranzinza |

### 4.6 NPCs das missões e da aventura

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Capitã Emily Zur-Thank | NPC | Capitã Emília Almadia | almadia é canoa comprida |
| Gimlér Froís | NPC (alquimista) | Teófilo Retorta | retorta, o frasco de alquimia |
| Hera Dafos | NPC (matriarca) | Matriarca Hermínia de Almocreve | segue a vila |
| Valerius Pontes | NPC | Nicodemos Ponte-Rota | mercador da missão |
| Zefred Abaartar | NPC (fundador de cidade) | Rodrigo Alcácer | alcácer é fortaleza |
| Kher | NPC (Jardim de Pedras) | Cassiano | o contratante da aventura |
| Thal | NPC (Jardim de Pedras) | Dinis | o "dito Thal" do beco |
| Viantris | NPC lendária (mística) | a vidente Vicência | dona da bússola |

### 4.7 Vilões (Conheça o Vilão)

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Thurg-Ur | vilão | Zurrago | ridicularizado pelo Conselho; nome gutural novo |
| Lady Ishr-Nalla | vilã | Dama Aixa Nácar | Aixa, nome ibérico antigo; nácar é madrepérola |
| Profeta de Vidro | vilão | Arauto de Cristal | profeta da água falsa |
| Gilmara Branckhorst | vilã | Dolores Alvaiade | alvaiade é o branco de chumbo, palavra de origem árabe |
| Valerius Dirstan | vilão | Cornélio Sequidão | ex-oficial da seca |

### 4.8 Bestiário

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Khar-Amon da Torre Negra | criatura nomeada | O Alcaide da Torre Negra | alcaide é o senhor do castelo |
| Sentinelas de Azkaloth (Membrana de Azkaloth) | criatura | Sentinelas de Alcaçaba (Membrana de Alcaçaba) | alcaçaba é a cidadela, palavra de origem árabe |
| Leopardos Nambrát | criatura | Leopardos-de-Laje | pelagem cor de rocha molhada |
| Niladores | criatura | Sumidores | somem na areia |
| Grulls | criatura | Carcaçudos | bicho de carapaça grossa |
| Matriarca Rastejadora | criatura | Mãe-Rasteira | o ninho da missão |
| Esfinge de Vidro | criatura | Esfinge de Espelho | oponente da duna |

### 4.9 Itens (loot)

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Cantil Arcano (de Filtro Arcano) | item | Odre Filtrante | limpa a água |
| Lampião de Crivár | item | Candeeiro de Almária | lampião azul que atrai fera |
| Granada Reversa | item | Petardo Revirado | explode para dentro |
| Símbolo dos Ratos | item | Emblema dos Ratos do Açude | passaporte dos conspiradores |
| Diapasão de Distração | item | Sineta Engana-Ouvido | desvia a atenção |
| Bússola de Viantris | item | Bússola da Vidente Vicência | segue a vidente |

### 4.10 Masmorras

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| A Fome D'Água | masmorra | A Sede Funda | estação de água |
| Olho das Estrelas | masmorra | O Planetário Cego | planetário em ruína |

(Armazém Abandonado, Prisão Especial, Sala do Trono e O Santuário são nomes descritivos: ficam fora, ver a regra.)

### 4.11 Quadro de missões e aventura

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Jardim de Pedras | aventura | O Canteiro de Pedra | tema de petrificação |
| A Grande Marcha | missão | A Duna que Anda | segue a Andança da Duna |
| Filtro de Sangue | missão | O Coador Vermelho | filtro com sangue |
| Silêncio Quebrado | missão | O Calado que Falou | alguém rompe o voto |
| O Último Grão | missão | A Derradeira Semente | a última semente |
| Jardim de Cristais | missão | O Pomar de Vidro | missão do Teófilo Retorta |
| Voo do Corvo | missão | A Rota do Urubu | rastro de penas cinza |
| O Canto de Bronze | missão | O Zumbido de Latão | som que enlouquece a vila |
| A Duna do Espelho | missão | A Duna do Vidrilho | segue o lugar |
| Casco de Vidro | missão | A Balsa Encalhada | a balsa da Capitã Emília |
| O Leilão | missão | O Pregão | leilão de escritura falsa |
| Caravana de Papel | missão | A Cáfila de Papel | cáfila é caravana, palavra de origem árabe |

---

## 5. Natal em Grimdale → evento Grimdale

Inverno rural de serra, no mesmo tom da missão que já está no jogo, *A Longa Geada de Vau das Candeias*: a vila
vive de candeia de sebo, então os nomes novos vêm do sebo, do pavio, da lenha e da geada (Pavio, Sebo, Acha,
Sincelo, Caruma). Onde o jogo já tem nome, a tabela aponta para ele.

| No pacote | Tipo | Proposto | Nota |
|---|---|---|---|
| Natal em Grimdale / Grimdale | evento | Grimdale | mantido: é o nome do evento decidido pelo Erick (ver dúvida 1) |
| Gelo sem Fim | aventura | A Longa Geada de Vau das Candeias | já está no jogo |
| Kaldvik | aldeia | Vau das Candeias | já está no jogo |
| Espírito da Ravina | chefe | Rimo-Pardo | já está no jogo |
| Ravina dos Lacaios | lugar | Garganta Branca | já está no jogo (a ponte de gelo) |
| Edmund Vinderberger | NPC (magistrado da aldeia) | Magistrado Rodolfo Torcida | papel que a missão do jogo não usa; torcida é o pavio da candeia |
| Alicia Stragbour | NPC (assistente do magistrado) | Brízida Sebo | sebo, de que se fazem as candeias |
| Ulvarks | criatura | Uivadores da Bruma | a "matilha da bruma" da missão |
| Presa de Ulvark | material | Presa de Uivador | segue a criatura |
| Dravoks | criatura (serpente do lago gelado) | Serpes do Caramelo | "caramelo" é gelo duro, dito no norte de Portugal |
| Escamas de Gelo Vivo | material | Escama de Serpe | segue a criatura |
| Eldglen | estalagem vizinha | Estalagem do Sarilho | onde chega a carta |
| Vila do Norte | vila | Vila Nortada | nortada é o vento frio do norte |
| Hylda Vilter | vilã (adia o Natal) | Dona Custódia Tardança | tardança é demora |
| Bjorn Halvek, o Senhor da Lenha | vilão | Ludovico Acha, o Dono da Lenha | acha é tora de lenha |
| Brynja Fenn | vilã (sabotadora) | Catarina Caruma | caruma é folha seca de pinheiro |
| Sibila Ylva | vilã (oráculo do clima) | Veridiana Geadeira | diz o tempo que vai fazer |
| Erland Frostwake | vilão (herói das aldeias) | Ermelindo Sincelo | sincelo é pingente de gelo |
| Oráculo Oficial de Grimdale | título | Oráculo da Serra | segue a Veridiana |
| O Advento | festa | A Consoada | a ceia de Natal portuguesa |
| Guldan, o Pequeno (Duende-Oficial) | NPC | Miúdo Sovela | o original é o nome de um personagem de um jogo conhecido: troca obrigatória |
| Oficina dos Duendes | masmorra | Oficina dos Miúdos | segue o duende |
| Santuário do Natal | masmorra | Ermida da Consoada | ermida é capela isolada |
| Trono do Natal | lugar | Cadeira da Consoada | o trono rachado do santuário |
| Correio Polar | masmorra | Posta do Norte | posta, o correio antigo |
| Canil Abandonado | masmorra | Canil Velho | descritivo; troca leve |
| Pó Mágico do Natal | item | Pó de Consoada | acende os brinquedos |
| Devorador de Desejos | criatura | Come-Pedidos | devora as cartas de pedido |
| Amálgama de Cartas | criatura | Bolo de Cartas | massa de papel viva |
| Entidade da Tradição | criatura | O Costume Velho | o espectro no trono |
| Espírito do Arrependimento | criatura | A Alma do Remorso | sussurra falhas |
| Espíritos da Melancolia / da Avareza | criatura | Almas da Saudade / da Sovinice | palavras da casa para os mesmos sentimentos |

---

## Casos em dúvida (o Erick escolhe)

A tabela traz a primeira opção. A segunda fica aqui para troca em lote.

| # | No pacote | Opção na tabela | Outra opção | Por que a dúvida |
|---|---|---|---|---|
| 1 | Grimdale | Grimdale | Geada Longa | "Grimdale" é o nome do cenário no pacote. Ficou porque o Erick chama o evento assim; o portal do jogo já se chama "Fenda da Geada Longa" |
| 2 | Reino Perdido | Reino da Saideira | Reino do Fiado | as duas são piada de boteco; "Fiado" puxa mais o barão falido |
| 3 | Continente Sul | Terras do Meio-Dia | Grande Cerrania | usar para o mundo o nome que a tabela dá ao continente inteiro |
| 4 | Akália | Ilhas Derradeiras | Arquipélago dos Esteios | nome pelo destino (o fim) ou pelo que segura as ilhas |
| 5 | Totens | Esteios | Arrimos | o jogo já tem um "Prior Cândido Esteio" (sobrenome, outro mundo) |
| 6 | Al-Kharaén | Alsede | Alcatruz | região com nome de sede ou com o nome do rio |
| 7 | Nyardhra | Umbrália, a Afogadora | a Afogadora (sem nome próprio) | sem nome, a entidade fica mais misteriosa |
| 8 | Wargs de Ymã | Lobeiros do Ermal | variante do Lobo Atroz que já está no bestiário | entrada nova ou só figura nova |
| 9 | Capitão Corisco | Capitão Trovisco | Capitão Faísca-Rasa | as duas fogem do cangaceiro histórico |
| 10 | Edmund Vinderberger | Magistrado Rodolfo Torcida | Magistrado Rodolfo Pavio | "Pavio" casa melhor com a vila, mas já é sobrenome do Seu Quirino na mesa do Krampus |
| 11 | Meridion | Fornalha | Forjaria | o jogo tem a criatura "Cão de Fornalha" (outro mundo) |
| 12 | Sibila Ylva | Veridiana Geadeira | Veridiana Sincelo | "Sincelo" ficou com o Ermelindo |
| 13 | Geraldo (o galo) | Galo Florisvaldo | Galo Bartolo | as duas servem; "Bartolo" é mais curto de gritar |

## Contagem por tipo

Agrupada pela coluna "Tipo". Cada linha da tabela conta uma vez, pelo tipo principal (um NPC-galo conta como
criatura, um dragão também).

| Tipo | Saideira | Meio-Dia | Derradeiras | Alsede | Grimdale | Total |
|---|---|---|---|---|---|---|
| Mundo, região e lugar | 19 | 53 | 27 | 31 | 5 | 135 |
| Facção, povo e grupo | 9 | 12 | 16 | 10 | 0 | 47 |
| História, lenda, lei, festa e costume | 13 | 12 | 12 | 9 | 3 | 49 |
| NPC e vilão | 33 | 54 | 32 | 36 | 9 | 164 |
| Criatura e material | 14 | 12 | 10 | 8 | 9 | 53 |
| Item | 8 | 6 | 9 | 6 | 1 | 30 |
| Missão, aventura, capítulo e encontro | 20 | 18 | 19 | 13 | 1 | 71 |
| Masmorra | 0 | 0 | 5 | 2 | 4 | 11 |
| **Total** | **116** | **167** | **130** | **115** | **32** | **560** |
