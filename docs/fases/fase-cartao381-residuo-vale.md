# Fase — Cartão 381: resíduo do Vale (Auditoria 108)

Cartão 381 da fila de 31/12: "Auditoria 108 · Resíduo do Vale: molde 'decidir o destino de…' (105×), máquina na tela,
plural fixo". Branch `claude/cartao381-residuo-do-vale`, PR #804.

## Causa

1. **Molde "decidir o destino de…".** A regra `MoldeDeMissao` do Vale (`scripts/anti-ia/vale/styles/RPGMultiverso`)
   pega `decid[ae] o destino` ("decida", "decide"), não o infinitivo "decidir". Os Lotes 1 e 2 da Voz dos Objetivos
   limparam o "Descubra… e decida o destino" dos objetivos das sagas; o infinitivo sobrou em quatro lugares que chegam
   à tela:
   - o `pendente` do objetivo final nos mapas (`data/mapas/missao-*.json`, 133 + 2 `pendenteRevelado`), que
     `app.mapas.objetivo_do_marco` mostra no mapa, no painel Missão e no botão "Sigo para … para …";
   - as campanhas em grupo, que não têm mapa (`app.mapas.OBJETIVOS_SEM_MAPA`, 46);
   - os 5 moldes de rotina (`app/rotina.py`, `MODELOS` e `MODELO_CACADA`): o objetivo do mapa e o fim do objetivo
     dos 231 contratos de rotina ("…e decidir o destino do covil." em 111 caçadas);
   - o fim do `objective` de 61 missões, contratos, travessias e noites em grupo (`app/contratos.py`,
     `app/grupo_*.py`, `app/missoes_c6.py`, `app/missoes_c10.py`, `app/missoes_pacote.py`, `app/travessias.py`), mais
     o "decida o destino do Nó" de `cicatriz-ato-6` (`app/sagas.py`) e as 4 missões do importador (entrada YAML em
     `scripts/gerador/entradas/` e o que ele gravou em `data/missoes/` e `data/mapas/`).
2. **Máquina na tela.** Na régua `MaquinaAparece` sobre o texto que chega à tela (objetivos, títulos, marcos, pistas e
   o que o mapa mostra), a main já está em zero, fora do nome próprio "Eco do Protagonista" (decisão do Erick). O que o
   Vale ainda acha com "motor", "IA" e "o protagonista" é roteiro do narrador, docstring e telas de admin, que ficam
   fora do lote do Vale (seção 3 do padrão). Este PR prende o zero com teste.
3. **Plural fixo.** `app/carteira_store.py` (`_sem_divida`) mostrava "Sua conta deve 1 Diamantes"; no que o narrador
   lê, `app/story.py` (`_challenge_lines`) dizia "1 tentativa(s)" e `app/engine/sagas_motor.py` (`preparar_ato`),
   "1 plano(s)". Os três passam por `app.frases.plural`.

## Critério do texto novo

- Só o objeto que a tela já mostrava entra no texto. Nenhum nome novo e nenhuma opção da escolha (régua anti-spoiler
  do cartão 279: as opções entram na hora da decisão).
- O objetivo final começa por um verbo no infinitivo que não é de andar nem de decisão. O botão do mapa copia o
  objetivo ("Sigo para Topo do farol para escolher o que fazer com a caixa."), `app.marco_acao.sem_viagem` tira esse
  trecho, e chegar continua sem decidir o fim.
- O verbo segue o que se decide: "Julgar" quando a escolha é sobre um culpado (o traidor, o bando, Tancredo),
  "Responder à oferta", "Tomar uma posição sobre" (pacto, trégua, acusação), "Escolher com quem fica" ou "em que mãos
  fica" (objeto de poder), "Escolher o futuro de" (lugar ou gente), "Dizer a última palavra sobre" (o fim de saga),
  "Pesar o que vale", "Escolher o rumo de" (plano, tropa) e os neutros "Escolher o que fazer com" e "Resolver o que
  será de". Nenhum começo de três palavras passa de um quarto dos 194 objetivos finais (o maior é "Escolher o que",
  45).

## Travas (não mexer)

- Rótulos de marco feito ("Destino da caixa decidido", 365): `app.desfecho._objeto_do_rotulo` lê o objeto deles para o
  narrador e para a decisão final. Ficam para uma frente própria, com o desfecho.
- Roteiro do narrador, beat final e Bíblia (travas dos Lotes 1 e 2).
- `static/missao-tela.js` (`MARCOS_LEGADOS`): o "Decidir o destino da caixa" de save antigo do Farol (sem
  `marcosConclusao`). Mudar o arquivo pede subir `missao-tela.js?v=1` no `app.js` e no `grupo.js`, e o `app.js?v=134`
  no `index.html`, que todo PR aberto e o cartão 375 também sobem. Fica para quando o 375 entrar.
- `static/mesa/colecao.js` (`botaoFaltam`): o `aria-label` "Faltam ${falta} Diamantes para comprar" fica com plural fixo
  quando falta 1. Mesmo motivo (sobe `colecao.js?v=19` e o `app.js`).

## Checkpoint

- [x] Inventário na main (`f37f6c4`): 135 objetivos de mapa, 46 de campanha em grupo, 5 moldes de rotina (231 contratos)
  e 66 objetivos de missão com o molde; 3 plurais.
- [x] Objetivos finais dos mapas, das campanhas em grupo e dos moldes de rotina reescritos.
- [x] Fim do objetivo de 66 missões e dos 5 moldes de rotina reescrito (incluindo YAML e JSON do importador).
- [x] Plural de verdade nos 3 lugares.
- [x] Testes: `tests/test_cartao381_residuo_vale.py` (6 falham na main, todos passam aqui) e os testes que fixavam o
  texto antigo atualizados.

## Tudo o que foi reescrito

### Objetivo final no mapa (data/mapas, 134 arquivos)

| Mapa | Antes | Depois |
|---|---|---|
| `areal-ato-1` | Decidir o destino do traidor | Julgar o traidor |
| `areal-ato-2` | Decidir o destino do herdeiro | Escolher o que fazer com o herdeiro |
| `areal-ato-3` | Decidir o destino da profecia | Tomar uma posição sobre a profecia |
| `areal-ato-4` | Decidir o destino da Voz de Mando | Resolver o que será da Voz de Mando |
| `areal-ato-5` | Decidir o destino do plano final | Escolher o rumo do plano final |
| `areal-ato-6` | Decidir o destino da Grande Ampulheta | Dizer a última palavra sobre a Grande Ampulheta |
| `avesso-ato-1` | Decidir o destino da página de Anacronte | Escolher com quem fica a página de Anacronte |
| `avesso-ato-2` | Decidir o destino do primeiro fragmento | Escolher o que fazer com o primeiro fragmento |
| `avesso-ato-3` | Decidir o destino do segundo fragmento | Pesar o que vale o segundo fragmento |
| `avesso-ato-4` | Decidir o destino do terceiro fragmento | Resolver o que será do terceiro fragmento |
| `avesso-ato-5` | Decidir o destino do plano do Arremate | Tomar uma posição sobre o plano do Arremate |
| `avesso-ato-6` | Decidir o destino do Véu | Dizer a última palavra sobre o Véu |
| `cicatriz-ato-1` | Decidir o destino do caderno | Escolher com quem fica o caderno |
| `cicatriz-ato-2` | Decidir o destino do registro | Escolher o que fazer com o registro |
| `cicatriz-ato-3` | Decidir o destino do cais | Escolher o futuro do cais |
| `cicatriz-ato-6` | Decidir o destino do Nó | Resolver o que será do Nó |
| `colmeia-ato-1` | Decidir o destino do aprendiz | Julgar o aprendiz |
| `colmeia-ato-2` | Decidir o destino do mapa do ninho | Escolher com quem fica o mapa do ninho |
| `colmeia-ato-3` | Decidir o destino da fundição | Escolher o futuro da fundição |
| `colmeia-ato-4` | Decidir o destino do encontro com a herdeira | Escolher o rumo do encontro com a herdeira |
| `colmeia-ato-5` | Decidir o destino da Ordem de Parar | Tomar uma posição sobre a Ordem de Parar |
| `colmeia-ato-6` | Decidir o destino do Mecanismo-Mãe | Dizer a última palavra sobre o Mecanismo-Mãe |
| `contrato-cacada-do-rasgo` | Decidir o destino de Ilka | Resolver o que será de Ilka |
| `contrato-caderno-de-cinzas` | Decidir o destino do caderno | Pesar o que fazer com o caderno |
| `contrato-cartas-ao-ontem` | Decidir o destino da última carta | Escolher o que fazer com a última carta |
| `contrato-estalagem-sem-nome` | Decidir o destino da estalagem | Escolher o futuro da estalagem |
| `contrato-estrada-de-brasa` | Decidir o destino do bando | Julgar o bando |
| `contrato-feira-horas-vagas` | Decidir o destino do relógio | Resolver o que será do relógio |
| `contrato-fenda-rubra` | Decidir o destino da ninhada | Escolher o que fazer com a ninhada |
| `contrato-horto-borrado` | Decidir o destino do ninho | Resolver o que será do ninho |
| `contrato-masmorra-contrapeso` | Decidir o destino do pêndulo mestre | Dizer a última palavra sobre o pêndulo mestre |
| `contrato-ninho-raso` | Decidir o destino do núcleo | Escolher o que fazer com o núcleo |
| `contrato-pedagio-da-vila-seca` | Decidir o destino do pedágio | Tomar uma posição sobre o pedágio |
| `contrato-poco-segundo` | Decidir o destino do coração do Poço | Resolver o que será do coração do Poço |
| `contrato-torres-de-cinza` | Decidir o destino de quem comanda o cerco | Julgar quem comanda o cerco |
| `contrato-torres-de-cinza` | Decidir o destino do Marechal | Julgar o Marechal |
| `contrato-vale-desbotado` | Decidir o destino da cor roubada | Escolher o que fazer com a cor roubada |
| `cripta-de-khorval` | Decidir o destino do Martelo de Khorval | Escolher em que mãos fica o Martelo de Khorval |
| `descida-ato-1` | Decidir o destino da corda da borda | Escolher o que fazer com a corda da borda |
| `descida-ato-2` | Decidir o destino dos fôlegos recolhidos | Resolver o que será dos fôlegos recolhidos |
| `descida-ato-3` | Decidir o destino de Paulino | Resolver o que será de Paulino |
| `descida-ato-4` | Decidir o destino da Bússola que Mente | Pesar o que fazer com a Bússola que Mente |
| `descida-ato-5` | Decidir o destino da cobrança da sexta camada | Tomar uma posição sobre a cobrança da sexta camada |
| `descida-ato-6` | Decidir o destino da Bússola que Mente | Dizer a última palavra sobre a Bússola que Mente |
| `eras-ato-1` | Decidir o destino da Clepsidra Andante | Escolher o futuro da Clepsidra Andante |
| `eras-ato-2` | Decidir o destino da pedra fundamental | Escolher o que fazer com a pedra fundamental |
| `eras-ato-3` | Decidir o destino de Nina | Resolver o que será de Nina |
| `eras-ato-4` | Decidir o destino do último Fio-Mestre | Escolher em que mãos fica o último Fio-Mestre |
| `eras-ato-5` | Decidir o destino do sacrifício | Tomar uma posição sobre o sacrifício |
| `eras-ato-6` | Decidir o destino dos Fios-Mestres | Dizer a última palavra sobre os Fios-Mestres |
| `farol-de-vespera` | Decidir o destino do que você carrega (antes do Guardião, do #782) | Escolher o que fazer com o que você carrega |
| `farol-de-vespera` | Decidir o destino da caixa (depois do Guardião) | Escolher o que fazer com a caixa |
| `fendas-ato-1` | Decidir o destino da fenda muda | Resolver o que será da fenda muda |
| `fendas-ato-2` | Decidir o destino do nó da fenda | Escolher o que fazer com o nó da fenda |
| `fendas-ato-3` | Decidir o destino do rank | Pesar o que vale o rank |
| `fendas-ato-4` | Decidir o destino das sentinelas | Escolher o que fazer com as sentinelas |
| `fendas-ato-5` | Decidir o destino de Jonas | Resolver o que será de Jonas |
| `fendas-ato-6` | Decidir o destino da segunda porta | Dizer a última palavra sobre a segunda porta |
| `ferrugem-ato-1` | Decidir o destino do porta-estandarte | Julgar o porta-estandarte |
| `ferrugem-ato-2` | Decidir o destino de Pedralva | Escolher o futuro de Pedralva |
| `ferrugem-ato-3` | Decidir o destino da Coroa de Ferrugem | Escolher em que mãos fica a Coroa de Ferrugem |
| `ferrugem-ato-4` | Decidir o destino da trégua | Tomar uma posição sobre a trégua |
| `ferrugem-ato-5` | Decidir o destino do pacto | Pesar o que vale o pacto |
| `ferrugem-ato-6` | Decidir o destino da coroa | Dizer a última palavra sobre a coroa |
| `grupo-krampus` | Decidir o destino do Krampus e do sino | Resolver o que será do Krampus e do sino |
| `herdeiros-ato-1` | Decidir o destino da acusação contra Lúcio | Tomar uma posição sobre a acusação contra Lúcio |
| `herdeiros-ato-2` | Decidir o destino da boca do forno | Escolher o que fazer com a boca do forno |
| `herdeiros-ato-3` | Decidir o destino das estátuas de geada | Resolver o que será das estátuas de geada |
| `herdeiros-ato-4` | Decidir o destino de Cássio | Escolher o que fazer com Cássio |
| `herdeiros-ato-5` | Decidir o destino da oferta da Regente | Responder à oferta da Regente |
| `herdeiros-ato-6` | Decidir o destino da Brasa que Não Esfria | Escolher em que mãos fica a Brasa que Não Esfria |
| `labirinto-dos-espelhos-quebrados` | Decidir o destino do labirinto e de quem o ergueu | Dizer a última palavra sobre o labirinto e quem o ergueu |
| `lanternas-ato-1` | Decidir o destino da oferta do Tinteiro | Responder à oferta do Tinteiro |
| `lanternas-ato-2` | Decidir o destino do Bosque Desbotado | Escolher o futuro do Bosque Desbotado |
| `lanternas-ato-3` | Decidir o destino da moenda | Escolher o que fazer com a moenda |
| `lanternas-ato-4` | Decidir o destino de Clara | Resolver o que será de Clara |
| `lanternas-ato-5` | Decidir o destino da Garça Grande | Escolher o que fazer com a Garça Grande |
| `lanternas-ato-6` | Decidir o destino do pacto das Lanternas | Tomar uma posição sobre o pacto das Lanternas |
| `legiao-ato-1` | Decidir o destino dos nomes da linha | Escolher o que fazer com os nomes da linha |
| `legiao-ato-2` | Decidir o destino da lista da tenente | Pesar o que fazer com a lista da tenente |
| `legiao-ato-3` | Decidir o destino do engenheiro preso | Resolver o que será do engenheiro preso |
| `legiao-ato-4` | Decidir o destino do Pastor de Bronze | Dizer a última palavra sobre o Pastor de Bronze |
| `legiao-ato-5` | Decidir o destino do canhão | Escolher o que fazer com o canhão |
| `legiao-ato-6` | Decidir o destino da República do Compasso | Escolher o futuro da República do Compasso |
| `livro-do-sal` | Decidir o destino do livro | Escolher com quem fica o livro |
| `mestres-ato-1` | Decidir o destino do aviso do Ocaso | Tomar uma posição sobre o aviso do Ocaso |
| `mestres-ato-2` | Decidir o destino de Bento Fuligem | Julgar Bento Fuligem |
| `mestres-ato-3` | Decidir o destino de Joana Pavio | Escolher o que fazer com Joana Pavio |
| `mestres-ato-4` | Decidir o destino do molho das quatro torres | Escolher com quem fica o molho das quatro torres |
| `mestres-ato-5` | Decidir o destino da Vigília | Escolher o futuro da Vigília |
| `mestres-ato-6` | Decidir o destino do Ocaso | Dizer a última palavra sobre o Ocaso |
| `minas-do-rei-sem-sombra` | Decidir o destino do trono e das sombras roubadas | Resolver o que será do trono e das sombras roubadas |
| `missao-camaras-do-relogio-que-testa` | Decidir o destino da mente de engrenagem | Escolher o que fazer com a mente de engrenagem |
| `missao-casa-das-criancas-de-ferro` | Decidir o destino da Casa do Fole | Escolher o futuro da Casa do Fole |
| `missao-casa-que-anda-sobre-a-tinta` | Decidir o destino do pacto da casa | Tomar uma posição sobre o pacto da casa |
| `missao-correio-que-entrega-ontem` | Decidir o destino das cartas ao passado | Escolher o que fazer com as cartas ao passado |
| `missao-escada-que-fura-o-teto-do-rasgo` | Decidir o destino da Escada dos Ossos de Pedra | Dizer a última palavra sobre a Escada dos Ossos de Pedra |
| `missao-estalagem-nomes-riscados` | Decidir o destino do livro de hóspedes | Escolher com quem fica o livro de hóspedes |
| `missao-exame-dos-cartografos` | Decidir o destino da examinadora | Julgar a examinadora |
| `missao-familia-de-rufino` | Decidir o destino da família | Escolher o futuro da família |
| `missao-homem-que-desfia-os-anos` | Decidir o destino do Desfiador | Julgar o Desfiador |
| `missao-hora-que-se-repete` | Decidir o destino do relógio que sonha | Resolver o que será do relógio que sonha |
| `missao-menina-que-segura-a-tempestade` | Decidir o destino da menina que reza | Escolher o que fazer pela menina que reza |
| `missao-muralha-de-brumal` | Decidir o destino da cidade murada | Escolher o futuro da cidade murada |
| `missao-palavra-que-o-comendador-levou` | Decidir o destino do Solar dos Sinos | Dizer a última palavra sobre o Solar dos Sinos |
| `missao-pedido-que-vira-vidro` | Decidir o destino da Grande Ampulheta | Escolher o que fazer com a Grande Ampulheta |
| `missao-torneio-da-taca-rachada` | Decidir o destino da taça rachada | Escolher com quem fica a taça rachada |
| `missao-tres-que-cavam-a-cinza` | Decidir o destino da Seiva que Não Esfria | Resolver o que será da Seiva que Não Esfria |
| `missao-urna-da-companhia` | Decidir o destino das cinzas | Escolher onde ficam as cinzas |
| `queda-ato-1` | Decidir o destino de Neném Cardo | Resolver o que será de Neném Cardo |
| `queda-ato-2` | Decidir o destino dos corpos emprestados | Escolher o que fazer com os corpos emprestados |
| `queda-ato-3` | Decidir o destino dos soterrados do Arco | Escolher o que fazer pelos soterrados do Arco |
| `queda-ato-4` | Decidir o destino de Ivo Lajedo | Escolher o que fazer com Ivo Lajedo |
| `queda-ato-5` | Decidir o destino de Abel Desterro | Julgar Abel Desterro |
| `queda-ato-6` | Decidir o destino do peso do Poço | Dizer a última palavra sobre o peso do Poço |
| `retrato-ato-1` | Decidir o destino do pigmento adulterado | Escolher o que fazer com o pigmento adulterado |
| `retrato-ato-2` | Decidir o destino do grevista disfarçado | Escolher o que fazer com o grevista disfarçado |
| `retrato-ato-3` | Decidir o destino dos ouvidos pintados | Resolver o que será dos ouvidos pintados |
| `retrato-ato-4` | Decidir o destino da ponte de vidro | Escolher o futuro da ponte de vidro |
| `retrato-ato-5` | Decidir o destino de Tancredo | Julgar Tancredo |
| `retrato-ato-6` | Decidir o destino dos potes de tinta | Dizer a última palavra sobre os potes de tinta |
| `seiva-ato-1` | Decidir o destino da bomba da estação | Escolher o que fazer com a bomba da estação |
| `seiva-ato-2` | Decidir o destino dos mineiros de Carvoal | Escolher o que fazer pelos mineiros de Carvoal |
| `seiva-ato-3` | Decidir o destino do trem da Companhia | Resolver o que será do trem da Companhia |
| `seiva-ato-4` | Decidir o destino de Dutra Carvoeiro | Julgar Dutra Carvoeiro |
| `seiva-ato-5` | Decidir o destino dos tanques | Escolher o que fazer com os tanques |
| `seiva-ato-6` | Decidir o destino da Draga-Mãe | Dizer a última palavra sobre a Draga-Mãe |
| `travessia-fruto-que-nao-apodrece` | Decidir o destino dos frutos | Escolher com quem ficam os frutos |
| `travessia-imediato-partido` | Decidir o destino da dívida | Tomar uma posição sobre a dívida |
| `travessia-livro-de-contas` | Decidir o destino do livro de contas | Escolher com quem fica o livro de contas |
| `urdume-ato-1` | Decidir o destino do aprendiz Bento | Resolver o que será do aprendiz Bento |
| `urdume-ato-2` | Decidir o destino do fio de nome | Escolher o que fazer com o fio de nome |
| `urdume-ato-3` | Decidir o destino de Teodoro | Resolver o que será de Teodoro |
| `urdume-ato-4` | Decidir o destino do Livro dos Anos | Escolher com quem fica o Livro dos Anos |
| `urdume-ato-5` | Decidir o destino da Laçada | Tomar uma posição sobre a Laçada |
| `urdume-ato-6` | Decidir o destino das muralhas | Escolher o futuro das muralhas |

### Campanhas em grupo (`app/mapas.py`, OBJETIVOS_SEM_MAPA)

| Antes | Depois |
|---|---|
| Decidir o destino da carga | Escolher o que fazer com a carga |
| Decidir o destino dos Ecos conhecidos | Resolver o que será dos Ecos conhecidos |
| Decidir o destino dos Ecos pessoais | Escolher o que fazer pelos Ecos pessoais |
| Decidir o destino do sino | Dizer a última palavra sobre o sino |
| Decidir o destino da Corda-Mestra | Escolher em que mãos fica a Corda-Mestra |
| Decidir o destino do duplo de corda | Resolver o que será do duplo de corda |
| Decidir o destino do filhote de vidro | Escolher o que fazer pelo filhote de vidro |
| Decidir o destino do Cervo de Vidro | Resolver o que será do Cervo de Vidro |
| Decidir o destino do mapa da cisterna | Escolher com quem fica o mapa da cisterna |
| Decidir o destino dos prisioneiros | Escolher o que fazer com os prisioneiros |
| Decidir o destino do estandarte da horda | Dizer a última palavra sobre o estandarte da horda |
| Decidir o destino dos livros de contas | Escolher com quem ficam os livros de contas |
| Decidir o destino do Juiz-Mor | Julgar o Juiz-Mor |
| Decidir o destino do guardião da sexta hora | Resolver o que será do guardião da sexta hora |
| Decidir o destino da escadaria | Escolher o futuro da escadaria |
| Decidir o destino dos cobertores da caravana | Escolher o que fazer com os cobertores da caravana |
| Decidir o destino da tarde guardada | Dizer a última palavra sobre a tarde guardada |
| Decidir o destino da caixa de música | Escolher o que fazer com a caixa de música |
| Decidir o destino da cura do bairro | Escolher a quem vai a cura do bairro |
| Decidir o destino do segundo livro de contas | Escolher com quem fica o segundo livro de contas |
| Decidir o destino do Veio Cantante | Escolher o futuro do Veio Cantante |
| Decidir o destino de Nico na prova | Tomar uma posição sobre Nico na prova |
| Decidir o destino de Nico, o desertor | Resolver o que será de Nico, o desertor |
| Decidir o destino do time de Ravi | Escolher o rumo do time de Ravi |
| Decidir o destino de Anselmo Borrão | Julgar Anselmo Borrão |
| Decidir o destino das cartas roubadas | Escolher o que fazer com as cartas roubadas |
| Decidir o destino da Torre do Baralho | Escolher o futuro da Torre do Baralho |
| Decidir o destino de Ezequiel Rama | Resolver o que será de Ezequiel Rama |
| Decidir o destino das sementes | Dizer a última palavra sobre as sementes |
| Decidir o destino da primeira medalha | Escolher com quem fica a primeira medalha |
| Decidir o destino da tropa de Benvinda | Escolher o rumo da tropa de Benvinda |
| Decidir o destino de Caetano Véu | Resolver o que será de Caetano Véu |
| Decidir o destino do primeiro grão | Escolher o que fazer com o primeiro grão |
| Decidir o destino das ampulhetas dos guardiões | Pesar o que fazer com as ampulhetas dos guardiões |
| Decidir o destino de Amália Clepsidra | Resolver o que será de Amália Clepsidra |
| Decidir o destino de Tânia Desvio | Escolher o que fazer com Tânia Desvio |
| Decidir o destino do plano de assalto | Escolher o rumo do plano de assalto |
| Decidir o destino da Bigorna de Mundos | Dizer a última palavra sobre a Bigorna de Mundos |
| Decidir o destino da ordem da Casa do Fuso | Tomar uma posição sobre a ordem da Casa do Fuso |
| Decidir o destino de Marta Lançadeira | Resolver o que será de Marta Lançadeira |
| Decidir o destino do plano de fuga | Escolher o rumo do plano de fuga |
| Decidir o destino de Remígio Aldrava | Escolher o que fazer por Remígio Aldrava |
| Decidir o destino da Sétima Porta | Dizer a última palavra sobre a Sétima Porta |
| Decidir o destino das criaturas pintadas | Escolher o que fazer pelas criaturas pintadas |
| Decidir o destino do quadro do outono | Escolher com quem fica o quadro do outono |
| Decidir o destino das seis lentes | Escolher em que mãos ficam as seis lentes |

### Moldes de rotina (`app/rotina.py`, objetivo do mapa dos 231 contratos)

| Antes | Depois |
|---|---|
| Decidir o destino do ninho | Resolver o que será do ninho |
| Decidir o destino da carga | Escolher a quem vai a carga |
| Decidir o destino do relicário | Escolher com quem fica o relicário |
| Decidir o destino do recado | Escolher o que fazer com o recado |
| Decidir o destino do covil | Escolher o que fica do covil |

### Fim do objetivo da missão (trecho trocado)

| Arquivo | Antes | Depois |
|---|---|---|
| `app/contratos.py` | decidir o destino do ninho. | resolver o que será do ninho. |
| `app/contratos.py` | decidir o destino do bando de salteadores. | julgar o bando de salteadores. |
| `app/contratos.py` | decidir o destino do que ela carrega. | escolher o que fazer com o que ela carrega. |
| `app/contratos.py` | decidir o destino de quem o comanda. | julgar quem o comanda. |
| `app/contratos.py` | decidir o destino da ninhada. | escolher o que fazer com a ninhada. |
| `app/contratos.py` | decidir o destino do caderno. | pesar o que fazer com o caderno. |
| `app/contratos.py` | decidir o destino da estalagem. | escolher o futuro da estalagem. |
| `app/contratos.py` | decidir o destino do pedágio. | tomar uma posição sobre o pedágio. |
| `app/grupo_bastiao.py` | decidir o destino do mapa da cisterna. | escolher com quem fica o mapa da cisterna. |
| `app/grupo_bastiao.py` | decidir o destino dos prisioneiros da horda. | escolher o que fazer com os prisioneiros da horda. |
| `app/grupo_bastiao.py` | decidir o destino do estandarte da horda. | dizer a última palavra sobre o estandarte da horda. |
| `app/grupo_c10.py` | decidir o destino dos cobertores. | escolher o que fazer com os cobertores. |
| `app/grupo_c10.py` | decidir o destino da tarde guardada. | dizer a última palavra sobre a tarde guardada. |
| `app/grupo_c10.py` | decidir o destino da caixa de música. | escolher o que fazer com a caixa de música. |
| `app/grupo_c10.py` | decidir o destino da cura. | escolher a quem vai a cura. |
| `app/grupo_c10.py` | decidir o destino do segundo livro de contas. | escolher com quem fica o segundo livro de contas. |
| `app/grupo_c10.py` | decidir o destino do Veio Cantante. | escolher o futuro do Veio Cantante. |
| `app/grupo_c10.py` | decidir o destino das criaturas. | escolher o que fazer pelas criaturas. |
| `app/grupo_c10.py` | decidir o destino do quadro do outono. | escolher com quem fica o quadro do outono. |
| `app/grupo_c10.py` | decidir o destino das seis lentes. | escolher em que mãos ficam as seis lentes. |
| `app/grupo_c6.py` | decidir o destino dos livros de contas. | escolher com quem ficam os livros de contas. |
| `app/grupo_c6.py` | decidir o destino do Juiz-Mor. | julgá-lo. |
| `app/grupo_c6.py` | decidir o destino do guardião da sexta hora. | resolver o que será do guardião da sexta hora. |
| `app/grupo_c6.py` | decidir o destino da escadaria. | escolher o futuro da escadaria. |
| `app/grupo_cacada.py` | decidir o destino do filhote de vidro. | escolher o que fazer pelo filhote de vidro. |
| `app/grupo_cacada.py` | decidir o destino do Cervo de Vidro. | resolver o que será do Cervo de Vidro. |
| `app/grupo_festival.py` | decidir o destino do time de Ravi. | escolher o rumo do time de Ravi. |
| `app/grupo_festival.py` | decidir o destino de Anselmo Borrão. | julgar Anselmo Borrão. |
| `app/grupo_leilao.py` | decidir o destino da Corda-Mestra antes do último lance. | escolher em que mãos fica a Corda-Mestra antes do último lance. |
| `app/grupo_leilao.py` | decidir o destino do duplo. | resolver o que será do duplo. |
| `app/grupo_patibulo.py` | decidir o destino do plano de fuga. | escolher o rumo do plano de fuga. |
| `app/grupo_patibulo.py` | decidir o destino de Remígio Aldrava. | escolher o que fazer por Remígio Aldrava. |
| `app/grupo_patibulo.py` | decidir o destino da Sétima Porta. | dizer a última palavra sobre a Sétima Porta. |
| `app/grupo_provas.py` | decidir o destino de Nico na prova. | tomar uma posição sobre Nico na prova. |
| `app/grupo_provas.py` | decidir o destino de Nico. | resolver o que será dele. |
| `app/grupo_topo.py` | decidir o destino das cartas que Joca Trunfo roubou. | escolher o que fazer com as cartas que Joca Trunfo roubou. |
| `app/grupo_topo.py` | decidir o destino da Torre do Baralho. | escolher o futuro da Torre do Baralho. |
| `app/grupo_topo.py` | decidir o destino de Ezequiel Rama. | resolver o que será de Ezequiel Rama. |
| `app/grupo_topo.py` | decidir o destino das sementes. | dizer a última palavra sobre as sementes. |
| `app/grupo_topo.py` | decidir o destino da primeira medalha. | escolher com quem fica a primeira medalha. |
| `app/grupo_topo.py` | decidir o destino da tropa de Benvinda. | escolher o rumo da tropa de Benvinda. |
| `app/grupo_topo.py` | decidir o destino de Caetano Véu. | resolver o que será de Caetano Véu. |
| `app/grupo_topo.py` | decidir o destino do primeiro grão da ampulheta dela. | escolher o que fazer com o primeiro grão da ampulheta dela. |
| `app/grupo_topo.py` | decidir o destino das ampulhetas dos guardiões. | pesar o que fazer com as ampulhetas dos guardiões. |
| `app/grupo_topo.py` | decidir o destino de Amália Clepsidra. | resolver o que será de Amália Clepsidra. |
| `app/grupo_topo.py` | decidir o destino de Tânia Desvio. | escolher o que fazer com Tânia Desvio. |
| `app/grupo_topo.py` | decidir o destino do plano de assalto. | escolher o rumo do plano de assalto. |
| `app/grupo_topo.py` | decidir o destino dela. | dizer a última palavra sobre ela. |
| `app/grupo_topo.py` | decidir o destino dessa ordem. | tomar uma posição sobre essa ordem. |
| `app/grupo_topo.py` | decidir o destino de Marta. | resolver o que será de Marta. |
| `app/missoes_c10.py` | decidir o destino do livro. | escolher com quem fica o livro. |
| `app/missoes_c10.py` | decidir o destino das cartas mandadas ao passado. | escolher o que fazer com as cartas mandadas ao passado. |
| `app/missoes_c10.py` | decidir o destino da taça rachada. | escolher com quem fica a taça rachada. |
| `app/missoes_c10.py` | decidir o destino da cidade. | escolher o futuro da cidade. |
| `app/missoes_c6.py` | decidir o destino das cinzas. | escolher onde ficam as cinzas. |
| `app/missoes_c6.py` | decidir o destino da família de Rufino. | escolher o futuro da família de Rufino. |
| `app/missoes_c6.py` | decidir o destino do relógio que sonha. | resolver o que será do relógio que sonha. |
| `app/missoes_pacote.py` | decidir o destino do Martelo de Khorval. | escolher em que mãos fica o Martelo de Khorval. |
| `app/rotina.py` | decidir o destino do covil. | escolher o que fica do covil. |
| `app/rotina.py` | decidir o destino do ninho. | resolver o que será do ninho. |
| `app/rotina.py` | decidir o destino da carga. | escolher a quem vai a carga. |
| `app/rotina.py` | decidir o destino do relicário. | escolher com quem fica o relicário. |
| `app/rotina.py` | decidir o destino do recado. | escolher o que fazer com o recado. |
| `app/travessias.py` | decidir o destino do livro de contas dele. | escolher com quem fica o livro de contas dele. |
| `app/travessias.py` | decidir o destino dos frutos. | escolher com quem ficam os frutos. |
| `app/travessias.py` | decidir o destino dele. | tomar uma posição sobre a dívida dele. |
| app/sagas.py (cicatriz-ato-6) | decida o destino do Nó. | diga a última palavra sobre o Nó. |
| minas-do-rei-sem-sombra (YAML + JSON) | decidir o destino do Rei Sem Sombra e das sombras roubadas. | resolver o que será do Rei Sem Sombra e das sombras roubadas. |
| longa-geada-de-vau-das-candeias (YAML + JSON) | decidir o destino do inverno e da vila. | escolher o futuro do inverno e da vila. |
| caverna-dos-cogumelos-cantores (YAML + JSON) | decidir o destino da Madre Esporácia e do fungo que sustenta a gruta. | resolver o que será da Madre Esporácia e do fungo que sustenta a gruta. |
| labirinto-dos-espelhos-quebrados (YAML + JSON) | decidir o destino do labirinto e de quem o ergueu. | dizer a última palavra sobre o labirinto e quem o ergueu. |

